import re
from pathlib import Path

from .covers import saved
from .paths import CONFIG_HOME

CONFIG = CONFIG_HOME / "eden" / "qt-config.ini"
CONSOLE = "Nintendo Switch"
FORMATS = {".nsp", ".xci", ".nro"}
FOLDER = re.compile(r"^Paths\\gamedirs\\(\d+)\\(path|deep_scan)=(.*)$")
TITLE_ID = re.compile(r"\[([0-9A-Fa-f]{16})\]")


def game_folders(config=CONFIG):
    folders = {}
    try:
        lines = config.read_text(errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        if match := FOLDER.match(line):
            number, key, value = match.groups()
            folders.setdefault(number, {})[key] = value.strip().strip('"')
    return [
        (Path(folder["path"]), folder.get("deep_scan") == "true")
        for folder in folders.values()
        if folder.get("path", "").startswith("/")
    ]


def is_base_game(path):
    if path.suffix.lower() != ".nsp" or "[BASE]" in path.name.upper():
        return True
    identifier = TITLE_ID.search(path.name)
    return not identifier or identifier.group(1).endswith("000")


def game_name(path):
    name = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", path.stem)
    return re.sub(r"\s+", " ", name).strip() or path.stem


def games(config=CONFIG):
    found = {}
    for folder, deep in game_folders(config):
        try:
            paths = sorted(folder.rglob("*") if deep else folder.glob("*"))
        except OSError:
            continue
        for path in paths:
            if path.suffix.lower() in FORMATS and path.is_file() and is_base_game(path):
                name = game_name(path)
                found.setdefault(path.name, {"name": name, "path": str(path), "code": name, "cover": saved(CONSOLE, name)})
    return sorted(found.values(), key=lambda game: game["name"].lower())


def game_arguments(path):
    return ["-f", "-g", path]
