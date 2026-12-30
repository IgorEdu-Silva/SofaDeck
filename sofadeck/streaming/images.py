from PySide6.QtNetwork import QNetworkAccessManager, QNetworkDiskCache
from PySide6.QtQml import QQmlNetworkAccessManagerFactory

from ..paths import CACHE_HOME

FOLDER = CACHE_HOME / "sofadeck" / "imagens"
SIZE_LIMIT = 300 * 1024 * 1024


class ImageNetwork(QQmlNetworkAccessManagerFactory):
    def create(self, parent):
        manager = QNetworkAccessManager(parent)
        cache = QNetworkDiskCache(manager)
        cache.setCacheDirectory(str(FOLDER))
        cache.setMaximumCacheSize(SIZE_LIMIT)
        manager.setCache(cache)
        return manager
