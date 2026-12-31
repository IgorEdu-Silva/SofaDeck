import threading
import time
from datetime import date, datetime

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from . import installation, releases, update_record
from .bugs import REPOSITORY
from .emulator_updates import ALONE, NEVER
from .paths import PACKAGE
from .releases import Cancelled, UpdateError

NAME = "sofadeck"
ICON = str(PACKAGE / "sofadeck.svg")
OFFER, WORKING, FAILED, MODIFIED, INSTALLING = "nova", "baixando", "falha", "modificado", "instalando"
INSTALL_LIMIT = 180000
UNFINISHED = "O instalador não terminou"


class LauncherUpdate(QObject):
    changed = Signal()
    newsReady = Signal(list)
    checked = Signal(str, dict, bool)
    advanced = Signal(int, int)
    ended = Signal(str, bool)
    installed = Signal(str, bool)

    def __init__(self, core):
        super().__init__(core)
        self.core = core
        self.version = installation.version()
        self.release = {}
        self.phase = ""
        self.reason = ""
        self.percent = 0
        self.done = 0
        self.busy = False
        self.postponed = ""
        self.cancelled = threading.Event()
        self.checked.connect(self._checked)
        self.advanced.connect(self._advanced)
        self.ended.connect(self._ended)
        self.installed.connect(self._installed)

    @property
    def use(self):
        return self.core.catalog.preferences.launcher_updates

    @Property("QVariantMap", notify=changed)
    def view(self):
        when = update_record.entry(NAME).get("verificado")
        return {
            "phase": self.phase, "version": self.version, "new": self._offered(), "percent": self.percent, "done": self.done,
            "size": installation.size(self.release) if self.release else 0, "reason": self.reason,
            "news": [entry["title"] for entry in releases.news(self.release.get("notes", ""))][:3],
            "checked": self._moment_text(when) if when else "",
        }

    @staticmethod
    def _moment_text(when):
        moment = datetime.fromtimestamp(when)
        return f"{'hoje' if moment.date() == date.today() else moment.strftime('%d/%m/%Y')}, {moment.strftime('%H:%M')}"

    def _offered(self):
        return releases.version_in(self.release.get("tag", ""))

    def greet(self):
        waiting = update_record.entry(NAME).get("instalando")
        if not waiting:
            return False
        update_record.remember(NAME, instalando="")
        if waiting != self.version:
            return False
        self.core.toast.emit(ICON, f"SofaDeck atualizado para a {self.version}", "Suas configurações foram mantidas")
        return True

    def check(self, forced=False):
        if self.busy or self.phase or not self.version or (not forced and self.use == NEVER):
            return False
        self.busy = True

        def look():
            try:
                release = releases.latest(REPOSITORY)
                update_record.remember(NAME, verificado=time.time())
                self.checked.emit("", release, forced)
            except UpdateError as error:
                self.checked.emit(str(error), {}, forced)

        threading.Thread(target=look, daemon=True).start()
        return True

    @Slot()
    def look(self):
        if not self.version:
            self.core.toast.emit(ICON, "Esta cópia não tem versão publicada", "Procurar atualização")
        elif self.check(forced=True):
            self.core.toast.emit(ICON, "Procurando uma versão nova", "SofaDeck")

    def _checked(self, problem, release, forced):
        self.busy = False
        fresh = not problem and installation.available(release) and releases.newer(releases.version_in(release["tag"]), self.version)
        if fresh:
            self.release = release
            if forced or release["tag"] not in (update_record.entry(NAME).get("pulada"), self.postponed):
                if self.use == ALONE and not forced:
                    if not installation.modified():
                        self.start()
                else:
                    self.phase = OFFER
        elif forced and problem:
            self.core.warn("Não foi possível procurar", problem)
        elif forced:
            self.core.toast.emit(ICON, "Você já tem a versão mais nova", f"SofaDeck {self.version}")
        self.changed.emit()

    @Slot()
    def later(self):
        self.phase = ""
        self.postponed = self.release.get("tag", "")
        self.changed.emit()

    @Slot()
    def skip(self):
        update_record.remember(NAME, pulada=self.release["tag"])
        self.later()

    @Slot()
    def start(self):
        if self.phase in (WORKING, INSTALLING):
            return
        if installation.modified():
            self.phase = MODIFIED
            self.changed.emit()
            return
        self.phase, self.percent, self.done, self.reason = WORKING, 0, 0, ""
        self.cancelled = cancelled = threading.Event()
        release = self.release
        seen = [-1]
        self.changed.emit()

        def advanced(percent, done):
            if percent != seen[0]:
                seen[0] = percent
                self.advanced.emit(percent, done)

        def work():
            try:
                installation.fetch(release, advanced, cancelled)
            except Cancelled:
                self.ended.emit("", False)
            except (UpdateError, OSError) as error:
                self.ended.emit(str(error) if isinstance(error, UpdateError) else "Não consegui gravar os arquivos", False)
            else:
                self.ended.emit("", True)

        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def cancel(self):
        self.cancelled.set()

    def _advanced(self, percent, done):
        self.percent, self.done = percent, done
        self.changed.emit()

    def _ended(self, reason, complete):
        if not complete or self.cancelled.is_set():
            self._stop(reason)
            return
        self.phase = INSTALLING
        self.changed.emit()
        update_record.remember(NAME, instalando=self._offered())

        def work():
            try:
                self.installed.emit("", installation.install(self.release))
            except (UpdateError, OSError) as error:
                self.installed.emit(str(error) or "Não consegui trocar os arquivos do SofaDeck", False)

        self.installing = threading.Thread(target=work)
        self.installing.start()

    def _stop(self, reason):
        self.phase, self.reason = FAILED if reason else "", reason
        self.changed.emit()

    def _installed(self, reason, restarts):
        if reason:
            update_record.remember(NAME, instalando="")
            self._stop(reason)
        elif restarts:
            self.core.restart()
        else:
            QTimer.singleShot(INSTALL_LIMIT, lambda: self.phase == INSTALLING and self._stop(UNFINISHED))

    @Slot()
    def showNews(self):
        def look():
            try:
                self.newsReady.emit(releases.news(releases.latest(REPOSITORY, f"v{self.version}")["notes"]))
            except UpdateError:
                self.newsReady.emit([])

        if self.version:
            threading.Thread(target=look, daemon=True).start()

    def close(self):
        self.cancelled.set()
