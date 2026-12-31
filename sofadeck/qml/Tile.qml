import QtQuick
import QtQuick.Effects

Item {
    id: tile

    property string icon: ""
    property string cover: ""
    property bool active: false
    property var update: null
    readonly property string updateState: !update ? "" : update.state === "nova" && update.skipped ? "" : update.state
    property color tint: iconColors.of(icon)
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

    Rectangle {
        id: badge
        visible: badgeText.text !== ""
        anchors { top: parent.top; right: parent.right; margins: 12 * Theme.unit }
        width: Math.min(badgeText.implicitWidth + 24 * Theme.unit, tile.width - 24 * Theme.unit)
        height: 38 * Theme.unit
        radius: 12 * Theme.unit
        color: tile.updateState === "baixando" || tile.updateState === "esperando" ? "#e6272e39" : Theme.fresh

        Text {
            id: badgeText
            anchors { fill: parent; leftMargin: 8 * Theme.unit; rightMargin: 8 * Theme.unit }
            text: tile.updateState === "nova" ? "Atualização" : tile.updateState === "pronto" ? "Pronto"
                : tile.updateState === "baixando" ? (tile.width < 220 * Theme.unit ? "" : "Atualizando ") + tile.update.percent + "%"
                : tile.updateState === "esperando" ? "Trocando" : ""
            color: badge.color === Theme.fresh ? Theme.accentText : Theme.text
            font { pixelSize: 21 * Theme.unit; weight: Font.DemiBold }
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }

    Rectangle {
        visible: tile.updateState === "baixando"
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 18 * Theme.unit }
        height: 8 * Theme.unit
        radius: height / 2
        color: "#80101318"

        Rectangle {
            width: parent.width * (tile.updateState === "baixando" ? tile.update.percent / 100 : 0)
            height: parent.height
            radius: height / 2
            color: Theme.fresh
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: tile.clicked()
    }
}
