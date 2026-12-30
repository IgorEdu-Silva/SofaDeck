Leitura.services["www.netflix.com"] = {
  name: "Netflix",
  tint: "#d8202a",
  fill: '[data-uia="controls-standard"] { opacity: 0 !important }',
  shape: "wide",
  language: "/br",
  tabs: [["Início", "/browse"], ["Séries", "/browse/genre/83"], ["Filmes", "/browse/genre/34399"], ["Novidades", "/latest"], ["Minha lista", "/browse/my-list"]],
  people: '[data-uia^="profile-selector+tile"], a.profile-link, [data-uia^="action-select-profile"]',
  cards: 'a[href*="/title/"], a[href*="/watch/"]',

  searchUrl: text => `/search?q=${encodeURIComponent(text)}`,

  kind() {
    const path = location.pathname.replace(/^\/[a-z]{2}(-[a-z]{2})?(?=\/|$)/, "");
    if (/^\/(login|signup|signin|logout|account)/i.test(path) || path === "" || path === "/") return "outside";
    if (path.startsWith("/watch/")) return "player";
    if (document.querySelector(this.people) && !document.querySelector(this.cards)) return "people";
    return path.startsWith("/title/") || new URLSearchParams(location.search).has("jbv") ? "title" : "catalog";
  },

  profiles() {
    return [...document.querySelectorAll(this.people)].map(node => ({ name: Leitura.clean(node.innerText), picture: Leitura.picture(node) }));
  },

  choose(position) {
    document.querySelectorAll(this.people)[position]?.click();
  },

  rows() {
    return Leitura.rows(this.cards, link => {
      const id = link.pathname.match(/\/(?:title|watch)\/(\d+)/)?.[1];
      const name = Leitura.clean(link.getAttribute("aria-label") || link.querySelector("[alt]")?.alt || link.innerText).replace(/^(Go to|Ir para) /, "");
      const card = link.closest('[class*="slider-item"], [class*="card"], li') ?? link;
      const seen = parseFloat(card.querySelector('[class*="progress"] [style*="width"]')?.style.width) || 0;
      return id && !link.hash && { id, name, picture: Leitura.picture(link) || Leitura.picture(card), url: `/title/${id}`, seen };
    }, 40);
  },

  episodeCards: () => [...document.querySelectorAll('[data-uia="episode-card"], [data-uia="titleCard--container"]')],

  title() {
    const id = location.pathname.match(/\/title\/(\d+)/)?.[1] ?? new URLSearchParams(location.search).get("jbv");
    const data = JSON.parse([...document.querySelectorAll('script[type="application/ld+json"]')].map(item => item.textContent).find(text => /"(TVSeries|Movie)"/.test(text)) ?? "{}");
    const modal = document.querySelector('[data-uia="previewModal--container"], .previewModal--container');
    const select = document.querySelector('[data-uia="season-selector"] select');
    const menu = document.querySelector('[data-uia="dropdown-toggle"]');
    return {
      id,
      name: data.name || modal?.querySelector("img[alt]")?.alt || Leitura.clean(document.querySelector("h1, h2")?.innerText),
      facts: [data.genre, data.contentRating && `Classificação ${data.contentRating}`].filter(Boolean).join("  ·  "),
      text: data.description || Leitura.clean(modal?.querySelector('[data-uia*="synopsis"], .preview-modal-synopsis')?.innerText),
      picture: data.image || Leitura.picture(modal),
      watch: `/watch/${id}`,
      seasons: select ? [...select.options].map(option => option.text) : menu ? [Leitura.clean(menu.innerText)] : [],
      season: select?.selectedIndex ?? 0,
      episodes: this.episodeCards().map((card, position) => ({
        name: Leitura.clean(card.querySelector('[data-uia="episode-title"], .titleCard-title_text, h3')?.innerText),
        detail: Leitura.clean(card.innerText.match(/\d+\s*min/)?.[0]),
        picture: Leitura.picture(card), url: card.querySelector('a[href*="/watch/"]')?.pathname ?? "", position
      })).filter(episode => episode.name)
    };
  },

  async season(position) {
    const select = document.querySelector('[data-uia="season-selector"] select');
    if (!select || select.selectedIndex === position) return;
    const before = this.episodeCards()[0]?.innerText;
    Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(select, select.options[position].value);
    select.dispatchEvent(new Event("change", { bubbles: true }));
    await Leitura.until(() => this.episodeCards()[0] && this.episodeCards()[0].innerText !== before);
  },

  episode(position) {
    this.episodeCards()[position]?.click();
  }
};
