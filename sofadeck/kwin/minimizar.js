const targets = workspace.windowList().filter(function (window) {
    return window.normalWindow && window.minimizable && !window.minimized && !window.skipTaskbar && !window.deleted;
});
targets.forEach(function (window) {
    window.minimized = true;
});
callDBus("org.sofadeck.Shell", "/Shell", "org.sofadeck.Shell", "windowsMinimized",
    JSON.stringify(targets.map(function (window) { return String(window.internalId); })));
