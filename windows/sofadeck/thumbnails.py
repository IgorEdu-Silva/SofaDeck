from pathlib import Path
from urllib.parse import unquote

from PySide6.QtCore import QSize, Qt
from PySide6.QtQuick import QQuickImageProvider

from . import shell

SIZE = QSize(480, 270)


class ThumbnailProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(
            QQuickImageProvider.ImageType.Image, QQuickImageProvider.Flag.ForceAsynchronousImageLoading)

    def requestImage(self, name, size, requested):
        image = shell.item_image(str(Path(unquote(name))), SIZE)
        if 0 < requested.width() < image.width():
            image = image.scaledToWidth(requested.width(), Qt.TransformationMode.SmoothTransformation)
        return image
