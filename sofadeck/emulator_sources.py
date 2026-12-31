import os
import re
from pathlib import Path

from . import replacing

SOURCES = {
    "pcsx2-qt": ("PCSX2/pcsx2", r"pcsx2-v[\d.]+-linux-appimage-x64-Qt\.AppImage"),
    "org.duckstation.DuckStation": ("stenzek/duckstation", r"DuckStation-x64\.AppImage"),
    "rpcs3": ("RPCS3/rpcs3-binaries-linux", r"rpcs3-v[\w.-]+_linux64\.AppImage"),
    "shadps4": ("shadps4-emu/shadPS4", r"shadps4-linux-sdl-[\d.]+\.zip"),
    "azahar": ("azahar-emu/azahar", r"azahar\.AppImage"),
    "cemu": ("cemu-project/Cemu", r"Cemu-[\d.]+-x86_64\.AppImage"),
    "dolphin-emu": ("pkgforge-dev/Dolphin-emu-AppImage", r"Dolphin_Emulator-\w+-anylinux-x86_64\.AppImage"),
    "ppsspp": ("hrydgard/ppsspp", r"PPSSPP-v[\d.]+-anylinux-x86_64\.AppImage"),
    "melonds": ("melonDS-emu/melonDS", r"melonDS-[\d.]+-appimage-x86_64\.zip"),
    "mgba": ("mgba-emu/mgba", r"mGBA-[\d.]+-appimage-x64\.appimage"),
    "mesen": ("SourMesen/Mesen2", r"Mesen_[\d.]+_Linux_x64\.zip"),
    "rmg": ("Rosalie241/RMG", r"RMG-Portable-Linux64-v[\d.]+\.AppImage"),
    "snes9x": ("snes9xgit/snes9x", r"Snes9x-[\d.]+-x86_64\.AppImage"),
    "vita3k": ("Vita3K/Vita3K-builds", r"Vita3K-x86_64\.AppImage"),
    "xemu": ("xemu-project/xemu", r"xemu-[\d.]+-x86_64\.AppImage"),
    "flycast": ("flyinghead/flycast", r"flycast-x86_64-[\d.]+\.AppImage"),
    "xenia": ("xenia-canary/xenia-canary", r"xenia_canary_linux\.AppImage"),
}
SSE2 = {"org.duckstation.DuckStation": r"DuckStation-x64-SSE2\.AppImage"}
SINGLE_PROGRAMS = {"mesen"}
FORK = re.compile("fork|plus", re.IGNORECASE)
PACKAGES = (".zip", ".7z")


def program_of(app):
    for part in app.command:
        path = Path(part)
        if path.is_absolute() and path.is_file() and path.name != "env":
            return path.resolve()
    return None


def accepts(key, path):
    return path.suffix.lower() == ".appimage" or (key in SINGLE_PROGRAMS and not path.suffix)


def target_of(key, app):
    path = program_of(app) if key in SOURCES else None
    if not path or not accepts(key, path) or FORK.search(f"{path.parent.name}/{path.name}"):
        return None
    if key == "xenia" and "canary" not in path.name.lower():
        return None
    return path if os.access(path.parent, os.W_OK) and os.access(path, os.W_OK) else None


def asset_of(key, target, release):
    pattern = SSE2[key] if key in SSE2 and "sse2" in target.name.lower() else SOURCES[key][1]
    return next((
        asset for asset in release["assets"] if re.fullmatch(pattern, asset["name"]) and asset["digest"].startswith("sha256:")
    ), None)


def packed(asset):
    return asset["name"].lower().endswith(PACKAGES)


def is_running(_target):
    return False


def install(downloaded, target):
    replacing.replace_program(downloaded, target)
