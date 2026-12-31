import QtQuick

Item {
    id: card

    property var game: ({ name: "", cover: "", icon: "" })
    property bool active: false
    property color tint: Theme.raised
    signal clicked()

    width: 270 * Theme.unit
    height: 378 * Theme.unit
    scale: active ? 1.07 : 1
    z: active ? 1 : 0

    Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

    Rectangle {
        anchors { fill: parent; margins: -10 * Theme.unit }
        visible: card.active
        radius: 28 * Theme.unit
        color: "transparent"
        border { width: 5 * Theme.unit; color: Theme.text }
    }

    Rectangle {
        anchors.fill: parent
        visible: art.status !== Image.Ready
        radius: 20 * Theme.unit
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.blend(Theme.raised, card.tint, 0.42) }
            GradientStop { position: 1; color: Theme.blend(Theme.surface, card.tint, 0.16) }
        }

        Image {
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 56 * Theme.unit }
            width: 120 * Theme.unit
            height: width
            sourceSize: Qt.size(width, height)
            fillMode: Image.PreserveAspectFit
            source: card.game.icon ? "image://icone/" + encodeURIComponent(card.game.icon) : ""
        }

        Text {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 18 * Theme.unit }
            text: card.game.name
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: 25 * Theme.unit; weight: Font.DemiBold }
            wrapMode: Text.Wrap
            maximumLineCount: 4
            elide: Text.ElideRight
        }
    }

    Image {
        id: art
        anchors { fill: parent; margins: 6 * Theme.unit }
        asynchronous: true
        source: card.game.cover || ""
        sourceSize.height: 520
        fillMode: Image.PreserveAspectFit
    }

    MouseArea {
        anchors.fill: parent
        onClicked: card.clicked()
    }
}
