import json
import msvcrt
import os
import subprocess
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, Signal

from .. import identity, registry, win32
from ..paths import DATA_HOME

WINDOW_CLASS = "sofadeck-streaming"
PROFILES = DATA_HOME / "sofadeck" / "streaming"
EXTENSION = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)) / "Extensão do SofaDeck"
CHOOSE_STEP = "Entre em Documentos, escolha a pasta “Extensão do SofaDeck” e clique em “Selecionar pasta”"
PROTECTED = (
    ("chrome.exe", "Google/Chrome/Application"), ("msedge.exe", "Microsoft/Edge/Application"),
    ("brave.exe", "BraveSoftware/Brave-Browser/Application"), ("vivaldi.exe", "Vivaldi/Application"),
)
COMMON = (*PROTECTED, ("chrome.exe", "Chromium/Application"))
FLAGS = [
    "--start-fullscreen",
    "--lang=pt-BR", "--accept-lang=pt-BR,pt", "--no-first-run", "--no-default-browser-check",
    "--autoplay-policy=no-user-gesture-required", "--disable-session-crashed-bubble", "--hide-crash-restore-bubble", "--restore-last-session",
    "--allow-browser-signin=false", "--disable-sync",
]
SOFTWARE_VIDEO = ("--disable-gpu",)
CHUNK = 1 << 20
STOP_LIMIT = 4


def find(protected):
    return next((path for name in (PROTECTED if protected else COMMON) if (path := registry.program(*name))), None)


def open_window(executable, profile, url, extra=()):
    folder = PROFILES / profile
    folder.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        [executable, f"--user-data-dir={folder}", *FLAGS, *extra, url],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    identity.own_windows[process.pid] = WINDOW_CLASS
    return process


def stop_process(process, asked=False):
    if not process:
        return
    if process.poll() is None and (asked or win32.end_session(process.pid)):
        try:
            process.wait(STOP_LIMIT)
        except subprocess.TimeoutExpired:
            pass
    if process.poll() is None:
        process.kill()
        process.wait()
    identity.own_windows.pop(process.pid, None)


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
    received = Signal(int, bytes)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = None
        self.writer = None
        self.pending = {}
        self.buffer = b""
        self.number = 0
        self.generation = 0
        self.received.connect(self._read)

    @property
    def running(self):
        return self.process is not None

    def start(self, executable, profile, chooser_folder=None, extra=()):
        folder = PROFILES / profile
        folder.mkdir(parents=True, exist_ok=True)
        command_reader, self.writer = os.pipe()
        reader, answer_writer = os.pipe()
        handles = [msvcrt.get_osfhandle(command_reader), msvcrt.get_osfhandle(answer_writer)]
        try:
            for handle in handles:
                os.set_handle_inheritable(handle, True)
            startup = subprocess.STARTUPINFO(lpAttributeList={"handle_list": handles})
            self.process = subprocess.Popen(
                [executable, f"--user-data-dir={folder}", *FLAGS, *extra,
                 "--enable-unsafe-extension-debugging", "--remote-debugging-pipe",
                 f"--remote-debugging-io-pipes={handles[0]},{handles[1]}", "--no-startup-window"],
                startupinfo=startup, close_fds=True, cwd=chooser_folder)
        except OSError:
            os.close(reader)
            os.close(self.writer)
            raise
        finally:
            os.close(command_reader)
            os.close(answer_writer)
        identity.own_windows[self.process.pid] = WINDOW_CLASS
        self.generation += 1
        threading.Thread(target=self._listen, args=(reader, self.generation), daemon=True).start()
        self.call("Target.setDiscoverTargets", discover=True)

    def _listen(self, reader, generation):
        content = b" "
        while content:
            try:
                content = os.read(reader, CHUNK)
            except OSError:
                content = b""
            try:
                self.received.emit(generation, content)
            except RuntimeError:
                break
        os.close(reader)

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

    def _read(self, generation, content):
        if generation != self.generation or not self.running:
            return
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
        process, self.process = self.process, None
        self.pending.clear()
        self.buffer = b""
        stop_process(process, asked=True)
        os.close(self.writer)
