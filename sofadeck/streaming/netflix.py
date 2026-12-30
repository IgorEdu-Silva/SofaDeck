from .service import FOLDER
from .site import SiteService


class Netflix(SiteService):
    id = "sofadeck.netflix"
    name = "Netflix"
    icon = str(FOLDER / "icones/netflix.svg")
    profile = "netflix"
    root = "https://www.netflix.com"
    sign_in_url = f"{root}/login"
    sign_in_pages = r"https://www\.netflix\.com/([a-z-]+/)?login"
    inside_pages = r"https://www\.netflix\.com/([a-z-]+/)?(browse|latest|profiles|SwitchProfile)"
    sign_in_buttons = ("Continuar", "Entrar")
    login_cookie = "SecureNetflixId"
    email_field = 'input[name="userLoginId"]'
    skip_label = "Pular abertura"
    tint = "#d8202a"
    has_profiles = True
    paths = {
        "inicio": "/browse", "series": "/browse/genre/83", "filmes": "/browse/genre/34399",
        "novidades": "/latest", "lista": "/browse/my-list",
    }
    search_path = "/search?q="
    title_path = "/title/"
    watch_path = "/watch/"
    signed_out = "Entre na sua conta da Netflix para ver o catálogo."
    notice = (
        "É preciso ter uma assinatura da Netflix.",
        "Usa o navegador instalado no computador, sem mostrar a janela dele, em um perfil separado do seu.",
        "O catálogo é lido da página da Netflix com a sua conta. Se a página mudar, ele pode parar de aparecer.",
        "Se você entrar na sua conta, o login fica guardado só nesse perfil, em ~/.local/share/sofadeck.",
        "O último catálogo mostrado fica guardado neste computador, para abrir mais rápido.",
        "Baixa o bloqueador de anúncios uBlock Origin Lite da página oficial dele (cerca de 10 MB) e o mantém atualizado. Ele só vale dentro do SofaDeck.",
    )
    sections = [
        {"key": "inicio", "name": "Início"},
        {"key": "series", "name": "Séries"},
        {"key": "filmes", "name": "Filmes"},
        {"key": "novidades", "name": "Novidades"},
        {"key": "lista", "name": "Minha lista"},
    ]

    def profiles(self, reply):
        self._visit("/ProfilesGate", reply)
