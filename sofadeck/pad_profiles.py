import json
import re

from . import pad_bridge
from .pad_files import (
    add_values, line_end, read_record, read_text, remember, replace_value, section_span, section_values, write_text,
)

HAT_DIRECTIONS = {"1": "up", "2": "right", "4": "down", "8": "left"}
AXIS_INPUT = re.compile(r"^([+-]?)a(\d+)(~?)$")
NINTENDO = 0x057E
DOLPHIN_DESK = ("XInput2/", "DInput/0/Keyboard", "Quartz/")
DOLPHIN_LETTERS = {"A": "A", "B": "B", "X": "X", "Y": "Y"}
DOLPHIN_SWAPPED = {"A": "B", "B": "A", "X": "Y", "Y": "X"}
GAMECUBE = {
    "Buttons/Z": "`Shoulder R`", "Buttons/Start": "`Start`",
    "Main Stick/Up": "`Left Y+`", "Main Stick/Down": "`Left Y-`", "Main Stick/Left": "`Left X-`", "Main Stick/Right": "`Left X+`",
    "Main Stick/Calibration": "100.00",
    "C-Stick/Up": "`Right Y+`", "C-Stick/Down": "`Right Y-`", "C-Stick/Left": "`Right X-`", "C-Stick/Right": "`Right X+`",
    "C-Stick/Calibration": "100.00",
    "Triggers/L": "`Trigger L`", "Triggers/R": "`Trigger R`", "Triggers/L-Analog": "`Trigger L`", "Triggers/R-Analog": "`Trigger R`",
    "D-Pad/Up": "`Pad N`", "D-Pad/Down": "`Pad S`", "D-Pad/Left": "`Pad W`", "D-Pad/Right": "`Pad E`",
    "Rumble/Motor": "`Motor L` | `Motor R`",
}
WII_REMOTE = {
    "Source": "1", "Buttons/A": "`Button A`", "Buttons/B": "`Trigger R`", "Buttons/1": "`Button X`", "Buttons/2": "`Button Y`",
    "Buttons/-": "`Back`", "Buttons/+": "`Start`", "Buttons/Home": "`Thumb L`",
    "D-Pad/Up": "`Pad N`", "D-Pad/Down": "`Pad S`", "D-Pad/Left": "`Pad W`", "D-Pad/Right": "`Pad E`",
    "IR/Up": "`Right Y+`", "IR/Down": "`Right Y-`", "IR/Left": "`Right X-`", "IR/Right": "`Right X+`",
    "IR/Relative Input": "True", "IR/Recenter": "`Thumb R`",
    "Shake/X": "`Shoulder R`", "Shake/Y": "`Shoulder R`", "Shake/Z": "`Shoulder R`",
    "Extension": "Nunchuk", "Nunchuk/Buttons/C": "`Shoulder L`", "Nunchuk/Buttons/Z": "`Trigger L`",
    "Nunchuk/Stick/Up": "`Left Y+`", "Nunchuk/Stick/Down": "`Left Y-`", "Nunchuk/Stick/Left": "`Left X-`", "Nunchuk/Stick/Right": "`Left X+`",
    "Nunchuk/Stick/Calibration": "100.00", "Rumble/Motor": "`Motor L` | `Motor R`",
}
CEMU_FACES = {1: 1, 2: 0, 3: 3, 4: 2}
CEMU_FACES_BY_LETTER = {1: 0, 2: 1, 3: 2, 4: 3}
CEMU_BUTTONS = {
    5: 9, 6: 10, 7: 42, 8: 43, 9: 6, 10: 4, 11: 11, 12: 12, 13: 13, 14: 14, 15: 7, 16: 8,
    17: 45, 18: 39, 19: 44, 20: 38, 21: 47, 22: 41, 23: 46, 24: 40,
}
CEMU_UUID = re.compile(r"<uuid>(.*?)</uuid>")
CEMU_API = re.compile(r"<api>(.*?)</api>")
CEMU_ENTRY = re.compile(r"<mapping>(\d+)</mapping>\s*<button>(\d+)</button>")
FACES = {"a": "b", "b": "a", "x": "y", "y": "x"}
AZAHAR_BUTTONS = {
    **FACES, "up": "dpup", "down": "dpdown", "left": "dpleft", "right": "dpright", "l": "leftshoulder", "r": "rightshoulder",
    "start": "start", "select": "back", "zl": "lefttrigger", "zr": "righttrigger",
}
AZAHAR_STICKS = {"circle_pad": ("leftx", "lefty"), "c_stick": ("rightx", "righty")}
MELONDS_BUTTONS = {
    "A": "b", "B": "a", "X": "y", "Y": "x", "L": "leftshoulder", "R": "rightshoulder", "Start": "start", "Select": "back",
    "Up": "dpup", "Down": "dpdown", "Left": "dpleft", "Right": "dpright",
}
MELONDS_STICK = {"Up": ("lefty", 1), "Down": ("lefty", 0), "Left": ("leftx", 1), "Right": ("leftx", 0)}
NO_BUTTON = 0xFFFF
SNES9X_HATS = {"1": (0, "+"), "4": (0, "-"), "8": (1, "-"), "2": (1, "+")}
SNES9X_WINDOWS = {
    "sony": {"A": 2, "B": 1, "X": 3, "Y": 0, "L": 4, "R": 5, "Select": 8, "Start": 9},
    "xbox": {"A": 1, "B": 0, "X": 3, "Y": 2, "L": 4, "R": 5, "Select": 6, "Start": 7},
}
RMG_SECTION = "Rosalie's Mupen GUI - Input Plugin Profile 0"
RMG_PROFILE = {
    "PluggedIn": "True", "DeviceType": "2", "DeviceName": '"Automatic"', "DeviceNum": "0", "Deadzone": "9", "Sensitivity": "100",
    "Pak": "0", "RemoveDuplicateMappings": "True", "FilterEventsForButtons": "True", "FilterEventsForAxis": "True",
}
BUTTON, AXIS = 0, 1
RMG_BUTTONS = {
    "A": (BUTTON, 0, 0, "a"), "B": (BUTTON, 2, 0, "x"), "Start": (BUTTON, 6, 0, "start"),
    "DpadUp": (BUTTON, 11, 0, "dpup"), "DpadDown": (BUTTON, 12, 0, "dpdown"),
    "DpadLeft": (BUTTON, 13, 0, "dpleft"), "DpadRight": (BUTTON, 14, 0, "dpright"),
    "CButtonUp": (AXIS, 3, 0, "righty-"), "CButtonDown": (AXIS, 3, 1, "righty+"),
    "CButtonLeft": (AXIS, 2, 0, "rightx-"), "CButtonRight": (AXIS, 2, 1, "rightx+"),
    "LeftTrigger": (BUTTON, 9, 0, "leftshoulder"), "RightTrigger": (BUTTON, 10, 0, "rightshoulder"), "ZTrigger": (AXIS, 4, 1, "lefttrigger+"),
    "AnalogStickUp": (AXIS, 1, 0, "lefty-"), "AnalogStickDown": (AXIS, 1, 1, "lefty+"),
    "AnalogStickLeft": (AXIS, 0, 0, "leftx-"), "AnalogStickRight": (AXIS, 0, 1, "leftx+"),
}
MESEN_PORTS = {
    "Nes": "Port1", "Snes": "Port1", "Gameboy": "Controller", "Gba": "Controller", "PcEngine": "Port1", "Sms": "Port1",
}
MESEN_KEYS = {
    "A": "east", "B": "south", "Select": "select", "Start": "start", "Up": "up", "Down": "down", "Left": "left", "Right": "right",
}
MESEN_MORE_KEYS = {"X": "north", "Y": "west", "L": "l1", "R": "r1"}
MESEN_WIDE = {"Snes", "Gba"}
MESEN_SLOT = "Mapping4"
MESEN_FIRST_RUN = {"ConfigUpgrade": 1}
MESEN_FIRST_PAD_KEY = 0x1000
RETROARCH_DEVICE = "input_player1_reserved_device"
RETROARCH_KIND = "input_player1_device_reservation_type"


