import winsound

from PySide6.QtCore import QObject

from .paths import PACKAGE


class Sounds(QObject):
    def play(self, name):
        try:
            winsound.PlaySound(
                str(PACKAGE / f"sons/{name}.wav"), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:
            pass
