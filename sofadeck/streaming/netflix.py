import json
from urllib.parse import quote

from PySide6.QtCore import QTimer

from .service import FOLDER, Service, result

ROOT = "https://www.netflix.com"
PATHS = {
    "inicio": "/browse", "series": "/browse/genre/83", "filmes": "/browse/genre/34399",
    "novidades": "/latest", "lista": "/browse/my-list",
}
ATTEMPTS = 24
INTERVAL = 700
VIEWPORT = {"width": 1920, "height": 6000, "deviceScaleFactor": 1, "mobile": False}


class Netflix(Service):
    id = "sofadeck.netflix"
    name = "Netflix"
    icon = str(FOLDER / "icones/netflix.svg")
    profile = "netflix"
    sign_in_url = f"{ROOT}/login"
    skip_label = "Pular abertura"
    notice = (
        "É preciso ter uma assinatura da Netflix.",
        "Usa o navegador instalado no computador, sem mostrar a janela dele, em um perfil separado do seu.",
        "O catálogo é lido da página da Netflix com a sua conta. Se a página mudar, ele pode parar de aparecer.",
        "Se você entrar na sua conta, o login fica guardado só nesse perfil, em ~/.local/share/sofadeck.",
        "Baixa o bloqueador de anúncios uBlock Origin Lite da página oficial dele (cerca de 10 MB) e o mantém atualizado. Ele só vale dentro do SofaDeck.",
    )
    sections = [
        {"key": "inicio", "name": "Início"},
        {"key": "series", "name": "Séries"},
        {"key": "filmes", "name": "Filmes"},
        {"key": "novidades", "name": "Novidades"},
        {"key": "lista", "name": "Minha lista"},
    ]

    def __init__(self, hub):
        super().__init__(hub)
        self.request = 0

    def _visit(self, path, reply):
        def start(page):
            page.call("Emulation.setDeviceMetricsOverride", **VIEWPORT)
            QTimer.singleShot(INTERVAL, lambda: self._poll(page, reply))

        self.hub.visit(ROOT + path, start)

    def _poll(self, page, reply):
        self.request += 1
        self._read(page, reply, self.request, ATTEMPTS, None)

    def _read(self, page, reply, request, attempts, previous):
        def received(data):
            if request != self.request:
                return
            count = sum(len(row["items"]) for row in data["rows"]) if data else 0
            settled = data and data["state"] and (data["state"] != "pronto" or count == previous)
            if settled or (attempts <= 1 and count):
                reply(self._result(data))
            elif attempts <= 1:
                reply(result(state="erro", message="A Netflix abriu, mas não reconheci o catálogo da página."))
            else:
                QTimer.singleShot(INTERVAL, lambda: self._read(page, reply, request, attempts - 1, count or None))

        page.evaluate(f"({self.script()}).read()", received)

    @staticmethod
    def _result(data):
        if data["state"] == "entrar":
            return result(state="entrar", message="Entre na sua conta da Netflix para ver o catálogo.")
        return result(data["rows"])

    def load(self, section, reply):
        self._visit(PATHS[section], reply)

    def search(self, text, reply):
        self._visit(f"/search?q={quote(text)}", reply)

    def open(self, item, reply):
        if item.get("profile"):
            self.hub.current(lambda page: page.evaluate(
                f"({self.script()}).choose({json.dumps(item['id'])})",
                lambda _: QTimer.singleShot(INTERVAL * 3, lambda: self._poll(page, reply)),
            ))
        else:
            self.hub.play(item, f"{ROOT}/watch/{item['id']}")
