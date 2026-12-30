import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path

from .covers import saved
from .gamelist import by_name, image
from .paths import DATA_HOME

HOME = DATA_HOME / "com.recomplauncher.app"
STALE_AFTER = 6 * 3600
SITE_IS_SLOW = "recomplauncher.com was slow"
PROCESS = "recomplauncher"
SHELF = "recomplauncher"
CONSOLE = ""
DETAILS = ("cover", "grid", "hero", "origin", "game", "retroachievements")
DIRECT_OPTIONS = {"bloodborne-pc": "--play"}
artwork_read = {"time": None, "games": {}}


def catalog_time():
    try:
        return (HOME / "cache/pc-catalog.json").stat().st_mtime
    except OSError:
        return 0


def catalog_is_stale():
    return time.time() - catalog_time() > STALE_AFTER


def trail_position():
    try:
        return (HOME / "launcher-trail.log").stat().st_size
    except OSError:
        return 0


def gave_up_on_site(position):
    try:
        with (HOME / "launcher-trail.log").open("rb") as file:
            file.seek(position)
            return SITE_IS_SLOW in file.read().decode(errors="replace")
    except OSError:
        return False


def library():
    try:
        data = json.loads((HOME / "library.json").read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) and isinstance(data.get("installed"), dict) else {}


def game_artwork():
    moment = catalog_time()
    if artwork_read["time"] != moment:
        try:
            entries = json.loads((HOME / "cache/pc-catalog.json").read_text())["apps"]
            games = {entry["id"]: {kind: entry.get(kind) for kind in DETAILS} for entry in entries}
        except (OSError, ValueError, KeyError, TypeError):
            games = {}
        artwork_read.update(time=moment, games=games)
    return artwork_read["games"]


def saved_image(address):
    return image(HOME / "cache/img" / hashlib.sha256(address.encode()).hexdigest()[:32]) if address else ""


def games():
    installed = library().get("installed", {})
    artwork = game_artwork() if installed else {}
    found = []
    for game_id, game in installed.items():
        addresses = artwork.get(game_id, {})
        hero = saved_image(addresses.get("hero"))
        cover = image(game.get("cover_file")) or saved_image(addresses.get("cover")) or saved(SHELF, game_id)
        found.append({"name": str(game.get("name") or game_id), "path": game_id, "cover": cover, "hero": hero,
                      "code": game_id, "source": addresses.get("cover") or ""})
    return by_name(found)


def game_arguments(game_id):
    return ["--play", game_id]


def is_running():
    for name in Path("/proc").glob("[0-9]*/comm"):
        try:
            if name.read_text().strip() == PROCESS:
                return True
        except OSError:
            continue
    return False


def _save_library(data):
    path = HOME / "library.json"
    temporary = path.with_name("library.json.sofadeck")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    shutil.copymode(path, temporary)
    os.replace(temporary, path)


def set_direct(game_id, wanted, added):
    option = DIRECT_OPTIONS.get(game_id)
    if not option or not (wanted or added) or is_running():
        return added
    data = library()
    game = data.get("installed", {}).get(game_id)
    if not game:
        return added
    arguments = str(game.get("args") or "")
    written = re.compile(rf"(?:^|\s+){re.escape(option)}(?=\s|$)")
    present = bool(written.search(arguments))
    if wanted == present:
        return added and present
    game["args"] = f"{arguments} {option}".strip() if wanted else written.sub("", arguments, count=1).strip()
    _save_library(data)
    return wanted
