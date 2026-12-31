import signal
import sys

from . import reports, windows_reports

if __name__ == "__main__":
    windows_reports.watch()

from PySide6.QtCore import QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

from . import instance, startup, watcher, win32
from .adaptations import adapt
from .bugs import follow_messages
from .desktop import WindowsCore
from .gamepad import PadHub
from .icons import IconColors, IconProvider
from .paths import PACKAGE
from .preferences import Preferences
from .programs import WindowsCatalog
from .sounds import Sounds
from .spotify.hub import MusicHub
from .streaming.hub import StreamingHub
from .streaming.images import ImageNetwork
from .streaming.posters import PosterProvider
from .thumbnails import ThumbnailProvider
from .tray import Tray
from .usage import Usage
from .virtual_input import VirtualInput
from .windows import Windows

RESTART = 75


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SofaDeck")
    app.setWindowIcon(QIcon(str(PACKAGE / "sofadeck.svg")))
    app.setQuitOnLastWindowClosed(False)

    windows = Windows()
    if not windows.register():
        instance.send(instance.SHELL, "toggle")
        return 0

    reports.watch_crashes("sofadeck")
    follow_messages()

    output = VirtualInput()
    pads = PadHub()
    streaming = StreamingHub(output)
    music = MusicHub()
    core = WindowsCore(WindowsCatalog(Preferences()), pads, output, windows, Usage(), streaming, music)
    sounds = Sounds()
    core.sound.connect(lambda name: core.settings["sounds"] and sounds.play(name))
    core.quitRequested.connect(app.quit)
    core.restartRequested.connect(lambda: app.exit(RESTART))
    colors = IconColors()

    engine = QQmlApplicationEngine()
    image_network = ImageNetwork()
    engine.setNetworkAccessManagerFactory(image_network)
    engine.addImageProvider("icone", IconProvider())
    engine.addImageProvider("video", ThumbnailProvider())
    engine.addImageProvider("filme", PosterProvider(ThumbnailProvider()))
    engine.rootContext().setContextProperty("core", core)
    engine.rootContext().setContextProperty("streaming", streaming)
    engine.rootContext().setContextProperty("music", music)
    engine.rootContext().setContextProperty("iconColors", colors)
    engine.load(QUrl.fromLocalFile(str(PACKAGE / "qml/Main.qml")))
    if not engine.rootObjects():
        reports.save("A interface não abriu", "O arquivo Main.qml não foi carregado.")
        return 1
    core.interface = engine.rootObjects()[0]
    win32.forget_library_folder()

    core.tray = Tray(core)
    pads.start()
    windows.start()
    windows.minimize_all()
    core.start()

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    heartbeat = QTimer(interval=300)
    heartbeat.timeout.connect(lambda: None)
    heartbeat.start()

    code = app.exec()
    core.tray.close()
    streaming.close()
    music.close()
    if code != RESTART:
        windows.restore_minimized()
    windows.stop()
    pads.close()
    output.close()
    core.interface = None
    del engine
    qInstallMessageHandler(None)
    reports.finish()
    if code == RESTART:
        startup.open_detached()
        return 0
    return code


def run():
    adapt()
    return watcher.main() if startup.WATCHER_ARGUMENT in sys.argv else main()


if __name__ == "__main__":
    sys.exit(run())
