import json
from urllib.parse import quote

from PySide6.QtCore import QTimer

from .player import TelevisionPlayer
from .service import NEEDS_CHROME_OR_CHROMIUM, Service, result

HOME = "https://www.youtube.com/"
HIGHLIGHTS = 3
ATTEMPTS = 6
RETRY = 500
CHANNELS = {
    "musica": "channel/UC-9-kyTW8ZkZNDHQJ6FgpwQ",
    "noticias": "channel/UCYfdidRxbB8Qhf0Nx7ioOYw",
    "esportes": "channel/UCEgdi0XIXXZ-qJOFPf4JSKw",
}
PRIVATE = {"inscricoes": "feed/subscriptions", "historico": "feed/history", "depois": "playlist?list=WL"}
PATHS = {"inicio": "", **PRIVATE, **CHANNELS}
TITLES = {"inicio": "Recomendados"}
FAILURE = "O YouTube não respondeu. Tente atualizar o catálogo."


class YouTube(Service):
    id = "sofadeck.youtube"
    name = "YouTube"
    icon = "youtube"
    profile = "youtube"
    protected = False
    missing = NEEDS_CHROME_OR_CHROMIUM
    fullscreen_key = True
    has_quality = True
    software_video = False
    television = True
    tint = "#e02f2f"
    player = TelevisionPlayer
    sign_in_url = "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2F"
    sign_in_pages = r"https://accounts\.google\.com/"
    inside_pages = r"https://www\.youtube\.com/"
    finishes_apart = True
    sign_in_buttons = ("Avançar", "Avançar")
    private_pages = r"https://accounts\.google\.com/[^?]*(ServiceLogin|AddSession|identifier|challenge|accountchooser|recovery)"
    notice = (
        "Usa o navegador instalado no computador, sem mostrar a janela dele, em um perfil separado do seu.",
        "Se você entrar na sua conta, o login fica guardado só nesse perfil, em ~/.local/share/sofadeck.",
        "O último catálogo mostrado fica guardado neste computador, para abrir mais rápido.",
        "Baixa o bloqueador de anúncios uBlock Origin Lite da página oficial dele (cerca de 10 MB) e o mantém atualizado. Ele só vale dentro do SofaDeck.",
    )
    sections = [
        {"key": "inicio", "name": "Início"},
        {"key": "inscricoes", "name": "Inscrições"},
        {"key": "historico", "name": "Histórico"},
        {"key": "depois", "name": "Assistir mais tarde"},
        {"key": "musica", "name": "Música"},
        {"key": "noticias", "name": "Notícias"},
        {"key": "esportes", "name": "Esportes"},
    ]

    def _visit(self, path, title, reply):
        expression = f"({self.script()}).read({json.dumps(title)})"

        def read(page, attempts):
            def received(data):
                if data is None and attempts > 1:
                    QTimer.singleShot(RETRY, lambda: read(page, attempts - 1))
                else:
                    reply(data)

            page.evaluate(expression, received)

        self.hub.visit(HOME + path, lambda page: read(page, ATTEMPTS))

    @staticmethod
    def _result(data, more=""):
        if data is None:
            return result(state="erro", message=FAILURE)
        if not data["rows"]:
            return result(state="vazio", message="Nada para mostrar aqui.")
        return result(data["rows"], more=more)

    def load(self, section, reply):
        def read(data):
            if data and not data["signedIn"] and section in PRIVATE:
                reply(result(state="entrar", message="Entre na sua conta do Google para ver esta lista."))
            elif data and not data["rows"] and section == "inicio":
                self._highlights(reply)
            else:
                reply(self._result(data))

        self._visit(PATHS[section], TITLES.get(section, ""), read)

    def _highlights(self, reply):
        channels = [path.partition("/")[2] for path in CHANNELS.values()]
        expression = f"({self.script()}).highlights({json.dumps(channels)}, {HIGHLIGHTS})"
        self.hub.current(lambda page: page.evaluate(expression, lambda data: reply(self._result(data))))

    def search(self, text, reply):
        self._visit(
            f"results?search_query={quote(text)}", "Resultados",
            lambda data: reply(self._result(data, data["more"] if data else "")),
        )

    def more(self, token, reply):
        expression = f"({self.script()}).more({json.dumps(token)})"
        self.hub.current(lambda page: page.evaluate(expression, lambda data: reply(self._result(data, data["more"] if data else ""))))

    def open(self, item, reply):
        self.hub.play(item, HOME + item["target"].lstrip("/"))
