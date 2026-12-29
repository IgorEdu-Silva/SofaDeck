import QtQuick

Item {
    id: loading

    readonly property var item: core.loading
    property bool running: false

    function act(name) {
        if (name === "back")
            core.hide()
    }

    function start() {
        entrance.restart()
    }

    Backdrop {
        anchors { fill: parent; margins: -64 * Theme.unit }
        item: loading.item
    }

    Column {
        id: content
        anchors.centerIn: parent
        width: parent.width * 0.7
        spacing: 44 * Theme.unit

        Tile {
            id: tile
            anchors.horizontalCenter: parent.horizontalCenter
            width: 300 * Theme.unit
            height: width
            icon: loading.item.icon || ""
            cover: loading.item.cover || ""
        }

        Text {
            width: parent.width
            text: loading.item.name || ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 52 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }

        Rectangle {
            id: track
            anchors.horizontalCenter: parent.horizontalCenter
            width: 260 * Theme.unit
            height: 6 * Theme.unit
            radius: height / 2
            color: "#33f3efe8"
            clip: true

            Rectangle {
                id: bar
                width: track.width * 0.36
                height: parent.height
                radius: height / 2
                color: Theme.text

                SequentialAnimation on x {
                    running: loading.running
                    loops: Animation.Infinite
                    NumberAnimation { from: 0; to: track.width - bar.width; duration: 850; easing.type: Easing.InOutSine }
                    NumberAnimation { from: track.width - bar.width; to: 0; duration: 850; easing.type: Easing.InOutSine }
                }
            }
        }
    }

    Hints {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        opacity: core.loadingHelp ? 1 : 0
        items: [[core.labels.back, "Mostrar a tela agora"], [core.labels.guide, "Voltar ao menu"]]

        Behavior on opacity { NumberAnimation { duration: 300 } }
    }

    ParallelAnimation {
        id: entrance
        NumberAnimation { target: tile; property: "scale"; from: 0.72; to: 1; duration: 420; easing.type: Easing.OutCubic }
        NumberAnimation { target: content; property: "opacity"; from: 0; to: 1; duration: 300 }
    }
}
