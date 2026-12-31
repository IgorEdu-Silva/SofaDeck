import struct
from pathlib import Path

from .covers import saved
from .gamelist import by_name, image
from .paths import CONFIG_HOME
from .sony_trophies import Archive, icon_name, presented, recorded

HOME = CONFIG_HOME / "rpcs3"
GAMES = HOME / "games.yml"
HARD_DRIVE = HOME / "dev_hdd0"
INPUT_CONFIGS = HOME / "input_configs"
CONSOLE = "PlayStation 3"
INSTALLED_GAMES = {"HG", "DG"}
TEXT = 0x0204
trophies_read = {}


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


def content_of(folder):
    return folder / "PS3_GAME" if (folder / "PS3_GAME").is_dir() else folder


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
        if game := described(folder, content_of(folder)):
            found[game["path"]] = game
    for folder in sorted((HARD_DRIVE / "game").glob("*")):
        game = described(folder, folder)
        if game and game["category"] in INSTALLED_GAMES:
            found.setdefault(game["path"], game)
    return by_name(found.values())


def moment_of(path):
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def trophies(path):
    archives = sorted((content_of(Path(path)) / "TROPDIR").glob("*/TROPHY.TRP"))
    if not archives:
        return []
    group = archives[0].parent.name
    record = max(HARD_DRIVE.glob(f"home/*/trophy/{group}/TROPUSR.DAT"), key=moment_of, default=HARD_DRIVE / "absent")
    moments = record, moment_of(record), moment_of(archives[0])
    if trophies_read.get(path, (None, None))[0] != moments:
        archive = Archive(archives[0])
        trophies_read[path] = moments, presented(
            archive.trophies(), recorded(record),
            lambda number: image(record.parent / icon_name(number)) or archive.icon(group, number))
    return trophies_read[path][1]


def game_arguments(path):
    return ["--no-gui", "--fullscreen", path]
