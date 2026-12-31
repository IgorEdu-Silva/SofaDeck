import re
import struct
import zipfile
from functools import lru_cache
from pathlib import Path

from ..gamelist import cover, readable_name

DEPTH = 5
MOST_FILES = 20000
SYSTEM_PLACES = ("/usr", "/bin", "/opt", "/nix", "/app")
SYSTEM_FOLDERS = {"linux", "windows"}
COVER_FOLDERS = ("covers", "Covers", "capas")
GAMECUBE_MARK = bytes.fromhex("c2339f3d")
WII_MARK = bytes.fromhex("5d1c9ea3")
DISC_PLACES = {".wbfs": 0x200, ".ciso": 0x8000}
PACKED = {".rvz", ".wia"}
UNIT = 0x200
WINDOWS_PROGRAMS = re.compile(r"^[A-Za-z]:\\(?:windows|program files(?: \(x86\))?)$", re.IGNORECASE)


def neighbours(program):
    root = program.parent.parent if program.parent.name.lower() in SYSTEM_FOLDERS else program.parent
    alone = root == Path.home() or len(root.parts) < 3 or str(root).startswith(SYSTEM_PLACES) or WINDOWS_PROGRAMS.match(str(root))
    return [] if alone or not root.is_absolute() else [root]


def files_in(folder, depth=DEPTH):
    waiting = [(folder, 0)]
    seen = 0
    while waiting and seen < MOST_FILES:
        place, level = waiting.pop(0)
        try:
            entries = sorted(place.iterdir(), key=lambda path: path.name.lower())
        except OSError:
            continue
        for path in entries:
            seen += 1
            if path.name.startswith("."):
                continue
            try:
                if path.is_dir():
                    if level < depth and not path.name.endswith((".home", ".config")):
                        waiting.append((path, level + 1))
                elif path.is_file():
                    yield path
            except OSError:
                continue


def picture_for(path):
    return cover(path.parent, path.stem) or next(
        (found for name in COVER_FOLDERS for place in (path.parent, path.parent.parent) if (found := cover(place / name, path.stem))), "")


def entry(path, root, system, code="", name="", picture=""):
    return {"name": name or readable_name(path, root), "path": str(path), "system": system, "code": code, "cover": picture or picture_for(path)}


def read_at(path, place, size):
    try:
        with open(path, "rb") as file:
            file.seek(place)
            return file.read(size)
    except OSError:
        return b""


@lru_cache(maxsize=1024)
def _disc(path, ending, _changed):
    if ending in PACKED:
        kind = read_at(path, 0x48, 4)
        code = read_at(path, 0x58, 6)
        system = {1: "GameCube", 2: "Wii"}.get(struct.unpack(">I", kind)[0], "") if len(kind) == 4 else ""
    else:
        header = read_at(path, DISC_PLACES.get(ending, 0), 0x20)
        code = header[:6]
        system = "Wii" if header[0x18:0x1C] == WII_MARK else "GameCube" if header[0x1C:0x20] == GAMECUBE_MARK else ""
    text = code.decode("ascii", "replace")
    return system, text if text.isalnum() and len(text) == 6 else ""


def disc(path):
    try:
        return _disc(path, path.suffix.lower(), path.stat().st_mtime)
    except OSError:
        return "", ""


def ds_code(path):
    text = read_at(path, 0x0C, 4).decode("ascii", "replace")
    return text if len(text) == 4 and text.isalnum() else ""


def _title_icon(path, start):
    header = read_at(path, start, UNIT)
    if header[0x100:0x104] != b"NCCH":
        return "", ""
    product = header[0x150:0x160].split(b"\0")[0].decode("ascii", "replace")
    code = product.rpartition("-")[2] if product.startswith(("CTR-", "KTR-")) else ""
    exefs = start + struct.unpack_from("<I", header, 0x1A0)[0] * UNIT
    listing = read_at(path, exefs, UNIT)
    for number in range(min(10, len(listing) // 16)):
        name, place, _ = struct.unpack_from("<8sII", listing, number * 16)
        if name.rstrip(b"\0") == b"icon":
            icon = read_at(path, exefs + UNIT + place, 0x2008)
            if icon[:4] == b"SMDH":
                titles = [icon[8 + 0x200 * language:][:0x80].decode("utf-16-le", "replace").split("\0")[0] for language in (9, 1, 0)]
                return code, " ".join(next((title for title in titles if title.strip()), "").split())
    return code, ""


def portable_title(path):
    start = read_at(path, 0x100, 0x24)
    if start[:4] == b"NCSD":
        return _title_icon(path, struct.unpack_from("<I", start, 0x20)[0] * UNIT)
    return _title_icon(path, 0)


@lru_cache(maxsize=4096)
def _packed_endings(path, _changed):
    try:
        with zipfile.ZipFile(path) as package:
            return {Path(name).suffix.lower() for name in package.namelist()}
    except (OSError, zipfile.BadZipFile, ValueError, NotImplementedError):
        return set()


def carries(path, endings):
    if path.suffix.lower() != ".zip":
        return True
    try:
        return not _packed_endings(path, path.stat().st_mtime).isdisjoint(endings)
    except OSError:
        return False


def sfo_values(path):
    data = read_at(path, 0, 1 << 16)
    if data[:4] != b"\0PSF" or len(data) < 20:
        return {}
    names, values, count = struct.unpack_from("<III", data, 8)
    found = {}
    for number in range(min(count, 128)):
        name, _, length, _, place = struct.unpack_from("<HHIII", data, 20 + number * 16)
        key = data[names + name:].split(b"\0")[0].decode("ascii", "replace")
        found[key] = data[values + place:values + place + length].split(b"\0")[0].decode("utf-8", "replace")
    return found
