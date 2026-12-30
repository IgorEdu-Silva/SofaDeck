from PySide6.QtCore import QUrl

from .paths import DATA_HOME

STEAM_CACHE = DATA_HOME / "Steam" / "appcache" / "librarycache"
FILES = {
    "cover": ("library_600x900.jpg", "library_capsule.jpg"),
    "hero": ("library_hero.jpg",),
    "logo": ("logo.png",),
}


def find(folder, names):
    for name in names:
        for path in (folder / name, *sorted(folder.glob(f"*/{name}"))):
            if path.is_file():
                return QUrl.fromLocalFile(str(path)).toString()
    return ""


def for_app(app):
    game = app.steam_game
    if not game:
        return {"cover": app.cover, "hero": app.hero} if app.cover or app.hero else {}
    folder = STEAM_CACHE / game
    return {kind: find(folder, names) for kind, names in FILES.items()}
