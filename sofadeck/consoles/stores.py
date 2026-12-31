import json
import re
import struct
import xml.etree.ElementTree as ElementTree
from urllib.parse import unquote

from ..pad_files import add_values, line_end, read_text, section_span, write_text

HEADER = re.compile(r"^\s*\[(.+)\]\s*$")
ESCAPE = re.compile(r'\\(?:x([0-9a-fA-F]+)|(.))', re.DOTALL)
PLAIN_ESCAPES = {"a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", "0": "\0"}
VARIANT = "@Variant("
INTEGER = re.compile(r"^-?\d+$")
DECIMAL = re.compile(r"^-?\d+\.\d+$")
SWITCH_WORDS = {"true", "false"}


class Settings:
    def __init__(self, path, owner):
        self.path = path
        self.owner = owner
        self.load()

    def load(self):
        self.text = read_text(self.path)
        self.read()

    def read(self):
        raise NotImplementedError

    def entries(self):
        raise NotImplementedError

    def get(self, section, key):
        raise NotImplementedError

    def set(self, section, key, value):
        raise NotImplementedError

    def content(self):
        raise NotImplementedError

    def save(self):
        content = self.content()
        if content != self.text:
            write_text(self.path, content, self.owner)
            self.text = content


class LineSettings(Settings):
    separator = " = "
    notes_beside = False
    notes_above = False
    quotes = False
    mark = "="

    def read(self):
        self.lines = self.text.splitlines()

    def _parts(self, line):
        if not line.strip() or line.lstrip()[0] in "#;":
            return None
        key, mark, rest = line.partition(self.mark)
        if not mark or not key.strip():
            return None
        lead = key + mark + rest[:len(rest) - len(rest.lstrip())]
        rest = rest.lstrip()
        value, note = rest.rstrip(), ""
        if self.notes_beside:
            match = re.match(r'("(?:[^"\\]|\\.)*"|\'[^\']*\'|[^#]*?)(\s*#.*)?$', rest)
            if match:
                value, note = match.group(1).rstrip(), rest[len(match.group(1).rstrip()):]
        return key.strip(), lead, value, note

    def _walk(self):
        section = ""
        above = []
        for number, line in enumerate(self.lines):
            header = HEADER.match(line)
            if header and self.mark == "=":
                section = header.group(1)
                above = []
                continue
            if line.lstrip().startswith("#"):
                above.append(line.lstrip("# ").strip())
                continue
            parts = self._parts(line)
            if parts:
                yield number, section, parts, " ".join(above)
            above = []

    def decode(self, raw):
        if self.quotes and len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "\"'":
            return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\") if raw[0] == '"' else raw[1:-1]
        return raw

    def encode(self, value, raw):
        if not self.quotes:
            return value
        plain = raw is None and (value in ("true", "false", "True", "False") or INTEGER.match(value) or DECIMAL.match(value))
        if plain or (raw is not None and raw[:1] not in ("\"", "'")):
            return value
        return '"{}"'.format(value.replace("\\", "\\\\").replace('"', '\\"'))

    def entries(self):
        for _, section, (key, _, raw, beside), above in self._walk():
            note = beside.strip().lstrip("# ") if self.notes_beside else above if self.notes_above else ""
            yield section, key, self.decode(raw), note

    def _find(self, section, key):
        return next(((number, parts) for number, found, parts, _ in self._walk() if (found, parts[0]) == (section, key)), None)

    def get(self, section, key):
        found = self._find(section, key)
        return self.decode(found[1][2]) if found else None

    def _write(self, section, key, value):
        found = self._find(section, key)
        if found:
            number, (_, lead, raw, note) = found
            self.lines[number] = f"{lead}{self.encode(value, raw)}{note}"
            return
        shown = self.encode(value, None)
        if section:
            self.lines = add_values(self.lines, section, [(key, shown)], self.separator)
            return
        first = next((number for number, line in enumerate(self.lines) if HEADER.match(line)), len(self.lines))
        self.lines.insert(first, f"{key}{self.separator}{shown}")

    def set(self, section, key, value):
        self._write(section, key, value)

    def remove(self, section, key):
        found = self._find(section, key)
        if found:
            del self.lines[found[0]]

    def content(self):
        end = line_end(self.text)
        return end.join(self.lines) + end if self.lines else self.text


class IniSettings(LineSettings):
    pass


class NotedIniSettings(LineSettings):
    notes_beside = True


class CompactIniSettings(LineSettings):
    separator = "="


class MupenSettings(LineSettings):
    notes_above = True
    quotes = True


class TomlSettings(LineSettings):
    notes_beside = True
    quotes = True


class YamlSettings(LineSettings):
    mark = ":"
    separator = ": "
    quotes = True

    def _parts(self, line):
        if line[:1] in " -." or line.startswith("..."):
            return None
        parts = super()._parts(line)
        return parts if parts and parts[2] else None


def unescape(text):
    found = bytearray()
    position = 0
    for match in ESCAPE.finditer(text):
        found += text[position:match.start()].encode("latin-1", "replace")
        code, letter = match.groups()
        found += bytes([int(code, 16) & 0xFF]) if code else PLAIN_ESCAPES.get(letter, letter).encode("latin-1", "replace")
        position = match.end()
    return bytes(found + text[position:].encode("latin-1", "replace"))


def variant_number(raw):
    content = unescape(raw[len(VARIANT):-1])
    return struct.unpack(">q", content[4:12])[0] if len(content) == 12 else None


