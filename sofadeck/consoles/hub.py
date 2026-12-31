import threading
import time
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from .. import covers, scanner, search
from ..scan import subfolders
from . import games
from .azahar import Azahar
from .cemu import Cemu
from .dolphin import Dolphin
from .melonds import Melonds
from .mesen import Mesen
from .mgba import Mgba
from .options import CHOICE, FILE, FOLDER, NUMBER, ORIGINAL, SWITCH, TEXT
from .rmg import Rmg
from .snes9x import Snes9x
from .vita3k import Vita3k
from .xenia import Xenia

CONSOLES = {kind.key: kind for kind in (Dolphin, Mgba, Snes9x, Melonds, Rmg, Azahar, Cemu, Vita3k, Xenia, Mesen)}
COVERED = {"wii": "Wii", "wiiu": "Wii U", "ds": "Nintendo DS", "3ds": "Nintendo 3DS"}
SHELVES = {"dolphin-emu": "wii", "cemu": "wiiu", "melonds": "ds", "azahar": "3ds"}
ALL, TOOLS, SETTINGS = "Todos", "Ferramentas", "Configurações"
FOLDERS = "Pastas"
ADD_FOLDER, OWN_FOLDER, CHOSEN_FOLDER = "adicionar", "pasta_do_emulador", "pasta_escolhida"
ORIGINAL_VALUE = "Interface original"
SAVE_DELAY = 500
KEY_HOLD = 120
KEY_GAP = 160
FOCUS_WAIT = 300
STATE_WAIT = 1500
STATE_AFTER_START = 4000


def console_key(app):
    key = scanner.emulator_key(app.id, app.command) if app else None
    return key if key in CONSOLES and not app.native else None


class Session:
    def __init__(self, console, path, name, system, playing):
        self.console = console
        self.app = console.app
        self.path = path
        self.name = name
        self.system = system
        self.playing = playing
        self.paused = False
        self.from_console = True
        self.process = None
        self.tip = ""
        self.pending_state = None


