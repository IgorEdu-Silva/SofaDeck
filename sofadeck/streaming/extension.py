import json
import shutil
from pathlib import Path

from . import browser
from .service import FOLDER

SOURCE = FOLDER / "extensao"
PAGE = "chrome://extensions"
UNPACKED = 4
GUIDE = (FOLDER / "instalar_extensao.js").read_text(encoding="utf-8")


def prepare():
    shutil.copytree(SOURCE, browser.EXTENSION, dirs_exist_ok=True)
    return browser.EXTENSION


def is_ours(path):
    return bool(path) and Path(path) == browser.EXTENSION


def installed(profile):
    for name in ("Preferences", "Secure Preferences"):
        try:
            content = json.loads((browser.PROFILES / profile / "Default" / name).read_text(encoding="utf-8"))
            settings = content.get("extensions", {}).get("settings", {})
        except (OSError, ValueError):
            continue
        if any(
            is_ours(item.get("path")) and item.get("location") == UNPACKED and not item.get("disable_reasons")
            for item in settings.values()
        ):
            return (browser.EXTENSION / "manifest.json").is_file()
    return False


def guide():
    return f"({GUIDE})({json.dumps(browser.CHOOSE_STEP)})"
