from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .paths import PACKAGE

CLICKS = (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick)


class Tray:
    def __init__(self, core):
        self.core = core
        self.menu = QMenu()
        self.menu.addAction("Abrir o SofaDeck", core.show_menu)
        self.menu.addAction("Fechar por completo", core.quit)
        self.icon = QSystemTrayIcon(QIcon(str(PACKAGE / "sofadeck.svg")))
        self.icon.setToolTip("SofaDeck")
        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self._activated)
        self.icon.show()

    @staticmethod
    def available():
        return QSystemTrayIcon.isSystemTrayAvailable()

    def _activated(self, reason):
        if reason in CLICKS:
            self.core.show_menu()

    def close(self):
        self.icon.hide()
