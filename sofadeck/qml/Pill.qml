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

        KeyCap {
            anchors.verticalCenter: parent.verticalCenter
            text: pill.key
            plainSize: 40 * Theme.unit
            plate: pill.strong ? "#d6d1c8" : Theme.raised
            ink: pill.strong ? Theme.base : Theme.text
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