def sources_of(device):
    return dict(part.split(":", 1) for part in device["mapping"].split(",") if ":" in part)


def with_values(lines, section, values, separator=" = "):
    present = dict(section_values(lines, section))
    for key, value in values.items():
        if key in present:
            lines = replace_value(lines, section, key, value, separator)
    absent = [(key, value) for key, value in values.items() if key not in present]
    return add_values(lines, section, absent, separator) if absent else lines


def save_lines(path, text, lines, owner):
    end = line_end(text)
    write_text(path, end.join(lines) + end, owner)


def dolphin_letters(pad):
    letters = DOLPHIN_SWAPPED if pad.family == "nintendo" else DOLPHIN_LETTERS
    return {f"Buttons/{letter}": f"`Button {source}`" for letter, source in letters.items()}


def dolphin_values(section, pad):
    return {**dolphin_letters(pad), **GAMECUBE} if section == "GCPad1" else WII_REMOTE


def prepare_dolphin(folder, pad):
    device = pad_bridge.sdl_device(pad, pad_bridge.PLAIN)
    if not device:
        return
    name = f"SDL/0/{device['name']}"
    done = read_record().get("dolphin", {})
    for file, section in (("GCPadNew.ini", "GCPad1"), ("WiimoteNew.ini", "Wiimote1")):
        path = folder / file
        text = read_text(path)
        lines = text.splitlines()
        chosen = dict(section_values(lines, section)).get("Device", "")
        ours = bool(chosen) and chosen == done.get("device")
        if ours and (name, pad.family) == (chosen, done.get("family")):
            continue
        if not ours and chosen and not chosen.startswith(DOLPHIN_DESK):
            continue
        if ours:
            letters = dolphin_letters(pad) if section == "GCPad1" and pad.family != done.get("family") else {}
            lines = with_values(lines, section, {"Device": name, **letters})
        else:
            span = section_span(lines, section)
            if span:
                lines = lines[:span[0]] + lines[span[1]:]
            lines = with_values(lines, section, {"Device": name, **dolphin_values(section, pad)})
        save_lines(path, text, lines, "dolphin")
    remember("dolphin", {"device": name, "family": pad.family})


