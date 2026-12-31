import sys
import time

from PySide6.QtCore import QCoreApplication, QObject

from . import instance, reports, startup
from .gamepad import PadHub
from .preferences import Preferences

OPEN_INTERVAL = 5


class Watcher(QObject):
    def __init__(self, pads, load_preferences=Preferences, parent=None):
        super().__init__(parent)
        self.pads = pads
        self.load_preferences = load_preferences
        self.opened_at = -OPEN_INTERVAL
        self.count = 0

    def start(self):
        self.pads.set_layout(self.load_preferences().layout)
        self.pads.start()
        self.count = len(self.pads.pads)
        self.pads.connectedChanged.connect(self._pads_changed)
        self.pads.pressed.connect(self._pressed)

    def _pads_changed(self):
        previous, self.count = self.count, len(self.pads.pads)
        if self.count > previous and self.load_preferences().open_on_connect and not instance.is_open(instance.SHELL):
            self._open()

    def _pressed(self, _name):
        preferences = self.load_preferences()
        self.pads.set_layout(preferences.layout)
        shortcut = set(preferences.shortcut)
        if not shortcut or not shortcut <= self.pads.held():
            return
        if instance.is_open(instance.SHELL):
            if shortcut != set(preferences.mode_shortcut):
                instance.send(instance.SHELL, "show")
        else:
            self._open()

    def _open(self):
        now = time.monotonic()
        if now - self.opened_at >= OPEN_INTERVAL:
            self.opened_at = now
            startup.open_detached()


def main():
    app = QCoreApplication(sys.argv)
    own = instance.Instance(instance.WATCHER)
    if not own.acquire():
        return 0
    own.received.connect(lambda message: message == "sair" and app.quit())
    reports.watch_crashes("controle")
    pads = PadHub()
    watcher = Watcher(pads)
    watcher.start()
    code = app.exec()
    pads.close()
    own.release()
    reports.finish()
    return code
