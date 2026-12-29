import asyncio
import os
import queue
import threading
import time
from datetime import datetime, timezone

from PySide6.QtCore import QTimer, Signal

from .. import identity, win32
from .player import STOPPED, Player

PROGRAM = "spotify.exe"
NAME = "spotify"
BEHIND_INTERVAL = 150
BEHIND_CHECKS = 25
PLAYING = 4
ACTIONS = {
    "PlayPause": "try_toggle_play_pause_async", "Next": "try_skip_next_async", "Previous": "try_skip_previous_async",
}


def plain(text):
    return " ".join(text.casefold().split())


async def find_session():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

    manager = await Manager.request_async()
    return next((item for item in manager.get_sessions() if NAME in item.source_app_user_model_id.lower()), None)


async def read_state():
    session = await find_session()
    if not session:
        return {**STOPPED, "running": win32.is_running(PROGRAM)}
    media = await session.try_get_media_properties_async()
    timeline = session.get_timeline_properties()
    playing = int(session.get_playback_info().playback_status) == PLAYING
    position = timeline.position.total_seconds()
    if playing:
        position += max(0.0, (datetime.now(timezone.utc) - timeline.last_updated_time).total_seconds())
    length = timeline.end_time.total_seconds()
    return {
        **STOPPED, "running": True, "playing": playing, "title": media.title, "artist": media.artist, "length": length,
        "position": min(position, length) if length else 0.0,
    }


async def act(method):
    session = await find_session()
    if session and method == "SetPosition":
        await session.try_change_playback_position_async(0)
    elif session:
        await getattr(session, ACTIONS[method])()


class WindowsPlayer(Player):
    received = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.asking = False
        self.title_before = ""
        self.front = None
        self.checks = 0
        self.tasks = queue.SimpleQueue()
        self.received.connect(self._received)
        self.behind = QTimer(self, interval=BEHIND_INTERVAL)
        self.behind.timeout.connect(self._keep_behind)
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        while (task := self.tasks.get()) is not None:
            kind, method = task
            try:
                result = asyncio.run(read_state() if kind == "read" else act(method))
            except Exception:
                result = STOPPED
            if kind == "read":
                try:
                    self.received.emit(result)
                except RuntimeError:
                    return

    def stop(self):
        self.timer.stop()
        self.ending.stop()
        self.behind.stop()

    def refresh(self):
        if not self.asking:
            self.asking = True
            self.timer.stop()
            self.tasks.put(("read", ""))

    def _known_track(self, uris):
        wanted = set(uris)
        found = getattr(self.parent(), "found", [])
        return {track["uri"]: track for playlist in found for track in playlist["tracks"] if track["uri"] in wanted}

    def _identify(self, state):
        title, artist = plain(state["title"]), plain(state["artist"])
        if not title:
            return state
        expected = self.request["targets"] if self.request else self.queue[self.position:self.position + 1]
        known = self._known_track(expected)
        track = next((known[uri] for uri in expected if uri in known and plain(known[uri]["title"]) == title), None)
        changed = self.request and self.request["sent"] and state["playing"] and title != self.title_before
        if not track and changed and expected:
            track = known.get(expected[0], {"uri": expected[0], "picture": ""})
        if not track:
            track = self._from_library(title, artist)
        return {**state, "uri": track["uri"], "picture": track["picture"]} if track else {**state, "uri": f"{title}|{artist}"}

    def _from_library(self, title, artist):
        for playlist in getattr(self.parent(), "found", []):
            for track in playlist["tracks"]:
                if plain(track["title"]) == title and plain(track["artist"]).split(",")[0] in artist:
                    return track
        return None

    def _received(self, state):
        self.asking = False
        state = self._identify(state)
        self.read_at = time.monotonic()
        different = state != self.state
        self.state = state
        self._follow_request()
        self._follow_queue()
        if different:
            self.changed.emit()
        self._schedule()

    def play(self, uris, position, whole=""):
        super().play(uris, position)

    def _open(self, uri, targets):
        self.title_before = plain(self.state["title"]) if self.state["uri"] != uri else ""
        super()._open(uri, targets)

    def _call(self, method, *arguments):
        if method != "OpenUri":
            self.tasks.put(("act", method))
            return
        self.front = win32.user32.GetForegroundWindow()
        self.checks = 0
        try:
            os.startfile(arguments[-1])
        except OSError:
            return
        self.behind.start()

    def _keep_behind(self):
        self.checks += 1
        front = win32.user32.GetForegroundWindow()
        if front and front != self.front and identity.of_window(front)["windowClass"] == NAME:
            win32.user32.ShowWindowAsync(front, win32.SW_SHOWMINNOACTIVE)
            if self.front:
                win32.bring_forward(self.front)
        if self.checks >= BEHIND_CHECKS:
            self.behind.stop()
