const keys = __KEYS__;
const matches = workspace.windowList().filter(function (window) {
    const names = [window.desktopFileName, window.resourceClass, window.resourceName].map(function (name) {
        return String(name || "").toLowerCase();
    });
    return window.normalWindow && names.some(function (name) {
        return keys.indexOf(name) >= 0;
    });
});
const target = matches.find(function (window) { return window.fullScreen; }) || matches[matches.length - 1];
if (target) {
    target.minimized = false;
    workspace.activeWindow = target;
}
callDBus("org.sofadeck.Shell", "/Shell", "org.sofadeck.Shell", "activationResult", __TOKEN__, Boolean(target));