def cemu_profile(uuid, name, pairs):
    zones = "".join(
        f"\n\t\t<{zone}>\n\t\t\t<deadzone>0.25</deadzone>\n\t\t\t<range>1</range>\n\t\t</{zone}>" for zone in ("axis", "rotation", "trigger"))
    entries = "".join(
        f"\n\t\t\t<entry>\n\t\t\t\t<mapping>{target}</mapping>\n\t\t\t\t<button>{source}</button>\n\t\t\t</entry>" for target, source in pairs)
    shown = name.replace("&", "&amp;").replace("<", "&lt;")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<emulated_controller>\n\t<type>Wii U GamePad</type>\n\t<controller>\n'
        f"\t\t<api>SDLController</api>\n\t\t<uuid>{uuid}</uuid>\n\t\t<display_name>{shown}</display_name>\n\t\t<rumble>1</rumble>{zones}\n"
        f"\t\t<mappings>{entries}\n\t\t</mappings>\n\t</controller>\n</emulated_controller>\n")


def prepare_cemu(folder, pad):
    path = folder / "controllerProfiles" / "controller0.xml"
    text = read_text(path)
    present = [*CEMU_UUID.findall(text), sorted([int(target), int(source)] for target, source in CEMU_ENTRY.findall(text))]
    if set(CEMU_API.findall(text)) - {"Keyboard"} and present != read_record().get("cemu"):
        return
    device = pad_bridge.sdl_device(pad, pad_bridge.STEADY)
    if not device:
        return
    faces = CEMU_FACES_BY_LETTER if device["vendor"] == NINTENDO else CEMU_FACES
    uuid = f"0_{device['full_guid']}"
    pairs = sorted([target, source] for target, source in {**faces, **CEMU_BUTTONS}.items())
    if present != [uuid, pairs]:
        write_text(path, cemu_profile(uuid, device["name"], pairs), "cemu")
        remember("cemu", [uuid, pairs])


def azahar_source(base, source):
    if source.startswith("b"):
        return f"{base},button:{source[1:]}"
    if source.startswith("h"):
        hat, _, direction = source[1:].partition(".")
        return f"{base},hat:{hat},direction:{HAT_DIRECTIONS[direction]}" if direction in HAT_DIRECTIONS else ""
    axis = AXIS_INPUT.match(source)
    return f"{base},axis:{axis.group(2)},direction:{axis.group(1) or '+'},threshold:0.5" if axis else ""


