import os
import random
import signal
import subprocess
import time
from collections import deque
from pathlib import Path

from evdev import ecodes as e
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

from . import artwork, controls, pcsx2, power, recomp, rivals, scanner, search, startup
from .achievements import KEY_PAGE, SYSTEMS
from .bugs import BugSender
from .button_symbols import symbols
from .catalog import (
    APPS, CATEGORY_ORDER, CHOOSABLE, EMULATED, EMULATORS, GAME_SECTIONS, GAMES, MOUSE, PAD, QUICK_LIMIT, RECOMP_LAUNCHER, STORES, Game, browser_app, console_name,
)
from .consoles.hub import ConsoleHub
from .covers import CREDITS, Covers
from .emulator_updates import EmulatorUpdates
from .gamepad import EXTRA_LABELS
from .launcher_update import LauncherUpdate
from .paths import PACKAGE
from .scan import ProgramSearch, subfolders
from .showcase import RETRO, Showcase
from .preferences import (
    BIG_PICTURES, COVERS, EMULATOR_SORTS, FILTERS, GUIDE_OPENS, GUIDE_OPENS_AND_CLOSES, GUIDE_USES, HOME_PAGES, MODE_SHORTCUT, OPENINGS,
    PAD_LAYOUTS, PAD_SETUPS, PS2_MENU_SHORTCUT, SIZES, SORTS, UPDATE_USES,
)
from .screens import Screens
from .spotify import library as music_library
from .streaming import SERVICES
from .streaming.browser import WINDOW_CLASS

HIDDEN = ""
MENU = "menu"
KEYBOARD = "teclado"
LOADING = "carregando"
STREAMING = "streaming"
MUSIC = "musica"
CONSOLE = "console"
CLOSING = "fechar"
GUIDE_HOLD = 3000
WINE_SETUP = "wineboot.exe"
PAUSE = "pausa"
MUSIC_START_LIMIT = 60

DIRECTIONS = {"left", "right", "up", "down"}
TRIGGERS = {"l2", "r2"}
REPEATED = DIRECTIONS | {"west"}
REPEAT_DELAY = 380
REPEAT_INTERVAL = 90
FRAME = 8
LAUNCH_GRACE = 20
GAMES_HINT_DELAY = 1200
LOADING_CHECK = 200
LOADING_MINIMUM = 1.2
LOADING_SETTLE = 0.9
LOADING_FULLSCREEN_WAIT = 12
REPEAT_CHECK = 250
REPEAT_AFTER_SIGNAL = 2
REPEAT_SETTLE = 2.2
REPEAT_LIMIT = 30
BIG_PICTURE_SETTLE = 6
LOADING_HELP_AFTER = 8
LOADING_LIMIT = 90
LEAVE_DURATION = 400
RETURN_CHECK = 150
RETURN_SETTLE = 0.35
RETURN_SWAP_WAIT = 3
AWAY_AFTER = 1
ANNOUNCE_DELAY = 700
CAPTURE_LIMIT = 8000
HIDDEN_WINDOW_WAIT = 8
BIG_PICTURE_LEFT_WAIT = 2
COVERED_WINDOW_LIMIT = 90
USAGE_TICK = 30000
RECENT_LIMIT = 12
PLACE_DELAY = 100
PS2_MENU_DELAY = 150
PS2_KEY_HOLD = 120
PS2_HINT_DELAY = 1500
CLOSE_HOLD = 1000
CLOSE_CHECK = 250
CLOSE_LIMIT = 3

SOUNDS = {**dict.fromkeys(DIRECTIONS | {"l1", "r1"} | TRIGGERS, "mover"), "confirm": "confirmar", "north": "confirmar", "back": "voltar"}
FIRST_UPDATE_CHECK = 1500
UPDATE_CHECK = 6 * 3600 * 1000
FAVORITES_CARD = {
    "favorites": True, "name": "Adicionar emuladores favoritos", "icon": "input-gaming", "category": GAMES, "library": False,
    "detail": "Acesso rápido aos jogos deles", "section": EMULATED, "console": "", "cover": "", "hero": "", "achievements": "",
}
CHOICES = {"sort": SORTS, "filter": FILTERS, "size": tuple(SIZES), "sounds": (True, False), "opening": OPENINGS, "stick": (True, False),
           "list_games": (True, False), "skip_setup": (True, False), "emulator_sort": EMULATOR_SORTS, "covers": COVERS, "layout": PAD_LAYOUTS,
           "setup_pads": PAD_SETUPS, "big_picture": BIG_PICTURES, "home_page": HOME_PAGES,
           "launcher_updates": UPDATE_USES, "emulator_updates": UPDATE_USES,
           "guide_use": GUIDE_USES[1:]}

OPENING_GROUPS = (GAMES, EMULATORS, STORES, APPS)
OPENING_LIMIT = 4
OPENING_GAME = str(PACKAGE / "introducao/jogos.svg")

INTRODUCED_GROUPS = [
    {"name": name, "icon": str(PACKAGE / "introducao" / f"{drawing}.svg"), "tint": tint}
    for name, drawing, tint in (
        ("Jogos", "jogos", "#3f78c9"), ("Emuladores", "emuladores", "#d9793a"),
        ("Lojas", "lojas", "#8a63d2"), ("Programas", "programas", "#2f9c8d"),
    )
]

MOUSE_BUTTONS = {
    "confirm": e.BTN_LEFT,
    "back": e.BTN_RIGHT,
    "west": e.KEY_BACKSPACE,
    "l1": e.KEY_ESC,
    "r1": e.KEY_ENTER,
    "up": e.KEY_UP,
    "down": e.KEY_DOWN,
    "left": e.KEY_LEFT,
    "right": e.KEY_RIGHT,
}

FULL_SCREEN_HELD = "select"
FULL_SCREEN_PRESSED = "west"


