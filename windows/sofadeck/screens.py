from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication


class Screens(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        application = QGuiApplication.instance()
        for change in (application.screenAdded, application.screenRemoved, application.primaryScreenChanged):
            change.connect(self.changed)
        application.screenAdded.connect(self._follow)
        for screen in application.screens():
            self._follow(screen)

    def _follow(self, screen):
        screen.geometryChanged.connect(self.changed)

    def refresh(self):
        return

    def choose(self, wanted):
        available = {screen.name(): screen for screen in QGuiApplication.screens()}
        return available.get(wanted) or QGuiApplication.primaryScreen()
