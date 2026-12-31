import shutil
from getpass import getuser
from pathlib import Path

from PySide6.QtGui import QIcon

from . import program_icon
from .paths import DATA_HOME

DRIVES = ("/mnt", "/media", f"/media/{getuser()}", f"/run/media/{getuser()}")
FLATPAK_PROGRAMS = (Path("/var/lib/flatpak/exports/bin"), DATA_HOME / "flatpak/exports/bin")
COMMANDS = {
    "steam": ("steam",),
    "com.heroicgameslauncher.hgl": ("heroic", "com.heroicgameslauncher.hgl"),
    "net.lutris.Lutris": ("lutris", "net.lutris.Lutris"),
    "recomplauncher": ("recomplauncher",),
    "itch": ("itch", "io.itch.itch"),
    "org.duckstation.DuckStation": ("duckstation-qt",),
    "pcsx2-qt": ("pcsx2-qt",),
    "rpcs3": ("rpcs3",),
    "shadps4": ("shadps4",),
    "dev.eden_emu.eden": ("eden",),
}
RUN_BY_LINUX = {"steam", "com.heroicgameslauncher.hgl", "net.lutris.Lutris", "recomplauncher", "itch", "playnite"}
WINE_HOME = DATA_HOME / "sofadeck" / "wine"
USER_WINE = Path.home() / ".wine"
VIRTUAL_DRIVE = "drive_c"
DEFAULT_ICON = "input-gaming"


def drives():
    found = {}
    for place in DRIVES:
        try:
            folders = sorted(Path(place).iterdir(), key=lambda path: path.name.lower())
        except OSError:
            continue
        found.update({path: path.name for path in folders if str(path) not in DRIVES and path.is_dir()})
    return found


def sweep_roots():
    return [Path.home(), Path.home() / ".local/bin", Path("/opt"), *drives()]


def commands(group):
    for key in group:
        for name in COMMANDS.get(key, ()):
            exported = next((folder / name for folder in FLATPAK_PROGRAMS if (folder / name).exists()), None)
            path = shutil.which(name) or exported
            if path:
                yield key, Path(path)


def program_folders():
    drive = USER_WINE / VIRTUAL_DRIVE
    return [drive / "Program Files", drive / "Program Files (x86)"]


def wine_home_of(path):
    return next((parent.parent for parent in path.parents if parent.name == VIRTUAL_DRIVE), None)


def accepts(key, path, group):
    if path.suffix.lower() != ".exe":
        return key != "steam"
    if not shutil.which("wine"):
        return False
    return group == "emuladores" or (key not in RUN_BY_LINUX and wine_home_of(path) is not None)


def runs_here(path):
    return path.is_file() and (path.suffix.lower() != ".exe" or shutil.which("wine") is not None)


def command_of(path):
    if path.suffix.lower() != ".exe":
        return [str(path)]
    home = wine_home_of(path) or WINE_HOME
    home.parent.mkdir(parents=True, exist_ok=True)
    return ["env", f"WINEPREFIX={home}", "WINEDLLOVERRIDES=mscoree,mshtml=", "wine", str(path)]


def icon_of(name, path):
    if QIcon.hasThemeIcon(name):
        return name
    return program_icon.saved(path) or DEFAULT_ICON if path.suffix.lower() == ".exe" else DEFAULT_ICON


def window_keys(key, path):
    return {key.lower(), path.name.lower(), path.stem.lower()}


def id_of(key, path, group):
    return f"{key}-windows" if group == "emuladores" and key != "shadps4" and path.suffix.lower() == ".exe" else key
