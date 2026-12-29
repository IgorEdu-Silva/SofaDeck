workspace.windowList().filter(function (window) {
    return __ID__.indexOf(String(window.internalId)) >= 0;
}).forEach(function (window) {
    window.closeWindow();
});
