import QtQuick

Column {
    id: line

    property var row: ({ title: "", items: [] })
    property bool current: false
    property int initial: 0
    readonly property int position: cards.currentIndex
    readonly property var selected: row.items[cards.currentIndex] || null
    readonly property real cardHeight: (row.tall ? 400 : 232) * Theme.unit
    readonly property real cardWidth: row.tall ? cardHeight * 0.7 : row.square ? cardHeight : cardHeight * 16 / 9
    signal moved(int position)
    signal opened(int position)

    spacing: 10 * Theme.unit

    function step(amount) {
        const target = cards.currentIndex + amount
        if (target < 0 || target >= row.items.length)
            return
        cards.currentIndex = target
        moved(target)
    }

    Text {
        x: cards.leftMargin
        visible: line.row.title !== ""
        text: line.row.title
        textFormat: Text.PlainText
        color: line.current ? Theme.text : Theme.muted
        font.pixelSize: 27 * Theme.unit
        font.weight: Font.DemiBold
    }

    ListView {
        id: cards

        readonly property real natural: count * (line.cardWidth + spacing) - spacing

        width: parent.width
        height: line.cardHeight + 24 * Theme.unit
        leftMargin: Math.max(64 * Theme.unit, (width - natural) / 2)
        rightMargin: leftMargin
        orientation: ListView.Horizontal
        spacing: 26 * Theme.unit
        highlightMoveDuration: 180
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: natural > width - 2 * leftMargin ? (width - line.cardWidth) / 2 : leftMargin
        preferredHighlightEnd: natural > width - 2 * leftMargin ? (width + line.cardWidth) / 2 : width - leftMargin
        model: line.row.items
        Component.onCompleted: currentIndex = Math.min(line.initial, count - 1)

        delegate: Item {
            id: card

            required property int index
            required property var modelData

            width: line.cardWidth
            height: cards.height

            Tile {
                id: tile
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: line.cardHeight
                icon: card.modelData.icon || streaming.view.icon
                cover: card.modelData.picture || ""
                active: line.current && card.ListView.isCurrentItem
                onClicked: {
                    cards.currentIndex = card.index
                    line.moved(card.index)
                    line.opened(card.index)
                }
            }

            Rectangle {
                anchors { right: tile.right; bottom: tile.bottom; margins: 14 * Theme.unit }
                visible: length.text !== ""
                width: length.implicitWidth + 20 * Theme.unit
                height: 34 * Theme.unit
                radius: 10 * Theme.unit
                color: "#d90f1217"

                Text {
                    id: length
                    anchors.centerIn: parent
                    text: card.modelData.length || ""
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 20 * Theme.unit
                    font.weight: Font.DemiBold
                }
            }

            Rectangle {
                anchors { left: tile.left; right: tile.right; bottom: tile.bottom; margins: 14 * Theme.unit }
                visible: name.text !== ""
                height: 40 * Theme.unit
                radius: 10 * Theme.unit
                color: "#d90f1217"

                Text {
                    id: name
                    anchors { fill: parent; leftMargin: 14 * Theme.unit; rightMargin: 14 * Theme.unit }
                    text: card.modelData.label || ""
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 21 * Theme.unit
                    font.weight: Font.DemiBold
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
            }

            Rectangle {
                anchors { left: tile.left; right: tile.right; bottom: tile.bottom; margins: 14 * Theme.unit }
                visible: card.modelData.progress > 0 && length.text === ""
                height: 6 * Theme.unit
                radius: height / 2
                color: "#66f3efe8"

                Rectangle {
                    width: parent.width * Math.min(1, card.modelData.progress || 0)
                    height: parent.height
                    radius: height / 2
                    color: Theme.text
                }
            }
        }
    }
}
