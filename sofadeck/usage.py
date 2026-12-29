import json
import os
import time
from datetime import date

from .paths import DATA_HOME

DEFAULT_PATH = DATA_HOME / "sofadeck" / "uso.json"


def day_text(moment, today=None):
    days = ((today or date.today()) - date.fromtimestamp(moment)).days
    if days <= 0:
        return "hoje"
    if days == 1:
        return "ontem"
    if days < 30:
        return f"há {days} dias"
    return date.fromtimestamp(moment).strftime("%d/%m/%Y")


def duration_text(seconds):
    minutes = int(seconds // 60)
    if minutes < 1:
        return "menos de 1 minuto"
    if minutes < 60:
        return f"{minutes} minuto{'s' if minutes > 1 else ''}"
    hours = minutes // 60
    return f"{hours} hora{'s' if hours > 1 else ''}"


class Usage:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        self.entries = {}
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            data = {}
        for key, entry in (data.items() if isinstance(data, dict) else ()):
            try:
                self.entries[key] = {
                    "nome": str(entry["nome"]), "ultimo": float(entry["ultimo"]), "segundos": float(entry["segundos"]),
                }
            except (KeyError, TypeError, ValueError):
                continue

    def opened(self, key, name):
        entry = self.entries.setdefault(key, {"nome": name, "ultimo": 0.0, "segundos": 0.0})
        entry.update(nome=name, ultimo=time.time())
        self.save()

    def add(self, key, seconds):
        if key in self.entries:
            self.entries[key]["segundos"] += seconds

    def last(self, key):
        return self.entries.get(key, {}).get("ultimo", 0.0)

    def seconds(self, key):
        return self.entries.get(key, {}).get("segundos", 0.0)

    def text(self, key):
        entry = self.entries.get(key)
        if not entry:
            return ""
        return f"Última vez: {day_text(entry['ultimo'])} · {duration_text(entry['segundos'])}"

    def recent(self):
        ordered = sorted(self.entries.items(), key=lambda item: -item[1]["ultimo"])
        return [(key, entry["nome"]) for key, entry in ordered]

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.entries, indent=2, ensure_ascii=False))
            os.replace(temporary, self.path)
        except OSError:
            pass
