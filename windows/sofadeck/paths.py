import os
import tempfile
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
CONFIG_HOME = Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")
DATA_HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
CACHE_HOME = DATA_HOME
RUNTIME = Path(tempfile.gettempdir())
MINIMIZED_WINDOWS = RUNTIME / "sofadeck-janelas.json"


def application_dirs():
    return []
