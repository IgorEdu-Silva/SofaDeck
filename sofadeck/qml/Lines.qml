import QtQuick

ListView {
    id: lines

    property var entries: []
    property color restColor: Theme.surface
    signal chosen(int position)

    model: entries.length
    spacing: 8 * Theme.unit
    clip: true
    highlightMoveDuration: 100
    preferredHighlightBegin: 0
    preferredHighlightEnd: height

    delegate: Rectangle {
        id: line

        required property int index
        readonly property var entry: lines.entries[index] || ({ title: "" })
        readonly property bool active: ListView.isCurrentItem

        width: lines.width
        height: 88 * Theme.unit
        radius: 16 * Theme.unit
        color: active ? Theme.raised : lines.restColor
        border.width: active ? 4 * Theme.unit : 0
        border.color: Theme.accent

        KeyCap {
            id: state
            anchors { right: parent.right; rightMargin: 28 * Theme.unit; verticalCenter: parent.verticalCenter }
            text: line.entry.value || ""
            literal: !line.entry.keys
            ink: line.entry.fresh ? Theme.fresh : line.active ? Theme.text : Theme.muted
            letters: 26 * Theme.unit
            bare: true
        }

        Column {
            anchors { left: parent.left; right: state.left; verticalCenter: parent.verticalCenter }
            anchors.leftMargin: 28 * Theme.unit
            anchors.rightMargin: 28 * Theme.unit

            Text {
                width: parent.width
                text: line.entry.title || ""
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 26 * Theme.unit
                font.weight: line.entry.active ? Font.Bold : Font.Normal
                elide: Text.ElideRight
            }

            Text {
                width: parent.width
                visible: text !== ""
                text: line.entry.url || ""
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 20 * Theme.unit
                elide: Text.ElideRight
            }
        }

        MouseArea {
            anchors.fill: parent
            onClicked: lines.chosen(line.index)
        }
    }
}
