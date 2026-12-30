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
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtQuick import QQuickImageProvider

from .. import search
from ..paths import CACHE_HOME

VIDEO, IMAGE, AUDIO = KINDS = ("video", "imagem", "audio")
VIDEOS = {
    ".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".wmv", ".flv", ".mpg", ".mpeg", ".mts", ".m2ts", ".ts", ".3gp",
    ".ogv", ".vob", ".divx",
}
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
AUDIOS = {".mp3", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wav", ".wma", ".aiff", ".ape", ".alac"}
EXTENSIONS = {**dict.fromkeys(VIDEOS, VIDEO), **dict.fromkeys(IMAGES, IMAGE), **dict.fromkeys(AUDIOS, AUDIO)}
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


def kind_of(path):
    return EXTENSIONS.get(os.path.splitext(path)[1].lower(), "")


def is_media(entry, kinds):
    suffix = os.path.splitext(entry.name)[1].lower()
    if entry.name.startswith(".") or kind_of(entry.name) not in kinds:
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


def walk(folder, budget, kinds):
    waiting = deque([folder])
    while waiting:
        for entry in entries(waiting.popleft()):
            if not budget.spend():
                return
            if is_media(entry, kinds):
                yield entry
            elif is_folder(entry, False):
                waiting.append(entry.path)


def may_have_media(folder, limit):
    budget = Budget(FOLDER_ENTRIES, max(0, min(FOLDER_SECONDS, limit - time.monotonic())))
    return next(walk(folder, budget, KINDS), None) is not None or budget.spent


def files_in(folder, kinds=KINDS):
    return sorted((entry.path for entry in entries(folder) if is_media(entry, kinds)), key=lambda path: natural(Path(path).name))


def folders_in(folder):
    limit = time.monotonic() + LIST_SECONDS
    found = [entry.path for entry in entries(folder) if is_folder(entry, True) and may_have_media(entry.path, limit)]
    return sorted(found, key=lambda path: natural(Path(path).name))


def collect(folders, kind):
    budget = Budget(SEARCH_ENTRIES, SEARCH_SECONDS)
    found = {}
    for folder in folders:
        for entry in walk(folder, budget, (kind,)):
            found.setdefault(os.path.realpath(entry.path), entry.path)
    return sorted(found.values(), key=lambda path: (natural(str(Path(path).parent)), natural(Path(path).name)))


def search_files(text, folders):
    budget = Budget(SEARCH_ENTRIES, SEARCH_SECONDS)
    found = {}
    for folder in folders:
        for entry in walk(folder, budget, KINDS):
            if search.matches(text, Path(entry.name).stem):
                found.setdefault(os.path.realpath(entry.path), entry.path)
            if len(found) >= SEARCH_RESULTS:
                break
    return sorted(found.values(), key=lambda path: natural(Path(path).name))


def picture(path):
    return "image://video/" + quote(path, safe="")


def thumbnail_command(path, target):
    if kind_of(path) == AUDIO:
        program = shutil.which("ffmpeg")
        return program and [program, "-nostdin", "-y", "-loglevel", "error", "-i", path, "-an", "-frames:v", "1", target]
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


def smaller_image(path, requested):
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    size = reader.size()
    if 0 < requested.width() < size.width():
        reader.setScaledSize(size.scaled(requested.width(), size.height(), Qt.AspectRatioMode.KeepAspectRatio))
    return reader.read()


class ThumbnailProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(
            QQuickImageProvider.ImageType.Image, QQuickImageProvider.Flag.ForceAsynchronousImageLoading)

    def requestImage(self, name, size, requested):
        path = unquote(name)
        if kind_of(path) == IMAGE:
            return smaller_image(path, requested)
        found = thumbnail(path)
        image = QImage(str(found)) if found else QImage()
        if 0 < requested.width() < image.width():
            image = image.scaledToWidth(requested.width(), Qt.TransformationMode.SmoothTransformation)
        return image
