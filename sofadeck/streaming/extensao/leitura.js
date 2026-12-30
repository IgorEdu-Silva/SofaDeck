const Leitura = {
  services: {},

  clean(value) {
    return (value ?? "").replace(/\s+/g, " ").trim();
  },

  picture(node) {
    if (!node) return "";
    const images = [...node.querySelectorAll("img")].map(item => item.currentSrc || item.src).filter(address => address.startsWith("http"));
    const image = images.find(address => !address.includes("blur=")) ?? images[0]?.replace(/(,|%2C)blur=\d+/i, "");
    if (image) return image;
    const painted = [node, ...node.querySelectorAll('[style*="url("]')].map(item => item.style.backgroundImage.match(/url\("?(http[^")]+)"?\)/)?.[1]).find(Boolean);
    return painted ?? "";
  },

  headingOf(link, selector, headings) {
    for (let node = link.parentElement; node && node !== document.body; node = node.parentElement) {
      if (node.querySelectorAll(selector).length < 2) continue;
      const heading = [...node.querySelectorAll(headings)].find(item => !item.closest(selector) && !item.querySelector(selector) && Leitura.clean(item.innerText));
      if (heading) return [node, Leitura.clean(heading.innerText)];
    }
    return [document.body, ""];
  },

  rows(selector, describe, perRow, headings = 'h1, h2, h3, [role="heading"], .rowTitle') {
    const found = new Map();
    for (const link of document.querySelectorAll(selector)) {
      const item = describe(link);
      if (!item) continue;
      const [place, name] = Leitura.headingOf(link, selector, headings);
      const row = found.get(place) ?? { name, titles: new Map() };
      found.set(place, row);
      const known = row.titles.get(item.id);
      row.titles.set(item.id, known ? { ...item, name: known.name || item.name, picture: known.picture || item.picture, seen: known.seen || item.seen } : item);
    }
    const rows = [];
    for (const { name, titles } of found.values()) {
      const items = [...titles.values()].filter(item => item.name);
      for (let start = 0; start < items.length; start += perRow) {
        rows.push({ name: start ? "" : name, titles: items.slice(start, start + perRow) });
      }
    }
    return rows;
  },

  async until(check, limit = 6000) {
    const end = Date.now() + limit;
    while (Date.now() < end) {
      const found = check();
      if (found) return found;
      await new Promise(resolve => setTimeout(resolve, 150));
    }
    return null;
  }
};
