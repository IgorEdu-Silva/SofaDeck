import QtQuick

Item {
    id: carousel

    property var items: []
    property int currentIndex: 0
    property int target: 0
    property real place: 0
    property bool gliding: false
    readonly property int amount: items.length
    readonly property int slots: 15
    readonly property real box: height
    signal opened(int position)

    function wrap(value, total) {
        return total ? ((value % total) + total) % total : 0
    }

    function glide(step) {
        gliding = true
        target += step
        place = target
        currentIndex = wrap(target, amount)
        gliding = false
    }

    function move(step) {
        if (amount > 1)
            glide(step)
    }

    function distanceAt(offset) {
        const far = Math.abs(offset)
        return Math.sign(offset) * box * (far <= 1 ? far * 0.66 : 0.66 + (far - 1) * 0.47)
    }

    function fade(offset, near, step, least) {
        const far = Math.abs(offset)
        return far <= 1 ? 1 - far * (1 - near) : Math.max(least, near - (far - 1) * step)
    }

    onItemsChanged: {
        if (currentIndex >= items.length)
            currentIndex = Math.max(0, items.length - 1)
    }
    onCurrentIndexChanged: {
        if (gliding)
            return
        target = currentIndex
        place = currentIndex
    }

    Behavior on place {
        enabled: carousel.gliding
        NumberAnimation { duration: 200; easing.type: Easing.OutCubic }
    }

    Repeater {
        model: carousel.slots

        Item {
            id: slot

            required property int index
            readonly property int number: index + carousel.slots * Math.round((carousel.place - index) / carousel.slots)
            readonly property real offset: number - carousel.place
            readonly property int position: carousel.wrap(number, carousel.amount)
            readonly property var game: carousel.items[position] || null

            readonly property bool named: game !== null && game.path !== undefined
            readonly property bool uncovered: art.source.toString() === "" || art.status === Image.Error

            visible: game !== null && (carousel.amount > 2 || (number >= carousel.target && number < carousel.target + carousel.amount))
            width: carousel.box * 0.78
            height: carousel.box
            x: (carousel.width - width) / 2 + carousel.distanceAt(offset)
            z: carousel.slots - Math.abs(offset)
            scale: carousel.fade(offset, 0.66, 0.03, 0.5)
            opacity: carousel.fade(offset, 0.82, 0.08, 0.5)

            Image {
                id: art
                anchors.fill: parent
                asynchronous: true
                mipmap: true
                source: slot.game && slot.game.cover ? slot.game.cover : ""
                sourceSize.height: Math.ceil(carousel.box)
                fillMode: Image.PreserveAspectFit
            }

            Rectangle {
                id: card

                property color tint: iconColors.of(slot.named ? slot.game.icon : "")

                anchors.centerIn: parent
                visible: slot.uncovered && slot.named
                width: height * 0.7
                height: parent.height
                radius: 16 * Theme.unit
                border.width: 2 * Theme.unit
                border.color: Theme.blend(Theme.raised, card.tint, 0.7)

                gradient: Gradient {
                    GradientStop { position: 0; color: Theme.blend(Theme.raised, card.tint, 0.5) }
                    GradientStop { position: 1; color: Theme.blend(Theme.surface, card.tint, 0.14) }
                }

                Text {
                    anchors { fill: parent; margins: 28 * Theme.unit }
                    text: slot.named ? slot.game.name : ""
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: carousel.box * 0.09
                    font.weight: Font.Bold
                    fontSizeMode: Text.Fit
                    minimumPixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.Wrap
                }
            }

            Tile {
                anchors.centerIn: parent
                visible: slot.uncovered && !slot.named
                width: parent.width * 0.8
                height: width
                icon: slot.game && slot.game.icon ? slot.game.icon : ""
            }

            MouseArea {
                anchors.fill: parent
                onClicked: {
                    if (slot.number !== carousel.target)
                        carousel.glide(slot.number - carousel.target)
                    carousel.opened(slot.position)
                }
            }
        }
    }
}
