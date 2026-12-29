from . import win32

ALIASES = {"steamwebhelper": "steam", "gameoverlayui": "steam"}
FRAME_CLASS = "ApplicationFrameWindow"

folders = {}
programs = {}
own_windows = {}


def folder_key(path):
    path = path.lower()
    found = [folder for folder in folders if path.startswith(folder)]
    return folders[max(found, key=len)] if found else None


def real_process(handle, pid):
    if win32.class_of(handle) != FRAME_CLASS:
        return pid
    children = (win32.process_of(child) for child in win32.child_windows(handle))
    return next((child for child in children if child != pid), pid)


def of_window(handle):
    frame = win32.process_of(handle)
    pid = real_process(handle, frame)
    path, package = win32.program_of(pid)
    name = win32.stem(path) if path else ""
    name = ALIASES.get(name, name)
    if path:
        programs[name] = path
    return {
        "pid": pid, "desktopFile": package.lower() or path.lower(),
        "windowClass": own_windows.get(pid) or folder_key(path) or name,
    }
