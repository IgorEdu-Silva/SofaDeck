(() => {
  const TITLE = /\/(?:watch|title)\/(\d+)/;
  const PROFILES = 'a.profile-link, a[href*="SwitchProfile"], [data-uia^="action-select-profile"]';
  const HEADING = "h1, h2, h3, .row-header-title, .rowTitle";

  const label = (node) => (node.getAttribute("aria-label") || node.querySelector("[alt]")?.alt || node.innerText || "").trim();
  const image = (node) => node?.querySelector("img[src^=http]")?.src || (node && getComputedStyle(node.querySelector('[style*="url("]') ?? node).backgroundImage.match(/url\("(http[^"]+)"\)/)?.[1]) || "";

  function profiles() {
    return [...document.querySelectorAll(PROFILES)].map((node, position) => ({
      id: position, title: label(node), detail: "", picture: image(node), profile: true,
    })).filter((item) => item.title);
  }

  function headingOf(link) {
    for (let node = link.parentElement; node && node !== document.body; node = node.parentElement) {
      const heading = [...node.querySelectorAll(HEADING)].find((item) => !item.closest("a[href*='/watch/'], a[href*='/title/']") && item.innerText.trim());
      if (heading) {
        return { node, title: heading.innerText.trim().split("\n")[0] };
      }
    }
    return { node: document.body, title: "" };
  }

  function titles() {
    const rows = new Map();
    for (const link of document.querySelectorAll('a[href*="/watch/"], a[href*="/title/"]')) {
      const id = link.href.match(TITLE)?.[1];
      const title = label(link);
      if (!id || !title) {
        continue;
      }
      const { node, title: heading } = headingOf(link);
      const row = rows.get(node) ?? { title: heading, items: new Map() };
      rows.set(node, row);
      if (!row.items.has(id)) {
        const card = link.closest('[class*="card"], [class*="slider-item"], li') ?? link;
        const progress = parseFloat(card.querySelector('[class*="progress"] [style*="width"]')?.style.width) || 0;
        row.items.set(id, { id, title, detail: "", picture: image(link) || image(card), progress: progress / 100 });
      }
    }
    return [...rows.values()].map((row) => ({ title: row.title, items: [...row.items.values()] })).filter((row) => row.items.length);
  }

  function read() {
    if (document.readyState === "loading" || !location.host.endsWith("netflix.com")) {
      return { state: "", rows: [] };
    }
    const landing = !/^\/(browse|latest|search|title|SwitchProfile|profiles)/.test(location.pathname);
    if (landing || document.querySelector('input[name="userLoginId"], input[name="password"]')) {
      return { state: "entrar", rows: [] };
    }
    const people = profiles();
    const rows = titles();
    if (people.length && !rows.length) {
      return { state: "perfis", rows: [{ title: "Quem está assistindo?", square: true, items: people }] };
    }
    return { state: rows.length ? "pronto" : "", rows };
  }

  return { read, choose: (position) => document.querySelectorAll(PROFILES)[position]?.click() };
})()
