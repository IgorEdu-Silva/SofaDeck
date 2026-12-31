import os
import re
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from . import duckstation, eden, pcsx2, registry, rpcs3
from .paths import CONFIG_HOME, DATA_HOME

EMULATOR_FOLDER = "$(EmulatorDir)"
DRIVE = re.compile(r'^"?(/dev_hdd0/|\$\(EmulatorDir\))"?:\s*(.*)$')
ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]|^\\\\")


def _text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _documents():
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))


def _has_any(folder, *names):
    return any((folder / name).is_file() for name in names)


def locate_pcsx2(program):
    portable = _has_any(program, "portable.ini", "portable.txt")
    pcsx2.HOME = program / _text(program / "portable.txt").strip() if portable else _documents() / "PCSX2"
    pcsx2.CONFIG = pcsx2.HOME / "inis/PCSX2.ini"


def locate_duckstation(program):
    legacy = _documents() / "DuckStation"
    if _has_any(program, "portable.txt", "settings.ini"):
        duckstation.HOME = program
    else:
        duckstation.HOME = legacy if legacy.is_dir() else DATA_HOME / "DuckStation"
    duckstation.CONFIG = duckstation.HOME / "settings.ini"


def _rpcs3_home(program):
    if (program / "portable").is_dir():
        return program / "portable"
    return Path(os.environ.get("RPCS3_CONFIG_DIR") or program)


def locate_rpcs3(program):
    home = _rpcs3_home(program)
    config = home / "config"
    chosen = {
        match.group(1): match.group(2).strip().strip("\"'")
        for match in map(DRIVE.match, _text(config / "vfs.yml").splitlines()) if match
    }
    root = chosen.get(EMULATOR_FOLDER) or f"{home}/"
    rpcs3.HOME = home
    rpcs3.INPUT_CONFIGS = config / "input_configs"
    rpcs3.GAMES = config / "games.yml" if (config / "games.yml").is_file() else home / "games.yml"
    rpcs3.HARD_DRIVE = Path((chosen.get("/dev_hdd0/") or f"{EMULATOR_FOLDER}dev_hdd0/").replace(EMULATOR_FOLDER, root))


def locate_eden(program):
    portable = program / "user"
    eden.CONFIG = (portable if portable.is_dir() else CONFIG_HOME / "eden") / "config/qt-config.ini"


LOCATORS = {
    "pcsx2-qt": locate_pcsx2,
    "org.duckstation.DuckStation": locate_duckstation,
    "rpcs3": locate_rpcs3,
    "dev.eden_emu.eden": locate_eden,
}


def locate(apps):
    for app_id, locator in LOCATORS.items():
        if app_id in apps:
            locator(Path(apps[app_id].command[0]).parent)


def eden_folders(_config=None):
    folders = {}
    for line in _text(eden.CONFIG).splitlines():
        if match := eden.FOLDER.match(line):
            number, key, value = match.groups()
            folders.setdefault(number, {})[key] = value.strip().strip('"').replace("\\\\", "\\")
    return [
        (Path(folder["path"]), folder.get("deep_scan") == "true") for folder in folders.values()
        if ABSOLUTE.match(folder.get("path", ""))
    ]


def dolphin_folder(program):
    chosen = registry.read(registry.winreg.HKEY_CURRENT_USER, r"Software\Dolphin Emulator", "UserConfigPath")
    documents = _documents() / "Dolphin Emulator"
    if _has_any(program, "portable.txt"):
        return program / "User/Config"
    return Path(chosen or (documents if documents.is_dir() else CONFIG_HOME / "Dolphin Emulator")) / "Config"


def cemu_folder(program):
    if (program / "portable").is_dir():
        return program / "portable"
    return program if _has_any(program, "settings.xml") else CONFIG_HOME / "Cemu"


def azahar_folder(program):
    portable = program / "user"
    return (portable if portable.is_dir() else CONFIG_HOME / "Azahar") / "config"


def melonds_folder(program):
    return program / "portable" if (program / "portable").is_dir() else program


def rmg_folder(program):
    if _has_any(program, "portable.txt", "Config/mupen64plus.cfg"):
        return program / "Config"
    return CONFIG_HOME / "RMG" / "Config"


def mesen_folder(program):
    return program if _has_any(program, "settings.json") else _documents() / "Mesen2"


def vita3k_folder(program):
    if (program / "portable").is_dir():
        return program / "portable"
    return program


def xenia_folder(program):
    return program


def mgba_folder(program):
    return program if _has_any(program, "portable.ini") else CONFIG_HOME / "mGBA"


PAD_FOLDERS = {
    "dolphin-emu": dolphin_folder, "cemu": cemu_folder, "azahar": azahar_folder, "melonds": melonds_folder,
    "snes9x": lambda program: program, "retroarch": lambda program: program, "rmg": rmg_folder, "mesen": mesen_folder,
    "vita3k": vita3k_folder, "xenia": xenia_folder, "mgba": mgba_folder,
}


def pad_folder(key, app):
    return PAD_FOLDERS[key](Path(app.command[0]).parent)


def data_folder(key, app):
    folder = pad_folder(key, app)
    if key == "vita3k" and folder == Path(app.command[0]).parent:
        return CONFIG_HOME / "Vita3K/Vita3K"
    return folder.parent if folder.name.lower() == "config" else folder


def cache_folder(key, app):
    return data_folder(key, app) / "Cache"
