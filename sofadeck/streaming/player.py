import json
import time

from evdev import ecodes as e
from PySide6.QtCore import QObject, QTimer, Signal

from . import browser, extension
from .sign_in import accept_cookies

POLL = 400
READY_LIMIT = 25
BAR_TIME = 5
WINDOW_RETRY = 2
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
EXTENSION_KEYS = {
    "confirm": e.KEY_ENTER, "back": e.KEY_ESC,
    "left": e.KEY_LEFT, "right": e.KEY_RIGHT, "up": e.KEY_UP, "down": e.KEY_DOWN,
}
STATUS = """(() => {
  const videos = [...document.querySelectorAll("video")];
  const video = videos.find((item) => !item.paused && item.readyState > 2) ?? videos.find((item) => item.duration) ?? videos[0];
  const visible = [...document.querySelectorAll(".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern")]
    .map((item) => item.getBoundingClientRect()).find((area) => area.width && area.height);
  return {
    time: video?.currentTime ?? 0, duration: Number.isFinite(video?.duration) ? video.duration : 0,
    paused: video?.paused ?? true, ended: video?.ended ?? false, loaded: (video?.readyState ?? 0) > 2,
    full: Boolean(document.fullscreenElement), filled: innerWidth >= screen.width - 2 && innerHeight >= screen.height - 2, address: location.pathname + location.search, advert: Boolean(document.querySelector(".ad-showing")),
    skip: visible ? [visible.x + visible.width / 2, visible.y + visible.height / 2] : null,
  };
})()"""
STYLE = """(() => {
  const style = document.createElement("style");
  style.textContent = ".ytp-chrome-bottom, .ytp-chrome-top, .ytp-gradient-bottom, .ytp-gradient-top, .ytp-fullscreen-grid, .ytp-overlays-container, .ytp-ce-element, .ytp-bezel, .ytp-fullscreen-quick-actions { opacity: 0 !important; pointer-events: none !important; }";
  document.documentElement.append(style);
})()"""
CLEAN = """(() => {
  if (document.getElementById("sofadeck-limpo") || !document.documentElement) return;
  const style = document.createElement("style");
  style.id = "sofadeck-limpo";
  style.textContent = '[data-uia="controls-standard"], .watch-video--bottom-controls-container, [data-testid="player-controls-root"], [data-t="header-default"] { opacity: 0 !important }';
  document.documentElement.append(style);
})()"""
TRACK, BUTTONS, PANEL_SEASONS, PANEL_EPISODES, PANEL_CHOICE, LEAVING = "linha", "botoes", "temporadas", "episodios", "escolha", "sair"
PANELS = (PANEL_SEASONS, PANEL_EPISODES, PANEL_CHOICE, LEAVING)
SUBTITLES, QUALITIES, BACKWARD, TOGGLE, FORWARD, LIBRARY = "legendas", "qualidade", "voltar", "pausar", "avancar", "episodios"
OPTIONS_EVERY = 5


class Player(QObject):
    ready = Signal()
    changed = Signal()
    closed = Signal()
    failed = Signal(str)
    window_class = browser.WINDOW_CLASS
    keeps_place = False
    handles_back = False

    def __init__(self, hub, service, item, url):
        super().__init__(hub)
        self.hub = hub
        self.service = service
        self.item = item
        self.url = url
        self.is_ready = False
        self.stopped = False
        self.uses_pad = service.controlled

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
        self.asked_window = 0.0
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
        accept_cookies(page)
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
        full = status["full"] or not self.service.fullscreen_key
        if not status["filled"]:
            if now - max(self.asked_window, self.started) > WINDOW_RETRY:
                self.asked_window = now
                self.hub.browser.refill_screen(self.page.target)
        elif status["loaded"] and not full and now - self.asked_fullscreen > 1.5:
            self.asked_fullscreen = now
            self.page.evaluate(STYLE, lambda _: None)
            self.page.key(*FULLSCREEN_KEY)
        if (status["loaded"] and full and status["filled"]) or now - self.started > READY_LIMIT:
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
        }

    def stop(self):
        self.stopped = True
        self.poll.stop()
        page, self.page = self.page, None
        if page:
            page.close()


