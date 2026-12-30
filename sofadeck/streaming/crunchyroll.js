(() => {
  const PEOPLE = '[data-t="profile-item"], [class*="profile-item"] button';
  const CARDS = 'a[href*="/series/"], a[href*="/watch/"]';
  const HEADINGS = 'h1, h2, h3, [role="heading"]';
  const PER_ROW = 40;

  const clean = (value) => (value ?? "").replace(/\s+/g, " ").trim();
  const wait = (time) => new Promise((resolve) => setTimeout(resolve, time));
  const part = (selector, root = document) => root.querySelector(`[data-testid="${selector}"]`);

  async function until(check, limit = 6000) {
    for (const end = Date.now() + limit; Date.now() < end; await wait(120)) {
      const found = check();
      if (found) {
        return found;
      }
    }
    return null;
  }

  function image(node) {
    const found = [...(node?.querySelectorAll("img") ?? [])].map((item) => item.currentSrc || item.src).filter((address) => address.startsWith("http"));
    return found.find((address) => !address.includes("blur=")) ?? found[0]?.replace(/(,|%2C)blur=\d+/i, "") ?? "";
  }

  const larger = (address) => address.replace(/width=\d+/i, "width=1200").replace(/height=\d+/i, "height=675");
  const identify = (link) => link.pathname.match(/\/(series|watch)\/([A-Z0-9]+)/) ?? [];
  const nameOf = (value) => clean(value).replace(/^(Reproduzir|Play)\s+(-\s+)?/i, "").replace(/^(?:Episódio|Episode)\s+(\S+)\s+-\s+/i, "$1. ");
  const cardOf = (link) => link.closest('[data-t*="card"], [class*="browse-card--"], [class*="playable-card--"], [class*="search-show-card"], [class*="card--"]') ?? link;

  function headingOf(link) {
    for (let node = link.parentElement; node && node !== document.body; node = node.parentElement) {
      if (node.querySelectorAll(CARDS).length < 2) {
        continue;
      }
      const heading = [...node.querySelectorAll(HEADINGS)].find((item) => !item.closest(CARDS) && !item.querySelector(CARDS) && !cardOf(item).querySelector(CARDS) && clean(item.innerText));
      if (heading) {
        return { node, title: clean(heading.innerText) };
      }
    }
    return { node: document.body, title: "" };
  }

  function describe(link) {
    const [, kind, id] = identify(link);
    const card = cardOf(link);
    return id && {
      id, title: nameOf(link.title || link.getAttribute("aria-label") || (link.querySelector("img, figure") ? "" : link.innerText)),
      detail: clean(card.querySelector('[data-t="meta-tags"], [class*="meta-tags"]')?.innerText).replace(/^(?:[A-Z]{2}(?: |$))+/, ""),
      text: clean(card.querySelector('[class*="description"]')?.innerText),
      picture: image(link) || image(card), progress: 0, direct: kind === "watch",
    };
  }

  function rows() {
    const found = new Map();
    for (const link of document.querySelectorAll(CARDS)) {
      if (link.closest('header, footer, [data-t="series-hero-container"]')) {
        continue;
      }
      const item = describe(link);
      if (!item) {
        continue;
      }
      const { node, title } = headingOf(link);
      const row = found.get(node) ?? { title, items: new Map() };
      found.set(node, row);
      const before = row.items.get(item.id);
      row.items.set(item.id, before ? {
        ...before, title: before.title || item.title, detail: before.detail || item.detail, text: before.text || item.text, picture: before.picture || item.picture,
      } : item);
    }
    return [...found.values()].flatMap((row) => {
      const items = [...row.items.values()].filter((item) => item.title && item.picture).map((item) => ({ ...item, hero: larger(item.picture) }));
      return Array.from({ length: Math.ceil(items.length / PER_ROW) }, (_, position) => ({
        title: position ? "" : row.title, items: items.slice(position * PER_ROW, (position + 1) * PER_ROW),
      }));
    });
  }

  function read() {
    if (document.readyState === "loading" || !location.host.endsWith("crunchyroll.com")) {
      return { state: "", rows: [] };
    }
    if (document.querySelector('#challenge-form, #challenge-stage, iframe[src*="challenges.cloudflare"]') || /^(just a moment|um momento)/i.test(document.title)) {
      return { state: "verificar", rows: [] };
    }
    if (/\/login/.test(location.pathname) || /^\/(pt-br\/?)?$/.test(location.pathname) || document.querySelector('[data-t="signin-link"]')) {
      return { state: "entrar", rows: [] };
    }
    const found = rows();
    const people = found.length ? [] : [...document.querySelectorAll(PEOPLE)].map((node, id) => ({
      id, title: clean(node.innerText), detail: "", picture: image(node), profile: true,
    })).filter((item) => item.title);
    if (people.length) {
      return { state: "perfis", rows: [{ title: "Quem está assistindo?", items: people }] };
    }
    return { state: found.length ? "pronto" : document.querySelector('[class*="empty-state"], [class*="watchlist-empty"]') ? "vazio" : "", rows: found };
  }

  const seasonName = (value) => clean(value).replace(/\s+\d[\d.]*\s+(Episódios?|Episodes?)$/i, "");
  const trigger = () => document.querySelector('.seasons-select [role="button"], .erc-seasons-select [role="button"]');
  const seasonOptions = () => [...document.querySelectorAll('.seasons-select [role="option"], .erc-seasons-select [role="option"], [class*="dropdown-content"] [role="option"]')];

  function episodes() {
    const found = new Map();
    for (const list of document.querySelectorAll('.erc-season-with-navigation, .erc-season-episode-list, [data-t^="episode-card"]')) {
      for (const link of list.querySelectorAll('a[href*="/watch/"]')) {
        const card = link.closest('[data-t^="episode-card"], [class*="playable-card--"]') ?? link;
        const id = identify(link)[2];
        const title = nameOf(link.title || link.getAttribute("aria-label") || (/^\d+\s*m/.test(clean(link.innerText)) ? "" : link.innerText)).replace(/^(?:S\d+\s+)?E(\S+)\s+-\s+/, "$1. ");
        const before = found.get(id) ?? { id, title: "", detail: "", picture: "", progress: 0 };
        found.set(id, {
          ...before, title: before.title || title, picture: before.picture || image(card),
          detail: before.detail || clean(card.innerText).match(/\b(?:\d+h\s*)?\d+m\b/)?.[0].replace(/(\d+)m$/, "$1 min") || "",
        });
      }
    }
    return [...found.values()].filter((episode) => episode.title);
  }

  async function openSeasons() {
    for (let attempt = 0; attempt < 4; attempt += 1) {
      if (!seasonOptions().length) {
        trigger()?.click();
      }
      if (await until(() => seasonOptions().length, 700)) {
        return true;
      }
    }
    return false;
  }

  async function details(id) {
    const heading = await until(() => location.pathname.includes(id) && document.querySelector("h1"), 9000);
    if (!heading) {
      return null;
    }
    await until(() => episodes().length, 5000);
    const single = seasonName(trigger()?.innerText || document.querySelector('[class*="season"] h4')?.innerText);
    let seasons = single ? [single] : [];
    if (trigger() && await openSeasons()) {
      seasons = seasonOptions().map((item) => seasonName(item.innerText));
      trigger().click();
    }
    const listed = episodes();
    const hero = document.querySelector('[data-t="series-hero-background"]') ?? document.querySelector('[data-t="series-hero-container"]');
    const start = [...document.querySelectorAll('a[href*="/watch/"]')].find((link) => link.querySelector('[data-t="start-watching-btn"]') || link.closest('[data-t="start-watching-btn"]') || link.matches('[data-t="start-watching-btn"]'));
    return {
      name: clean(heading.innerText), detail: clean(document.querySelector('[data-t="series-meta-tags"]')?.innerText).replace(/^\W*(?:[A-Z]{2}(?: |$))+\W*/, ""),
      text: clean(document.querySelector('.erc-series-description, [class*="series-description"]')?.innerText || document.querySelector('meta[name="description"]')?.content),
      picture: image(hero), watch: (start && identify(start)[2]) || listed[0]?.id || "",
      seasons: listed.length && !seasons.length ? ["Episódios"] : seasons, season: Math.max(0, seasons.indexOf(single)), episodes: listed,
    };
  }

  async function season(position) {
    const before = episodes()[0]?.id;
    if (!await openSeasons()) {
      return null;
    }
    seasonOptions()[position]?.click();
    await until(() => episodes()[0] && episodes()[0].id !== before, 5000);
    return episodes();
  }

  const entries = (menu) => [...(menu?.querySelectorAll('[role="menuitemradio"]') ?? [])];
  const subtitleMenu = () => part("audio-text-track-menu") && [...part("audio-text-track-menu").querySelectorAll('[role="menu"]')].at(-1);
  const qualityMenu = () => [...(part("bottom-right-controls-stack")?.querySelectorAll('[role="menu"]') ?? [])].findLast((menu) => !menu.closest('[data-testid="audio-text-track-menu"]') && !menu.querySelector('[role="menu"], [data-testid="audio-text-track-menu"]') && entries(menu).length);
  const MENUS = {
    subtitles: { button: "track-selection-button", find: subtitleMenu },
    qualities: { button: "player-settings-menu-button", find: qualityMenu },
  };

  async function within(kind, work) {
    const { button, find } = MENUS[kind];
    const opened = part(button)?.getAttribute("aria-expanded") === "true";
    if (!part(button)) {
      return [];
    }
    if (!opened) {
      part(button).click();
    }
    const menu = await until(() => entries(find()).length && find(), 1200);
    const found = menu ? work(entries(menu)) : [];
    if (part(button)?.getAttribute("aria-expanded") === "true") {
      part(button).click();
    }
    return found;
  }

  const list = (items) => items.map((item, id) => ({ id, name: clean(item.getAttribute("aria-label")), chosen: item.getAttribute("aria-checked") === "true" }));

  async function options() {
    if (!part("player-controls-root")) {
      return null;
    }
    const subtitles = await within("subtitles", list);
    return { subtitles: subtitles.length > 1 ? subtitles : [], qualities: await within("qualities", list) };
  }

  return {
    read, details, season, options, choose: (position) => document.querySelectorAll(PEOPLE)[position]?.click(),
    subtitle: (position) => within("subtitles", (items) => items[position]?.click()),
    quality: (position) => within("qualities", (items) => items[position]?.click()),
  };
})()
