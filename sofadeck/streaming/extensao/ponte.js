(() => {
  const service = Leitura.services[location.host];
  const frame = document.createElement("iframe");
  const FILL = "html, body { overflow: hidden !important; background: #000 !important }";
  const style = document.createElement("style");
  const BASE = "html { scrollbar-width: none !important }";
  let visible = true;
  let prepared = "";

  function place() {
    if (!document.documentElement) return;
    const kind = service.kind();
    const shown = visible && kind !== "outside";
    if (!frame.isConnected) document.documentElement.append(frame, style);
    frame.style.setProperty("display", shown ? "block" : "none", "important");
    style.textContent = shown && kind === "player" ? FILL + service.fill : shown ? BASE : "";
    if (shown && document.activeElement !== frame) frame.focus();
    if (kind === "title" && prepared !== location.pathname) {
      prepared = location.pathname;
      service.names = undefined;
      service.prepare?.();
    }
  }

  const COMMANDS = {
    page: () => {
      const kind = service.kind();
      const base = { kind, address: location.pathname + location.search, name: service.name, tint: service.tint, shape: service.shape, tabs: service.tabs };
      if (kind === "people") return { ...base, people: service.profiles() };
      if (kind === "catalog") return { ...base, rows: service.rows() };
      if (kind === "title") return { ...base, title: service.title() };
      return { ...base, heading: document.title.replace(/ - (YouTube|Assista na Crunchyroll|Crunchyroll)$|^\(\d+\) /g, "") };
    },
    open: url => location.assign(new URL(url, location.origin)),
    search: text => location.assign(service.searchUrl(text)),
    choose: position => service.choose(position),
    season: position => service.season(position),
    episode: position => service.episode?.(position),
    more: () => scrollTo(0, document.documentElement.scrollHeight),
    back: () => {
      const place = address => {
        const { pathname, search } = new URL(address);
        return pathname.match(/\/(?:watch|series)\/[A-Z0-9]+/)?.[0] ?? pathname + search;
      };
      const current = navigation.currentEntry.index;
      const previous = navigation.entries().slice(0, current).findLastIndex(entry => entry.url && place(entry.url) !== place(location.href));
      if (previous < 0) return "end";
      history.go(previous - current);
    },
    hide: () => { visible = false; place(); }
  };

  chrome.runtime.onMessage.addListener((message, _sender, reply) => {
    if (message.target !== "page") return;
    Promise.resolve(COMMANDS[message.name](message.value)).then(answer => reply(answer ?? true));
    return true;
  });

  addEventListener("keydown", event => {
    if (event.key === "F2") {
      event.preventDefault();
      visible = !visible;
      place();
    } else if (frame.style.display === "block" && !event.ctrlKey && !event.altKey && !event.metaKey) {
      event.preventDefault();
      event.stopImmediatePropagation();
      frame.focus();
      chrome.runtime.sendMessage({ target: "screen", key: event.key }).catch(() => {});
    }
  }, true);

  frame.src = chrome.runtime.getURL("tela.html");
  frame.allow = "gamepad; autoplay; fullscreen";
  frame.setAttribute("allowtransparency", "true");
  frame.style.cssText = "all:initial;position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;border:0!important;z-index:2147483647!important;color-scheme:light!important";
  setInterval(place, 400);
  place();
})();