class Core(QObject):
    divides_games = True
    action = Signal(str)
    toast = Signal(str, str, str)
    hint = Signal(str, str, str)
    closeUnfinished = Signal(str)
    achievementsChanged = Signal()
    summaryChanged = Signal()
    programsFound = Signal(str, list)
    accountRequested = Signal()
    coverOffer = Signal(str, str, int)
    windowsChanged = Signal()
    viewChanged = Signal()
    stateChanged = Signal()
    groupsChanged = Signal()
    leavingChanged = Signal()
    trayChanged = Signal()
    settingsChanged = Signal()
    screenChanged = Signal()
    bugsChanged = Signal()
    captureChanged = Signal()
    noticeChanged = Signal()
    introducingChanged = Signal()
    openingChanged = Signal()
    searched = Signal(str, "QVariantList")
    sound = Signal(str)
    quitRequested = Signal()
    restartRequested = Signal()

    def __init__(self, catalog, pads, output, windows, usage, streaming, music, parent=None):
        super().__init__(parent)
        self.catalog = catalog
        self.pads = pads
        self.output = output
        self.windows = windows
        self.usage = usage
        self.streaming = streaming
        self.music = music
        self.music_started = None
        music.programNeeded.connect(self._start_music)
        music.failed.connect(lambda: self._warn("O Spotify não respondeu", "Abra o programa e tente de novo"))
        self.streaming_window = None
        self.streaming_app = None
        self.playing_since = None
        self.tracked = {}
        self.launch_key = None
        self.launch_name = ""
        self.pending_follow = None
        self.was_fullscreen = False
        self.fullscreen_left_at = None
        self.returned_at = None
        self.returned_app = None
        self._view = HIDDEN
        self.keyboard_return = HIDDEN
        self._keyboard = {"title": "", "submits": True, "text": ""}
        self._open_windows = []
        self._leaving = False
        self.tray = None
        self._in_tray = False
        self._opening = catalog.preferences.opening != "desligada"
        self._loading = {}
        self._loading_help = False
        self.window_details = []
        self.loading_app = None
        self.loading_process = None
        self.loading_started = 0.0
        self.loading_first_window = None
        self.loading_ready = None
        self.repeat_app = None
        self.repeat_process = None
        self.repeat_position = 0
        self.repeat_started = 0.0
        self.repeat_catalog = 0
        self.repeat_stale = False
        self.reopening = False
        self.reopened = False
        self.repeat_signal = None
        self.repeat_done = None
        self.windows_before_launch = set()
        self.followed_app = None
        self.followed = set()
        self.placed_window = None
        self.screened = set()
        self.ps2_menu = QTimer(self, singleShot=True, interval=PS2_MENU_DELAY)
        self.ps2_menu.timeout.connect(self._open_ps2_menu)
        self.away_since = None
        self.followed_closed_at = 0.0
        self.keyboard_target = None
        self.current = None
        self.foreign_title = ""
        self.nothing_active = False
        self.mode = MOUSE
        self.restore_guide = False
        self.launched_at = 0.0
        self.routes = {}
        self.toggle_armed = True
        self.stick_direction = None
        self.last_frame = time.monotonic()
        self.repeating = deque(maxlen=1)
        self.games_hint = QTimer(self, singleShot=True, interval=GAMES_HINT_DELAY)
        self.games_hint.timeout.connect(self._announce_games)

        self.covers = Covers(self)
        self.covers.offered.connect(self._offer_covers)
        self.covers.stored.connect(self._covers_stored)
        self.covers.finished.connect(self._covers_finished)
        self.covers_requested = False
        self.recomp_covers = Covers(self)
        self.recomp_covers.stored.connect(self._covers_stored)

        self.showcase = Showcase(self)
        self.showcase.panelChanged.connect(self.achievementsChanged)
        self.showcase.summaryChanged.connect(self.summaryChanged)
        self.retro = self.showcase.retro
        self.retro.accountChanged.connect(self.settingsChanged)
        self.retro.connected.connect(self._account_connected)
        self.retro.refused.connect(self._account_refused)
        self.wanted_achievements = None
        self.program_search = ProgramSearch(self)
        self.program_search.finished.connect(self._programs_found)
        self.known_programs = set()

        self.console_hub = ConsoleHub(self)
        self.launcher_update = LauncherUpdate(self)
        self.emulator_updates = EmulatorUpdates(self)
        self.update_check = QTimer(self, interval=UPDATE_CHECK)
        self.update_check.timeout.connect(self._look_for_updates)

        self.repeat = QTimer(self)
        self.repeat.timeout.connect(self._repeat)
        self.frame = QTimer(self, interval=FRAME)
        self.frame.timeout.connect(self._tick)
        self.empty_desktop = QTimer(self, interval=1500, singleShot=True)
        self.empty_desktop.timeout.connect(self._desktop_is_empty)

        self.loading_check = QTimer(self, interval=LOADING_CHECK)
        self.loading_check.timeout.connect(self._check_loading)

        self.repeat_check = QTimer(self, interval=REPEAT_CHECK)
        self.repeat_check.timeout.connect(self._check_repeat)
        self.return_check = QTimer(self, interval=RETURN_CHECK)
        self.return_check.timeout.connect(self._check_return)
        self.announce = QTimer(self, interval=ANNOUNCE_DELAY, singleShot=True)
        self.announce.timeout.connect(self._announce_if_visible)

        self.usage_tick = QTimer(self, interval=USAGE_TICK)
        self.usage_tick.timeout.connect(self._count_usage)

        self._notice = {}
        self.capturing = False
        self.captured = []
        self.capture_name = "shortcut"
        self.opened_app = None
        self.opened_windows = set()
        self.closing = {}
        self.close_hold = QTimer(self, interval=CLOSE_HOLD, singleShot=True)
        self.close_hold.timeout.connect(self._ask_to_close)
        self.guide_hold = QTimer(self, interval=GUIDE_HOLD, singleShot=True)
        self.guide_hold.timeout.connect(self.quit)
        self.rivals_waiting = False
        self.close_over = HIDDEN
        self._close_question = {"name": "", "icon": "", "overGame": False}
        self.close_check = QTimer(self, interval=CLOSE_CHECK)
        self.close_check.timeout.connect(self._check_closing)
        self.capture_limit = QTimer(self, interval=CAPTURE_LIMIT, singleShot=True)
        self.capture_limit.timeout.connect(self.cancelCapture)

        pads.set_layout(catalog.preferences.layout)
        pads.pressed.connect(self._pressed)
        pads.released.connect(self._released)
        pads.connectedChanged.connect(self._pads_changed)
        pads.labelsChanged.connect(self._labels_changed)
        windows.activated.connect(self._window_activated)
        windows.listed.connect(self._windows_listed)
        windows.toggleRequested.connect(self.toggle_menu)
        windows.showRequested.connect(self.show_menu)
        self.bug_sender = BugSender(self)
        self.bug_sender.changed.connect(self.bugsChanged)
        self.bug_sender.finished.connect(self._bugs_sent)
        self.bug_sender.pageReady.connect(self._open_bug_page)
        self.displays = Screens(self)
        self.displays.changed.connect(self.screenChanged)
        streaming.playRequested.connect(self._player_loading)
        streaming.playerReady.connect(self._player_ready)
        streaming.playerChanged.connect(self._player_changed)
        streaming.playerClosed.connect(self._player_closed)
        streaming.playerFailed.connect(self._warn)
        streaming.signInStarted.connect(self._sign_in_started)
        streaming.signInEnded.connect(self._sign_in_ended)
        streaming.extensionInstalled.connect(
            lambda: self.toast.emit(self.streaming_app.icon, "Extensão instalada", self.streaming_app.name))
        streaming.blockerFailed.connect(
            lambda: self._warn("Sem bloqueador de anúncios", "Não consegui baixar agora. Tento de novo na próxima vez"))

    def start(self):
        self.frame.start()
        self.usage_tick.start()
        self._set_view(MENU)
        self._adopt_guide()
        self._release_guide()
        if self.launcher_update.greet():
            self._renew_startup()
        self.update_check.start()
        QTimer.singleShot(FIRST_UPDATE_CHECK, self._look_for_updates)

    def _renew_startup(self):
        try:
            startup.apply(self.catalog.preferences)
        except (OSError, subprocess.SubprocessError):
            pass

    def _look_for_updates(self):
        if self.introducing or self.tracked or self.followed:
            return
        self.launcher_update.check()
        self.emulator_updates.check()

    @Property(QObject, constant=True)
    def launcherUpdate(self):
        return self.launcher_update

    @Property(QObject, constant=True)
    def emulatorUpdates(self):
        return self.emulator_updates

    @Property(str, notify=viewChanged)
    def view(self):
        return self._view

    def _achievements_kind(self, entry):
        return self.showcase.kind(entry)

    def _entry(self, app_id, path):
        app = self.catalog.apps.get(app_id)
        return self.catalog.game(app, path) if app and app.library and path else app if not path else None

    def _app_item(self, app):
        return {
            "id": app.id, "key": app.id, "name": app.name, "icon": app.icon, "category": app.category,
            "library": app.library is not None, "detail": self.usage.text(app.id), "section": app.section, **artwork.for_app(app),
            "achievements": self._achievements_kind(app),
        }

    def _saved_item(self, key, name):
        app_id, _, path = key.partition("|")
        app = self.catalog.apps.get(app_id)
        if not app:
            return None
        if not path:
            return self._app_item(app)
        if not app.library:
            return self.console_hub.saved_item(app, path, name)
        game = self.catalog.game(app, path)
        if not game and not (Path(path).is_absolute() and Path(path).exists()):
            return None
        return self._game_item(game or Game(app, name, path))

    def _game_item(self, game):
        return {
            "id": game.app.id, "key": game.id, "name": game.name, "icon": game.app.icon, "path": game.path,
            "library": False, "category": GAMES, "cover": game.cover, "hero": game.hero, "detail": self.usage.text(game.id),
            "section": game.section, "console": self.catalog.shelf_name(game.app),
            "achievements": self._achievements_kind(game),
        }

    def _item(self, entry):
        if entry is FAVORITES_CARD:
            return entry
        return self._game_item(entry) if isinstance(entry, Game) else self._app_item(entry)

    @Property("QVariantList", notify=groupsChanged)
    def home(self):
        if self.catalog.preferences.home_page == "nao":
            return []
        pins = [(pin["chave"], pin["nome"]) for pin in self.catalog.preferences.pins]
        hidden = self.catalog.preferences.hidden_apps
        recent = [item for item in self.usage.recent() if item[0].partition("|")[0] not in hidden][:RECENT_LIMIT]
        rows = [("Continuar", recent), ("Fixados", pins)]
        found = [(name, [item for item in (self._saved_item(*entry) for entry in entries) if item]) for name, entries in rows]
        return [{"name": name, "items": items} for name, items in found if items]

    @Property("QVariantList", notify=groupsChanged)
    def groups(self):
        return [
            {"name": name, "apps": [self._item(app) for app in apps]}
            for name, apps in self._listed_groups()
        ]

    def _listed_groups(self):
        groups = self.catalog.groups(self.usage, sort_emulated=self.divides_games)
        if not self.divides_games or not self.catalog.lacks_favorites():
            return groups
        found = dict(groups)
        found[GAMES] = [*found.get(GAMES, []), FAVORITES_CARD]
        return sorted(found.items(), key=lambda group: CATEGORY_ORDER.index(group[0]))

    @Property("QVariantList", constant=True)
    def gameSections(self):
        return GAME_SECTIONS if self.divides_games else []

    @Slot(result=bool)
    def emulatorsShown(self):
        preferences = self.catalog.preferences
        if self.introducing or preferences.grouping_announced or preferences.emulator_sort != "agrupado" or not self._quick_emulators():
            return False
        preferences.grouping_announced = True
        try:
            preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
            return False
        self.hint.emit("input-gaming", f"Mude a ordem em Opções ({self.labels['north']})", "Jogos agrupados por console")
        return True

    @Slot()
    def gamesShown(self):
        if not self.divides_games or self.introducing:
            return
        self.recomp_covers.download(self.catalog.without_cover(recompiled=True))

    def _quick_emulators(self):
        return self.catalog.quick_emulators() if self.catalog.preferences.list_games else []

    def _remember_favorites(self):
        preferences = self.catalog.preferences
        found = [app.id for app in self.catalog.quick_emulators()]
        if preferences.quick_emulators is None and found and found != preferences.automatic_favorites:
            preferences.automatic_favorites = found
            self.save_preferences()

    def _fill_shelves(self):
        self._remember_favorites()
        self.console_hub.fill_shelves(self._quick_emulators())

    @Slot(str, result="QVariantMap")
    def quickEmulator(self, app_id):
        app = self.catalog.apps.get(app_id)
        if not self.divides_games or not app or not self._plays_as_emulator(app):
            return {"allowed": False, "present": False, "others": []}
        quick = self._quick_emulators()
        return {
            "allowed": True, "present": any(other.id == app_id for other in quick),
            "others": [{"id": other.id, "name": other.name} for other in quick] if len(quick) >= QUICK_LIMIT else [],
        }

    @Slot(result="QVariantMap")
    def favoriteChoices(self):
        return {
            "emulators": [
                {"id": app.id, "name": app.name, "icon": app.icon, "detail": console_name(app) if console_name(app) != app.name else ""}
                for app in self.catalog.emulators()
            ],
            "chosen": [app.id for app in self.catalog.quick_emulators()], "limit": QUICK_LIMIT,
        }

    @Slot(list)
    def setFavoriteEmulators(self, chosen):
        preferences = self.catalog.preferences
        preferences.quick_emulators = [app_id for app_id in chosen if app_id in self.catalog.apps][:QUICK_LIMIT]
        preferences.list_games = preferences.list_games or bool(preferences.quick_emulators)
        self.save_preferences()
        self._fill_shelves()
        self.settingsChanged.emit()
        self.groupsChanged.emit()
        names = ", ".join(self._favorite_names())
        self.toast.emit("input-gaming", names or "Nenhum escolhido", "Emuladores favoritos")

    def _favorite_names(self):
        return [app.name for app in self.catalog.quick_emulators()]

    @Slot(str, bool, str)
    def setQuickEmulator(self, app_id, present, replaced):
        preferences = self.catalog.preferences
        chosen = [app.id for app in self._quick_emulators() if app.id != app_id]
        if present:
            chosen = [app_id if other == replaced else other for other in chosen]
            chosen += [] if app_id in chosen else [app_id]
            preferences.list_games = True
        preferences.quick_emulators = chosen[:QUICK_LIMIT]
        self.save_preferences()
        self._fill_shelves()
        self.settingsChanged.emit()
        self.groupsChanged.emit()
        app = self.catalog.apps[app_id]
        self.toast.emit(app.icon, "Entrou nos emuladores favoritos, em Jogos" if present else "Saiu dos emuladores favoritos", app.name)

    @Slot()
    def emulatorGamesShown(self):
        if not self.divides_games or self.introducing:
            return
        answer = self.catalog.preferences.covers
        if answer == "sim":
            self.covers.download(self.catalog.without_cover(recompiled=False))
        elif not answer:
            self.covers.offer(self.catalog.without_cover(recompiled=False))

    def _offer_covers(self, name, preview):
        if self._view == MENU and not self.catalog.preferences.covers:
            self.coverOffer.emit(name, preview, len(self.covers.wanted(self.catalog.without_cover(recompiled=False))))

    @Slot(bool)
    def answerCovers(self, wanted):
        self.covers.forget_preview()
        self.choose("covers", "sim" if wanted else "nao")

    def _request_covers(self):
        if self.covers.busy:
            return
        missing = self.covers.wanted(self.catalog.without_cover(recompiled=False))
        if missing:
            self.covers_requested = True
            self.toast.emit("folder-download", "Baixando as capas dos jogos", "Elas aparecem conforme ficam prontas")
            self.covers.download(missing)

    def _covers_stored(self):
        self.catalog.forget_games()
        self.groupsChanged.emit()

    def _covers_finished(self, found, total):
        requested, self.covers_requested = self.covers_requested, False
        if not requested:
            return
        if self.covers.unreachable:
            self._warn("Não consegui baixar todas as capas", "Tento de novo quando você abrir os jogos")
            return
        absent = total - found
        self.toast.emit("folder-download", "Capas dos jogos prontas", f"{found} de {total}" if absent else "")

    @Property("QVariantMap", notify=achievementsChanged)
    def achievements(self):
        return self.showcase.panel

    @Property("QVariantMap", notify=summaryChanged)
    def achievementSummary(self):
        return self.showcase.summary

    @Slot(str, str)
    def selectGame(self, app_id, path):
        self.showcase.select(self._entry(app_id, path))

    @Slot(str, str)
    def showAchievements(self, app_id, path):
        entry = self._entry(app_id, path)
        kind = self._achievements_kind(entry) if entry else ""
        if not kind:
            return
        if kind != RETRO or self.retro.active:
            self.showcase.open(entry, kind != RETRO or entry.console not in SYSTEMS or entry.app.library.achievements_on())
            return
        self.wanted_achievements = (app_id, path)
        self.accountRequested.emit()

    @Slot()
    def closeAchievements(self):
        self.showcase.close()

    @Slot()
    def openAchievementsEmulator(self):
        app_id = self.showcase.panel.get("app", "")
        self.showcase.close()
        self.launch(app_id)

    @Slot()
    def manageAccount(self):
        self.wanted_achievements = None
        self.accountRequested.emit()

    @Slot()
    def typeAccountName(self):
        self._open_keyboard("account_name", "Nome de usuário no RetroAchievements")

    @Slot()
    def typeAccountKey(self):
        self._open_keyboard("account_key", "Chave da API (Web API Key) do RetroAchievements")

    @Slot()
    def pasteAccountKey(self):
        self._receive_key(self.output.clipboard())

    @Slot()
    def openAccountPage(self):
        self._open_page(KEY_PAGE, "RetroAchievements")

    @Slot()
    def disconnectAccount(self):
        try:
            self.retro.disconnect_account()
        except OSError as error:
            self._warn("Não foi possível desconectar", error.strerror)

    def _receive_key(self, text):
        if not self.retro.set_key(text):
            self._warn("Essa não parece ser a chave", "Copie a Web API Key na página do RetroAchievements")
        self._continue_account()

    def _continue_account(self):
        if self.retro.connecting:
            self.toast.emit("input-gaming", "Conectando ao RetroAchievements", "")
        else:
            self.accountRequested.emit()

    def _account_connected(self):
        self.toast.emit("input-gaming", "RetroAchievements conectado", self.retro.name)
        wanted, self.wanted_achievements = self.wanted_achievements, None
        if wanted and self._view == MENU:
            self.showAchievements(*wanted)

    def _account_refused(self, reason):
        self._warn(reason, "Confira os dados e tente de novo")
        if self._view == MENU:
            self.accountRequested.emit()

    @Slot(str, result=bool)
    def isPinned(self, key):
        return self.catalog.preferences.pinned(key)

    @Slot(str, str, bool)
    def setPinned(self, key, name, present):
        self._change_list(self._pin, key, name, present)

    def _pin(self, key, name, present):
        self.catalog.preferences.pin(key, name, present)
        self.catalog.preferences.save()

    @Slot(str, int)
    def movePin(self, key, step):
        self._change_list(self._move_pin, key, step)

    def _move_pin(self, key, step):
        self.catalog.preferences.move_pin(key, step)
        self.catalog.preferences.save()

    @Slot()
    def openSearch(self):
        self._open_keyboard("search", "Buscar jogos e programas")

    def _search(self, text):
        found = []
        for app in self.catalog.apps.values():
            if app.hidden and not app.pinned:
                continue
            if search.matches(text, app.name):
                found.append(self._app_item(app))
            if app.library or self.console_hub.supports(app):
                found += [self._game_item(game) for game in self.catalog.games(app) if search.matches(text, game.name)]
        return sorted(found, key=lambda item: search.order(text, item["name"]))

    @Property("QVariantList", notify=groupsChanged)
    def hiddenItems(self):
        return self.catalog.hidden_items()

    @Property("QVariantList", notify=windowsChanged)
    def openWindows(self):
        return self._open_windows

    def _windows_listed(self, windows):
        windows = self._without_streaming(windows)
        self.window_details = windows
        self._tuck_music_away()
        self._follow_windows()
        self._place_new_full_screen()
        self._uncover(next((window for window in windows if window["active"] and not window["minimized"]), None))
        listed = []
        for window in windows:
            app = self.catalog.match_window(window["desktopFile"], window["windowClass"])
            listed.append({
                "id": window["id"],
                "name": app.name if app else window["caption"] or window["windowClass"],
                "detail": window["caption"] if app else "",
                "icon": app.icon if app else window["windowClass"],
                **(artwork.for_app(app) if app else {}),
            })
        listed.sort(key=lambda window: (window["name"].lower(), window["id"]))
        if listed != self._open_windows:
            self._open_windows = listed
            self.windowsChanged.emit()

    def _without_streaming(self, windows):
        player = self.streaming.player
        own = [
            window for window in windows
            if window["windowClass"].lower() == WINDOW_CLASS or (player and player.owns(window))
        ]
        previous, self.streaming_window = self.streaming_window, own[-1]["id"] if own else None
        if player and hasattr(player, "window_changed"):
            player.window_changed(bool(own))
        replaced = player and player.keeps_place and player.is_ready and self._view == HIDDEN
        if (self.streaming.signing_in or replaced) and self.streaming_window and self.streaming_window != previous:
            self._place_streaming()
        return [window for window in windows if window not in own]

    def _place_streaming(self):
        if self.streaming_window:
            self.windows.focus(self.streaming_window, self.screen.name() if self.screen else "")

    @Property(QObject, constant=True)
    def console(self):
        return self.console_hub

    @Slot(str)
    def configureEmulator(self, app_id):
        app = self.catalog.apps.get(app_id)
        if app and self.console_hub.supports(app):
            self.open_console(app, in_settings=True)

    def open_console(self, app, in_settings=False):
        if not self.console_hub.plays(app):
            if self.streaming.service:
                self.streaming.close()
            self.current = None
            self.foreign_title = ""
        self.sound.emit("abrir")
        self.console_hub.open(app, in_settings)
        self._set_view(CONSOLE)

    @Slot()
    def leaveConsole(self):
        self._set_view(PAUSE if self.console_hub.waits else MENU)

    @Slot()
    def searchConsole(self):
        self.type_for_console("console_search", f"Buscar em {self.console_hub.console.title}", "")

    def type_for_console(self, target, title, text):
        self._open_keyboard(target, title, text=text)

    def show_console_pause(self):
        if self._view == HIDDEN and self.console_hub.session:
            self._set_view(PAUSE)

    def hide_console_pause(self, mouse=False):
        self.mode = MOUSE if mouse else PAD
        self._set_view(HIDDEN)

    @Slot()
    def continueGame(self):
        self.hide_console_pause()

    def is_followed(self, app):
        return self._view == HIDDEN and self.followed_app is app

    def is_full_screen(self, app):
        return any(window["fullScreen"] and self._belongs_to_session(window, app) for window in self.window_details)

    def has_window(self, app):
        return any(self._belongs_to_session(window, app) for window in self.window_details)

    def _belongs_to_session(self, window, app):
        return self._belongs(window, app) or (self.followed_app is app and window["id"] in self.followed)

    def spawn_console_game(self, app, path, name, command, picture, full_screen):
        self._prepare_game(app, path, name)
        self.mode = PAD if full_screen else MOUSE
        self._spawn(app, command, name, picture)
        self.console_hub.started(self.loading_process)

    def spawn_console_original(self, app):
        self._use(app)
        self.mode = MOUSE
        self.launch_key, self.launch_name = app.id, app.name
        self.launched_at = time.monotonic()
        self._spawn(app)
        self.console_hub.started(self.loading_process)

    def save_preferences(self):
        try:
            self.catalog.preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)

    def _view_after(self, app):
        session = self.console_hub.session
        if not session or session.app is not app:
            return MENU
        self.console_hub.ended()
        if not session.from_console:
            return MENU
        self.console_hub.open(app)
        return CONSOLE

    def _open_service(self, app):
        self._unfollow()
        self.sound.emit("abrir")
        self.streaming_app = app
        self.current = None
        self.foreign_title = ""
        self.streaming.stop_player()
        self.streaming.open_service(app.service)
        self._set_view(STREAMING)
        self.streaming.offer_extension()

    def _player_loading(self, item):
        self.current = None
        self.foreign_title = item["title"]
        self._loading = {"name": item["title"], "icon": self.streaming_app.icon, "hero": item.get("hero") or item["picture"]}
        self._loading_help = False
        self._set_view(LOADING)

    def _player_ready(self):
        self.mode = PAD if self.streaming.player.uses_pad else MOUSE
        self.playing_since = time.monotonic()
        self.usage.opened(self.streaming_app.id, self.streaming_app.name)
        self._place_streaming()
        if self._view == LOADING:
            self._set_view(HIDDEN)

    def _player_changed(self):
        player = self.streaming.player
        if player and player.is_ready and self.foreign_title != player.title:
            self.foreign_title = player.title
            self.stateChanged.emit()

    def _player_closed(self):
        self.foreign_title = ""
        if self.playing_since is not None:
            self.usage.add(self.streaming_app.id, time.monotonic() - self.playing_since)
            self.usage.save()
            self.playing_since = None
        if self._view in (HIDDEN, LOADING, CLOSING) and self.streaming.service and not self._leaving:
            self._set_view(STREAMING)

    def _sign_in_started(self, title):
        self.current = None
        self.foreign_title = title
        self.mode = MOUSE
        self._set_view(HIDDEN)
        if not self.streaming.guide:
            self.toast.emit(
                self.streaming_app.icon, f"Aperte {self._button_text(['guide'])} quando terminar", self.foreign_title)

    def _sign_in_ended(self):
        self.foreign_title = ""
        self._set_view(STREAMING)

    @Slot()
    def leaveService(self):
        self.streaming.leave()
        self._set_view(MENU)

    @Slot()
    def searchService(self):
        self._open_keyboard("streaming", f"Buscar em {self.streaming_app.name}")

    @Property(str, notify=groupsChanged)
    def musicIcon(self):
        app = self.catalog.music_app()
        return app.icon if app else ""

    @Slot()
    def openMusic(self):
        if self.streaming.service:
            self.streaming.close()
        self.sound.emit("abrir")
        self.music.open()
        self._set_view(MUSIC)

    def _music_accepted(self):
        app = self.catalog.music_app()
        return bool(app) and app.id in self.catalog.preferences.accepted

    @Property("QVariantMap", notify=noticeChanged)
    def notice(self):
        return self._notice

    def _set_notice(self, notice):
        if notice != self._notice:
            self._notice = notice
            self.noticeChanged.emit()

    def _notice_for(self, app):
        service = SERVICES.get(app.service)
        missing = service.missing if service and not service.executable() else ""
        if not missing and app.id in self.catalog.preferences.accepted:
            return {}
        return {
            "id": app.id, "name": app.name, "icon": app.icon, "missing": missing,
            "lines": list(service.notice) if service else self._music_notice(),
        }

    @staticmethod
    def _music_notice():
        folder = str(music_library.cache_folder()).replace(str(Path.home()), "~", 1)
        return [
            "Usa o programa do Spotify que está instalado no computador e a conta que já está aberta nele.",
            f"Precisa da sua permissão para ler a pasta {folder}, onde o Spotify guarda suas playlists.",
            "A pasta só é lida: nada é alterado, e as playlists não são enviadas para nenhum lugar.",
            "As capas das músicas são baixadas do próprio Spotify.",
        ]

    @Slot()
    def acceptNotice(self):
        app = self.catalog.apps.get(self._notice.get("id"))
        if not app or self._notice["missing"]:
            return
        self._set_notice({})
        self.catalog.preferences.accepted.append(app.id)
        try:
            self.catalog.preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
        self.launch(app.id)

    @Property(bool, notify=openingChanged)
    def opening(self):
        return self._opening

    @Property("QVariantList", constant=True)
    def openingItems(self):
        listed = dict(self.catalog.groups(self.usage))
        installed = [
            [self._opening_item(entry) for entry in listed.get(name, ()) if entry.id not in SERVICES] for name in OPENING_GROUPS
        ]
        installed = [[item for item in items if item["cover"]] or items for items in installed if items]
        if self.catalog.preferences.opening == "sorteio" and installed:
            pool = random.choice([*installed, sum(installed, [])])
            return random.sample(pool, min(OPENING_LIMIT, len(pool)))
        return [items[0] for items in installed]

    @staticmethod
    def _opening_item(entry):
        if isinstance(entry, Game):
            return {"icon": OPENING_GAME, "cover": entry.cover}
        return {"icon": entry.icon, "cover": artwork.for_app(entry).get("cover", "")}

    @Slot()
    def finishOpening(self):
        if self._opening:
            self._opening = False
            self.openingChanged.emit()
            self.games_hint.start()

    @Property(bool, notify=introducingChanged)
    def introducing(self):
        return not self.catalog.preferences.introduced

    @Property("QVariantList", constant=True)
    def introducedGroups(self):
        return INTRODUCED_GROUPS

    @Property("QVariantList", notify=groupsChanged)
    def introducedApps(self):
        services = [{"name": service.name, "icon": service.icon} for service in SERVICES.values()]
        return services + [{"name": "Spotify", "icon": self.musicIcon or "spotify"}]

    @Slot()
    def finishIntroduction(self):
        self.catalog.preferences.introduced = True
        self.introducingChanged.emit()
        try:
            self.catalog.preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
        self.games_hint.start()

    def _announce_games(self):
        preferences = self.catalog.preferences
        if self._view != MENU or self._opening or self.introducing or preferences.games_announced:
            return
        owners = [app for app in self.catalog.libraries() if self.catalog.games(app)]
        if not owners:
            return
        names = [name for name, present in (
            ("dos emuladores", any(app.id != RECOMP_LAUNCHER for app in owners)),
            ("do RecompLauncher", any(app.id == RECOMP_LAUNCHER for app in owners)),
        ) if present]
        preferences.games_announced = True
        try:
            preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
            return
        self.hint.emit(
            "input-gaming", "Abra as Configurações e habilite para abrir direto", f"Jogos {' e '.join(names)}",
        )

    @Slot()
    def dismissNotice(self):
        self._set_notice({})

    @Slot()
    def leaveMusic(self):
        self._set_view(MENU)

    @Slot()
    def openMusicProgram(self):
        self.music_started = None
        app = self.catalog.music_app()
        if app:
            self._launch_program(app)

    def _start_music(self):
        app = self.catalog.music_app()
        if not app or self._music_is_starting():
            return
        try:
            self._start_process(app)
        except OSError as error:
            self._warn(f"Não foi possível abrir {app.name}", error.strerror)
            return
        self.music_started = time.monotonic()
        self.toast.emit(app.icon, "Abrindo o Spotify", "A música começa em instantes")

    def _music_is_starting(self):
        return self.music_started is not None and time.monotonic() - self.music_started < MUSIC_START_LIMIT

    def _tuck_music_away(self):
        if not self._music_is_starting():
            return
        app = self.catalog.music_app()
        for window in self.window_details:
            if self._belongs(window, app) and not window["minimized"]:
                self.windows.minimize(window["id"])

    def _belongs(self, window, app):
        return bool(app and {window["windowClass"].lower(), window["desktopFile"].lower()} & app.window_keys)

    def _learn_window(self, app, window_id):
        window = next((window for window in self.window_details if window["id"] == window_id), None)
        if app and app.game and window:
            app.window_keys |= {window["windowClass"].lower(), window["desktopFile"].lower()} - {"", RECOMP_LAUNCHER}

    def _game_process_alive(self):
        game = self.followed_app and self.followed_app.game
        return bool(game and self.loading_process and self.loading_process.poll() is None)

    def _follow(self, app, window_id=None):
        self.return_check.stop()
        self.pending_follow = None
        self.followed_app = app
        self.followed = {window["id"] for window in self.window_details if self._belongs(window, app)}
        if window_id:
            self.followed.add(window_id)
            self._learn_window(app, window_id)
        self.opened_app = app
        self.opened_windows = set(self.followed)
        self.away_since = None
        self.was_fullscreen = False
        self.fullscreen_left_at = None
        self._track(app, window_id)

    def _unfollow(self):
        self.return_check.stop()
        self.pending_follow = None
        self.followed_app = None
        self.followed = set()

    def _track(self, app, window_id):
        key = self.launch_key
        if not key or not app or key.partition("|")[0] != app.id:
            return
        self.launch_key = None
        if key in self.tracked:
            return
        self._count_usage()
        self.tracked = {name: entry for name, entry in self.tracked.items() if entry["app"] is not app}
        self.tracked[key] = {"app": app, "window": window_id, "since": time.monotonic()}
        self.usage.opened(key, self.launch_name)

    def _count_usage(self):
        now = time.monotonic()
        for key, entry in list(self.tracked.items()):
            self.usage.add(key, now - entry["since"])
            entry["since"] = now
            if not any(self._belongs(window, entry["app"]) or window["id"] == entry["window"] for window in self.window_details):
                del self.tracked[key]
        if self.tracked:
            self.usage.save()

    def _is_fresh(self, window):
        return window["id"] not in self.windows_before_launch

    def _is_game_store(self, window):
        return bool(self.followed_app and self.followed_app.steam_game and window["windowClass"].lower() == "steam")

    def _left_big_picture(self, now):
        if not self.followed_app or not self.followed_app.native:
            return False
        visible = [
            window for window in self.window_details
            if not window["minimized"] and (window["id"] in self.followed or self._is_fresh(window))
        ]
        if any(window["fullScreen"] for window in visible):
            self.was_fullscreen = True
            self.fullscreen_left_at = None
        elif self.was_fullscreen and visible and self.fullscreen_left_at is None:
            self.fullscreen_left_at = now
        return self.fullscreen_left_at is not None

    def _follow_windows(self):
        if self.pending_follow and self._view != LOADING:
            targets = self._loading_targets()
            if targets:
                self._follow(self.pending_follow, targets[-1]["id"])
        if not self.followed or self.return_check.isActive():
            return
        self.followed |= {window["id"] for window in self.window_details if self._belongs(window, self.followed_app)}
        self.opened_windows |= self.followed
        now = time.monotonic()
        shown = any(window["id"] in self.followed and not window["minimized"] for window in self.window_details)
        if not shown or self._left_big_picture(now):
            if self.away_since and now - self.away_since > AWAY_AFTER:
                self._unfollow()
            else:
                self.followed_closed_at = now
                self.return_check.start()
            return
        active = next((window for window in self.window_details if window["active"]), None)
        if active is None or active["id"] in self.followed or self._is_fresh(active):
            self.away_since = None
        elif self.away_since is None:
            self.away_since = now

    def _follow_open(self, app, window_id=None):
        self.loading_process = None
        self.windows_before_launch = {window["id"] for window in self.window_details}
        self._follow(app, window_id)

    def _may_swap_window(self):
        if time.monotonic() - self.launched_at > LAUNCH_GRACE:
            return False
        running = self.loading_process and self.loading_process.poll() is None
        return bool(running or (self.followed_app and self.followed_app.steam_game))

    def _return_wait(self):
        if self.fullscreen_left_at is not None:
            return BIG_PICTURE_LEFT_WAIT
        if any(window["id"] in self.followed for window in self.window_details):
            return HIDDEN_WINDOW_WAIT
        return RETURN_SWAP_WAIT if self._may_swap_window() or self._game_process_alive() else RETURN_SETTLE

    def _return_successor(self):
        candidates = [
            window for window in self.window_details
            if not window["minimized"] and not self._is_game_store(window)
            and (self._belongs(window, self.followed_app) or (window["active"] and self._is_fresh(window)))
        ]
        if self.fullscreen_left_at is not None:
            candidates = [window for window in candidates if window["fullScreen"]]
        return next(iter(candidates), None)

    def _check_return(self):
        successor = self._return_successor()
        if successor:
            self._follow(self.followed_app, successor["id"])
            return
        if time.monotonic() - self.followed_closed_at < self._return_wait():
            return
        self.returned_app = self.followed_app
        self.returned_at = time.monotonic()
        self._unfollow()
        self._count_usage()
        self.windows.minimize_all()
        returning = self._view_after(self.returned_app)
        if self._view not in (MENU, LOADING, CONSOLE) and not (self._view == KEYBOARD and self.keyboard_return == CONSOLE):
            self._set_view(returning)

    def _uncover(self, window):
        recent = self.returned_at is not None and time.monotonic() - self.returned_at < COVERED_WINDOW_LIMIT
        if self._view not in (MENU, CONSOLE) or not recent or not window or not window["fullScreen"] or not self._is_fresh(window):
            return
        self.returned_at = None
        self._follow(self.returned_app, window["id"])
        self._set_view(HIDDEN)

    def _show_loading(self, app, name, picture=None):
        self._unfollow()
        self.returned_at = None
        self.pending_follow = app
        self.sound.emit("abrir")
        self._loading = {"name": name, "icon": app.icon, **(picture or artwork.for_app(app))}
        self._loading_help = False
        self.loading_app = app
        self.loading_process = None
        self.loading_started = time.monotonic()
        self.loading_first_window = None
        self.loading_ready = None
        self._prepare_repeat(app)
        self.windows_before_launch = {window["id"] for window in self.window_details}
        self._set_view(LOADING)
        self.loading_check.start()

    def _prepare_repeat(self, app):
        self.repeat_check.stop()
        self.repeat_app = None
        self.reopening = False
        already_open = any(self._belongs(window, app) for window in self.window_details)
        if app.native and app.native.repeat_when_loaded and not already_open:
            self.repeat_app = app
            self.repeat_stale = recomp.catalog_is_stale()
            self.reopened = False
            self._watch_startup()

    def _watch_startup(self):
        self.repeat_position = recomp.trail_position()
        self.repeat_catalog = recomp.catalog_time()
        self.repeat_started = time.monotonic()
        self.repeat_signal = None
        self.repeat_done = None
        self.repeat_check.start()

    def _check_repeat(self):
        now = time.monotonic()
        if not self.reopened and self._view == LOADING and recomp.catalog_time() != self.repeat_catalog:
            self._reopen(now)
            return
        if self.repeat_signal is None and recomp.gave_up_on_site(self.repeat_position):
            self.repeat_signal = now
        signalled = self.repeat_signal is not None and now - self.repeat_signal >= REPEAT_AFTER_SIGNAL
        if not signalled and now - self.repeat_started < REPEAT_LIMIT:
            return
        self.repeat_check.stop()
        if any(self._belongs(window, self.repeat_app) for window in self.window_details):
            self.repeat_process = self._start_process(self.repeat_app)
            self.repeat_done = now

    def _reopen(self, now):
        if self.repeat_signal is None:
            self.repeat_signal = now
        if now - self.repeat_signal < REPEAT_AFTER_SIGNAL:
            return
        self.reopening = True
        if self.loading_process.poll() is None:
            self.loading_process.terminate()
            return
        self.reopening = False
        self.reopened = True
        self.repeat_stale = False
        self.loading_process = self._start_process(self.repeat_app)
        self._watch_startup()

    def _waits_repeat(self, now):
        if not self.repeat_app:
            return False
        if self.repeat_done is not None:
            return now - self.repeat_done < REPEAT_SETTLE
        return self.repeat_stale or self.reopening or now - self.loading_ready < BIG_PICTURE_SETTLE

    def _loading_targets(self):
        app = self.loading_app
        fresh = [
            window for window in self.window_details
            if window["id"] not in self.windows_before_launch and window["windowClass"].lower() != WINE_SETUP
        ]
        if app.steam_game:
            return [window for window in fresh if window["windowClass"].lower() != "steam"]
        if app.game:
            return [window for window in fresh if window["windowClass"].lower() != RECOMP_LAUNCHER] or fresh
        if self.console_hub.plays(app):
            return [window for window in self.window_details if window in fresh or (self._belongs(window, app) and window["fullScreen"])]
        if app.native or app.library:
            return [
                window for window in self.window_details
                if self._belongs(window, app)
                and (window in fresh or window["fullScreen"])
            ]
        return fresh

    def _loading_window(self, now):
        targets = self._loading_targets()
        if not targets:
            return None
        if self.loading_first_window is None:
            self.loading_first_window = now
        full = next((window for window in targets if window["fullScreen"]), None)
        waits_for_fullscreen = self.loading_app.native or self.loading_app.library or self.console_hub.plays(self.loading_app)
        if full or not waits_for_fullscreen or now - self.loading_first_window > LOADING_FULLSCREEN_WAIT:
            return full or targets[-1]
        return None

    def _check_loading(self):
        if self._view != LOADING:
            self.loading_check.stop()
            return
        now = time.monotonic()
        elapsed = now - self.loading_started
        window = self._loading_window(now)
        if window:
            self.loading_ready = self.loading_ready or now
            if now - self.loading_ready >= LOADING_SETTLE and not self._waits_repeat(now) \
                    and elapsed >= LOADING_MINIMUM:
                self._reveal(window)
            return
        self.loading_ready = None
        failed = not self.reopening and self.loading_process and self.loading_process.poll()
        if failed and self.loading_first_window is None:
            self._abandon_loading("O programa fechou antes de abrir a tela")
        elif elapsed > LOADING_LIMIT:
            self._abandon_loading("O programa demorou demais para abrir")
        elif elapsed > LOADING_HELP_AFTER and not self._loading_help:
            self._loading_help = True
            self.stateChanged.emit()

    @staticmethod
    def _is_emulator(app):
        return app.id != RECOMP_LAUNCHER and bool(app.library or scanner.emulator_key(app.id, app.command))

    def _plays_as_emulator(self, app):
        return self._is_emulator(app) or app.category == EMULATORS

    def _screen_for(self, app):
        chosen = self.catalog.preferences.monitor
        if chosen or not app or not self._is_emulator(app):
            return chosen
        return self.screen.name() if self.screen else ""

    def _place_new_full_screen(self):
        app = self.followed_app
        if self._view != HIDDEN or not app or not self._is_emulator(app):
            return
        for window in self.window_details:
            if window["active"] and window["fullScreen"] and window["id"] in self.followed - self.screened:
                self.screened.add(window["id"])
                self.windows.focus(window["id"], self._screen_for(app))

    def _place(self, window_id, app):
        monitor = self._screen_for(app)
        self.placed_window = window_id if monitor else None
        self.windows.focus(window_id, monitor)

    @Slot()
    def interfaceHidden(self):
        if self.placed_window:
            QTimer.singleShot(PLACE_DELAY, self._place_again)

    def _place_again(self):
        window_id, self.placed_window = self.placed_window, None
        if window_id in self.followed:
            self.windows.focus(window_id, self._screen_for(self.followed_app))

    def _reveal(self, window):
        self.loading_check.stop()
        if self._plays_as_emulator(self.loading_app):
            QTimer.singleShot(PS2_HINT_DELAY, self._announce_game_menu)
        self._place(window["id"], self.loading_app)
        self._follow(self.loading_app, window["id"])
        self._set_view(HIDDEN)
        self.console_hub.revealed()

    def _abandon_loading(self, reason):
        name = self._loading["name"]
        self.launch_key = None
        self._set_view(self._view_after(self.loading_app))
        self._warn(name, reason)

    @Property("QVariantList", constant=True)
    def categories(self):
        return CHOOSABLE

    @Property("QVariantMap", notify=viewChanged)
    def loading(self):
        return self._loading

    @Property(bool, notify=stateChanged)
    def loadingHelp(self):
        return self._loading_help

    @Property(bool, notify=leavingChanged)
    def leaving(self):
        return self._leaving

    @Property("QVariantMap", notify=viewChanged)
    def keyboard(self):
        return self._keyboard

    @Property("QVariantMap", notify=stateChanged)
    def labels(self):
        return self.pads.labels()

    @Property("QVariantMap", notify=stateChanged)
    def symbols(self):
        return symbols(self.pads.labels())

    @Property(bool, notify=stateChanged)
    def padConnected(self):
        return bool(self.pads.pads)

    @Property(str, notify=stateChanged)
    def currentName(self):
        return self.current.name if self.current else self.foreign_title

    @Property(str, notify=stateChanged)
    def modeName(self):
        return self.mode

    def _owner(self):
        if self._view:
            return "ui"
        if self.mode == MOUSE:
            return "mouse"
        return "player" if self.streaming.player else "native"

    def _sync(self):
        owner = self._owner()
        native = owner == "native"
        restore = self._restore_guide if native and self._needs_guide_restore() else None
        self.pads.set_grab(not native, restore)
        if owner != "mouse":
            self.output.release_all()
        self.stateChanged.emit()

    def _needs_guide_restore(self):
        return self.restore_guide and self.current and self.current.native

    def _restore_guide(self, pad):
        if self.restore_guide:
            self.restore_guide = False
            pad.press_guide()

    def _set_view(self, view):
        if view != HIDDEN and self._in_tray:
            self._leave_tray()
        if view == MENU and self._view != MENU:
            self.catalog.reload()
            self._fill_shelves()
            self.groupsChanged.emit()
            self.bug_sender.check_account()
            self.bugsChanged.emit()
            if not self.catalog.preferences.games_announced:
                self.games_hint.start()
        if view != self._view:
            self.displays.refresh()
        if view != MENU:
            self.finishOpening()
        self._view = view
        self.music.watch(view in (MENU, MUSIC) and self._music_accepted())
        self._stop_repeat()
        self.viewChanged.emit()
        self._sync()
        if view == HIDDEN:
            self.console_hub.shown_again()

    def _labels_changed(self):
        self.stateChanged.emit()
        self.settingsChanged.emit()

    def _pads_changed(self):
        self._stop_repeat()
        self.output.release_all()
        self.guide_hold.stop()
        self._sync()
        self.settingsChanged.emit()
        self._adopt_guide()

    def _official_pad(self):
        return any(pad.official for pad in self.pads.pads)

    def _adopt_guide(self):
        preferences = self.catalog.preferences
        if self.introducing or preferences.guide_use or not self._official_pad():
            return
        if self._change_setting("guide_use", GUIDE_OPENS, quiet=True):
            self._release_guide()
            self.hint.emit("input-gaming", f"{self._button_text(['guide'])} agora abre o SofaDeck", "Mude em Configurações, na seção Controle")

    def _release_guide(self):
        self.rivals_waiting = not rivals.sync(self.catalog.preferences.guide_opens)
        self.settingsChanged.emit()

    def _pressed(self, name):
        if self.capturing:
            if name not in TRIGGERS:
                self.captured.append(name)
                self.captureChanged.emit()
            return
        if name == "guide":
            if self._guide_may_close():
                self.guide_hold.start()
            else:
                self._use_guide()
            return
        if self._in_tray:
            return
        self._watch_close(name)
        toggle = set(self.catalog.preferences.mode_shortcut)
        if name in toggle and toggle <= self.pads.held():
            if self.toggle_armed and not self._view:
                self.toggle_mode()
            self.toggle_armed = False
            return
        if name == FULL_SCREEN_PRESSED and FULL_SCREEN_HELD in self.pads.held() and self._site_on_screen():
            self.output.tap(e.KEY_F11)
            return
        if self._asks_ps2_menu(name):
            self.ps2_menu.start()
            return
        self._route(name)

    def _guide_may_close(self):
        pad = self.pads.current()
        return self.catalog.preferences.guide_use == GUIDE_OPENS_AND_CLOSES and bool(pad) and pad.official

    def _use_guide(self):
        if self._in_tray:
            self.show_menu()
            return
        if self.streaming.signing_in and not self._view:
            self.streaming.finish_sign_in()
            return
        if self._owner() == "native" and self.current and self.current.native:
            self.restore_guide = self.current.native.guide_toggles_mode
        self.toggle_menu()

    def _site_on_screen(self):
        playing = self.streaming.player and not self.streaming.service.local
        return not self._view and bool(self.streaming_window) and bool(self.streaming.signing_in or playing)

    @staticmethod
    def _is_ps2(app):
        return bool(app) and scanner.emulator_key(app.id, app.command) == pcsx2.ID

    def _asks_ps2_menu(self, name):
        wanted = set(self.catalog.preferences.ps2_menu_shortcut)
        pressed = name in wanted and wanted <= self.pads.held()
        return pressed and self._view == HIDDEN and bool(self.followed_app) and self._plays_as_emulator(self.followed_app)

    def _has_game_menu(self, app):
        return self._is_ps2(app) or self.console_hub.plays(app)

    def _open_ps2_menu(self):
        if self._view == HIDDEN and self.console_hub.plays(self.followed_app):
            self.console_hub.pause()
            return
        if self._view != HIDDEN or not self.followed_app:
            return
        if not self._is_ps2(self.followed_app):
            self._warn(*self._without_game_menu(self.followed_app))
            return
        keys = pcsx2.menu_keys()
        if keys:
            for key in keys:
                self.output.key(key, True)
            QTimer.singleShot(PS2_KEY_HOLD, lambda: self._release_keys(keys))
        else:
            self._warn("O menu do PCSX2 está sem tecla", "Nos atalhos do PCSX2, escolha uma tecla para abrir o menu de pausa")

    def _release_keys(self, keys):
        for key in reversed(keys):
            self.output.key(key, False)

    def _without_game_menu(self, app):
        close = self._button_text(self.catalog.preferences.close_shortcut)
        leave = f"Para fechar, segure {close}" if close else ""
        name = app.name.partition(" (")[0]
        if self.console_hub.supports(app):
            return "O menu rápido só funciona nos jogos abertos pelo SofaDeck", leave
        return f"O {name} não suporta o menu rápido do jogo", leave

    def _announce_game_menu(self):
        app, shortcut = self.followed_app, self.catalog.preferences.ps2_menu_shortcut
        session = self.console_hub.session
        if self._view != HIDDEN or not app or not shortcut or (session and session.app is app and session.tip):
            return
        if self._has_game_menu(app):
            self.hint.emit(app.icon, f"{self._button_text(shortcut)} abre o menu rápido do jogo", "Salve, carregue ou feche o jogo")
        else:
            self.hint.emit(app.icon, *self._without_game_menu(app))

    def _watch_close(self, name):
        wanted = set(self.catalog.preferences.close_shortcut)
        if name in wanted and wanted <= self.pads.held():
            self.close_hold.start()

    @Property("QVariantMap", notify=viewChanged)
    def closeQuestion(self):
        return self._close_question

    def _ask_to_close(self):
        if self._view == CLOSING:
            return
        if self.streaming.signing_in:
            self.streaming.finish_sign_in()
            return
        app = self.streaming_app if self.streaming.player else self._open_program()[0]
        if not app:
            self._warn("Nenhum programa aberto pelo SofaDeck")
            return
        self.close_over = self._view
        self._close_question = {"name": app.name, "icon": app.icon, "overGame": self._view == HIDDEN}
        self.loading_check.stop()
        self._set_view(CLOSING)

    @Slot()
    def cancelClose(self):
        self._set_view(self.close_over)
        if self.close_over == LOADING:
            self.loading_check.start()

    @Slot()
    def confirmClose(self):
        self._set_view(self.close_over)
        self.close_opened(insist=True)

    def _open_program(self):
        loading = self._view == LOADING
        app = self.loading_app if loading else self.opened_app
        windows = [
            window for window in self.window_details
            if (loading and self._is_fresh(window)) or window["id"] in self.opened_windows or self._belongs(window, app)
        ]
        process = self.loading_process if loading else None
        return (app if windows or process else None), windows, process

    def close_opened(self, insist=False):
        self._stop_repeat()
        if self.streaming.player:
            self.streaming.stop_player()
            if self._view == MENU:
                self._set_view(STREAMING)
            return
        app, windows, process = self._open_program()
        if not app:
            self._warn("Nenhum programa aberto pelo SofaDeck")
            return
        self.repeat_check.stop()
        self.loading_check.stop()
        self._unfollow()
        self._count_usage()
        self.launch_key = None
        self.returned_at = None
        self._start_closing(windows, app.name, app.icon, process, True, insist)
        self.windows.close_all([window["id"] for window in windows])
        self._signal_group(process, signal.SIGTERM)
        self.current = None
        self.foreign_title = ""
        self._set_view(self._view_after(app))

    def _start_closing(self, windows, name, icon, process=None, announced=False, insist=False):
        self.closing = {
            "windows": {window["id"] for window in windows}, "pids": {window["pid"] for window in windows},
            "known": {window["id"] for window in self.window_details}, "process": process,
            "since": time.monotonic(), "name": name, "icon": icon, "announced": announced, "forced": False,
            "insist": insist,
        }
        self.close_check.start()

    def _finish_closing(self):
        self.close_check.stop()
        if self.closing["announced"]:
            self.toast.emit(self.closing["icon"], "Programa fechado", self.closing["name"])

    @staticmethod
    def _signal_group(process, number):
        if process and process.poll() is None:
            try:
                os.killpg(process.pid, number)
            except ProcessLookupError:
                pass

    def _still_open(self):
        closing = self.closing
        return [
            window for window in self.window_details if window["id"] in closing["windows"]
            or (window["pid"] in closing["pids"] and window["id"] not in closing["known"])
        ]

    def _closable_pids(self):
        remaining = self._still_open()
        kept = {window["id"] for window in remaining}
        shared = {window["pid"] for window in self.window_details if window["id"] not in kept}
        return {pid for pid in {window["pid"] for window in remaining} - shared if pid > 1}

    def _check_closing(self):
        process = self.closing["process"]
        running = process and process.poll() is None
        if not running and not self._still_open():
            self._finish_closing()
            return
        if time.monotonic() - self.closing["since"] < CLOSE_LIMIT:
            return
        if self.closing["forced"]:
            self.close_check.stop()
            self._warn("Não foi possível fechar", self.closing["name"])
        elif self.closing["insist"] and (running or self._closable_pids()):
            self.forceClose()
        elif self._view == HIDDEN or not (running or self._closable_pids()):
            self.close_check.stop()
        elif self._view in (MENU, CONSOLE):
            self.close_check.stop()
            self.closeUnfinished.emit(self.closing["name"])

    @Slot()
    def forceClose(self):
        self.closing.update(forced=True, announced=True, since=time.monotonic())
        self._signal_group(self.closing["process"], signal.SIGKILL)
        for pid in self._closable_pids():
            try:
                os.kill(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        self.close_check.start()

    def _route(self, name):
        owner = self._owner()
        self.routes[name] = owner
        if owner == "ui":
            if name != "start" or self._view == KEYBOARD or self.introducing:
                self._play(name)
                self.action.emit(name)
            self._start_repeat(name)
        elif owner == "mouse":
            if name in MOUSE_BUTTONS:
                self.output.key(MOUSE_BUTTONS[name], True)
            elif name == "north":
                self._open_keyboard("mouse", "Digitar no programa", not self.streaming.signing_in)
        elif owner == "player":
            self._player_button(name)

    def _player_button(self, name):
        if name == "back" and not self.streaming.player.handles_back:
            self.streaming.stop_player()
        else:
            self.streaming.player.press(name)
            self._start_repeat(name)

    def _play(self, name):
        if name in SOUNDS and self._view not in (LOADING, HIDDEN):
            self.sound.emit(SOUNDS[name])

    def _released(self, name):
        if self.capturing:
            if self.captured and not self.pads.held():
                self._finish_capture()
            return
        if name == "guide" and self.guide_hold.isActive():
            self.guide_hold.stop()
            self._use_guide()
        if name in self.catalog.preferences.close_shortcut:
            self.close_hold.stop()
        if name in self.repeating:
            self._stop_repeat()
        toggle = set(self.catalog.preferences.mode_shortcut)
        if name in toggle and not toggle & self.pads.held():
            self.toggle_armed = True
        if self.routes.pop(name, None) == "mouse" and name in MOUSE_BUTTONS:
            code = MOUSE_BUTTONS[name]
            if code in self.output.down:
                self.output.key(code, False)

    def _start_repeat(self, name):
        if name in DIRECTIONS or (name in REPEATED and self._view == KEYBOARD):
            self.repeating.append(name)
            self.repeat.start(REPEAT_DELAY)

    def _stop_repeat(self):
        self.repeat.stop()
        self.repeating.clear()

    def _repeat(self):
        if not self.repeating:
            return
        self.repeat.setInterval(REPEAT_INTERVAL)
        name = self.repeating[0]
        if self._owner() == "ui":
            self._play(name)
            self.action.emit(name)
        elif self._owner() == "player":
            self.streaming.player.press(name)

    def _tick(self):
        now = time.monotonic()
        seconds = min(now - self.last_frame, 0.05)
        self.last_frame = now
        owner = self._owner()
        if owner == "native" or not self.pads.pads:
            return
        axes = self.pads.axes()
        if owner == "mouse":
            self.output.move(axes["lx"], axes["ly"], seconds)
            self.output.scroll(axes["rx"], axes["ry"], seconds)
            return
        if self.capturing:
            return
        if self.catalog.preferences.stick:
            self._stick_as_direction()

    def _stick_as_direction(self):
        direction = self.pads.stick_direction()
        if direction == self.stick_direction:
            return
        previous, self.stick_direction = self.stick_direction, direction
        if previous:
            self._released(previous)
        if direction:
            self._route(direction)

    def _open_keyboard(self, target, title, submits=True, text=""):
        self.keyboard_target = target
        self.keyboard_return = self._view
        self._keyboard = {"title": title, "submits": submits, "text": text}
        self._set_view(KEYBOARD)

    @Slot(str, bool)
    def submitText(self, text, submit):
        target = self.keyboard_target
        if target == "search":
            self._set_view(MENU)
            if text.strip():
                self.searched.emit(text.strip(), self._search(text))
            return
        if target == "streaming":
            self._set_view(STREAMING)
            if text.strip():
                self.streaming.search(text.strip())
            return
        if target in ("console", "console_search"):
            self._set_view(CONSOLE)
            (self.console_hub.receive if target == "console" else self.console_hub.filter_games)(text)
            return
        if target in ("account_name", "account_key"):
            self._set_view(MENU)
            if target == "account_key":
                self._receive_key(text)
                return
            if text.strip():
                self.retro.set_name(text)
            self._continue_account()
            return
        self._set_view(HIDDEN)
        if text and not self.output.paste(text, submit and self._keyboard["submits"]):
            self._warn("Não foi possível colar o texto")
        elif text:
            self.streaming.text_inserted()

    @Slot()
    def cancelKeyboard(self):
        self._set_view(self.keyboard_return)
        if self.keyboard_target in ("account_name", "account_key"):
            self.accountRequested.emit()

    @Slot()
    def hide(self):
        if self._view == LOADING and self.streaming.player:
            self.streaming.stop_player()
            return
        if self._view == MENU and not self.current and not self.foreign_title:
            return
        self._set_view(HIDDEN)

    @Slot()
    def toggle_menu(self):
        if self._view == MENU:
            self.hide()
        else:
            if self.streaming.player:
                self.streaming.player.pause()
            self._set_view(MENU)

    def show_menu(self):
        if self._view != MENU:
            self._set_view(MENU)

    def toggle_mode(self):
        self.mode = MOUSE if self.mode == PAD else PAD
        self._sync()
        self._announce_mode()

    def _announce_mode(self):
        if self.mode == PAD:
            self.toast.emit("input-gaming", "Modo controle", self.currentName)
        else:
            self.toast.emit("input-mouse", "Modo mouse e teclado", self.currentName)

    def warn(self, title, detail=""):
        self._warn(title, detail)

    def _warn(self, title, detail=""):
        self.toast.emit("dialog-warning", title, detail or "")

    def _change_list(self, change, *arguments):
        try:
            change(*arguments)
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
        self.catalog.reload()
        self.groupsChanged.emit()

    @Slot(str, str)
    def moveApp(self, app_id, category):
        self._change_list(self.catalog.move, app_id, category)

    @Slot(str, bool)
    def setAppHidden(self, app_id, hidden):
        self._change_list(self.catalog.set_app_hidden, app_id, hidden)

    @Slot(str, bool)
    def setTabHidden(self, name, hidden):
        self._change_list(self.catalog.set_tab_hidden, name, hidden)

    @Slot(str, result="QVariantList")
    def libraryGames(self, app_id):
        app = self.catalog.apps.get(app_id)
        return [self._game_item(game) for game in self.catalog.games(app)] if app else []

    @Slot(str, str, str)
    def launchGame(self, app_id, path, name):
        app = self.catalog.apps.get(app_id)
        if app and not self._update_holds(app, lambda: self._launch_game(app, path, name)):
            self._launch_game(app, path, name)

    def _launch_game(self, app, path, name):
        if not app.library and self.console_hub.supports(app):
            self.windows.activate(app.window_keys, lambda found: self._console_game_activated(app, path, name, found))
            return
        if not app.library:
            return
        game = self.catalog.game(app, path)
        picture = {"cover": game.cover, "hero": game.hero} if game else {}
        command = app.command + app.library.game_arguments(path)
        if app.id == RECOMP_LAUNCHER:
            self._launch_recomp(app.as_game(path, name), command, name, picture)
            return
        self._prepare_game(app, path, name)

        def start(found):
            if found:
                self.launch_key = None
                self._follow_open(app)
                self._set_view(HIDDEN)
                self.toast.emit(app.icon, "Feche-o para trocar de jogo", f"{app.name} já está aberto")
            else:
                self._spawn(app, command, name, picture)

        self.windows.activate(app.window_keys, start)

    def _console_game_activated(self, app, path, name, found):
        if not found:
            self.console_hub.start(app, path, name, from_console=False)
            return
        self._follow_open(app)
        self._set_view(HIDDEN)
        self.toast.emit(app.icon, "Feche-o para trocar de jogo", f"{app.name} já está aberto")

    def _prepare_game(self, app, path, name):
        self._use(app)
        self.mode = PAD
        self.launch_key, self.launch_name = f"{app.id}|{path}", name
        self.launched_at = time.monotonic()

    def _launch_recomp(self, app, command, name, picture):
        opened = self.tracked.get(f"{app.id}|{app.game}")
        window = opened and next((
            window for window in self.window_details
            if window["id"] == opened["window"] or self._belongs(window, opened["app"])
        ), None)
        if window:
            self._use(opened["app"])
            self.mode = PAD
            self._follow_open(opened["app"], window["id"])
            self._set_view(HIDDEN)
            self._place(window["id"], opened["app"])
            return
        self._apply_skip_setup(app.game)
        self._prepare_game(app, app.game, name)
        self._spawn(app, command, name, picture)

    def _apply_skip_setup(self, game_id):
        preferences = self.catalog.preferences
        added = game_id in preferences.direct_games
        try:
            kept = recomp.set_direct(game_id, preferences.skip_setup, added)
            if kept != added:
                preferences.toggle(preferences.direct_games, game_id, kept)
                preferences.save()
        except OSError as error:
            self._warn("Não foi possível pular as configurações", error.strerror)

    def _button_text(self, names):
        labels = {**EXTRA_LABELS, **self.pads.labels()}
        return " + ".join(labels.get(name, name) for name in names)

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self):
        preferences = self.catalog.preferences
        return {
            "openAtLogin": preferences.open_at_login,
            "openOnConnect": preferences.open_on_connect,
            "shortcut": self._button_text(preferences.shortcut),
            "modeShortcut": self._button_text(preferences.mode_shortcut),
            "closeShortcut": self._button_text(preferences.close_shortcut),
            "ps2MenuShortcut": self._button_text(preferences.ps2_menu_shortcut),
            "sounds": preferences.sounds,
            "opening": preferences.opening,
            "stick": preferences.stick,
            "layout": preferences.layout,
            "setup_pads": preferences.setup_pads,
            "big_picture": preferences.big_picture,
            "home_page": preferences.home_page,
            "guide_use": preferences.guide_use,
            "officialPad": self._official_pad(),
            "guideRivals": rivals.NAMES,
            "guideWaits": self.rivals_waiting,
            "consoles": self.console_hub.configurable(self.catalog.apps.values()),
            "detectedPad": self.pads.current().detected if self.pads.current() else "",
            "sort": preferences.sort,
            "filter": preferences.filter,
            "size": preferences.size,
            "scale": SIZES[preferences.size],
            "monitor": preferences.monitor,
            "list_games": preferences.list_games,
            "emulator_sort": preferences.emulator_sort,
            "covers": preferences.covers,
            "coverCredits": CREDITS,
            "programs": self._program_counts(),
            "hasAchievements": any(app.library.CONSOLE in SYSTEMS for app in self.catalog.libraries()),
            "account": self.retro.name if self.retro.active else "",
            "accountName": self.retro.draft_name,
            "accountKey": bool(self.retro.draft_key),
            "skip_setup": preferences.skip_setup,
            "hasEmulatorGames": bool(self.catalog.emulators()),
            "launcher_updates": preferences.launcher_updates,
            "emulator_updates": preferences.emulator_updates,
            "favorites": self._favorite_names(),
            "emulatorCount": len(self.catalog.emulators()) if self.divides_games else 0,
            "hasRecompLauncher": any(app.id == RECOMP_LAUNCHER for app in self.catalog.libraries()),
        }

    @Property(bool, notify=captureChanged)
    def capturingShortcut(self):
        return self.capturing

    @Property(str, notify=captureChanged)
    def capturedText(self):
        return self._button_text(self.captured)

    @Property("QVariantList", notify=settingsChanged)
    def screens(self):
        return [
            {"name": screen.name(), "title": f"{screen.manufacturer()} {screen.model()}".strip() or screen.name(),
             "detail": f"{screen.name()} · {screen.size().width()} × {screen.size().height()}"}
            for screen in QGuiApplication.screens()
        ]

    @Property(QObject, notify=screenChanged)
    def screen(self):
        return self.displays.choose(self.catalog.preferences.monitor)

    @Slot(str, "QVariant")
    def choose(self, name, value):
        if value in CHOICES.get(name, ()):
            self._change_setting(name, value)
            if name == "layout":
                self.pads.set_layout(self.catalog.preferences.layout)
                self._setup_pads()
            if name == "launcher_updates":
                self.launcher_update.check()
            if name == "emulator_updates":
                self.emulator_updates.use_changed()
            if name == "guide_use":
                self._release_guide()
            if name == "setup_pads":
                self._setup_pads(announced=True)
            if name == "skip_setup" and not value:
                for game_id in list(self.catalog.preferences.direct_games):
                    self._apply_skip_setup(game_id)
            if name == "covers" and value == "sim":
                self._request_covers()
            self.groupsChanged.emit()

    @Slot(str, result="QVariantMap")
    def foldersIn(self, folder):
        return subfolders(folder)

    @Slot(str, str, result=bool)
    def searchPrograms(self, group, folder):
        self.known_programs = {app.id for app in self.catalog.apps.values()}
        return self.program_search.start(group, folder)

    def _programs_found(self, group, found):
        preferences = self.catalog.preferences
        kept = {entry["id"]: entry for entry in preferences.found_programs}
        preferences.found_programs = list({**kept, **{entry["id"]: entry for entry in found if entry["id"] not in self.known_programs}}.values())
        self._keep_programs()
        self.programsFound.emit(group, [
            {"name": app.name, "detail": self._games_text(app), "new": app.id not in self.known_programs}
            for app in sorted(self.catalog.programs_of(group), key=lambda app: (app.id in self.known_programs, app.name.lower()))
        ])

    def _games_text(self, app):
        if not app.library:
            return ""
        amount = len(self.catalog.games(app))
        return "Nenhum jogo configurado nele" if not amount else f"{amount} jogo{'s' if amount > 1 else ''} na configuração dele"

    @Slot(str, int, int)
    def announceSearch(self, title, amount, new):
        self.toast.emit("input-gaming", title, f"{amount} na lista, {new} novo{'s' if new != 1 else ''}" if amount else "Veja em Configurações")

    @Slot(str)
    def forgetPrograms(self, group):
        preferences = self.catalog.preferences
        preferences.found_programs = [entry for entry in preferences.found_programs if scanner.group_of(entry["id"]) != group]
        self._keep_programs()

    def _keep_programs(self):
        try:
            self.catalog.preferences.save()
        except OSError as error:
            self._warn("Não foi possível salvar", error.strerror)
        self.catalog.reload()
        self._fill_shelves()
        self.settingsChanged.emit()
        self.groupsChanged.emit()

    def _program_counts(self):
        saved = [scanner.group_of(entry["id"]) for entry in self.catalog.preferences.found_programs]
        return {group: {"listed": len(self.catalog.programs_of(group)), "saved": saved.count(group)} for group in scanner.GROUPS}

    @Slot(str)
    def chooseMonitor(self, name):
        if name == self.catalog.preferences.monitor:
            return
        self._change_setting("monitor", name)
        self.restart()

    def _change_setting(self, name, value, quiet=False):
        preferences = self.catalog.preferences
        previous = getattr(preferences, name)
        setattr(preferences, name, value)
        try:
            preferences.save()
            if name in startup.SETTINGS:
                startup.apply(preferences)
        except (OSError, subprocess.SubprocessError):
            setattr(preferences, name, previous)
            if not quiet:
                self._warn("Não foi possível salvar a configuração")
            try:
                preferences.save()
            except OSError:
                pass
        self.settingsChanged.emit()
        return getattr(preferences, name) == value

    @Property("QVariantMap", notify=bugsChanged)
    def bugs(self):
        return self.bug_sender.view()

    @Slot()
    def sendBugs(self):
        self.toast.emit("tools-report-bug", "Preparando os relatórios", "")
        self.bug_sender.send()

    @Slot()
    def confirmBugsSent(self):
        self.bug_sender.confirm()

    def _bugs_sent(self, success, title, detail):
        if success:
            self.toast.emit("tools-report-bug", title, detail)
        else:
            self._warn(title, detail)

    def _open_bug_page(self, address):
        self._open_page(address, "Reportar bugs")

    def _open_page(self, address, name):
        command = ["xdg-open", address]
        browser = browser_app(self.catalog.apps)
        if not browser:
            self._warn("Nenhum navegador encontrado")
            return
        self._use(browser)
        self.launch_key, self.launch_name = browser.id, browser.name
        self.launched_at = time.monotonic()

        def activated(found):
            if not found:
                self._spawn(browser, command, name)
                return
            self._start_process(browser, command)
            self._activated(browser, True)

        self.windows.activate(browser.window_keys, activated)

    @Slot()
    def toggleOpenAtLogin(self):
        self._change_setting("open_at_login", not self.catalog.preferences.open_at_login)

    @Slot()
    def toggleOpenOnConnect(self):
        self._change_setting("open_on_connect", not self.catalog.preferences.open_on_connect)

    @Slot()
    def clearShortcut(self):
        self._change_setting("shortcut", [])

    @Slot()
    def clearCloseShortcut(self):
        self._change_setting("close_shortcut", [])

    @Slot()
    def clearPs2MenuShortcut(self):
        self._change_setting("ps2_menu_shortcut", [])

    @Slot()
    def resetPs2MenuShortcut(self):
        if self._may_open_ps2_menu_with(set(PS2_MENU_SHORTCUT)):
            self._change_setting("ps2_menu_shortcut", list(PS2_MENU_SHORTCUT))

    @Slot()
    def capturePs2MenuShortcut(self):
        self.captureShortcut("ps2_menu_shortcut")

    @Slot()
    def resetModeShortcut(self):
        if self._may_toggle_with(set(MODE_SHORTCUT)):
            self._change_setting("mode_shortcut", list(MODE_SHORTCUT))

    @Slot()
    def captureModeShortcut(self):
        self.captureShortcut("mode_shortcut")

    @Slot()
    def captureCloseShortcut(self):
        self.captureShortcut("close_shortcut")

    @Slot()
    def captureShortcut(self, name="shortcut"):
        self._stop_repeat()
        self.capture_name = name
        self.captured = []
        self.capturing = True
        self.capture_limit.start()
        self.captureChanged.emit()

    @Slot()
    def cancelCapture(self):
        self.capture_limit.stop()
        self.capturing = False
        self.captured = []
        self.captureChanged.emit()

    def _finish_capture(self):
        shortcut = list(dict.fromkeys(self.captured))
        self.cancelCapture()
        if len(shortcut) < 2 and shortcut != ["guide"]:
            self._warn("Escolha dois botões ou mais", f"Só o {self._button_text(['guide'])} pode ser usado sozinho")
            return
        if self.capture_name == "close_shortcut" and not self._may_close_with(set(shortcut)):
            return
        if self.capture_name == "mode_shortcut" and not self._may_toggle_with(set(shortcut)):
            return
        if self.capture_name == "shortcut" and set(shortcut) == set(self.catalog.preferences.close_shortcut):
            self._warn("Esses botões já fecham o programa aberto")
            return
        if self.capture_name == "ps2_menu_shortcut":
            if not self._may_open_ps2_menu_with(set(shortcut)):
                return
        elif set(shortcut) == set(self.catalog.preferences.ps2_menu_shortcut):
            self._warn("Escolha outros botões", "Esses já abrem o menu do jogo")
            return
        self._change_setting(self.capture_name, shortcut)

    def _may_open_ps2_menu_with(self, buttons):
        preferences = self.catalog.preferences
        taken = [set(used) for used in (preferences.shortcut, preferences.close_shortcut, preferences.mode_shortcut) if used]
        if "guide" in buttons:
            self._warn("Escolha outros botões", f"O {self._button_text(['guide'])} já abre o menu")
        elif any(buttons <= used or used <= buttons for used in taken):
            self._warn("Escolha outros botões", "Esses já são usados por outro atalho")
        else:
            return True
        return False

    def _may_toggle_with(self, buttons):
        close = set(self.catalog.preferences.close_shortcut)
        if "guide" in buttons:
            self._warn("Escolha outros botões", f"O {self._button_text(['guide'])} já abre o menu")
        elif close and (buttons <= close or close <= buttons):
            self._warn("Escolha outros botões", f"{self._button_text(self.catalog.preferences.close_shortcut)} já fecha o programa aberto")
        else:
            return True
        return False

    def _may_close_with(self, buttons):
        mode = self.catalog.preferences.mode_shortcut
        if set(mode) <= buttons or buttons <= set(mode):
            self._warn("Escolha outros botões", f"{self._button_text(mode)} já troca o modo do controle")
        elif "guide" in buttons:
            self._warn("Escolha outros botões", f"O {self._button_text(['guide'])} já abre o menu")
        elif buttons == set(self.catalog.preferences.shortcut):
            self._warn("Esses botões já abrem o SofaDeck")
        else:
            return True
        return False

    @Slot(str)
    def power(self, action):
        if not power.request(action):
            self._warn("O sistema recusou o pedido")

    @Slot()
    def restart(self):
        self._leave(self.restartRequested)

    @Slot(str)
    def launch(self, app_id):
        app = self.catalog.apps.get(app_id)
        if not app:
            return
        if app.service or app.music:
            notice = self._notice_for(app)
            if notice:
                self._set_notice(notice)
                return
        if app.service:
            self._open_service(app)
            return
        if app.music:
            self.openMusic()
            return
        if not self._update_holds(app, lambda: self._launch_program(app)):
            self._launch_program(app)

    def _update_holds(self, app, resume):
        return self._plays_as_emulator(app) and not self.has_window(app) and self.emulator_updates.holds(app, resume)

    def _launch_program(self, app):
        self._use(app)
        self.launch_key, self.launch_name = app.id, app.name
        self.launched_at = time.monotonic()
        if app.native and app.native.relaunch:
            self._spawn(app)
        else:
            self.windows.activate(app.window_keys, lambda found: self._activated(app, found))

    def _activated(self, app, found):
        if not found and self.catalog.preferences.big_picture == "sim" and self.console_hub.supports(app):
            self.launch_key = None
            self.open_console(app)
            return
        if not found:
            self._spawn(app)
            return
        self._follow_open(app)
        self._set_view(HIDDEN)

    @staticmethod
    def _start_process(app, command=None, environment=None):
        return subprocess.Popen(
            command or app.launch_command(), cwd=app.directory or None, env=environment, start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    def _prepare_pad(self, app):
        if not self._is_emulator(app):
            return None
        self._setup_pad(app)
        return controls.environment(self.pads.pads, controls.extra_environment(app))

    def _setup_pad(self, app):
        if self.catalog.preferences.setup_pads != "sim":
            return False
        try:
            return controls.configure(app, self.pads.current())
        except OSError as error:
            self._warn(f"Não consegui configurar o controle no {app.name}", error.strerror)
            return False

    def _setup_pads(self, announced=False):
        if self.catalog.preferences.setup_pads != "sim":
            return
        if not self.pads.current():
            if announced:
                self._warn("Nenhum controle conectado", "Cada emulador será configurado quando você o abrir com um controle")
            return
        configured = [app.name for app in self.catalog.apps.values() if self._setup_pad(app)]
        if announced:
            self.toast.emit(
                "input-gaming", "Controle configurado" if configured else "Controle nos emuladores",
                ", ".join(configured) or "Nenhum emulador precisou de mudança")

    def _spawn(self, app, command=None, name=None, picture=None):
        self._show_loading(app, name or app.name, picture)
        self.emulator_updates.quiet(app)
        try:
            self.loading_process = self._start_process(app, command, self._prepare_pad(app))
        except OSError as error:
            self._warn(f"Não foi possível abrir {app.name}", error.strerror)
            self._set_view(self._view_after(app))

    def _use(self, app):
        if self.streaming.service:
            self.streaming.close()
        self.current = app
        self.foreign_title = ""
        self.mode = app.start_mode
        if not (app.native and app.native.guide_toggles_mode):
            self.restore_guide = False

    def _window_activated(self, desktop_file, window_class, caption, normal, fullscreen):
        if self._in_tray:
            return
        if not normal:
            self.nothing_active = not desktop_file and not window_class
            self.empty_desktop.start()
            return
        self.empty_desktop.stop()
        player = self.streaming.player
        if self._view == LOADING or window_class.lower() in (WINDOW_CLASS, player.window_class if player else ""):
            return
        app = self.catalog.match_window(desktop_file, window_class) or self._opened_game(desktop_file, window_class)
        if app and app.music and self._music_is_starting():
            return
        if app:
            same = self.current and (app is self.current or app.id == self.current.id
                                     or app.window_keys & self.current.window_keys)
            if same:
                return
            self._use(app)
        else:
            if self.foreign_title == caption and not fullscreen:
                return
            self.current = None
            self.foreign_title = caption or window_class or "Programa"
            self.mode = PAD if fullscreen else MOUSE
        self._sync()
        if self.followed:
            self.announce.start()
        else:
            self._announce_if_visible()

    def _opened_game(self, *names):
        app = self.current
        if app and app.game and ({name.lower() for name in names} & app.window_keys or self._game_process_alive()):
            return app
        return None

    def _announce_if_visible(self):
        if self._view == HIDDEN:
            self._announce_mode()

    def _desktop_is_empty(self):
        if self._in_tray:
            return
        if not self.nothing_active and any(not window["minimized"] for window in self.window_details):
            return
        if self.streaming.player or self.streaming.signing_in:
            return
        if self._view == LOADING or time.monotonic() - self.launched_at < LAUNCH_GRACE:
            self.empty_desktop.start()
            return
        self.current = None
        self.foreign_title = ""
        self.mode = MOUSE
        if self._view == HIDDEN:
            self._set_view(self._view_after(self.followed_app))
        else:
            self._sync()

    @Slot(str)
    def focusWindow(self, window_id):
        self.music_started = None
        window = next((window for window in self.window_details if window["id"] == window_id), None)
        if window:
            self._follow_open(self.catalog.match_window(window["desktopFile"], window["windowClass"]), window_id)
        self._set_view(HIDDEN)
        self._place(window_id)

    @Slot(str)
    def closeWindow(self, window_id):
        self.launched_at = 0.0
        window = next((window for window in self.window_details if window["id"] == window_id), None)
        if window:
            app = self.catalog.match_window(window["desktopFile"], window["windowClass"])
            name = app.name if app else window["caption"] or window["windowClass"]
            self._start_closing([window], name, app.icon if app else window["windowClass"])
        self.windows.close(window_id)

    @Slot()
    def quit(self):
        self._leave(self.quitRequested)

    @Property(bool, notify=trayChanged)
    def inTray(self):
        return self._in_tray

    @Slot(result=bool)
    def canStayInTray(self):
        return bool(self.tray and self.tray.available())

    @Slot()
    def closeToTray(self):
        self._count_usage()
        self.streaming.close()
        self._unfollow()
        self.empty_desktop.stop()
        self.current = None
        self.foreign_title = ""
        self.mode = PAD
        self._in_tray = True
        self.trayChanged.emit()
        self._set_view(HIDDEN)
        self.windows.restore_minimized()
        self.hint.emit(str(PACKAGE / "sofadeck.svg"), "O SofaDeck continua aberto na bandeja", f"Aperte {self._button_text(['guide'])} para voltar")

    def _leave_tray(self):
        self._in_tray = False
        self.trayChanged.emit()
        self.windows.minimize_all()

    def _leave(self, request):
        if not self._leaving:
            self._leaving = True
            self.leavingChanged.emit()
            self._count_usage()
            self.launcher_update.close()
            self.emulator_updates.close()
            self.streaming.close()
            self.music.close()
            QTimer.singleShot(LEAVE_DURATION, request.emit)
