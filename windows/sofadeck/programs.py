import json
import os
import re
import threading
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from . import emulators, identity, registry, shell, stores, win32
from .catalog import (
    APPS, CHOOSABLE, EMULATORS, GAMES, HEROIC_ID, MUSIC_IDS, OTHERS, STORES, WEB_APP, App, Catalog,
    adjust_ps4, found_programs, native_mode, store_games, streaming_apps,
)

START_MENU = "Microsoft/Windows/Start Menu/Programs"
TASKBAR_PINS = "Microsoft/Internet Explorer/Quick Launch/User Pinned/TaskBar"
UNINSTALLER = re.compile(r"uninstall|unins\d+|desinstal", re.IGNORECASE)
SYSTEM_FOLDERS = {
    "accessibility", "administrative tools", "system tools", "windows administrative tools", "windows powershell",
    "windows system", "windows tools", "windows accessories", "windows ease of access",
}
GAME_FOLDERS = re.compile(r"\\(steamapps\\common|epic games|gog galaxy\\games|gog games|xboxgames|riot games)\\", re.IGNORECASE)
HOSTS = {"cmd", "conhost", "cscript", "explorer", "java", "javaw", "mmc", "msiexec", "powershell", "pwsh", "python", "pythonw", "rundll32", "wscript"}
PROCESS_START = re.compile(r"--processStart[ =]\"?([^\"\s]+)", re.IGNORECASE)
KNOWN = {
    "steam": ("steam", STORES),
    "heroic": ("com.heroicgameslauncher.hgl", STORES),
    "recomplauncher": ("recomplauncher", STORES),
    "epicgameslauncher": ("epicgameslauncher", STORES),
    "galaxyclient": ("galaxyclient", STORES),
    "ubisoftconnect": ("ubisoftconnect", STORES),
    "upc": ("ubisoftconnect", STORES),
    "ealauncher": ("ealauncher", STORES),
    "eadesktop": ("ealauncher", STORES),
    "battle.net launcher": ("battlenet", STORES),
    "battle.net": ("battlenet", STORES),
    "amazon games": ("amazongames", STORES),
    "playnite.desktopapp": ("playnite", STORES),
    "playnite.fullscreenapp": ("playnite-fullscreen", STORES),
    "itch": ("itch", STORES),
    "spotify": ("spotify", APPS),
    "pcsx2-qt": ("pcsx2-qt", EMULATORS),
    "rpcs3": ("rpcs3", EMULATORS),
    "eden": ("dev.eden_emu.eden", EMULATORS),
    "shadps4": ("shadps4", EMULATORS),
}
EMULATOR = re.compile(
    r"^(ares|azahar|bizhawk|bsnes|cemu|citra|citron|desmume|dolphin|duckstation|emuhawk|epsxe|fceux|flycast|kega|lime3ds|mame"
    r"|melonds|mednafen|mesen|mgba|nestopia|pcsx2|play|ppsspp|project64|raine|redream|retroarch|rosalie|ryujinx|ryubing|shadps4"
    r"|snes9x|simple64|sudachi|suyu|visualboyadvance|vita3k|vba|xemu|xenia|xenia_canary|yaba|yabause|yuzu)([-_. ]?(qt|sdl|x64|x86|win|windows|nogui"
    r"|canary|emu|m|gtk|ui|releaseltcg|avx2|avx|sse2|sse4|64|32|\d+))*$", re.IGNORECASE)
PACKAGED = {"spotifyab.spotifymusic": ("spotify", APPS), "microsoft.gamingapp": (None, STORES)}
STORE_CLASSES = {
    "epicgameslauncher", "epicwebhelper", "galaxyclient", "galaxyclient helper", "ubisoftconnect", "upc", "uplaywebcore",
    "ealauncher", "eadesktop", "battle.net",
}
STEAM_TOOLS = {"228980"}
FULLY_INSTALLED = 4

shortcuts = {}
packaged = []
packaged_lock = threading.Lock()


