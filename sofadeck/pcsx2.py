from .covers import saved
from .gamelist import (
    by_name, cached_texts, configured, cover, covers_folder, disc_serial, folder_files, read_cache, readable_name, share_covers,
)
from .paths import CONFIG_HOME

HOME = CONFIG_HOME / "PCSX2"
CONFIG = HOME / "inis/PCSX2.ini"
CONSOLE = "PlayStation 2"
FORMATS = {".iso", ".chd", ".cso", ".zso", ".gz", ".bin", ".img", ".mdf"}


def games():
    cache = read_cache(HOME / "cache/gamelist.cache")
    covers = covers_folder(CONFIG, HOME)
    found = []
    for path, root in folder_files(CONFIG, FORMATS).items():
        serial, title = cached_texts(cache, path, 2)
        serial = serial or disc_serial(path)
        name = title or readable_name(path, root)
        found.append({"name": name, "path": str(path), "code": serial,
                      "cover": cover(covers, serial, path.stem, title) or saved(CONSOLE, serial)})
    return by_name(share_covers(found))


def achievements_on():
    return ("Enabled", "true") in configured(CONFIG, "Achievements", "Enabled")


def game_arguments(path):
    return ["-batch", "-fullscreen", "--", path]
