const SERVICE = "org.sofadeck.Shell";
const HELPER = "Auxiliar do SofaDeck";

function report(window) {
    callDBus(SERVICE, "/Shell", SERVICE, "windowActivated",
        window ? String(window.desktopFileName || "") : "",
        window ? String(window.resourceClass || "") : "",
        window ? String(window.caption || "") : "",
        Boolean(window && window.normalWindow),
        Boolean(window && window.fullScreen));
}

function reportList(removed) {
    const windows = workspace.windowList().filter(function (window) {
        return window !== removed && window.normalWindow && !window.skipTaskbar && !window.deleted;
    }).map(function (window) {
        return {
            id: String(window.internalId),
            pid: window.pid,
            desktopFile: String(window.desktopFileName || ""),
            windowClass: String(window.resourceClass || ""),
            caption: String(window.caption || ""),
            fullScreen: Boolean(window.fullScreen),
            minimized: Boolean(window.minimized),
            active: window === workspace.activeWindow
        };
    });
    callDBus(SERVICE, "/Shell", SERVICE, "windowsChanged", JSON.stringify(windows));
}

function hideHelper(window) {
    if (String(window.resourceClass) === "sofadeck-streaming" && String(window.caption).indexOf(HELPER) === 0) {
        window.minimized = true;
        window.skipTaskbar = window.skipSwitcher = window.skipPager = true;
    }
}

function watch(window) {
    if (window.normalWindow) {
        hideHelper(window);
        window.captionChanged.connect(function () { hideHelper(window); });
        window.minimizedChanged.connect(function () { reportList(null); });
        window.fullScreenChanged.connect(function () {
            if (workspace.activeWindow === window) {
                report(window);
            }
            reportList(null);
        });
    }
}

workspace.windowList().forEach(watch);
workspace.windowAdded.connect(function (window) {
    watch(window);
    reportList(null);
});
workspace.windowRemoved.connect(reportList);
workspace.windowActivated.connect(function (window) {
    report(window);
    reportList(null);
});
report(workspace.activeWindow);
reportList(null);
