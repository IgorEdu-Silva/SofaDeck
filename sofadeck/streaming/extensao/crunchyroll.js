Leitura.services["www.crunchyroll.com"] = {
  name: "Crunchyroll",
  tint: "#f47521",
  fill: 'header, [data-t="header-default"], #onetrust-consent-sdk { visibility: hidden !important }',
  shape: "tall",
  tabs: [["Início", "/pt-br/discover"], ["Novidades", "/pt-br/videos/new"], ["Populares", "/pt-br/videos/popular"], ["Em exibição", "/pt-br/simulcasts"], ["Minha lista", "/pt-br/watchlist"]],
  people: '[data-t="profile-item"], [class*="profile-item"] button',
  cards: 'a[href*="/series/"], a[href*="/watch/"]',

  searchUrl: text => `/pt-br/search?q=${encodeURIComponent(text)}`,

  kind() {
    if (/\/(login|register|premium|account)/.test(location.pathname)) return "outside";
    if (/\/watch\//.test(location.pathname)) return "player";
    if (/\/series\//.test(location.pathname)) return "title";
    return document.querySelector(this.people) && !document.querySelector(this.cards) ? "people" : "catalog";
  },

  profiles() {
    return [...document.querySelectorAll(this.people)].map(node => ({ name: Leitura.clean(node.innerText), picture: Leitura.picture(node) }));
  },

  choose(position) {
    document.querySelectorAll(this.people)[position]?.click();
  },

  nameOf: value => Leitura.clean(value).replace(/^(Reproduzir|Play)\s+(-\s+)?/i, "").replace(/^(?:Episódio|Episode)\s+(\S+)\s+-\s+/i, "$1. "),

  seasonName: value => Leitura.clean(value).replace(/\s+\d+\s+(Episódios?|Episodes?)$/i, ""),

  cardOf: link => link.closest('[data-t*="card"], [class*="browse-card"], [class*="playable-card--"]') ?? link,

  rows() {
    return Leitura.rows(this.cards, link => {
      const id = link.pathname.match(/\/(?:series|watch)\/([A-Z0-9]+)/)?.[1];
      const name = this.nameOf(link.title || link.getAttribute("aria-label") || link.innerText);
      return id && { id, name, picture: Leitura.picture(link) || Leitura.picture(this.cardOf(link)), url: link.pathname, seen: 0 };
    }, 40);
  },

  episodes() {
    const seen = new Map();
    for (const link of document.querySelectorAll('.erc-season-with-navigation a[href*="/watch/"], .erc-season-episode-list a[href*="/watch/"], [class*="season"] a[href*="/watch/"]')) {
      const id = link.pathname.match(/\/watch\/([A-Z0-9]+)/)?.[1];
      const name = this.nameOf(link.getAttribute("aria-label") || link.title);
      const before = seen.get(id) ?? { name: "", detail: "", picture: "", url: link.pathname };
      seen.set(id, { ...before, name: before.name || name, detail: before.detail || Leitura.clean(link.innerText.match(/\d+m\b/)?.[0]).replace("m", " min"), picture: before.picture || Leitura.picture(link) });
    }
    return [...seen.values()].filter(episode => episode.name);
  },

  trigger: () => document.querySelector('.seasons-select [role="button"], .erc-seasons-select [role="button"]'),

  options: () => [...document.querySelectorAll('.seasons-select [role="option"], .erc-seasons-select [role="option"], [class*="dropdown-content"] [role="option"]')],

  title() {
    const single = this.seasonName(this.trigger()?.innerText || document.querySelector('[class*="season"] h4')?.innerText);
    const position = Math.max(0, this.names?.indexOf(single) ?? 0);
    return {
      id: location.pathname.match(/\/series\/([A-Z0-9]+)/)?.[1],
      name: Leitura.clean(document.querySelector("h1")?.innerText),
      facts: Leitura.clean(document.querySelector('[data-t="series-meta-tags"]')?.innerText).replace(/^(BR )+/, "").replace(/,/g, "  ·  "),
      text: Leitura.clean(document.querySelector(".erc-series-description")?.innerText),
      picture: Leitura.picture(document.querySelector('[data-t="series-hero-background"]') ?? document.querySelector('[data-t="series-hero-container"]')),
      watch: document.querySelector('[data-t="start-watching-btn"]')?.closest("a")?.pathname ?? document.querySelector('[data-t="start-watching-btn"] a')?.pathname ?? "",
      seasons: this.names ?? (single ? [single] : []), season: position, episodes: this.episodes()
    };
  },

  async prepare() {
    const trigger = await Leitura.until(this.trigger, 8000);
    if (!trigger || this.names) return;
    trigger.click();
    const options = await Leitura.until(() => this.options().length && this.options(), 2000);
    if (options) this.names = options.map(option => this.seasonName(option.innerText));
    trigger.click();
  },

  async season(position) {
    const before = this.episodes()[0]?.url;
    this.trigger()?.click();
    const options = await Leitura.until(() => this.options().length && this.options(), 2000);
    options?.[position]?.click();
    await Leitura.until(() => this.episodes()[0] && this.episodes()[0].url !== before);
  }
};
