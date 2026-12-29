import faulthandler
import getpass
import hashlib
import json
import os
import platform
import re
import socket
import sys
import threading
import time
import traceback
from collections import deque
from datetime import datetime
from importlib import metadata
from pathlib import Path

from .paths import DATA_HOME, PACKAGE

FOLDER = DATA_HOME / "sofadeck" / "relatorios"
SENT = "enviados"
WAITING = "aguardando.json"
KEPT = 50
WRITE_INTERVAL = 2
LOG_LINES = 40
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
QUOTED_PATH = re.compile(r"(['\"“])((?:~|/)[^'\"”\n]*)(['\"”])")
ADDRESS = re.compile(r"\b(?:file|image|https?)://\S+")
CODE_ROOTS = ("sofadeck/", "/usr/lib/", "<")
TITLE = "Erro: "
COUNT = "Vezes: "

log = deque(maxlen=LOG_LINES)
lock = threading.RLock()
seen = {}
crash_file = None


def _keep_code(match):
    path = match.group(2)
    known = path.startswith(CODE_ROOTS)
    return f"{match.group(1)}{path if known else '(arquivo pessoal)'}{match.group(3)}"


def _clean_address(match):
    text = match.group(0)
    position = text.find("sofadeck/qml/")
    return text[position:] if position >= 0 else "(endereço)"


def clean(text):
    text = ADDRESS.sub(_clean_address, text)
    text = text.replace(str(PACKAGE), "sofadeck").replace(str(Path.home()), "~")
    text = QUOTED_PATH.sub(_keep_code, text)
    text = EMAIL.sub("(e-mail)", text)
    for name, replacement in ((getpass.getuser(), "(usuário)"), (socket.gethostname(), "(computador)")):
        if len(name) > 2:
            text = re.sub(rf"\b{re.escape(name)}\b", replacement, text, flags=re.IGNORECASE)
    return text


def _version(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return "não encontrada"


def _system():
    try:
        name = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except OSError:
        name = "Linux"
    desktop = f"{os.environ.get('XDG_CURRENT_DESKTOP', '')} {os.environ.get('KDE_SESSION_VERSION', '')}".strip()
    return (
        f"Sistema: {name} ({platform.release()})\nÁrea de trabalho: {desktop} {os.environ.get('XDG_SESSION_TYPE', '')}\n"
        f"Python: {platform.python_version()}\nPySide6: {_version('PySide6')}"
    )


def _files():
    try:
        return sorted(path for path in FOLDER.glob("*.txt") if not path.name.startswith("queda-"))
    except OSError:
        return []


def save(title, details, signature=None):
    with lock:
        key = hashlib.sha1((signature or title).encode(errors="replace")).hexdigest()[:8]
        previous = seen.setdefault(key, {"count": 0, "saved": 0, "written": 0.0})
        previous["count"] += 1
        previous["text"] = title, details
        now = time.monotonic()
        if previous["written"] and now - previous["written"] < WRITE_INTERVAL:
            return
        previous["written"] = now
        try:
            _write(key, title, details, previous["count"])
            previous["saved"] = previous["count"]
        except OSError:
            pass


def _write(key, title, details, count):
    FOLDER.mkdir(parents=True, exist_ok=True)
    existing = next((path for path in _files() if path.stem.endswith(key)), None)
    target = existing or FOLDER / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{key}.txt"
    recent = "\n".join(log) or "(nada)"
    content = (
        f"{TITLE}{clean(title)}\nData: {datetime.now():%d/%m/%Y %H:%M:%S}\n{COUNT}{count}\n{_system()}\n\n"
        f"{clean(details).strip()}\n\nÚltimas mensagens:\n{recent}\n")
    temporary = target.with_suffix(".tmp")
    temporary.write_text(content, errors="replace")
    os.replace(temporary, target)
    for old in _files()[:-KEPT]:
        old.unlink(missing_ok=True)


def _exception(kind, error, trace):
    if issubclass(kind, (KeyboardInterrupt, SystemExit)):
        return
    frames = traceback.extract_tb(trace)
    place = f"{Path(frames[-1].filename).name}:{frames[-1].lineno}" if frames else ""
    summary = "".join(traceback.format_exception_only(kind, error)).strip().splitlines()[-1]
    save(f"{summary[:160]} ({place})", "".join(traceback.format_exception(kind, error, trace)), f"{kind.__name__} {place}")


def _uncaught(kind, error, trace):
    _exception(kind, error, trace)
    sys.__excepthook__(kind, error, trace)


def _uncaught_in_thread(details):
    _exception(details.exc_type, details.exc_value, details.exc_traceback)
    threading.__excepthook__(details)


def watch():
    sys.excepthook = _uncaught
    threading.excepthook = _uncaught_in_thread


def watch_crashes(program):
    global crash_file
    path = FOLDER / f"queda-{program}.txt"
    try:
        FOLDER.mkdir(parents=True, exist_ok=True)
        previous = path.read_text(errors="replace").strip() if path.exists() else ""
        if previous:
            reason = previous.splitlines()[0]
            place = next((line.strip() for line in previous.splitlines() if line.strip().startswith("File ")), "")
            save(f"O programa fechou sozinho: {reason[:120]}", previous, f"queda {reason} {place}")
        crash_file = path.open("w")
        faulthandler.enable(crash_file)
    except OSError:
        pass


def _write_counts():
    for key, entry in list(seen.items()):
        if entry["count"] > entry["saved"]:
            try:
                _write(key, *entry["text"], entry["count"])
            except OSError:
                pass


def finish():
    global crash_file
    _write_counts()
    if crash_file:
        faulthandler.disable()
        path, crash_file = Path(crash_file.name), crash_file.close()
        path.unlink(missing_ok=True)


def message(text, fatal=False, critical=False):
    log.append(clean(text))
    if fatal and crash_file:
        crash_file.write(text + "\n")
        crash_file.flush()
    elif critical:
        save(f"Qt: {text[:140]}", text)


def pending():
    return _files()


def waiting():
    try:
        names = json.loads((FOLDER / WAITING).read_text())
        return [path for path in _files() if path.name in names]
    except (OSError, ValueError, TypeError):
        return []


def set_waiting(paths):
    (FOLDER / WAITING).write_text(json.dumps([path.name for path in paths]))


def archive(paths):
    folder = FOLDER / SENT
    folder.mkdir(parents=True, exist_ok=True)
    for path in paths:
        if path.exists():
            os.replace(path, folder / path.name)
            seen.pop(path.stem.rpartition("_")[2], None)
    (FOLDER / WAITING).unlink(missing_ok=True)


def title_of(content):
    return content.splitlines()[0].removeprefix(TITLE) if content else "Erro"


def _section(content):
    return f"### {title_of(content)}\n\n~~~~text\n{content.strip()}\n~~~~\n"


def _shortened(content, size):
    if len(content) <= size:
        return content
    head = min(600, size // 3)
    return content[:head] + "\n(cortado)\n" + content[-(size - head):]


def compose(paths, fits):
    chosen = []
    body = ""
    for path in paths:
        try:
            content = path.read_text(errors="replace")
        except OSError:
            continue
        section = _section(content)
        size = len(content)
        while not chosen and not fits(section) and size > 400:
            size = size * 3 // 4
            section = _section(_shortened(content, size))
        if not fits(body + section):
            break
        chosen.append((path, title_of(content)))
        body += section + "\n"
    if not chosen:
        return [], "", ""
    others = len(chosen) - 1
    title = chosen[0][1][:120] + (f" (e mais {others})" if others else "")
    return [path for path, _ in chosen], title, body
