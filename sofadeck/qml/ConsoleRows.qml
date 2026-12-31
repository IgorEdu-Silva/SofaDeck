import QtQuick

ListView {
    id: list

    property var rows: []
    property bool focused: true
    property bool clear: false
    property color tint: Theme.muted
    signal chosen(int position)

    function usable(position) {
        return position >= 0 && position < rows.length && rows[position].group === undefined
    }

    function move(amount) {
        let target = currentIndex + amount
        while (target >= 0 && target < rows.length && !usable(target))
            target += amount
        if (usable(target))
            currentIndex = target
        else if (amount < 0)
            positionViewAtBeginning()
    }

    function first() {
        currentIndex = Math.max(0, rows.findIndex((_, position) => usable(position)))
        positionViewAtBeginning()
    }

    model: rows.length
    clip: true
    spacing: (clear ? 4 : 8) * Theme.unit
    highlightMoveDuration: 160
    preferredHighlightBegin: height * 0.3
    preferredHighlightEnd: height * 0.7
    highlightRangeMode: ListView.ApplyRange

    delegate: Item {
        id: line

        required property int index
        readonly property var entry: list.rows[index] || ({ title: "" })
        readonly property bool heading: entry.group !== undefined
        readonly property bool active: list.focused && ListView.isCurrentItem && !heading
        readonly property color faint: active ? "#4b525e" : Theme.muted

        width: list.width
        height: (heading ? 52 : list.clear ? 66 : 92) * Theme.unit

        Text {
            visible: line.heading
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 26 * Theme.unit; bottomMargin: 6 * Theme.unit }
            text: line.heading ? line.entry.group : ""
            textFormat: Text.PlainText
            color: Theme.blend(Theme.text, list.tint, 0.5)
            font { pixelSize: 23 * Theme.unit; weight: Font.Bold }
            elide: Text.ElideRight
        }

        Rectangle {
            visible: !line.heading
            anchors.fill: parent
            radius: 20 * Theme.unit
            color: line.active ? Theme.text : list.clear ? "transparent" : Theme.surface

            Text {
                id: state
                anchors { right: parent.right; rightMargin: 28 * Theme.unit; verticalCenter: parent.verticalCenter }
                width: Math.min(implicitWidth, parent.width * 0.45)
                text: line.active && line.entry.steps ? "◀ " + line.entry.value + " ▶" : line.entry.value || ""
                textFormat: Text.PlainText
                color: line.faint
                font.pixelSize: 26 * Theme.unit
                elide: Text.ElideMiddle
            }

            Column {
                anchors { left: parent.left; right: state.left; verticalCenter: parent.verticalCenter }
                anchors.leftMargin: 28 * Theme.unit
                anchors.rightMargin: 28 * Theme.unit

                Text {
                    width: parent.width
                    text: line.entry.title || ""
                    textFormat: Text.PlainText
                    color: line.active ? Theme.base : Theme.text
                    font { pixelSize: 28 * Theme.unit; weight: Font.DemiBold }
                    elide: Text.ElideRight
                }

                Text {
                    width: parent.width
                    visible: text !== ""
                    text: line.entry.url || ""
                    textFormat: Text.PlainText
                    color: line.faint
                    font.pixelSize: 21 * Theme.unit
                    elide: Text.ElideRight
                }
            }

            MouseArea {
                anchors.fill: parent
                onClicked: {
                    list.currentIndex = line.index
                    list.chosen(line.index)
                }
            }
        }
    }
}
