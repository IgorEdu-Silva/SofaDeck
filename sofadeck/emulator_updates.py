import threading
import time
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from . import emulator_sources, own_checks, releases, replacing, update_record
from .preferences import UPDATE_USES
from .releases import Cancelled, UpdateError
from .scanner import emulator_key

ASK, ALONE, NEVER = UPDATE_USES
CURRENT, FRESH, WORKING, WAITING, READY = "atual", "nova", "baixando", "esperando", "pronto"
KEPT_FOR = 6 * 3600
PARALLEL = 4
PACKING_DELAY = 24 * 3600
CLOSED_CHECK = 4000
INSTALL_LIMIT = 60


def known_key(app):
    key = emulator_key(app.id, app.command)
    return key if key in emulator_sources.SOURCES else None


def identity(target):
    details = target.stat()
    return {"arquivo": str(target), "tamanho": details.st_size, "mudou": details.st_mtime}


def recorded(key, target):
    saved = update_record.entry(key).get("instalado")
    return saved if isinstance(saved, dict) and identity(target).items() <= saved.items() else {}


def short_name(app):
    return app.name.partition(" (")[0]


def label(version, when):
    return version or f"versão de {releases.date_text(when)}"


def compare(key, target, release, asset):
    offered = releases.version_in(asset["name"]) or releases.version_in(release["tag"])
    published = releases.moment(asset["date"])
    known = recorded(key, target)
    if not known and not emulator_sources.packed(asset) and target.stat().st_size == asset["size"] \
            and releases.file_digest(target) == asset["digest"]:
        known = {**identity(target), "codigo": asset["digest"], "versao": offered, "data": published}
        update_record.remember(key, instalado=known)
    version = known.get("versao") or releases.version_in(target.name)
    changed = known.get("data") or target.stat().st_mtime
    if known.get("codigo") == asset["digest"]:
        fresh = False
    elif version and offered:
        fresh = releases.newer(offered, version)
    else:
        fresh = changed + (PACKING_DELAY if emulator_sources.packed(asset) and not known else 0) < published
    return {
        "state": FRESH if fresh else CURRENT, "have": label(version, changed), "new": label(offered, published),
        "size": releases.megabytes(asset["size"]), "percent": 0, "done": 0, "reason": "",
    }


