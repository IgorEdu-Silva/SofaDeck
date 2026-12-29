import itertools
import json
import os
import tempfile
from pathlib import Path

from PySide6.QtCore import ClassInfo, QObject, Signal, Slot
from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage

from .paths import MINIMIZED_WINDOWS, PACKAGE

SERVICE = "org.sofadeck.Shell"
KWIN = "org.kde.KWin"
WATCHER = "sofadeck-observar"


@ClassInfo({"D-Bus Interface": SERVICE})
class Windows(QObject):
    activated = Signal(str, str, str, bool, bool)
    listed = Signal(list)
    toggleRequested = Signal()
    showRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bus = QDBusConnection.sessionBus()
        self.callbacks = {}
        self.tokens = itertools.count(1)

    def register(self):
        if not self.bus.registerService(SERVICE):
            return False
        return self.bus.registerObject("/Shell", self, QDBusConnection.RegisterOption.ExportAllSlots)

    def start(self):
        self._unload(WATCHER)
        self._run((PACKAGE / "kwin/observar.js").read_text(), WATCHER)

    def stop(self):
        self._unload(WATCHER)

    @Slot(str, str, str, bool, bool)
    def windowActivated(self, desktop_file, window_class, caption, normal, fullscreen):
        self.activated.emit(desktop_file, window_class, caption, normal, fullscreen)

    @Slot(str)
    def windowsChanged(self, content):
        self.listed.emit(json.loads(content))

    @Slot(int, bool)
    def activationResult(self, token, found):
        callback = self.callbacks.pop(token, None)
        self._unload(f"sofadeck-ativar-{token}")
        if callback:
            callback(found)

    @Slot()
    def toggle(self):
        self.toggleRequested.emit()

    @Slot()
    def show(self):
        self.showRequested.emit()

    @Slot(str)
    def windowsMinimized(self, content):
        known = self._minimized()
        MINIMIZED_WINDOWS.write_text(json.dumps(known + [item for item in json.loads(content) if item not in known]))

    @staticmethod
    def _minimized():
        try:
            return json.loads(MINIMIZED_WINDOWS.read_text())
        except (OSError, ValueError):
            return []

    def minimize_all(self):
        source = (PACKAGE / "kwin/minimizar.js").read_text()
        self._run(source, "sofadeck-minimizar")
        self._unload("sofadeck-minimizar")

    def restore_minimized(self):
        self._run_on_window("restaurar", self._minimized())
        MINIMIZED_WINDOWS.unlink(missing_ok=True)

    def activate(self, keys, callback):
        token = next(self.tokens)
        self.callbacks[token] = callback
        source = (PACKAGE / "kwin/ativar.js").read_text()
        source = source.replace("__KEYS__", json.dumps(sorted(keys))).replace("__TOKEN__", str(token))
        if not self._run(source, f"sofadeck-ativar-{token}"):
            self.callbacks.pop(token)
            callback(False)

    def focus(self, window_id, screen=""):
        self._run_on_window("focar", window_id, screen)

    def close(self, window_id):
        self._run_on_window("fechar", window_id)

    def minimize(self, window_id):
        self._run_on_window("recolher", window_id)

    def close_all(self, window_ids):
        self._run_on_window("encerrar", window_ids)

    def _run_on_window(self, action, window_id, screen=""):
        name = f"sofadeck-{action}"
        source = (PACKAGE / f"kwin/{action}.js").read_text().replace("__ID__", json.dumps(window_id)).replace(
            "__SCREEN__", json.dumps(screen))
        self._run(source, name)
        self._unload(name)

    def _unload(self, name):
        QDBusInterface(KWIN, "/Scripting", "org.kde.kwin.Scripting", self.bus).call("unloadScript", name)

    def _run(self, source, name):
        descriptor, path = tempfile.mkstemp(suffix=".js", prefix="sofadeck-")
        with os.fdopen(descriptor, "w") as file:
            file.write(source)
        try:
            scripting = QDBusInterface(KWIN, "/Scripting", "org.kde.kwin.Scripting", self.bus)
            reply = scripting.call("loadScript", path, name)
            if reply.type() != QDBusMessage.MessageType.ReplyMessage or reply.arguments()[0] < 0:
                return False
            script = QDBusInterface(
                KWIN, f"/Scripting/Script{reply.arguments()[0]}", "org.kde.kwin.Script", self.bus
            )
            return script.call("run").type() == QDBusMessage.MessageType.ReplyMessage
        finally:
            Path(path).unlink(missing_ok=True)
