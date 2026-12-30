import QtQuick
import QtQuick.Effects

Item {
    id: card

    property real unit: 1
    property var item: ({})
    property bool active: false
    property bool named: true
    property bool wanted: true
    property bool kept: false
    property color tint: Theme.text
    property real radius: 18 * unit

    onWantedChanged: if (wanted) kept = true
    Component.onCompleted: kept = wanted

    z: active ? 1 : 0

    Item {
        anchors.fill: parent
        scale: card.active ? 1.06 : 1

        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

        Rectangle {
            anchors { fill: parent; margins: -10 * card.unit }
            radius: card.radius + 10 * card.unit
            color: "transparent"
            border { width: 5 * card.unit; color: Theme.text }
            visible: card.active
        }

        Rectangle {
            anchors.fill: parent
            radius: card.radius
            color: Theme.surface
        }

        Item {
            id: face
            anchors.fill: parent
            visible: false
            layer.enabled: true

            TvIcon {
                anchors.centerIn: parent
                visible: Boolean(card.item.icon) && image.status !== Image.Ready
                width: Math.min(parent.width, parent.height) * 0.4
                height: width
                name: card.item.icon || ""
                color: Theme.muted
            }

            Image {
                id: image
                anchors.fill: parent
                asynchronous: true
                source: card.wanted || card.kept ? card.item.picture || "" : ""
                sourceSize.width: 480
                fillMode: Image.PreserveAspectCrop
            }

            Rectangle {
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                visible: card.item.progress > 0
                height: 8 * card.unit
                color: "#59ffffff"

                Rectangle {
                    width: parent.width * Math.min(1, card.item.progress || 0)
                    height: parent.height
                    color: card.tint
                }
            }
        }

        Rectangle {
            id: mask
            anchors.fill: parent
            radius: card.radius
            visible: false
            layer.enabled: true
        }

        MultiEffect {
            anchors.fill: parent
            source: face
            maskEnabled: true
            maskSource: mask
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
        }

        Rectangle {
            anchors { right: parent.right; top: parent.top; margins: 12 * card.unit }
            visible: length.text !== ""
            width: length.implicitWidth + 20 * card.unit
            height: 34 * card.unit
            radius: 10 * card.unit
            color: "#d90f1217"

            Text {
                id: length
                anchors.centerIn: parent
                text: card.item.length || ""
                textFormat: Text.PlainText
                color: Theme.text
                font { pixelSize: 20 * card.unit; weight: Font.DemiBold }
            }
        }
    }

    Text {
        anchors { left: parent.left; right: parent.right; top: parent.bottom; topMargin: 22 * card.unit }
        visible: card.named
        text: card.item.title || ""
        textFormat: Text.PlainText
        color: card.active ? Theme.text : Theme.muted
        font { pixelSize: 24 * card.unit; weight: Font.DemiBold }
        elide: Text.ElideRight
    }
}
