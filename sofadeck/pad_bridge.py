import json
import os
import subprocess
import sys
from pathlib import Path

import evdev
from evdev import ecodes as e

from .paths import PACKAGE

INPUTS = Path("/dev/input")
DEVICE_NOTES = Path("/run/udev/data")
SDL_LIMIT = 5
WINDOWS = False
EDEN, PLAIN, STEADY = "eden", "comum", "evdev"
DEVICE_DRIVERS = ("PS3", "PS4", "PS5", "SWITCH", "JOY_CONS", "GAMECUBE", "STADIA", "STEAM", "LUNA", "XBOX")
STEADY_ENVIRONMENT = {"SDL_JOYSTICK_HIDAPI": "0", **{f"SDL_JOYSTICK_HIDAPI_{name}": "0" for name in DEVICE_DRIVERS}}
AXIS_NAMES = {
    e.ABS_X: "LX", e.ABS_Y: "LY", e.ABS_Z: "LZ", e.ABS_RX: "RX", e.ABS_RY: "RY", e.ABS_RZ: "RZ",
    e.ABS_GAS: "Gas", e.ABS_BRAKE: "Brake", e.ABS_HAT0X: "Hat0 X", e.ABS_HAT0Y: "Hat0 Y",
}
BUTTON_NAMES = {
    e.BTN_SOUTH: "A", e.BTN_EAST: "B", 0x133: "X", 0x134: "Y", e.BTN_TL: "TL", e.BTN_TR: "TR", e.BTN_TL2: "TL 2", e.BTN_TR2: "TR 2",
    e.BTN_SELECT: "Select", e.BTN_START: "Start", e.BTN_THUMBL: "Thumb L", e.BTN_THUMBR: "Thumb R",
    e.BTN_DPAD_UP: "D-Pad Up", e.BTN_DPAD_DOWN: "D-Pad Down", e.BTN_DPAD_LEFT: "D-Pad Left", e.BTN_DPAD_RIGHT: "D-Pad Right",
}
STICKS = {
    "lx": ("Left Stick Left", "Left Stick Right"), "ly": ("Left Stick Up", "Left Stick Down"),
    "rx": ("Right Stick Left", "Right Stick Right"), "ry": ("Right Stick Up", "Right Stick Down"),
}
BUTTONS = {
    "west": "Square", "north": "Triangle", "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "l3": "L3", "r3": "R3",
    "select": "Select", "start": "Start", "up": "Up", "down": "Down", "left": "Left", "right": "Right",
}
HATS = {e.ABS_HAT0X: ("Left", "Right"), e.ABS_HAT0Y: ("Up", "Down")}
JOYSTICK = "ID_INPUT_JOYSTICK"
MESEN_FIRST_PAD, MESEN_NEXT_PAD = 0x1000, 0x100
MESEN_NUMBERS = {
    "south": 0, "east": 1, "l1": 6, "r1": 7, "select": 10, "start": 11, "right": 26, "left": 27, "down": 28, "up": 29,
}
MESEN_FACES = {0x133: 3, 0x134: 4}
DESK_DEVICES = {"ID_INPUT_KEYBOARD", "ID_INPUT_MOUSE"}


def rpcs3_name(pad):
    name = pad.device.name
    earlier = 0
    for entry in os.scandir(INPUTS):
        if not entry.name.startswith("event"):
            continue
        if entry.path == pad.device.path:
            break
        try:
            device = evdev.InputDevice(entry.path)
        except OSError:
            continue
        kinds = device.capabilities(absinfo=False)
        moves = e.EV_KEY in kinds or e.INPUT_PROP_ACCELEROMETER in device.input_props()
        earlier += device.name == name and e.EV_ABS in kinds and moves
        device.close()
    return f"{earlier + 1}. {name}" if earlier else name


def rpcs3_player(pad):
    pressed = set(pad.device.capabilities(absinfo=False).get(e.EV_KEY, []))
    buttons = {"Cross": BUTTON_NAMES[e.BTN_SOUTH], "Circle": BUTTON_NAMES[e.BTN_EAST]}
    for code, name in pad.buttons.items():
        if name in BUTTONS and code in pressed and code in BUTTON_NAMES:
            buttons[BUTTONS[name]] = BUTTON_NAMES[code]
    for code, name in pad.axis_names.items():
        if code in pad.absinfo and code in AXIS_NAMES:
            negative, positive = STICKS[name]
            buttons[negative], buttons[positive] = f"{AXIS_NAMES[code]}-", f"{AXIS_NAMES[code]}+"
    for code, name in pad.trigger_names.items():
        buttons[BUTTONS[name]] = f"{AXIS_NAMES[code]}+"
    for code, (negative, positive) in HATS.items():
        if code in pad.absinfo:
            buttons[negative], buttons[positive] = f"{AXIS_NAMES[code]}-", f"{AXIS_NAMES[code]}+"
    return {"handler": "Evdev", "device": rpcs3_name(pad), "buttons": buttons}


def identity(pad):
    return pad.device.info.vendor, pad.device.info.product


def sdl_device(pad, way):
    environment = {**os.environ, **STEADY_ENVIRONMENT} if way == STEADY else None
    command = [sys.executable, str(PACKAGE / "sdl_devices.py"), way]
    try:
        answer = subprocess.run(command, capture_output=True, text=True, timeout=SDL_LIMIT, env=environment)
        devices = json.loads(answer.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    chosen = next((device for device in devices if (device["vendor"], device["product"]) == identity(pad) and device["mapping"]), None)
    return {**chosen, "port": 0} if chosen else None


def mesen_accepts(path):
    try:
        device = evdev.InputDevice(path)
    except OSError:
        return False
    kinds = device.capabilities(absinfo=False)
    device.close()
    return e.BTN_GAMEPAD in kinds.get(e.EV_KEY, []) or e.ABS_X in kinds.get(e.EV_ABS, [])


def mesen_codes(pad):
    port = 0
    for entry in os.scandir(INPUTS):
        if entry.path == pad.device.path:
            break
        port += entry.name.startswith("event") and mesen_accepts(entry.path)
    places = {name: code for code, name in pad.buttons.items() if name in ("north", "west")}
    numbers = {**MESEN_NUMBERS, **{name: MESEN_FACES[code] for name, code in places.items() if code in MESEN_FACES}}
    return {name: MESEN_FIRST_PAD + port * MESEN_NEXT_PAD + number for name, number in numbers.items()}


def input_notes(entry):
    try:
        number = os.stat(entry.path).st_rdev
        lines = (DEVICE_NOTES / f"c{os.major(number)}:{os.minor(number)}").read_text().splitlines()
        numbers = Path("/sys/class/input", entry.name, "device/id")
        identity = tuple((numbers / part).read_text().strip() for part in ("vendor", "product"))
    except OSError:
        return None
    return identity, {line[2:].partition("=")[0] for line in lines if line.startswith("E:ID_INPUT")}


def false_pads(pads):
    kinds = {}
    real = {(f"{pad.device.info.vendor:04x}", f"{pad.device.info.product:04x}") for pad in pads}
    for entry in os.scandir(INPUTS):
        if entry.name.startswith("event") and (notes := input_notes(entry)):
            kinds.setdefault(notes[0], set()).update(notes[1])
    return [
        f"0x{vendor}/0x{product}" for (vendor, product), notes in sorted(kinds.items())
        if JOYSTICK in notes and notes & DESK_DEVICES and (vendor, product) not in real
    ]
