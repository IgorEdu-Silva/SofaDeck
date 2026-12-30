import json
import time

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from . import SERVICES, browser, extension, helper
from .blocker import Blocker
from .player import ControlledPlayer, WindowPlayer
from .shelf import Shelf
from .sign_in import ACCEPTED, SignIn, accept_cookies

EMPTY = {"rows": [], "state": "", "message": "", "more": ""}
TEND_WAIT = 1500
SHOWN = ("pronto", "vazio")
LOADING = {**EMPTY, "state": "carregando"}
BLOCKER_PAGE = "https://chromewebstore.google.com/detail/ublock-origin-lite/ddkjiahejlhfcafbddmgiahcphecmpfh"
RESPONSE_LIMIT = 40000
OPEN_ATTEMPTS = 30
OPEN_RETRY = 300
INSTALL_CHECK = 700
ACCEPT_CHECK = 500
ACCEPT_ATTEMPTS = 14
FIELD_ATTEMPTS = 8


class StreamingHub(QObject):
    changed = Signal()
    playRequested = Signal(dict)
    signInStarted = Signal(str)
    signInEnded = Signal()
    playerReady = Signal()
    playerChanged = Signal()
    playerClosed = Signal()
    playerFailed = Signal(str)
    blockerFailed = Signal()
    extensionInstalled = Signal()

    def __init__(self, output, parent=None):
        super().__init__(parent)
        self.output = output
        self.service = None
        self.services = {}
        self.section_index = 0
        self.content = EMPTY
        self.stack = []
        self.title = ""
        self.shelves = {}
        self.places = {}
        self.titles = {}
        self.tended = set()
        self.awake = False
        self.arriving = False
        self.wanted_season = None
        self.number = 0
        self.fetching = False
        self.page = None
        self.waiting = []
        self.player = None
        self.sign_in_process = None
        self.sign_in = None
        self.saving_since = None
        self.entered = False
        self.texts = 0
        self.installing = False
        self.install_page = None
        self.extension_offered = set()
        self.browser = browser.ControlledBrowser(self)
        self.browser.stopped.connect(self._browser_stopped)
        self.browser.targetClosed.connect(self._install_closed)
        self.blocker = Blocker(self)
        self.blocker.failed.connect(self.blockerFailed)
        self.sign_in_check = QTimer(self, interval=500)
        self.sign_in_check.timeout.connect(self._check_sign_in)
        self.install_check = QTimer(self, interval=INSTALL_CHECK)
        self.install_check.timeout.connect(self._check_install)
        self.response_limit = QTimer(self, interval=RESPONSE_LIMIT, singleShot=True)
        self.response_limit.timeout.connect(self._took_too_long)
        self.tend_wait = QTimer(self, interval=TEND_WAIT, singleShot=True)
        self.tend_wait.timeout.connect(self._tend)

    def open_service(self, service_id):
        if not self.service or self.service.id != service_id:
            self.close()
            self.service = self.services.setdefault(service_id, SERVICES[service_id](self))
            self.section_index = self.places.get(service_id, 0)
        self.tended.clear()
        self._keep_awake(True)
        if self.content["state"] not in ("pronto", "carregando"):
            self.show(self.section_index)
        self.tend_wait.start()

    @property
    def shelf(self):
        if self.service.id not in self.shelves:
            self.shelves[self.service.id] = Shelf(self.service.id, self.service.fresh_for)
        return self.shelves[self.service.id]

    def _key(self):
        return self.service.sections[self.section_index]["key"]

    def _root(self):
        return self.stack[0] if self.stack else (self.title, self.content)

    def _may_tend(self):
        content = self.content
        return (
            self.awake and self.service and self.service.television and content["state"] in SHOWN and not self.title and not self.stack
            and not content.get("people") and not content.get("searching") and not self.player and not self.signing_in
            and bool(self._executable()))

    def _tend(self):
        if not self._may_tend():
            return
        current = self._key()
        others = [section["key"] for section in self.service.sections if section["key"] != current] if self.service.preloads else []
        keys = [current, *others]
        key = next((key for key in keys if key not in self.tended and not self.shelf.is_fresh(key)), None)
        if not key:
            return
        self.tended.add(key)
        number = self.number

        def reply(content):
            if number != self.number or not self._may_tend():
                self.tended.discard(key)
                return
            changed = content["state"] in SHOWN and content != self.shelf.content(key)
            self.shelf.keep(key, content)
            if key == self._key() and (changed or content["state"] == "entrar"):
                self._set(content)
            self.tend_wait.start()

        self.service.load(key, reply)

    def _keep_awake(self, awake):
        self.awake = awake
        if self.page and self.service and self.service.television:
            self.page.call("Page.setWebLifecycleState", state="active" if awake else "frozen")

    def leave(self):
        if not self.service or not self.service.television or self._root()[1]["state"] != "pronto":
            self.close()
            return
        self.stop_player()
        self._end_sign_in()
        self.number += 1
        self.title, self.content = self._root()
        self.stack = []
        self.tend_wait.stop()
        self._keep_awake(False)
        self.changed.emit()

    def close(self):
        if self.service:
            self.places[self.service.id] = self.section_index
        self.awake = False
        self.tend_wait.stop()
        self.stop_player()
        self._end_sign_in()
        self.number += 1
        self.response_limit.stop()
        self.browser.stop()
        self.page = None
        self.waiting = []
        self.service = None
        self.content = EMPTY
        self.stack = []
        self.title = ""
        self.changed.emit()

    def _browser_stopped(self):
        self.page = None
        self.waiting = []
        if self.installing:
            self.finish_sign_in()
        if isinstance(self.player, ControlledPlayer):
            self._player_closed()
        if self.content["state"] == "carregando":
            self._set({**EMPTY, "state": "erro", "message": "O navegador fechou. Tente atualizar o catálogo."})

    def _executable(self):
        return self.service.executable()

    def _browser_options(self):
        return browser.SOFTWARE_VIDEO if self.service.software_video else ()

    def _start_browser(self):
        if not self.browser.running:
            self.browser.start(self._executable(), self.service.profile, extra=self._browser_options())

    def current(self, callback):
        if self.page:
            callback(self.page)
            return
        self.waiting.append(callback)
        if len(self.waiting) == 1:
            self._start_browser()
            self._open_hidden()

    def _open_hidden(self):
        self.browser.open_page(
            helper.PAGE, self._add_blocker, newWindow=True, windowState="minimized")

    def _add_blocker(self, _):
        process = self.browser.process

        def proceed():
            if self.browser.running and self.browser.process is process:
                self._try_hidden(OPEN_ATTEMPTS)

        def add(folder):
            if folder and self.browser.process is process:
                self.browser.add_extension(folder, proceed)
            else:
                proceed()

        self.blocker.prepare(add)

    def _try_hidden(self, attempts):
        def opened(page):
            if not page and attempts > 1:
                QTimer.singleShot(OPEN_RETRY, lambda: self._try_hidden(attempts - 1))
                return
            self.page = page
            if page:
                accept_cookies(page)
            waiting, self.waiting = self.waiting, []
            if page:
                for callback in waiting:
                    callback(page)
            else:
                self._set({**EMPTY, "state": "erro", "message": "O navegador não abriu o catálogo."})

        self.browser.open_page("about:blank", opened, hidden=True)

    def visit(self, url, callback):
        self.current(lambda page: page.call("Page.navigate", lambda _: callback(page), url=url))

    def _set(self, content):
        self.response_limit.stop()
        self.content = content
        self.tend_wait.start()
        self.changed.emit()

    def _took_too_long(self):
        self.number += 1
        self.fetching = False
        self._set({**EMPTY, "state": "erro", "message": f"{self.service.name} demorou demais para responder."})

    def _ask(self, action, *arguments, key=None):
        if not self._executable():
            self._set({**EMPTY, "state": "erro", "message": self.service.missing})
            return
        self.number += 1
        number = self.number
        self.fetching = False
        self._set(LOADING)
        self.response_limit.start()

        def reply(content):
            if number == self.number:
                if key:
                    self.shelf.keep(key, content)
                self._set(content)

        action(*arguments, reply)

    @Slot(int)
    def show(self, position):
        self.section_index = position
        self.stack = []
        self.title = ""
        if self._ask_sign_in():
            return
        found = self.shelf.content(self._key())
        if not found:
            self._load()
            return
        self.number += 1
        self.fetching = False
        self.tended.discard(self._key())
        self._set(found)

    def _ask_sign_in(self):
        if not self._executable() or not self.service.needs_sign_in:
            return False
        self.number += 1
        self.fetching = False
        self._set({**EMPTY, "state": "entrar", "message": self.service.signed_out})
        return True

    def _load(self):
        self._ask(self.service.load, self._key(), key=self._key())

    @Slot()
    def reload(self):
        if self.service:
            self.stack = []
            self.title = ""
            self._load()

    def search(self, text):
        if self.service:
            self.stack = []
            self.title = f"Resultados para “{text}”"
            self._ask(self.service.search, text)

    @Slot()
    def more(self):
        token = self.content["more"]
        if self.fetching or not token or self.stack:
            return
        self.fetching = True
        number = self.number

        def reply(content):
            if number != self.number:
                return
            self.fetching = False
            if content and content["state"] == "pronto":
                self._set({**content, "rows": self.content["rows"] + content["rows"]})
            else:
                self._set({**self.content, "more": ""})

        self.service.more(token, reply)

    @Slot(int, int)
    def activate(self, row, position):
        try:
            item = self.content["rows"][row]["items"][position]
        except IndexError:
            return
        if item.get("profile"):
            self._forget()
            self._ask(self.service.open, item)
            return
        if item.get("direct"):
            self.play(item, self.service.address(item["id"]))
            return
        if self.service.has_details:
            self._open_details(item)
            return

        self.number += 1
        number = self.number
        self.fetching = False

        def reply(content):
            if number != self.number:
                return
            self.number += 1
            self.stack.append((self.title, self.content))
            self.title = content["title"]
            self._set(content)

        self.service.open(item, reply)

    def _open_details(self, item):
        self.number += 1
        number = self.number
        self.fetching = False
        self.stack.append((self.title, self.content))
        self.title = item["title"]
        details = {
            "id": item["id"], "name": item["title"], "detail": item["detail"], "text": item.get("text", ""), "picture": item["picture"],
            "seasons": [], "season": 0, "episodes": {}, "loading": True, "progress": item.get("progress", 0),
        }
        place = (self.service.id, item["id"])
        details = self.titles.get(place, details)
        self.arriving = True
        self.wanted_season = None
        self._set({**EMPTY, "state": "pronto", "details": details})

        def reply(found):
            if number != self.number:
                return
            self.arriving = False
            before = self.content["details"]
            if found:
                filled = {name: value for name, value in found.items() if value or name not in before}
                wanted = self.wanted_season
                season = before["season"] if before["episodes"] or wanted is not None else found["season"]
                episodes = {**before["episodes"], found["season"]: found["episodes"]}
                self.titles[place] = {**before, **filled, "season": found["season"], "episodes": dict(episodes), "loading": False}
                self._set({**self.content, "details": {**before, **filled, "season": season, "episodes": episodes, "loading": season not in episodes}})
                if season not in episodes:
                    self._read_season(season)
            else:
                self._set({**self.content, "details": {**before, "loading": False}})

        self.service.details(item, reply)

    @Slot(int)
    def chooseSeason(self, position):
        details = self.content.get("details")
        if not details or details["loading"] or position == details["season"]:
            return
        known = position in details["episodes"]
        self._set({**self.content, "details": {**details, "season": position, "loading": not known}})
        if known:
            return
        if self.arriving:
            self.wanted_season = position
        else:
            self._read_season(position)

    def _read_season(self, position):
        details = self.content["details"]
        self.number += 1
        number = self.number

        def reply(episodes):
            if number == self.number:
                self._set({**self.content, "details": {
                    **details, "season": position, "loading": False, "episodes": {**details["episodes"], position: episodes or []}}})

        self.service.season(position, reply)

    @Slot(int)
    def playEpisode(self, position):
        details = self.content.get("details")
        if not details:
            return
        episodes = details["episodes"].get(details["season"], [])
        episode = episodes[position] if 0 <= position < len(episodes) else None
        item = {
            "id": episode["id"] if episode else details.get("watch") or details["id"], "title": details["name"], "picture": details["picture"],
            "detail": f"{details['seasons'][details['season']]} · {episode['title']}" if episode else details["detail"], "library": details,
        }
        self.play(item, self.service.address(item["id"]))

    @Slot()
    def openSearch(self):
        if self._ask_sign_in():
            return
        self.number += 1
        self.fetching = False
        if self.content["state"] in ("pronto", "vazio") and not self.content.get("searching"):
            self.stack.append((self.title, self.content))
        self.title = "Buscar"
        self._set({**EMPTY, "state": "pronto", "searching": True})

    @Slot(str)
    def find(self, text):
        self.number += 1
        number = self.number
        if not text.strip():
            self._set({**EMPTY, "state": "pronto", "searching": True})
            return
        self._set({**self.content, "message": "Procurando…"})

        def reply(content):
            if number == self.number:
                self._set({**content, "state": "pronto", "searching": True})

        self.service.search(text.strip(), reply)

    @Slot()
    def changeProfile(self):
        if self.service and self.service.has_profiles:
            self._forget()
            self.stack = []
            self.title = ""
            self._ask(self.service.profiles)

    def _forget(self):
        self.shelf.clear()
        self.titles = {place: details for place, details in self.titles.items() if place[0] != self.service.id}

    @Slot(result=bool)
    def back(self):
        self.number += 1
        self.fetching = False
        if self.stack:
            self.title, content = self.stack.pop()
            self._set(content)
            return True
        if self.title:
            self.reload()
            return True
        return False

    def play(self, item, url):
        self.stop_player()
        kind = self.service.player or (ControlledPlayer if self.service.controlled else WindowPlayer)
        self.player = kind(self, self.service, item, url)
        self.player.ready.connect(self.playerReady)
        self.player.changed.connect(self.playerChanged)
        self.player.closed.connect(self._player_closed)
        self.player.failed.connect(self.playerFailed)
        self.playRequested.emit(item)
        self.player.start()

    def _player_closed(self):
        player, self.player = self.player, None
        if player:
            player.stop()
            player.deleteLater()
            self.playerClosed.emit()

    def stop_player(self):
        self._player_closed()

    @Slot()
    def installBlocker(self):
        self._open_site(BLOCKER_PAGE, "Instalar o bloqueador de anúncios")

    @Slot()
    def signIn(self):
        def proceed(field=""):
            self.texts = 0
            self._open_site(self.service.sign_in_url + (f"#{field}" if field else ""), f"Entrar em {self.service.name}", True)

        if self.service.needs_sign_in:
            self.service.remember_sign_in(False)
        if self.service.asks_cookies and self._executable():
            self._accept_first(proceed)
        else:
            proceed()

    def _accept_first(self, proceed):
        self.number += 1
        number = self.number
        self.response_limit.stop()
        self._set({**LOADING, "message": "Abrindo a página de login…"})

        def look(page, attempts):
            def answered(accepted):
                if number != self.number:
                    return
                if accepted or attempts <= 1:
                    self._find_field(page, number, proceed)
                else:
                    QTimer.singleShot(ACCEPT_CHECK, lambda: look(page, attempts - 1))

            page.evaluate(ACCEPTED, answered)

        def ready(page):
            if number == self.number:
                page.call("Page.navigate", lambda _: look(page, ACCEPT_ATTEMPTS), url=self.service.sign_in_url)

        self.current(ready)

    def _find_field(self, page, number, proceed, attempts=FIELD_ATTEMPTS):
        if not self.service.email_field:
            proceed()
            return

        def found(field):
            if number != self.number:
                return
            if field or attempts <= 1:
                proceed(field or "")
            else:
                QTimer.singleShot(ACCEPT_CHECK, lambda: self._find_field(page, number, proceed, attempts - 1))

        page.evaluate(f"document.querySelector({json.dumps(self.service.email_field)})?.id ?? ''", found)

    def text_inserted(self):
        if self.sign_in:
            self.texts += 1
            self.changed.emit()

    def _finish_apart(self):
        self.number += 1
        number = self.number
        self._set(LOADING)

        def look(page, attempts):
            def answered(inside):
                if number != self.number:
                    return
                if inside or attempts <= 1:
                    self.reload()
                else:
                    QTimer.singleShot(ACCEPT_CHECK, lambda: look(page, attempts - 1))

            page.evaluate(f"({self.service.script()}).signedIn()", answered)

        self.visit(self.service.sign_in_url, lambda page: look(page, ACCEPT_ATTEMPTS))

    def _open_site(self, url, title, guided=False):
        executable = self._executable()
        if not executable:
            self._set({**EMPTY, "state": "erro", "message": self.service.missing})
            return
        self.number += 1
        self.response_limit.stop()
        self.browser.stop()
        self.page = None
        self.waiting = []
        self.sign_in_process = browser.open_window(executable, self.service.profile, url, self._browser_options())
        self.sign_in = SignIn(self.service) if guided else None
        self.sign_in_check.start()
        self.changed.emit()
        self.signInStarted.emit(title)

    @property
    def signing_in(self):
        return self.installing or self.sign_in_process is not None and self.saving_since is None

    def _check_sign_in(self):
        if self.sign_in_process and self.sign_in_process.poll() is not None:
            self._sign_in_over()
        elif self.saving_since is not None:
            if self.sign_in.may_close(time.monotonic() - self.saving_since):
                self._sign_in_over()
        elif self.sign_in and self.sign_in.done:
            self.entered = True
            self.finish_sign_in()

    def offer_extension(self):
        service = self.service
        executable = self._executable() if service.extension else None
        if not executable or service.id in self.extension_offered:
            return
        self.extension_offered.add(service.id)
        installed = extension.installed(service.profile)
        try:
            folder = extension.prepare()
        except OSError:
            return
        if installed:
            return
        self.number += 1
        self.response_limit.stop()
        self.browser.stop()
        self.installing = True
        self.browser.start(executable, service.profile, folder)
        self.browser.open_page(extension.PAGE, self._install_opened, newWindow=True, windowState="maximized")
        self.signInStarted.emit(f"Instalar a extensão para {service.name}")

    def _install_opened(self, page):
        if not self.installing:
            return
        if not page:
            self.finish_sign_in()
            return
        self.install_page = page
        self.install_check.start()

    def _install_closed(self, target):
        if self.install_page and target == self.install_page.target:
            self.finish_sign_in()

    def _check_install(self):
        self.install_page.evaluate(extension.guide(), self._install_checked)

    def _install_checked(self, paths):
        if self.installing and any(map(extension.is_ours, paths or ())):
            self.finish_sign_in()
            self.extensionInstalled.emit()

    def _end_sign_in(self):
        self.install_check.stop()
        self.install_page = None
        self.sign_in = None
        self.saving_since = None
        self.entered = False
        if self.installing:
            self.installing = False
            self.browser.stop()
        self.sign_in_check.stop()
        process, self.sign_in_process = self.sign_in_process, None
        browser.stop_process(process)

    def finish_sign_in(self):
        if not self.signing_in:
            return
        if not self.sign_in:
            self._sign_in_over()
            return
        self.saving_since = time.monotonic()
        self.number += 1
        self._set({**LOADING, "message": "Salvando o login…" if self.entered else "Fechando a página de login…", "busy": True})
        self.signInEnded.emit()

    def _sign_in_over(self):
        announced, entered = self.saving_since is not None, self.entered
        guided = self.sign_in
        self._end_sign_in()
        if not announced:
            self.signInEnded.emit()
        if self.service:
            self._forget()
            if guided and (entered or guided.went_inside):
                self.service.remember_sign_in(True)
            elif guided and self._ask_sign_in():
                return
            if entered and self.service.finishes_apart:
                self._finish_apart()
                return
        self.reload()

    def _details_view(self):
        details = self.content.get("details")
        return {**details, "episodes": details["episodes"].get(details["season"], [])} if details else None

    @Property("QVariantMap", notify=changed)
    def view(self):
        service = self.service
        return {
            **self.content, "service": service.name if service else "", "icon": service.icon if service else "",
            "sections": [section["name"] for section in service.sections] if service else [],
            "television": bool(service) and service.television, "tint": service.tint if service else "", "profiles": bool(service) and service.has_profiles,
            "details": self._details_view(), "searching": self.content.get("searching", False), "people": self.content.get("people", False),
            "avatar": self.content.get("avatar", ""),
            "ownBlocker": bool(service) and not service.controlled, "section": self.section_index, "title": self.title, "deep": bool(self.stack),
            "account": bool(service and service.sign_in_url), "local": bool(service) and service.local,
        }

    @Property("QVariantMap", notify=changed)
    def guide(self):
        if not self.sign_in or not self.signing_in:
            return {}
        following, entering = self.service.sign_in_buttons
        return {
            "service": self.service.name, "tint": self.service.tint, "next": following, "enter": entering,
            "profiles": self.service.chooses_profile, "step": min(self.texts, 2),
        }

    @Property("QVariantMap", notify=playerChanged)
    def playing(self):
        return self.player.view() if self.player else {}
