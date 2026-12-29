import hashlib
import os
import re
import shutil
import subprocess
import time
from collections import deque
from pathlib import Path
from urllib.parse import quote, unquote

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from .. import search
from ..paths import CACHE_HOME

EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".wmv", ".flv", ".mpg", ".mpeg", ".mts", ".m2ts", ".ts", ".3gp",
    ".ogv", ".vob", ".divx",
}
STREAM_MINIMUM = 1 << 20
THUMBNAILS = CACHE_HOME / "sofadeck" / "videos"
THUMBNAIL_WIDTH = 480
THUMBNAIL_LIMIT = 10
FOLDER_ENTRIES = 20000
FOLDER_SECONDS = 1.0
LIST_SECONDS = 6.0
SEARCH_ENTRIES = 200000
SEARCH_SECONDS = 15.0
SEARCH_RESULTS = 100


class Budget:
    def __init__(self, entries, seconds):
        self.entries = entries
        self.limit = time.monotonic() + seconds

    def spend(self):
        self.entries -= 1
        return not self.spent

    @property
    def spent(self):
        return self.entries <= 0 or time.monotonic() > self.limit


def natural(name):
    return [(0, int(part), "") if part.isdecimal() else (1, 0, part) for part in re.split(r"(\d+)", search.plain(name)) if part]


def is_video(entry):
    suffix = os.path.splitext(entry.name)[1].lower()
    if entry.name.startswith(".") or suffix not in EXTENSIONS:
        return False
    try:
        return entry.is_file() and (suffix != ".ts" or entry.stat().st_size >= STREAM_MINIMUM)
    except OSError:
        return False


def entries(folder):
    try:
        with os.scandir(folder) as found:
            return list(found)
    except OSError:
        return []


def is_folder(entry, follow):
    try:
        return not entry.name.startswith(".") and entry.is_dir(follow_symlinks=follow)
    except OSError:
        return False


def walk(folder, budget):
    waiting = deque([folder])
    while waiting:
        for entry in entries(waiting.popleft()):
            if not budget.spend():
                return
            if is_video(entry):
                yield entry
            elif is_folder(entry, False):
                waiting.append(entry.path)


def may_have_videos(folder, limit):
    budget = Budget(FOLDER_ENTRIES, max(0, min(FOLDER_SECONDS, limit - time.monotonic())))
    return next(walk(folder, budget), None) is not None or budget.spent


def videos_in(folder):
    return sorted((entry.path for entry in entries(folder) if is_video(entry)), key=lambda path: natural(Path(path).name))


def folders_in(folder):
    limit = time.monotonic() + LIST_SECONDS
    found = [entry.path for entry in entries(folder) if is_folder(entry, True) and may_have_videos(entry.path, limit)]
    return sorted(found, key=lambda path: natural(Path(path).name))


def search_videos(text, folders):
    budget = Budget(SEARCH_ENTRIES, SEARCH_SECONDS)
    found = {}
    for folder in folders:
        for entry in walk(folder, budget):
            if search.matches(text, Path(entry.name).stem):
                found.setdefault(os.path.realpath(entry.path), entry.path)
            if len(found) >= SEARCH_RESULTS:
                break
    return sorted(found.values(), key=lambda path: natural(Path(path).name))


def picture(path):
    return "image://video/" + quote(path, safe="")


def thumbnail_command(path, target):
    if program := shutil.which("ffmpegthumbnailer"):
        return [program, "-i", path, "-o", target, "-s", str(THUMBNAIL_WIDTH), "-c", "jpeg", "-q", "8"]
    if program := shutil.which("ffmpeg"):
        return [
            program, "-nostdin", "-y", "-loglevel", "error", "-ss", "1", "-i", path, "-frames:v", "1",
            "-vf", f"scale={THUMBNAIL_WIDTH}:-2", target,
        ]
    return None


def thumbnail(path):
    try:
        changed = os.stat(path).st_mtime_ns
    except OSError:
        return None
    target = THUMBNAILS / (hashlib.sha1(f"{path}|{changed}".encode(errors="surrogateescape")).hexdigest() + ".jpg")
    if target.exists():
        return target
    partial = target.with_name("novo-" + target.name)
    command = thumbnail_command(path, str(partial))
    if not command:
        return None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            command, timeout=THUMBNAIL_LIMIT, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        partial.replace(target)
    except (OSError, subprocess.SubprocessError):
        partial.unlink(missing_ok=True)
        return None
    return target


class ThumbnailProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(
            QQuickImageProvider.ImageType.Image, QQuickImageProvider.Flag.ForceAsynchronousImageLoading)

    def requestImage(self, name, size, requested):
        found = thumbnail(unquote(name))
        image = QImage(str(found)) if found else QImage()
        if 0 < requested.width() < image.width():
            image = image.scaledToWidth(requested.width(), Qt.TransformationMode.SmoothTransformation)
        return image
