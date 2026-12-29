import QtQuick

ListView {
    id: tabs

    property int selected: 0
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
    highlightMoveDuration: 120
    preferredHighlightBegin: 0
    preferredHighlightEnd: width
    highlightRangeMode: ListView.ApplyRange
    clip: true

    delegate: Item {
        required property int index
        required property string modelData
        readonly property bool active: index === tabs.selected

        width: tabs.widthOf(modelData, metrics.height)
        height: tabs.height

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
