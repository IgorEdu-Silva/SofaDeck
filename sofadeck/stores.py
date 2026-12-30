import hashlib
import json
import re
from pathlib import Path

from .gamelist import image
from .paths import CONFIG_HOME, DATA_HOME

STEAM = DATA_HOME / "Steam"
STEAM_TOOLS = {"228980", "250820", "3086180"}
FULLY_INSTALLED = 4
HEROIC = CONFIG_HOME / "heroic"
HEROIC_STORES = {
    "legendary": ("legendaryConfig/legendary/installed.json", "legendary_library.json"),
    "gog": ("gog_store/installed.json", "gog_library.json"),
    "nile": ("nile_config/nile/installed.json", "nile_library.json"),
}


def _value(content, name):
    match = re.search(rf'"{name}"\s+"([^"]*)"', content, re.IGNORECASE)
    return match.group(1) if match else ""


def _text(path):
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def steam_games():
    libraries = [STEAM, *map(Path, re.findall(r'"path"\s+"([^"]+)"', _text(STEAM / "steamapps/libraryfolders.vdf")))]
    found = {}
    for library in dict.fromkeys(libraries):
        folder = library / "steamapps"
        for manifest in sorted(folder.glob("appmanifest_*.acf")):
            content = _text(manifest)
            number, name, place, flags = (_value(content, key) for key in ("appid", "name", "installdir", "StateFlags"))
            installed = flags.isdecimal() and int(flags) & FULLY_INSTALLED
            tool = number in STEAM_TOOLS or (folder / "common" / place / "toolmanifest.vdf").is_file()
            if number and name and installed and not tool:
                found[number] = name
    return found


def _json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _entries(data):
    if isinstance(data, dict):
        data = next((data[key] for key in ("installed", "library", "games") if isinstance(data.get(key), list)), [
            {"app_name": name, **entry} for name, entry in data.items() if isinstance(entry, dict)
        ])
    return [entry for entry in data or [] if isinstance(entry, dict)]


def _identifier(entry):
    return str(entry.get("app_name") or entry.get("appName") or entry.get("id") or "")


def _heroic_image(address):
    if not isinstance(address, str) or not address:
        return ""
    return image(HEROIC / "images-cache" / hashlib.sha256(address.encode()).hexdigest())


def heroic_games():
    found = []
    for runner, (installed, library) in HEROIC_STORES.items():
        known = {_identifier(entry): entry for entry in _entries(_json(HEROIC / "store_cache" / library))}
        for entry in _entries(_json(HEROIC / installed)):
            game_id = _identifier(entry)
            details = known.get(game_id, {})
            if not game_id or entry.get("is_dlc"):
                continue
            found.append({
                "id": game_id, "runner": runner, "folder": str(entry.get("install_path") or ""), "name": str(details.get("title") or entry.get("title") or game_id),
                "cover": _heroic_image(details.get("art_square")) or _heroic_image(details.get("art_cover")),
                "hero": _heroic_image(details.get("art_background")) or _heroic_image(details.get("art_cover")),
            })
    return found
