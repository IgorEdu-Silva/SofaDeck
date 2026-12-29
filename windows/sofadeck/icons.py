import re
from functools import lru_cache
from urllib.parse import unquote

from PySide6.QtCore import QObject, QSize, Qt, Slot
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtQuick import QQuickImageProvider

from . import identity, shell
from .paths import PACKAGE

FALLBACK = "application-x-executable"
NEUTRAL = "#5b6678"
SAMPLE = 24
FOLDER = PACKAGE / "icones"
PROGRAM_ICON = re.compile(r"^(.+\.(?:exe|dll|ico|icl|cpl)),(-?\d+)$", re.IGNORECASE)
PROGRAM = re.compile(r"\.(exe|dll|ico)$", re.IGNORECASE)


def drawing(name, size):
    path = FOLDER / f"{name}.svg"
    return QIcon(str(path)).pixmap(size) if path.is_file() else QPixmap()


def find_pixmap(name, size):
    if name.startswith(shell.APPS_FOLDER):
        return QPixmap.fromImage(shell.item_image(name, size))
    if match := PROGRAM_ICON.match(name):
        return QPixmap.fromImage(shell.program_icon(match.group(1), int(match.group(2)), size))
    if PROGRAM.search(name):
        return QPixmap.fromImage(shell.program_icon(name, 0, size))
    if "\\" in name or "/" in name:
        return QIcon(name).pixmap(size)
    if name in identity.programs:
        return QPixmap.fromImage(shell.program_icon(identity.programs[name], 0, size))
    return drawing(name, size)


def load_pixmap(name, size):
    pixmap = find_pixmap(name, size)
    if pixmap.isNull():
        pixmap = drawing(FALLBACK, size)
    if pixmap.width() > size.width() or pixmap.height() > size.height():
        pixmap = pixmap.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return pixmap


@lru_cache(maxsize=1024)
def dominant_color(name):
    image = load_pixmap(name, QSize(64, 64)).toImage().convertToFormat(QImage.Format.Format_ARGB32)
    image = image.scaled(SAMPLE, SAMPLE)
    buckets = {}
    for y in range(SAMPLE):
        for x in range(SAMPLE):
            color = image.pixelColor(x, y)
            weight = color.alphaF() * color.hsvSaturationF() * color.valueF()
            if weight > 0.15:
                bucket = buckets.setdefault(int(color.hsvHueF() * 12) % 12, [0.0, 0.0, 0.0, 0.0])
                for position, part in enumerate((1.0, color.redF(), color.greenF(), color.blueF())):
                    bucket[position] += part * weight
    if not buckets:
        return NEUTRAL
    total, red, green, blue = max(buckets.values())
    return QColor.fromRgbF(red / total, green / total, blue / total).name()


class IconProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, name, size, requested):
        return load_pixmap(unquote(name), requested if requested.width() > 0 else QSize(128, 128))


class IconColors(QObject):
    @Slot(str, result=str)
    def of(self, name):
        return dominant_color(name or FALLBACK)
