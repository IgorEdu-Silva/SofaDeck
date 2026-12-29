const target = workspace.windowList().find(function (window) {
    return String(window.internalId) === __ID__;
});
const screen = workspace.screens.find(function (output) {
    return output.name === __SCREEN__;
});
if (target) {
    target.minimized = false;
    if (screen && target.output !== screen) {
        workspace.sendClientToScreen(target, screen);
    }
    workspace.activeWindow = target;
}
