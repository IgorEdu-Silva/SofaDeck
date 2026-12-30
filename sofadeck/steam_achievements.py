import re
import struct

from .stores import STEAM

STATS = STEAM / "appcache" / "stats"
ICONS = "https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps"
FIRST_ACCOUNT = 76561197960265728
SECTION, TEXT, NUMBER, REAL, POINTER, WIDE, COLOR, LARGE, END, SIGNED = range(10)
SIZES = {NUMBER: "<i", REAL: "<f", POINTER: "<I", COLOR: "<I", LARGE: "<Q", SIGNED: "<q"}
ACHIEVEMENT_TYPES = {"4", "ACHIEVEMENTS"}
LANGUAGES = ("brazilian", "portuguese", "english")
remembered = {}


def read_values(content):
    root = {}
    open_sections = [root]
    position = 0

    def text(start):
        finish = content.index(b"\0", start)
        return content[start:finish].decode(errors="replace"), finish + 1

    while position < len(content) and open_sections:
        kind = content[position]
        position += 1
        if kind == END:
            open_sections.pop()
            continue
        name, position = text(position)
        if kind == SECTION:
            value = {}
            open_sections[-1][name] = value
            open_sections.append(value)
            continue
        if kind == TEXT:
            value, position = text(position)
        elif kind in SIZES:
            value = struct.unpack_from(SIZES[kind], content, position)[0]
            position += struct.calcsize(SIZES[kind])
        else:
            raise ValueError
        open_sections[-1][name] = value
    return root


def values_of(path):
    try:
        root = read_values(path.read_bytes())
    except (OSError, ValueError, struct.error):
        return {}
    first = next(iter(root.values()), {})
    return first if isinstance(first, dict) else {}


def account():
    try:
        content = (STEAM / "config/loginusers.vdf").read_text(errors="replace")
    except OSError:
        return 0
    users = re.findall(r'"(\d{17})"\s*\{([^}]*)\}', content)
    used = [(int(moment.group(1)), int(number)) for number, details in users
            if (moment := re.search(r'"timestamp"\s+"(\d+)"', details, re.IGNORECASE))]
    return max(used)[1] - FIRST_ACCOUNT if used else 0


def paths_of(number):
    return STATS / f"UserGameStatsSchema_{number}.bin", STATS / f"UserGameStats_{account()}_{number}.bin"


def section(values, name):
    found = values.get(name)
    return found if isinstance(found, dict) else {}


def translated(display, name):
    options = display.get(name)
    if not isinstance(options, dict):
        return str(options or "")
    return next((str(options[language]) for language in LANGUAGES if options.get(language)), "")


def moment_of(path):
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def achievements_of(number):
    paths = paths_of(number)
    moments = paths, *map(moment_of, paths)
    if remembered.get(number, (None, None))[0] != moments:
        remembered[number] = moments, read_achievements(number, *paths)
    return remembered[number][1]


def read_achievements(number, schema_path, user_path):
    stats = section(values_of(schema_path), "stats")
    user = values_of(user_path)
    entries = []
    for stat_id, stat in stats.items():
        if not isinstance(stat, dict) or not {str(stat.get("type")), str(stat.get("type_int"))} & ACHIEVEMENT_TYPES:
            continue
        saved = section(user, stat_id)
        earned_bits = saved.get("data") if isinstance(saved.get("data"), int) else 0
        times = section(saved, "AchievementTimes")
        for bit, details in section(stat, "bits").items():
            display = section(details, "display") if isinstance(details, dict) else {}
            if not bit.isdecimal() or not display:
                continue
            earned = bool(earned_bits >> int(bit) & 1)
            icon = display.get("icon" if earned else "icon_gray") or display.get("icon")
            entries.append({
                "title": translated(display, "name"), "detail": translated(display, "desc"),
                "earned": earned, "moment": times.get(bit) or 0, "hidden": str(display.get("hidden") or "0") == "1",
                "badge": f"{ICONS}/{number}/{icon}" if icon else "", "order": len(entries),
            })
    return entries
