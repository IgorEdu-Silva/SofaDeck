import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from . import browser

COOKIES = (Path(__file__).parent / "cookies.js").read_text(encoding="utf-8")
WORLD = "sofadeck"
ACCEPTED = "/OptanonAlertBoxClosed=/.test(document.cookie)"
EPOCH = 11644473600
TYPING = 3
SETTLED = 3
UNUSED_LIMIT = 12
SAVE_LIMIT = 35
REMEMBERED = "sofadeck-login"
SIGNED_IN = "conectado"
SIGNED_OUT = "desconectado"
KNOWN = "select 1 from cookies where name = ? limit 1"
VISITS = "select urls.url, visits.visit_time from visits join urls on urls.id = visits.url where visits.visit_time > ? order by visits.visit_time"
RECOGNIZED = "select count(*) from cookies where host_key = '.google.com' and name = 'SID' and last_update_utc > ?"


def _files(service, name):
    folder = browser.PROFILES / service.profile / "Default"
    return [file for file in (folder / name, folder / "Network" / name) if file.is_file()]


def _ask(service, name, question, *values):
    for file in _files(service, name):
        try:
            with closing(sqlite3.connect(f"{file.as_uri()}?mode=ro&immutable=1", uri=True)) as found:
                return found.execute(question, values).fetchall()
        except sqlite3.Error:
            pass
    return []


def is_signed_in(service):
    try:
        return (browser.PROFILES / service.profile / REMEMBERED).read_text(encoding="utf-8") == SIGNED_IN
    except OSError:
        return bool(_ask(service, "Cookies", KNOWN, service.login_cookie))


def remember_sign_in(service, signed_in):
    folder = browser.PROFILES / service.profile
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / REMEMBERED).write_text(SIGNED_IN if signed_in else SIGNED_OUT, encoding="utf-8")
    except OSError:
        pass


def accept_cookies(page):
    page.call("Page.enable")
    page.call("Page.addScriptToEvaluateOnNewDocument", source=COOKIES, worldName=WORLD, runImmediately=True)


class SignIn:
    def __init__(self, service):
        self.service = service
        self.since = round((time.time() + EPOCH) * 1_000_000)

    def _ask(self, name, question):
        return _ask(self.service, name, question, self.since)

    def _inside(self, visits):
        return [moment for address, moment in visits if re.match(self.service.inside_pages, address)]

    def _reached(self, visits):
        opened = None
        for address, moment in visits:
            if re.match(self.service.inside_pages, address):
                if opened and moment - opened > TYPING * 1_000_000:
                    return True
                opened = None
            elif re.match(self.service.sign_in_pages, address):
                opened = opened or moment
        return False

    def _recognized(self, visits):
        if not self.service.private_pages or not visits or re.match(self.service.private_pages, visits[-1][0]):
            return False
        return bool(sum(count for count, in self._ask("Cookies", RECOGNIZED)))

    @property
    def went_inside(self):
        return bool(self._inside(self._ask("History", VISITS)))

    @property
    def done(self):
        visits = self._ask("History", VISITS)
        return self._reached(visits) or self._recognized(visits)

    def may_close(self, waited):
        visits = self._ask("History", VISITS)
        inside = self._inside(visits)
        if not inside:
            return waited > UNUSED_LIMIT or self._recognized(visits)
        written = max((file.stat().st_mtime for file in _files(self.service, "Cookies")), default=0)
        return waited > SAVE_LIMIT or written > inside[-1] / 1_000_000 - EPOCH + SETTLED
