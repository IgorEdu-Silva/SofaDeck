import json
import os
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import QObject, QSocketNotifier, Signal

from ..paths import CACHE_HOME, DATA_HOME

WINDOW_CLASS = "sofadeck-streaming"
PROFILES = DATA_HOME / "sofadeck" / "streaming"
EXTENSION = DATA_HOME / "sofadeck" / "extensao"
CHOOSE_STEP = "A pasta certa já aparece aberta: clique em “Abrir” (ou “Open”)"
SCHEMAS = Path("/usr/share/glib-2.0/schemas")
CHOOSER_SCHEMAS = CACHE_HOME / "sofadeck" / "escolha-de-pasta"
CHOOSERS = ("org.gtk.Settings.FileChooser", "org.gtk.gtk4.Settings.FileChooser")
PROTECTED = (
    "google-chrome-stable", "google-chrome", "brave", "brave-browser", "microsoft-edge-stable", "vivaldi-stable",
)
COMMON = (*PROTECTED, "chromium")
FLAGS = [
    "--ozone-platform=wayland", "--lang=pt-BR", "--accept-lang=pt-BR,pt", "--no-first-run", "--no-default-browser-check", "--start-fullscreen", f"--class={WINDOW_CLASS}",
    "--autoplay-policy=no-user-gesture-required", "--disable-session-crashed-bubble", "--hide-crash-restore-bubble", "--restore-last-session",
    "--allow-browser-signin=false", "--disable-sync",
]
SOFTWARE_VIDEO = ("--disable-gpu",)
CHUNK = 1 << 20
STOP_LIMIT = 4


def find(protected):
    return next((path for name in (PROTECTED if protected else COMMON) if (path := shutil.which(name))), None)


def environment():
    return {name: value for name, value in os.environ.items() if name != "CHROME_DESKTOP"}


