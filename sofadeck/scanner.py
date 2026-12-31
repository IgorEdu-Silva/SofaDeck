import os
import re
import time
from collections import deque
from pathlib import Path

from . import places

EMULATORS = {
    "org.duckstation.DuckStation": ("DuckStation (PS1)", "duckstation", "duckstation"),
    "pcsx2-qt": ("PCSX2 (PS2)", "pcsx2", "pcsx2"),
    "rpcs3": ("RPCS3 (PS3)", "rpcs3", "rpcs3"),
    "shadps4": ("shadPS4 (PS4)", "shadPS4", "shadps4"),
    "dev.eden_emu.eden": ("Eden (Switch)", "eden", "eden"),
    "epsxe": ("ePSXe (PS1)", "epsxe", "epsxe"),
    "ppsspp": ("PPSSPP (PSP)", "ppsspp", "ppsspp(?:windows|sdl|qt)?"),
    "vita3k": ("Vita3K (PS Vita)", "vita3k", "vita3k"),
    "dolphin-emu": ("Dolphin (GameCube e Wii)", "dolphin-emu", "dolphin[-_]emu(lator)?|dolphin"),
    "cemu": ("Cemu (Wii U)", "Cemu", "cemu"),
    "ryujinx": ("Ryujinx (Switch)", "ryujinx", "ryujinx|ryubing"),
    "yuzu": ("yuzu (Switch)", "yuzu", "yuzu"),
    "suyu": ("suyu (Switch)", "suyu", "suyu"),
    "sudachi": ("Sudachi (Switch)", "sudachi", "sudachi"),
    "citron": ("Citron (Switch)", "citron", "citron"),
    "azahar": ("Azahar (3DS)", "azahar", "azahar"),
    "lime3ds": ("Lime3DS (3DS)", "lime3ds", "lime3ds"),
    "citra": ("Citra (3DS)", "citra", "citra"),
    "melonds": ("melonDS (DS)", "melonDS", "melonds"),
    "desmume": ("DeSmuME (DS)", "desmume", "desmume"),
    "mgba": ("mGBA (Game Boy Advance)", "mgba", "mgba"),
    "snes9x": ("Snes9x (Super Nintendo)", "snes9x", "snes9x"),
    "bsnes": ("bsnes (Super Nintendo)", "bsnes", "bsnes"),
    "rmg": ("RMG (Nintendo 64)", "rmg", "rmg"),
    "project64": ("Project64 (Nintendo 64)", "project64", "project64"),
    "mesen": ("Mesen (Nintendo)", "mesen", "mesen"),
    "flycast": ("Flycast (Dreamcast)", "flycast", "flycast"),
    "redream": ("redream (Dreamcast)", "redream", "redream"),
    "xemu": ("xemu (Xbox)", "xemu", "xemu"),
    "xenia": ("Xenia (Xbox 360)", "xenia", "xenia"),
    "mame": ("MAME (Arcade)", "mame", "mame"),
    "retroarch": ("RetroArch", "retroarch", "retroarch"),
    "ares": ("ares", "ares", "ares"),
}
SHOPS = {
    "steam": ("Steam", "steam", "steam"),
    "com.heroicgameslauncher.hgl": ("Heroic Games Launcher", "com.heroicgameslauncher.hgl", "heroic"),
    "net.lutris.Lutris": ("Lutris", "lutris", "lutris"),
    "epicgameslauncher": ("Epic Games", "epic-games-launcher", "epicgameslauncher"),
    "ubisoftconnect": ("Ubisoft Connect", "ubisoft-connect", "ubisoftconnect|upc"),
    "ealauncher": ("EA app", "ea-app", "eadesktop|ealauncher"),
    "galaxyclient": ("GOG Galaxy", "gog-galaxy", "galaxyclient"),
    "battlenet": ("Battle.net", "battle.net", "battle[.]net(?: launcher)?"),
    "amazongames": ("Amazon Games", "amazon-games", "amazon games"),
    "itch": ("itch.io", "itch", "itch"),
    "playnite": ("Playnite", "playnite", "playnite[.]desktopapp"),
}
RECOMP = {"recomplauncher": ("RecompLauncher", "recomplauncher", "recomp[-_ ]?launcher")}
GROUPS = {"lojas": SHOPS, "recomp": RECOMP, "emuladores": EMULATORS}
PROGRAMS = {**EMULATORS, **SHOPS, **RECOMP}
ENDINGS = r"(?:[-_. ]?(?:qt|sdl|canary|win|x)?\d*(?![a-z])|[-_. ])"
PATTERNS = {key: re.compile(rf"^(?:{pattern}){ENDINGS}", re.IGNORECASE) for key, (_, _, pattern) in PROGRAMS.items()}
HELPERS = re.compile(r"install|setup|updat|uninst|crash|tool|server|service|helper|headless|nogui|cmd|cli\b|config", re.IGNORECASE)
FRONTENDS = re.compile("launcher", re.IGNORECASE)
WINDOWS_PLACES = {
    "steam": ("Steam/steam.exe",),
    "epicgameslauncher": tuple(f"Epic Games/Launcher/Portal/Binaries/{kind}/EpicGamesLauncher.exe" for kind in ("Win64", "Win32")),
    "ubisoftconnect": ("Ubisoft/Ubisoft Game Launcher/UbisoftConnect.exe", "Ubisoft/Ubisoft Game Launcher/upc.exe"),
    "ealauncher": ("Electronic Arts/EA Desktop/EA Desktop/EADesktop.exe",),
    "galaxyclient": ("GOG Galaxy/GalaxyClient.exe",),
    "battlenet": ("Battle.net/Battle.net Launcher.exe", "Battle.net/Battle.net.exe"),
    "amazongames": ("Amazon Games/App/Amazon Games.exe",),
    "com.heroicgameslauncher.hgl": ("heroic/Heroic.exe",),
    "playnite": ("Playnite/Playnite.DesktopApp.exe",),
    "recomplauncher": ("RecompLauncher/RecompLauncher.exe",),
}
SKIPPED = {
    "$recycle.bin", "bios", "cache", "covers", "dev_hdd0", "docs", "dumps", "isos", "logs", "memcards", "node_modules", "patches",
    "plugins", "programdata", "qtplugins", "resources", "roms", "savedata", "saves", "screenshots", "shader", "sstates", "steamapps",
    "system volume information", "textures", "translations", "windows", "windowsapps", "winsxs",
}
FOREIGN = "-windows"
SWEEP_DEPTH = 4
CHOSEN_DEPTH = 7
MOST_FOLDERS = 20000
LONGEST_SEARCH = 25
PROGRAM_MARKS = {".exe": b"MZ", ".appimage": b"\x7fELF"}
PROGRAM_ENDINGS = {"", ".x86_64", ".bin", ".elf"}


