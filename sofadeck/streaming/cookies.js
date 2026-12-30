(() => {
  const AREAS = '#onetrust-consent-sdk, [id*="cookie" i], [class*="cookie" i], [data-uia*="cookie" i], [aria-label*="cookie" i], [id*="consent" i], [class*="consent" i], ytd-consent-bump-v2-lightbox';
  const BUTTONS = 'button, [role="button"], input[type="submit"], a[class*="button" i], a[class*="btn" i]';
  const ACCEPT_ALL = /^(aceitar|aceito|accept|allow|permitir|concordar|agree)\b.*\b(tudo|todos|todas|all)\b/i;
  const ACCEPT = /^(aceitar|aceito|accept|allow|permitir|concordo|concordar|agree|i agree|entendi|got it|ok)\b/i;
  const CLOSE = /^(fechar|close|dispensar|dismiss)\b/i;
  const LONGEST = 6000;
  const EVERY = 700;
  const REST = 4000;
  const clicked = new WeakMap();

  const name = (node) => (node.innerText || node.value || node.getAttribute("aria-label") || node.title || "").replace(/\s+/g, " ").trim();
  const visible = (node) => node.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && node.getClientRects().length > 0;

  function areas() {
    if (location.host.startsWith("consent.")) {
      return [document.body];
    }
    return [...document.querySelectorAll(AREAS)].filter((area) => area !== document.body && area !== document.documentElement && visible(area)
      && area.textContent.length < LONGEST && /cookie/i.test(area.innerText) && !area.querySelector('input[type="password"], input[type="email"]'));
  }

  function dismiss() {
    const buttons = areas().flatMap((area) => [...area.querySelectorAll(BUTTONS)]).filter(visible);
    const chosen = [ACCEPT_ALL, ACCEPT, CLOSE].map((wanted) => buttons.find((button) => wanted.test(name(button)) || wanted.test(button.getAttribute("aria-label") ?? ""))).find(Boolean);
    if (chosen && Date.now() - (clicked.get(chosen) ?? 0) > REST) {
      clicked.set(chosen, Date.now());
      chosen.click();
    }
  }

  if (window === window.top) {
    setInterval(() => document.body && dismiss(), EVERY);
  }
})();
