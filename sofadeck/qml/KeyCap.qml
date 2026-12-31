import QtQuick
import QtQuick.Window

Row {
    id: cap

    property string text: ""
    property real size: 48 * Theme.unit
    property real plainSize: 44 * Theme.unit
    property real letters: 22 * Theme.unit
    property color plate: Theme.raised
    property color ink: Theme.text
    property bool bare: false
    property bool literal: false
    readonly property var groups: text.split(" + ").map(group => group.trim().split(/\s+/))
    readonly property bool drawn: !literal && text !== "" && groups.every(group => group.every(key => core.symbols[key] !== undefined))

    spacing: 8 * Theme.unit

    Repeater {
        model: cap.drawn ? cap.groups : []

        Row {
            id: group

            required property int index
            required property var modelData

            spacing: 6 * Theme.unit

            Text {
                visible: group.index > 0
                anchors.verticalCenter: parent.verticalCenter
                text: "+"
                color: cap.ink
                font.pixelSize: cap.letters
                font.weight: Font.DemiBold
            }

            Repeater {
                model: group.modelData

                Image {
                    required property string modelData

                    height: cap.size
                    width: implicitHeight > 0 ? height * implicitWidth / implicitHeight : height
                    source: core.symbols[modelData] || ""
                    sourceSize.height: Math.ceil(cap.size * Screen.devicePixelRatio)
                    smooth: true
                }
            }
        }
    }

    Rectangle {
        visible: !cap.drawn && cap.text !== ""
        width: cap.bare ? plain.implicitWidth : Math.max(height, plain.implicitWidth + 24 * Theme.unit)
        height: cap.plainSize
        radius: height / 2
        color: cap.bare ? "transparent" : cap.plate

        Text {
            id: plain
            anchors.centerIn: parent
            text: cap.text
            textFormat: Text.PlainText
            color: cap.ink
            font.pixelSize: cap.letters
            font.weight: Font.DemiBold
        }
    }
}
