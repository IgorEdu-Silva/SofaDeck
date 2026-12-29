import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, QStorageInfo, QTimer, QUrl, Signal
from PySide6.QtNetwork import QLocalSocket

from ..paths import RUNTIME
from . import browser, videos
from .player import BAR_TIME, POLL, READY_LIMIT, Player
from .service import FOLDER, Service, result

PROGRAM = "vlc"
ROW = 10
SEEK_STEP = 10
MOUNTS = ("/run/media/", "/media/", "/mnt/")
PLACES = {
    "videos": QStandardPaths.StandardLocation.MoviesLocation,
    "imagens": QStandardPaths.StandardLocation.PicturesLocation,
    "downloads": QStandardPaths.StandardLocation.DownloadLocation,
    "pessoal": QStandardPaths.StandardLocation.HomeLocation,
}
OPTIONS = [
    "-I", "oldrc", "--rc-fake-tty", "--no-one-instance", "--fullscreen", "--no-video-title-show", "--no-random", "--no-loop",
    "--no-repeat",
]
INPUT = re.compile(r"new input: (.+) \)$")
STATE = re.compile(r"\( (play|pause|stop) state: (\d+) \)")
TRACK = re.compile(r"^\| (-?\d+) - (.*?)( \*)?$")
PLAYING = "3"
ENDED = "4"
EMPTY = "5"
EMPTY_LIMIT = 5


def disks():
    return [
        (volume.displayName(), volume.rootPath()) for volume in QStorageInfo.mountedVolumes()
        if volume.isReady() and volume.rootPath().startswith(MOUNTS)
    ]


def place(key):
    return QStandardPaths.writableLocation(PLACES[key])


class Task(QObject):
    done = Signal(object)

    def __init__(self, work, reply, parent):
        super().__init__(parent)
        self.work = work
        self.reply = reply
        self.done.connect(self._finish)
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        found = self.work()
        try:
            self.done.emit(found)
        except RuntimeError:
            pass

    def _finish(self, found):
        self.deleteLater()
        self.reply(found)


def video_item(path):
    file = Path(path)
    try:
        date = datetime.fromtimestamp(file.stat().st_mtime).strftime("%d/%m/%Y")
    except (OSError, ValueError, OverflowError):
        date = ""
    return {
        "id": path, "title": file.stem, "detail": " · ".join(part for part in (file.parent.name, date) if part),
        "label": file.stem, "picture": videos.picture(path), "hero": "",
    }


def folder_item(path, name="", detail=""):
    title = name or Path(path).name or path
    return {
        "id": path, "title": title, "detail": detail, "label": title, "picture": "", "hero": "", "icon": "folder",
        "folder": True,
    }


def rows(title, items):
    return [
        {"title": "" if start else title, "items": items[start:start + ROW]} for start in range(0, len(items), ROW)
    ]


def listing(folders, files, empty):
    found = rows("Pastas", folders) + rows("Vídeos", files)
    return result(found, state="pronto" if found else "vazio", message="" if found else empty)


def folder_page(folder):
    return listing(
        [folder_item(path) for path in videos.folders_in(folder)], [video_item(path) for path in videos.videos_in(folder)],
        "Nenhum vídeo encontrado nesta pasta.")


def disks_page():
    return listing(
        [folder_item(path, name, path) for name, path in disks()], [],
        "Nenhum pendrive ou disco externo encontrado. Conecte e use Opções para atualizar a lista.")


