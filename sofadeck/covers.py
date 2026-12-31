import html
import re
import unicodedata
from collections import deque

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .gamelist import image
from .paths import DATA_HOME

FOLDER = DATA_HOME / "sofadeck" / "capas"
PREVIEW = FOLDER / "previa.png"
CREDITS = "github.com/xlenore e gametdb.com"
DISCS = {
    "PlayStation 1": "https://raw.githubusercontent.com/xlenore/psx-covers/main/covers",
    "PlayStation 2": "https://raw.githubusercontent.com/xlenore/ps2-covers/main/covers",
}
FRONTS = "https://art.gametdb.com"
SWITCH_NAMES = "https://www.gametdb.com/switchtdb.txt?LANG=EN"
SWITCH_NAME = re.compile(r"^([0-9A-Z]{5}) = (.+)$", re.MULTILINE)
SWITCH_TRIES = 3
MARKS = str.maketrans("", "", "™®©")
SWITCH = "Nintendo Switch"
SWITCH_REGIONS = ("US", "EN")
REGIONS = {"E": ("EN", "US"), "U": ("US", "EN"), "J": ("JA", "EN")}
CODE_REGIONS = {"E": ("US", "EN"), "P": ("EN", "US"), "J": ("JA", "US")}
TIMEOUT = 15000
PARALLEL = 4
HEIGHT = 878
SPINE = 46
EDGE = 8


def key_of(text):
    plain = unicodedata.normalize("NFKD", html.unescape(text).translate(MARKS)).replace("&", "and").lower()
    return "".join(letter for letter in plain if letter.isalnum())


def path_for(shelf, code):
    return FOLDER / key_of(shelf) / f"{key_of(code)}.png"


def saved(shelf, code):
    return image(path_for(shelf, code)) if code else ""


def corners(*points):
    return QPolygonF([QPointF(*point) for point in points])


def stretch(size, target):
    source = corners((0, 0), (size.width(), 0), (size.width(), size.height()), (0, size.height()))
    return QTransform.quadToQuad(source, target)


