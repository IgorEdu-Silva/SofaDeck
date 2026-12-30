import os
from pathlib import Path

from PySide6.QtCore import QStorageInfo

from . import win32


def drives():
    volumes = [volume for volume in QStorageInfo.mountedVolumes() if volume.isValid() and volume.isReady()]
    return {Path(volume.rootPath()): f"{volume.name()} ({volume.rootPath()[:2]})".strip() for volume in volumes}


def program_folders():
    names = ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
    found = [Path(os.environ[name]) for name in names if os.environ.get(name)]
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
    found += [local, local / "Programs"]
    found += [drive / name for drive in drives() for name in ("", "Program Files", "Program Files (x86)")]
    return list(dict.fromkeys(found))


def sweep_roots():
    return list(dict.fromkeys([Path.home(), *program_folders()[:5], *drives()]))


def commands(_group):
    return []


def accepts(_key, path, _group):
    return path.suffix.lower() == ".exe"


def runs_here(path):
    return path.is_file()


def command_of(path):
    return [str(path)]


def icon_of(_name, path):
    return str(path)


def window_keys(_key, path):
    return {str(path).lower(), win32.stem(str(path))}


def id_of(key, _path, _group):
    return key
