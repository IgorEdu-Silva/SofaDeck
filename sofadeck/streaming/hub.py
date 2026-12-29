from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from . import SERVICES, browser
from .blocker import Blocker
from .player import ControlledPlayer, WindowPlayer

EMPTY = {"rows": [], "state": "", "message": "", "more": ""}
LOADING = {**EMPTY, "state": "carregando"}
BLOCKER_PAGE = "https://chromewebstore.google.com/detail/ublock-origin-lite/ddkjiahejlhfcafbddmgiahcphecmpfh"
RESPONSE_LIMIT = 40000
OPEN_ATTEMPTS = 30
OPEN_RETRY = 300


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

    def __init__(self, output, parent=None):
        super().__init__(parent)
        self.output = output
        self.service = None
        self.services = {}
        self.section_index = 0
        self.content = EMPTY
        self.stack = []
        self.title = ""
        self.number = 0
        self.fetching = False
        self.page = None
        self.waiting = []
        self.player = None
        self.sign_in_process = None
        self.browser = browser.ControlledBrowser(self)
        self.browser.stopped.connect(self._browser_stopped)
        self.blocker = Blocker(self)
        self.blocker.failed.connect(self.blockerFailed)
        self.sign_in_check = QTimer(self, interval=500)
        self.sign_in_check.timeout.connect(self._check_sign_in)
        self.response_limit = QTimer(self, interval=RESPONSE_LIMIT, singleShot=True)
        self.response_limit.timeout.connect(self._took_too_long)

    def open_service(self, service_id):
        if not self.service or self.service.id != service_id:
            self.close()
            self.service = self.services.setdefault(service_id, SERVICES[service_id](self))
            self.section_index = 0
        if self.content["state"] not in ("pronto", "carregando"):
            self.show(self.section_index)

    def close(self):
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
        if isinstance(self.player, ControlledPlayer):
            self._player_closed()
        if self.content["state"] == "carregando":
            self._set({**EMPTY, "state": "erro", "message": "O navegador fechou. Tente atualizar o catálogo."})

    def _executable(self):
        return self.service.executable()

    def _start_browser(self):
        if not self.browser.running:
            self.browser.start(self._executable(), self.service.profile)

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
            "about:blank", self._add_blocker, newWindow=True, windowState="minimized")

    def _add_blocker(self, helper):
        process = self.browser.process

        def proceed():
            if self.browser.running and self.browser.process is process:
                self._try_hidden(helper, OPEN_ATTEMPTS)

        def add(folder):
            if folder and self.browser.process is process:
                self.browser.add_extension(folder, proceed)
            else:
                proceed()

        self.blocker.prepare(add)

    def _try_hidden(self, helper, attempts):
        def opened(page):
            if not page and attempts > 1:
                QTimer.singleShot(OPEN_RETRY, lambda: self._try_hidden(helper, attempts - 1))
                return
            if helper:
                helper.close()
            self.page = page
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
        self.changed.emit()

    def _took_too_long(self):
        self.number += 1
        self.fetching = False
        self._set({**EMPTY, "state": "erro", "message": f"{self.service.name} demorou demais para responder."})

    def _ask(self, action, *arguments):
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
                self._set(content)

        action(*arguments, reply)

    @Slot(int)
    def show(self, position):
        self.section_index = position
        self.stack = []
        self.title = ""
        self._ask(self.service.load, self.service.sections[position]["key"])

    @Slot()
    def reload(self):
        if self.service:
            self.show(self.section_index)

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
            self._ask(self.service.open, item)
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

    @Slot(result=bool)
    def back(self):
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
        self._open_site(self.service.sign_in_url, f"Entrar em {self.service.name}")

    def _open_site(self, url, title):
        executable = self._executable()
        if not executable:
            self._set({**EMPTY, "state": "erro", "message": self.service.missing})
            return
        self.number += 1
        self.response_limit.stop()
        self.browser.stop()
        self.page = None
        self.waiting = []
        self.sign_in_process = browser.open_window(executable, self.service.profile, url)
        self.sign_in_check.start()
        self.signInStarted.emit(title)

    @property
    def signing_in(self):
        return self.sign_in_process is not None

    def _check_sign_in(self):
        if self.sign_in_process and self.sign_in_process.poll() is not None:
            self.finish_sign_in()

    def _end_sign_in(self):
        self.sign_in_check.stop()
        process, self.sign_in_process = self.sign_in_process, None
        browser.stop_process(process)

    def finish_sign_in(self):
        if self.signing_in:
            self._end_sign_in()
            self.signInEnded.emit()
            self.reload()

    @Property("QVariantMap", notify=changed)
    def view(self):
        service = self.service
        return {
            **self.content, "service": service.name if service else "", "icon": service.icon if service else "",
            "sections": [section["name"] for section in service.sections] if service else [],
            "ownBlocker": bool(service) and not service.controlled, "section": self.section_index, "title": self.title, "deep": bool(self.stack),
            "account": bool(service and service.sign_in_url), "local": bool(service) and service.local,
        }

    @Property("QVariantMap", notify=playerChanged)
    def playing(self):
        return self.player.view() if self.player else {}