def variant_with(raw, number):
    kind = unescape(raw[len(VARIANT):-1])[:4]
    packed = kind + struct.pack(">q", number)
    return VARIANT + "".join(f"\\x{byte:x}" if byte else "\\0" for byte in packed) + ")"


class QtSettings(LineSettings):
    separator = "="

    def decode(self, raw):
        if raw.startswith(VARIANT):
            number = variant_number(raw)
            return raw if number is None else str(number)
        if len(raw) > 1 and raw[0] == raw[-1] == '"':
            return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        return raw.replace("\\\\", "\\")

    def encode(self, value, raw):
        if raw and raw.startswith(VARIANT) and INTEGER.match(value):
            return variant_with(raw, int(value))
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"' if escaped != value or re.search(r"[,;=\s]", value) else value

    def entries(self):
        for section, key, value, note in super().entries():
            if not key.endswith("\\default"):
                yield section, key, value, note

    def get(self, section, key):
        if (super().get(section, f"{key}\\default") or "false") == "true":
            return None
        return super().get(section, key)

    def set(self, section, key, value):
        self._write(section, key, value)
        self._write(section, f"{key}\\default", "false")

    def shown_section(self, section):
        return unquote(section)


class XmlSettings(Settings):
    root_name = "content"

    def read(self):
        try:
            self.root = ElementTree.fromstring(self.text)
        except ElementTree.ParseError:
            self.root = ElementTree.Element(self.root_name)

    def _walk(self, node, trail):
        for child in node:
            if len(child):
                yield from self._walk(child, [*trail, child.tag])
            elif not child.attrib:
                yield "/".join(trail), child.tag, (child.text or "").strip(), ""

    def entries(self):
        seen = set()
        for entry in self._walk(self.root, []):
            if entry[:2] not in seen:
                seen.add(entry[:2])
                yield entry

    def get(self, section, key):
        node = self.root.find(f"{section}/{key}" if section else key)
        return None if node is None else (node.text or "").strip()

    def set(self, section, key, value):
        node = self.root
        for name in [*filter(None, section.split("/")), key]:
            child = node.find(name)
            node = ElementTree.SubElement(node, name) if child is None else child
        node.text = value

    def content(self):
        if self.text and ElementTree.tostring(ElementTree.fromstring(self.text)) == ElementTree.tostring(self.root):
            return self.text
        ElementTree.indent(self.root, "    ")
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + ElementTree.tostring(self.root, encoding="unicode") + "\n"


class JsonSettings(Settings):
    first_content = {}

    def read(self):
        try:
            self.data = json.loads(self.text.removeprefix("\ufeff")) if self.text else dict(self.first_content)
        except ValueError:
            self.data = None
        self.changed = False

    @staticmethod
    def _text(value):
        return str(value).lower() if isinstance(value, bool) else str(value)

    def _walk(self, node, trail):
        for key, value in node.items():
            if isinstance(value, dict):
                yield from self._walk(value, [*trail, key])
            elif isinstance(value, (bool, int, float, str)):
                yield ".".join(trail), key, self._text(value), ""

    def entries(self):
        yield from self._walk(self.data or {}, [])

    def _node(self, section, create=False):
        node = self.data if isinstance(self.data, dict) else {}
        for name in filter(None, section.split(".")):
            if not isinstance(node.get(name), dict):
                if not create:
                    return {}
                node[name] = {}
            node = node[name]
        return node

    def get(self, section, key):
        value = self._node(section).get(key)
        return self._text(value) if isinstance(value, (bool, int, float, str)) else None

    def set(self, section, key, value):
        node = self._node(section, create=True)
        if isinstance(node.get(key), str):
            typed = value
        elif value in SWITCH_WORDS:
            typed = value == "true"
        elif INTEGER.match(value):
            typed = int(value)
        elif DECIMAL.match(value):
            typed = float(value)
        else:
            typed = value
        if node.get(key) != typed or key not in node:
            node[key] = typed
            self.changed = True

    def content(self):
        return json.dumps(self.data, ensure_ascii=False, indent=2) if self.changed and self.data is not None else self.text


class SysconfSettings(Settings):
    sizes = {3: 1, 4: 2, 5: 4, 6: 8, 7: 1}

    def load(self):
        try:
            self.data = bytearray(self.path.read_bytes())
        except OSError:
            self.data = bytearray()
        self.places = {}
        self.changed = False
        if self.data[:4] == b"SCv0":
            count = struct.unpack_from(">H", self.data, 4)[0]
            for number in range(count):
                start = struct.unpack_from(">H", self.data, 6 + number * 2)[0]
                kind, length = self.data[start] >> 5, (self.data[start] & 0x1F) + 1
                name = self.data[start + 1:start + 1 + length].decode("ascii", "replace")
                if kind in self.sizes:
                    self.places[name] = (start + 1 + length, self.sizes[kind])

    def entries(self):
        return iter(())

    def get(self, section, key):
        place = self.places.get(f"{section}.{key}")
        return str(int.from_bytes(self.data[place[0]:place[0] + place[1]], "big")) if place else None

    def set(self, section, key, value):
        place = self.places.get(f"{section}.{key}")
        if place:
            self.data[place[0]:place[0] + place[1]] = int(value).to_bytes(place[1], "big")
            self.changed = True

    def save(self):
        if self.changed:
            write_text(self.path, bytes(self.data).decode("utf-8", "surrogateescape"), self.owner)
            self.changed = False


def has_section(settings, section):
    return section_span(settings.lines, section) is not None
