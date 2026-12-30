import re
import struct
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QUrl

IMAGES = (".png", ".jpg", ".jpeg", ".webp")
TEXT_LIMIT = 512
DISC_START = 1 << 20
DISC_SERIAL = re.compile(rb"BOOT2?\s*=\s*cdrom0?:\\*([A-Z]{4})[_-](\d{3})\.?(\d{2})")
MARKS = re.compile(r"\[[^\]]*\]|\([^)]*\)?")
DISC = re.compile(r"\((?:disc|disk|cd|disco)\s*(\d+)[^)]*\)", re.IGNORECASE)
NUMBERED = re.compile(r"^\d{3,4} - ")
DISC_NUMBER = re.compile(r" \(Disco \d+\)$")
SITE = re.compile(r"^(?:www\.)?[\w-]+\.(?:com|net|org)\b\s*", re.IGNORECASE)


def image(path):
    return QUrl.fromLocalFile(str(path)).toString() if path and Path(path).is_file() else ""


def cover(folder, *names):
    return next((image(folder / f"{name}{kind}") for name in names if name for kind in IMAGES
                 if (folder / f"{name}{kind}").is_file()), "")


def configured(config, section, *keys):
    found = []
    current = ""
    try:
        lines = config.read_text(errors="replace").splitlines()
    except OSError:
        return found
    for line in lines:
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
        elif current == section and "=" in line:
            key, value = (part.strip() for part in line.split("=", 1))
            if key in keys and value:
                found.append((key, value))
    return found


def folder_files(config, formats):
    found = {}
    for key, value in configured(config, "GameList", "Paths", "RecursivePaths"):
        folder = Path(value)
        if not folder.is_absolute():
            continue
        try:
            paths = sorted(folder.rglob("*") if key == "RecursivePaths" else folder.glob("*"))
        except OSError:
            continue
        for path in paths:
            if path.suffix.lower() in formats and path.is_file():
                found.setdefault(path, folder)
    return found


def covers_folder(config, home):
    chosen = next((value for _, value in configured(config, "Folders", "Covers")), "covers")
    return home / chosen


def read_cache(path):
    try:
        return path.read_bytes()
    except OSError:
        return b""


def cached_texts(cache, path, amount):
    name = str(path).encode()
    position = cache.find(struct.pack("<I", len(name)) + name)
    texts = []
    if position >= 0:
        position += 4 + len(name)
        while len(texts) < amount and position + 4 <= len(cache):
            size = struct.unpack_from("<I", cache, position)[0]
            if size > TEXT_LIMIT:
                break
            texts.append(cache[position + 4:position + 4 + size].decode(errors="replace"))
            position += 4 + size
    return texts + [""] * (amount - len(texts))


@lru_cache(maxsize=512)
def _serial_of(path, _changed):
    try:
        with path.open("rb") as disc:
            match = DISC_SERIAL.search(disc.read(DISC_START))
    except OSError:
        return ""
    return "{}-{}{}".format(*(part.decode() for part in match.groups())) if match else ""


def disc_serial(path):
    try:
        return _serial_of(path, path.stat().st_mtime)
    except OSError:
        return ""


def readable_name(path, root):
    source = path.stem
    if SITE.match(source):
        source = path.parent.name if path.parent != root else SITE.sub("", source)
    disc = DISC.search(source) or DISC.search(path.stem)
    name = re.sub(r"\s+", " ", MARKS.sub("", source)).strip() or path.stem
    return f"{name} (Disco {disc.group(1)})" if disc else name


def shared_name(name):
    plain = DISC_NUMBER.sub("", NUMBERED.sub("", name)).lower()
    return "".join(letter for letter in plain if letter.isalnum())


def share_covers(games):
    covered = {shared_name(game["name"]): game["cover"] for game in games if game["cover"]}
    for game in games:
        game["cover"] = game["cover"] or covered.get(shared_name(game["name"]), "")
    return games


def by_name(games):
    return sorted(games, key=lambda game: game["name"].lower())
