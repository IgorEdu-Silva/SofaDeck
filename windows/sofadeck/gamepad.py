from functools import partial

import sdl2
from PySide6.QtCore import QObject, QTimer, Signal

NINTENDO = 0x057E
SONY = 0x054C
MICROSOFT = 0x045E
FAMILY_TYPES = {
    sdl2.SDL_CONTROLLER_TYPE_PS3: "sony", sdl2.SDL_CONTROLLER_TYPE_PS4: "sony", sdl2.SDL_CONTROLLER_TYPE_PS5: "sony",
    sdl2.SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_PRO: "nintendo", sdl2.SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_JOYCON_LEFT: "nintendo",
    sdl2.SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_JOYCON_RIGHT: "nintendo", sdl2.SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_JOYCON_PAIR: "nintendo",
}
LAYOUTS = {"xbox": "xbox", "playstation": "sony", "nintendo": "nintendo"}
STICK_THRESHOLD = 0.55
STICK_RELEASE = 0.35
DEADZONE = 0.18
TRIGGER_THRESHOLD = 0.5
TRIGGER_RELEASE = 0.3
AXIS_LIMIT = 32767
READ_INTERVAL = 8
SCAN_INTERVAL = 1500

HINTS = {
    b"SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS": b"1",
    b"SDL_GAMECONTROLLER_USE_BUTTON_LABELS": b"0",
    b"SDL_JOYSTICK_THREAD": b"1",
    b"SDL_NO_SIGNAL_HANDLERS": b"1",
}

BUTTONS = {
    sdl2.SDL_CONTROLLER_BUTTON_X: "west",
    sdl2.SDL_CONTROLLER_BUTTON_Y: "north",
    sdl2.SDL_CONTROLLER_BUTTON_LEFTSHOULDER: "l1",
    sdl2.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER: "r1",
    sdl2.SDL_CONTROLLER_BUTTON_BACK: "select",
    sdl2.SDL_CONTROLLER_BUTTON_START: "start",
    sdl2.SDL_CONTROLLER_BUTTON_GUIDE: "guide",
    sdl2.SDL_CONTROLLER_BUTTON_LEFTSTICK: "l3",
    sdl2.SDL_CONTROLLER_BUTTON_RIGHTSTICK: "r3",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_UP: "up",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_DOWN: "down",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_LEFT: "left",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_RIGHT: "right",
}

FACE_BUTTONS = {sdl2.SDL_CONTROLLER_BUTTON_A, sdl2.SDL_CONTROLLER_BUTTON_B}

AXES = {
    "lx": sdl2.SDL_CONTROLLER_AXIS_LEFTX, "ly": sdl2.SDL_CONTROLLER_AXIS_LEFTY,
    "rx": sdl2.SDL_CONTROLLER_AXIS_RIGHTX, "ry": sdl2.SDL_CONTROLLER_AXIS_RIGHTY,
}

TRIGGERS = {"l2": sdl2.SDL_CONTROLLER_AXIS_TRIGGERLEFT, "r2": sdl2.SDL_CONTROLLER_AXIS_TRIGGERRIGHT}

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


