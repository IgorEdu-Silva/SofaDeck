import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, QStorageInfo, QTimer, QUrl, Signal
from PySide6.QtNetwork import QLocalSocket

from .. import search
from ..paths import RUNTIME
from . import browser, library, posters, videos
from .player import BAR_TIME, POLL, READY_LIMIT, SUBTITLES, Player, TelevisionControls
from .service import FOLDER, Service, result

PROGRAM = "vlc"
ROW = 60
SEEK_STEP = 10
MOUNTS = ("/run/media/", "/media/", "/mnt/")
PLACES = {
    "videos": QStandardPaths.StandardLocation.MoviesLocation,
    "downloads": QStandardPaths.StandardLocation.DownloadLocation,
    "imagens": QStandardPaths.StandardLocation.PicturesLocation,
    "musicas": QStandardPaths.StandardLocation.MusicLocation,
    "pessoal": QStandardPaths.StandardLocation.HomeLocation,
}
KINDS = {"imagens": videos.IMAGE, "audios": videos.AUDIO}
KIND_TITLES = {videos.VIDEO: "Vídeos", videos.IMAGE: "Imagens", videos.AUDIO: "Áudios"}
MOVIE_FOLDERS = {"filme", "filmes", "movie", "movies", "cinema"}
MEDIA_FOLDERS = MOVIE_FOLDERS | {
    "video", "videos", "serie", "series", "anime", "animes", "desenhos", "shows", "imagem", "imagens", "foto", "fotos", "pictures", "photos",
    "musica", "musicas", "music", "audio", "audios", "download", "downloads",
}
SUBTITLE_FOLDERS = ("Legendas", "legendas", "Legenda", "legenda", "Subtitles", "subtitles", "Subs", "subs")
SUBTITLE_OPTIONS = [
    "--sub-autodetect-file", "--sub-autodetect-fuzzy=3", "--sub-autodetect-path=" + ", ".join(f"./{name}" for name in SUBTITLE_FOLDERS),
    "--sub-language=pt-BR,pob,por,pt",
]
OPTIONS = [
    "-I", "oldrc", "--rc-fake-tty", "--no-one-instance", "--fullscreen", "--no-video-title-show", "--no-random", "--no-loop",
    "--no-repeat", "--image-duration=-1", *SUBTITLE_OPTIONS,
]
INPUT = re.compile(r"new input: (.+) \)$")
STATE = re.compile(r"\( (play|pause|stop) state: (\d+) \)")
TRACK = re.compile(r"^\| (-?\d+) - (.*?)( \*)?$")
PLAIN_TRACK = re.compile(r"^\S+ \d+ - \[(.+)\]$")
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


def media_item(path):
    file = Path(path)
    kind = videos.kind_of(path)
    try:
        date = datetime.fromtimestamp(file.stat().st_mtime).strftime("%d/%m/%Y")
    except (OSError, ValueError, OverflowError):
        date = ""
    return {
        "id": path, "title": file.stem, "detail": " · ".join(part for part in (file.parent.name, date) if part),
        "picture": videos.picture(path), "hero": QUrl.fromLocalFile(path).toString() if kind == videos.IMAGE else "",
        "icon": "music" if kind == videos.AUDIO else "", "progress": 0,
    }


def track_name(name):
    plain = PLAIN_TRACK.match(name)
    return plain.group(1) if plain else name


def folder_item(path, name="", detail=""):
    title = name or Path(path).name or path
    return {"id": path, "title": title, "detail": detail or path, "picture": "", "hero": "", "icon": "folder", "folder": True}


def rows(title, items):
    return [
        {"title": "" if start else title, "items": items[start:start + ROW]} for start in range(0, len(items), ROW)
    ]


def listing(found, empty):
    return result(found, state="pronto" if found else "vazio", message="" if found else empty)


def by_kind(files):
    return [
        row for kind, title in KIND_TITLES.items()
        for row in rows(title, [media_item(path) for path in files if videos.kind_of(path) == kind])
    ]


def by_folder(files):
    folders = {}
    for path in files:
        folders.setdefault(str(Path(path).parent), []).append(media_item(path))
    return [row for folder, items in folders.items() for row in rows(Path(folder).name or folder, items)]


def folder_page(folder):
    return listing(
        by_kind(videos.files_in(folder)) + rows("Pastas", [folder_item(path) for path in videos.folders_in(folder)]),
        "Nenhum vídeo, imagem ou áudio encontrado nesta pasta.")


