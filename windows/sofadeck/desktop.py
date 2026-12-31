import os
import subprocess
import time
from pathlib import Path

from PySide6.QtCore import Property, QRect, Signal, Slot

from . import win32
from .catalog import RECOMP_LAUNCHER
from .core import KEYBOARD, Core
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


def start(command, directory="", environment=None):
    address = command[1] if command[0] == OPENER else command[0]
    if "://" in address or address.startswith("shell:"):
        os.startfile(address)
        return OpenedBySystem()
    folder = directory or str(Path(address).parent)
    try:
        return subprocess.Popen(
            command, cwd=folder, env=environment, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, stdin=subprocess.DEVNULL,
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
    def _start_process(app, command=None, environment=None):
        return start(command or app.launch_command(), app.directory, environment)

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

    def _learn_window(self, app, window_id):
        window = next((window for window in self.window_details if window["id"] == window_id), None)
        if window and window["windowClass"].lower() != RECOMP_LAUNCHER:
            super()._learn_window(app, window_id)

    def _closable_pids(self):
        programs = {pid: win32.program_of(pid)[0] for pid in super()._closable_pids()}
        return {pid for pid, path in programs.items() if path and Path(path).name.lower() not in PROTECTED}

    @Slot()
    def forceClose(self):
        self.closing.update(forced=True, announced=True, since=time.monotonic())
        process = self.closing["process"]
        if process and process.poll() is None:
            end_tree(process.pid)
        for pid in self._closable_pids():
            end_tree(pid)
        self.close_check.start()
