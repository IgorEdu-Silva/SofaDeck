import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field, replace
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from . import duckstation, eden, pcsx2, places, portable, recomp, rpcs3, scanner, shadps4, stores
from .paths import CONFIG_HOME, application_dirs
from .streaming import SERVICES

MOUSE = "mouse"
PAD = "controle"

TASKBAR = "Barra de tarefas"
APPS = "Apps"
STORES = "Lojas de jogos"
EMULATORS = "Emuladores"
GAMES = "Jogos"
OTHERS = "Outros"
CATEGORY_ORDER = [GAMES, EMULATORS, STORES, APPS, TASKBAR, OTHERS]
EMULATED, RECOMPILED, FROM_STORES, OTHER_GAMES = GAME_SECTIONS = ["Emuladores", "Recomp", "Lojas", "Outros"]
CONSOLES = [library.CONSOLE for library in (duckstation, pcsx2, rpcs3, shadps4.ShadPS4, eden)]
QUICK_LIMIT = 4
CHOOSABLE = [GAMES, EMULATORS, STORES, APPS, OTHERS]

OWN_ID = "sofadeck"

STORE_IDS = {
    "steam",
    "com.heroicgameslauncher.hgl",
    "net.lutris.Lutris",
    "io.github.Faugus.faugus-launcher",
    "recomplauncher",
}


@dataclass(frozen=True)
class NativeMode:
    extra: tuple = ()
    relaunch: bool = False
    guide_toggles_mode: bool = False
    repeat_when_loaded: bool = False


NATIVE_MODES = {
    "steam": NativeMode(("steam://open/bigpicture",), relaunch=True),
    "com.heroicgameslauncher.hgl": NativeMode(("--console", "--fullscreen"), guide_toggles_mode=True),
    "recomplauncher": NativeMode(("--bigpicture",), relaunch=True, repeat_when_loaded=True),
    "pcsx2-qt": NativeMode(("-bigpicture", "-fullscreen")),
    "org.duckstation.DuckStation": NativeMode(("-bigpicture", "-fullscreen")),
    "rpcs3": NativeMode(("--big-picture",)),
    shadps4.ID: NativeMode(("-b",)),
    "ppsspp": NativeMode(("--fullscreen",)),
    "flycast": NativeMode(("-config", "window:fullscreen=yes")),
    "retroarch": NativeMode(("--fullscreen",)),
    "xemu": NativeMode(("-full-screen",)),
}

HEROIC_ID = "com.heroicgameslauncher.hgl"
STORE_GAME = re.compile(r"steam://rungameid/|heroic://launch|lutris:rungame")
STEAM_GAME = re.compile(r"steam://rungameid/(\d+)")

MUSIC_IDS = {"spotify", "spotify-launcher", "com.spotify.Client", "spotify_spotify"}

WEB_APP = re.compile(r"(^| )--(app-id=|app=https?:)|firefoxpwa site launch")

RECOMP_LAUNCHER = "recomplauncher"

LIBRARIES = {
    "dev.eden_emu.eden": eden,
    "pcsx2-qt": pcsx2,
    "org.duckstation.DuckStation": duckstation,
    "rpcs3": rpcs3,
    shadps4.ID: shadps4.ShadPS4,
    RECOMP_LAUNCHER: recomp,
}


@dataclass
class App:
    id: str
    name: str
    icon: str
    command: list
    category: str
    window_keys: set
    directory: str = ""
    hidden: bool = False
    pinned: bool = False
    native: NativeMode | None = field(default=None)
    game: str = ""
    cover: str = ""
    hero: str = ""

    @property
    def section(self):
        return FROM_STORES if STORE_GAME.search(" ".join([self.id, *self.command])) else OTHER_GAMES

    @property
    def steam_game(self):
        match = STEAM_GAME.search(" ".join(self.command))
        return match.group(1) if match else None

    @property
    def service(self):
        return self.id if self.id in SERVICES else None

    @property
    def music(self):
        return self.id in MUSIC_IDS

    @property
    def library(self):
        found = LIBRARIES.get(self.id)
        return found(self.command) if isinstance(found, type) else found

    @property
    def start_mode(self):
        if self.native or self.category == GAMES:
            return PAD
        return MOUSE

    def launch_command(self):
        return self.command + list(self.native.extra) if self.native else self.command

    def as_game(self, path, name):
        return replace(self, name=name, native=None, category=GAMES, window_keys=set(), game=path)


@dataclass
class Game:
    app: App
    name: str
    path: str
    cover: str = ""
    hero: str = ""
    pinned: bool = False
    code: str = ""
    source: str = ""
    fallback: str = ""
    needs_cover: bool = False

    @property
    def console(self):
        return console_name(self.app)

    @property
    def shelf(self):
        return self.console or self.app.id

    @property
    def id(self):
        return f"{self.app.id}|{self.path}" if self.path else self.app.id

    @property
    def section(self):
        return RECOMPILED if self.app.id == RECOMP_LAUNCHER else EMULATED


