const ICONS = {
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/>',
  pause: '<path d="M8 5v14M16 5v14" stroke-width="4"/>',
  play: '<path d="M8 5v14l11-7z" fill="currentColor"/>',
  back: '<path d="M4 5v5h5"/><path d="M4.6 10A8 8 0 1 1 4 14"/><text x="12" y="16" font-size="7.5" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text>',
  forward: '<path d="M20 5v5h-5"/><path d="M19.4 10A8 8 0 1 0 20 14"/><text x="12" y="16" font-size="7.5" text-anchor="middle" fill="currentColor" stroke="none" font-weight="700">10</text>',
  list: '<rect x="3" y="4" width="7" height="6" rx="1.5"/><rect x="3" y="14" width="7" height="6" rx="1.5"/><path d="M14 7h7M14 17h7"/>'
};
const COLORS = ["#7fb7e6", "#f0b36b", "#8fd0a5", "#c9a2e8", "#e79a9a"];
const HIDE_AFTER = 5000;
const ROW_HEIGHT = 380;

const stage = document.getElementById("stage");
const icon = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
const safe = value => String(value ?? "").replace(/[&<>"']/g, letter => `&#${letter.charCodeAt(0)};`);
const art = address => address ? `<img class="art" src="${safe(address)}" alt="">` : "";
const clock = seconds => {
  const parts = [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, Math.floor(seconds) % 60];
  return (parts[0] ? parts : parts.slice(1)).map((part, index) => index ? String(part).padStart(2, "0") : part).join(":");
};
const spot = (row, column, classes, content, style = "") => `<div class="focusable ${classes}" data-r="${row}" data-c="${column}" style="${style}">${content}</div>`;
const hints = items => `<div class="hints">${items.map(([key, label]) => `<span><b>${key}</b>${label}</span>`).join("")}</div>`;

let tab;
let page = { kind: "waiting" };
let last = "";
let focus = [0, 0];
let columns = {};
let overlay = "";
let query = "";
let video = { time: 0, duration: 0, paused: false };
let shown = true;
let hideAt = 0;
let library = null;
let panelSeason = 0;
let busy = false;
let touched = false;
let wanted = [0, 0];

const send = (target, name, value) => chrome.tabs.sendMessage(tab.id, { target, name, value }).catch(() => null);
const at = (row, column) => stage.querySelector(`[data-r="${row}"][data-c="${column}"]`);
const rowOf = row => [...stage.querySelectorAll(`[data-r="${row}"]`)].map(item => +item.dataset.c).sort((a, b) => a - b);
const screenName = () => overlay || page.kind;
const wide = row => page.shape === "wide" || row.titles.some(title => title.seen || title.url.includes("/watch/"));
const activeTab = () => page.tabs.findIndex(([, address]) => address === page.address);
const cardOf = (row, column, title, shape) => spot(row, column, `card ${shape}`, `${art(title.picture)}<div class="name"><span>${safe(title.name)}</span></div>${title.seen ? `<div class="seen"><i style="width:${title.seen}%"></i></div>` : ""}`);
const seasonOf = () => library?.seasons.findIndex(season => season.episodes.some(episode => episode.url && page.address.startsWith(episode.url))) ?? -1;
const topBar = () => `<div class="top"><div class="brand">${safe(page.name)}</div>${spot(0, 0, "tab", icon("search"))}${page.tabs.map(([name], index) => spot(0, index + 1, `tab ${index === activeTab() ? "on" : ""}`, safe(name))).join("")}</div>`;

const SCREENS = {
  waiting: () => `<div class="screen center"><div class="wait">Carregando…</div></div>`,
  outside: () => "",
  people: () => `<div class="screen center"><h1>Quem está assistindo?</h1><div class="choices">${page.people.map(({ name, picture }, column) => `<div class="person">${spot(0, column, "face", art(picture) || safe(name[0]), `background:${COLORS[column % COLORS.length]}`)}${safe(name)}</div>`).join("")}</div></div>${hints([["◀ ▶", "Escolher"], ["A", "Entrar"]])}`,
  catalog: () => `<div class="screen"><div class="backdrop"></div>${topBar()}<div class="info"></div>
    <div class="rows"><div class="lift">${page.rows.map((row, index) => `<div class="row"><h3>${safe(row.name)}</h3><div class="line">${row.titles.map((title, column) => cardOf(index + 1, column, title, wide(row) ? "wide" : page.shape)).join("")}</div></div>`).join("")}</div>${page.rows.length ? "" : '<div class="wait">Procurando os títulos desta página…<br>Se ela pedir para entrar na conta, aperte F2 para ver o site.</div>'}</div>
    ${hints([["A", "Abrir"], ["B", "Voltar"], ["Y", "Buscar"], ["L R", "Trocar de seção"]])}</div>`,
  search: () => `<div class="screen"><div class="top"><div class="brand">${safe(page.name)}</div><div class="tab on">${icon("search")}&nbsp; Buscar</div></div>
    <div class="typed">${icon("search")}<span style="color:${query ? "var(--text)" : "var(--muted)"}">${safe(query) || "Digite um nome"}</span></div>
    <div class="keys">${[..."abcdefghijklmnopqrstuvwxyz0123456789"].map((letter, index) => spot(Math.floor(index / 6), index % 6, "key", letter)).join("")}${spot(6, 0, "key big", "Espaço")}${spot(6, 1, "key big", "Apagar")}${spot(7, 0, "key big", "Buscar", "grid-column:span 6")}</div>
    ${hints([["A", "Escolher"], ["B", "Voltar"], ["Y", "Buscar agora"]])}</div>`,
  title: () => {
    const title = page.title;
    return `<div class="screen"><div class="backdrop">${art(title.picture)}</div><div class="top"><div class="brand">${safe(page.name)}</div></div>
      <div class="info"><h2>${safe(title.name)}</h2><div class="facts">${safe(title.facts)}</div><p>${safe(title.text)}</p></div>
      <div class="actions">${spot(0, 0, "pill", "Assistir")}</div>
      <div class="seasons"><div class="line">${title.seasons.map((name, index) => spot(1, index, `tab ${index === title.season ? "on" : ""}`, safe(name))).join("")}</div></div>
      <div class="episodes"><div class="line">${title.episodes.map((episode, index) => `<div class="episode">${spot(2, index, "card", art(episode.picture))}<h4>${safe(episode.name)}</h4><small>${safe(episode.detail)}</small></div>`).join("")}</div></div>
      ${hints([["A", "Assistir"], ["B", "Voltar"]])}</div>`;
  },
  player: () => `<div class="over"><div class="shade"></div><div class="playing"><h2>${safe(page.heading)}</h2></div>
    <div class="sum" style="${video.paused ? "" : "display:none"}">${icon("pause")}</div>
    <div class="time"><span class="passed"></span>${spot(0, 0, "track", "<i></i><u></u>")}<span class="total"></span></div>
    <div class="controls">${spot(1, 0, "round", icon("back"))}${spot(1, 1, "round", icon(video.paused ? "play" : "pause"))}${spot(1, 2, "round", icon("forward"))}${seasonOf() >= 0 ? spot(1, 3, "list", `${icon("list")}Temporadas e episódios`) : ""}</div>
    ${hints([["◀ ▶", "Mover"], ["A", "Usar"], ["B", "Esconder ou sair"]])}</div>`,
  panel: () => `${SCREENS.player()}<div class="dim"></div><div class="panel"><h2>${safe(library.name)}</h2><div class="columns"><div class="column"><div class="lift">${library.seasons.map((season, index) => spot(index, 20, `season ${index === panelSeason ? "on" : ""}`, safe(season.name))).join("")}</div></div>
    <div class="window"><div class="lift">${library.seasons[panelSeason].episodes.map((episode, index) => spot(index, 21, "item", `<div class="card">${art(episode.picture)}</div><div><h4>${safe(episode.name)}</h4><small>${safe(episode.detail)}</small></div>${episode.url && page.address.startsWith(episode.url) ? '<div class="now">Assistindo</div>' : ""}`)).join("") || '<div class="wait">Abra esta temporada na página da série para ver os episódios.</div>'}</div></div></div>${hints([["A", "Assistir"], ["B", "Fechar a lista"]])}</div>`
};

function draw(target) {
  const screen = screenName();
  document.body.classList.toggle("watching", ["player", "panel"].includes(screen));
  stage.style.setProperty("--tint", page.tint ?? "#a3aab6");
  stage.innerHTML = SCREENS[screen]();
  if (target) focus = target;
  mark();
  if (document.body.classList.contains("watching")) progress();
}

function mark() {
  let item = at(...focus);
  if (!item) {
    const options = rowOf(focus[0]);
    if (!options.length && !rowOf(0).length) return;
    focus = options.length ? [focus[0], options[options.length - 1]] : [0, rowOf(0)[0]];
    item = at(...focus);
  }
  stage.querySelectorAll(".focus").forEach(other => other.classList.remove("focus"));
  item.classList.add("focus");
  columns[focus[0]] = focus[1];
  const line = item.closest(".line");
  if (line) {
    const box = item.closest(".episode") || item;
    const margin = line.closest(".seasons") ? 0 : 80;
    line.style.transform = `translateX(${-Math.max(0, Math.min(box.offsetLeft - margin - box.offsetWidth - 28, line.scrollWidth - (margin ? 1920 : 1760)))}px)`;
  }
  if (screenName() === "catalog") describe();
  if (screenName() === "panel") {
    const [row, column] = focus;
    const height = column === 21 ? 158 : 88;
    const visible = column === 21 ? 5 : 9;
    item.closest(".lift").style.transform = `translateY(${-Math.max(0, Math.min(row - 2, rowOfColumn(column) - visible)) * height}px)`;
  }
  if (touched && ["catalog", "title"].includes(page.kind) && !overlay) chrome.storage.session.set({ [`foco ${page.address}`]: focus });
}

const rowOfColumn = column => stage.querySelectorAll(`[data-c="${column}"]`).length;

function describe() {
  const row = Math.max(0, focus[0] - 1);
  const title = page.rows[row]?.titles[focus[0] ? focus[1] : 0];
  if (!title) return;
  stage.querySelector(".info").innerHTML = `<h2>${safe(title.name)}</h2>`;
  stage.querySelector(".backdrop").innerHTML = art(title.picture);
  stage.querySelector(".rows .lift").style.transform = `translateY(${-row * ROW_HEIGHT}px)`;
  if (row >= page.rows.length - 2) send("page", "more");
}

function progress() {
  const share = video.duration ? video.time / video.duration * 100 : 0;
  stage.querySelector(".passed").textContent = clock(video.time);
  stage.querySelector(".total").textContent = clock(video.duration);
  stage.querySelector(".track i").style.width = share + "%";
  stage.querySelector(".track u").style.left = share + "%";
  stage.querySelector(".over").classList.toggle("away", !shown && !overlay);
}

function show(value) {
  shown = value;
  hideAt = Date.now() + HIDE_AFTER;
  progress();
}

async function remember(title) {
  const known = library?.id === title.id ? library : { id: title.id, name: title.name, seasons: title.seasons.map(name => ({ name, episodes: [] })) };
  if (known.seasons.length !== title.seasons.length) known.seasons = title.seasons.map(name => ({ name, episodes: [] }));
  if (known.seasons[title.season]) known.seasons[title.season].episodes = title.episodes;
  library = known;
  await chrome.storage.session.set({ library });
}

async function follow() {
  const found = await send("page", "page");
  if (!found) return;
  const text = JSON.stringify(found);
  if (text !== last) {
    const moved = found.kind !== page.kind || found.address !== page.address;
    last = text;
    page = found;
    if (moved) {
      shown = true;
      hideAt = Date.now() + HIDE_AFTER;
    }
    if (page.kind === "title") await remember(page.title);
    if (moved) {
      overlay = "";
      columns = {};
      touched = false;
      const key = `foco ${page.address}`;
      const start = page.kind === "catalog" ? [1, 0] : page.kind === "player" ? [1, 1] : [0, 0];
      const saved = (await chrome.storage.session.get(key))[key];
      wanted = saved ?? start;
      draw([...wanted]);
    } else if (!overlay) draw(touched ? undefined : [...wanted]);
  }
}

async function watch() {
  if (page.kind !== "player") return;
  const status = await send("video", "status");
  if (!status) return;
  const changed = status.paused !== video.paused;
  video = status;
  if (changed) draw();
  else progress();
  if (shown && !overlay && !video.paused && Date.now() > hideAt) show(false);
}

function openTab(index) {
  const total = page.tabs.length;
  send("page", "open", page.tabs[(index + total) % total][1]);
}

function openSearch() {
  overlay = "search";
  query = "";
  draw([0, 0]);
}

function startSearch() {
  if (query.trim()) send("page", "search", query.trim());
}

function openEpisode(episode) {
  if (episode.url) send("page", "open", episode.url);
  else send("page", "episode", episode.position);
}

async function changeSeason(position) {
  if (busy) return;
  busy = true;
  await send("page", "season", position);
  busy = false;
}

function confirm() {
  const [row, column] = focus;
  const screen = screenName();
  if (screen === "people") send("page", "choose", column);
  else if (screen === "catalog") {
    if (row) send("page", "open", page.rows[row - 1].titles[column].url);
    else if (column) openTab(column - 1);
    else openSearch();
  } else if (screen === "search") {
    if (row === 7) startSearch();
    else {
      query = row === 6 ? (column ? query.slice(0, -1) : query + " ") : query + at(row, column).textContent;
      draw();
    }
  } else if (screen === "title") {
    if (row === 0 && page.title.watch) send("page", "open", page.title.watch);
    else if (row === 1) changeSeason(column);
    else if (row === 2) openEpisode(page.title.episodes[column]);
  } else if (screen === "panel") {
    if (column === 21) openEpisode(library.seasons[panelSeason].episodes[row]);
  } else if (screen === "player") {
    if (row === 0 || column === 1) send("video", "toggle").then(watch);
    else if (column === 3) {
      panelSeason = seasonOf();
      overlay = "panel";
      draw([Math.max(0, library.seasons[panelSeason].episodes.findIndex(episode => page.address.startsWith(episode.url))), 21]);
    } else seek(column ? 10 : -10);
  }
}

function seek(seconds) {
  video.time = Math.max(0, Math.min(video.duration, video.time + seconds));
  progress();
  send("video", "seek", seconds);
}

async function leave() {
  if (await send("page", "back") === "end") chrome.tabs.remove(tab.id);
}

function back() {
  if (overlay) {
    const target = overlay === "panel" ? [1, 3] : page.kind === "catalog" ? [1, 0] : [0, 0];
    overlay = "";
    draw(target);
  } else if (page.kind === "player" && shown && !video.paused) show(false);
  else leave();
}

function step(name) {
  let [row, column] = focus;
  const screen = screenName();
  if (screen === "player" && row === 0 && (name === "left" || name === "right")) {
    seek(name === "left" ? -10 : 10);
    return;
  }
  if (screen === "panel") {
    if (name === "left") focus = [panelSeason, 20];
    else if (name === "right") {
      if (at(0, 21)) focus = [0, 21];
    } else {
      const next = row + (name === "down" ? 1 : -1);
      if (!at(next, column)) return;
      focus = [next, column];
      if (column === 20) {
        panelSeason = next;
        draw();
        return;
      }
    }
    mark();
    return;
  }
  if (name === "left" || name === "right") {
    const options = rowOf(row);
    column = options[options.indexOf(column) + (name === "right" ? 1 : -1)];
    if (column === undefined) return;
  } else {
    const change = name === "down" ? 1 : -1;
    row += change;
    if (screen === "title" && !rowOf(row).length) row += change;
    const options = rowOf(row);
    if (!options.length) return;
    if (screen === "search") column = row === 7 ? 0 : row === 6 ? (focus[0] === 7 ? 0 : Math.floor(column / 3)) : focus[0] === 6 ? column * 3 : column;
    else if (screen === "player") column = row ? 1 : 0;
    else if (screen === "catalog" && row === 0) column = Math.max(0, activeTab()) + 1;
    else if (screen === "title" && row === 1) column = page.title.season;
    else column = columns[row] ?? options[0];
  }
  focus = [row, column];
  mark();
}

function press(name) {
  touched = true;
  if (screenName() === "player") {
    if (!shown) {
      if (name === "back") {
        leave();
        return;
      }
      show(true);
      focus = name === "left" || name === "right" ? [0, 0] : [1, 1];
      mark();
      if (name === "left" || name === "right") seek(name === "left" ? -10 : 10);
      else if (name === "confirm") confirm();
      return;
    }
    hideAt = Date.now() + HIDE_AFTER;
  }
  if (name === "confirm") confirm();
  else if (name === "back") back();
  else if (name === "search") {
    if (overlay === "search") startSearch();
    else if (page.kind === "catalog") openSearch();
  } else if (name === "l1" || name === "r1") {
    if (screenName() === "catalog") openTab(Math.max(0, activeTab()) + (name === "r1" ? 1 : -1));
  } else step(name);
}

const KEYS = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", Enter: "confirm", Escape: "back", Backspace: "back", y: "search", q: "l1", e: "r1" };
chrome.runtime.onMessage.addListener((message, sender) => {
  if (message.target === "screen" && sender.tab?.id === tab?.id && KEYS[message.key]) press(KEYS[message.key]);
});
addEventListener("keydown", event => {
  if (event.key === "F2") send("page", "hide");
  const name = KEYS[event.key];
  if (name) {
    event.preventDefault();
    press(name);
  }
});

const held = {};
function readPad() {
  const pad = [...navigator.getGamepads()].find(Boolean);
  if (!pad) return;
  const nintendo = /nintendo|pro controller|057e/i.test(pad.id);
  const down = index => pad.buttons[index]?.pressed;
  const [x = 0, y = 0] = pad.axes;
  const now = {
    left: down(14) || x < -0.55, right: down(15) || x > 0.55, up: down(12) || y < -0.55, down: down(13) || y > 0.55,
    confirm: down(nintendo ? 1 : 0), back: down(nintendo ? 0 : 1), search: down(nintendo ? 2 : 3), l1: down(4), r1: down(5)
  };
  for (const [name, active] of Object.entries(now)) {
    if (!active) delete held[name];
    else if (!(name in held)) {
      held[name] = Date.now() + 380;
      press(name);
    } else if (["left", "right", "up", "down"].includes(name) && Date.now() > held[name]) {
      held[name] = Date.now() + 110;
      press(name);
    }
  }
}

function fit() {
  stage.style.transform = `scale(${Math.min(innerWidth / 1920, innerHeight / 1080)}) translate(-50%,-50%)`;
}

async function begin() {
  tab = await chrome.tabs.getCurrent();
  library = (await chrome.storage.session.get("library")).library ?? null;
  addEventListener("resize", fit);
  fit();
  draw();
  await follow();
  setInterval(follow, 900);
  setInterval(watch, 400);
  setInterval(readPad, 16);
}

begin();
