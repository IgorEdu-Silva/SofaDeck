from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal

from . import artwork, recomp_achievements, steam_achievements
from .achievements import RetroAchievements
from .catalog import RECOMP_LAUNCHER, Game

STEAM, RECOMP, TROPHIES, RETRO = "steam", "recomp", "trophies", "retro"
LOCAL = {STEAM, RECOMP, TROPHIES}
SETTLE_TIME = 500


def presented(entries):
    shown = [{
        **entry, "date": datetime.fromtimestamp(entry["moment"]).strftime("%d/%m/%Y") if entry["moment"] else "",
        "detail": "Conquista secreta" if entry["hidden"] and not entry["earned"] else entry["detail"],
    } for entry in entries]
    return sorted(shown, key=lambda entry: (not entry["earned"], entry["order"]))


def result_of(entries, counts):
    earned, total = counts
    return {
        "entries": presented(entries), "earned": earned, "total": total, "sure": True,
        "points": sum(entry.get("points", 0) for entry in entries if entry["earned"]),
        "allPoints": sum(entry.get("points", 0) for entry in entries),
    }


class Showcase(QObject):
    panelChanged = Signal()
    summaryChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.retro = RetroAchievements(self)
        self.retro.accountChanged.connect(self.refresh)
        self.panel = {}
        self.summary = {}
        self.selected = None
        self.asked = 0
        self.settled = QTimer(self, singleShot=True, interval=SETTLE_TIME)
        self.settled.timeout.connect(self._ask_selected)

    def kind(self, entry):
        if not isinstance(entry, Game):
            return STEAM if entry.steam_game and steam_achievements.achievements_of(entry.steam_game) else ""
        if entry.app.id == RECOMP_LAUNCHER and recomp_achievements.counts_of(entry.path)[1]:
            return RECOMP
        if hasattr(entry.app.library, "trophies"):
            return TROPHIES if entry.app.library.trophies(entry.path) else ""
        return RETRO if self.retro.supports(entry) else ""

    @staticmethod
    def _entries(kind, entry):
        if kind == STEAM:
            return steam_achievements.achievements_of(entry.steam_game)
        if kind == TROPHIES:
            return entry.app.library.trophies(entry.path)
        return recomp_achievements.achievements_of(entry.path)

    def _local_counts(self, kind, entry):
        if kind == RECOMP:
            return recomp_achievements.counts_of(entry.path)
        entries = self._entries(kind, entry)
        return sum(found["earned"] for found in entries), len(entries)

    def _local(self, kind, entry):
        return result_of(self._entries(kind, entry), self._local_counts(kind, entry))

    def _summarize(self, counts):
        found = {"key": self.selected.id, "earned": counts[0], "total": counts[1]} if counts and counts[1] else {}
        if found != self.summary:
            self.summary = found
            self.summaryChanged.emit()

    def select(self, entry):
        self.settled.stop()
        self.selected = entry
        kind = self.kind(entry) if entry else ""
        if kind in LOCAL:
            self._summarize(self._local_counts(kind, entry))
        elif kind == RETRO and self.retro.active:
            self._summarize(self.retro.counts.get(entry.id))
            self.settled.start()
        else:
            self._summarize(None)

    def refresh(self):
        self.select(self.selected)

    def _ask_selected(self):
        entry = self.selected

        def arrived(found, message):
            if found and self.selected and self.selected.id == entry.id:
                self._summarize((found["earned"], found["total"]))

        self.retro.progress(entry, arrived)

    def _show(self, panel):
        self.panel = panel
        self.panelChanged.emit()

    def close(self):
        self.asked += 1
        self._show({})

    def open(self, entry, emulator_ready):
        self.asked += 1
        number = self.asked
        kind = self.kind(entry)
        game = isinstance(entry, Game)
        base = {
            "state": "buscando", "name": entry.name, "message": "", "entries": [], "sure": True, "ready": emulator_ready,
            "cover": entry.cover if game else artwork.for_app(entry).get("cover") or "",
            "app": entry.app.id if game else "", "emulator": entry.app.name if game else "",
        }
        if kind in LOCAL:
            found = self._local(kind, entry)
            message = "" if found["entries"] else "O RecompLauncher ainda não baixou a lista de conquistas deste jogo"
            self._show({**base, **found, "state": "pronto", "message": message})
            return
        self._show(base)

        def arrived(found, message):
            if number == self.asked:
                self._show({**base, **found, "state": "pronto"} if found else {**base, "state": "erro", "message": message})

        self.retro.progress(entry, arrived)
