from pathlib import Path

from . import duckstation, eden, pcsx2, rpcs3
from .paths import CONFIG_HOME, DATA_HOME


def config_home(program):
    beside = Path(f"{program}.config")
    return beside if beside.is_dir() else CONFIG_HOME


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
