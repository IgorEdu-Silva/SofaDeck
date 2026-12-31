import re
import time
from pathlib import Path

from .. import portable
from ..gamelist import by_name
from . import games
from .options import found, original
from .stores import IniSettings

MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


def moment(seconds):
    then, now = time.localtime(seconds), time.localtime()
    clock = time.strftime("%H:%M", then)
    if then[:3] == now[:3]:
        return f"Hoje, {clock}"
    if then[:3] == time.localtime(time.time() - 86400)[:3]:
        return f"Ontem, {clock}"
    year = f" de {then.tm_year}" if then.tm_year != now.tm_year else ""
    return f"{then.tm_mday} {MONTHS[then.tm_mon - 1]}{year}, {clock}"


class Console:
    key = ""
    title = ""
    systems = {}
    words = ("false", "true")
    ignored = re.compile(r"geometry|header.?state|recent|window.?state", re.IGNORECASE)
    slots = ()
    tools = ()

    def __init__(self, app):
        self.app = app
        self.program = portable.program_of(app)
        self.folder = portable.pad_folder(self.key, app)
        self.stores = {}
        self.curated = self.options()

    def files(self):
        return {"": (IniSettings, self.folder / "config.ini")}

    def store(self, name):
        if name not in self.stores:
            kind, path = self.files()[name]
            self.stores[name] = kind(path, self.key)
        return self.stores[name]

    def reload(self):
        self.stores = {}

    def options(self):
        return []

    def unlisted(self):
        return ()

    def value(self, option):
        value = self.store(option.file).get(option.section, option.key)
        return option.default if value is None else value

    def usable(self, _option):
        return True

    def categories(self):
        own_rows = self.own_folder_rows()
        known = {place for _, rows in [*self.curated, ("", own_rows)] for row in rows if not isinstance(row, str) for place in row.places}
        defaults = {tuple(place): value for *place, value in self.unlisted()}
        rest = {}
        for file in self.files():
            present = set()
            for section, key, value, note in self.store(file).entries():
                present.add((section, key))
                if (file, section, key) not in known and not self.ignored.search(f"{section}/{key}"):
                    rest.setdefault(self.heading(file, section), []).append(
                        found(file, section, key, value, note, self.words, defaults.get((file, section, key))))
            for (known_file, section, key), value in defaults.items():
                if known_file == file and (section, key) not in present and (file, section, key) not in known:
                    rest.setdefault(self.heading(file, section), []).append(found(file, section, key, value, "", self.words, value))
        more = [row for heading, rows in rest.items() for row in (heading, *rows)]
        folders = ("Pastas", [*own_rows, original("Outros ajustes de pastas", "Na interface original")])
        return [*self.curated, folders, *([("Todas as outras", more)] if more else [])]

    def own_folder_rows(self):
        return []

    def heading(self, file, section):
        return section.replace("\\", " · ").replace("/", " · ") or "Geral"

    def own_folders(self):
        return []

    def endings(self):
        return {ending: system for system, endings in self.systems.items() for ending in endings}

    def describe(self, path, root, system):
        return games.entry(path, root, system)

    def games(self, folders):
        endings = self.endings()
        inside = endings.keys() - {".zip", ".7z", ".gz"}
        listed = {}
        for root in dict.fromkeys([*self.own_folders(), *map(Path, folders), *games.neighbours(self.program)]):
            for path in games.files_in(root):
                system = endings.get(path.suffix.lower())
                if system is not None and str(path) not in listed and games.carries(path, inside):
                    described = self.describe(path, root, system)
                    if described:
                        listed[str(path)] = described
        return by_name([*listed.values(), *self.installed()])

    def installed(self):
        return []

    def arguments(self, path):
        return [path]

    def windowed_arguments(self, path):
        return [path]

    def state_arguments(self, _slot, _file):
        return []

    def prepare(self, _full_screen=True):
        return

    def system_actions(self):
        return []

    def pause_keys(self):
        return []

    def actions(self):
        return []

    def slot_keys(self, slot, loading):
        return []

    def state_files(self, _path):
        return {}

    def states(self, path):
        saved = {}
        for slot, file in self.state_files(path).items():
            try:
                saved[slot] = moment(file.stat().st_mtime)
            except OSError:
                continue
        return saved

    def menu_keys(self):
        return []

    def beside(self, path, chosen, pattern):
        path = Path(path)
        folder = Path(chosen) if chosen else path.parent
        return {slot: folder / pattern.format(stem=path.stem, slot=slot) for slot in self.slots}
