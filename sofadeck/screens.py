import json
import subprocess

from PySide6.QtCore import QObject, QProcess, QTimer, Signal
from PySide6.QtGui import QGuiApplication

from .processes import stop_with_application

COMMAND = ["kscreen-doctor", "-j"]
FIRST_LIMIT = 2
SETTLE = 600


def main_output(content):
    try:
        outputs = [output for output in json.loads(content)["outputs"] if output["enabled"] and output["priority"] > 0]
        return min(outputs, key=lambda output: output["priority"])["name"]
    except (ValueError, KeyError, TypeError):
        return ""


class Screens(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.main = self._ask_now()
        self.process = QProcess(self)
        self.process.finished.connect(self._answered)
        self.settle = QTimer(self, interval=SETTLE, singleShot=True)
        self.settle.timeout.connect(self.refresh)
        stop_with_application(self)
        application = QGuiApplication.instance()
        for change in (application.screenAdded, application.screenRemoved, application.primaryScreenChanged):
            change.connect(self._outputs_changed)

    @staticmethod
    def _ask_now():
        try:
            return main_output(subprocess.run(COMMAND, capture_output=True, timeout=FIRST_LIMIT).stdout)
        except (OSError, subprocess.TimeoutExpired):
            return ""

    def _outputs_changed(self):
        self.changed.emit()
        self.settle.start()

    def refresh(self):
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.process.start(COMMAND[0], COMMAND[1:])

    def _answered(self):
        name = main_output(bytes(self.process.readAllStandardOutput().data()))
        if name and name != self.main:
            self.main = name
            self.changed.emit()

    def choose(self, wanted):
        available = {screen.name(): screen for screen in QGuiApplication.screens()}
        return available.get(wanted) or available.get(self.main) or QGuiApplication.primaryScreen()
