import QtQuick

Rectangle {
    id: bar

    readonly property var now: music.now
    readonly property bool loaded: now.running && now.title !== ""
    property real passed: 0
    readonly property real position: Math.min(now.length, now.position + passed)

    function clock(seconds) {
        return Math.floor(seconds / 60) + ":" + String(Math.floor(seconds) % 60).padStart(2, "0")
    }

    height: 128 * Theme.unit
    radius: 24 * Theme.unit
    color: "#cc1b2028"
    onNowChanged: passed = 0

    Timer {
        interval: 500
        repeat: true
        running: bar.visible && bar.now.playing
        onTriggered: bar.passed = Math.min(bar.passed + 0.5, 1)
    }

    Text {
        anchors.centerIn: parent
        visible: !bar.loaded
        text: "Nada tocando no Spotify"
        color: Theme.muted
        font.pixelSize: 26 * Theme.unit
    }

    Tile {
        id: art
        visible: bar.loaded
        anchors { left: parent.left; leftMargin: 18 * Theme.unit; verticalCenter: parent.verticalCenter }
        width: 92 * Theme.unit
        height: width
        icon: core.musicIcon
        cover: bar.now.picture
    }

    Column {
        visible: bar.loaded
        anchors { left: art.right; right: parent.right; leftMargin: 26 * Theme.unit; rightMargin: 30 * Theme.unit; verticalCenter: parent.verticalCenter }
        spacing: 8 * Theme.unit

        Item {
            width: parent.width
            height: names.height

            Column {
                id: names
                anchors { left: parent.left; right: time.left; rightMargin: 24 * Theme.unit }

                Text {
                    width: parent.width
                    text: bar.now.title
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 28 * Theme.unit
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }

                Text {
                    width: parent.width
                    text: bar.now.artist
                    textFormat: Text.PlainText
                    color: Theme.muted
                    font.pixelSize: 22 * Theme.unit
                    elide: Text.ElideRight
                }
            }

            Text {
                id: time
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                text: (bar.now.playing ? "" : "Pausado   ") + bar.clock(bar.position) + " / " + bar.clock(bar.now.length)
                color: Theme.muted
                font.pixelSize: 23 * Theme.unit
            }
        }

        Rectangle {
            width: parent.width
            height: 6 * Theme.unit
            radius: height / 2
            color: Theme.raised

            Rectangle {
                width: bar.now.length ? parent.width * bar.position / bar.now.length : 0
                height: parent.height
                radius: height / 2
                color: Theme.text
            }
        }
    }
}