def steam_folder():
    path = registry.read(registry.winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath")
    return Path(path) if path else None


def _known(path):
    name = win32.stem(path)
    if name in KNOWN:
        return KNOWN[name]
    if name.startswith("pcsx2-qt"):
        return KNOWN["pcsx2-qt"]
    if name.startswith("duckstation"):
        return "org.duckstation.DuckStation", EMULATORS
    if EMULATOR.match(name):
        return None, EMULATORS
    return None, GAMES if GAME_FOLDERS.search(path) else OTHERS


def _window_keys(app_id, target, arguments):
    if match := PROCESS_START.search(arguments):
        return {win32.stem(match.group(1))}
    if win32.stem(target) in HOSTS or WEB_APP.search(f" {arguments}"):
        return {app_id.lower()}
    return {target.lower(), win32.stem(target)}


def _custom_icon(icon, target):
    path = os.path.expandvars(icon.rpartition(",")[0]) if icon else ""
    return f"{path},{icon.rpartition(',')[2]}" if path and Path(path).is_file() else target


def shortcut_app(path, hidden=False):
    link = shell.read_shortcut(path)
    if not link:
        return None
    target = os.path.expandvars(link.target)
    if not target.lower().endswith(".exe") or not Path(target).is_file():
        return None
    if UNINSTALLER.search(path.stem) or UNINSTALLER.search(Path(target).stem) or win32.stem(target) == "sofadeck":
        return None
    app_id, category = _known(target)
    if WEB_APP.search(f" {link.arguments}"):
        app_id, category = None, APPS
    app_id = app_id or path.stem.lower()
    directory = os.path.expandvars(link.directory)
    return App(
        id=app_id, name="Spotify" if app_id in MUSIC_IDS else path.stem, icon=_custom_icon(link.icon, target),
        command=[target, *shell.split_arguments(link.arguments)], category=category,
        window_keys=_window_keys(app_id, target, link.arguments), directory=directory if Path(directory).is_dir() else "",
        hidden=hidden, native=native_mode(app_id, [target], category))


def cached_shortcut(path, hidden=False):
    mark = (path.stat().st_mtime_ns, hidden)
    if path not in shortcuts or shortcuts[path][0] != mark:
        shortcuts[path] = (mark, shortcut_app(path, hidden))
    app = shortcuts[path][1]
    return App(**{**vars(app), "window_keys": set(app.window_keys)}) if app and Path(app.command[0]).is_file() else None


def shortcut_folders():
    desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
    folders = [Path(os.environ[name]) / START_MENU for name in ("APPDATA", "ProgramData") if os.environ.get(name)]
    folders.append(Path(desktop))
    if os.environ.get("PUBLIC"):
        folders.append(Path(os.environ["PUBLIC"]) / "Desktop")
    return folders


def shortcut_apps():
    apps = {}
    for folder in shortcut_folders():
        for path in sorted(folder.rglob("*.lnk") if START_MENU.endswith(folder.name) else folder.glob("*.lnk")):
            hidden = any(part.lower() in SYSTEM_FOLDERS for part in path.relative_to(folder).parts[:-1])
            try:
                app = cached_shortcut(path, hidden)
            except OSError:
                continue
            if app and app.id not in apps and not any(app.command == other.command for other in apps.values()):
                apps[app.id] = app
    return apps


def _packaged_app(identifier, name):
    app_id, category = PACKAGED.get(identifier.lower().partition("_")[0], (None, OTHERS))
    address = f"{shell.APPS_FOLDER}\\{identifier}"
    keys = {identifier.lower(), *([app_id] if app_id else [])}
    return App(app_id or identifier, "Spotify" if app_id in MUSIC_IDS else name, address, [address], category, keys)


def _read_packaged():
    found = shell.packaged_apps()
    with packaged_lock:
        packaged[:] = found


def packaged_apps():
    if packaged:
        threading.Thread(target=_read_packaged, daemon=True).start()
    else:
        _read_packaged()
    with packaged_lock:
        apps = [_packaged_app(*entry) for entry in packaged]
    return {app.id: app for app in apps}


def _value(content, name):
    match = re.search(rf'"{name}"\s+"((?:[^"\\]|\\.)*)"', content, re.IGNORECASE)
    return re.sub(r"\\(.)", r"\1", match.group(1)) if match else ""


def _is_installed(content):
    flags = _value(content, "StateFlags")
    return flags.isdecimal() and bool(int(flags) & FULLY_INSTALLED)


def steam_games():
    folder = steam_folder()
    if not folder:
        return {}
    libraries = {folder}
    try:
        content = (folder / "steamapps/libraryfolders.vdf").read_text(errors="replace")
        libraries |= {Path(path.replace("\\\\", "\\")) for path in re.findall(r'"path"\s+"([^"]+)"', content)}
    except OSError:
        pass
    apps = {}
    seen = set()
    for library in sorted(libraries):
        for manifest in sorted((library / "steamapps").glob("appmanifest_*.acf")):
            try:
                content = manifest.read_text(errors="replace")
            except OSError:
                continue
            number, name, place = (_value(content, key) for key in ("appid", "name", "installdir"))
            if not number or number in seen or number in STEAM_TOOLS or not _is_installed(content):
                continue
            seen.add(number)
            key = f"steam_app_{number}"
            identity.folders[f"{library / 'steamapps' / 'common' / place}\\".lower()] = key
            apps[key] = App(key, name, str(folder / "steam.exe"), [f"steam://rungameid/{number}"], GAMES, {key})
    return apps


def epic_games():
    apps = {}
    folder = Path(os.environ.get("ProgramData") or "C:/ProgramData") / "Epic/EpicGamesLauncher/Data/Manifests"
    for path in sorted(folder.glob("*.item")):
        try:
            item = json.loads(path.read_text(errors="replace"))
            place, program, name = item["InstallLocation"], item["LaunchExecutable"], item["DisplayName"]
            address = "%3A".join((item["CatalogNamespace"], item["CatalogItemId"], item["AppName"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not program or not Path(place).is_dir():
            continue
        key = f"epic_{item['AppName'].lower()}"
        identity.folders[str(Path(place)).lower() + "\\"] = key
        command = [f"com.epicgames.launcher://apps/{address}?action=launch&silent=true"]
        apps[key] = App(key, name, str(Path(place) / program), command, GAMES, {key})
    return apps


def gog_games():
    apps = {}
    root, base = registry.winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\GOG.com\Games"
    for number in registry.subkeys(root, base):
        name, program, folder, belongs = (
            registry.read(root, rf"{base}\{number}", value) for value in ("gameName", "exe", "path", "dependsOn"))
        if belongs or not name or not Path(program).is_file():
            continue
        key = f"gog_{number}"
        identity.folders[str(Path(folder)).lower() + "\\"] = key
        apps[key] = App(key, name, program, [program], GAMES, {key}, folder)
    return apps


def heroic_games(apps):
    if HEROIC_ID not in apps:
        return {}
    for game in stores.heroic_games():
        if game["folder"]:
            identity.folders[str(Path(game["folder"])).lower() + "\\"] = f"heroic_{game['runner']}_{game['id']}".lower()
    return store_games({HEROIC_ID: apps[HEROIC_ID]})


def installed_apps(entries=()):
    games = {**steam_games(), **epic_games(), **gog_games()}
    found = {**packaged_apps(), **shortcut_apps()}
    found.update(found_programs(entries, found))
    own = {identity.folder_key(app.command[0]) for app in found.values()} & games.keys()
    others = {app_id: app for app_id, app in found.items() if identity.folder_key(app.command[0]) not in own}
    return {**others, **games, **heroic_games(found)}


def default_browser(apps):
    root = registry.winreg.HKEY_CURRENT_USER
    choice = registry.read(root, r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice", "ProgId")
    command = registry.read(registry.winreg.HKEY_CLASSES_ROOT, rf"{choice}\shell\open\command") if choice else ""
    program = shell.split_arguments(command)[:1]
    if not program:
        return None
    path = program[0]
    known = next((app for app in apps.values() if app.command[0].lower() == path.lower() and len(app.command) == 1), None)
    return known or App(win32.stem(path), Path(path).stem, path, [path], OTHERS, {path.lower(), win32.stem(path)})


def taskbar_programs():
    folder = Path(os.environ.get("APPDATA") or "") / TASKBAR_PINS
    found = []
    for path in sorted(folder.glob("*.lnk")):
        try:
            app = cached_shortcut(path)
        except OSError:
            continue
        if app:
            found.append(app)
    return found


class WindowsCatalog(Catalog):
    def reload(self):
        apps = {**installed_apps(self.preferences.found_programs), **streaming_apps()}
        order = []
        for pinned in taskbar_programs():
            app = next((app for app in apps.values() if app.command == pinned.command), None) or apps.get(pinned.id) or pinned
            if app.id not in order:
                app.pinned = True
                apps[app.id] = app
                order.append(app.id)
        self.original_categories = {app.id: app.category for app in apps.values()}
        for app_id, category in self.preferences.categories.items():
            if app_id in apps and category in CHOOSABLE:
                apps[app_id].category = category
        self.apps = apps
        self.taskbar_order = order
        emulators.locate(apps)
        adjust_ps4(apps)
