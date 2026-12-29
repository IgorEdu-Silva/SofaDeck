import re

from . import artwork, core, eden, recomp
from .paths import CONFIG_HOME, DATA_HOME
from .programs import default_browser, steam_folder
from .spotify import hub as music_hub
from .spotify import library as music_library
from .spotify.shared_files import SharedDatabase
from .spotify.windows_player import WindowsPlayer

SPOTIFY_PACKAGE = DATA_HOME / "Packages/SpotifyAB.SpotifyMusic_zpdnekdrzrea0"
EDEN_CONFIG = CONFIG_HOME / "eden/config/qt-config.ini"
ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]|^\\\\")


def eden_folders(_config=None):
    folders = {}
    try:
        lines = EDEN_CONFIG.read_text(errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        if match := eden.FOLDER.match(line):
            number, key, value = match.groups()
            folders.setdefault(number, {})[key] = value.strip().strip('"').replace("\\\\", "\\")
    return [
        (eden.Path(folder["path"]), folder.get("deep_scan") == "true") for folder in folders.values()
        if ABSOLUTE.match(folder.get("path", ""))
    ]


def adapt():
    core.browser_app = default_browser
    eden.game_folders = eden_folders
    recomp.HOME = next(
        (home / "com.recomplauncher.app" for home in (DATA_HOME, CONFIG_HOME) if (home / "com.recomplauncher.app").is_dir()),
        recomp.HOME)
    steam = steam_folder()
    if steam:
        artwork.STEAM_CACHE = steam / "appcache" / "librarycache"
    music_library.CACHES = (
        DATA_HOME / "Spotify", CONFIG_HOME / "Spotify", SPOTIFY_PACKAGE / "LocalCache/Spotify",
        SPOTIFY_PACKAGE / "LocalCache/Local/Spotify", SPOTIFY_PACKAGE / "LocalState/Spotify",
    )
    music_library.Database = SharedDatabase
    music_hub.Player = WindowsPlayer

