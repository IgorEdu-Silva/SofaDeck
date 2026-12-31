import json
import os
import shutil

from .paths import CONFIG_HOME, DATA_HOME

RECORD = CONFIG_HOME / "sofadeck" / "controles.json"
BACKUPS = DATA_HOME / "sofadeck" / "controles-originais"
written = set()


def read_text(path):
    try:
        return path.read_bytes().decode("utf-8", "surrogateescape")
    except FileNotFoundError:
        return ""


def line_end(text):
    return "\r\n" if "\r\n" in text else "\n"


def write_text(path, text, owner):
    path = path.resolve()
    original = BACKUPS / owner / path.name
    if path.is_file() and not original.exists():
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, original)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.sofadeck")
    temporary.write_bytes(text.encode("utf-8", "surrogateescape"))
    if path.is_file():
        shutil.copymode(path, temporary)
    os.replace(temporary, path)
    written.add(owner)


def read_record():
    try:
        record = json.loads(RECORD.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def remember(owner, value):
    record = {**read_record(), owner: value}
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    temporary = RECORD.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    os.replace(temporary, RECORD)


def section_span(lines, section):
    start = next((number for number, line in enumerate(lines) if line.strip() == f"[{section}]"), None)
    if start is None:
        return None
    end = next((number for number in range(start + 1, len(lines)) if lines[number].lstrip().startswith("[")), len(lines))
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    return start + 1, end


def section_values(lines, section):
    span = section_span(lines, section)
    pairs = (line.partition("=") for line in lines[slice(*span)]) if span else ()
    return [(key.strip(), value.strip()) for key, mark, value in pairs if mark]


def add_values(lines, section, values, separator=" = "):
    span = section_span(lines, section)
    added = [f"{key}{separator}{value}" for key, value in values]
    if span:
        return [*lines[:span[1]], *added, *lines[span[1]:]]
    return [*lines, *([""] if lines and lines[-1].strip() else []), f"[{section}]", *added]


def replace_value(lines, section, key, value, separator=" = "):
    start, end = section_span(lines, section)
    return [
        f"{key}{separator}{value}" if start <= number < end and line.partition("=")[0].strip() == key else line
        for number, line in enumerate(lines)
    ]


def with_setting(lines, section, key, value, unwanted):
    current = dict(section_values(lines, section)).get(key)
    if current is None:
        return add_values(lines, section, [(key, value)])
    return replace_value(lines, section, key, value) if current.lower() in unwanted else lines
