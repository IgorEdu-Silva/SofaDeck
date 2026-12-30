import socket
import subprocess
import time
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QStorageInfo
from PySide6.QtNetwork import QLocalSocket, QTcpSocket

from .. import registry
from . import vlc

LOCAL = "127.0.0.1"
OPTIONS = [
    "-I", "oldrc", "--rc-quiet", "--no-one-instance", "--fullscreen", "--no-video-title-show", "--no-random", "--no-loop",
    "--no-repeat", "--image-duration=-1", *vlc.SUBTITLE_OPTIONS,
]
STOP_LIMIT = 1.5
THUMBNAIL_NOTICE = "~/.cache/sofadeck"


def native(path):
    return str(Path(path)) if path else ""


def place(key):
    return native(QStandardPaths.writableLocation(vlc.PLACES[key]))


def disks():
    system = Path.home().drive.lower()
    return [
        (volume.displayName() or native(volume.rootPath()), native(volume.rootPath()))
        for volume in QStorageInfo.mountedVolumes()
        if volume.isReady() and not native(volume.rootPath()).lower().startswith(system)
    ]


vlc.place = place
vlc.disks = disks


def free_port():
    with socket.socket() as found:
        found.bind((LOCAL, 0))
        return found.getsockname()[1]


class Connection(QTcpSocket):
    def connectToServer(self, address):
        self.connectToHost(LOCAL, int(address))

    def state(self):
        return QLocalSocket.LocalSocketState(super().state().value)


class WindowsVlcPlayer(vlc.VlcPlayer):
    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.files = [Path(path).as_posix() for path in self.files]
        self.address = free_port()
        self.socket = Connection(self)
        self.socket.connected.connect(self._connected)
        self.socket.readyRead.connect(self._read)

    def start(self):
        self.started = time.monotonic()
        try:
            self.process = subprocess.Popen(
                [self.service.executable(), *OPTIONS, f"--rc-host={LOCAL}:{self.address}"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self._give_up()
            return
        self.poll.start()

    def _check(self):
        if self.socket.state() == QLocalSocket.LocalSocketState.ConnectingState:
            self.socket.abort()
        super()._check()

    def stop(self):
        self.stopped = True
        self.poll.stop()
        self._send("quit")
        self.socket.flush()
        self.socket.abort()
        if self.process and self.process.poll() is None:
            try:
                self.process.wait(STOP_LIMIT)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


class WindowsVlc(vlc.Vlc):
    player = WindowsVlcPlayer
    notice = tuple(
        "A lista de arquivos fica guardada neste computador, para abrir mais rápido." if THUMBNAIL_NOTICE in line else line
        for line in vlc.Vlc.notice)

    @classmethod
    def executable(cls):
        folder = registry.read(registry.winreg.HKEY_LOCAL_MACHINE, r"Software\VideoLAN\VLC", "InstallDir")
        program = Path(folder) / "vlc.exe"
        return str(program) if folder and program.is_file() else registry.program("vlc.exe", "VideoLAN/VLC")