class Pad(QObject):
    pressed = Signal(str)
    released = Signal(str)

    def __init__(self, index, parent=None, layout=""):
        super().__init__(parent)
        self.controller = sdl2.SDL_GameControllerOpen(index)
        if not self.controller:
            raise OSError(sdl2.SDL_GetError().decode(errors="replace"))
        self.identifier = sdl2.SDL_JoystickInstanceID(sdl2.SDL_GameControllerGetJoystick(self.controller))
        self.held = set()
        self.waiting_release = set()
        self.axes = dict.fromkeys(AXES, 0.0)
        self.direction = None
        vendor = sdl2.SDL_GameControllerGetVendor(self.controller)
        product = sdl2.SDL_GameControllerGetProduct(self.controller) if vendor == SONY else None
        kind = sdl2.SDL_GameControllerGetType(self.controller)
        self.product = product
        self.official = vendor in (SONY, MICROSOFT)
        self.detected = {NINTENDO: "nintendo", SONY: "sony"}.get(vendor) or FAMILY_TYPES.get(kind, "xbox")
        self.use_layout(layout)

    def use_layout(self, layout):
        for name in list(self.held):
            self._set(name, False)
        self.waiting_release = {button for button in BUTTONS.keys() | FACE_BUTTONS if self._down(button)}
        self.family = LAYOUTS.get(layout, self.detected)
        variant = "ps4" if self.product in SHARE_PADS else "ps3" if self.product in SELECT_PADS else "sony"
        self.labels = variant if self.family == "sony" else self.family
        south, east = ("back", "confirm") if self.family == "nintendo" else ("confirm", "back")
        self.buttons = {**BUTTONS, sdl2.SDL_CONTROLLER_BUTTON_A: south, sdl2.SDL_CONTROLLER_BUTTON_B: east}

    def _down(self, button):
        return bool(sdl2.SDL_GameControllerGetButton(self.controller, button))

    @property
    def attached(self):
        return bool(sdl2.SDL_GameControllerGetAttached(self.controller))

    def read(self):
        for button, name in self.buttons.items():
            down = self._down(button)
            if not down:
                self.waiting_release.discard(button)
            self._set(name, down and button not in self.waiting_release)
        for name, axis in AXES.items():
            position = max(-1.0, sdl2.SDL_GameControllerGetAxis(self.controller, axis) / AXIS_LIMIT)
            self.axes[name] = position if abs(position) > DEADZONE else 0.0
        for name, axis in TRIGGERS.items():
            pulled = sdl2.SDL_GameControllerGetAxis(self.controller, axis) / AXIS_LIMIT
            self._set(name, pulled > (TRIGGER_RELEASE if name in self.held else TRIGGER_THRESHOLD))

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

    def close(self):
        for name in list(self.held):
            self._set(name, False)
        sdl2.SDL_GameControllerClose(self.controller)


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
        self.layout = ""
        self.reader = QTimer(self, interval=READ_INTERVAL)
        self.reader.timeout.connect(self._read)
        self.scanner = QTimer(self, interval=SCAN_INTERVAL)
        self.scanner.timeout.connect(self.scan)

    def start(self):
        for name, value in HINTS.items():
            sdl2.SDL_SetHint(name, value)
        sdl2.SDL_InitSubSystem(sdl2.SDL_INIT_GAMECONTROLLER)
        self.scan()
        self.reader.start()
        self.scanner.start()

    def scan(self):
        known = {pad.identifier for pad in self.pads}
        for index in range(sdl2.SDL_NumJoysticks()):
            if sdl2.SDL_JoystickGetDeviceInstanceID(index) in known or not sdl2.SDL_IsGameController(index):
                continue
            try:
                pad = Pad(index, self, self.layout)
            except OSError:
                continue
            pad.pressed.connect(partial(self._pressed, pad))
            pad.released.connect(self.released)
            self.pads.append(pad)
            self.last_used = None
            self._refresh_labels()
            self.connectedChanged.emit()

    def _read(self):
        sdl2.SDL_GameControllerUpdate()
        for pad in list(self.pads):
            if pad.attached:
                pad.read()
            else:
                self.pads.remove(pad)
                if self.last_used is pad:
                    self.last_used = None
                self._refresh_labels()
                pad.close()
                pad.deleteLater()
                self.connectedChanged.emit()

    def set_grab(self, wanted, after_release=None):
        return

    def held(self):
        return set().union(*(pad.held for pad in self.pads))

    def axes(self):
        merged = dict.fromkeys(AXES, 0.0)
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
        self.reader.stop()
        self.scanner.stop()
        for pad in self.pads:
            pad.close()
        self.pads = []
        sdl2.SDL_QuitSubSystem(sdl2.SDL_INIT_GAMECONTROLLER)
