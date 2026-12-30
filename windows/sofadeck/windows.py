import json
import os

from PySide6.QtCore import QObject, QPoint, QTimer, Signal
from PySide6.QtGui import QGuiApplication

from . import identity, win32
from .instance import SHELL, Instance
from .paths import MINIMIZED_WINDOWS
from .streaming.helper import TITLE

WATCH_INTERVAL = 200
FOCUS_AGAIN = 120
SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow"}


def is_program_window(handle):
    if not win32.user32.IsWindowVisible(handle) or win32.class_of(handle) in SHELL_CLASSES:
        return False
    style = win32.user32.GetWindowLongW(handle, win32.GWL_EXSTYLE)
    if style & win32.WS_EX_TOOLWINDOW:
        return False
    if win32.user32.GetWindow(handle, win32.GW_OWNER) and not style & win32.WS_EX_APPWINDOW:
        return False
    return bool(win32.title_of(handle)) and not win32.cloaked(handle)


def covers_screen(handle):
    if win32.user32.GetWindowLongW(handle, win32.GWL_STYLE) & win32.WS_CAPTION == win32.WS_CAPTION:
        return False
    window = win32.area_of(handle)
    screen = win32.monitor_area(win32.user32.MonitorFromWindow(handle, win32.MONITOR_NEAREST))
    return (window.left <= screen.left and window.top <= screen.top and window.right >= screen.right
            and window.bottom >= screen.bottom)


def hide_helper(handle):
    found = win32.process_of(handle) in identity.own_windows and win32.title_of(handle).startswith(TITLE)
    if found:
        win32.user32.ShowWindowAsync(handle, win32.SW_HIDE)
    return found


