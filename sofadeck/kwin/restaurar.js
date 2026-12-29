const ids = __ID__;
workspace.windowList().forEach(function (window) {
    if (ids.indexOf(String(window.internalId)) >= 0) {
        window.minimized = false;
    }
});