class VlcPlayer(Player):
    window_class = PROGRAM
    keeps_place = True

    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.files = videos.videos_in(Path(url).parent) or [url]
        self.position = self.files.index(url) if url in self.files else 0
        self.process = None
        self.window_open = False
        self.loaded = False
        self.empty_checks = 0
        self.playing = False
        self.paused = False
        self.time = 0
        self.duration = 0
        self.tracks = []
        self.reading_tracks = False
        self.numbers = []
        self.pending = b""
        self.started = 0.0
        self.shown_until = 0.0
        self.address = RUNTIME / "sofadeck-vlc.sock"
        self.socket = QLocalSocket(self)
        self.socket.connected.connect(self._connected)
        self.socket.readyRead.connect(self._read)
        self.poll = QTimer(self, interval=POLL)
        self.poll.timeout.connect(self._check)

    def start(self):
        self.started = time.monotonic()
        self.address.unlink(missing_ok=True)
        try:
            self.process = subprocess.Popen(
                [self.service.executable(), *OPTIONS, f"--rc-unix={self.address}"], start_new_session=True, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self._give_up()
            return
        self.poll.start()

    def _give_up(self):
        self.failed.emit("O VLC não conseguiu abrir este vídeo")
        self.closed.emit()

    def owns(self, window):
        return bool(self.process) and window["pid"] == self.process.pid

    def window_changed(self, is_open):
        self.window_open = is_open

    def _connected(self):
        self._go(self.position)

    def _send(self, *commands):
        if self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self.socket.write("".join(command + "\n" for command in commands).encode())

    def _go(self, position):
        self.position = position
        self.time = self.duration = 0
        self.tracks = []
        self.loaded = self.playing = self.paused = False
        self.empty_checks = 0
        self._send("clear", "add " + bytes(QUrl.fromLocalFile(self.files[position]).toEncoded().data()).decode())

    def _advance(self):
        if self.position < len(self.files) - 1:
            self._go(self.position + 1)
        elif self.is_ready:
            self.closed.emit()
        else:
            self._give_up()

    def _check(self):
        if self.process.poll() is not None:
            if self.is_ready:
                self.closed.emit()
            else:
                self._give_up()
            return
        if self.socket.state() == QLocalSocket.LocalSocketState.UnconnectedState:
            self.socket.connectToServer(str(self.address))
        self._send("get_time", "get_length", "strack", "status")
        if not self.is_ready:
            if self.playing and self.window_open:
                self.is_ready = True
                self.show_bar()
                self.ready.emit()
            elif time.monotonic() - self.started > READY_LIMIT:
                self._give_up()
                return
        self.changed.emit()

    def _read(self):
        *lines, self.pending = (self.pending + bytes(self.socket.readAll().data())).split(b"\n")
        for line in lines:
            self._understand(line.decode(errors="replace").strip())

    def _understand(self, line):
        if line.isdecimal():
            self.numbers.append(int(line))
        elif line.startswith("status: returned"):
            if len(self.numbers) == 2:
                self.time, self.duration = self.numbers
            self.numbers = []
        elif line == "+----[ Subtitle Track ]":
            self.reading_tracks = True
            self.tracks = []
        elif line == "+----[ end of Subtitle Track ]":
            self.reading_tracks = False
        elif self.reading_tracks and (match := TRACK.match(line)):
            self.tracks.append((int(match.group(1)), bool(match.group(3))))
        elif match := INPUT.search(line):
            self.loaded = QUrl(match.group(1)).toLocalFile() == self.files[self.position]
            if self.loaded:
                self.empty_checks = 0
        elif match := STATE.search(line):
            self._change_state(*match.groups())

    def _change_state(self, kind, number):
        if kind == "stop" and number == EMPTY:
            self.empty_checks += 1
        if self.loaded and (number == ENDED and kind == "play" or self.empty_checks):
            self._advance()
        elif self.empty_checks > EMPTY_LIMIT:
            self._advance() if self.is_ready else self._give_up()
        elif self.loaded and kind != "stop":
            self.paused = kind == "pause"
            self.playing = self.paused or number == PLAYING

    def show_bar(self):
        self.shown_until = time.monotonic() + BAR_TIME

    def press(self, name):
        self.show_bar()
        if name == "confirm":
            self._send("pause")
        elif name in ("left", "right") and self.duration:
            step = SEEK_STEP if name == "right" else -SEEK_STEP
            self.time = max(0, min(self.time + step, self.duration - 1))
            self._send(f"seek {self.time}")
        elif name == "up":
            self._send("volup 1")
        elif name == "down":
            self._send("voldown 1")
        elif name == "l1" and self.position > 0:
            self._go(self.position - 1)
        elif name == "r1" and self.position < len(self.files) - 1:
            self._go(self.position + 1)
        elif name == "north" and self.tracks:
            current = next((index for index, (_, active) in enumerate(self.tracks) if active), 0)
            self._send(f"strack {self.tracks[(current + 1) % len(self.tracks)][0]}")
        self.changed.emit()

    def pause(self):
        if self.playing and not self.paused:
            self.paused = True
            self._send("pause")

    @property
    def title(self):
        return Path(self.files[self.position]).stem

    def view(self):
        return {
            **super().view(), "shown": self.is_ready and (time.monotonic() < self.shown_until or self.paused),
            "time": self.time, "duration": self.duration, "paused": self.paused, "subtitles": len(self.tracks) > 1,
            "files": len(self.files), "local": True,
        }

    def stop(self):
        self.stopped = True
        self.poll.stop()
        self.socket.abort()
        browser.stop_process(self.process)
        self.address.unlink(missing_ok=True)


class Vlc(Service):
    id = "sofadeck.vlc"
    name = "VLC"
    icon = str(FOLDER / "icones/vlc.svg")
    player = VlcPlayer
    local = True
    missing = "Para utilizar este aplicativo, é necessário ter o VLC instalado no computador."
    notice = (
        "Usa o programa VLC que está instalado no computador para tocar os vídeos.",
        "Precisa da sua permissão para procurar vídeos nas suas pastas (Vídeos, Imagens, Downloads e pasta pessoal) e nos pendrives e discos conectados.",
        "As pastas só são lidas: nenhum arquivo é alterado e nada é enviado para a internet.",
        "As miniaturas dos vídeos ficam guardadas em ~/.cache/sofadeck.",
    )
    sections = [
        {"key": "videos", "name": "Vídeos"},
        {"key": "imagens", "name": "Imagens"},
        {"key": "downloads", "name": "Downloads"},
        {"key": "discos", "name": "Pendrives e discos"},
        {"key": "pessoal", "name": "Pasta pessoal"},
    ]

    @classmethod
    def executable(cls):
        return shutil.which(PROGRAM)

    def load(self, section, reply):
        Task(disks_page if section == "discos" else lambda: folder_page(place(section)), reply, self.hub)

    def search(self, text, reply):
        def work():
            folders = [place(key) for key in PLACES] + [path for _, path in disks()]
            found = videos.search_videos(text, folders)
            return listing([], [video_item(path) for path in found], "Nenhum vídeo encontrado.")

        Task(work, reply, self.hub)

    def open(self, item, reply):
        if item.get("folder"):
            Task(lambda: {**folder_page(item["id"]), "title": item["title"]}, reply, self.hub)
        else:
            self.hub.play(item, item["id"])
