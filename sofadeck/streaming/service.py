from pathlib import Path

from . import browser

FOLDER = Path(__file__).parent
NEEDS_CHROME_OR_CHROMIUM = (
    "Este aplicativo foi feito com base no Google Chrome e não funciona com navegadores como o Firefox. "
    "Para utilizar, é necessário ter o Google Chrome ou o Chromium instalado no computador."
)
NEEDS_CHROME = (
    "Este aplicativo foi feito com base no Google Chrome e não funciona com navegadores como o Firefox. "
    "Para utilizar, é necessário ter o Google Chrome instalado no computador. "
    "O Chromium não serve aqui, porque não toca vídeos protegidos."
)


class Service:
    id = ""
    name = ""
    icon = ""
    profile = ""
    sign_in_url = ""
    protected = True
    controlled = True
    sections = []
    skip_label = ""
    subtitles = False
    notice = ()
    player = None
    local = False
    missing = NEEDS_CHROME

    def __init__(self, hub):
        self.hub = hub

    @classmethod
    def executable(cls):
        return browser.find(cls.protected)

    @classmethod
    def script(cls):
        return (FOLDER / f"{cls.profile}.js").read_text()

    def load(self, section, reply):
        raise NotImplementedError

    def search(self, text, reply):
        raise NotImplementedError

    def more(self, token, reply):
        reply(None)

    def open(self, item, reply):
        raise NotImplementedError


def result(rows=(), state="pronto", message="", more=""):
    return {"rows": list(rows), "state": state, "message": message, "more": more}
