import QtQuick

ListView {
    id: strip

    property var items: []
    property real large: 228 * Theme.unit
    readonly property real small: large * 0.7
    readonly property real natural: count ? (count - 1) * (small + spacing) + large : 0
    readonly property real side: Math.max(64 * Theme.unit, (width - natural) / 2)
    signal opened(int position)

    height: large + 24 * Theme.unit
    leftMargin: side
    rightMargin: side
    orientation: ListView.Horizontal
    spacing: 24 * Theme.unit
    highlightMoveDuration: 160
    highlightRangeMode: ListView.ApplyRange
    preferredHighlightBegin: natural > width - 2 * side ? (width - large) / 2 : side
    preferredHighlightEnd: natural > width - 2 * side ? (width + large) / 2 : width - side
    model: items

    delegate: Item {
        id: slot

        required property int index
        required property var modelData
        readonly property bool active: ListView.isCurrentItem

        width: ListView.isCurrentItem ? strip.large : strip.small
        height: strip.height

        Behavior on width { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

        Tile {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: width
            icon: slot.modelData.icon
            cover: slot.modelData.cover || ""
            active: slot.active
            update: core.emulatorUpdates.states[slot.modelData.id] || null
            onClicked: {
                strip.currentIndex = slot.index
                strip.opened(slot.index)
            }
        }
    }
}