class TelevisionControls:
    handles_back = True
    always_shown = False
    seeks = True
    has_subtitles = True

    def _prepare_controls(self, library=None):
        self.library = library
        self.zone = BUTTONS
        self.button = TOGGLE
        self.season = library["season"] if library else 0
        self.episode = 0
        self.asked_season = None
        self.subtitles = []
        self.qualities = []
        self.choice = SUBTITLES
        self.cursor = 0
        self.leaves = False

    def _seek(self, forward):
        raise NotImplementedError

    def _toggle(self):
        raise NotImplementedError

    def _choose(self, kind, identifier):
        raise NotImplementedError

    def _is_paused(self):
        return False

    def _skip(self):
        return False

    def _press_hidden(self, name):
        return False

    @property
    def panel(self):
        return self.zone in PANELS

    @property
    def is_shown(self):
        return self.is_ready and (
            self.always_shown or self.panel or time.monotonic() < self.shown_until or self._is_paused() or self._skip())

    def _choices(self, kind):
        return self.subtitles if kind == SUBTITLES else self.qualities

    def _buttons(self):
        shown = [(SUBTITLES, bool(self.subtitles))] if self.has_subtitles else []
        if self.service.has_quality:
            shown.append((QUALITIES, bool(self.qualities)))
        if self.seeks:
            shown += [(BACKWARD, True), (TOGGLE, True), (FORWARD, True)]
        if self.library and self.library["seasons"]:
            shown.append((LIBRARY, True))
        return shown

    def _move(self, step):
        usable = [name for name, enabled in self._buttons() if enabled]
        if usable:
            place = usable.index(self.button) if self.button in usable else 0
            self.button = usable[max(0, min(len(usable) - 1, place + step))]

    def _open_choice(self, kind):
        choices = self._choices(kind)
        if choices:
            self.zone, self.choice, self.button = PANEL_CHOICE, kind, kind
            self.cursor = next((place for place, item in enumerate(choices) if item["chosen"]), 0)

    def _press_choice(self, name):
        choices = self._choices(self.choice)
        if name in ("up", "down"):
            self.cursor = max(0, min(len(choices) - 1, self.cursor + (1 if name == "down" else -1)))
        elif name == "confirm" and self.cursor < len(choices):
            for place, item in enumerate(choices):
                item["chosen"] = place == self.cursor
            self._choose(self.choice, choices[self.cursor]["id"])
            self.zone = BUTTONS

    def _stay(self):
        self.zone, self.button = BUTTONS, TOGGLE
        self.shown_until = 0

    def _press_leaving(self, name):
        if name in ("left", "right"):
            self.leaves = name == "right"
        elif name == "confirm":
            if self.leaves:
                self.closed.emit()
            else:
                self._stay()

    def _back(self, was_shown):
        if self.zone == LEAVING:
            self._stay()
            self.changed.emit()
        elif self.panel:
            self.button = LIBRARY if self.zone != PANEL_CHOICE else self.choice
            self.zone = BUTTONS
            self.show_bar()
            self.changed.emit()
        elif was_shown and not self.always_shown and not self._is_paused() and not self._skip():
            self.shown_until = 0
            self.changed.emit()
        else:
            self.zone, self.leaves = LEAVING, False
            self.changed.emit()

    def _press_controls(self, name, was_shown):
        if self.zone == LEAVING:
            self._press_leaving(name)
        elif self.zone == PANEL_CHOICE:
            self._press_choice(name)
        elif self.panel:
            self._press_panel(name)
        elif name == "north":
            self._open_choice(SUBTITLES)
        elif name in ("l1", "r1"):
            self._seek(name == "r1")
        elif not was_shown and not self._press_hidden(name):
            aims = name in ("left", "right")
            self.zone, self.button = TRACK if aims and self.seeks else BUTTONS, TOGGLE
            if aims:
                self._seek(name == "right")
            elif name == "confirm":
                self._toggle()
        elif was_shown and name in ("up", "down"):
            self.zone = TRACK if name == "up" and self.seeks else BUTTONS
        elif was_shown and name in ("left", "right"):
            if self.zone == TRACK:
                self._seek(name == "right")
            else:
                self._move(1 if name == "right" else -1)
        elif was_shown and name == "confirm":
            self._use()

    def _use(self):
        if self.zone == TRACK or self.button == TOGGLE:
            self._toggle()
        elif self.button in (SUBTITLES, QUALITIES):
            self._open_choice(self.button)
        elif self.button == LIBRARY:
            self._open_library()
        else:
            self._seek(self.button == FORWARD)

    def _controls_view(self):
        choices = self._choices(self.choice) if self.zone == PANEL_CHOICE else []
        return {
            "shown": self.is_shown, "television": True, "tint": self.service.tint, "zone": self.zone, "button": self.button,
            "buttons": [{"name": name, "enabled": enabled} for name, enabled in self._buttons()],
            "choice": self.choice if choices else "", "choices": [{"name": item["name"], "chosen": item["chosen"]} for item in choices],
            "cursor": self.cursor, "leaves": self.leaves, "subtitles": bool(self.subtitles),
        }


