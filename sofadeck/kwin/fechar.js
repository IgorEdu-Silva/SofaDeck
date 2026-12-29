const target = workspace.windowList().find(function (window) {
    return String(window.internalId) === __ID__;
});
if (target && target.closeable) {
    target.closeWindow();
}
