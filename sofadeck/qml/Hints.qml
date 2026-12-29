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

            Rectangle {
                width: Math.max(height, key.implicitWidth + 24 * Theme.unit)
                height: 44 * Theme.unit
                radius: height / 2
                color: Theme.raised

                Text {
                    id: key
                    anchors.centerIn: parent
                    text: parent.parent.modelData[0]
                    color: Theme.text
                    font.pixelSize: 22 * Theme.unit
                    font.weight: Font.DemiBold
                }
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
