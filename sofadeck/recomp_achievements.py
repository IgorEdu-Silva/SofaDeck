import json

from . import port_trophies
from .recomp import HOME, game_artwork, library

FOLDER = HOME / "achievements"
remembered = {}


def read(name):
    path = FOLDER / name
    try:
        moment = path.stat().st_mtime_ns
        if remembered.get(name, (None, None))[0] != moment:
            remembered[name] = moment, json.loads(path.read_text())
        return remembered[name][1]
    except (OSError, ValueError):
        return None


def folder_of(game_id):
    return str(library().get("installed", {}).get(game_id, {}).get("path") or "")


def total_of(game_id):
    games = read("games.json")
    found = next((game for game in games if isinstance(game, dict) and game.get("id") == game_id), {}) if isinstance(games, list) else {}
    return found.get("achievements") or 0


def unlocked(game_id):
    store = read("store.json")
    if not isinstance(store, dict):
        return {}
    mine = (store.get("mine") or {}).get(game_id) or {}
    waiting = [unlock for unlock in store.get("unlocks") or [] if isinstance(unlock, dict) and unlock.get("game") == game_id]
    found = {}
    for unlock in [*(mine.get("unlocks") or []), *waiting]:
        details = unlock if isinstance(unlock, dict) else {"id": unlock}
        number = next((details[name] for name in ("achievement", "achievement_id", "id") if details.get(name) is not None), None)
        moment = next((details[name] for name in ("at", "time", "unlocked_at", "unlocked") if type(details.get(name)) in (int, float)), 0)
        if number is not None:
            found[str(number)] = moment
    return found


def achievements_of(game_id):
    folder = folder_of(game_id)
    if folder and port_trophies.counts_of(folder)[1]:
        return port_trophies.achievements_of(folder, game_id)
    return listed_achievements(game_id)


def listed_achievements(game_id):
    listing = read(f"lists/{game_id}.json")
    known = listing.get("achievements") if isinstance(listing, dict) else None
    earned = unlocked(game_id)
    return [{
        "title": str(entry.get("title") or ""), "detail": str(entry.get("description") or ""),
        "points": int(entry.get("points") or 0), "earned": str(entry.get("id")) in earned,
        "moment": earned.get(str(entry.get("id"))) or 0, "hidden": False, "badge": "", "order": order,
    } for order, entry in enumerate(known or []) if isinstance(entry, dict)]


def counts_of(game_id):
    folder = folder_of(game_id)
    counts = port_trophies.counts_of(folder) if folder else (0, 0)
    if counts[1]:
        return counts
    entries = listed_achievements(game_id)
    if entries:
        return sum(entry["earned"] for entry in entries), len(entries)
    total = total_of(game_id)
    return min(len(unlocked(game_id)), total), total


def original_game(game_id):
    details = game_artwork().get(game_id, {})
    return (details.get("origin"), details.get("game")) if details.get("retroachievements") else ("", "")
