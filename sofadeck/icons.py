from functools import lru_cache
from urllib.parse import unquote

from PySide6.QtCore import QObject, QSize, Qt, Slot
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtQuick import QQuickImageProvider

FALLBACK = "application-x-executable"
NEUTRAL = "#5b6678"
SAMPLE = 24


def load_pixmap(name, size):
    icon = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name)
    pixmap = icon.pixmap(size)
    if pixmap.isNull():
        pixmap = QIcon.fromTheme(FALLBACK).pixmap(size)
    if pixmap.isNull():
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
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
