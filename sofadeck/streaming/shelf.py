import json
import time

from ..paths import CACHE_HOME

FOLDER = CACHE_HOME / "sofadeck" / "catalogos"
FRESH_FOR = 1800
KEPT = ("pronto", "vazio")


class Shelf:
    def __init__(self, name, fresh_for=FRESH_FOR):
        self.file = FOLDER / f"{name}.json"
        self.fresh_for = fresh_for
        try:
            self.entries = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.entries = {}

    def content(self, key):
        return self.entries.get(key, {}).get("content")

    def is_fresh(self, key):
        return 0 <= time.time() - self.entries.get(key, {}).get("time", 0) < self.fresh_for

    def keep(self, key, content):
        if content["state"] not in KEPT or content.get("people"):
            return
        self.entries[key] = {"time": time.time(), "content": content}
        self._write()

    def clear(self):
        self.entries = {}
        self._write()

    def _write(self):
        partial = self.file.with_suffix(".novo")
        try:
            FOLDER.mkdir(parents=True, exist_ok=True)
            partial.write_text(json.dumps(self.entries), encoding="utf-8")
            partial.replace(self.file)
        except OSError:
            pass