def box(front):
    width = round(front.width() / front.height() * (HEIGHT - 70))
    canvas = QImage(SPINE + width + 2 * EDGE, HEIGHT, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    right = SPINE + width
    painter = QPainter(canvas)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#17191d"))
    painter.drawPolygon(corners(
        (0, 26), (SPINE, 4), (right + EDGE, 34), (right + 2 * EDGE, 40), (right + 2 * EDGE, HEIGHT - 36),
        (right + EDGE, HEIGHT - 30), (SPINE, HEIGHT - 4), (0, HEIGHT - 22)))
    strip = front.copy(0, 0, max(1, front.width() // 14), front.height()).scaled(
        1, 8, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).scaled(
        SPINE, HEIGHT, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    painter.setTransform(stretch(strip.size(), corners((4, 34), (SPINE, 14), (SPINE, HEIGHT - 14), (4, HEIGHT - 30))))
    painter.drawImage(0, 0, strip)
    painter.fillRect(strip.rect(), QColor(0, 0, 0, 130))
    painter.setTransform(stretch(front.size(), corners(
        (SPINE, 14), (right, 42), (right, HEIGHT - 38), (SPINE, HEIGHT - 14))))
    painter.drawImage(0, 0, front)
    shine = QLinearGradient(0, 0, front.width(), 0)
    for place, color in ((0, QColor(255, 255, 255, 80)), (0.02, QColor(0, 0, 0, 60)), (0.06, QColor(0, 0, 0, 0)),
                         (0.94, QColor(0, 0, 0, 0)), (1, QColor(0, 0, 0, 70))):
        shine.setColorAt(place, color)
    painter.fillRect(front.rect(), shine)
    painter.end()
    return canvas


def cartridge(front):
    canvas = QImage(480, 720, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    painter.setPen(QPen(QColor("#10161a"), 4))
    painter.setBrush(QColor("#1d272d"))
    painter.drawRoundedRect(QRectF(2, 2, 476, 716), 48, 48)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0d1215"))
    painter.drawRoundedRect(QRectF(162, 26, 156, 26), 6, 6)
    painter.drawPolygon(corners((196, 662), (284, 662), (240, 696)))
    label = QRectF(30, 52, 420, 580)
    painter.drawRoundedRect(label.adjusted(-5, -5, 5, 5), 24, 24)
    outline = QPainterPath()
    outline.addRoundedRect(label, 20, 20)
    painter.setClipPath(outline)
    height = max(label.height(), label.width() * front.height() / front.width())
    width = height * front.width() / front.height()
    painter.drawImage(QRectF(label.center().x() - width / 2, label.center().y() - height / 2, width, height), front)
    painter.end()
    return canvas


def front_from(picture):
    front = QImage(700, 812, QImage.Format.Format_RGB32)
    front.fill(Qt.GlobalColor.black)
    painter = QPainter(front)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    small = picture.scaled(24, 14, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    painter.drawImage(QRectF(-400, 0, 1500, 812), small)
    painter.fillRect(front.rect(), QColor(0, 0, 0, 90))
    height = 700 * picture.height() / picture.width()
    painter.drawImage(QRectF(0, (812 - height) / 2, 700, height), picture)
    painter.end()
    return front


SHELVES = {
    "Wii": (("cover3D", "png", None), ("cover", "png", box)),
    "Wii U": (("cover3D", "png", None), ("coverHQ", "jpg", box), ("coverM", "jpg", box)),
    "Nintendo DS": (("coverHQ", "jpg", box), ("coverM", "jpg", box), ("coverS", "png", box)),
    "Nintendo 3DS": (("coverHQ", "jpg", box), ("coverM", "jpg", box)),
}


class Covers(QObject):
    offered = Signal(str, str)
    stored = Signal()
    progressed = Signal(int, int)
    finished = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager = QNetworkAccessManager(self)
        self.manager.setTransferTimeout(TIMEOUT)
        self.switch_names = None
        self.waiting_names = []
        self.absent = set()
        self.unreachable = False
        self.offering = False
        self.queue = deque()
        self.running = 0
        self.total = 0
        self.found = 0
        self.changed = QTimer(self, singleShot=True, interval=500)
        self.changed.timeout.connect(self.stored)

    @property
    def busy(self):
        return self.running > 0 or bool(self.queue)

    def wanted(self, games):
        return [game for game in games if game.code and (game.console or game.source) and game.id not in self.absent]

    def offer(self, games):
        if self.offering or self.busy:
            return
        self.offering = True
        self.unreachable = False
        self._offer_next(deque(sorted(self.wanted(games), key=lambda game: game.console == SWITCH)))

    def _offer_next(self, games):
        if not games or self.unreachable:
            self.offering = False
            return
        game = games.popleft()

        def ready(done):
            if done:
                self.offering = False
                self.offered.emit(game.name, image(PREVIEW))
            else:
                self._offer_next(games)

        self._fetch(game, PREVIEW, ready)

    def download(self, games):
        if self.busy:
            return
        self.unreachable = False
        self.queue = deque(self.wanted(games))
        self.total, self.found = len(self.queue), 0
        for _ in range(min(PARALLEL, self.total)):
            self._next()

    def _next(self):
        if not self.queue:
            return
        game = self.queue.popleft()
        self.running += 1

        def ready(done):
            self.running -= 1
            self.found += done
            if done:
                if not self.changed.isActive():
                    self.changed.start()
            if self.unreachable:
                self.queue.clear()
            self.progressed.emit(self.total - len(self.queue) - self.running, self.total)
            self._next()
            if not self.busy:
                self.finished.emit(self.found, self.total)

        self._fetch(game, path_for(game.shelf, game.code), ready)

    def _fetch(self, game, target, ready):
        def begin():
            self._try(deque(self._addresses(game)), game, target, ready)

        if game.console == SWITCH and self.switch_names is None:
            self.waiting_names.append(begin)
            if len(self.waiting_names) == 1:
                self._read(SWITCH_NAMES, self._names_ready)
            return
        begin()

    def _names_ready(self, content):
        if content is not None:
            self.switch_names = {}
            for code, name in SWITCH_NAME.findall(content.decode(errors="replace")):
                self.switch_names.setdefault(key_of(name), []).append(code)
        waiting, self.waiting_names = self.waiting_names, []
        for begin in waiting:
            begin()

    def _addresses(self, game):
        if game.source:
            return [(game.source, None)]
        if game.console in DISCS and game.code:
            root = DISCS[game.console]
            return [(f"{root}/3d/{game.code}.png", None), (f"{root}/default/{game.code}.jpg", box)]
        if game.console == "PlayStation 3" and game.code:
            regions = REGIONS.get(game.code[2:3], ("US", "EN", "JA"))
            return [(f"{FRONTS}/ps3/{size}/{region}/{game.code}.jpg", box)
                    for region in regions for size in ("coverHQ", "coverM")]
        if game.console in SHELVES:
            regions = CODE_REGIONS.get(game.code[3:4], ("EN", "US", "JA"))
            return [
                (f"{FRONTS}/{game.shelf}/{kind}/{region}/{game.code}.{ending}", shape)
                for kind, ending, shape in SHELVES[game.console] for region in regions]
        if game.console == SWITCH:
            codes = (self.switch_names or {}).get(key_of(game.name), [])[:SWITCH_TRIES]
            cartridges = [(f"{FRONTS}/switch/cart/{region}/{code}.png", None) for code in codes for region in SWITCH_REGIONS]
            return cartridges + [(f"{FRONTS}/switch/{size}/{region}/{code}.jpg", cartridge)
                                 for code in codes for region in SWITCH_REGIONS for size in ("coverHQ", "coverM")]
        return []

    def _try(self, addresses, game, target, ready):
        if self.unreachable:
            ready(False)
            return
        if not addresses:
            drawn = QImage(QUrl(game.fallback).toLocalFile()) if game.fallback else QImage()
            if not drawn.isNull() and self._save(box(front_from(drawn)), target):
                ready(True)
                return
            self.absent.add(game.id)
            ready(False)
            return
        address, shape = addresses.popleft()

        def arrived(content):
            picture = QImage.fromData(content) if content else QImage()
            if not picture.isNull():
                if shape:
                    picture = shape(picture.convertToFormat(QImage.Format.Format_RGB32))
                if self._save(picture, target):
                    ready(True)
                    return
            self._try(addresses, game, target, ready)

        self._read(address, arrived)

    @staticmethod
    def _save(picture, target):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        temporary = target.with_suffix(".parte")
        if not picture.save(str(temporary), "PNG"):
            return False
        try:
            temporary.replace(target)
        except OSError:
            return False
        return True

    def _read(self, address, arrived):
        request = QNetworkRequest(QUrl(address))
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute, QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        reply = self.manager.get(request)

        def done():
            answered = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
            failed = reply.error() != QNetworkReply.NetworkError.NoError
            if failed and not answered:
                self.unreachable = True
            content = None if failed else bytes(reply.readAll())
            reply.deleteLater()
            arrived(content)

        reply.finished.connect(done)

    @staticmethod
    def forget_preview():
        try:
            PREVIEW.unlink(missing_ok=True)
        except OSError:
            return
