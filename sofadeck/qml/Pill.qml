import QtQuick

Rectangle {
    id: pill

    property string key: ""
    property string label: ""
    property bool strong: false
    signal clicked()

    width: content.implicitWidth + 56 * Theme.unit
    height: 76 * Theme.unit
    radius: height / 2
    color: strong ? Theme.text : "#a61b2028"

    Row {
        id: content
        anchors.centerIn: parent
        spacing: 16 * Theme.unit

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(height, key.implicitWidth + 20 * Theme.unit)
            height: 40 * Theme.unit
            radius: height / 2
            color: pill.strong ? "#d6d1c8" : Theme.raised

            Text {
                id: key
                anchors.centerIn: parent
                text: pill.key
                color: pill.strong ? Theme.base : Theme.text
                font.pixelSize: 22 * Theme.unit
                font.weight: Font.DemiBold
            }
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: pill.label
            textFormat: Text.PlainText
            color: pill.strong ? Theme.base : Theme.text
            font.pixelSize: 28 * Theme.unit
            font.weight: pill.strong ? Font.DemiBold : Font.Normal
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: pill.clicked()
    }
}
