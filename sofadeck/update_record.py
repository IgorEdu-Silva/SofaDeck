import json
import os
import threading

from .paths import CONFIG_HOME

RECORD = CONFIG_HOME / "sofadeck" / "atualizacoes.json"
lock = threading.Lock()


def _read():
    try:
        record = json.loads(RECORD.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def entry(name):
    with lock:
        found = _read().get(name)
    return found if isinstance(found, dict) else {}


def remember(name, **values):
    with lock:
        record = _read()
        previous = record.get(name)
        record[name] = {**(previous if isinstance(previous, dict) else {}), **values}
        try:
            RECORD.parent.mkdir(parents=True, exist_ok=True)
            temporary = RECORD.with_suffix(".tmp")
            temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2))
            os.replace(temporary, RECORD)
        except OSError:
            pass
