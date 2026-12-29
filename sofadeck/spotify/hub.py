import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

from . import library
from .player import Player

NOT_FOUND = "Não encontrei suas playlists. Abra o Spotify e entre na sua conta."
EMPTY = "Sua biblioteca do Spotify ainda não tem playlists com músicas."


class MusicHub(QObject):
    libraryChanged = Signal()
    playerChanged = Signal()
    programNeeded = Signal()
    failed = Signal()
    loaded = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.found = []
        self.state = ""
        self.loading = False
        self.player = Player(self)
        self.player.changed.connect(self.playerChanged)
        self.player.programNeeded.connect(self.programNeeded)
        self.player.failed.connect(self.failed)
        self.loaded.connect(self._received)

    def open(self):
        self.reload()

    @Slot()
    def reload(self):
        if self.loading:
            return
        self.loading = True
        if not self.found:
            self.state = "carregando"
            self.libraryChanged.emit()
        threading.Thread(target=lambda: self.loaded.emit(library.playlists()), daemon=True).start()

    def _received(self, playlists):
        self.loading = False
        state = "pronto" if playlists or self.found else "vazio" if playlists == [] else "erro"
        if state == self.state and (not playlists or playlists == self.found):
            return
        self.state = state
        self.found = playlists or self.found
        self.libraryChanged.emit()

    def watch(self, watched):
        if watched != self.player.watched:
            self.player.watch(watched)

    def close(self):
        self.player.stop()

    @Property("QVariantMap", notify=libraryChanged)
    def view(self):
        return {
            "state": self.state, "message": {"erro": NOT_FOUND, "vazio": EMPTY}.get(self.state, ""),
            "playlists": [
                {"uri": item["uri"], "title": item["title"], "picture": item["picture"], "count": len(item["tracks"])}
                for item in self.found
            ],
        }

    @Property("QVariantMap", notify=playerChanged)
    def now(self):
        return self.player.state

    @Slot(int, result="QVariantList")
    def tracks(self, position):
        return self.found[position]["tracks"] if 0 <= position < len(self.found) else []

    @Slot(int, int)
    def play(self, playlist, track):
        if not 0 <= playlist < len(self.found):
            return
        chosen = self.found[playlist]
        uris = [item["uri"] for item in chosen["tracks"]]
        if 0 <= track < len(uris):
            self.player.play(uris, track, chosen["uri"] if chosen["complete"] else "")

    @Slot()
    def toggle(self):
        self.player.toggle()

    @Slot()
    def next(self):
        self.player.next()

    @Slot()
    def previous(self):
        self.player.previous()
