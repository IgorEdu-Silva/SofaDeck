import QtQuick

Image {
    property string name: ""
    property color color: Theme.text
    readonly property string ink: "rgb(%1,%2,%3)".arg(Math.round(color.r * 255)).arg(Math.round(color.g * 255)).arg(Math.round(color.b * 255))
    readonly property var drawings: ({
        search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/>',
        pause: '<path d="M8 5v14M16 5v14" stroke-width="4"/>',
        play: '<path d="M8 5v14l11-7z" fill="' + ink + '"/>',
        back: '<path d="M4 5v5h5"/><path d="M4.6 10A8 8 0 1 1 4 14"/>',
        forward: '<path d="M20 5v5h-5"/><path d="M19.4 10A8 8 0 1 0 20 14"/>',
        subtitles: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M7 11h4M14 11h3M7 15h7M17 15h0"/>',
        quality: '<path d="M4 7h9M19 7h1M4 12h2M12 12h8M4 17h10M20 17h0"/><circle cx="16" cy="7" r="2.2"/><circle cx="9" cy="12" r="2.2"/><circle cx="17" cy="17" r="2.2"/>',
        folder: '<path d="M3 7.5A1.5 1.5 0 0 1 4.5 6H9l2 2.5h8.5A1.5 1.5 0 0 1 21 10v7.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5z"/>',
        music: '<circle cx="7" cy="17" r="3"/><circle cx="17" cy="15" r="3"/><path d="M10 17V6l10-2v11"/>',
        check: '<path d="M5 12.5 10 17.5 19 7.5"/>',
        list: '<rect x="3" y="4" width="7" height="6" rx="1.5"/><rect x="3" y="14" width="7" height="6" rx="1.5"/><path d="M14 7h7M14 17h7"/>'
    })

    sourceSize: Qt.size(width, height)
    source: drawings[name] ? "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="'
        + ink + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' + drawings[name] + '</svg>') : ""
}
