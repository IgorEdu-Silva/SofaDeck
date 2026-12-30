(() => {
  const PROFILES = '[data-uia^="profile-selector+tile"], a.profile-link, a[href*="SwitchProfile"], [data-uia^="action-select-profile"]';
  const CARDS = 'a[href*="jbv="], a[href*="/watch/"], a[href*="/title/"]';
  const HEADING = "h1, h2, h3, .row-header-title, .rowTitle";
  const PER_ROW = 40;

  const clean = (value) => (value ?? "").replace(/\s+/g, " ").trim();
  const label = (node) => clean(node.getAttribute("aria-label") || node.querySelector("[alt]")?.alt || node.innerText);
  const wait = (time) => new Promise((resolve) => setTimeout(resolve, time));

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
    const picture = node?.querySelector("img[src^=http]");
    const larger = picture?.srcset.split(",").find((source) => source.trim().endsWith("2x"));
    return larger?.trim().split(" ")[0] || picture?.src || node?.querySelector('[style*="url("]')?.style.backgroundImage.match(/url\("(http[^"]+)"\)/)?.[1] || "";
  }

  function identify(link) {
    const address = new URL(link.href);
    return address.searchParams.get("jbv") ?? address.pathname.match(/\/(?:watch|title)\/(\d+)/)?.[1];
  }

  function progressOf(node) {
    const bar = node?.querySelector('progress, [role="progressbar"]');
    if (!bar) {
      return 0;
    }
    const value = Number(bar.value ?? bar.getAttribute("aria-valuenow") ?? 0);
    const limit = Number(bar.max ?? bar.getAttribute("aria-valuemax") ?? 1) || 1;
    return value / limit || (parseFloat(bar.querySelector('[style*="width"]')?.style.width) || 0) / 100;
  }

  function known() {
    try {
      return netflix.appContext.state.graphqlClient.cache.extract();
    } catch {
      return {};
    }
  }

  function about(cache, id) {
    const entry = cache[`Show:{"videoId":${id}}`] ?? cache[`Movie:{"videoId":${id}}`] ?? {};
    const tags = Object.entries(entry).find(([name, value]) => name.startsWith("textEvidence") && name.includes("TAGS") && value?.[0]?.text)?.[1][0].text;
    return {
      name: entry.title ?? "",
      detail: [entry.latestYear ?? entry.releaseYear, entry.numSeasonsLabel, entry.contentAdvisory?.certificationValue].filter(Boolean).join(" · "),
      text: tags ?? "",
    };
  }

  function profiles() {
    return [...document.querySelectorAll(PROFILES)].map((node, position) => ({
      id: position, title: label(node), detail: "", picture: image(node), profile: true,
    })).filter((item) => item.title);
  }

  function headingOf(link) {
    for (let node = link.parentElement; node && node !== document.body; node = node.parentElement) {
      const heading = [...node.querySelectorAll(HEADING)].find((item) => !item.closest(CARDS) && clean(item.innerText));
      if (heading) {
        return { node, title: clean(heading.innerText.trim().split("\n")[0]) };
      }
    }
    return { node: document.body, title: "" };
  }

  function titles() {
    const cache = known();
    const rows = new Map();
    for (const link of document.querySelectorAll(CARDS)) {
      const id = identify(link);
      const facts = id && about(cache, id);
      const title = id && (label(link) || facts.name);
      if (!title) {
        continue;
      }
      const { node, title: heading } = headingOf(link);
      const row = rows.get(node) ?? { title: heading, items: new Map() };
      rows.set(node, row);
      const before = row.items.get(id);
      if (!before?.picture) {
        row.items.set(id, { id, title, detail: facts.detail, text: facts.text, picture: image(link), progress: progressOf(link) });
      }
    }
    return [...rows.values()].flatMap((row) => {
      const items = [...row.items.values()].filter((item) => item.picture);
      return Array.from({ length: Math.ceil(items.length / PER_ROW) }, (_, part) => ({
        title: part ? "" : row.title, items: items.slice(part * PER_ROW, (part + 1) * PER_ROW),
      }));
    });
  }

  function read() {
    if (document.readyState === "loading" || !location.host.endsWith("netflix.com")) {
      return { state: "", rows: [] };
    }
    const landing = !/^\/(browse|latest|search|title|SwitchProfile|ProfilesGate|profiles)/.test(location.pathname);
    if (landing || document.querySelector('input[name="userLoginId"], input[name="password"]')) {
      return { state: "entrar", rows: [] };
    }
    const rows = titles();
    const people = rows.length ? [] : profiles();
    if (people.length) {
      return { state: "perfis", rows: [{ title: "Quem está assistindo?", square: true, items: people }] };
    }
    const avatar = document.querySelector('[data-uia="navigation+profile-menu+Avatar"]')?.src ?? "";
    return { state: rows.length ? "pronto" : "", rows, avatar };
  }

  const toggle = () => document.querySelector('[data-uia="episode-selector"] [data-uia="dropdown-toggle"]');
  const seasonItems = () => [...document.querySelectorAll('[data-uia="dropdown-menu-item"]')].filter((item) => item.innerText.includes("("));
  const cards = () => [...document.querySelectorAll('[data-uia="episode-selector"] [data-uia="titleCard--container"]')];
  const seasonName = (value) => clean(value.split("(")[0]);

  function episodeOf(card) {
    const context = card.querySelector("[data-ui-tracking-context]")?.dataset.uiTrackingContext ?? "{}";
    const id = JSON.parse(decodeURIComponent(context)).video_id;
    const number = clean(card.querySelector(".titleCard-title_index")?.innerText);
    return {
      id: String(id ?? ""), title: [number, clean(card.getAttribute("aria-label"))].filter(Boolean).join(". "),
      detail: clean(card.innerText).match(/\b(?:\d+\s*h\s*)?\d+\s*m(?:in)?\b/)?.[0].replace(/(\d+)\s*m(?:in)?$/, "$1 min") ?? "",
      picture: image(card), progress: progressOf(card),
    };
  }

  async function openMenu() {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      if (!seasonItems().length) {
        toggle()?.click();
      }
      if (await until(() => seasonItems().length, 700)) {
        return true;
      }
    }
    return false;
  }

  async function episodes() {
    const more = document.querySelector('[data-uia="episode-selector"] [data-uia*="expand"], .episodeSelector-container button[aria-label*="more" i], .episodeSelector-container .section-expandButton');
    if (more) {
      const before = cards().length;
      more.click();
      await until(() => cards().length > before, 1500);
    }
    return cards().map(episodeOf).filter((episode) => episode.id);
  }

  async function details(id) {
    const ready = await until(() => location.pathname.includes(id) && document.querySelector('[data-uia="preview-modal-synopsis"]'), 9000);
    if (!ready) {
      return null;
    }
    const series = Boolean(known()[`Show:{"videoId":${id}}`]);
    await until(() => cards().length, series ? 6000 : 1500);
    const facts = about(known(), id);
    const single = seasonName(toggle()?.innerText ?? "");
    let seasons = single ? [single] : [];
    if (toggle() && await openMenu()) {
      seasons = seasonItems().map((item) => seasonName(item.innerText));
      toggle().click();
    }
    const pictures = [...document.querySelectorAll('[class*="previewModal"] img[src^=http]')].filter((item) => !item.closest('[data-uia="titleCard--container"]'));
    const largest = pictures.sort((first, second) => second.naturalWidth - first.naturalWidth)[0];
    const listed = await episodes();
    return {
      name: facts.name || clean(document.querySelector('[class*="previewModal"] img[alt]:not([alt=""])')?.alt), detail: facts.detail,
      text: clean(ready.innerText), picture: largest?.src ?? "",
      seasons: listed.length && !seasons.length ? ["Episódios"] : seasons, season: Math.max(0, seasons.indexOf(single)), episodes: listed,
    };
  }

  async function season(position) {
    const before = cards()[0] && episodeOf(cards()[0]).id;
    if (!await openMenu()) {
      return null;
    }
    seasonItems()[position].click();
    await until(() => cards()[0] && episodeOf(cards()[0]).id !== before, 5000);
    return episodes();
  }

  function language(code, fallback) {
    try {
      const name = new Intl.DisplayNames(["pt-BR"], { type: "language" }).of(code);
      return name[0].toUpperCase() + name.slice(1);
    } catch {
      return fallback;
    }
  }

  function session() {
    const players = netflix.appContext.state.playerApp?.getAPI?.()?.videoPlayer;
    const id = players?.getAllPlayerSessionIds().find((name) => name.startsWith("watch"));
    return id && players.getVideoPlayerBySessionId(id);
  }

  function subtitleName(track) {
    if (track.isNoneTrack || track.isForcedNarrative) {
      return "Desligadas";
    }
    return language(track.bcp47, track.displayName) + (track.rawTrackType === "CLOSEDCAPTIONS" ? " (com descrição de sons)" : "");
  }

  function options() {
    const player = session();
    if (!player) {
      return null;
    }
    const chosen = player.getTimedTextTrack()?.trackId;
    const subtitles = player.getTimedTextTrackList().map((track) => ({ id: track.trackId, name: subtitleName(track), chosen: track.trackId === chosen }));
    return { subtitles: subtitles.length > 1 ? subtitles : [], qualities: [] };
  }

  function subtitle(id) {
    const player = session();
    player.setTimedTextTrack(player.getTimedTextTrackList().find((track) => track.trackId === id));
  }

  return { read, details, season, options, subtitle, choose: (position) => document.querySelectorAll(PROFILES)[position]?.click() };
})()
