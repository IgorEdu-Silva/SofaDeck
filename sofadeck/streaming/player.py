import time

from evdev import ecodes as e
from PySide6.QtCore import QObject, QTimer, Signal

from . import browser

POLL = 400
READY_LIMIT = 25
BAR_TIME = 4
WINDOW_SETTLE = 4
KEYS = {
    "confirm": (" ", "Space", 32, " "),
    "left": ("ArrowLeft", "ArrowLeft", 37),
    "right": ("ArrowRight", "ArrowRight", 39),
    "up": ("ArrowUp", "ArrowUp", 38),
    "down": ("ArrowDown", "ArrowDown", 40),
}
YOUTUBE_KEYS = {
    "confirm": ("k", "KeyK", 75, "k"),
    "l1": ("j", "KeyJ", 74, "j"),
    "r1": ("l", "KeyL", 76, "l"),
    "north": ("c", "KeyC", 67, "c"),
}
SKIP_KEY = ("s", "KeyS", 83, "s")
FULLSCREEN_KEY = ("f", "KeyF", 70, "f")
WINDOW_KEYS = {
    "confirm": e.KEY_SPACE, "left": e.KEY_LEFT, "right": e.KEY_RIGHT, "up": e.KEY_UP, "down": e.KEY_DOWN,
    "north": e.KEY_F,
}
STATUS = """(() => {
  const videos = [...document.querySelectorAll("video")];
  const video = videos.find((item) => !item.paused && item.readyState > 2) ?? videos.find((item) => item.duration) ?? videos[0];
  const visible = [...document.querySelectorAll(".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern")]
    .map((item) => item.getBoundingClientRect()).find((area) => area.width && area.height);
  return {
    time: video?.currentTime ?? 0, duration: Number.isFinite(video?.duration) ? video.duration : 0,
    paused: video?.paused ?? true, ended: video?.ended ?? false, loaded: (video?.readyState ?? 0) > 2,
    full: Boolean(document.fullscreenElement), advert: Boolean(document.querySelector(".ad-showing")),
    skip: visible ? [visible.x + visible.width / 2, visible.y + visible.height / 2] : null,
  };
})()"""
STYLE = """(() => {
  const style = document.createElement("style");
  style.textContent = ".ytp-chrome-bottom, .ytp-chrome-top, .ytp-gradient-bottom, .ytp-gradient-top, .ytp-fullscreen-grid, .ytp-overlays-container, .ytp-ce-element, .ytp-bezel, .ytp-fullscreen-quick-actions { opacity: 0 !important; pointer-events: none !important; }";
  document.documentElement.append(style);
})()"""


class Player(QObject):
    ready = Signal()
    changed = Signal()
    closed = Signal()
    failed = Signal(str)
    window_class = browser.WINDOW_CLASS
    keeps_place = False

    def __init__(self, hub, service, item, url):
        super().__init__(hub)
        self.hub = hub
        self.service = service
        self.item = item
        self.url = url
        self.is_ready = False
        self.stopped = False

    @property
    def title(self):
        return self.item["title"]

    def owns(self, window):
        return False

    def view(self):
        return {"title": self.title, "detail": self.item.get("detail", ""), "controlled": self.service.controlled}


class ControlledPlayer(Player):
    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.page = None
        self.status = {}
        self.busy = False
        self.started = 0.0
        self.shown_until = 0.0
        self.asked_fullscreen = 0.0
        self.poll = QTimer(self, interval=POLL)
        self.poll.timeout.connect(self._ask_status)
        hub.browser.targetClosed.connect(self._target_closed)

    def start(self):
        self.started = time.monotonic()
        self.hub.current(lambda _: self.hub.browser.open_page(self.url, self._opened, newWindow=True))

    def _opened(self, page):
        if self.stopped:
            if page:
                page.close()
            return
        if not page:
            self.closed.emit()
            return
        self.page = page
        self.poll.start()

    def _target_closed(self, target):
        if self.page and target == self.page.target:
            self.page = None
            self.closed.emit()

    def _ask_status(self):
        if self.page and not self.busy:
            self.busy = True
            self.page.evaluate(STATUS, self._received)

    def _received(self, status):
        self.busy = False
        if self.stopped or not status:
            return
        self.status = status
        if status["ended"] and self.is_ready and not status["advert"]:
            self.closed.emit()
            return
        if not self.is_ready:
            self._prepare(status)
        self.changed.emit()

    def _prepare(self, status):
        now = time.monotonic()
        full = status["full"] or self.service.profile != "youtube"
        if status["loaded"] and not full and now - self.asked_fullscreen > 1.5:
            self.asked_fullscreen = now
            self.page.evaluate(STYLE, lambda _: None)
            self.page.key(*FULLSCREEN_KEY)
        if (status["loaded"] and full) or now - self.started > READY_LIMIT:
            self.is_ready = True
            self.show_bar()
            self.ready.emit()

    def show_bar(self):
        self.shown_until = time.monotonic() + BAR_TIME

    def press(self, name):
        if not self.page:
            return
        self.show_bar()
        youtube = self.service.profile == "youtube"
        if name == "confirm" and self.status.get("skip"):
            self.page.click(*self.status["skip"])
        elif name == "west" and self.service.skip_label:
            self.page.key(*SKIP_KEY)
        elif youtube and name in YOUTUBE_KEYS:
            self.page.key(*YOUTUBE_KEYS[name])
        elif name in KEYS:
            self.page.key(*KEYS[name])
        self.changed.emit()
        QTimer.singleShot(120, self._ask_status)

    def pause(self):
        if self.page:
            self.page.evaluate("document.querySelectorAll('video').forEach((video) => video.pause())", lambda _: None)

    def view(self):
        shown = self.is_ready and (time.monotonic() < self.shown_until or self.status.get("paused", False)
                                   or bool(self.status.get("skip")))
        return {
            **super().view(), "shown": shown, "time": self.status.get("time", 0), "duration": self.status.get("duration", 0),
            "paused": self.status.get("paused", False), "advert": self.status.get("advert", False),
            "skippable": bool(self.status.get("skip")), "skipLabel": self.service.skip_label,
            "subtitles": self.service.subtitles,
        }

    def stop(self):
        self.stopped = True
        self.poll.stop()
        page, self.page = self.page, None
        if page:
            page.close()


class WindowPlayer(Player):
    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.process = None
        self.window_since = None
        self.poll = QTimer(self, interval=POLL)
        self.poll.timeout.connect(self._check)
        self.shown_until = 0.0
        self.window_open = False

    def start(self):
        executable = browser.find(self.service.protected)
        self.process = browser.open_window(executable, self.service.profile, self.url)
        self.poll.start()

    def window_changed(self, is_open):
        self.window_open = is_open
        if is_open and self.window_since is None:
            self.window_since = time.monotonic()

    def _check(self):
        now = time.monotonic()
        if self.process.poll() is not None or (self.is_ready and not self.window_open):
            self.closed.emit()
        elif not self.is_ready and self.window_since and now - self.window_since > WINDOW_SETTLE:
            self.is_ready = True
            self.shown_until = now + 2 * BAR_TIME
            self.ready.emit()
        self.changed.emit()

    def press(self, name):
        self.shown_until = time.monotonic() + BAR_TIME
        if name in WINDOW_KEYS:
            self.hub.output.tap(WINDOW_KEYS[name])
        self.changed.emit()

    def pause(self):
        return

    def view(self):
        return {**super().view(), "shown": self.is_ready and time.monotonic() < self.shown_until}

    def stop(self):
        self.stopped = True
        self.poll.stop()
        browser.stop_process(self.process)
