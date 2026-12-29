import os
import winreg
from pathlib import Path

ROOTS = (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE)
APP_PATHS = r"Software\Microsoft\Windows\CurrentVersion\App Paths"
VIEWS = (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY)


def read(root, key, name=""):
    for view in VIEWS:
        try:
            with winreg.OpenKey(root, key, 0, winreg.KEY_READ | view) as opened:
                return str(winreg.QueryValueEx(opened, name)[0])
        except OSError:
            continue
    return ""


def subkeys(root, key):
    for view in VIEWS:
        try:
            with winreg.OpenKey(root, key, 0, winreg.KEY_READ | view) as opened:
                return [winreg.EnumKey(opened, position) for position in range(winreg.QueryInfoKey(opened)[0])]
        except OSError:
            continue
    return []


def program(name, *places):
    for root in ROOTS:
        path = read(root, rf"{APP_PATHS}\{name}").strip('"')
        if path and Path(path).is_file():
            return path
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        for place in places:
            path = Path(os.environ.get(variable) or "C:/") / place / name
            if path.is_file():
                return str(path)
    return None
