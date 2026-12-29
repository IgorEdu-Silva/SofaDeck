from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect

from .paths import PACKAGE

NAMES = ("mover", "confirmar", "voltar", "abrir")
VOLUME = 0.35


class Sounds(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.effects = {}
        for name in NAMES:
            effect = QSoundEffect(self)
            effect.setSource(QUrl.fromLocalFile(str(PACKAGE / f"sons/{name}.wav")))
            effect.setVolume(VOLUME)
            self.effects[name] = effect

    def play(self, name):
        self.effects[name].play()
