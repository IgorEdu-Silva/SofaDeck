import signal
import sys
import time

from . import reports

if __name__ == "__main__":
    reports.watch()

from PySide6.QtCore import QCoreApplication, QObject, QTimer
from PySide6.QtDBus import QDBusConnection, QDBusInterface

from . import rivals, startup
from .gamepad import PadHub
from .preferences import Preferences
from .windows import SERVICE

OPEN_INTERVAL = 5
RIVALS_CHECK = 30000


class Watcher(QObject):
    def __init__(self, pads, load_preferences=Preferences, parent=None):
        super().__init__(parent)
        self.pads = pads
        self.load_preferences = load_preferences
        self.opened_at = -OPEN_INTERVAL
        self.count = 0
        self.rivals_check = QTimer(self, interval=RIVALS_CHECK)
        self.rivals_check.timeout.connect(self._release_guide)

    def start(self):
        self.pads.set_layout(self.load_preferences().layout)
        self.pads.start()
        self.count = len(self.pads.pads)
        self.pads.connectedChanged.connect(self._pads_changed)
        self.pads.pressed.connect(self._pressed)
        self.rivals_check.start()
        self._release_guide()

    def _release_guide(self):
        if self.load_preferences().guide_opens:
            rivals.sync(True)

    def _running(self):
        return bool(QDBusConnection.sessionBus().interface().isServiceRegistered(SERVICE).value())

    def _pads_changed(self):
        previous, self.count = self.count, len(self.pads.pads)
        if self.count > previous and self.load_preferences().open_on_connect and not self._running():
            self._open()

    def _pressed(self, name):
        preferences = self.load_preferences()
        self.pads.set_layout(preferences.layout)
        shortcut = set(preferences.shortcut)
        combined = bool(shortcut) and shortcut <= self.pads.held()
        pad = self.pads.current()
        central = name == "guide" and preferences.guide_opens and bool(pad) and pad.official
        if not combined and not central:
            return
        if self._running():
            if not combined or shortcut in ({"guide"}, set(preferences.mode_shortcut)):
                return
            QDBusInterface(SERVICE, "/Shell", SERVICE, QDBusConnection.sessionBus()).call("show")
        else:
            self._open()

    def _open(self):
        now = time.monotonic()
        if now - self.opened_at >= OPEN_INTERVAL:
            self.opened_at = now
            startup.open_detached()


def main():
    app = QCoreApplication(sys.argv)
    reports.watch_crashes("controle")
    pads = PadHub()
    watcher = Watcher(pads)
    watcher.start()
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, lambda *_: app.quit())
    heartbeat = QTimer(interval=500)
    heartbeat.timeout.connect(lambda: None)
    heartbeat.start()
    code = app.exec()
    pads.close()
    reports.finish()
    return code


if __name__ == "__main__":
    sys.exit(main())