def chooser_environment():
    found = [name for name in CHOOSERS if (SCHEMAS / f"{name}.gschema.xml").is_file()]
    try:
        CHOOSER_SCHEMAS.mkdir(parents=True, exist_ok=True)
        for name in found:
            shutil.copyfile(SCHEMAS / f"{name}.gschema.xml", CHOOSER_SCHEMAS / f"{name}.gschema.xml")
        choices = "".join(f"[{name}]\nstartup-mode='cwd'\n" for name in found)
        (CHOOSER_SCHEMAS / "99_sofadeck.gschema.override").write_text(choices)
        subprocess.run(
            ["glib-compile-schemas", str(CHOOSER_SCHEMAS)], check=True, timeout=5,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return {}
    return {"GSETTINGS_SCHEMA_DIR": str(CHOOSER_SCHEMAS)}


def open_window(executable, profile, url, extra=()):
    folder = PROFILES / profile
    folder.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        [executable, f"--user-data-dir={folder}", *FLAGS, *extra, url], env=environment(), start_new_session=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def stop_process(process, asked=False):
    if process and process.poll() is None and asked:
        try:
            process.wait(STOP_LIMIT)
        except subprocess.TimeoutExpired:
            pass
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(STOP_LIMIT)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


class Page:
    def __init__(self, browser, target, session):
        self.browser = browser
        self.target = target
        self.session = session

    def call(self, method, callback=None, **parameters):
        self.browser.call(method, callback, self.session, **parameters)

    def evaluate(self, expression, callback):
        def finish(result):
            failed = not result or "exceptionDetails" in result
            callback(None if failed else result.get("result", {}).get("value"))

        self.call("Runtime.evaluate", finish, expression=expression, awaitPromise=True, returnByValue=True, userGesture=True)

    def navigate(self, url):
        self.call("Page.navigate", url=url)

    def key(self, key, code, number, text=""):
        extra = {"text": text} if text else {}
        self.call("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, windowsVirtualKeyCode=number, **extra)
        self.call("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=number)

    def click(self, x, y):
        for kind in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)

    def close(self):
        self.browser.call("Target.closeTarget", targetId=self.target)


class ControlledBrowser(QObject):
    targetClosed = Signal(str)
    stopped = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = None
        self.notifier = None
        self.reader = self.writer = None
        self.pending = {}
        self.buffer = b""
        self.number = 0

    @property
    def running(self):
        return self.process is not None

    def start(self, executable, profile, chooser_folder=None, extra=()):
        folder = PROFILES / profile
        folder.mkdir(parents=True, exist_ok=True)
        command_reader, self.writer = os.pipe()
        self.reader, answer_writer = os.pipe()
        launcher = 'exec 3<&"$1" 4>&"$2"; shift 2; exec "$@"'
        try:
            self.process = subprocess.Popen(
                ["bash", "-c", launcher, "sofadeck", str(command_reader), str(answer_writer), executable,
                 f"--user-data-dir={folder}", *FLAGS, *extra, "--enable-unsafe-extension-debugging", "--remote-debugging-pipe", "--no-startup-window"],
                env={**environment(), **(chooser_environment() if chooser_folder else {})}, cwd=chooser_folder, pass_fds=(command_reader, answer_writer), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        finally:
            os.close(command_reader)
            os.close(answer_writer)
        os.set_blocking(self.reader, False)
        self.notifier = QSocketNotifier(self.reader, QSocketNotifier.Type.Read, self)
        self.notifier.activated.connect(self._read)
        self.call("Target.setDiscoverTargets", discover=True)

    def call(self, method, callback=None, session=None, **parameters):
        if not self.running:
            return
        self.number += 1
        if callback:
            self.pending[self.number] = callback
        message = {"id": self.number, "method": method, "params": parameters}
        if session:
            message["sessionId"] = session
        try:
            os.write(self.writer, json.dumps(message).encode() + b"\0")
        except OSError:
            self.pending.pop(self.number, None)

    def open_page(self, url, callback, **options):
        def created(result):
            target = (result or {}).get("targetId")
            if not target:
                callback(None)
                return
            if options.get("newWindow") and "windowState" not in options:
                self._fill_screen(target)
            self.call(
                "Target.attachToTarget",
                lambda attached: callback(Page(self, target, attached["sessionId"]) if attached else None),
                targetId=target, flatten=True,
            )

        self.call("Target.createTarget", created, url=url, **options)

    def _fill_screen(self, target):
        def found(result):
            if result:
                self.call("Browser.setWindowBounds", windowId=result["windowId"], bounds={"windowState": "fullscreen"})

        self.call("Browser.getWindowForTarget", found, targetId=target)

    def refill_screen(self, target):
        def found(result):
            if result:
                self.call(
                    "Browser.setWindowBounds", lambda _: self._fill_screen(target), windowId=result["windowId"],
                    bounds={"windowState": "normal"})

        self.call("Browser.getWindowForTarget", found, targetId=target)

    def add_extension(self, folder, callback):
        self.call("Extensions.loadUnpacked", lambda _: callback(), path=str(folder))

    def _read(self):
        try:
            content = os.read(self.reader, CHUNK)
        except BlockingIOError:
            return
        except OSError:
            content = b""
        if not content:
            self.stop()
            self.stopped.emit()
            return
        *messages, self.buffer = (self.buffer + content).split(b"\0")
        for message in messages:
            self._receive(json.loads(message))

    def _receive(self, message):
        if message.get("method") == "Target.targetDestroyed":
            self.targetClosed.emit(message["params"]["targetId"])
        callback = self.pending.pop(message.get("id"), None)
        if callback:
            callback(message.get("result"))

    def stop(self):
        if not self.running:
            return
        self.call("Browser.close")
        self.notifier.setEnabled(False)
        self.notifier.deleteLater()
        self.notifier = None
        process, self.process = self.process, None
        self.pending.clear()
        self.buffer = b""
        stop_process(process, asked=True)
        os.close(self.reader)
        os.close(self.writer)
