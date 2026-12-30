import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from . import places, scanner


def starting_places():
    home = {"name": "Pasta pessoal", "detail": str(Path.home()), "path": str(Path.home())}
    return [home, *({"name": name, "detail": str(path), "path": str(path)} for path, name in places.drives().items())]


def visible_folders(folder):
    try:
        entries = list(folder.iterdir())
    except OSError:
        return []
    found = []
    for path in entries:
        try:
            if not path.name.startswith((".", "$")) and path.is_dir():
                found.append(path)
        except OSError:
            continue
    return sorted(found, key=lambda path: path.name.lower())


def subfolders(folder):
    starts = starting_places()
    if not folder:
        return {"name": "", "parent": "", "folders": starts}
    start = next((place for place in starts if place["path"] == folder), None)
    path = Path(folder)
    return {"name": start["name"] if start else path.name, "parent": "" if start or path.parent == path else str(path.parent),
            "folders": [{"name": found.name, "detail": "", "path": str(found)} for found in visible_folders(path)]}


class ProgramSearch(QObject):
    finished = Signal(str, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.group = ""
        self.finished.connect(self._ended)

    def _ended(self):
        self.group = ""

    def start(self, group, folder):
        if self.group:
            return False
        self.group = group

        def work():
            try:
                found = scanner.search(group, folder)
            except OSError:
                found = []
            self.finished.emit(group, found)

        threading.Thread(target=work, daemon=True).start()
        return True
