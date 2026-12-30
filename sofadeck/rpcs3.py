import struct
from pathlib import Path

from .covers import saved
from .gamelist import by_name, image
from .paths import CONFIG_HOME

HOME = CONFIG_HOME / "rpcs3"
GAMES = HOME / "games.yml"
HARD_DRIVE = HOME / "dev_hdd0"
CONSOLE = "PlayStation 3"
INSTALLED_GAMES = {"HG", "DG"}
TEXT = 0x0204


def properties(path):
    values = {}
    try:
        content = path.read_bytes()
        keys, data, amount = struct.unpack_from("<III", content, 8)
        for number in range(amount):
            key, kind, size, _, place = struct.unpack_from("<HHIII", content, 20 + number * 16)
            if kind == TEXT:
                name = content[keys + key:content.index(b"\0", keys + key)].decode()
                value = content[data + place:data + place + size].split(b"\0")[0]
                values[name] = value.decode(errors="replace")
    except (OSError, ValueError, struct.error):
        return {}
    return values


def disc_folders():
    try:
        lines = GAMES.read_text(errors="replace").splitlines()
    except OSError:
        return []
    places = (line.partition(": ")[2].strip().strip('"') for line in lines)
    return [Path(place) for place in places if Path(place).is_absolute()]


def described(folder, content):
    values = properties(content / "PARAM.SFO")
    if not (content / "USRDIR/EBOOT.BIN").is_file():
        return None
    code = values.get("TITLE_ID", "")
    icon = image(content / "ICON0.PNG")
    drawn = saved(CONSOLE, code)
    return {
        "name": " ".join(values.get("TITLE", folder.name).split()), "path": str(folder), "category": values.get("CATEGORY", ""),
        "cover": drawn or icon, "code": code, "fallback": icon, "needs_cover": not drawn, "hero": image(content / "PIC1.PNG"),
    }


def games():
    found = {}
    for folder in disc_folders():
        content = folder / "PS3_GAME" if (folder / "PS3_GAME").is_dir() else folder
        if game := described(folder, content):
            found[game["path"]] = game
    for folder in sorted((HARD_DRIVE / "game").glob("*")):
        game = described(folder, folder)
        if game and game["category"] in INSTALLED_GAMES:
            found.setdefault(game["path"], game)
    return by_name(found.values())


def game_arguments(path):
    return ["--no-gui", "--fullscreen", path]
