from functools import partial
from pathlib import Path

import evdev
from evdev import ecodes as e
from PySide6.QtCore import QObject, QSocketNotifier, QTimer, Signal

STEAM_VIRTUAL_PAD = (0x28DE, 0x11FF)
NINTENDO = 0x057E
SONY = 0x054C
MICROSOFT = 0x045E
FAMILY_DRIVERS = {"playstation": "sony", "sony": "sony", "nintendo": "nintendo"}
FAMILY_NAMES = {
    "xbox": ("xbox", "x-box"), "sony": ("playstation", "dualsense", "dualshock"),
    "nintendo": ("nintendo", "joy-con", "switch pro"),
}
LAYOUTS = {"xbox": "xbox", "playstation": "sony", "nintendo": "nintendo"}
SWAPPED_DRIVERS = {"xpad", "xpadneo", "microsoft"}
STICK_THRESHOLD = 0.55
STICK_RELEASE = 0.35
DEADZONE = 0.18
TRIGGER_THRESHOLD = 0.5
TRIGGER_RELEASE = 0.3

DIRECTION_NAMES = ("up", "down", "left", "right")

BASE_BUTTONS = {
    e.BTN_TL: "l1",
    e.BTN_TR: "r1",
    e.BTN_TL2: "l2",
    e.BTN_TR2: "r2",
    e.BTN_SELECT: "select",
    e.BTN_START: "start",
    e.BTN_MODE: "guide",
    e.BTN_THUMBL: "l3",
    e.BTN_THUMBR: "r3",
    e.BTN_DPAD_UP: "up",
    e.BTN_DPAD_DOWN: "down",
    e.BTN_DPAD_LEFT: "left",
    e.BTN_DPAD_RIGHT: "right",
}

LABELS = {
    "nintendo": {"confirm": "A", "back": "B", "west": "Y", "north": "X", "l1": "L", "r1": "R", "l2": "ZL", "r2": "ZR",
                 "select": "−", "start": "+", "guide": "Home"},
    "sony": {"confirm": "✕", "back": "○", "west": "□", "north": "△", "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2",
             "select": "Create", "start": "Options", "guide": "PS"},
    "xbox": {"confirm": "A", "back": "B", "west": "X", "north": "Y", "l1": "LB", "r1": "RB", "l2": "LT", "r2": "RT",
             "select": "View", "start": "Menu", "guide": "Xbox"},
}

SHARE_PADS = {0x05C4, 0x09CC, 0x0BA0}
SELECT_PADS = {0x0268}
LABELS["ps4"] = {**LABELS["sony"], "select": "Share"}
LABELS["ps3"] = {**LABELS["sony"], "select": "Select", "start": "Start"}

EXTRA_LABELS = {"l3": "L3", "r3": "R3", "up": "↑", "down": "↓", "left": "←", "right": "→"}


def is_gamepad(device):
    if (device.info.vendor, device.info.product) == STEAM_VIRTUAL_PAD:
        return False
    capabilities = device.capabilities(absinfo=False)
    return e.BTN_SOUTH in capabilities.get(e.EV_KEY, []) and e.ABS_X in capabilities.get(e.EV_ABS, [])


def driver_name(path):
    base = Path("/sys/class/input") / Path(path).name / "device"
    for candidate in (base / "device" / "driver", base / "driver"):
        if candidate.exists():
            return candidate.resolve().name
    return ""


