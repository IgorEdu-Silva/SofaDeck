import re

from .covers import saved
from .gamelist import (
    by_name, cached_texts, configured, cover, covers_folder, disc_serial, folder_files, read_cache, readable_name, share_covers,
)
from .paths import DATA_HOME

HOME = DATA_HOME / "duckstation"
CONFIG = HOME / "settings.ini"
FORMATS = {".cue", ".bin", ".img", ".iso", ".chd", ".pbp", ".ecm", ".mds", ".m3u"}
TRACKS = {".bin", ".img"}
SHEET = ".cue"
CONSOLE = "PlayStation 1"
SHEET_FILE = re.compile(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))', re.IGNORECASE | re.MULTILINE)


def complete_sheet(path):
    try:
        names = [quoted or plain for quoted, plain in SHEET_FILE.findall(path.read_text(errors="replace"))]
    except OSError:
        return False
    return bool(names) and all((path.parent / name).is_file() for name in names)


def games():
    files = folder_files(CONFIG, FORMATS)
    sheets = {path for path in files if path.suffix.lower() == SHEET and complete_sheet(path)}
    described = {path.parent for path in sheets}
    cache = read_cache(HOME / "cache/gamelist.cache")
    covers = covers_folder(CONFIG, HOME)
    found = []
    for path, root in files.items():
        kind = path.suffix.lower()
        if (kind == SHEET and path not in sheets) or (kind in TRACKS and path.parent in described):
            continue
        serial = cached_texts(cache, path, 1)[0] or disc_serial(path)
        name = readable_name(path, root)
        found.append({"name": name, "path": str(path), "code": serial,
                      "cover": cover(covers, serial, path.stem, name) or saved(CONSOLE, serial)})
    return by_name(share_covers(found))


def achievements_on():
    return ("Enabled", "true") in configured(CONFIG, "Cheevos", "Enabled")


def game_arguments(path):
    return ["-batch", "-fullscreen", "--", path]