def places():
    home = place("pessoal")
    found = dict.fromkeys(place(key) for key in PLACES if key != "pessoal")
    return [path for path in found if path and Path(path) != Path(home) and Path(path).is_dir()]


def media_folders(disk):
    return [entry.path for entry in videos.entries(disk) if videos.is_folder(entry, True) and search.plain(entry.name) in MEDIA_FOLDERS]


def movie_item(movie):
    picture = posters.address(posters.MOVIE, movie["title"], movie["year"], movie["path"])
    return {**media_item(movie["path"]), "title": movie["title"], "detail": str(movie["year"] or ""), "picture": picture}


def season_files(folder):
    return videos.files_in(folder, (videos.VIDEO,))


def series_item(series):
    files = [path for folder in series["folders"] for path in season_files(folder)]
    detail = f"{len(files)} episódios"
    if len(series["folders"]) > 1:
        detail = f"{len(series['folders'])} temporadas · {detail}"
    picture = posters.address(posters.SERIES, series["title"], series["year"], files[0]) if files else ""
    return {**folder_item(series["folders"][0], series["title"], detail), "picture": picture, "seasons": series["folders"]}


def series_page(folders):
    ordered = sorted(folders, key=lambda path: videos.natural(Path(path).name))
    return listing(
        [row for folder in ordered for row in rows(Path(folder).name, [media_item(path) for path in season_files(folder)])],
        "Nenhum episódio encontrado nesta pasta.")


def find_videos(roots):
    shared = [folder for root in roots for folder in media_folders(root)]
    found = dict.fromkeys(videos.collect([*places(), *shared], videos.VIDEO))
    direct = [
        path for root in roots for entry in videos.entries(root)
        if videos.is_folder(entry, True) and entry.path not in shared for path in season_files(entry.path)]
    movies, series, others = library.separate([*found, *direct], [*places(), *roots, *shared, place("pessoal")])
    loose = [path for path in others if path in found] + [path for root in roots for path in season_files(root)]
    return movies, series, loose


def find_files(kind, roots):
    found = videos.collect([*places(), *(folder for root in roots for folder in media_folders(root))], kind)
    return found + [path for root in roots for path in videos.files_in(root, (kind,))]


def folder_rows():
    folders = [folder_item(path) for path in places()] + [folder_item(place("pessoal"), "Pasta pessoal")]
    return rows("Pastas", folders + [folder_item(path, name, path) for name, path in disks()])


def section_page(section):
    roots = [path for _, path in disks()]
    if section in ("filmes", "series"):
        movies, series, _ = find_videos(roots)
        if section == "filmes":
            return listing(rows("Filmes", [movie_item(each) for each in movies]), "Nenhuma pasta com um filme foi encontrada.")
        return listing(rows("Séries", [series_item(each) for each in series]), "Nenhuma pasta com episódios em sequência foi encontrada.")
    if section == "inicio":
        movies, series, loose = find_videos(roots)
        found = rows("Filmes", [movie_item(each) for each in movies]) + rows("Séries", [series_item(each) for each in series])
        for title, files in (("Vídeos", loose), ("Imagens", find_files(videos.IMAGE, roots)), ("Áudios", find_files(videos.AUDIO, roots))):
            found += rows(title, [media_item(path) for path in files])
        return listing(found + folder_rows(), "")
    if section == "videos":
        return listing(by_folder(videos.collect([place("videos")], videos.VIDEO)) + folder_rows(), "")
    return listing(by_folder(find_files(KINDS[section], roots)) + folder_rows(), "")