class TelevisionPlayer(TelevisionControls, ControlledPlayer):
    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self._prepare_controls(item.get("library"))
        self.until_options = 0
        self.asking_options = False
        self.asked_choice = 0

    def _is_paused(self):
        return self.status.get("paused", False)

    def _skip(self):
        return bool(self.status.get("skip"))

    def _received(self, status):
        super()._received(status)
        if self.page and status and self.service.has_details:
            self.page.evaluate(CLEAN, lambda _: None)
            self._follow()
        if self.page and self.is_ready and status and not status["advert"]:
            self.until_options -= 1
            if self.until_options <= 0 and self.zone != PANEL_CHOICE:
                self._ask_options()

    def _run(self, action, reply):
        self.page.evaluate(f"({self.service.script()}).{action}", reply)

    def _ask_options(self):
        if self.asking_options or not self._wants_options():
            return
        self.asking_options = True
        self.until_options = OPTIONS_EVERY
        asked = self.asked_choice

        def received(options):
            self.asking_options = False
            if self.stopped or not options or asked != self.asked_choice or self.zone == PANEL_CHOICE:
                return
            self.subtitles, self.qualities = options["subtitles"], options["qualities"]
            self.changed.emit()

        self._run("options()", received)

    def _wants_options(self):
        return self.service.reads_options_always or not self.subtitles

    def _choose(self, kind, identifier):
        self.asked_choice += 1
        self.until_options = OPTIONS_EVERY
        self._run(f"{'subtitle' if kind == SUBTITLES else 'quality'}({json.dumps(identifier)})", lambda _: None)

    def _playing(self):
        if not self.library:
            return None
        address = self.status.get("address", "").partition("?")[0].split("/")
        for season, episodes in self.library["episodes"].items():
            for position, episode in enumerate(episodes):
                if episode["id"] and episode["id"] in address:
                    return season, position
        return None

    def _follow(self):
        found = self._playing()
        if found:
            season, position = found
            name = self.library["seasons"][season]
            self.item = {**self.item, "title": self.library["name"], "detail": f"{name} · {self.library['episodes'][season][position]['title']}"}

    def _seek(self, forward):
        youtube = self.service.profile == "youtube"
        name = ("r1" if forward else "l1") if youtube else ("right" if forward else "left")
        self.page.key(*(YOUTUBE_KEYS if youtube else KEYS)[name])

    def _toggle(self):
        self.page.key(*(YOUTUBE_KEYS if self.service.profile == "youtube" else KEYS)["confirm"])

    def press(self, name):
        if not self.page:
            return
        was_shown = self.is_shown
        if name == "back":
            self._back(was_shown)
            return
        self.show_bar()
        if not self.panel and name == "confirm" and self.status.get("skip"):
            self.page.click(*self.status["skip"])
        elif not self.panel and name == "west" and self.service.skip_label:
            self.page.key(*SKIP_KEY)
        else:
            self._press_controls(name, was_shown)
        self.changed.emit()
        QTimer.singleShot(120, self._ask_status)

    def _open_library(self):
        found = self._playing()
        self.season, self.episode = found or (self.library["season"], 0)
        self.zone = PANEL_EPISODES
        self._load_season()

    def _episodes(self):
        return self.library["episodes"].get(self.season, []) if self.library else []

    def _load_season(self):
        season = self.season
        if season in self.library["episodes"] or self.asked_season == season:
            return
        self.asked_season = season

        def received(episodes):
            if self.stopped:
                return
            self.asked_season = None
            if episodes:
                self.library["episodes"][season] = episodes
            self.changed.emit()
            if self.panel and self.season != season:
                self._load_season()

        self.service.season(season, received)

    def _press_panel(self, name):
        step = {"up": -1, "down": 1}.get(name, 0)
        if self.zone == PANEL_SEASONS:
            if step:
                chosen = max(0, min(len(self.library["seasons"]) - 1, self.season + step))
                if chosen != self.season:
                    self.season, self.episode = chosen, 0
                    if self.asked_season is None:
                        self._load_season()
            elif name in ("right", "confirm") and self._episodes():
                self.zone = PANEL_EPISODES
            return
        episodes = self._episodes()
        if step:
            self.episode = max(0, min(len(episodes) - 1, self.episode + step))
        elif name == "left":
            self.zone = PANEL_SEASONS
        elif name == "confirm" and self.episode < len(episodes):
            self.zone, self.button = BUTTONS, TOGGLE
            self.subtitles, self.qualities = [], []
            self.asked_choice += 1
            self.until_options = OPTIONS_EVERY
            self.page.navigate(self.service.address(episodes[self.episode]["id"]))

    def view(self):
        playing = self._playing()
        library = self.library
        return {
            **super().view(), **self._controls_view(),
            "library": library["name"] if library and library["seasons"] else "",
            "seasons": library["seasons"] if library else [], "season": self.season, "episodes": self._episodes(), "episode": self.episode,
            "current": playing[1] if playing and playing[0] == self.season else -1, "searching": self.asked_season is not None,
        }


class WindowPlayer(Player):
    def __init__(self, hub, service, item, url):
        super().__init__(hub, service, item, url)
        self.process = None
        self.window_since = None
        self.poll = QTimer(self, interval=POLL)
        self.poll.timeout.connect(self._check)
        self.shown_until = 0.0
        self.window_open = False
        self.handles_back = self.uses_pad = service.extension and extension.installed(service.profile)
        self.keys = EXTENSION_KEYS if self.handles_back else WINDOW_KEYS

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
        if name in self.keys:
            self.hub.output.tap(self.keys[name])
        self.changed.emit()

    def pause(self):
        return

    def view(self):
        return {**super().view(), "shown": self.is_ready and not self.handles_back and time.monotonic() < self.shown_until}

    def stop(self):
        self.stopped = True
        self.poll.stop()
        browser.stop_process(self.process)