class Windows(QObject):
    activated = Signal(str, str, str, bool, bool)
    listed = Signal(list)
    toggleRequested = Signal()
    showRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.instance = Instance(SHELL, self)
        self.instance.received.connect(self._requested)
        self.identities = {}
        self.current = []
        self.active = None
        self.reported = None
        self.wanted = None
        self.timer = QTimer(self, interval=WATCH_INTERVAL)
        self.timer.timeout.connect(self.refresh)

    def register(self):
        return self.instance.acquire()

    def start(self):
        self.refresh()
        self.timer.start()

    def stop(self):
        self.timer.stop()
        self.instance.release()

    def _requested(self, message):
        request = {"toggle": self.toggleRequested, "show": self.showRequested}.get(message)
        if request:
            request.emit()

    def _describe(self, handle):
        pid = win32.process_of(handle)
        known = self.identities.get(handle)
        if not known or known[0] != pid or known[1]["pid"] == pid and win32.class_of(handle) == identity.FRAME_CLASS:
            known = self.identities[handle] = (pid, identity.of_window(handle))
        minimized = bool(win32.user32.IsIconic(handle))
        return {
            "id": str(handle), **known[1], "caption": win32.title_of(handle),
            "fullScreen": not minimized and covers_screen(handle), "minimized": minimized, "active": False,
        }

    def _scan(self):
        own = os.getpid()
        stacked = [
            handle for handle in win32.top_level_windows() if win32.process_of(handle) != own and is_program_window(handle) and not hide_helper(handle)
        ]
        self.identities = {handle: known for handle, known in self.identities.items() if handle in stacked}
        described = {handle: self._describe(handle) for handle in stacked}
        front = win32.user32.GetForegroundWindow()
        if front and win32.process_of(front) == own:
            active = next((handle for handle in stacked if not described[handle]["minimized"]), None)
            front = None
        else:
            owner = win32.user32.GetAncestor(front, win32.GA_ROOTOWNER) if front else None
            active = next((handle for handle in (front, owner) if handle in described), None)
        if active:
            described[active]["active"] = True
        ordered = [described[handle] for handle in self.identities if handle in described]
        return ordered, active, front

    def refresh(self):
        listed, active, front = self._scan()
        self.active = active
        window = next((window for window in listed if window["active"]), None)
        if window:
            report = (window["desktopFile"], window["windowClass"], window["caption"], True, window["fullScreen"])
            mark = (active, window["fullScreen"])
        else:
            report = ("", win32.class_of(front) if front else "", "", False, False)
            mark = (None, report[1])
        if mark != self.reported:
            self.reported = mark
            self.activated.emit(*report)
        if listed != self.current:
            self.current = listed
            self.listed.emit(listed)

    def _visible(self):
        return [window["id"] for window in self._scan()[0] if not window["minimized"]]

    @staticmethod
    def _minimized():
        try:
            return json.loads(MINIMIZED_WINDOWS.read_text())
        except (OSError, ValueError):
            return []

    def minimize_all(self):
        windows = self._visible()
        known = self._minimized()
        MINIMIZED_WINDOWS.write_text(json.dumps(known + [window for window in windows if window not in known]))
        for window in windows:
            self.minimize(window)

    def restore_minimized(self):
        present = {window["id"] for window in self._scan()[0]}
        for window in self._minimized():
            if window in present:
                win32.user32.ShowWindowAsync(int(window), win32.SW_SHOWNOACTIVATE)
        MINIMIZED_WINDOWS.unlink(missing_ok=True)

    def activate(self, keys, callback):
        matches = [
            window for window in self._scan()[0]
            if {window["desktopFile"], window["windowClass"].lower()} & set(keys)
        ]
        target = next((window for window in matches if window["fullScreen"]), matches[-1] if matches else None)
        if target:
            self.focus(target["id"])
        callback(target is not None)

    def focus(self, window_id, screen=""):
        handle = int(window_id)
        if screen:
            self._send_to(handle, screen)
        win32.bring_forward(handle)

    @staticmethod
    def _send_to(handle, name):
        screen = next((screen for screen in QGuiApplication.screens() if screen.name() == name), None)
        if not screen:
            return
        corner = screen.geometry().topLeft() + QPoint(1, 1)
        user32 = win32.user32
        wanted = user32.MonitorFromPoint(win32.w.POINT(corner.x(), corner.y()), win32.MONITOR_NEAREST)
        current = user32.MonitorFromWindow(handle, win32.MONITOR_NEAREST)
        if wanted == current:
            return
        window, source, target = win32.area_of(handle), win32.monitor_area(current), win32.monitor_area(wanted)
        maximized = user32.IsZoomed(handle)
        if maximized:
            user32.ShowWindowAsync(handle, win32.SW_RESTORE)
        width, height = window.right - window.left, window.bottom - window.top
        if covers_screen(handle):
            left, top, width, height = target.left, target.top, target.right - target.left, target.bottom - target.top
        else:
            left, top = target.left + max(0, window.left - source.left), target.top + max(0, window.top - source.top)
        user32.SetWindowPos(
            handle, None, left, top, width, height, win32.SWP_NOZORDER | win32.SWP_NOACTIVATE | win32.SWP_ASYNCWINDOWPOS)
        if maximized:
            user32.ShowWindowAsync(handle, win32.SW_MAXIMIZE)

    def take_focus(self, handle):
        self.wanted = handle
        self._insist()
        QTimer.singleShot(FOCUS_AGAIN, self._insist)

    def _insist(self):
        if self.wanted and win32.user32.GetForegroundWindow() != self.wanted:
            win32.bring_forward(self.wanted)

    def give_focus_back(self):
        self.wanted = None
        front = win32.user32.GetForegroundWindow()
        if self.active and (not front or win32.process_of(front) == os.getpid()):
            win32.bring_forward(self.active)

    def close(self, window_id):
        win32.user32.PostMessageW(int(window_id), win32.WM_CLOSE, 0, 0)

    def minimize(self, window_id):
        win32.user32.ShowWindowAsync(int(window_id), win32.SW_SHOWMINNOACTIVE)

    def close_all(self, window_ids):
        for window_id in window_ids:
            self.close(window_id)
