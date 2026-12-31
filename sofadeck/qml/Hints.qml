import QtQuick

Row {
    id: hints

    property var items: []

    spacing: 36 * Theme.unit

    Repeater {
        model: hints.items

        Row {
            required property var modelData

            spacing: 12 * Theme.unit

            KeyCap {
                anchors.verticalCenter: parent.verticalCenter
                text: parent.modelData[0]
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: parent.modelData[1]
                color: Theme.muted
                font.pixelSize: 24 * Theme.unit
            }
        }
    }
}