class Pad(QObject):
    pressed = Signal(str)
    released = Signal(str)
    lost = Signal(object)

    def __init__(self, path, parent=None, layout=""):
        super().__init__(parent)
        self.device = evdev.InputDevice(path)
        if not is_gamepad(self.device):
            self.device.close()
            raise ValueError(path)
        self.held = set()
        self.axes = {"lx": 0.0, "ly": 0.0, "rx": 0.0, "ry": 0.0}
        self.direction = None
        self.want_grab = False
        self.grabbed = False
        self.muted_guide_events = 0
        self.lost_events = False
        self.after_release = None
        self.detected = self._family()
        self.absinfo = dict(self.device.capabilities().get(e.EV_ABS, []))
        self.axis_names = self._axis_map()
        self.trigger_names = self._trigger_map()
        self.use_layout(layout)
        self.notifier = QSocketNotifier(self.device.fd, QSocketNotifier.Type.Read, self)
        self.notifier.activated.connect(self._read)

    @property
    def official(self):
        return self.device.info.vendor in (SONY, MICROSOFT)

    def _family(self):
        known = {NINTENDO: "nintendo", SONY: "sony", MICROSOFT: "xbox"}.get(self.device.info.vendor)
        name = self.device.name.lower()
        named = (family for family, words in FAMILY_NAMES.items() if any(word in name for word in words))
        return known or FAMILY_DRIVERS.get(driver_name(self.device.path)) or next(named, "xbox")

    def use_layout(self, layout):
        for name in list(self.held):
            self._set(name, False)
        self.family = LAYOUTS.get(layout, self.detected)
        self.buttons = self._button_map()
        if self.trigger_names:
            self.buttons.pop(e.BTN_TL2, None)
            self.buttons.pop(e.BTN_TR2, None)

    @property
    def labels(self):
        if self.family != "sony":
            return self.family
        product = self.device.info.product if self.device and self.device.info.vendor == SONY else None
        return "ps4" if product in SHARE_PADS else "ps3" if product in SELECT_PADS else self.family

    def _button_map(self):
        buttons = dict(BASE_BUTTONS)
        swapped = self.device.info.vendor == MICROSOFT or driver_name(self.device.path) in SWAPPED_DRIVERS
        buttons[0x133] = "west" if swapped else "north"
        buttons[0x134] = "north" if swapped else "west"
        nintendo = self.family == "nintendo"
        buttons[e.BTN_SOUTH] = "back" if nintendo else "confirm"
        buttons[e.BTN_EAST] = "confirm" if nintendo else "back"
        return buttons

    def _axis_map(self):
        right = (e.ABS_RX, e.ABS_RY) if e.ABS_RX in self.absinfo else (e.ABS_Z, e.ABS_RZ)
        return {e.ABS_X: "lx", e.ABS_Y: "ly", right[0]: "rx", right[1]: "ry"}

    def _trigger_map(self):
        axes = {e.ABS_Z: "l2", e.ABS_RZ: "r2", e.ABS_BRAKE: "l2", e.ABS_GAS: "r2"}
        return {code: name for code, name in axes.items() if code in self.absinfo and code not in self.axis_names}

    def _handle_trigger(self, code, value):
        name, info = self.trigger_names[code], self.absinfo[code]
        pulled = (value - info.min) / ((info.max - info.min) or 1)
        if pulled > TRIGGER_THRESHOLD:
            self._set(name, True)
        elif pulled < TRIGGER_RELEASE:
            self._set(name, False)

    def _read(self):
        try:
            for event in self.device.read():
                self._receive(event)
        except BlockingIOError:
            pass
        except OSError:
            self.close()
            self.lost.emit(self)
            return
        self._apply_grab()

    def _receive(self, event):
        if event.type == e.EV_SYN and event.code == e.SYN_DROPPED:
            self.lost_events = True
        elif not self.lost_events:
            self._handle(event)
        elif event.type == e.EV_SYN and event.code == e.SYN_REPORT:
            self.lost_events = False
            self._catch_up()

    def _catch_up(self):
        self.muted_guide_events = 0
        active = set(self.device.active_keys())
        by_axis = set(DIRECTION_NAMES) if e.ABS_HAT0X in self.absinfo else set()
        down = {name for code, name in self.buttons.items() if code in active}
        for name in set(self.buttons.values()) - by_axis:
            self._set(name, name in down)
        for code in self.absinfo:
            self._handle_axis(code, self.device.absinfo(code).value)

    def _handle(self, event):
        if event.type == e.EV_KEY and event.value in (0, 1):
            name = self.buttons.get(event.code)
            if name == "guide" and self.muted_guide_events:
                self.muted_guide_events -= 1
            elif name:
                self._set(name, bool(event.value))
        elif event.type == e.EV_ABS:
            self._handle_axis(event.code, event.value)

    def _handle_axis(self, code, value):
        if code in (e.ABS_HAT0X, e.ABS_HAT0Y):
            negative, positive = ("left", "right") if code == e.ABS_HAT0X else ("up", "down")
            self._set(negative, value < 0)
            self._set(positive, value > 0)
            return
        if code in self.trigger_names:
            self._handle_trigger(code, value)
            return
        name = self.axis_names.get(code)
        if not name:
            return
        info = self.absinfo[code]
        span = (info.max - info.min) or 1
        position = 2 * (value - info.min) / span - 1
        self.axes[name] = position if abs(position) > DEADZONE else 0.0

    def _set(self, name, down):
        if down and name not in self.held:
            self.held.add(name)
            self.pressed.emit(name)
        elif not down and name in self.held:
            self.held.discard(name)
            self.released.emit(name)

    def stick_direction(self):
        x, y = self.axes["lx"], self.axes["ly"]
        limit = STICK_RELEASE if self.direction else STICK_THRESHOLD
        if max(abs(x), abs(y)) < limit:
            direction = None
        elif abs(x) > abs(y):
            direction = "right" if x > 0 else "left"
        else:
            direction = "down" if y > 0 else "up"
        self.direction = direction
        return direction

    def set_grab(self, wanted, after_release=None):
        self.want_grab = wanted
        self.after_release = after_release
        self._apply_grab()

    def _apply_grab(self):
        if self.held or self.device is None:
            return
        try:
            if self.want_grab and not self.grabbed:
                self.device.grab()
                self.grabbed = True
            elif not self.want_grab and self.grabbed:
                self.device.ungrab()
                self.grabbed = False
        except OSError:
            return
        if not self.grabbed and self.after_release:
            callback, self.after_release = self.after_release, None
            callback(self)

    def press_guide(self):
        self.muted_guide_events = 2
        for value in (1, 0):
            self.device.write(e.EV_KEY, e.BTN_MODE, value)
            self.device.write(e.EV_SYN, e.SYN_REPORT, 0)

    def close(self):
        if self.device is None:
            return
        self.notifier.setEnabled(False)
        for name in list(self.held):
            self._set(name, False)
        self.device.close()
        self.device = None