def group_of(key):
    return next((group for group, programs in GROUPS.items() if key in programs), "")


def is_program(path):
    ending = path.suffix.lower()
    try:
        with path.open("rb") as file:
            matches = file.read(4).startswith(PROGRAM_MARKS.get(ending, b"\x7fELF"))
    except OSError:
        return False
    return matches and (ending == ".exe" or os.access(path, os.X_OK))


def recognized(name, group):
    stem, dot, ending = name.rpartition(".")
    ending = f"{dot}{ending}".lower() if stem else ""
    if ending not in PROGRAM_MARKS and ending not in PROGRAM_ENDINGS:
        if not (re.search(r"\d$", stem) and re.match(r"[.]\d", ending)):
            return None
        stem, ending = name, ""
    stem = stem or name
    if HELPERS.search(stem) or (group == "emuladores" and FRONTENDS.search(stem)):
        return None
    if stem.lower() == "dolphin" and ending not in PROGRAM_MARKS:
        return None
    return next((key for key in GROUPS[group] if PATTERNS[key].match(stem)), None)


def emulator_key(app_id, command=()):
    if app_id in EMULATORS:
        return app_id
    if app_id.endswith(FOREIGN):
        return None
    names = [app_id.rpartition(".")[2], *(Path(part).name for part in command[:1])]
    return next((key for name in names if (key := recognized(name, "emuladores"))), None)


def programs_in(root, group, depth, deadline):
    waiting = deque([(Path(root), 0)])
    visited = 0
    while waiting and visited < MOST_FOLDERS and time.monotonic() < deadline:
        folder, level = waiting.popleft()
        visited += 1
        try:
            entries = sorted(os.scandir(folder), key=lambda entry: entry.name.lower())
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    if level < depth and not entry.name.startswith(".") and entry.name.lower() not in SKIPPED:
                        waiting.append((Path(entry.path), level + 1))
                elif (key := recognized(entry.name, group)) and entry.is_file() and is_program(Path(entry.path)):
                    yield key, Path(entry.path)
            except OSError:
                continue


def usual_places(group):
    for key, path in places.commands(GROUPS[group]):
        yield key, path
    for base in places.program_folders():
        for key in GROUPS[group].keys() & WINDOWS_PLACES.keys():
            for relative in WINDOWS_PLACES[key]:
                if (base / relative).is_file():
                    yield key, base / relative


def search(group, folder=""):
    deadline = time.monotonic() + LONGEST_SEARCH
    best = {}

    def consider(key, path, usual=False):
        if not usual and not places.accepts(key, path, group):
            return
        rank = usual, path.suffix.lower() != ".exe", path.stat().st_mtime
        if key not in best or rank > best[key][0]:
            best[key] = rank, path

    if not folder:
        for key, path in usual_places(group):
            consider(key, path, True)
    for root in [folder] if folder else places.sweep_roots():
        for key, path in programs_in(root, group, CHOSEN_DEPTH if folder else SWEEP_DEPTH, deadline):
            consider(key, path)
    return [{"id": key, "arquivo": str(path)} for key, (_, path) in best.items()]
