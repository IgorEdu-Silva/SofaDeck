import re
import struct
from bisect import bisect_left

FOOTER = 48
TRAILER = 8
PAGE = 32768
LOG_HEADER = 7
BATCH_HEADER = 12
FULL, FIRST, MIDDLE, LAST = 1, 2, 3, 4
SNAPPY = 1
LENGTH_BEFORE_URI = re.compile(rb"#(?:[\x01-\x7f]|[\x80-\xff][\x01-\x7f])(?=spotify:)")


class DamagedDatabase(Exception):
    pass


def varint(data, position):
    result = shift = 0
    while True:
        byte = data[position]
        position += 1
        result |= (byte & 127) << shift
        if byte < 128:
            return result, position
        shift += 7


def sort_key(key):
    return LENGTH_BEFORE_URI.sub(b"#", key)


def decompress(data):
    _, position = varint(data, 0)
    output = bytearray()
    while position < len(data):
        tag = data[position]
        position += 1
        kind = tag & 3
        if kind == 0:
            length = tag >> 2
            if length >= 60:
                size = length - 59
                length = int.from_bytes(data[position:position + size], "little")
                position += size
            length += 1
            output += data[position:position + length]
            position += length
            continue
        if kind == 1:
            length = (tag >> 2 & 7) + 4
            offset = (tag >> 5) << 8 | data[position]
            position += 1
        else:
            size = 2 if kind == 2 else 4
            length = (tag >> 2) + 1
            offset = int.from_bytes(data[position:position + size], "little")
            position += size
        start = len(output) - offset
        if start < 0 or offset == 0:
            raise DamagedDatabase
        if offset >= length:
            output += output[start:start + length]
        else:
            output += (output[start:] * (length // offset + 1))[:length]
    return bytes(output)


class Table:
    def __init__(self, path):
        self.data = path.read_bytes()
        footer = self.data[-FOOTER:]
        position = 0
        for _ in range(2):
            _, position = varint(footer, position)
        offset, position = varint(footer, position)
        size, position = varint(footer, position)
        self.limits = []
        self.places = []
        for key, value in self._block(offset, size):
            start, position = varint(value, 0)
            length, _ = varint(value, position)
            self.limits.append(sort_key(key[:-TRAILER]))
            self.places.append((start, length))
        self.blocks = {}

    def _block(self, offset, size):
        content = self.data[offset:offset + size]
        if self.data[offset + size] == SNAPPY:
            content = decompress(content)
        restarts = struct.unpack("<I", content[-4:])[0]
        end = len(content) - 4 - 4 * restarts
        position = 0
        key = b""
        while position < end:
            shared, position = varint(content, position)
            own, position = varint(content, position)
            length, position = varint(content, position)
            key = key[:shared] + content[position:position + own]
            position += own
            yield key, content[position:position + length]
            position += length

    def find(self, key, order):
        place = bisect_left(self.limits, order)
        while place < len(self.limits):
            if place not in self.blocks:
                newest = {}
                for stored, value in self._block(*self.places[place]):
                    mark = int.from_bytes(stored[-TRAILER:], "little")
                    known = newest.get(stored[:-TRAILER])
                    if not known or known[0] < mark >> 8:
                        newest[stored[:-TRAILER]] = (mark >> 8, value if mark & 255 else None)
                self.blocks[place] = newest
            if key in self.blocks[place]:
                return self.blocks[place][key]
            if self.limits[place] != order:
                return None
            place += 1
        return None


def read_log(path):
    data = path.read_bytes()
    entries = {}
    position = 0
    pending = b""
    while position + LOG_HEADER <= len(data):
        left = PAGE - position % PAGE
        if left < LOG_HEADER:
            position += left
            continue
        length, kind = struct.unpack("<HB", data[position + 4:position + LOG_HEADER])
        start = position + LOG_HEADER
        if kind not in (FULL, FIRST, MIDDLE, LAST) or start + length > len(data):
            break
        pending = (b"" if kind in (FULL, FIRST) else pending) + data[start:start + length]
        position = start + length
        if kind in (FULL, LAST) and len(pending) >= BATCH_HEADER:
            read_batch(pending, entries)
    return entries


def read_batch(batch, entries):
    sequence, count = struct.unpack("<QI", batch[:BATCH_HEADER])
    position = BATCH_HEADER
    for number in range(count):
        present = batch[position]
        size, position = varint(batch, position + 1)
        key = batch[position:position + size]
        position += size
        value = None
        if present:
            size, position = varint(batch, position)
            value = batch[position:position + size]
            position += size
        entries[key] = (sequence + number, value)


class Database:
    def __init__(self, folder):
        self.tables = [Table(path) for path in sorted(folder.glob("*.ldb"))]
        self.logs = [read_log(path) for path in sorted(folder.glob("*.log"))]

    def get(self, key):
        order = sort_key(key)
        found = [entry for log in self.logs if (entry := log.get(key))]
        found += [entry for table in self.tables if (entry := table.find(key, order))]
        return max(found, key=lambda entry: entry[0])[1] if found else None

    def first_with(self, prefix, part):
        order = sort_key(prefix)
        found = [key for log in self.logs for key in log if key.startswith(prefix) and part in key]
        for table in self.tables:
            for place in range(bisect_left(table.limits, order), len(table.limits)):
                keys = [stored[:-TRAILER] for stored, _ in table._block(*table.places[place])]
                found += [key for key in keys if key.startswith(prefix) and part in key]
                if sort_key(keys[-1]) > order and not keys[-1].startswith(prefix):
                    break
        return next((key for key in found if self.get(key)), None)
