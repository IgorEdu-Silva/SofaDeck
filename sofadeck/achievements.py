import json
import os
import re
import threading
import time
from datetime import datetime
from urllib.parse import urlencode

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .catalog import RECOMP_LAUNCHER
from .covers import key_of
from .disc import fingerprint
from .gamelist import shared_name
from .paths import CONFIG_HOME, DATA_HOME
from .recomp_achievements import original_game

SITE = "https://retroachievements.org"
KEY_PAGE = f"{SITE}/settings"
BADGES = "https://media.retroachievements.org/Badge"
ACCOUNT = CONFIG_HOME / "sofadeck" / "retroachievements.json"
LISTS = DATA_HOME / "sofadeck" / "conquistas"
COUNTS = LISTS / "progresso.json"
SYSTEMS = {"PlayStation 1": 12, "PlayStation 2": 21}
PORTED = {
    "genesis": 1, "n64": 2, "snes": 3, "gb": 4, "gba": 5, "gbc": 6, "nes": 7, "ps1": 12, "gc": 16, "ds": 18, "wii": 19,
    "ps2": 21, "saturn": 39, "dc": 40, "psp": 41,
}
STILL_FRESH = 120
KEY = re.compile(r"[A-Za-z0-9]{20,64}")
LIST_LASTS = 7 * 24 * 3600
LIST_RETRY = 24 * 3600
TIMEOUT = 20000
REFUSED = {401, 403}
MISSING = {404, 422}
OFFLINE = "Sem conexão com o RetroAchievements"
KEY_REFUSED = "O RetroAchievements recusou a chave"


def titles_of(title):
    names = []
    for name in title.split("|"):
        plain = re.sub(r"~[^~]*~|\[[^\]]*\]", "", name).strip()
        first, comma, article = plain.partition(", The")
        names.append(key_of(f"The {first}{article}" if comma else plain))
    return names


def day_of(moment):
    try:
        return datetime.fromisoformat(moment).strftime("%d/%m/%Y")
    except ValueError:
        return ""


def described(entry):
    moment = entry.get("DateEarnedHardcore") or entry.get("DateEarned") or ""
    badge = f"{BADGES}/{entry.get('BadgeName')}{'' if moment else '_lock'}.png"
    return {
        "title": str(entry.get("Title") or ""), "detail": str(entry.get("Description") or ""),
        "points": int(entry.get("Points") or 0), "earned": bool(moment), "date": day_of(moment), "badge": badge,
        "order": int(entry.get("DisplayOrder") or 0),
    }


def summary(answer):
    found = answer.get("Achievements") or {}
    entries = sorted(map(described, found.values() if isinstance(found, dict) else found),
                     key=lambda entry: (not entry["earned"], entry["order"]))
    earned = [entry for entry in entries if entry["earned"]]
    return {
        "entries": entries, "earned": len(earned), "total": len(entries),
        "points": sum(entry["points"] for entry in earned), "allPoints": sum(entry["points"] for entry in entries),
    }


