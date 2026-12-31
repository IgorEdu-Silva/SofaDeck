import json
import os
import re

from . import duckstation, eden, pad_bridge, pad_profiles, pcsx2, portable, rpcs3, scanner
from .pad_files import (
    add_values, line_end, read_record, read_text, remember, section_span, section_values, with_setting, write_text, written,
)

FIRST_PAD = "SDL-0"
PAD_SOURCES = ("SDL-", "XInput-", "DInput-")
PRELOADED = "LD_PRELOAD"
IGNORED_DEVICES = "SDL_JOYSTICK_BLACKLIST_DEVICES"
DIRECTIONS = {
    "Up": "DPadUp", "Right": "DPadRight", "Down": "DPadDown", "Left": "DPadLeft",
    "LUp": "-LeftY", "LRight": "+LeftX", "LDown": "+LeftY", "LLeft": "-LeftX",
    "RUp": "-RightY", "RRight": "+RightX", "RDown": "+RightY", "RLeft": "-RightX",
}
SHARED_BINDINGS = {
    **DIRECTIONS, "Select": "Back", "Start": "Start", "L1": "LeftShoulder", "R1": "RightShoulder",
    "L2": "+LeftTrigger", "R2": "+RightTrigger", "L3": "LeftStick", "R3": "RightStick",
    "LargeMotor": "LargeMotor", "SmallMotor": "SmallMotor",
}
PCSX2_BINDINGS = {
    **SHARED_BINDINGS, "Triangle": "FaceNorth", "Circle": "FaceEast", "Cross": "FaceSouth", "Square": "FaceWest",
}
DUCKSTATION_BINDINGS = {**SHARED_BINDINGS, "Triangle": "Y", "Circle": "B", "Cross": "A", "Square": "X"}
PLAYER_ONE = re.compile(r"^Player 1 Input:.*?(?=^Player 2 Input:|\Z)", re.MULTILINE | re.DOTALL)
PLAYER_FIELD = re.compile(r'^  (Handler|Device): *"?(.*?)"?\s*$', re.MULTILINE)
ACTIVE_PROFILE = re.compile(r'^\s+global: *"?(.*?)"?\s*$', re.MULTILINE)
EMPTY_HANDLERS = {"", "Null", "Keyboard"}
EDEN_BUTTONS = {
    "a": "b", "b": "a", "x": "y", "y": "x", "lstick": "leftstick", "rstick": "rightstick", "l": "leftshoulder", "r": "rightshoulder",
    "zl": "lefttrigger", "zr": "righttrigger", "plus": "start", "minus": "back", "dleft": "dpleft", "dup": "dpup", "dright": "dpright",
    "ddown": "dpdown", "slleft": "leftshoulder", "srleft": "rightshoulder", "slright": "leftshoulder", "srright": "rightshoulder",
}
EDEN_STICKS = {"lstick": ("leftx", "lefty"), "rstick": ("rightx", "righty")}


def prepare_sections(owner, config, bindings, kind):
    text = read_text(config)
    if not text:
        return
    lines = text.splitlines()
    connected = {key for key, value in section_values(lines, "Pad1") if value.startswith(PAD_SOURCES)}
    if connected and read_record().get(owner):
        return
    absent = [(key, f"{FIRST_PAD}/{source}") for key, source in bindings.items() if key not in connected]
    if absent:
        lines = with_setting(lines, "InputSources", "SDL", "true", {"false"})
        lines = with_setting(lines, "Pad1", "Type", kind, set() if connected else {"", "none"})
        lines = add_values(lines, "Pad1", absent)
        end = line_end(text)
        write_text(config, end.join(lines) + end, owner)
    remember(owner, True)


def prepare_pcsx2(_pad):
    prepare_sections("pcsx2", pcsx2.CONFIG, PCSX2_BINDINGS, "DualShock2")


def prepare_duckstation(_pad):
    prepare_sections("duckstation", duckstation.CONFIG, DUCKSTATION_BINDINGS, "AnalogController")


def rpcs3_profile():
    active = ACTIVE_PROFILE.search(read_text(rpcs3.INPUT_CONFIGS / "active_input_configurations.yml"))
    chosen = rpcs3.INPUT_CONFIGS / "global" / f"{active.group(1) if active else 'Default'}.yml"
    return chosen if chosen.is_file() else rpcs3.INPUT_CONFIGS / "global" / "Default.yml"


def quoted(value):
    return json.dumps(value, ensure_ascii=False)


def player_block(player):
    lines = ["Player 1 Input:", f"  Handler: {quoted(player['handler'])}", f"  Device: {quoted(player['device'])}"]
    if player["buttons"]:
        lines += ["  Config:", *(f"    {name}: {quoted(source)}" for name, source in player["buttons"].items())]
    return "\n".join(lines) + "\n"


