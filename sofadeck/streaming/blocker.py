import hashlib
import io
import json
import shutil
import threading
import time
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

from PySide6.QtCore import QObject, Signal

from ..paths import DATA_HOME

FOLDER = DATA_HOME / "sofadeck" / "bloqueador"
LATEST = "https://api.github.com/repos/uBlockOrigin/uBOL-home/releases/latest"
DOWNLOADS = "https://github.com/uBlockOrigin/uBOL-home/releases/download/"
PACKAGE = ".chromium.zip"
CHECK_EVERY = 3 * 24 * 3600
TIMEOUT = 15
SIZE_LIMIT = 60 * 1024 * 1024


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "SofaDeck"}), timeout=TIMEOUT) as answer:
        content = answer.read(SIZE_LIMIT + 1)
    if len(content) > SIZE_LIMIT:
        raise ValueError(url)
    return content


def installed():
    found = [path.parent for path in FOLDER.glob("*/manifest.json")]
    return max(found, key=lambda path: path.stat().st_mtime, default=None)


def download():
    release = json.loads(fetch(LATEST))
    package = next(item for item in release["assets"] if item["name"].endswith(PACKAGE))
    address = package["browser_download_url"]
    kind, _, expected = package["digest"].partition(":")
    target = FOLDER / Path(package["name"]).name.removesuffix(PACKAGE)
    if not target.exists():
        if not address.startswith(DOWNLOADS) or kind != "sha256":
            raise ValueError(address)
        content = fetch(address)
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(address)
        temporary = FOLDER / "baixando"
        shutil.rmtree(temporary, ignore_errors=True)
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            archive.extractall(temporary)
        temporary.rename(target)
    target.touch()
    (FOLDER / "verificado").touch()


def is_recent():
    try:
        return time.time() - (FOLDER / "verificado").stat().st_mtime < CHECK_EVERY
    except OSError:
        return False


def remove_old():
    current = installed()
    for path in FOLDER.glob("*/manifest.json"):
        if path.parent != current:
            shutil.rmtree(path.parent, ignore_errors=True)


class Blocker(QObject):
    finished = Signal()
    failed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.working = False
        self.waiting = []
        self.finished.connect(self._done)

    def prepare(self, callback):
        if not self.working:
            remove_old()
        current = installed()
        if not self.working and not (current and is_recent()):
            self.working = True
            threading.Thread(target=self._work, daemon=True).start()
        if current:
            callback(current)
        else:
            self.waiting.append(callback)

    def _work(self):
        try:
            FOLDER.mkdir(parents=True, exist_ok=True)
            download()
        except (OSError, ValueError, KeyError, StopIteration, zipfile.BadZipFile):
            pass
        self.finished.emit()

    def _done(self):
        self.working = False
        waiting, self.waiting = self.waiting, []
        current = installed()
        if waiting and not current:
            self.failed.emit()
        for callback in waiting:
            callback(current)
