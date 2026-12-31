import subprocess
import sys
import winreg

from . import instance

SETTINGS = {"open_at_login", "open_on_connect", "shortcut", "guide_use"}
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
PROGRAM = "SofaDeck"
WATCHER = "SofaDeck Controle"
WATCHER_ARGUMENT = "--controle"


def command(*arguments):
    program = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-X", "utf8", "-m", "sofadeck"]
    return [*program, *arguments]


def set_entry(name, arguments):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if arguments:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, subprocess.list2cmdline(arguments))
            return
        try:
            winreg.DeleteValue(key, name)
        except FileNotFoundError:
            pass


def open_separately(*arguments):
    subprocess.Popen(
        command(*arguments), creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def set_watcher(enabled):
    set_entry(WATCHER, command(WATCHER_ARGUMENT) if enabled else None)
    if not enabled:
        instance.send(instance.WATCHER, "sair")
    elif not instance.is_open(instance.WATCHER):
        open_separately(WATCHER_ARGUMENT)


def apply(preferences):
    set_entry(PROGRAM, command() if preferences.open_at_login else None)
    set_watcher(preferences.open_on_connect or bool(preferences.shortcut) or preferences.guide_opens)


def open_detached():
    open_separately()