def console_name(app):
    if app.library:
        return app.library.CONSOLE
    name = scanner.PROGRAMS.get(scanner.emulator_key(app.id, app.command), (app.name,))[0]
    return name.partition("(")[2].rstrip(")") or name


def native_mode(app_id, command, category):
    key = scanner.emulator_key(app_id, command) if category == EMULATORS else None
    return NATIVE_MODES.get(app_id) or NATIVE_MODES.get(key)


def parse_exec(line):
    try:
        parts = shlex.split(line)
    except ValueError:
        return []
    cleaned = (re.sub(r"%[a-zA-Z]", "", part).replace("%%", "%") for part in parts)
    return [new for new, old in zip(cleaned, parts) if new or not old]


def read_entry(path):
    values = {}
    inside = False
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("["):
            inside = line.strip() == "[Desktop Entry]"
        elif inside and "=" in line:
            key, value = line.split("=", 1)
            values.setdefault(key.strip(), value.strip())
    return values


def categorize(app_id, categories, command):
    if WEB_APP.search(" ".join(command)):
        return APPS
    if app_id in MUSIC_IDS:
        return APPS
    if app_id in STORE_IDS:
        return STORES
    if "Emulator" in categories and "Game" in categories:
        return EMULATORS
    if "Game" in categories:
        return GAMES
    return OTHERS


def build_app(app_id, path):
    entry = read_entry(path)
    if entry.get("Type", "Application") != "Application" or entry.get("Hidden") == "true":
        return None
    command = parse_exec(entry.get("Exec", ""))
    if not command or not shutil.which(command[0]):
        return None
    window_keys = {app_id.lower(), entry.get("StartupWMClass", app_id).lower()}
    if entry.get("Terminal", "").lower() == "true":
        command = ["konsole", "-e", *command]
    if match := STEAM_GAME.search(" ".join(command)):
        window_keys.add(f"steam_app_{match.group(1)}")
    category = categorize(app_id, set(entry.get("Categories", "").split(";")), command)
    return App(
        id=app_id,
        name="Spotify" if app_id in MUSIC_IDS else entry.get("Name", app_id),
        icon=entry.get("Icon", ""),
        command=command,
        category=category,
        window_keys=window_keys,
        directory=entry.get("Path", ""),
        hidden=entry.get("NoDisplay", "").lower() == "true",
        native=native_mode(app_id, command, category),
    )


def installed_apps(directories=None):
    apps = {}
    seen = set()
    for root in directories or application_dirs():
        for path in sorted(root.rglob("*.desktop")):
            app_id = "-".join(path.relative_to(root).parts).removesuffix(".desktop")
            if app_id in seen or app_id == OWN_ID:
                continue
            seen.add(app_id)
            try:
                app = build_app(app_id, path)
            except OSError:
                continue
            if app:
                apps[app_id] = app
    return apps


def store_games(apps):
    commands = [" ".join(app.command) for app in apps.values()]
    found = {}
    if "steam" in apps:
        present = {app.steam_game for app in apps.values()}
        for number, name in stores.steam_games().items():
            if number not in present:
                key = f"steam_app_{number}"
                command = [*apps["steam"].command, f"steam://rungameid/{number}"]
                found[key] = App(key, name, apps["steam"].icon, command, GAMES, {key})
    if HEROIC_ID in apps:
        heroic = apps[HEROIC_ID]
        for game in stores.heroic_games():
            if any("heroic://launch" in command and game["id"] in command for command in commands):
                continue
            key = f"heroic_{game['runner']}_{game['id']}"
            command = [*heroic.command, "--no-gui", f"heroic://launch?appName={quote(game['id'])}&runner={game['runner']}"]
            found[key] = App(key, game["name"], heroic.icon, command, GAMES, {key.lower()}, cover=game["cover"], hero=game["hero"])
    return found


def found_programs(entries, apps):
    known = {part.lower() for app in apps.values() for part in app.command}
    found = {}
    for entry in entries:
        key, path = entry["id"], Path(entry["arquivo"])
        group = scanner.group_of(key)
        if not group or key in apps or str(path).lower() in known or not places.runs_here(path):
            continue
        name, icon, _ = scanner.PROGRAMS[key]
        app_id, command, category = places.id_of(key, path, group), places.command_of(path), EMULATORS if group == "emuladores" else STORES
        found[app_id] = App(
            app_id, name, places.icon_of(icon, path), command, category,
            places.window_keys(key, path), directory=str(path.parent), native=native_mode(app_id, command, category))
    return found