def prepare_rpcs3(pad):
    player = pad and pad_bridge.rpcs3_player(pad)
    if not player or not rpcs3.HOME.is_dir():
        return
    profile = rpcs3_profile()
    text = read_text(profile).replace("\r\n", "\n")
    current = PLAYER_ONE.search(text)
    block = player_block(player)
    if current:
        fields = dict(PLAYER_FIELD.findall(current.group()))
        if fields.get("Handler", "") not in EMPTY_HANDLERS and current.group() != read_record().get("rpcs3"):
            return
        updated = text[:current.start()] + block + text[current.end():]
    else:
        updated = block + text
    if updated != text:
        write_text(profile, updated, "rpcs3")
    remember("rpcs3", block)


def eden_source(port, guid, source):
    base = f"engine:sdl,port:{port},guid:{guid}"
    if source.startswith("b"):
        return f"{base},button:{source[1:]}"
    if source.startswith("h"):
        hat, _, direction = source[1:].partition(".")
        return f"{base},hat:{hat},direction:{pad_profiles.HAT_DIRECTIONS[direction]}" if direction in pad_profiles.HAT_DIRECTIONS else ""
    axis = pad_profiles.AXIS_INPUT.match(source)
    return f"{base},axis:{axis.group(2)},threshold:0.5,invert:{'-' if axis.group(1) == '-' else '+'}" if axis else ""


def eden_values(device):
    sources = pad_profiles.sources_of(device)
    port, guid = device["port"], device["guid"]
    values = {
        f"player_0_button_{name}": eden_source(port, guid, sources[origin])
        for name, origin in EDEN_BUTTONS.items() if origin in sources
    }
    for name, origins in EDEN_STICKS.items():
        axes = [pad_profiles.AXIS_INPUT.match(sources.get(origin, "")) for origin in origins]
        if all(axes):
            inverted = ["-" if axis.group(3) else "+" for axis in axes]
            values[f"player_0_{name}"] = (
                f"engine:sdl,port:{port},guid:{guid},axis_x:{axes[0].group(2)},axis_y:{axes[1].group(2)},"
                f"offset_x:0.000000,offset_y:0.000000,invert_x:{inverted[0]},invert_y:{inverted[1]}")
    return {key: value for key, value in values.items() if value}


def prepare_eden(pad):
    text = read_text(eden.CONFIG)
    if not pad or not text:
        return
    lines = text.splitlines()
    current = {key: value.strip('"') for key, value in section_values(lines, "Controls")}
    bound = {key: value for key, value in current.items() if key.startswith("player_0_") and "engine:sdl" in value}
    if bound and bound != read_record().get("eden"):
        return
    device = pad_bridge.sdl_device(pad, pad_bridge.EDEN)
    values = eden_values(device) if device else {}
    if not values or values == bound:
        return
    changes = {**{key: f'"{value}"' for key, value in values.items()}, **{f"{key}\\default": "false" for key in values}}
    span = section_span(lines, "Controls")
    if not span:
        return
    pending = dict(changes)
    for number in range(*span):
        key = lines[number].partition("=")[0].strip()
        if key in pending:
            lines[number] = f"{key}={pending.pop(key)}"
    lines[span[1]:span[1]] = [f"{key}={value}" for key, value in pending.items()]
    end = line_end(text)
    write_text(eden.CONFIG, end.join(lines) + end, "eden")
    remember("eden", values)


PREPARERS = {
    "pcsx2-qt": prepare_pcsx2, "org.duckstation.DuckStation": prepare_duckstation, "rpcs3": prepare_rpcs3,
    "dev.eden_emu.eden": prepare_eden,
}


def configure(app, pad):
    key = scanner.emulator_key(app.id, app.command)
    written.clear()
    if key in PREPARERS:
        PREPARERS[key](pad)
    elif key in pad_profiles.PREPARERS and pad:
        pad_profiles.PREPARERS[key](portable.pad_folder(key, app), pad)
    return bool(written)


def extra_environment(app):
    return pad_profiles.environment(scanner.emulator_key(app.id, app.command))


def environment(pads, extra):
    ignored = pad_bridge.false_pads(pads)
    if not ignored and not extra:
        return None
    chosen = [os.environ[IGNORED_DEVICES]] if os.environ.get(IGNORED_DEVICES) else []
    blocked = {IGNORED_DEVICES: ",".join([*chosen, *ignored])} if ignored else {}
    if os.environ.get(PRELOADED) and PRELOADED in extra:
        extra = {**extra, PRELOADED: f"{extra[PRELOADED]} {os.environ[PRELOADED]}"}
    return {**os.environ, **extra, **blocked}
