import re

from . import (
    artwork, catalog, core, eden, emulator_updates_windows, emulators, game_bar, pad_profiles, portable, recomp, recomp_achievements, rivals, shadps4,
    steam_achievements, win32,
)
from .paths import CONFIG_HOME, DATA_HOME
from .programs import default_browser, steam_folder
from .spotify import hub as music_hub
from .spotify import library as music_library
from .spotify.shared_files import SharedDatabase
from .spotify.windows_player import WindowsPlayer

SPOTIFY_PACKAGE = DATA_HOME / "Packages/SpotifyAB.SpotifyMusic_zpdnekdrzrea0"
STORE_GAME = re.compile(rf"{catalog.STORE_GAME.pattern}|com\.epicgames\.launcher://apps|^gog_\d")


def recomp_is_running():
    return win32.is_running(f"{recomp.PROCESS}.exe")


def adapt():
    core.browser_app = default_browser
    catalog.STORE_GAME = STORE_GAME
    eden.game_folders = emulators.eden_folders
    pad_profiles.PROGRAM_ENVIRONMENT = {}
    portable.WINDOWS = True
    emulator_updates_windows.adapt()
    portable.pad_folder = emulators.pad_folder
    portable.data_folder = emulators.data_folder
    portable.cache_folder = emulators.cache_folder
    recomp.is_running = recomp_is_running
    shadps4.HOME = CONFIG_HOME / "shadPS4"
    recomp.HOME = next(
        (home / "com.recomplauncher.app" for home in (DATA_HOME, CONFIG_HOME) if (home / "com.recomplauncher.app").is_dir()),
        recomp.HOME)
    recomp_achievements.FOLDER = recomp.HOME / "achievements"
    rivals.NAMES = "A Steam e a Game Bar"
    rivals.steam_folders = lambda: [folder for folder in [steam_folder()] if folder]
    rivals.steam_is_running = lambda: win32.is_running("steam.exe")
    rivals.OTHERS = [rivals.sync_steam, game_bar.sync]
    steam = steam_folder()
    if steam:
        artwork.STEAM_CACHE = steam / "appcache" / "librarycache"
        steam_achievements.STEAM = steam
        steam_achievements.STATS = steam / "appcache" / "stats"
    music_library.CACHES = (
        DATA_HOME / "Spotify", CONFIG_HOME / "Spotify", SPOTIFY_PACKAGE / "LocalCache/Spotify",
        SPOTIFY_PACKAGE / "LocalCache/Local/Spotify", SPOTIFY_PACKAGE / "LocalState/Spotify",
    )
    music_library.Database = SharedDatabase
    music_hub.Player = WindowsPlayer

