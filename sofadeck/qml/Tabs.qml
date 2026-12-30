import QtQuick

ListView {
    id: tabs

    property int selected: 0
    property bool following: false
    readonly property real focusMargin: following ? Math.max(0, (width - widthOf((model || [])[selected] || "", metrics.height)) / 2) : 0
    readonly property real natural: (model || []).reduce((sum, name) => sum + widthOf(name, metrics.height) + spacing, 4 * Theme.unit - spacing)
    signal chosen(int position)

    function widthOf(name, _fontHeight) {
        return Math.ceil(metrics.advanceWidth(name))
    }

    FontMetrics {
        id: metrics
        font { pixelSize: 30 * Theme.unit; weight: Font.Bold }
    }

    height: 56 * Theme.unit
    orientation: ListView.Horizontal
    spacing: 32 * Theme.unit
    currentIndex: selected
    highlightMoveDuration: following ? 260 : 120
    preferredHighlightBegin: focusMargin
    preferredHighlightEnd: width - focusMargin
    highlightRangeMode: ListView.ApplyRange
    clip: true

    delegate: Item {
        required property int index
        required property string modelData
        readonly property bool active: index === tabs.selected
        readonly property real hiddenLeft: Math.max(0, tabs.contentX - x)
        readonly property real hiddenRight: Math.max(0, x + width - tabs.contentX - tabs.width)
        readonly property real shown: tabs.following ? Math.max(0, 1 - Math.max(hiddenLeft, hiddenRight) / width) : 1

        width: tabs.widthOf(modelData, metrics.height)
        height: tabs.height
        opacity: Math.max(0, (shown - 0.5) * 2)
        scale: shown
        transformOrigin: hiddenLeft > 0 ? Item.Right : Item.Left

        Text {
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            text: parent.modelData
            color: parent.active ? Theme.text : Theme.muted
            font.pixelSize: 30 * Theme.unit
            font.weight: parent.active ? Font.Bold : Font.Normal
        }

        Rectangle {
            anchors { bottom: parent.bottom; left: parent.left }
            width: 36 * Theme.unit
            height: 4 * Theme.unit
            radius: height / 2
            color: Theme.text
            visible: parent.active
        }

        MouseArea {
            anchors.fill: parent
            onClicked: tabs.chosen(parent.index)
        }
    }
}
