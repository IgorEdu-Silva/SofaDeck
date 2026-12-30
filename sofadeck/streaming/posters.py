import hashlib
import json
import time
from urllib.error import HTTPError
from urllib.parse import quote, unquote
from urllib.request import Request, urlopen

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from .. import search
from ..paths import CACHE_HOME

MOVIE, SERIES = "movie", "series"
CATALOG = "https://v3-cinemeta.strem.io/catalog"
FOLDER = CACHE_HOME / "sofadeck" / "capas-de-filmes"
TIMEOUT = 6
OFFLINE_WAIT = 60
ABSENT_FOR = 7 * 24 * 3600


def address(kind, title, year, path):
    return "image://filme/" + quote(json.dumps([kind, title, year, path]), safe="")


def download(url):
    with urlopen(Request(url, headers={"User-Agent": "SofaDeck"}), timeout=TIMEOUT) as answer:
        return answer.read()


def choose(found, title, year):
    if year:
        found = [each for each in found if any(str(near) in each.get("releaseInfo", "") for near in (year - 1, year, year + 1))]
    same = [each for each in found if search.plain(each.get("name", "")) == search.plain(title)]
    return next(iter(same or found), None)


def picture_of(kind, title, year):
    answer = json.loads(download(f"{CATALOG}/{kind}/top/search={quote(title, safe='')}.json"))
    chosen = choose(answer.get("metas") or [], title, year) or {}
    for url in (chosen.get("background"), chosen.get("poster")):
        try:
            if url and not QImage.fromData(content := download(url)).isNull():
                return content
        except HTTPError:
            continue
    return b""


class PosterProvider(QQuickImageProvider):
    def __init__(self, frames):
        super().__init__(QQuickImageProvider.ImageType.Image, QQuickImageProvider.Flag.ForceAsynchronousImageLoading)
        self.frames = frames
        self.offline_until = 0.0

    def _stored(self, kind, title, year):
        target = FOLDER / (hashlib.sha1(f"{kind}|{title}|{year}".encode(errors="surrogateescape")).hexdigest() + ".jpg")
        try:
            details = target.stat()
            if details.st_size or time.time() - details.st_mtime < ABSENT_FOR:
                return target
        except OSError:
            pass
        if time.monotonic() < self.offline_until:
            return None
        try:
            content = picture_of(kind, title, year)
        except (OSError, ValueError):
            self.offline_until = time.monotonic() + OFFLINE_WAIT
            return None
        try:
            FOLDER.mkdir(parents=True, exist_ok=True)
            partial = target.with_suffix(".novo")
            partial.write_bytes(content)
            partial.replace(target)
        except OSError:
            return None
        return target

    def requestImage(self, name, size, requested):
        kind, title, year, path = json.loads(unquote(name))
        stored = self._stored(kind, title, year)
        image = QImage(str(stored)) if stored else QImage()
        if image.isNull():
            return self.frames.requestImage(quote(path, safe=""), size, requested)
        if 0 < requested.width() < image.width():
            image = image.scaledToWidth(requested.width(), Qt.TransformationMode.SmoothTransformation)
        return image
