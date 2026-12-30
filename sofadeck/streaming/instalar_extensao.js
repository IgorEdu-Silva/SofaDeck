async chooseStep => {
  const { inDeveloperMode } = await chrome.developerPrivate.getProfileConfiguration();
  const toolbar = document.querySelector("extensions-manager")?.shadowRoot?.querySelector("extensions-toolbar")?.shadowRoot;
  const developer = toolbar?.querySelector("#devMode");
  const load = toolbar?.querySelector("#loadUnpacked");
  const named = (node, fallback) => node?.innerText?.trim() || fallback;
  const steps = [
    `Ligue a chave “${named(toolbar?.querySelector("#devModeLabel"), "Modo do desenvolvedor")}”, no canto superior direito`,
    `Clique em “${named(load, "Carregar sem compactação")}”, no canto superior esquerdo`,
    chooseStep
  ];

  let panel = document.getElementById("sofadeck");
  if (!panel) {
    panel = document.createElement("div");
    panel.id = "sofadeck";
    panel.style.cssText = "position:fixed;left:50%;bottom:48px;transform:translateX(-50%);z-index:2147483647;width:min(1100px,90vw);box-sizing:border-box;padding:28px 36px;border-radius:24px;background:#14181f;color:#f4efe6;font:22px/1.5 system-ui,sans-serif;box-shadow:0 12px 60px #000a";
    const title = document.createElement("div");
    title.textContent = "Instalar a extensão do SofaDeck (só desta vez)";
    title.style.cssText = "font-size:28px;font-weight:700;margin-bottom:12px";
    panel.append(title, ...steps.map(() => document.createElement("div")));
    document.body.append(panel);
  }

  const current = inDeveloperMode ? 1 : 0;
  steps.forEach((text, index) => {
    const line = panel.children[index + 1];
    line.textContent = `${index < current ? "✓" : index + 1 + "."}  ${text}`;
    line.style.opacity = index < current ? "0.5" : "1";
  });
  if (developer) developer.style.outline = current ? "" : "4px solid #f47521";
  if (load) load.style.outline = current ? "4px solid #f47521" : "";

  const extensions = await chrome.developerPrivate.getExtensionsInfo();
  return extensions.filter(item => item.location === "UNPACKED" && item.state === "ENABLED").map(item => item.path);
}
