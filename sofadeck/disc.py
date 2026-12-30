import hashlib
import re
from pathlib import Path

SECTOR = 2048
RAW_SECTOR = 2352
RAW_MARK = b"\x00" + b"\xff" * 10 + b"\x00"
RAW_STARTS = {1: 16, 2: 24}
DESCRIPTOR = 16
FOLDER_FLAG = 2
HASHED_LIMIT = 64 << 20
PLAYSTATION_PROGRAM = b"PS-X EXE"
SHEET_FILE = re.compile(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))', re.IGNORECASE | re.MULTILINE)


class Disc:
    def __init__(self, file):
        self.file = file
        start = file.read(16)
        self.size, self.start = SECTOR, 0
        if start[:12] == RAW_MARK:
            self.size, self.start = RAW_SECTOR, RAW_STARTS.get(start[15], 24)

    def sector(self, number):
        self.file.seek(number * self.size + self.start)
        return self.file.read(SECTOR)

    def read(self, first, size):
        amount = -(-size // SECTOR)
        return b"".join(self.sector(first + number) for number in range(amount))[:size]

    def _entries(self, first, size):
        for number in range(-(-size // SECTOR)):
            content = self.sector(first + number)
            position = 0
            while position + 33 < len(content) and content[position]:
                length = content[position]
                record = content[position:position + length]
                name = record[33:33 + record[32]].decode(errors="replace").partition(";")[0].upper()
                yield name, int.from_bytes(record[2:6], "little"), int.from_bytes(record[10:14], "little"), record[25]
                position += length

    def find(self, path):
        root = self.sector(DESCRIPTOR)[156:190]
        if len(root) < 34:
            return None
        place = int.from_bytes(root[2:6], "little"), int.from_bytes(root[10:14], "little")
        *folders, name = path.upper().split("\\")
        for folder in folders:
            place = next((entry[1:3] for entry in self._entries(*place) if entry[0] == folder and entry[3] & FOLDER_FLAG), None)
            if not place:
                return None
        return next((entry[1:3] for entry in self._entries(*place) if entry[0] == name), None)


def _first_track(path):
    if path.suffix.lower() != ".cue":
        return path
    match = SHEET_FILE.search(path.read_text(errors="replace"))
    return path.parent / (match.group(1) or match.group(2)) if match else path


def _program(disc, key, prefix):
    settings = disc.find("SYSTEM.CNF")
    if not settings:
        return ""
    content = disc.read(settings[0], min(settings[1], SECTOR)).decode(errors="replace")
    match = re.search(rf"^{key}\s*=\s*(?:{prefix})?\\*([^\s;]+)", content, re.MULTILINE)
    return match.group(1) if match else ""


def _hash(disc, name):
    place = disc.find(name) if name else None
    if not place:
        return ""
    first, size = place
    header = disc.sector(first)
    if header.startswith(PLAYSTATION_PROGRAM):
        size = int.from_bytes(header[28:32], "little") + SECTOR
    digest = hashlib.md5(name.encode(), usedforsecurity=False)
    digest.update(disc.read(first, min(size, HASHED_LIMIT)))
    return digest.hexdigest()


def fingerprint(path, second_generation):
    try:
        with _first_track(Path(path)).open("rb") as file:
            disc = Disc(file)
            if second_generation:
                return _hash(disc, _program(disc, "BOOT2", "cdrom0:"))
            return _hash(disc, _program(disc, "BOOT", "cdrom:") or "PSX.EXE")
    except (OSError, ValueError):
        return ""