def azahar_values(device, prefix):
    sources = sources_of(device)
    base = f"engine:sdl,guid:{device['full_guid']},port:0"
    values = {f"{prefix}button_{name}": azahar_source(base, sources[origin]) for name, origin in AZAHAR_BUTTONS.items() if origin in sources}
    for name, origins in AZAHAR_STICKS.items():
        axes = [AXIS_INPUT.match(sources.get(origin, "")) for origin in origins]
        if all(axes):
            values[f"{prefix}{name}"] = f"{base},axis_x:{axes[0].group(2)},axis_y:{axes[1].group(2)}"
    return {key: value for key, value in values.items() if value}


def prepare_azahar(folder, pad):
    path = folder / "qt-config.ini"
    text = read_text(path)
    lines = text.splitlines()
    current = {key: value.strip('"') for key, value in section_values(lines, "Controls")}
    profile = int(current["profile"]) + 1 if current.get("profile", "").isdigit() else 1
    prefix = f"profiles\\{profile}\\"
    bound = {key: value for key, value in current.items() if key.startswith(prefix) and "engine:sdl" in value}
    if bound and bound != read_record().get("azahar"):
        return
    device = pad_bridge.sdl_device(pad, pad_bridge.STEADY)
    values = azahar_values(device, prefix) if device else {}
    if not values or values == bound:
        return
    changes = {**{key: f'"{value}"' for key, value in values.items()}, **{f"{key}\\default": "false" for key in values}}
    if "profiles\\size" not in current:
        changes["profiles\\size"] = "1"
    save_lines(path, text, with_values(lines, "Controls", changes, "="), "azahar")
    remember("azahar", values)


def melonds_code(source, stick):
    if source.startswith("b"):
        button = int(source[1:])
    elif source.startswith("h"):
        hat, _, direction = source[1:].partition(".")
        button = 0x100 | int(hat) << 4 | int(direction)
    else:
        button = NO_BUTTON
        stick = stick or (source, 0)
    axis = AXIS_INPUT.match(stick[0]) if stick else None
    if axis:
        return 0x10000 | int(axis.group(2)) << 24 | stick[1] << 20 | button
    return button if button != NO_BUTTON else -1


def melonds_values(device):
    sources = sources_of(device)
    values = {}
    for name, origin in MELONDS_BUTTONS.items():
        if origin in sources:
            axis, side = MELONDS_STICK.get(name, ("", 0))
            values[name] = str(melonds_code(sources[origin], (sources[axis], side) if axis in sources else None))
    return values


def prepare_melonds(folder, pad):
    path = folder / "melonDS.toml"
    text = read_text(path)
    lines = text.splitlines()
    present = dict(section_values(lines, "Instance0.Joystick"))
    bound = {key: present[key] for key in MELONDS_BUTTONS if present.get(key, "-1") != "-1"}
    if bound and bound != read_record().get("melonds"):
        return
    device = pad_bridge.sdl_device(pad, pad_bridge.STEADY)
    values = melonds_values(device) if device else {}
    if values and values != bound:
        if not section_span(lines, "Instance0"):
            lines = add_values(lines, "Instance0", [])
        save_lines(path, text, with_values(lines, "Instance0.Joystick", values), "melonds")
        remember("melonds", values)


def snes9x_source(source, axes):
    if source.startswith("b"):
        return f"Joystick 1 Button {source[1:]}"
    if source.startswith("h"):
        hat, _, direction = source[1:].partition(".")
        place, side = SNES9X_HATS[direction]
        return f"Joystick 1 Axis {axes + int(hat) * 2 + place} {side} 50%"
    axis = AXIS_INPUT.match(source)
    return f"Joystick 1 Axis {axis.group(2)} {axis.group(1) or '+'} 50%" if axis else "Unset"


def snes9x_sections(pad):
    if pad_bridge.WINDOWS:
        buttons = SNES9X_WINDOWS.get(pad.detected)
        if not buttons:
            return "", {}
        values = {f"Joypad1:{name}": f"(J0)Button {number}" for name, number in buttons.items()}
        return "Controls\\Win", {**values, **{f"Joypad1:{side}": f"(J0)POV {side}" for side in ("Up", "Down", "Left", "Right")}}
    device = pad_bridge.sdl_device(pad, pad_bridge.STEADY)
    sources = sources_of(device) if device else {}
    return "Joypad 0", {
        name: snes9x_source(sources[origin], device["axes"]) for name, origin in MELONDS_BUTTONS.items() if origin in sources
    }


