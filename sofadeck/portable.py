from pathlib import Path

from . import duckstation, eden, pcsx2, rpcs3
from .paths import CACHE_HOME, CONFIG_HOME, DATA_HOME

WINDOWS = False
RUNNERS = {"env", "flatpak", "wine"}


def program_of(app):
    return Path(next((part for part in app.command if part not in RUNNERS and "=" not in part), app.command[0]))


def config_home(program):
    beside = (Path(f"{program}.config"), Path(f"{program}.home/.config"))
    return next((folder for folder in beside if folder.is_dir()), CONFIG_HOME)


def data_home(program):
    beside = Path(f"{program}.home/.local/share")
    return beside if beside.is_dir() else DATA_HOME


def has_any(folder, *names):
    return any((folder / name).is_file() for name in names)


def locate_pcsx2(program):
    portable = has_any(program.parent, "portable.ini", "portable.txt")
    pcsx2.HOME = program.parent if portable else config_home(program) / "PCSX2"
    pcsx2.CONFIG = pcsx2.HOME / "inis/PCSX2.ini"


def locate_duckstation(program):
    portable = has_any(program.parent, "portable.txt", "settings.ini")
    duckstation.HOME = program.parent if portable else data_home(program) / "duckstation"
    duckstation.CONFIG = duckstation.HOME / "settings.ini"


def locate_rpcs3(program):
    rpcs3.HOME = config_home(program) / "rpcs3"
    rpcs3.GAMES = rpcs3.HOME / "games.yml"
    rpcs3.HARD_DRIVE = rpcs3.HOME / "dev_hdd0"
    rpcs3.INPUT_CONFIGS = rpcs3.HOME / "input_configs"


def locate_eden(program):
    portable = program.parent / "user"
    eden.CONFIG = portable / "config/qt-config.ini" if portable.is_dir() else config_home(program) / "eden/qt-config.ini"


LOCATORS = {
    "pcsx2-qt": locate_pcsx2, "org.duckstation.DuckStation": locate_duckstation, "rpcs3": locate_rpcs3, "dev.eden_emu.eden": locate_eden,
}


def locate(apps):
    for app_id, locator in LOCATORS.items():
        if app_id in apps:
            locator(Path(apps[app_id].command[0]))


def dolphin_folder(program, settings):
    old = Path.home() / ".dolphin-emu"
    if has_any(program.parent, "portable.txt"):
        return program.parent / "User/Config"
    return old / "Config" if old.is_dir() else settings / "dolphin-emu"


def portable_or(program, name, folder):
    beside = program.parent / name
    return beside if beside.is_dir() else folder


PAD_FOLDERS = {
    "dolphin-emu": dolphin_folder,
    "cemu": lambda program, settings: portable_or(program, "portable", settings / "Cemu"),
    "azahar": lambda program, settings: portable_or(program, "user/config", settings / "azahar-emu"),
    "melonds": lambda program, settings: portable_or(program, "portable", settings / "melonDS"),
    "snes9x": lambda _program, settings: settings / "snes9x",
    "retroarch": lambda _program, settings: settings / "retroarch",
    "rmg": lambda _program, settings: settings / "RMG",
    "mesen": lambda program, settings: program.parent if has_any(program.parent, "settings.json") else settings / "Mesen2",
    "mgba": lambda program, settings: program.parent if has_any(program.parent, "portable.ini") else settings / "mgba",
    "vita3k": lambda program, settings: portable_or(program, "portable", settings / "Vita3K"),
    "xenia": lambda program, _settings: program.parent if has_any(program.parent, "portable.txt") else data_home(program) / "Xenia",
}
DATA_NAMES = {"dolphin-emu": "dolphin-emu", "cemu": "Cemu", "azahar": "azahar-emu", "rmg": "RMG", "vita3k": "Vita3K/Vita3K"}
OLD_DOLPHIN = ".dolphin-emu"


def contained(app, name):
    return Path.home() / ".var/app" / app.id / name


def pad_folder(key, app):
    program = program_of(app)
    settings = contained(app, "config")
    return PAD_FOLDERS[key](program, settings if settings.is_dir() else config_home(program))


def own_root(key, app):
    folder = pad_folder(key, app)
    parent = program_of(app).parent
    if folder.is_relative_to(parent) and not folder.is_relative_to(config_home(program_of(app))):
        return folder.parent if folder.name.lower() == "config" else folder
    return folder.parent if folder.parent.name == OLD_DOLPHIN else None


def data_folder(key, app):
    data = contained(app, "data")
    return own_root(key, app) or (data if data.is_dir() else data_home(program_of(app))) / DATA_NAMES[key]


def cache_folder(key, app):
    root = own_root(key, app)
    cache = contained(app, "cache")
    return root / "Cache" if root else (cache if cache.is_dir() else CACHE_HOME) / DATA_NAMES[key]