class ConsoleHub(QObject):
    changed = Signal()
    gamesChanged = Signal()
    settingsChanged = Signal()
    valuesChanged = Signal()
    sessionChanged = Signal()
    found = Signal(int, str, list)
    shelved = Signal(str, str, list)

    def __init__(self, core):
        super().__init__(core)
        self.core = core
        self.app = None
        self.console = None
        self.session = None
        self.sections = []
        self.listed = []
        self.scans = 0
        self.scanning = False
        self.in_settings = False
        self.filter = ""
        self.pending = {}
        self.typing = None
        self.queue = []
        self.covers = covers.Covers(self)
        self.covers.stored.connect(self._covers_stored)
        self.found.connect(self._games_found)
        core.catalog.scanned_games = self.shelf_games
        self.shelves = {}
        self.shelving = False
        self.shelves_waiting = None
        self.shelved.connect(self._shelf_found)
        self.saving = QTimer(self, interval=SAVE_DELAY)
        self.saving.timeout.connect(self.flush)

    def supports(self, app):
        return console_key(app) is not None

    @staticmethod
    def configurable(apps):
        found = {}
        for app in apps:
            key = console_key(app)
            if key:
                found.setdefault(key, {"id": app.id, "name": CONSOLES[key].title, "icon": app.icon})
        return sorted(found.values(), key=lambda entry: entry["name"].lower())

    @Property(bool, notify=changed)
    def opensInSettings(self):
        return self.in_settings

    def open(self, app, in_settings=False):
        self.in_settings = in_settings
        if self.app is not app:
            self.listed = []
            self.filter = ""
        if self.session and not self.running(self.session.app):
            self.ended()
        self.app = app
        self.console = CONSOLES[console_key(app)](app)
        self.sections = self.console.categories()
        self.changed.emit()
        self.settingsChanged.emit()
        self.search_games()

    @Property("QVariantMap", notify=changed)
    def info(self):
        if not self.console:
            return {"title": "", "icon": "", "id": ""}
        return {"title": self.console.title, "icon": self.app.icon, "id": self.app.id}

    def _chosen_folders(self):
        return self.core.catalog.preferences.game_folders.get(self.console.key, [])

    @Slot()
    def search_games(self):
        self.scans += 1
        self.scanning = True
        self.gamesChanged.emit()
        number, kind, app, folders = self.scans, type(self.console), self.app, list(self._chosen_folders())

        def work():
            try:
                listed = kind(app).games(folders)
            except (OSError, ValueError):
                listed = []
            self.found.emit(number, app.id, listed)

        threading.Thread(target=work, daemon=True).start()

    def _games_found(self, number, _app_id, listed):
        if number != self.scans:
            return
        self.scanning = False
        self.listed = listed
        self.gamesChanged.emit()
        if self.core.catalog.preferences.covers == "sim":
            self.download_covers()

    def fill_shelves(self, apps):
        wanted = [app for app in apps if self.supports(app)]
        if self.shelving:
            self.shelves_waiting = apps
            return
        if not wanted:
            return
        self.shelving = True
        chosen = self.core.catalog.preferences.game_folders
        work = [(app, console_key(app), list(chosen.get(console_key(app), []))) for app in wanted]

        def search_all():
            for app, key, folders in work:
                try:
                    listed = CONSOLES[key](app).games(folders)
                except (OSError, ValueError):
                    listed = []
                self.shelved.emit(app.id, key, listed)
            self.shelved.emit("", "", [])

        threading.Thread(target=search_all, daemon=True).start()

    def _shelf_found(self, app_id, key, listed):
        if not app_id:
            self.shelving = False
            if self.shelves_waiting is not None:
                waiting, self.shelves_waiting = self.shelves_waiting, None
                self.fill_shelves(waiting)
                return
            if self.core.catalog.preferences.covers == "sim" and not self.covers.busy:
                self.covers.download([game for kind, games_found in self.shelves.values() for game in self._uncovered(kind, games_found)])
            return
        if self.shelves.get(app_id) != (key, listed):
            self.shelves[app_id] = key, listed
            self.core.groupsChanged.emit()

    def shelf_games(self, app):
        key, listed = self.shelves.get(app.id, ("", []))
        return [{**game, "cover": game["cover"] or covers.saved(SHELVES.get(key, ""), game["code"])} for game in listed]

    def _shelf(self):
        return SHELVES.get(self.console.key, "") if self.console else ""

    @staticmethod
    def _uncovered(key, listed):
        shelf = SHELVES.get(key, "")
        return [
            SimpleNamespace(id=game["path"], code=game["code"], console=COVERED[shelf], shelf=shelf, name=game["name"], source="", fallback="")
            for game in listed if shelf and game["code"] and not game["cover"] and not covers.saved(shelf, game["code"])
        ]

    def download_covers(self):
        if not self.covers.busy:
            self.covers.download(self._uncovered(self.console.key, self.listed))

    def _covers_stored(self):
        self.gamesChanged.emit()
        if self.shelves:
            self.core.groupsChanged.emit()

    @Property(int, notify=gamesChanged)
    def missingCovers(self):
        return 0 if self.core.catalog.preferences.covers or not self.console else len(self._uncovered(self.console.key, self.listed))

    @Property(bool, notify=gamesChanged)
    def searching(self):
        return self.scanning

    @Property(str, notify=gamesChanged)
    def wanted(self):
        return self.filter

    @Property("QVariantList", notify=gamesChanged)
    def tabs(self):
        systems = [system for system in (self.console.systems if self.console else ()) if system]
        present = {game["system"] for game in self.listed}
        shown = [system for system in [*systems, "Instalados"] if system in present]
        return [ALL, *(shown if len(present) > 1 else []), TOOLS, SETTINGS]

    @Property("QVariantList", notify=gamesChanged)
    def games(self):
        return [
            self._item(self.app, game["path"], game["name"], game["system"], game["cover"] or covers.saved(self._shelf(), game["code"]))
            for game in self.listed if not self.filter or search.matches(self.filter, game["name"])
        ]

    def _item(self, app, path, name, system, cover):
        key = f"{app.id}|{path}"
        return {"key": key, "path": path, "name": name, "system": system, "cover": cover, "detail": self.core.usage.text(key), "icon": app.icon}

    def saved_item(self, app, path, name):
        if not self.supports(app) or (Path(path).is_absolute() and not Path(path).is_file()):
            return None
        file, shelf = Path(path), SHELVES.get(console_key(app), "")
        described = CONSOLES[console_key(app)](app).describe(file, file.parent, "") if file.is_absolute() else None
        picture = described and (described["cover"] or covers.saved(shelf, described["code"])) or ""
        return {**self._item(app, path, name, "", picture), "id": app.id, "library": False, "category": "Jogos", "hero": "", "achievements": ""}

    @Slot(str)
    def filter_games(self, text):
        self.filter = text.strip()
        self.gamesChanged.emit()

    @Property("QVariantList", notify=changed)
    def tools(self):
        if not self.console:
            return []
        rows = []
        actions = self.console.system_actions()
        if actions:
            rows += [{"group": "Abrir"}, *({"title": name, "action": path, "value": ""} for name, path in actions)]
        for heading, tools in self.console.tools:
            rows += [{"group": heading}, *({"title": name, "url": tip, "tip": tip, "value": ORIGINAL_VALUE} for name, tip in tools)]
        return [*rows, {"group": f"Tudo do {self.console.title}"}, {
            "title": "Abrir a interface original", "url": "O controle vira mouse e teclado", "tip": "", "value": "Todas as funções"}]

    @Property("QVariantList", notify=settingsChanged)
    def categories(self):
        return [name for name, _ in self.sections]

    def _rows(self, category):
        rows = self.sections[category][1] if 0 <= category < len(self.sections) else []
        if not self.sections or self.sections[category][0] != FOLDERS:
            return rows
        own = [(OWN_FOLDER, str(folder)) for folder in self.console.own_folders()]
        beside = [(OWN_FOLDER, str(folder)) for folder in games.neighbours(self.console.program)]
        chosen = [(CHOSEN_FOLDER, folder) for folder in self._chosen_folders()]
        return ["Pastas de jogos", (ADD_FOLDER, ""), *chosen, *own, *beside, f"Pastas do {self.console.title}", *rows]

    @staticmethod
    def _folder_row(kind, folder):
        if kind == ADD_FOLDER:
            return {"kind": kind, "title": "Adicionar uma pasta de jogos", "url": "", "value": ""}
        return {"kind": kind, "title": folder, "url": "", "value": "Adicionada por você" if kind == CHOSEN_FOLDER else "Já procurada"}

    def _edits(self):
        return self.pending.setdefault(self.console.key, {})

    def _raw(self, option):
        edited = self._edits().get(option.place)
        return edited[1] if edited else self.console.value(option)

    @Slot(int, result="QVariantList")
    def rows(self, category):
        listed = []
        for row in self._rows(category):
            if isinstance(row, str):
                listed.append({"group": row})
            elif isinstance(row, tuple):
                listed.append(self._folder_row(*row))
            elif row.kind == ORIGINAL or not self.console.usable(row):
                listed.append({"kind": ORIGINAL, "title": row.name, "url": row.detail, "tip": row.detail, "value": ORIGINAL_VALUE})
            else:
                raw = self._raw(row)
                listed.append({
                    "kind": row.kind, "title": row.name, "url": row.detail, "value": row.shown(raw), "raw": raw,
                    "steps": row.kind in (SWITCH, CHOICE, NUMBER), "values": [label for _, label in row.values],
                    "resets": raw != row.default, "known": row.known})
        return listed

    def _option(self, category, row):
        rows = self._rows(category)
        option = rows[row] if 0 <= row < len(rows) else None
        return None if option is None or isinstance(option, (str, tuple)) or option.kind == ORIGINAL or not self.console.usable(option) else option

    def _write(self, option, raw):
        self._edits()[option.place] = (option, raw)
        self.saving.start()
        self.valuesChanged.emit()

    @Slot(int, int, int)
    def step(self, category, row, amount):
        option = self._option(category, row)
        if option and option.kind in (SWITCH, CHOICE, NUMBER):
            self._write(option, option.after(self._raw(option), amount))

    @Slot(int, int, int)
    def pick(self, category, row, position):
        option = self._option(category, row)
        if option and option.kind == CHOICE:
            self._write(option, option.values[position][0])

    @Slot(int, int)
    def reset(self, category, row):
        option = self._option(category, row)
        if option:
            self._write(option, option.default)

    @Slot(int, int)
    def type(self, category, row):
        option = self._option(category, row)
        if option and option.kind in (TEXT, NUMBER):
            self.typing = option
            self.core.type_for_console("console", option.name, self._raw(option))

    def receive(self, text):
        option, self.typing = self.typing, None
        if not option:
            return
        if option.kind == NUMBER:
            try:
                number = float(text.replace(",", "."))
            except ValueError:
                self.core.warn("Digite só números", option.name)
                return
            text = f"{min(option.high, max(option.low, number)):.{option.decimals}f}"
        self._write(option, text.strip())

    @Slot(int, int, str)
    def put(self, category, row, path):
        option = self._option(category, row)
        if option and option.kind in (FOLDER, FILE):
            self._write(option, path)

    @Slot(str, bool, result="QVariantMap")
    def browse(self, folder, with_files):
        place = subfolders(folder)
        if with_files and folder:
            try:
                files = sorted((path for path in Path(folder).iterdir() if path.is_file() and not path.name.startswith(".")), key=lambda path: path.name.lower())
            except OSError:
                files = []
            place["files"] = [{"name": path.name, "path": str(path)} for path in files]
        return place

    @Slot(str, bool)
    def set_folder(self, folder, present):
        preferences = self.core.catalog.preferences
        chosen = [known for known in self._chosen_folders() if known != folder]
        preferences.game_folders[self.console.key] = [*chosen, folder] if present else chosen
        self.core.save_preferences()
        self.valuesChanged.emit()
        self.search_games()

    def running(self, app):
        session = self.session if self.session and self.session.app is app else None
        alive = session and session.process and session.process.poll() is None
        return bool(alive) or self.core.has_window(app)

    def flush(self):
        for key, edits in list(self.pending.items()):
            app = self.app if self.console and self.console.key == key else self.session.app if self.session and self.session.console.key == key else None
            if edits and app and not self.running(app):
                self._save(CONSOLES[key](app), edits)
        if not any(self.pending.values()):
            self.saving.stop()

    def _save(self, console, edits):
        touched = set()
        for option, raw in edits.values():
            for file, section, name in option.places:
                console.store(file).set(section, name, raw)
                touched.add(file)
        edits.clear()
        try:
            for file in touched:
                console.store(file).save()
        except OSError as error:
            self.core.warn(f"Não consegui salvar as configurações do {console.title}", error.strerror)
        if self.console and self.console.key == console.key:
            self.console.reload()
            self.valuesChanged.emit()

    @Property(bool, notify=sessionChanged)
    def waits(self):
        return bool(self.session and self.session.playing and self.session.app is self.app and self.running(self.app))

    @Slot(str, str)
    def play(self, path, name):
        self.start(self.app, path, name)

    @Slot(str, str)
    def play_windowed(self, path, name):
        self.start(self.app, path, name, full_screen=False)

    @Slot(str, str, int)
    def resume_state(self, path, name, slot):
        self.start(self.app, path, name, slot=slot)

    @Slot(str, result="QVariantMap")
    def last_state(self, path):
        files = self.console.state_files(path) if self.console else {}
        saved = {slot: file.stat().st_mtime for slot, file in files.items() if file.is_file()}
        slot = max(saved, key=saved.get) if saved else None
        return {} if slot is None else {"slot": slot, "when": self.console.states(path)[slot]}

    def start(self, app, path, name, full_screen=True, slot=None, from_console=True):
        if self.core.has_window(app):
            self.core.warn(f"O {app.name} já está aberto", "Feche o jogo aberto para abrir outro")
            return
        self.flush()
        console = CONSOLES[console_key(app)](app)
        try:
            console.prepare(full_screen)
        except OSError as error:
            self.core.warn(f"Não consegui preparar o {console.title}", error.strerror)
        system = next((game["system"] for game in self.listed if game["path"] == path), "") if app is self.app else ""
        session = Session(console, path, name, system, full_screen)
        session.from_console = from_console
        arguments = console.arguments(path) if full_screen else console.windowed_arguments(path)
        if slot is not None:
            file = console.state_files(path).get(slot)
            extra = console.state_arguments(slot, file)
            arguments = [*extra, *arguments]
            session.pending_state = None if extra else slot
        self._begin(session)
        game = next((game for game in self.games if game["path"] == path), None) if app is self.app else None
        self.core.spawn_console_game(app, path, name, app.command + arguments, {"cover": game["cover"] if game else ""}, full_screen)

    def _begin(self, session):
        self.queue = []
        self.session = session
        self.sessionChanged.emit()

    @Slot(str, str)
    def open_original(self, title, tip):
        if self.core.has_window(self.app):
            self.core.warn(f"O {self.app.name} já está aberto", "Feche o jogo para abrir a interface original")
            return
        self.flush()
        session = Session(self.console, "", self.app.name, "", False)
        session.tip = (title, tip) if tip else ""
        self._begin(session)
        self.core.spawn_console_original(self.app)

    def started(self, process):
        if self.session:
            self.session.process = process

    def revealed(self):
        session = self.session
        if session and session.pending_state is not None:
            slot, session.pending_state = session.pending_state, None
            QTimer.singleShot(STATE_AFTER_START, lambda: self._load_after_start(session, slot))
        if session and session.tip:
            self.core.hint.emit(session.app.icon, session.tip[1], session.tip[0])

    def _load_after_start(self, session, slot):
        if session is self.session and self.core.is_followed(session.app):
            self.queue += session.console.slot_keys(slot, True)
            self._next_keys()

    def ended(self):
        session, self.session = self.session, None
        self.queue = []
        self.sessionChanged.emit()
        if self.pending and session:
            self.saving.start()
        if self.app:
            self.gamesChanged.emit()
        return session

    def plays(self, app):
        return bool(self.session and self.session.playing and self.session.app is app)

    def pause(self):
        session = self.session
        keys = session.console.pause_keys()
        starts = bool(keys) and not session.paused
        session.paused = session.paused or starts
        self.sessionChanged.emit()
        if starts:
            self._hold(keys, lambda: QTimer.singleShot(KEY_GAP, self.core.show_console_pause))
        else:
            self.core.show_console_pause()

    def _hold(self, keys, then):
        for key in keys:
            self.core.output.key(key, True)

        def release():
            for key in reversed(keys):
                self.core.output.key(key, False)
            then()

        QTimer.singleShot(KEY_HOLD, release)

    def shown_again(self):
        if self.session and (self.session.paused or self.queue):
            QTimer.singleShot(FOCUS_WAIT, self._continue)

    def _continue(self):
        session = self.session
        if not session or not self.core.is_followed(session.app):
            return
        if session.paused:
            session.paused = False
            self.queue.insert(0, session.console.pause_keys())
            self.sessionChanged.emit()
        self._next_keys()

    def _next_keys(self):
        if self.queue:
            self._hold(self.queue.pop(0), lambda: QTimer.singleShot(KEY_GAP, self._next_keys))

    @Property("QVariantMap", notify=sessionChanged)
    def pauseInfo(self):
        session = self.session
        if not session or not session.playing:
            return {"name": "", "detail": "", "rows": []}
        console = session.console
        able = bool(console.slots) and all((keys := console.slot_keys(console.slots[0], loading)) and all(keys) for loading in (False, True))
        rows = [{"title": "Continuar", "action": "continuar"}]
        if able:
            rows += [{"title": "Salvar estado", "action": "salvar"}, {"title": "Carregar estado", "action": "carregar"}]
        rows += [
            {"title": name, "action": "teclas", "number": number}
            for number, (name, combinations) in enumerate(console.actions()) if combinations and all(combinations)
        ]
        if console.menu_keys():
            rows.append({"title": f"Menus do {console.title}", "action": "menus"})
        rows += [{"title": "Configurações", "action": "configurar"}, {"title": "Fechar o jogo", "action": "fechar"}]
        state = "Pausado" if session.paused else "O jogo continua rodando"
        return {"name": session.name, "detail": f"{state} · {session.system or console.title}", "rows": rows}

    @Slot(result="QVariantList")
    def slots(self):
        session = self.session
        if not session:
            return []
        saved = session.console.states(session.path)
        return [{"slot": slot, "title": f"Espaço {slot}", "when": saved.get(slot, "")} for slot in session.console.slots]

    @Slot(str, int)
    def act(self, action, number):
        session = self.session
        if not session:
            return
        if action == "continuar":
            self.core.hide_console_pause()
        elif action == "teclas":
            self.queue += session.console.actions()[number][1]
            self.core.hide_console_pause()
        elif action == "menus":
            self.queue.append(session.console.menu_keys())
            self.core.hide_console_pause(mouse=self.core.is_full_screen(session.app))
        elif action == "configurar":
            self.core.open_console(session.app)
        elif action == "fechar":
            self.core.close_opened()

    @Slot(int, bool)
    def use_slot(self, slot, loading):
        session = self.session
        if not session:
            return
        self.queue += session.console.slot_keys(slot, loading)
        self.core.hide_console_pause()
        if not loading:
            wait = FOCUS_WAIT + (len(self.queue) + 1) * (KEY_HOLD + KEY_GAP) + STATE_WAIT
            asked = time.time() - 1
            QTimer.singleShot(wait, lambda: self._confirm_state(session, slot, asked))

    def _confirm_state(self, session, slot, asked):
        if session is not self.session:
            return
        file = session.console.state_files(session.path).get(slot)
        try:
            saved = bool(file) and file.stat().st_mtime >= asked
        except OSError:
            saved = False
        if saved:
            self.core.toast.emit(session.app.icon, f"Salvo no espaço {slot}", session.name)
        else:
            self.core.warn("Não consegui confirmar o salvamento", f"Confira o espaço {slot} em Carregar estado")
