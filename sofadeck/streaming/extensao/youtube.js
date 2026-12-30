Leitura.services["www.youtube.com"] = {
  name: "YouTube",
  tint: "#e02f2f",
  fill: `body * { visibility: hidden !important }
    #movie_player, .html5-video-container, #movie_player video, .ytp-caption-window-container, .ytp-caption-window-container *, .ytp-ad-skip-button-modern, .ytp-skip-ad-button { visibility: visible !important }
    #movie_player { position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important; background: #000 !important }
    #movie_player video { left: 0 !important; top: 0 !important; width: 100vw !important; height: 100vh !important; object-fit: contain !important }`,
  shape: "wide",
  tabs: [["Início", "/"], ["Inscrições", "/feed/subscriptions"], ["Histórico", "/feed/history"], ["Ver mais tarde", "/playlist?list=WL"], ["Música", "/channel/UC-9-kyTW8ZkZNDHQJ6FgpwQ"]],
  cards: 'a[href*="/watch?v="]',

  searchUrl: text => `/results?search_query=${encodeURIComponent(text)}`,

  kind: () => location.pathname === "/watch" ? "player" : /^\/(signin|account|tv)/.test(location.pathname) ? "outside" : "catalog",

  headings: "ytd-rich-shelf-renderer #title, ytd-shelf-renderer #title, ytd-item-section-renderer > #header #title",

  rows() {
    return Leitura.rows(this.cards, link => {
      if (link.closest("ytd-ad-slot-renderer, ytd-miniplayer, ytd-guide-renderer")) return null;
      const id = new URLSearchParams(link.search).get("v");
      const label = link.id === "video-title" || link.id === "video-title-link" || link.closest("h3") || link.querySelector("#video-title");
      const name = label ? Leitura.clean(link.title || link.innerText) : "";
      return id && { id, name, picture: `https://i.ytimg.com/vi/${id}/hqdefault.jpg`, url: `/watch?v=${id}`, seen: 0 };
    }, 12, this.headings);
  }
};
