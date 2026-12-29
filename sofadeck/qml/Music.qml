import QtQuick

Item {
    id: page

    readonly property var content: music.view
    readonly property var playlists: content.playlists
    readonly property bool ready: content.state === "pronto"
    readonly property var playlist: playlists[lists.currentIndex] || null
    readonly property var tracks: ready && playlist ? music.tracks(lists.currentIndex) : []
    readonly property var now: music.now
    property bool inTracks: false
    property string shownList: ""

    function act(name) {
        if (choice.visible) {
            choice.act(name)
            return
        }
        switch (name) {
        case "up": inTracks ? songs.decrementCurrentIndex() : lists.decrementCurrentIndex(); break
        case "down": inTracks ? songs.incrementCurrentIndex() : lists.incrementCurrentIndex(); break
        case "left": inTracks = false; break
        case "right": inTracks = tracks.length > 0; break
        case "l1": music.previous(); break
        case "r1": music.next(); break
        case "west": music.toggle(); break
        case "north": showOptions(); break
        case "confirm": confirm(); break
        case "back": inTracks ? inTracks = false : core.leaveMusic(); break
        }
    }

    function confirm() {
        if (!ready)
            core.openMusicProgram()
        else if (inTracks)
            music.play(lists.currentIndex, songs.currentIndex)
        else
            inTracks = tracks.length > 0
    }

    function showOptions() {
        choice.open("Spotify", playlist ? playlist.title : "", (playlist
            ? [{ title: "Tocar a playlist do começo", run: () => music.play(lists.currentIndex, 0) }] : [])
            .concat([
                { title: "Atualizar as playlists", run: () => music.reload() },
                { title: "Abrir o programa do Spotify", run: () => core.openMusicProgram() }
            ]))
    }

    function clock(seconds) {
        return Math.floor(seconds / 60) + ":" + String(Math.floor(seconds) % 60).padStart(2, "0")
    }

    onPlaylistChanged: {
        const uri = playlist ? playlist.uri : ""
        if (uri !== shownList) {
            shownList = uri
            songs.currentIndex = 0
            songs.positionViewAtBeginning()
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: Theme.base
    }

    Backdrop {
        anchors { fill: parent; margins: -64 * Theme.unit }
        item: ({ icon: core.musicIcon })
    }

    component Entry: Rectangle {
        id: line

        property bool active: false
        property bool chosen: false
        property string title: ""
        property string detail: ""
        property string side: ""
        property string picture: ""
        property bool marked: false
        signal clicked()

        height: 88 * Theme.unit
        radius: 16 * Theme.unit
        color: active ? Theme.raised : chosen ? "#66272e39" : "transparent"
        border.width: active ? 4 * Theme.unit : 0
        border.color: Theme.accent

        Tile {
            id: art
            anchors { left: parent.left; leftMargin: 14 * Theme.unit; verticalCenter: parent.verticalCenter }
            width: 60 * Theme.unit
            height: width
            icon: core.musicIcon
            cover: line.picture
        }

        Text {
            id: extra
            anchors { right: parent.right; rightMargin: 24 * Theme.unit; verticalCenter: parent.verticalCenter }
            text: line.side
            color: Theme.muted
            font.pixelSize: 23 * Theme.unit
        }

        Column {
            anchors { left: art.right; right: extra.left; leftMargin: 20 * Theme.unit; rightMargin: 16 * Theme.unit; verticalCenter: parent.verticalCenter }

            Text {
                width: parent.width
                text: (line.marked ? "♪  " : "") + line.title
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 26 * Theme.unit
                font.weight: line.marked ? Font.Bold : Font.Normal
                elide: Text.ElideRight
            }

            Text {
                width: parent.width
                text: line.detail
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 21 * Theme.unit
                elide: Text.ElideRight
            }
        }

        MouseArea {
            anchors.fill: parent
            onClicked: line.clicked()
        }
    }

    Text {
        id: header
        anchors { top: parent.top; horizontalCenter: parent.horizontalCenter }
        height: 56 * Theme.unit
        width: parent.width * 0.7
        text: page.playlist ? page.playlist.title : "Spotify"
        textFormat: Text.PlainText
        color: Theme.text
        font.pixelSize: 38 * Theme.unit
        font.weight: Font.Bold
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    Item {
        id: columns
        visible: page.ready
        anchors { top: header.bottom; bottom: playing.top; horizontalCenter: parent.horizontalCenter }
        anchors { topMargin: 32 * Theme.unit; bottomMargin: 28 * Theme.unit }
        width: Math.min(parent.width, 1700 * Theme.unit)

        ListView {
            id: lists
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
            width: parent.width * 0.36
            clip: true
            spacing: 6 * Theme.unit
            highlightMoveDuration: 120
            highlightRangeMode: ListView.ApplyRange
            preferredHighlightBegin: 0
            preferredHighlightEnd: height
            model: page.playlists.length

            delegate: Entry {
                required property int index
                readonly property var entry: page.playlists[index] || ({})

                width: lists.width
                active: ListView.isCurrentItem && !page.inTracks
                chosen: ListView.isCurrentItem
                title: entry.title || ""
                detail: entry.count === 1 ? "1 música" : (entry.count || 0) + " músicas"
                picture: entry.picture || ""
                onClicked: {
                    lists.currentIndex = index
                    page.inTracks = false
                }
            }
        }

        ListView {
            id: songs
            anchors { right: parent.right; top: parent.top; bottom: parent.bottom; left: lists.right; leftMargin: 40 * Theme.unit }
            clip: true
            spacing: 6 * Theme.unit
            highlightMoveDuration: 120
            highlightRangeMode: ListView.ApplyRange
            preferredHighlightBegin: 0
            preferredHighlightEnd: height
            model: page.tracks

            delegate: Entry {
                required property int index
                required property var modelData

                width: songs.width
                active: ListView.isCurrentItem && page.inTracks
                marked: page.now.running && page.now.uri === modelData.uri
                title: modelData.title
                detail: modelData.artist
                side: modelData.seconds ? page.clock(modelData.seconds) : ""
                picture: modelData.picture
                onClicked: {
                    songs.currentIndex = index
                    page.inTracks = true
                    page.confirm()
                }
            }
        }
    }

    Text {
        anchors.centerIn: parent
        width: parent.width * 0.7
        visible: !page.ready
        text: page.content.state === "carregando" ? "Carregando suas playlists" : page.content.message
        color: Theme.text
        font.pixelSize: 34 * Theme.unit
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }

    NowPlaying {
        id: playing
        anchors { horizontalCenter: parent.horizontalCenter; bottom: actions.top; bottomMargin: 28 * Theme.unit }
        width: columns.width
    }

    Row {
        id: actions
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        spacing: 20 * Theme.unit

        Pill {
            strong: true
            visible: page.content.state !== "carregando"
            key: core.labels.confirm
            label: !page.ready ? "Abrir o Spotify" : page.inTracks ? "Tocar" : "Ver músicas"
            onClicked: page.confirm()
        }

        Pill {
            visible: page.now.running
            key: core.labels.west
            label: page.now.playing ? "Pausar" : "Continuar"
            onClicked: music.toggle()
        }

        Pill {
            visible: page.now.running
            key: core.labels.l1
            label: "Anterior"
            onClicked: music.previous()
        }

        Pill {
            visible: page.now.running
            key: core.labels.r1
            label: "Próxima"
            onClicked: music.next()
        }

        Pill {
            key: core.labels.north
            label: "Opções"
            onClicked: page.showOptions()
        }

        Pill {
            key: core.labels.back
            label: "Voltar"
            onClicked: page.act("back")
        }
    }

    Choice {
        id: choice
        anchors.fill: parent
    }
}
