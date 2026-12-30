import json
from urllib.parse import quote

from PySide6.QtCore import QTimer

from .player import TelevisionPlayer
from .service import Service, result
from .sign_in import is_signed_in, remember_sign_in

ATTEMPTS = 24
INTERVAL = 700
VIEWPORT = {"width": 1920, "height": 6000, "deviceScaleFactor": 1, "mobile": False}


class SiteService(Service):
    television = True
    has_details = True
    software_video = True
    asks_cookies = True
    player = TelevisionPlayer
    root = ""
    paths = {}
    search_path = ""
    title_path = ""
    watch_path = ""
    signed_out_reads = 1

    def __init__(self, hub):
        super().__init__(hub)
        self.request = 0

    @property
    def needs_sign_in(self):
        return not is_signed_in(self)

    def remember_sign_in(self, signed_in):
        remember_sign_in(self, signed_in)

    def _visit(self, path, reply, insist=True):
        def answer(content):
            if insist and content["state"] == "entrar" and not content.get("checking") and not self.needs_sign_in:
                self._visit(path, reply, False)
                return
            if content["state"] == "entrar" and not content.get("checking"):
                self.remember_sign_in(False)
            reply(content)

        def start(page):
            page.call("Emulation.setDeviceMetricsOverride", **VIEWPORT)
            QTimer.singleShot(INTERVAL, lambda: self._poll(page, answer))

        self.hub.visit(self.root + path, start)

    def _poll(self, page, reply):
        self.request += 1
        self._read(page, reply, self.request, ATTEMPTS, None, self.signed_out_reads)

    def _read(self, page, reply, request, attempts, previous, doubts):
        def received(data):
            if request != self.request:
                return
            count = sum(len(row["items"]) for row in data["rows"]) if data else 0
            signed_out = bool(data) and data["state"] == "entrar"
            if signed_out and doubts > 1:
                QTimer.singleShot(INTERVAL, lambda: self._read(page, reply, request, attempts, None, doubts - 1))
                return
            settled = data and data["state"] and (data["state"] != "pronto" or count == previous)
            if settled or (attempts <= 1 and count):
                reply(self._result(data))
            elif attempts <= 1:
                reply(result(state="erro", message=f"{self.name}: a página abriu, mas não reconheci o catálogo dela."))
            else:
                QTimer.singleShot(INTERVAL, lambda: self._read(page, reply, request, attempts - 1, count or None, self.signed_out_reads))

        page.evaluate(f"({self.script()}).read()", received)

    def _result(self, data):
        if data["state"] == "entrar":
            return result(state="entrar", message=self.signed_out)
        if data["state"] == "verificar":
            return {**result(state="entrar", message=f"{self.name} pediu uma verificação. Abra a página oficial, conclua e volte."), "checking": True}
        self.remember_sign_in(True)
        if data["state"] == "vazio":
            return result(state="vazio", message="Nada para mostrar aqui.")
        return {**result(data["rows"]), "avatar": data.get("avatar", ""), "people": data["state"] == "perfis"}

    def load(self, section, reply):
        self._visit(self.paths[section], reply)

    def search(self, text, reply):
        self._visit(self.search_path + quote(text), reply)

    def open(self, item, reply):
        self.hub.current(lambda page: page.evaluate(
            f"({self.script()}).choose({json.dumps(item['id'])})",
            lambda _: QTimer.singleShot(INTERVAL * 3, lambda: self._poll(page, reply)),
        ))

    def address(self, identifier):
        return f"{self.root}{self.watch_path}{identifier}"

    def details(self, item, reply):
        def ask(page, attempts):
            def received(data):
                if data is None and attempts > 1:
                    QTimer.singleShot(INTERVAL, lambda: ask(page, attempts - 1))
                else:
                    reply(data)

            page.evaluate(f"({self.script()}).details({json.dumps(str(item['id']))})", received)

        self.request += 1
        self.hub.visit(f"{self.root}{self.title_path}{item['id']}", lambda page: ask(page, 3))

    def season(self, position, reply):
        self.hub.current(lambda page: page.evaluate(f"({self.script()}).season({position})", reply))
