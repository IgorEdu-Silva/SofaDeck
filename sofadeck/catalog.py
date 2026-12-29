import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import eden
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
}

STEAM_GAME = re.compile(r"steam://rungameid/(\d+)")

MUSIC_IDS = {"spotify", "spotify-launcher", "com.spotify.Client", "spotify_spotify"}

WEB_APP = re.compile(r"(^| )--(app-id=|app=https?:)|firefoxpwa site launch")

LIBRARIES = {"dev.eden_emu.eden": eden}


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
        return LIBRARIES.get(self.id)

    @property
    def start_mode(self):
        if self.native or self.category == GAMES:
            return PAD
        return MOUSE

    def launch_command(self):
        return self.command + list(self.native.extra) if self.native else self.command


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
    categories = set(entry.get("Categories", "").split(";"))
    return App(
        id=app_id,
        name="Spotify" if app_id in MUSIC_IDS else entry.get("Name", app_id),
        icon=entry.get("Icon", ""),
        command=command,
        category=categorize(app_id, categories, command),
        window_keys=window_keys,
        directory=entry.get("Path", ""),
        hidden=entry.get("NoDisplay", "").lower() == "true",
        native=NATIVE_MODES.get(app_id),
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
        self.reload()

    def reload(self):
        apps = {**installed_apps(self.directories), **streaming_apps()}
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

    def music_app(self):
        return next((app for app in self.apps.values() if app.music), None)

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

    def groups(self, usage):
        visible = sorted(
            (app for app in self.apps.values() if self._listed(app)),
            key=lambda app: (not app.pinned, app.name.lower()),
        )
        groups = {name: [] for name in CATEGORY_ORDER}
        groups[TASKBAR] = [self.apps[i] for i in self.taskbar_order if self._listed(self.apps[i])]
        for app in visible:
            if not any(app.command == other.command for other in groups[app.category]):
                groups[app.category].append(app)
        groups = {name: self._ordered(apps, usage) for name, apps in groups.items()}
        return [(name, apps) for name, apps in groups.items() if apps and name not in self.preferences.hidden_tabs]

    def match_window(self, *names):
        keys = {name.lower().removesuffix(".desktop") for name in names if name}
        matches = [app for app in self.apps.values() if app.window_keys & keys]
        return min(matches, key=lambda app: (app.hidden, not app.pinned), default=None)
