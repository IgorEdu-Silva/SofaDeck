import re
import subprocess
import threading
import zipfile

from . import emulator_sources, releases, replacing, win32
from .paths import DATA_HOME

SOURCES = {
    "pcsx2-qt": ("PCSX2/pcsx2", r"pcsx2-v[\d.]+-windows-x64-Qt\.7z"),
    "org.duckstation.DuckStation": ("stenzek/duckstation", r"duckstation-windows-x64-release\.zip"),
    "rpcs3": ("RPCS3/rpcs3-binaries-win", r"rpcs3-v[\w.-]+_win64_msvc\.7z"),
    "shadps4": ("shadps4-emu/shadPS4", r"shadps4-win64-sdl-[\d.]+\.zip"),
    "azahar": ("azahar-emu/azahar", r"azahar-windows-msvc-[\d.]+\.zip"),
    "cemu": ("cemu-project/Cemu", r"cemu-[\d.]+-windows-x64\.zip"),
    "ppsspp": ("hrydgard/ppsspp", r"PPSSPP-v[\d.]+-Windows-x64\.zip"),
    "melonds": ("melonDS-emu/melonDS", r"melonDS-[\d.]+-windows-x86_64\.zip"),
    "mgba": ("mgba-emu/mgba", r"mGBA-[\d.]+-win64\.7z"),
    "mesen": ("SourMesen/Mesen2", r"Mesen_[\d.]+_Windows\.zip"),
    "rmg": ("Rosalie241/RMG", r"RMG-Portable-Windows64-v[\d.]+\.zip"),
    "snes9x": ("snes9xgit/snes9x", r"snes9x-[\d.]+-win32-x64\.zip"),
    "vita3k": ("Vita3K/Vita3K-builds", r"vita3k-[\w-]+-windows-x86_64\.7z"),
    "xemu": ("xemu-project/xemu", r"xemu-[\d.]+-windows-x86_64\.zip"),
    "flycast": ("flyinghead/flycast", r"flycast-win64-[\d.]+\.zip"),
    "xenia": ("xenia-canary/xenia-canary", r"xenia_canary_windows\.7z"),
}
SSE2 = {"org.duckstation.DuckStation": r"duckstation-windows-x64-sse2-release\.zip"}
PROGRAMS = {
    "pcsx2-qt": "pcsx2-qt.exe", "org.duckstation.DuckStation": r"duckstation-qt-x64-ReleaseLTCG(-SSE2)?.exe", "rpcs3": "rpcs3.exe",
    "shadps4": "shadps4.exe", "azahar": "azahar.exe", "cemu": "cemu.exe", "ppsspp": "ppssppwindows64.exe", "melonds": "melonds.exe",
    "mgba": "mgba.exe", "mesen": "mesen.exe", "rmg": "rmg.exe", "snes9x": "snes9x-x64.exe", "vita3k": "vita3k.exe", "xemu": "xemu.exe",
    "flycast": "flycast.exe", "xenia": "xenia_canary.exe",
}
UNPACKER = DATA_HOME / "sofadeck" / "7zr.exe"
UNPACKER_SOURCE = "ip7z/7zip"
UNPACK_LIMIT = 300


def accepts(key, path):
    return re.fullmatch(PROGRAMS[key], path.name, re.IGNORECASE) is not None


def is_running(target):
    name = target.name.lower()
    return any(
        found.lower() == name and win32.program_of(pid)[0].lower() in ("", str(target).lower()) for pid, found in win32.processes())


def unpacker():
    asset = next(
        (asset for asset in releases.latest(UNPACKER_SOURCE)["assets"] if asset["name"] == UNPACKER.name),
        None) if not UNPACKER.is_file() else None
    if asset:
        UNPACKER.parent.mkdir(parents=True, exist_ok=True)
        fresh = replacing.partial(UNPACKER)
        releases.download(UNPACKER_SOURCE, asset, fresh, lambda *_: None, threading.Event())
        fresh.replace(UNPACKER)
    if not UNPACKER.is_file():
        raise releases.UpdateError("Não consegui baixar o 7-Zip para abrir o arquivo")
    return UNPACKER


def unpack(package, folder):
    if zipfile.is_zipfile(package):
        with zipfile.ZipFile(package) as opened:
            opened.extractall(folder)
        return
    try:
        subprocess.run(
            [str(unpacker()), "x", "-y", f"-o{folder}", str(package)], check=True, timeout=UNPACK_LIMIT, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.SubprocessError as error:
        raise releases.UpdateError(replacing.WRONG) from error


def adapt():
    emulator_sources.SOURCES = SOURCES
    emulator_sources.SSE2 = SSE2
    emulator_sources.accepts = accepts
    emulator_sources.is_running = is_running
    emulator_sources.install = lambda downloaded, target: replacing.replace_folder(downloaded, target, unpack)
