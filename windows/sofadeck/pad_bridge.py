import ctypes
import re
from ctypes import wintypes as w

import sdl2

from .win32 import declare, user32

SONY = 0x054C
DUALSENSE = {0x0CE6, 0x0DF2}
DUALSHOCK = {0x05C4, 0x09CC, 0x0BA0}
XBOX_TYPES = {
    sdl2.SDL_CONTROLLER_TYPE_XBOX360, sdl2.SDL_CONTROLLER_TYPE_XBOXONE, sdl2.SDL_CONTROLLER_TYPE_UNKNOWN,
}
KEYBOARD_AND_MOUSE = {0, 1}
DEVICE_NAME = 0x20000007
HARDWARE = re.compile(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", re.IGNORECASE)
GUID_SIZE = 33
WINDOWS = True
MESEN_FIRST_JOYSTICK = 0x2000
MESEN_NUMBERS = {
    "up": 12, "down": 13, "right": 14, "left": 15, "west": 16, "south": 17, "east": 18, "north": 19,
    "l1": 20, "r1": 21, "select": 24, "start": 25,
}
EDEN, PLAIN, STEADY = "eden", "comum", "evdev"
STEADY_ENVIRONMENT = {}


class RawDevice(ctypes.Structure):
    _fields_ = [("handle", w.HANDLE), ("kind", w.DWORD)]


declare(user32.GetRawInputDeviceList, w.UINT, ctypes.POINTER(RawDevice), ctypes.POINTER(w.UINT), w.UINT)
declare(user32.GetRawInputDeviceInfoW, w.UINT, w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT))


def identity(pad):
    return sdl2.SDL_GameControllerGetVendor(pad.controller), sdl2.SDL_GameControllerGetProduct(pad.controller)


def rpcs3_player(pad):
    vendor, product = identity(pad)
    if vendor == SONY and product in DUALSENSE:
        handler, device = "DualSense", "DualSense Pad #1"
    elif vendor == SONY and product in DUALSHOCK:
        handler, device = "DualShock 4", "DS4 Pad #1"
    elif sdl2.SDL_GameControllerGetType(pad.controller) in XBOX_TYPES:
        position = max(0, sdl2.SDL_GameControllerGetPlayerIndex(pad.controller))
        handler, device = "XInput", f"XInput Pad #{position + 1}"
    else:
        handler, device = "SDL", f"{(sdl2.SDL_GameControllerName(pad.controller) or b'').decode(errors='replace')} 1"
    return {"handler": handler, "device": device, "buttons": {}}


def sdl_device(pad, _way):
    mapping = sdl2.SDL_GameControllerMapping(pad.controller)
    if not mapping:
        return None
    text = ctypes.create_string_buffer(GUID_SIZE)
    sdl2.SDL_JoystickGetGUIDString(sdl2.SDL_JoystickGetGUID(sdl2.SDL_GameControllerGetJoystick(pad.controller)), text, GUID_SIZE)
    guid = text.value.decode()
    joystick = sdl2.SDL_GameControllerGetJoystick(pad.controller)
    return {
        "guid": f"{guid[:4]}0000{guid[8:]}", "full_guid": guid, "port": 0, "mapping": mapping.decode(errors="replace"),
        "vendor": identity(pad)[0], "axes": sdl2.SDL_JoystickNumAxes(joystick),
        "name": (sdl2.SDL_GameControllerName(pad.controller) or b"").decode(errors="replace"),
    }


def mesen_codes(pad):
    if identity(pad)[0] != SONY:
        return {}
    return {name: MESEN_FIRST_JOYSTICK + number for name, number in MESEN_NUMBERS.items()}


def name_of(handle):
    size = w.UINT()
    user32.GetRawInputDeviceInfoW(handle, DEVICE_NAME, None, ctypes.byref(size))
    name = ctypes.create_unicode_buffer(size.value + 1)
    user32.GetRawInputDeviceInfoW(handle, DEVICE_NAME, name, ctypes.byref(size))
    return name.value


def desk_devices():
    amount = w.UINT()
    size = ctypes.sizeof(RawDevice)
    user32.GetRawInputDeviceList(None, ctypes.byref(amount), size)
    devices = (RawDevice * amount.value)()
    found = user32.GetRawInputDeviceList(devices, ctypes.byref(amount), size)
    if found > amount.value:
        return set()
    names = (HARDWARE.search(name_of(device.handle)) for device in devices[:found] if device.kind in KEYBOARD_AND_MOUSE)
    return {(int(match.group(1), 16), int(match.group(2), 16)) for match in names if match}


def false_pads(pads):
    joysticks = {
        (sdl2.SDL_JoystickGetDeviceVendor(index), sdl2.SDL_JoystickGetDeviceProduct(index))
        for index in range(sdl2.SDL_NumJoysticks()) if not sdl2.SDL_IsGameController(index)
    }
    false = joysticks & desk_devices() - {identity(pad) for pad in pads}
    return [f"0x{vendor:04x}/0x{product:04x}" for vendor, product in sorted(false)]
