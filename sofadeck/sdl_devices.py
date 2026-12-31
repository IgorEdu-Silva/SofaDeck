import ctypes
import json
import sys

EDEN = "eden"
LIBRARY = "libSDL3.so.0"
JOYSTICK_AND_GAMEPAD = 0x200 | 0x2000
HINTS = {
    b"SDL_NO_SIGNAL_HANDLERS": b"1", b"SDL_JOYSTICK_HIDAPI_STEAM": b"1", b"SDL_JOYSTICK_HIDAPI_JOY_CONS": b"1",
    b"SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS": b"0", b"SDL_JOYSTICK_HIDAPI_VERTICAL_JOY_CONS": b"1",
    b"SDL_JOYSTICK_HIDAPI_SWITCH": b"1", b"SDL_JOYSTICK_HIDAPI_XBOX": b"0",
}


class Guid(ctypes.Structure):
    _fields_ = [("data", ctypes.c_uint8 * 16)]


def described(sdl, identifier):
    guid = bytes(sdl.SDL_GetJoystickGUIDForID(identifier).data)
    mapping = sdl.SDL_GetGamepadMappingForID(identifier)
    opened = sdl.SDL_OpenJoystick(identifier)
    axes = sdl.SDL_GetNumJoystickAxes(opened) if opened else 0
    if opened:
        sdl.SDL_CloseJoystick(opened)
    return {
        "name": (sdl.SDL_GetGamepadNameForID(identifier) or b"").decode(errors="replace"), "axes": axes, "full_guid": guid.hex(),
        "guid": (guid[:2] + bytes(2) + guid[4:]).hex(), "mapping": (mapping or b"").decode(errors="replace"),
        "vendor": sdl.SDL_GetJoystickVendorForID(identifier), "product": sdl.SDL_GetJoystickProductForID(identifier),
    }


def devices(way):
    sdl = ctypes.CDLL(LIBRARY)
    sdl.SDL_SetHint.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    sdl.SDL_GetGamepads.restype = ctypes.POINTER(ctypes.c_uint32)
    sdl.SDL_GetJoystickGUIDForID.restype = Guid
    sdl.SDL_GetGamepadMappingForID.restype = ctypes.c_char_p
    sdl.SDL_GetGamepadNameForID.restype = ctypes.c_char_p
    sdl.SDL_OpenJoystick.restype = ctypes.c_void_p
    sdl.SDL_GetNumJoystickAxes.argtypes = [ctypes.c_void_p]
    sdl.SDL_CloseJoystick.argtypes = [ctypes.c_void_p]
    sdl.SDL_GetJoystickVendorForID.restype = ctypes.c_uint16
    sdl.SDL_GetJoystickProductForID.restype = ctypes.c_uint16
    sdl.SDL_Init.restype = ctypes.c_bool
    hints = HINTS if way == EDEN else {b"SDL_NO_SIGNAL_HANDLERS": b"1"}
    for name, value in hints.items():
        sdl.SDL_SetHint(name, value)
    if not sdl.SDL_Init(JOYSTICK_AND_GAMEPAD):
        return []
    amount = ctypes.c_int()
    identifiers = sdl.SDL_GetGamepads(ctypes.byref(amount))
    found = [described(sdl, identifiers[number]) for number in range(amount.value)]
    sdl.SDL_Quit()
    return found


if __name__ == "__main__":
    print(json.dumps(devices(sys.argv[1])))