def adjust_ps4(apps):
    if shadps4.ID in apps and shadps4.has_own_window(Path(apps[shadps4.ID].command[-1])):
        apps[shadps4.ID].native = None


def default_app_id(mime):
    try:
        result = subprocess.run(
            ["xdg-mime", "query", "default", mime], capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip().split(";")[0].removesuffix(".desktop") or None


PREFERRED_MIMES = {"browser": "x-scheme-handler/https", "filemanager": "inode/directory"}


def browser_app(apps):
    return apps.get(default_app_id(PREFERRED_MIMES["browser"]))


def taskbar_launchers(config=None):
    config = config or CONFIG_HOME / "plasma-org.kde.plasma.desktop-appletsrc"
    if not config.exists():
        return []
    launchers = []
    for line in config.read_text(errors="replace").splitlines():
        if line.startswith("launchers="):
            value = line.split("=", 1)[1]
            for item in value.split(","):
                item = item.replace("\\n", "\n").split("\n")[-1].strip()
                if item and item not in launchers:
                    launchers.append(item)
    return launchers


def resolve_launcher(launcher, apps):
    url = urlparse(launcher)
    if url.scheme == "applications":
        return apps.get(launcher.split(":", 1)[1].removesuffix(".desktop"))
    if url.scheme == "preferred" and url.netloc in PREFERRED_MIMES:
        return apps.get(default_app_id(PREFERRED_MIMES[url.netloc]))
    if url.scheme == "file":
        path = Path(unquote(url.path))
        known = apps.get(path.stem)
        if known or not path.exists():
            return known
        if path.suffix == ".desktop":
            return build_app(path.stem, path)
        if shutil.which(str(path)):
            return App(path.stem, path.stem, "", [str(path)], OTHERS, {path.stem.lower(), path.name.lower()})
    return None


def streaming_apps():
    return {
        service.id: App(service.id, service.name, service.icon, [service.id], APPS, {service.id})
        for service in SERVICES.values()
    }


class Catalog:
    def __init__(self, preferences, directories=None, taskbar_config=None):
        self.preferences = preferences
        self.directories = directories
        self.taskbar_config = taskbar_config
        self.apps = {}
        self.found_games = {}
        self.games_found_in = None
        self.scanned_games = lambda app: []
        self.reload()

    def reload(self):
        apps = installed_apps(self.directories)
        apps = {**apps, **found_programs(self.preferences.found_programs, apps)}
        self._locate_settings(apps)
        apps = {**apps, **store_games(apps), **streaming_apps()}
        order = []
        for launcher in taskbar_launchers(self.taskbar_config):
            app = resolve_launcher(launcher, apps)
            if app and app.id not in order:
                app.pinned = True
                apps[app.id] = app
                order.append(app.id)
        self.original_categories = {app.id: app.category for app in apps.values()}
        for app_id, category in self.preferences.categories.items():
            if app_id in apps and category in CHOOSABLE:
                apps[app_id].category = category
        self.apps = apps
        self.taskbar_order = order

    @staticmethod
    def _locate_settings(apps):
        portable.locate(apps)
        adjust_ps4(apps)

    def programs_of(self, group):
        if group == "recomp":
            return [app for app in self.apps.values() if app.id == RECOMP_LAUNCHER]
        category = EMULATORS if group == "emuladores" else STORES
        return [app for app in self.apps.values() if self.original_categories.get(app.id) == category and app.id != RECOMP_LAUNCHER]

    def music_app(self):
        return next((app for app in self.apps.values() if app.music), None)

    def games(self, app):
        if not app.library:
            return [Game(app, game["name"], game["path"], game["cover"]) for game in self.scanned_games(app)]
        if self.games_found_in is not self.apps:
            self.games_found_in = self.apps
            self.found_games = {}
        if app.id not in self.found_games:
            self.found_games[app.id] = [
                Game(app, game["name"], game["path"], game.get("cover", ""), game.get("hero", ""), code=game.get("code", ""),
                     source=game.get("source", ""), fallback=game.get("fallback", ""),
                     needs_cover=game.get("needs_cover", not game.get("cover")))
                for game in app.library.games()
            ]
        return self.found_games[app.id]

    def forget_games(self):
        self.games_found_in = None

    def without_cover(self, recompiled):
        return [game for app in self.libraries() if (app.id == RECOMP_LAUNCHER) == recompiled
                for game in self.games(app) if game.needs_cover]

    def game(self, app, path):
        return next((game for game in self.games(app) if game.path == path), None)

    def libraries(self):
        return [app for app in self.apps.values() if app.library and self._listed(app)]

    def emulators(self):
        found = []
        for app in self.apps.values():
            known = EMULATORS in (app.category, self.original_categories.get(app.id))
            if known and app.id != RECOMP_LAUNCHER and self._listed(app) and not any(app.command == other.command for other in found):
                found.append(app)

        def place(app):
            console = console_name(app)
            return CONSOLES.index(console) if console in CONSOLES else len(CONSOLES), app.name.lower()

        return sorted(found, key=place)

    def quick_emulators(self):
        if self.preferences.quick_emulators is None:
            found = self.emulators()
            return found if len(found) <= QUICK_LIMIT else [app for app in found if app.id in self.preferences.automatic_favorites][:QUICK_LIMIT]
        chosen = [self.apps[app_id] for app_id in self.preferences.quick_emulators if app_id in self.apps]
        return [app for app in chosen if self._listed(app)][:QUICK_LIMIT]

    def lacks_favorites(self):
        return self.preferences.list_games and GAMES not in self.preferences.hidden_tabs and not self.quick_emulators() and bool(self.emulators())

    def shelf_name(self, app):
        name = console_name(app)
        shared = any(other.id != app.id and console_name(other) == name for other in self.quick_emulators())
        return app.name if shared else name

    def _quick_games(self):
        return [
            game for app in self.quick_emulators()
            for game in self.games(app) or [Game(app, f"Abrir o {app.name.partition(' (')[0]}", "")]
        ]

    def _listed(self, app):
        return (app.pinned or not app.hidden) and app.id not in self.preferences.hidden_apps

    def hidden_items(self):
        tabs = [{"kind": "lista", "id": name, "title": f"Lista {name}"} for name in self.preferences.hidden_tabs]
        apps = [
            {"kind": "programa", "id": app_id, "title": self.apps[app_id].name}
            for app_id in self.preferences.hidden_apps if app_id in self.apps
        ]
        return tabs + apps

    def move(self, app_id, category):
        if category == self.original_categories.get(app_id):
            self.preferences.categories.pop(app_id, None)
        else:
            self.preferences.categories[app_id] = category
        self.preferences.save()

    def set_app_hidden(self, app_id, hidden):
        self.preferences.toggle(self.preferences.hidden_apps, app_id, hidden)
        self.preferences.save()

    def set_tab_hidden(self, name, hidden):
        self.preferences.toggle(self.preferences.hidden_tabs, name, hidden)
        self.preferences.save()

    def _ordered(self, apps, usage):
        if self.preferences.filter != "todos":
            used = self.preferences.filter == "usados"
            apps = [app for app in apps if bool(usage.last(app.id)) == used]
        if self.preferences.sort == "mais_usados":
            return sorted(apps, key=lambda app: -usage.seconds(app.id))
        if self.preferences.sort == "recentes":
            return sorted(apps, key=lambda app: -usage.last(app.id))
        return list(apps)

    def _sort_emulated(self, items):
        chosen = self.preferences.emulator_sort
        quick = [app.id for app in self.quick_emulators()]

        def place(game):
            if chosen == "nome":
                return 0
            if chosen == "console" and game.console in CONSOLES:
                return CONSOLES.index(game.console)
            return quick.index(game.app.id) + (len(CONSOLES) if chosen == "console" else 0)

        emulated = sorted((item for item in items if item.section == EMULATED), key=lambda game: (place(game), game.name.lower()))
        return emulated + [item for item in items if item.section != EMULATED]

    def groups(self, usage, sort_emulated=False):
        visible = sorted(
            (app for app in self.apps.values() if self._listed(app)),
            key=lambda app: (not app.pinned, app.name.lower()),
        )
        groups = {name: [] for name in CATEGORY_ORDER}
        groups[TASKBAR] = [self.apps[i] for i in self.taskbar_order if self._listed(self.apps[i])]
        for app in visible:
            if not any(app.command == other.command for other in groups[app.category]):
                groups[app.category].append(app)
        if self.preferences.list_games:
            recompiled = [game for app in self.libraries() if app.id == RECOMP_LAUNCHER for game in self.games(app)]
            groups[GAMES] += recompiled + self._quick_games()
            groups[GAMES].sort(key=lambda item: (not item.pinned, item.name.lower()))
        groups = {name: self._ordered(apps, usage) for name, apps in groups.items()}
        if sort_emulated:
            groups[GAMES] = self._sort_emulated(groups[GAMES])
        return [(name, apps) for name, apps in groups.items() if apps and name not in self.preferences.hidden_tabs]

    def match_window(self, *names):
        keys = {name.lower().removesuffix(".desktop") for name in names if name}
        matches = [app for app in self.apps.values() if app.window_keys & keys]
        return min(matches, key=lambda app: (app.hidden, not app.pinned), default=None)
