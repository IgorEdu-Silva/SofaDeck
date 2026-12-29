import shutil
import sys
from urllib.parse import urlencode

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QtMsgType, QUrl, Signal, qInstallMessageHandler
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from . import reports
from .processes import stop_with_application

REPOSITORY = "IgorEdu-Silva/SofaDeck"
PROJECT = f"https://api.github.com/repos/{REPOSITORY}"
ISSUES = f"https://github.com/{REPOSITORY}/issues/new"
ADDRESS_LIMIT = 7000
BODY_LIMIT = 60000
TIMEOUT = 15000
KEPT = "Os relatórios continuam guardados no computador"
NOT_PUBLISHED = "O projeto ainda não está disponível no GitHub"


def follow_messages():
    def receive(kind, context, text):
        reports.message(text, fatal=kind == QtMsgType.QtFatalMsg, critical=kind == QtMsgType.QtCriticalMsg)
        previous(kind, context, text) if previous else print(text, file=sys.stderr)

    previous = qInstallMessageHandler(receive)


def issue_address(title, body):
    return f"{ISSUES}?{urlencode({'title': title, 'body': body})}"


class BugSender(QObject):
    changed = Signal()
    finished = Signal(bool, str, str)
    pageReady = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.sending = []
        self.busy = False
        self.uses_account = False
        stop_with_application(self)

    def check_account(self):
        program = shutil.which("gh")
        if not program:
            self.uses_account = False
            return
        process = self._process(lambda code, _: self._account_found(code == 0))
        process.start(program, ["auth", "token"])

    def _account_found(self, found):
        if found != self.uses_account:
            self.uses_account = found
            self.changed.emit()

    def _process(self, reply):
        process = QProcess(self)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("GH_PROMPT_DISABLED", "1")
        process.setProcessEnvironment(environment)

        def finish(code):
            process.deleteLater()
            reply(code, process)

        process.finished.connect(finish)
        return process

    def view(self):
        return {
            "count": len(reports.pending()), "waiting": len(reports.waiting()), "usesAccount": self.uses_account,
            "project": f"github.com/{REPOSITORY}",
        }

    def send(self):
        pending = reports.pending()
        if self.busy or not pending:
            return
        self.busy = True
        if self.uses_account:
            self._create(pending)
        else:
            self._check_project(pending)

    def _end(self, success, title, detail):
        self.busy = False
        self.changed.emit()
        self.finished.emit(success, title, detail)

    def _create(self, pending):
        self.sending, title, body = reports.compose(pending, lambda text: len(text) < BODY_LIMIT)
        process = self._process(self._created)
        process.start(shutil.which("gh"), ["issue", "create", "--repo", REPOSITORY, "--title", title, "--body-file", "-"])
        process.write(body.encode())
        process.closeWriteChannel()

    def _created(self, code, process):
        if code == 0:
            address = bytes(process.readAllStandardOutput().data()).decode(errors="replace").strip()
            self._archive()
            self._end(True, "Relatórios enviados", f"Issue nº {address.rpartition('/')[2]}")
            return
        error = bytes(process.readAllStandardError().data()).decode(errors="replace")
        missing = "Could not resolve to a Repository" in error
        self._end(False, NOT_PUBLISHED if missing else "Não foi possível enviar os relatórios", KEPT)

    def _check_project(self, pending):
        request = QNetworkRequest(QUrl(PROJECT))
        request.setRawHeader(b"User-Agent", b"SofaDeck")
        request.setTransferTimeout(TIMEOUT)
        answer = self.network.get(request)

        def finish():
            answer.deleteLater()
            if answer.error() == QNetworkReply.NetworkError.NoError:
                self._open_page(pending)
            else:
                missing = answer.error() == QNetworkReply.NetworkError.ContentNotFoundError
                self._end(False, NOT_PUBLISHED if missing else "O GitHub não respondeu", KEPT)

        answer.finished.connect(finish)

    def _open_page(self, pending):
        self.sending, title, body = reports.compose(
            pending, lambda text: len(issue_address("x" * 130, text)) < ADDRESS_LIMIT)
        reports.set_waiting(self.sending)
        self.busy = False
        self.changed.emit()
        self.pageReady.emit(issue_address(title, body))

    def _archive(self):
        try:
            reports.archive(self.sending)
        except OSError:
            pass
        self.sending = []

    def confirm(self):
        self.sending = reports.waiting()
        self._archive()
        self.changed.emit()
