import QtQuick
import QtQuick.Effects

Item {
    id: tile

    property string icon: ""
    property string cover: ""
    property bool active: false
    readonly property color tint: iconColors.of(icon)
    readonly property real radius: 22 * Theme.unit
    signal clicked()

    Rectangle {
        anchors { fill: parent; margins: -8 * Theme.unit }
        radius: tile.radius + 8 * Theme.unit
        color: "transparent"
        border.width: 4 * Theme.unit
        border.color: Theme.text
        visible: tile.active
    }

    Rectangle {
        id: card
        anchors.fill: parent
        radius: tile.radius
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.blend(Theme.raised, tile.tint, 0.42) }
            GradientStop { position: 1; color: Theme.blend(Theme.surface, tile.tint, 0.16) }
        }
    }

    Image {
        anchors.centerIn: parent
        visible: art.status !== Image.Ready
        width: parent.width * 0.6
        height: width
        sourceSize: Qt.size(160 * Theme.unit, 160 * Theme.unit)
        fillMode: Image.PreserveAspectFit
        source: "image://icone/" + encodeURIComponent(tile.icon || "application-x-executable")
    }

    Image {
        id: art
        anchors.fill: parent
        visible: false
        asynchronous: true
        source: tile.cover
        sourceSize.width: 420
        fillMode: Image.PreserveAspectCrop
        verticalAlignment: Image.AlignTop
    }

    Rectangle {
        id: mask
        anchors.fill: parent
        radius: tile.radius
        visible: false
        layer.enabled: true
    }

    MultiEffect {
        anchors.fill: parent
        visible: art.status === Image.Ready
        source: art
        maskEnabled: true
        maskSource: mask
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1
    }

    MouseArea {
        anchors.fill: parent
        onClicked: tile.clicked()
    }
}
