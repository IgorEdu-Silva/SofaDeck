import os
import subprocess
import time
from pathlib import Path

from PySide6.QtCore import Property, QRect, Signal

from . import win32
from .core import CLOSE_LIMIT, KEYBOARD, Core
from .programs import STORE_CLASSES

NEEDS_PERMISSION = 740
OPENER = "xdg-open"
PROTECTED = {"explorer.exe", "applicationframehost.exe"}


class OpenedBySystem:
    pid = 0

    def poll(self):
        return 0

    def terminate(self):
        return


def start(command, directory=""):
    address = command[1] if command[0] == OPENER else command[0]
    if "://" in address or address.startswith("shell:"):
        os.startfile(address)
        return OpenedBySystem()
    folder = directory or str(Path(address).parent)
    try:
        return subprocess.Popen(
            command, cwd=folder, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        if error.winerror != NEEDS_PERMISSION:
            raise
    os.startfile(address, "open", subprocess.list2cmdline(command[1:]), folder)
    return OpenedBySystem()


def end_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


class WindowsCore(Core):
    areaChanged = Signal()
    interface = None

    def __init__(self, *arguments):
        super().__init__(*arguments)
        self.screenChanged.connect(self.areaChanged)

    @Property(QRect, notify=areaChanged)
    def area(self):
        return self.screen.geometry()

    @staticmethod
    def _start_process(app, command=None):
        return start(command or app.launch_command(), app.directory)

    def _loading_targets(self):
        own = self.loading_app.window_keys
        return [
            window for window in super()._loading_targets()
            if window["windowClass"].lower() not in STORE_CLASSES or self._belongs(window, self.loading_app) or not own
        ]

    def _set_view(self, view):
        previous = self._view
        super()._set_view(view)
        if bool(view) == bool(previous) or not self.interface:
            return
        if not view:
            self.windows.give_focus_back()
        elif view != KEYBOARD:
            self.windows.take_focus(int(self.interface.winId()))

    @staticmethod
    def _signal_group(process, number):
        return

    def _check_closing(self):
        process = self.closing["process"]
        remaining = [window for window in self.window_details if window["id"] in self.closing["windows"]]
        if not remaining and (not process or process.poll() is not None):
            self.close_check.stop()
            return
        if time.monotonic() - self.closing["since"] < CLOSE_LIMIT:
            return
        self.close_check.stop()
        if process and process.poll() is None:
            end_tree(process.pid)
        shared = {window["pid"] for window in self.window_details if window["id"] not in self.closing["windows"]}
        for pid in {window["pid"] for window in remaining} - shared:
            path, _ = win32.program_of(pid)
            if path and Path(path).name.lower() not in PROTECTED:
                end_tree(pid)