class PadHub(QObject):
    pressed = Signal(str)
    released = Signal(str)
    connectedChanged = Signal()
    labelsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pads = []
        self.last_used = None
        self.shown_labels = LABELS["xbox"]
        self.rejected = set()
        self.grab = False
        self.layout = ""
        self.scanner = QTimer(self, interval=1500)
        self.scanner.timeout.connect(self.scan)

    def start(self):
        self.scan()
        self.scanner.start()

    def scan(self):
        paths = set(evdev.list_devices())
        self.rejected &= paths
        known = {pad.device.path for pad in self.pads}
        for path in sorted(paths - known - self.rejected):
            try:
                pad = Pad(path, self, self.layout)
            except ValueError:
                self.rejected.add(path)
                continue
            except OSError:
                continue
            pad.pressed.connect(partial(self._pressed, pad))
            pad.released.connect(self.released)
            pad.lost.connect(self._remove)
            pad.set_grab(self.grab)
            self.pads.append(pad)
            self.last_used = None
            self._refresh_labels()
            self.connectedChanged.emit()

    def _remove(self, pad):
        if pad in self.pads:
            self.pads.remove(pad)
            if self.last_used is pad:
                self.last_used = None
            self._refresh_labels()
            pad.deleteLater()
            self.connectedChanged.emit()

    def set_grab(self, wanted, after_release=None):
        self.grab = wanted
        for pad in self.pads:
            pad.set_grab(wanted, after_release)

    def held(self):
        return set().union(*(pad.held for pad in self.pads))

    def axes(self):
        merged = {"lx": 0.0, "ly": 0.0, "rx": 0.0, "ry": 0.0}
        for pad in self.pads:
            for name, value in pad.axes.items():
                if abs(value) > abs(merged[name]):
                    merged[name] = value
        return merged

    def stick_direction(self):
        directions = [(pad, pad.stick_direction()) for pad in self.pads]
        pad, direction = next((found for found in directions if found[1]), (None, None))
        if pad:
            self._use(pad)
        return direction

    def _pressed(self, pad, name):
        self._use(pad)
        self.pressed.emit(name)

    def _use(self, pad):
        self.last_used = pad
        self._refresh_labels()

    def current(self):
        return self.last_used or (self.pads[-1] if self.pads else None)

    def set_layout(self, layout):
        if layout == self.layout:
            return
        self.layout = layout
        for pad in self.pads:
            pad.use_layout(layout)
        self._refresh_labels()

    def _refresh_labels(self):
        pad = self.current()
        labels = LABELS[pad.labels] if pad else self.shown_labels
        if labels is not self.shown_labels:
            self.shown_labels = labels
            self.labelsChanged.emit()

    def labels(self):
        return self.shown_labels

    def close(self):
        self.scanner.stop()
        for pad in list(self.pads):
            pad.close()
