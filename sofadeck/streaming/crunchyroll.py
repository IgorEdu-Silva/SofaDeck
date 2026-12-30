from .service import FOLDER
from .site import SiteService


class Crunchyroll(SiteService):
    id = "sofadeck.crunchyroll"
    name = "Crunchyroll"
    icon = str(FOLDER / "icones/crunchyroll.svg")
    profile = "crunchyroll"
    root = "https://www.crunchyroll.com"
    sign_in_url = f"{root}/pt-br/login"
    sign_in_pages = r"https://sso\.crunchyroll\.com/"
    inside_pages = r"https://www\.crunchyroll\.com/(?![^?]*(login|profile|activat))"
    sign_in_buttons = ("Próximo", "Entrar")
    chooses_profile = True
    login_cookie = "etp_rt"
    signed_out_reads = 8
    skip_label = "Pular abertura"
    tint = "#f47521"
    fullscreen_key = True
    has_quality = True
    preloads = False
    reads_options_always = False
    paths = {
        "inicio": "/pt-br/discover", "novidades": "/pt-br/videos/new", "populares": "/pt-br/videos/popular",
        "temporada": "/pt-br/simulcasts", "lista": "/pt-br/watchlist",
    }
    search_path = "/pt-br/search?q="
    title_path = "/pt-br/series/"
    watch_path = "/pt-br/watch/"
    signed_out = "Entre na sua conta da Crunchyroll para ver o catálogo e assistir."
    notice = (
        "É preciso ter uma assinatura da Crunchyroll para assistir.",
        "Usa o navegador instalado no computador, sem mostrar a janela dele, em um perfil separado do seu.",
        "O catálogo é lido da página da Crunchyroll com a sua conta. Se a página mudar, ele pode parar de aparecer.",
        "Se você entrar na sua conta, o login fica guardado só nesse perfil, em ~/.local/share/sofadeck.",
        "O último catálogo mostrado fica guardado neste computador, para abrir mais rápido.",
        "Baixa o bloqueador de anúncios uBlock Origin Lite da página oficial dele (cerca de 10 MB) e o mantém atualizado. Ele só vale dentro do SofaDeck.",
    )
    sections = [
        {"key": "inicio", "name": "Início"},
        {"key": "novidades", "name": "Novidades"},
        {"key": "populares", "name": "Populares"},
        {"key": "temporada", "name": "Em exibição"},
        {"key": "lista", "name": "Minha lista"},
    ]
