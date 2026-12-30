import json
import re
import tomllib
from pathlib import Path, PureWindowsPath

from .gamelist import by_name, image
from .paths import DATA_HOME
from .rpcs3 import properties
from .sony_trophies import described, icon_name, presented

HOME = DATA_HOME / "shadPS4"
ID = "shadps4"
CONSOLE_NAME = "PlayStation 4"
FOLDER_KEYS = {"installDirs", "install_dirs"}
EXTRA_FOLDERS = re.compile(r"-(update|patch|mods)$", re.IGNORECASE)
TROPHY_GROUP = re.compile(rb"NPWR\d{5}_\d{2}")
LANGUAGES = ("TROP_17", "TROP_07", "TROP")


def folders_in(settings):
    if isinstance(settings, list):
        return [place for item in settings for place in folders_in(item)]
    if not isinstance(settings, dict):
        return []
    found = []
    for key, value in settings.items():
        if key in FOLDER_KEYS and isinstance(value, list):
            found += [item.get("path") if isinstance(item, dict) else item for item in value]
        else:
            found += folders_in(value)
    return [place for place in found if isinstance(place, str) and place]


def has_own_window(program):
    return (program.parent / "Qt6Core.dll").is_file() or "qt" in program.stem.lower()


def read(path, reader):
    try:
        return reader(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return {}


def trophies_in(path):
    try:
        return described(path.read_bytes())
    except OSError:
        return []


class ShadPS4:
    CONSOLE = CONSOLE_NAME

    def __init__(self, command):
        self.windows = command[-1].lower().endswith(".exe")
        self.folder = Path(command[-1]).parent
        portable = self.folder / "user"
        self.home = portable if portable.is_dir() else HOME

    def game_folders(self):
        places = [*folders_in(read(self.home / "config.toml", tomllib.loads)), *folders_in(read(self.home / "config.json", json.loads))]
        found = [Path(place) if Path(place).is_dir() else self.folder / PureWindowsPath(place).name for place in places]
        return dict.fromkeys(place for place in [*found, self.folder / "games"] if place.is_absolute())

    def games(self):
        found = {}
        for root in self.game_folders():
            for eboot in [*root.glob("*/eboot.bin"), *root.glob("*/*/eboot.bin")]:
                folder = eboot.parent
                values = properties(folder / "sce_sys/param.sfo")
                if not values or EXTRA_FOLDERS.search(folder.name):
                    continue
                found.setdefault(values.get("TITLE_ID") or str(folder), {
                    "name": " ".join(values.get("TITLE", folder.name).split()), "path": str(eboot), "code": values.get("TITLE_ID", ""),
                    "cover": image(folder / "sce_sys/icon0.png"), "hero": image(folder / "sce_sys/pic1.png"), "needs_cover": False,
                })
        return by_name(found.values())

    def game_arguments(self, path):
        return ["-g", "Z:" + path.replace("/", "\\") if self.windows and path.startswith("/") else path, "-f", "true"]

    def trophies(self, path):
        folder = Path(path).parent / "sce_sys"
        recent = self.home / "game_data" / properties(folder / "param.sfo").get("TITLE_ID", "?") / "TrophyFiles/trophy00"
        if (recent / "Xml/TROP.XML").is_file():
            return self._presented(recent, trophies_in(recent / "Xml/TROP.XML"))
        try:
            groups = [group.decode() for group in dict.fromkeys(TROPHY_GROUP.findall((folder / "npbind.dat").read_bytes()))]
        except OSError:
            return []
        for group in groups:
            if (self.home / "trophy" / group / "Xml").is_dir():
                records = sorted(self.home.glob(f"home/*/trophy/{group}.xml"), key=lambda record: record.stat().st_mtime)
                return self._presented(self.home / "trophy" / group, trophies_in(records[-1]) if records else [])
        return []

    @staticmethod
    def _presented(folder, record):
        listed = next((found for name in LANGUAGES if (found := trophies_in(folder / f"Xml/{name}.XML"))), [])
        earned = {trophy["number"]: trophy["moment"] for trophy in record if trophy["earned"]}
        return presented(listed, earned, lambda number: image(folder / "Icons" / icon_name(number)))
