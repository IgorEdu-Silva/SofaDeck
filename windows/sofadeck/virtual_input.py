from evdev import ecodes as e
from PySide6.QtCore import QMimeData, QTimer
from PySide6.QtGui import QGuiApplication

from . import win32

POINTER_SPEED = 1500
SCROLL_SPEED = 14
NOTCH = 120
REFERENCE_HEIGHT = 1080
EXTENDED = {
    e.KEY_LEFT, e.KEY_RIGHT, e.KEY_UP, e.KEY_DOWN, e.KEY_PAGEUP, e.KEY_PAGEDOWN, e.KEY_INSERT, e.KEY_DELETE,
}
KEY_EXTENDED = 0x1
KEY_UP = 0x2
MOUSE_WHEEL = 0x0800
MOUSE_HORIZONTAL_WHEEL = 0x1000
MOUSE_FLAGS = {e.BTN_LEFT: (0x0002, 0x0004), e.BTN_RIGHT: (0x0008, 0x0010)}


def curve(value):
    return value * abs(value)


class VirtualInput:
    def __init__(self):
        self.remainder = {}
        self.down = set()

    def key(self, code, pressed):
        if pressed:
            self.down.add(code)
        else:
            self.down.discard(code)
        if code in MOUSE_FLAGS:
            win32.send(win32.mouse_input(MOUSE_FLAGS[code][0 if pressed else 1]))
        else:
            win32.send(win32.key_input(code, (KEY_EXTENDED if code in EXTENDED else 0) | (0 if pressed else KEY_UP)))

    def tap(self, *codes):
        for code in codes:
            self.key(code, True)
        for code in reversed(codes):
            self.key(code, False)

    def release_all(self):
        for code in list(self.down):
            self.key(code, False)

    def _whole(self, axis, amount):
        total = self.remainder.get(axis, 0.0) + amount
        whole = int(total)
        self.remainder[axis] = total - whole
        return whole

    def move(self, x, y, seconds):
        if not x and not y:
            return
        place = win32.w.POINT()
        win32.user32.GetCursorPos(win32.ctypes.byref(place))
        screen = win32.monitor_area(win32.user32.MonitorFromPoint(place, win32.MONITOR_NEAREST))
        speed = POINTER_SPEED * max(1, (screen.bottom - screen.top) / REFERENCE_HEIGHT)
        across, down = (self._whole(axis, curve(value) * speed * seconds) for axis, value in (("x", x), ("y", y)))
        if across or down:
            win32.user32.SetCursorPos(place.x + across, place.y + down)

    def scroll(self, x, y, seconds):
        for flag, value in ((MOUSE_WHEEL, -y), (MOUSE_HORIZONTAL_WHEEL, x)):
            step = self._whole(flag, curve(value) * SCROLL_SPEED * NOTCH * seconds)
            if step:
                win32.send(win32.mouse_input(flag, step))

    @staticmethod
    def clipboard():
        return QGuiApplication.clipboard().text()

    def paste(self, text, submit):
        clipboard = QGuiApplication.clipboard()
        previous = QMimeData()
        current = clipboard.mimeData()
        for kind in current.formats() if current else ():
            previous.setData(kind, current.data(kind))
        clipboard.setText(text)
        if clipboard.text() != text:
            return False
        QTimer.singleShot(150, lambda: self.tap(e.KEY_LEFTCTRL, e.KEY_V))
        if submit:
            QTimer.singleShot(350, lambda: self.tap(e.KEY_ENTER))
        if previous.formats():
            QTimer.singleShot(900, lambda: clipboard.setMimeData(previous))
        return True

    def close(self):
        self.release_all()