class EmulatorUpdates(QObject):
    changed = Signal()
    listChanged = Signal()
    asked = Signal(str, str)
    checked = Signal(str, dict, dict)
    checkEnded = Signal(bool)
    advanced = Signal(str, int, int)
    ended = Signal(str, str, bool)

    def __init__(self, core):
        super().__init__(core)
        self.core = core
        self.found = {}
        self.listed = []
        self.assets = {}
        self.jobs = {}
        self.targets = {}
        self.resume = None
        self.checking = False
        self.failed = []
        self.checked.connect(self._checked)
        self.advanced.connect(self._advanced)
        self.ended.connect(self._ended)
        self.checkEnded.connect(self._check_ended)
        self.closed_check = QTimer(self, interval=CLOSED_CHECK)
        self.closed_check.timeout.connect(self._install_waiting)

    @property
    def use(self):
        return self.core.catalog.preferences.emulator_updates

    @Property("QVariantMap", notify=changed)
    def states(self):
        return self.found

    @Property("QVariantList", notify=listChanged)
    def emulators(self):
        return self.listed

    def _list(self):
        listed = [
            {"id": app.id, "name": short_name(app), "icon": app.icon} for app in self.core.catalog.emulators() if app.id in self.found
        ]
        if listed != self.listed:
            self.listed = listed
            self.listChanged.emit()

    @Property(str, notify=changed)
    def failure(self):
        return self.failed[0] if self.failed else ""

    def _managed(self):
        managed = []
        for app in self.core.catalog.emulators():
            key = known_key(app)
            target = emulator_sources.target_of(key, app) if key else None
            if target:
                managed.append((app.id, key, target))
        return managed

    def check(self, only="", forced=False):
        if self.checking or self.use == NEVER:
            return False
        work = [entry for entry in self._managed() if only in ("", entry[0]) and entry[0] not in self.jobs]
        self.targets.update({app_id: target for app_id, _, target in work})
        for app_id in [] if only else self.found.keys() - {entry[0] for entry in work} - self.jobs.keys():
            del self.found[app_id]
        self._list()
        if not work:
            self.changed.emit()
            return False
        self.checking = True

        def look(entry):
            app_id, key, target = entry
            repository = emulator_sources.SOURCES[key][0]
            saved = update_record.entry(key)
            try:
                release = saved.get("publicada")
                if forced or not release or not 0 <= time.time() - saved.get("verificado", 0) < KEPT_FOR:
                    release = releases.latest(repository, "")
                    asset = emulator_sources.asset_of(key, target, release)
                    release = {"tag": release["tag"], "assets": [asset] if asset else []}
                    update_record.remember(key, publicada=release, verificado=time.time())
                asset = emulator_sources.asset_of(key, target, release)
                if asset:
                    self.checked.emit(app_id, compare(key, target, release, asset), {**asset, "tag": release["tag"]})
            except (UpdateError, OSError, KeyError, TypeError, ValueError):
                return False
            return True

        def look_all():
            with ThreadPoolExecutor(PARALLEL) as pool:
                answers = list(pool.map(look, work))
            self.checkEnded.emit(all(answers))

        threading.Thread(target=look_all, daemon=True).start()
        return True

    def _check_ended(self, _complete):
        self.checking = False
        self.changed.emit()

    def _checked(self, app_id, state, asset):
        if app_id in self.jobs or app_id not in self.core.catalog.apps:
            return
        ready = self.found.get(app_id, {}).get("state") == READY and state["state"] == CURRENT
        self.assets[app_id] = asset
        self.found[app_id] = {**state, "state": READY if ready else state["state"], "skipped": self._skipped(app_id)}
        self._list()
        self.changed.emit()
        if self.offered(app_id) and self.use == ALONE:
            self.start(app_id)

    def _skipped(self, app_id):
        key = known_key(self.core.catalog.apps[app_id])
        return update_record.entry(key).get("pulada") == self.assets[app_id]["digest"]

    @Slot(str, result=bool)
    def offered(self, app_id):
        state = self.found.get(app_id, {})
        return state.get("state") == FRESH and self.use != NEVER and not state["skipped"]

    @Slot(str)
    def skip(self, app_id):
        update_record.remember(known_key(self.core.catalog.apps[app_id]), pulada=self.assets[app_id]["digest"])
        self.found[app_id] = {**self.found[app_id], "skipped": True}
        self.changed.emit()

    def holds(self, app, resume):
        self.failed = [app_id for app_id in self.failed if app_id != app.id]
        state = self.found.get(app.id, {}).get("state")
        if state in (WORKING, WAITING):
            kind = "ocupado"
        elif self.offered(app.id):
            kind = "emulador"
        else:
            if state == READY:
                self.found[app.id] = {**self.found[app.id], "state": CURRENT}
                self.changed.emit()
            return False
        self.resume = resume
        self.asked.emit(app.id, kind)
        return True

    @Slot()
    def openAnyway(self):
        resume, self.resume = self.resume, None
        if resume:
            resume()

    @Slot(str)
    def cancelAndOpen(self, app_id):
        self.cancel(app_id)
        self.openAnyway()

    @Slot(str)
    def cancel(self, app_id):
        job = self.jobs.get(app_id)
        if job:
            job["cancelled"].set()
            if self.found[app_id]["state"] == WAITING and job["installing"] is None:
                self._install(app_id)

    @Slot(str)
    def look(self, app_id):
        app = self.core.catalog.apps.get(app_id)
        if self.check(app_id, forced=True) and app:
            self.core.toast.emit(app.icon, "Procurando uma versão nova", app.name)

    @Slot(str)
    def start(self, app_id):
        app = self.core.catalog.apps.get(app_id)
        asset, target = self.assets.get(app_id), self.targets.get(app_id)
        if not app or not asset or not target or app_id in self.jobs:
            return
        self.failed = [failed for failed in self.failed if failed != app_id]
        key = known_key(app)
        downloaded = replacing.partial(target)
        cancelled = threading.Event()
        self.jobs[app_id] = {"cancelled": cancelled, "installing": None, "downloaded": downloaded, "key": key}
        self.found[app_id] = {**self.found[app_id], "state": WORKING, "percent": 0, "done": 0, "reason": ""}
        self.changed.emit()
        self.core.toast.emit(app.icon, f"Atualizando o {short_name(app)} em segundo plano", "Pode continuar usando o SofaDeck")
        seen = [-1]

        def advanced(done, total):
            percent = done * 100 // total
            if percent != seen[0]:
                seen[0] = percent
                self.advanced.emit(app_id, percent, done)

        def work():
            try:
                releases.download(emulator_sources.SOURCES[key][0], asset, downloaded, advanced, cancelled)
            except Cancelled:
                self.ended.emit(app_id, "", False)
            except UpdateError as error:
                self.ended.emit(app_id, str(error), False)
            except OSError:
                self.ended.emit(app_id, "Não consegui gravar na pasta do emulador", False)
            else:
                self.ended.emit(app_id, "", True)

        threading.Thread(target=work, daemon=True).start()

    def _advanced(self, app_id, percent, done):
        if app_id in self.jobs:
            self.found[app_id] = {**self.found[app_id], "percent": percent, "done": releases.megabytes(done)}
            self.changed.emit()

    def _ended(self, app_id, reason, complete):
        job = self.jobs.get(app_id)
        if not job:
            return
        if complete and job["installing"] is None:
            self.found[app_id] = {**self.found[app_id], "state": WAITING, "percent": 100}
            self.changed.emit()
            self._install(app_id)
            return
        del self.jobs[app_id]
        app = self.core.catalog.apps.get(app_id)
        if complete:
            self.found[app_id] = {**self.found[app_id], "state": READY, "have": self.found[app_id]["new"]}
            if app:
                self.core.toast.emit(app.icon, f"{short_name(app)} atualizado para a {self.found[app_id]['new']}", "Pronto, você já pode abrir o emulador")
        else:
            self.found[app_id] = {**self.found[app_id], "state": FRESH, "reason": reason}
            if reason and app:
                self.failed.append(app_id)
                if self.core.view != "menu":
                    self.core.warn(f"Não foi possível atualizar o {short_name(app)}", reason)
        self.changed.emit()

    def _install_waiting(self):
        self.closed_check.stop()
        for app_id, job in list(self.jobs.items()):
            if self.found[app_id]["state"] == WAITING and job["installing"] is None:
                self._install(app_id)

    def _install(self, app_id):
        job, target, asset = self.jobs[app_id], self.targets[app_id], self.assets[app_id]
        if job["cancelled"].is_set():
            job["downloaded"].unlink(missing_ok=True)
            job["installing"] = False
            self._ended(app_id, "", False)
            return
        if emulator_sources.is_running(target):
            self.closed_check.start()
            return

        def work():
            try:
                emulator_sources.install(job["downloaded"], target)
                update_record.remember(job["key"], instalado={
                    **identity(target), "codigo": asset["digest"], "data": releases.moment(asset["date"]),
                    "versao": releases.version_in(asset["name"]) or releases.version_in(asset["tag"]),
                })
            except (UpdateError, OSError) as error:
                self.ended.emit(app_id, str(error) if isinstance(error, UpdateError) else replacing.IN_USE, False)
            else:
                self.ended.emit(app_id, "", True)

        job["installing"] = threading.Thread(target=work)
        job["installing"].start()

    @Slot(str)
    def forgetFailure(self, app_id):
        self.failed = [failed for failed in self.failed if failed != app_id]
        self.changed.emit()

    def quiet(self, app):
        key = known_key(app)
        if self.use == NEVER or not key or not emulator_sources.target_of(key, app):
            return
        try:
            own_checks.turn_off(key)
        except OSError:
            pass

    def use_changed(self):
        if self.use == NEVER:
            for app_id in list(self.jobs):
                self.cancel(app_id)
            self.found = {app_id: state for app_id, state in self.found.items() if app_id in self.jobs}
            self._list()
            try:
                own_checks.restore()
            except OSError:
                pass
            self.changed.emit()
            return
        self.check()

    def close(self):
        for job in self.jobs.values():
            job["cancelled"].set()
            if job["installing"]:
                job["installing"].join(INSTALL_LIMIT)
