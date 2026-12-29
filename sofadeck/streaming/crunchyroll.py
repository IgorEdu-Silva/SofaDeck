import json
import re

from PySide6.QtCore import QObject, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .service import FOLDER, Service, result

ENDPOINT = "https://graphql.anilist.co"
SITE = "Crunchyroll"
SORTS = {"inicio": "TRENDING_DESC", "populares": "POPULARITY_DESC", "notas": "SCORE_DESC"}
ROW = 10
EPISODE = re.compile(r"^Episode (\d+)(?: - (.*))?$")
TIMEOUT = 15000
QUERY = """query($page:Int,$sort:[MediaSort],$search:String,$status:MediaStatus,$genre:String){
Page(page:$page,perPage:40){pageInfo{hasNextPage} media(type:ANIME,isAdult:false,licensedBy_in:["Crunchyroll"],
sort:$sort,search:$search,status:$status,genre:$genre){id title{userPreferred english} seasonYear episodes averageScore
bannerImage coverImage{extraLarge} externalLinks{site url} streamingEpisodes{title url thumbnail site}}}}"""
GENRES = {
    "acao": "Action", "aventura": "Adventure", "comedia": "Comedy", "fantasia": "Fantasy", "romance": "Romance",
}


def secure(url):
    return url.replace("http://", "https://", 1)


class Crunchyroll(Service):
    id = "sofadeck.crunchyroll"
    name = SITE
    icon = str(FOLDER / "icones/crunchyroll.svg")
    profile = "crunchyroll"
    controlled = False
    sign_in_url = "https://www.crunchyroll.com/login"
    notice = (
        "O catálogo vem do AniList, um site público sobre animes. As buscas são enviadas para ele.",
        "Os episódios abrem na página oficial do Crunchyroll, em um perfil do navegador separado do seu. Parte deles exige assinatura.",
        "Se você entrar na sua conta, o login fica guardado só nesse perfil, em ~/.local/share/sofadeck.",
        "O bloqueador de anúncios é instalado por você, uma vez, em Opções.",
    )
    sections = [
        {"key": "inicio", "name": "Em alta"},
        {"key": "temporada", "name": "Em exibição"},
        {"key": "populares", "name": "Populares"},
        {"key": "notas", "name": "Melhores notas"},
        {"key": "acao", "name": "Ação"},
        {"key": "aventura", "name": "Aventura"},
        {"key": "comedia", "name": "Comédia"},
        {"key": "fantasia", "name": "Fantasia"},
        {"key": "romance", "name": "Romance"},
    ]

    def __init__(self, hub):
        super().__init__(hub)
        self.network = QNetworkAccessManager(hub if isinstance(hub, QObject) else None)

    def _ask(self, variables, reply):
        request = QNetworkRequest(QUrl(ENDPOINT))
        request.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
        request.setTransferTimeout(TIMEOUT)
        answer = self.network.post(request, json.dumps({"query": QUERY, "variables": variables}).encode())

        def finish():
            answer.deleteLater()
            try:
                if answer.error() != QNetworkReply.NetworkError.NoError:
                    raise ValueError
                page = json.loads(bytes(answer.readAll().data()))["data"]["Page"]
            except (ValueError, KeyError, TypeError):
                reply(result(state="erro", message="O catálogo de animes não respondeu. Tente de novo em instantes."))
                return
            items = [item for media in page["media"] if (item := self._item(media))]
            rows = [{"title": "", "tall": True, "items": items[start:start + ROW]} for start in range(0, len(items), ROW)]
            following = {**variables, "page": variables["page"] + 1} if page["pageInfo"]["hasNextPage"] else None
            reply(result(
                rows, state="pronto" if rows else "vazio", message="" if rows else "Nenhum anime encontrado.",
                more=json.dumps(following) if following else "",
            ))

        answer.finished.connect(finish)

    @staticmethod
    def _item(media):
        links = [link["url"] for link in media["externalLinks"] if link["site"] == SITE and link["url"]]
        if not links:
            return None
        episodes = [episode for episode in media["streamingEpisodes"] if episode["site"] == SITE]
        facts = [
            str(media["seasonYear"] or ""), f"{media['episodes']} episódios" if media["episodes"] else "",
            f"Nota {media['averageScore'] / 10:.1f}".replace(".", ",") if media["averageScore"] else "",
        ]
        return {
            "id": str(media["id"]), "title": media["title"]["english"] or media["title"]["userPreferred"],
            "detail": " · ".join(fact for fact in facts if fact), "picture": media["coverImage"]["extraLarge"],
            "hero": media["bannerImage"] or "", "target": secure(links[0]), "episodes": episodes, "series": True,
        }

    def load(self, section, reply):
        variables = {"page": 1, "sort": [SORTS.get(section, "POPULARITY_DESC")]}
        if section == "temporada":
            variables.update(status="RELEASING", sort=["TRENDING_DESC"])
        if section in GENRES:
            variables["genre"] = GENRES[section]
        self._ask(variables, reply)

    def search(self, text, reply):
        self._ask({"page": 1, "search": text, "sort": ["SEARCH_MATCH"]}, reply)

    def more(self, token, reply):
        self._ask(json.loads(token), reply)

    @staticmethod
    def _episode(episode, series):
        match = EPISODE.match(episode["title"])
        number = int(match.group(1)) if match else 0
        return number, {
            "id": episode["url"], "title": f"{number}. {match.group(2) or 'Episódio'}" if match else episode["title"],
            "detail": series["title"], "picture": secure(episode["thumbnail"] or ""), "hero": series["hero"],
            "target": secure(episode["url"]), "episodes": [],
        }

    def open(self, item, reply):
        if not item.get("episodes"):
            self.hub.play(item, item["target"])
            return
        episodes = [
            episode for _, episode in sorted((self._episode(each, item) for each in item["episodes"]), key=lambda pair: pair[0])
        ]
        rows = [{"title": "", "items": episodes[start:start + ROW]} for start in range(0, len(episodes), ROW)]
        page = {"title": "", "items": [{**item, "title": "Abrir a página da série", "detail": item["title"], "episodes": []}]}
        reply({**result([*rows, page]), "title": item["title"]})
