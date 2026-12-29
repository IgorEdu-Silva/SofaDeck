import json
import time

from PySide6.QtCore import QObject, QProcess, QTimer, Signal

BUS = "org.mpris.MediaPlayer2.spotify"
PATH = "/org/mpris/MediaPlayer2"
INTERFACE = "org.mpris.MediaPlayer2.Player"
PROPERTIES = "org.freedesktop.DBus.Properties"
OPTIONS = ["--user", "--json=short", "--timeout=3", "--auto-start=no", "call", BUS, PATH]
WATCHED_INTERVAL = 1000
IDLE_INTERVAL = 10000
AFTER_COMMAND = 300
MICROSECONDS = 1_000_000
SWITCH_BEFORE_END = 0.4
END_TOLERANCE = 0.5
RESTART_AFTER = 3
REQUEST_RETRY = 4
SHUFFLED_AFTER = 1.5
REQUEST_LIMIT = 60
CHANGE_GRACE = 5
STOPPED = {
    "running": False, "playing": False, "uri": "", "title": "", "artist": "", "picture": "", "length": 0.0, "position": 0.0,
}


def parse(answer):
    values = {name: item["data"] for name, item in json.loads(answer)["data"][0].items()}
    metadata = {name: item["data"] for name, item in values.get("Metadata", {}).items()}
    track = metadata.get("mpris:trackid", "").rsplit("/", 1)[-1].rsplit(":", 1)[-1]
    return {
        "running": True, "playing": values.get("PlaybackStatus") == "Playing",
        "uri": f"spotify:track:{track}" if track else "", "title": metadata.get("xesam:title", ""),
        "artist": ", ".join(metadata.get("xesam:artist", [])), "picture": metadata.get("mpris:artUrl", ""),
        "length": metadata.get("mpris:length", 0) / MICROSECONDS, "position": values.get("Position", 0) / MICROSECONDS,
    }


class Player(QObject):
    changed = Signal()
    programNeeded = Signal()
    failed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = STOPPED
        self.read_at = time.monotonic()
        self.watched = False
        self.queue = []
        self.position = 0
        self.request = None
        self.expected_since = 0.0
        self.reader = None
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.refresh)
        self.ending = QTimer(self, singleShot=True)
        self.ending.timeout.connect(self.refresh)

    def watch(self, watched):
        self.watched = watched
        self.refresh()

    def stop(self):
        self.timer.stop()
        self.ending.stop()
        if self.reader:
            self.reader.kill()
            self.reader.waitForFinished(1000)

    def refresh(self):
        if self.reader:
            return
        self.timer.stop()
        self.reader = QProcess(self)
        self.reader.finished.connect(self._read)
        self.reader.errorOccurred.connect(self._could_not_read)
        self.reader.start("busctl", [*OPTIONS, PROPERTIES, "GetAll", "s", INTERFACE])

    def _could_not_read(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._read()

    def _read(self, *_):
        reader, self.reader = self.reader, None
        if not reader:
            return
        try:
            state = parse(bytes(reader.readAllStandardOutput()).decode())
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            state = STOPPED
        reader.deleteLater()
        self.read_at = time.monotonic()
        different = state != self.state
        self.state = state
        self._follow_request()
        self._follow_queue()
        if different:
            self.changed.emit()
        self._schedule()

    def _schedule(self):
        if self.request:
            self.timer.start(AFTER_COMMAND)
        elif self.watched:
            self.timer.start(WATCHED_INTERVAL)
        elif self.queue:
            self.timer.start(IDLE_INTERVAL)
        if self.queue and self.state["playing"] and self._on_queue():
            self.ending.start(max(100, int((self._remaining() - SWITCH_BEFORE_END) * 1000)))
        else:
            self.ending.stop()

    def _remaining(self):
        return self.state["length"] - self.state["position"] - (time.monotonic() - self.read_at)

    def _on_queue(self):
        return bool(self.queue) and self.state["uri"] == self.queue[self.position]

    def _follow_request(self):
        if not self.request:
            return
        now = time.monotonic()
        waited = now - self.request["sent"] if self.request["sent"] else 0
        first, others = self.request["targets"][0], self.request["targets"]
        done = waited and self.state["playing"] and (
            self.state["uri"] == first or (waited > SHUFFLED_AFTER and self.state["uri"] in others))
        if done:
            self.request = None
            self.expected_since = now
        elif now - self.request["since"] > REQUEST_LIMIT:
            self.request = None
            self.queue = []
            self.failed.emit()
        elif self.state["running"] and now - self.request["sent"] > REQUEST_RETRY:
            self.request["sent"] = now
            self._call("OpenUri", "s", self.request["uri"])

    def _follow_queue(self):
        if not self.queue or self.request:
            return
        if not self.state["running"]:
            self.queue = []
        elif not self._on_queue():
            if time.monotonic() - self.expected_since > CHANGE_GRACE:
                self.queue = []
        elif self.state["playing"] and 0 < self.state["length"] and self._remaining() <= END_TOLERANCE:
            self._advance()

    def _advance(self):
        if self.position + 1 < len(self.queue):
            self._open_position(self.position + 1)
        else:
            self.queue = []

    def _open_position(self, position):
        self.position = position
        self._open(self.queue[position], [self.queue[position]])

    def _open(self, uri, targets):
        self.request = {"uri": uri, "targets": targets, "since": time.monotonic(), "sent": 0.0}
        self.ending.stop()
        if not self.state["running"]:
            self.programNeeded.emit()
        self.refresh()

    def _call(self, method, *arguments):
        QProcess.startDetached("busctl", [*OPTIONS, INTERFACE, method, *arguments])

    def _command(self, method, *arguments):
        self._call(method, *arguments)
        self.timer.start(AFTER_COMMAND)

    def play(self, uris, position, whole=""):
        if whole and position == 0:
            self.queue = []
            self._open(whole, uris)
        else:
            self.queue = list(uris)
            self._open_position(position)

    def toggle(self):
        self._command("PlayPause")

    def next(self):
        if self._on_queue() or (self.queue and self.request):
            if self.position + 1 < len(self.queue):
                self._open_position(self.position + 1)
                return
            self.queue = []
        self._command("Next")

    def previous(self):
        if self._on_queue() or (self.queue and self.request):
            elapsed = self.state["position"] + time.monotonic() - self.read_at
            if self.position and (self.request or elapsed <= RESTART_AFTER):
                self._open_position(self.position - 1)
            else:
                self._open_position(self.position) if self.request else self._restart()
            return
        self._command("Previous")

    def _restart(self):
        track = self.state["uri"].rsplit(":", 1)[-1]
        self._command("SetPosition", "ox", f"/com/spotify/track/{track}", "0")