def prepare_snes9x(folder, pad):
    path = folder / "snes9x.conf"
    text = read_text(path)
    lines = text.splitlines()
    section, values = snes9x_sections(pad)
    present = dict(section_values(lines, section)) if values else {}
    bound = {key: present[key] for key in values if present.get(key, "").startswith(("Joystick", "(J"))}
    if not values or values == bound or (bound and bound != read_record().get("snes9x")):
        return
    save_lines(path, text, with_values(lines, section, values), "snes9x")
    remember("snes9x", values)


def prepare_retroarch(folder, pad):
    if not pad_bridge.false_pads([pad]):
        return
    path = folder / "retroarch.cfg"
    text = read_text(path)
    lines = text.splitlines()
    present = {key.strip(): value.strip().strip('"') for key, mark, value in (line.partition("=") for line in lines) if mark}
    chosen = present.get(RETROARCH_DEVICE, "")
    vendor, product = pad_bridge.identity(pad)
    wanted = f"{vendor:04x}:{product:04x}"
    if chosen == wanted or (chosen and chosen != read_record().get("retroarch")):
        return
    kept = [line for line in lines if line.partition("=")[0].strip() not in (RETROARCH_DEVICE, RETROARCH_KIND)]
    save_lines(path, text, [*kept, f'{RETROARCH_DEVICE} = "{wanted}"', f'{RETROARCH_KIND} = "1"'], "retroarch")
    remember("retroarch", wanted)


def prepare_rmg(folder, _pad):
    path = folder / "mupen64plus.cfg"
    text = read_text(path)
    lines = text.splitlines()
    if section_span(lines, RMG_SECTION):
        return
    values = dict(RMG_PROFILE)
    for name, (kind, number, positive, shown) in RMG_BUTTONS.items():
        values |= {
            f"{name}_InputType": f'"{kind}"', f"{name}_Name": f'"{shown}"', f"{name}_Data": f'"{number}"', f"{name}_ExtraData": f'"{positive}"'}
    save_lines(path, text, add_values(lines, RMG_SECTION, list(values.items())), "rmg")
    remember("rmg", True)


def mesen_mapping(console, codes):
    keys = {**MESEN_KEYS, **MESEN_MORE_KEYS} if console in MESEN_WIDE else MESEN_KEYS
    return {key: codes[name] for key, name in keys.items() if name in codes}


def pad_keys(mapping):
    return {
        key: value for key, value in (mapping or {}).items()
        if isinstance(value, int) and value >= MESEN_FIRST_PAD_KEY
    }


def prepare_mesen(folder, pad):
    codes = pad_bridge.mesen_codes(pad)
    path = folder / "settings.json"
    text = read_text(path)
    try:
        settings = json.loads(text.removeprefix("\ufeff")) if text else dict(MESEN_FIRST_RUN)
    except ValueError:
        return
    done = read_record().get("mesen", {})
    chosen = {}
    for console, port in MESEN_PORTS.items():
        controller = settings.setdefault(console, {}).setdefault(port, {})
        current = pad_keys(controller.get(MESEN_SLOT))
        others = {code for slot in ("Mapping1", "Mapping2", "Mapping3") for code in pad_keys(controller.get(slot)).values()}
        wanted = mesen_mapping(console, codes)
        if (current and current != done.get(console)) or (not current and others & set(wanted.values())):
            continue
        chosen[console] = wanted
        controller[MESEN_SLOT] = {**(controller.get(MESEN_SLOT) or {}), **dict.fromkeys(current, 0), **wanted}
    if codes and chosen and chosen != done:
        write_text(path, json.dumps(settings, ensure_ascii=False, indent=2), "mesen")
        remember("mesen", chosen)


PREPARERS = {
    "dolphin-emu": prepare_dolphin, "cemu": prepare_cemu, "azahar": prepare_azahar, "melonds": prepare_melonds,
    "snes9x": prepare_snes9x, "retroarch": prepare_retroarch, "rmg": prepare_rmg, "mesen": prepare_mesen,
}
PROGRAM_ENVIRONMENT = {"mesen": {"LD_PRELOAD": "libstdc++.so.6"}}
STEADY_NUMBERS = {"cemu", "azahar", "melonds", "snes9x"}


def environment(key):
    steady = pad_bridge.STEADY_ENVIRONMENT if key in STEADY_NUMBERS and read_record().get(key) else {}
    return {**steady, **PROGRAM_ENVIRONMENT.get(key, {})}
