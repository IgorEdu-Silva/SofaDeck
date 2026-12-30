from pathlib import Path

from PySide6.QtGui import QImage

from .paths import DATA_HOME

LIST = "out/trophies.tsv"
RECORD = "user/trophies.log"
ICONS = "out/trophy_icons"
SAVED_ICONS = DATA_HOME / "sofadeck" / "conquistas" / "icones"
ICON_SIDE = 128
ICON_BYTES = ICON_SIDE * ICON_SIDE * 4


def rows_of(path, separator=None):
    try:
        return [line.split(separator) for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    except OSError:
        return []


def trophies(folder):
    rows = rows_of(Path(folder) / LIST, "\t")
    return [(row[0], row[2], row[3]) for row in rows if len(row) >= 4 and row[0].isdecimal()]


def earned_moments(folder):
    rows = rows_of(Path(folder) / RECORD)
    return {row[0]: int(row[1]) for row in reversed(rows) if len(row) == 2 and row[0].isdecimal() and row[1].isdecimal()}


def icon_of(folder, game_id, number):
    source = Path(folder) / ICONS / f"{number}.rgba"
    target = SAVED_ICONS / game_id / f"{number}.png"
    try:
        moment = source.stat().st_mtime
        if not target.exists() or target.stat().st_mtime < moment:
            content = source.read_bytes()
            if len(content) != ICON_BYTES:
                return ""
            target.parent.mkdir(parents=True, exist_ok=True)
            if not QImage(content, ICON_SIDE, ICON_SIDE, ICON_SIDE * 4, QImage.Format.Format_RGBA8888).save(str(target)):
                return ""
    except OSError:
        return ""
    return target.as_uri()


def counts_of(folder):
    numbers = {number for number, _, _ in trophies(folder)}
    return len(numbers & earned_moments(folder).keys()), len(numbers)


def achievements_of(folder, game_id):
    moments = earned_moments(folder)
    return [{
        "title": title, "detail": detail, "earned": number in moments, "moment": moments.get(number, 0),
        "hidden": False, "badge": icon_of(folder, game_id, number), "order": order,
    } for order, (number, title, detail) in enumerate(trophies(folder))]
