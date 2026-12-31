import json
import os
import re
from pathlib import Path

from .paths import CONFIG_HOME, DATA_HOME

RECORD = CONFIG_HOME / "sofadeck" / "botao_central.json"
FLATPAK_STEAM = Path.home() / ".var/app/com.valvesoftware.Steam/.local/share/Steam"
ACCOUNTS = "userdata/*/config/localconfig.vdf"
OWNER = "UserLocalConfigStore"
SETTING = "Controller_CheckGuideButton"
IGNORED = "0"
LINE = re.compile(rf'\s*"{SETTING}"\s+"([^"]*)"\s*$')
NAMES = "A Steam"


def steam_folders():
    return [DATA_HOME / "Steam", FLATPAK_STEAM]


def steam_is_running():
    for process in Path("/proc").glob("[0-9]*/comm"):
        try:
            if process.read_text().strip() == "steam":
                return True
        except OSError:
            continue
    return False


def read_record():
    try:
        record = json.loads(RECORD.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def write_record(record):
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    temporary = RECORD.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    os.replace(temporary, RECORD)


def _lines(path):
    return path.read_bytes().decode("utf-8", "surrogateescape").splitlines(keepends=True)


def _place(lines):
    if not lines or lines[0].strip() != f'"{OWNER}"':
        return None, None
    depth, start = 0, None
    for number, line in enumerate(lines):
        mark = line.strip()
        if mark == "{":
            depth += 1
            start = number if start is None else start
        elif mark == "}":
            depth -= 1
        elif depth == 1 and LINE.match(line):
            return start, number
    return start, None


def setting_of(path):
    lines = _lines(path)
    _, number = _place(lines)
    return None if number is None else LINE.match(lines[number])[1]


def change_setting(path, value):
    lines = _lines(path)
    start, number = _place(lines)
    if start is None:
        return False
    ending = "\r\n" if lines[start].endswith("\r\n") else "\n"
    written = [] if value is None else [f'\t"{SETTING}"\t\t"{value}"{ending}']
    if number is None:
        lines[start + 1:start + 1] = written
    else:
        lines[number:number + 1] = written
    path = path.resolve()
    temporary = path.with_name(f"{path.name}.sofadeck")
    temporary.touch(mode=0o600)
    temporary.write_bytes("".join(lines).encode("utf-8", "surrogateescape"))
    os.chmod(temporary, path.stat().st_mode & 0o777)
    os.replace(temporary, path)
    return True


def _wanted_changes(wanted, record):
    changes = []
    for path in (path for folder in steam_folders() for path in folder.glob(ACCOUNTS)):
        current, changed = setting_of(path), str(path) in record
        if wanted and current != IGNORED:
            changes.append((path, IGNORED, current))
        elif not wanted and changed:
            changes.append((path, record[str(path)] if current == IGNORED else current, current))
    return changes


def sync_steam(wanted):
    record = read_record()
    changes = _wanted_changes(wanted, record)
    if not changes:
        return True
    if steam_is_running():
        return False
    for path, value, current in changes:
        if wanted:
            write_record({**read_record(), str(path): read_record().get(str(path), current)})
            change_setting(path, value)
        else:
            change_setting(path, value)
            write_record({key: kept for key, kept in read_record().items() if key != str(path)})
    return True


OTHERS = [sync_steam]


def sync(wanted):
    done = True
    for release in OTHERS:
        try:
            done = release(wanted) and done
        except OSError:
            done = False
    return done
