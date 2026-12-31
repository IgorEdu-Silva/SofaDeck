import os
import signal
import sys

from . import reports

if __name__ == "__main__":
    reports.watch()

from PySide6.QtCore import QTimer, QUrl, qInstallMessageHandler
from PySide6.QtDBus import QDBusConnection, QDBusInterface
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

from .bugs import follow_messages
from .catalog import Catalog
from .core import Core
from .gamepad import PadHub
from .icons import IconColors, IconProvider
from .paths import PACKAGE
from .preferences import Preferences
from .sounds import Sounds
from .spotify.hub import MusicHub
from .streaming.hub import StreamingHub
from .streaming.images import ImageNetwork
from .streaming.posters import PosterProvider
from .streaming.videos import ThumbnailProvider
from .tray import Tray
from .usage import Usage
from .virtual_input import VirtualInput
from .windows import SERVICE, Windows

RESTART = 75


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SofaDeck")
    app.setDesktopFileName("sofadeck")
    app.setQuitOnLastWindowClosed(False)

    windows = Windows()
    if not windows.register():
        QDBusInterface(SERVICE, "/Shell", SERVICE, QDBusConnection.sessionBus()).call("toggle")
        return 0

    reports.watch_crashes("sofadeck")
    follow_messages()

    try:
        output = VirtualInput()
    except OSError as error:
        print(f"Sem acesso a /dev/uinput: {error}", file=sys.stderr)
        return 1

    pads = PadHub()
    streaming = StreamingHub(output)
    music = MusicHub()
    core = Core(Catalog(Preferences()), pads, output, windows, Usage(), streaming, music)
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

    core.tray = Tray(core)
    pads.start()
    windows.start()
    windows.minimize_all()
    core.start()

    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, lambda *_: app.quit())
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
    del engine
    qInstallMessageHandler(None)
    reports.finish()
    if code == RESTART:
        os.execv(sys.executable, [sys.executable, "-m", "sofadeck"])
    return code


if __name__ == "__main__":
    sys.exit(main())
