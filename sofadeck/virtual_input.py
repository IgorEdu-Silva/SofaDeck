import subprocess

from evdev import UInput
from evdev import ecodes as e
from PySide6.QtCore import QTimer

from .consoles.keys import TYPED

POINTER_SPEED = 1500
SCROLL_SPEED = 14
HI_RES_STEP = 120
DEVICE_NAME = "SofaDeck Mouse e Teclado"
KEYS = [
    e.BTN_LEFT, e.BTN_RIGHT, e.KEY_ENTER, e.KEY_ESC, e.KEY_BACKSPACE, e.KEY_UP, e.KEY_DOWN,
    e.KEY_LEFT, e.KEY_RIGHT, e.KEY_LEFTCTRL, e.KEY_V, e.KEY_SPACE, *TYPED,
]


def curve(value):
    return value * abs(value)


class VirtualInput:
    def __init__(self):
        self.device = UInput(
            {e.EV_KEY: KEYS, e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL,
                                      e.REL_WHEEL_HI_RES, e.REL_HWHEEL_HI_RES]},
            name=DEVICE_NAME,
        )
        self.remainder = {}
        self.down = set()

    def key(self, code, pressed):
        if pressed:
            self.down.add(code)
        else:
            self.down.discard(code)
        self.device.write(e.EV_KEY, code, int(pressed))
        self.device.syn()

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
        moved = False
        for axis, value in ((e.REL_X, x), (e.REL_Y, y)):
            step = self._whole(axis, curve(value) * POINTER_SPEED * seconds)
            if step:
                self.device.write(e.EV_REL, axis, step)
                moved = True
        if moved:
            self.device.syn()

    def scroll(self, x, y, seconds):
        moved = False
        for fine, coarse, value in (
            (e.REL_WHEEL_HI_RES, e.REL_WHEEL, -y),
            (e.REL_HWHEEL_HI_RES, e.REL_HWHEEL, x),
        ):
            step = self._whole(fine, curve(value) * SCROLL_SPEED * HI_RES_STEP * seconds)
            if step:
                self.device.write(e.EV_REL, fine, step)
                notches = self._whole(coarse, step / HI_RES_STEP)
                if notches:
                    self.device.write(e.EV_REL, coarse, notches)
                moved = True
        if moved:
            self.device.syn()

    def paste(self, text, submit):
        previous = read_clipboard()
        if not write_clipboard(text.encode()):
            return False
        QTimer.singleShot(150, lambda: self.tap(e.KEY_LEFTCTRL, e.KEY_V))
        if submit:
            QTimer.singleShot(350, lambda: self.tap(e.KEY_ENTER))
        if previous:
            QTimer.singleShot(900, lambda: write_clipboard(*previous))
        return True

    @staticmethod
    def clipboard():
        content = read_clipboard()
        return content[0].decode(errors="replace") if content and content[1].startswith("text/") else ""

    def close(self):
        self.release_all()
        self.device.close()


def read_clipboard():
    try:
        listing = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=1)
        types = listing.stdout.split("\n")[:-1]
        if listing.returncode or not types:
            return None
        mime = next((t for t in types if t.startswith("text/plain")), types[0])
        content = subprocess.run(["wl-paste", "--no-newline", "--type", mime], capture_output=True, timeout=1)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None if content.returncode else (content.stdout, mime)


def write_clipboard(content, mime="text/plain;charset=utf-8"):
    try:
        subprocess.run(
            ["wl-copy", "--type", mime], input=content, timeout=1, check=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True