class VlcPlayer(TelevisionControls, Player):
    window_class = PROGRAM
    keeps_place = True

    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.kind = videos.kind_of(url)
        self.always_shown = self.kind == videos.AUDIO
        self.seeks = self.has_subtitles = self.kind != videos.IMAGE
        self._prepare_controls()
        self.files = videos.files_in(Path(url).parent, (self.kind,)) or [url]
        self.position = self.files.index(url) if url in self.files else 0
        self.process = None
        self.window_open = False
        self.loaded = False
        self.empty_checks = 0
        self.playing = False
        self.paused = False
        self.time = 0
        self.duration = 0
        self.reading_tracks = None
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
        self.failed.emit("O VLC não conseguiu abrir este arquivo")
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
        self.subtitles = []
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
            if self.playing and (self.window_open or self.kind == videos.AUDIO):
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
            self.reading_tracks = []
        elif line == "+----[ end of Subtitle Track ]":
            self._understand_tracks(self.reading_tracks or [])
            self.reading_tracks = None
        elif self.reading_tracks is not None and (match := TRACK.match(line)):
            number = int(match.group(1))
            self.reading_tracks.append({"id": number, "name": track_name(match.group(2)) if number >= 0 else "Desligadas", "chosen": bool(match.group(3))})
        elif match := INPUT.search(line):
            self.loaded = QUrl(match.group(1)).toLocalFile() == self.files[self.position]
            if self.loaded:
                self.empty_checks = 0
        elif match := STATE.search(line):
            self._change_state(*match.groups())

    def _understand_tracks(self, tracks):
        if not self.panel:
            self.subtitles = tracks if len(tracks) > 1 else []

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

    def _is_paused(self):
        return self.paused

    def _toggle(self):
        if self.kind != videos.IMAGE:
            self._send("pause")

    def _seek(self, forward):
        if self.kind == videos.IMAGE:
            self._change_file(forward)
        elif self.duration:
            self.time = max(0, min(self.time + (SEEK_STEP if forward else -SEEK_STEP), self.duration - 1))
            self._send(f"seek {self.time}")

    def _change_file(self, forward):
        position = self.position + (1 if forward else -1)
        if 0 <= position < len(self.files):
            self._go(position)

    def _choose(self, kind, identifier):
        if kind == SUBTITLES:
            self._send(f"strack {identifier}")

    def _press_hidden(self, name):
        if name not in ("up", "down"):
            return False
        self._send("volup 1" if name == "up" else "voldown 1")
        return True

    def press(self, name):
        was_shown = self.is_shown
        if name == "back":
            self._back(was_shown)
            return
        self.show_bar()
        if name in ("l1", "r1") and not self.panel:
            self._change_file(name == "r1")
        elif self.kind == videos.IMAGE and not self.panel and name in ("left", "right"):
            self._change_file(name == "right")
        else:
            self._press_controls(name, was_shown)
        self.changed.emit()

    def pause(self):
        if self.playing and not self.paused:
            self.paused = True
            self._send("pause")

    @property
    def title(self):
        return Path(self.files[self.position]).stem

    def view(self):
        path = self.files[self.position]
        return {
            **super().view(), **self._controls_view(), "detail": Path(path).parent.name,
            "time": self.time, "duration": self.duration, "paused": self.paused, "files": len(self.files), "local": True,
            "kind": self.kind, "picture": videos.picture(path) if self.kind == videos.AUDIO else "",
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
    television = True
    tint = "#f58220"
    fresh_for = 0
    missing = "Para utilizar este aplicativo, é necessário ter o VLC instalado no computador."
    notice = (
        "Usa o programa VLC que está instalado no computador para tocar vídeos e músicas e mostrar imagens.",
        "Precisa da sua permissão para procurar vídeos, imagens e áudios nas suas pastas (Vídeos, Downloads, Imagens, Músicas e pasta pessoal) e nos pendrives e discos conectados.",
        "As pastas só são lidas: nenhum arquivo é alterado ou enviado para a internet.",
        "Para mostrar a capa dos filmes e das séries, o nome da pasta de cada um é pesquisado no catálogo Cinemeta, pela internet.",
        "As miniaturas e a lista de arquivos ficam guardadas em ~/.cache/sofadeck.",
    )
    sections = [
        {"key": "inicio", "name": "Início"},
        {"key": "filmes", "name": "Filmes"},
        {"key": "series", "name": "Séries"},
        {"key": "videos", "name": "Vídeos"},
        {"key": "imagens", "name": "Imagens"},
        {"key": "audios", "name": "Áudios"},
    ]

    @classmethod
    def executable(cls):
        return shutil.which(PROGRAM)

    def load(self, section, reply):
        Task(lambda: section_page(section), reply, self.hub)

    def search(self, text, reply):
        def work():
            folders = [place(key) for key in PLACES] + [path for _, path in disks()]
            return listing(by_kind(videos.search_files(text, folders)), "Nada encontrado.")

        Task(work, reply, self.hub)

    def open(self, item, reply):
        if item.get("seasons"):
            Task(lambda: {**series_page(item["seasons"]), "title": item["title"]}, reply, self.hub)
        elif item.get("folder"):
            Task(lambda: {**folder_page(item["id"]), "title": item["title"]}, reply, self.hub)
        else:
            self.hub.play(item, item["id"])