class RetroAchievements(QObject):
    accountChanged = Signal()
    connected = Signal()
    refused = Signal(str)
    recognized = Signal(int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.network.setTransferTimeout(TIMEOUT)
        self.name, self.key = self._saved()
        self.draft_name, self.draft_key = "", ""
        self.connecting = False
        self.account = 0
        self.asked = 0
        self.known, self.waiting, self.unrecognized, self.lists = {}, {}, {}, {}
        self.counts = self._stored(COUNTS)[0] or {}
        self.recognized.connect(self._recognized)

    @staticmethod
    def supports(game):
        return game.console in SYSTEMS or (game.app.id == RECOMP_LAUNCHER and original_game(game.path)[0] in PORTED)

    @property
    def active(self):
        return bool(self.name and self.key)

    @staticmethod
    def _saved():
        try:
            data = json.loads(ACCOUNT.read_text())
            return str(data["usuario"]), str(data["chave"])
        except (OSError, ValueError, KeyError, TypeError):
            return "", ""

    def _save(self):
        ACCOUNT.parent.mkdir(parents=True, exist_ok=True)
        temporary = ACCOUNT.with_suffix(".tmp")
        temporary.unlink(missing_ok=True)
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
            json.dump({"usuario": self.name, "chave": self.key}, file, ensure_ascii=False)
        os.replace(temporary, ACCOUNT)

    def set_name(self, name):
        self.draft_name = name.strip()
        self._connect_when_ready()

    def set_key(self, key):
        key = key.strip()
        if not KEY.fullmatch(key):
            return False
        self.draft_key = key
        self._connect_when_ready()
        return True

    def _connect_when_ready(self):
        self.accountChanged.emit()
        if not self.draft_name or not self.draft_key or self.connecting:
            return
        self.connecting = True
        name, key = self.draft_name, self.draft_key

        def arrived(answer, status):
            self.connecting = False
            if not isinstance(answer, dict) or not answer.get("User"):
                if status in REFUSED:
                    self.draft_key = ""
                elif status in MISSING or status == 200:
                    self.draft_name = ""
                self.accountChanged.emit()
                self.refused.emit(KEY_REFUSED if status in REFUSED else "Nome de usuário não encontrado"
                                  if status in MISSING or status == 200 else OFFLINE)
                return
            self.name, self.key = str(answer["User"]), key
            self.draft_name, self.draft_key = "", ""
            try:
                self._save()
            except OSError:
                self.name, self.key = "", ""
                self.accountChanged.emit()
                self.refused.emit("Não foi possível guardar a conta")
                return
            self.accountChanged.emit()
            self.connected.emit()

        self._ask("API_GetUserProfile", {"u": name}, key, arrived)

    def disconnect_account(self):
        ACCOUNT.unlink(missing_ok=True)
        self.name, self.key = "", ""
        self.draft_name, self.draft_key = "", ""
        self._forget()
        self.accountChanged.emit()

    def _forget(self):
        self.account += 1
        self.known.clear()
        self.waiting.clear()
        self.counts.clear()
        COUNTS.unlink(missing_ok=True)

    def progress(self, game, arrived):
        moment, result = self.known.get(game.id, (0, None))
        if result and time.monotonic() - moment < STILL_FRESH:
            arrived(result, "")
            return
        if game.id in self.waiting:
            self.waiting[game.id].append(arrived)
            return
        self.waiting[game.id] = [arrived]
        account = self.account

        def finish(result, message=""):
            if account != self.account:
                return
            if result:
                self.known[game.id] = time.monotonic(), result
                self._remember(game.id, [result["earned"], result["total"]])
            for waiting in self.waiting.pop(game.id, []):
                waiting(result, message)

        if game.app.library.CONSOLE in SYSTEMS:
            self._recognize(game, finish)
        else:
            origin, title = original_game(game.path)
            self._find(PORTED[origin], "", key_of(title), True, finish)

    def _recognize(self, game, finish):
        self.asked += 1
        number = self.asked
        self.unrecognized[number] = lambda code: self._find(SYSTEMS[game.console], code, shared_name(game.name), False, finish)

        def recognize():
            self.recognized.emit(number, fingerprint(game.path, game.console == "PlayStation 2"))

        threading.Thread(target=recognize, daemon=True).start()

    def _recognized(self, number, code):
        self.unrecognized.pop(number)(code)

    @staticmethod
    def _stored(path):
        try:
            return json.loads(path.read_text()), time.time() - path.stat().st_mtime
        except (OSError, ValueError):
            return None, LIST_LASTS

    @staticmethod
    def _store(path, data):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data))
            os.replace(temporary, path)
        except OSError:
            return

    def _remember(self, key, counts):
        if self.counts.get(key) != counts:
            self.counts[key] = counts
            self._store(COUNTS, self.counts)

    def _find(self, system, code, name, sure_by_name, finish):
        path = LISTS / f"{system}.json"
        games, age = self._stored(path)
        games = games or []

        def search(games):
            by_code = next((game for game in games if code and code in game["codes"]), None)
            found = by_code or next((game for game in games if name in game["names"]), None)
            return found, by_code is not None or sure_by_name

        def conclude(games):
            found, sure = search(games)
            if found:
                self._get_progress(found["id"], sure, finish)
            else:
                finish(None, "Este jogo ainda não tem conquistas no RetroAchievements")

        found, sure = search(games)
        if age < (LIST_LASTS if found and sure else LIST_RETRY):
            conclude(games)
            return

        def arrived(answer, status):
            if isinstance(answer, list):
                fresh = [{
                    "id": game["ID"], "names": titles_of(str(game.get("Title") or "")),
                    "codes": [str(known).lower() for known in game.get("Hashes") or []],
                } for game in answer if isinstance(game, dict) and game.get("ID")]
                self._store(path, fresh)
                conclude(fresh)
            elif games:
                conclude(games)
            else:
                finish(None, KEY_REFUSED if status in REFUSED else OFFLINE)

        self._get_list(system, arrived)

    def _get_list(self, system, arrived):
        if system in self.lists:
            self.lists[system].append(arrived)
            return
        self.lists[system] = [arrived]

        def deliver(answer, status):
            for waiting in self.lists.pop(system):
                waiting(answer, status)

        self._ask("API_GetGameList", {"i": system, "h": 1, "f": 1}, self.key, deliver)

    def _get_progress(self, number, sure, finish):
        def arrived(answer, status):
            if isinstance(answer, dict) and "Achievements" in answer:
                finish({**summary(answer), "sure": sure})
            else:
                finish(None, KEY_REFUSED if status in REFUSED else OFFLINE)

        self._ask("API_GetGameInfoAndUserProgress", {"g": number, "u": self.name}, self.key, arrived)

    def _ask(self, method, values, key, arrived):
        address = QUrl.fromEncoded(f"{SITE}/API/{method}.php?{urlencode({**values, 'y': key})}".encode())
        reply = self.network.get(QNetworkRequest(address))

        def done():
            status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
            answer = None
            if reply.error() == QNetworkReply.NetworkError.NoError:
                try:
                    answer = json.loads(bytes(reply.readAll()))
                except ValueError:
                    answer = None
            reply.deleteLater()
            arrived(answer, status)

        reply.finished.connect(done)
