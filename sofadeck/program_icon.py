import hashlib
import mmap
import struct

from .paths import DATA_HOME

FOLDER = DATA_HOME / "sofadeck" / "icones"
ICON, ICON_GROUP = 3, 14
SUBFOLDER = 0x80000000


def entries_of(data, base, offset):
    named, numbered = struct.unpack_from("<HH", data, base + offset + 12)
    return [struct.unpack_from("<II", data, base + offset + 16 + number * 8) for number in range(named + numbered)]


def first_leaf(data, base, offset):
    while offset & SUBFOLDER:
        offset = entries_of(data, base, offset & ~SUBFOLDER)[0][1]
    return struct.unpack_from("<II", data, base + offset)


def extracted(data):
    start = struct.unpack_from("<I", data, 0x3C)[0]
    amount, optional = struct.unpack_from("<H", data, start + 6)[0], struct.unpack_from("<H", data, start + 20)[0]
    wide = struct.unpack_from("<H", data, start + 24)[0] == 0x20B
    resources = struct.unpack_from("<I", data, start + 24 + (112 if wide else 96) + 16)[0]
    sections = [struct.unpack_from("<IIII", data, start + 24 + optional + number * 40 + 8) for number in range(amount)]

    def place(address):
        return next(address - virtual + raw for size, virtual, raw_size, raw in sections if virtual <= address < virtual + max(size, raw_size))

    base = place(resources)
    kinds = {name: offset for name, offset in entries_of(data, base, 0)}
    images = {name: offset for name, offset in entries_of(data, base, kinds[ICON] & ~SUBFOLDER)}
    address, _ = first_leaf(data, base, kinds[ICON_GROUP])
    header = place(address)
    choices = [struct.unpack_from("<BBBBHHIH", data, header + 6 + number * 14)
               for number in range(struct.unpack_from("<H", data, header + 4)[0])]
    chosen = max(choices, key=lambda choice: (choice[0] or 256, choice[5]))
    address, size = first_leaf(data, base, images[chosen[7]])
    content = data[place(address):place(address) + size]
    return struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", *chosen[:6], size, 22) + content


def saved(path):
    try:
        mark = f"{path}{path.stat().st_mtime_ns}".encode()
        target = FOLDER / f"{hashlib.sha256(mark).hexdigest()[:24]}.ico"
        if not target.is_file():
            with path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
                content = extracted(data)
            FOLDER.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        return str(target)
    except (OSError, ValueError, KeyError, IndexError, StopIteration, struct.error):
        return ""
