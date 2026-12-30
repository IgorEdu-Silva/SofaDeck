import struct
from pathlib import Path
from xml.etree import ElementTree

from .gamelist import image
from .paths import DATA_HOME

LANGUAGES = ("TROP_17", "TROP_07", "TROP", "TROPCONF")
SAVED_ICONS = DATA_HOME / "sofadeck" / "conquistas" / "icones"
ARCHIVE_MARK = 0xDCA24D00
ARCHIVE_HEADER = ">IIQII"
ENTRY_SIZE = 64
RECORD_START = 0x30
TABLE_SIZE = 32
STATES = 6
TICKS_TO_1970 = 62135596800
TICKS_PER_SECOND = 1000000


def described(content):
    try:
        root = ElementTree.fromstring(content)
    except (ElementTree.ParseError, ValueError):
        return []
    return [{
        "number": int(trophy.get("id")), "title": trophy.findtext("name") or "", "detail": trophy.findtext("detail") or "",
        "hidden": trophy.get("hidden") == "yes", "earned": trophy.get("unlockstate") == "true",
        "moment": int(trophy.get("timestamp")) if (trophy.get("timestamp") or "").isdecimal() else 0,
    } for trophy in root.iter("trophy") if (trophy.get("id") or "").isdecimal()]


def presented(trophies, earned, badge_of):
    return [{
        "title": trophy["title"], "detail": trophy["detail"], "hidden": trophy["hidden"],
        "earned": trophy["number"] in earned, "moment": earned.get(trophy["number"], 0),
        "badge": badge_of(trophy["number"]), "order": trophy["number"],
    } for trophy in trophies]


def icon_name(number):
    return f"TROP{number:03d}.PNG"


class Archive:
    def __init__(self, path):
        self.path = Path(path)
        self.places = {}
        try:
            with self.path.open("rb") as file:
                mark, _, _, amount, _ = struct.unpack(ARCHIVE_HEADER, file.read(struct.calcsize(ARCHIVE_HEADER)))
                file.seek(ENTRY_SIZE)
                entries = file.read(amount * ENTRY_SIZE) if mark == ARCHIVE_MARK else b""
        except (OSError, struct.error):
            return
        for start in range(0, len(entries) - ENTRY_SIZE + 1, ENTRY_SIZE):
            name = entries[start:start + 32].split(b"\0")[0].decode(errors="replace")
            self.places[name] = struct.unpack_from(">QQ", entries, start + 32)

    def read(self, name):
        if name not in self.places:
            return b""
        place, size = self.places[name]
        try:
            with self.path.open("rb") as file:
                file.seek(place)
                return file.read(size)
        except OSError:
            return b""

    def trophies(self):
        listings = [described(self.read(f"{name}.SFM")) for name in LANGUAGES]
        return next((found for found in listings if any(trophy["title"] for trophy in found)), [])

    def icon(self, group, number):
        target = SAVED_ICONS / group / icon_name(number)
        if not target.is_file():
            content = self.read(icon_name(number))
            if not content:
                return ""
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            except OSError:
                return ""
        return image(target)


def recorded(path):
    try:
        content = path.read_bytes()
        tables = struct.unpack_from(">I", content, 8)[0]
        for number in range(tables):
            kind, size, _, amount, place = struct.unpack_from(">IIIIQ", content, RECORD_START + number * TABLE_SIZE)
            if kind == STATES:
                rows = [struct.unpack_from(">IIIIQQ", content, place + 16 + row * (size + 16)) for row in range(amount)]
                return {trophy: max(0, moment // TICKS_PER_SECOND - TICKS_TO_1970) for trophy, state, _, _, moment, _ in rows if state}
    except (OSError, struct.error):
        pass
    return {}
