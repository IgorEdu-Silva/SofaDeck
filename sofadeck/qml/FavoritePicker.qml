import QtQuick

Item {
    id: picker

    property var emulators: []
    property var chosen: []
    property int limit: 4
    property bool full: false
    property var closed: () => {}

    visible: false

    function open(whenClosed) {
        const choices = core.favoriteChoices()
        emulators = choices.emulators
        chosen = choices.chosen
        limit = choices.limit
        full = false
        closed = whenClosed
        list.currentIndex = 0
        visible = true
    }

    function toggle(position) {
        const emulator = emulators[position]
        if (!emulator)
            return
        const marked = chosen.includes(emulator.id)
        full = !marked && chosen.length >= limit
        if (!full)
            chosen = marked ? chosen.filter(id => id !== emulator.id) : chosen.concat([emulator.id])
    }

    function leave() {
        visible = false
        closed()
    }

    function finish() {
        core.setFavoriteEmulators(chosen)
        leave()
    }

    function act(name) {
        switch (name) {
        case "up": list.decrementCurrentIndex(); break
        case "down": list.incrementCurrentIndex(); break
        case "confirm": toggle(list.currentIndex); break
        case "north": finish(); break
        case "back": leave(); break
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#d9080a0e"

        MouseArea { anchors.fill: parent }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, 1080 * Theme.unit)
        height: Math.min(parent.height, 900 * Theme.unit)
        radius: 32 * Theme.unit
        color: Theme.surface

        Column {
            id: heading
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 44 * Theme.unit }
            spacing: 8 * Theme.unit

            Text {
                width: parent.width
                text: picker.emulators.length > 1 ? "Identifiquei " + picker.emulators.length + " emuladores" : "Identifiquei 1 emulador"
                color: Theme.text
                font.pixelSize: 40 * Theme.unit
                font.weight: Font.DemiBold
            }

            Text {
                width: parent.width
                text: "Quais você gostaria de adicionar aos favoritos do acesso rápido dos jogos?"
                color: Theme.text
                font.pixelSize: 26 * Theme.unit
                wrapMode: Text.Wrap
            }

            Text {
                width: parent.width
                text: picker.full ? "Você já marcou " + picker.limit + ". Desmarque um para colocar outro"
                    : "Marque até " + picker.limit + ", na ordem em que devem aparecer. Marcados: " + picker.chosen.length
                color: picker.full ? Theme.accent : Theme.muted
                font.pixelSize: 24 * Theme.unit
                wrapMode: Text.Wrap
            }
        }

        ListView {
            id: list
            anchors { left: parent.left; right: parent.right; top: heading.bottom; bottom: actions.top; margins: 32 * Theme.unit }
            model: picker.emulators.length
            spacing: 8 * Theme.unit
            clip: true
            highlightMoveDuration: 100
            preferredHighlightBegin: 0
            preferredHighlightEnd: height

            delegate: Rectangle {
                id: line

                required property int index
                readonly property var emulator: picker.emulators[index] || ({ id: "", name: "", icon: "", detail: "" })
                readonly property int place: picker.chosen.indexOf(emulator.id) + 1
                readonly property bool active: ListView.isCurrentItem

                width: list.width
                height: 92 * Theme.unit
                radius: 16 * Theme.unit
                color: active ? Theme.raised : "transparent"
                border.width: active ? 4 * Theme.unit : 0
                border.color: Theme.accent

                Image {
                    id: icon
                    anchors { left: parent.left; leftMargin: 28 * Theme.unit; verticalCenter: parent.verticalCenter }
                    width: 56 * Theme.unit
                    height: width
                    sourceSize: Qt.size(width, height)
                    fillMode: Image.PreserveAspectFit
                    source: "image://icone/" + encodeURIComponent(line.emulator.icon || "input-gaming")
                }

                Column {
                    anchors { left: icon.right; right: badge.left; verticalCenter: parent.verticalCenter; margins: 24 * Theme.unit }

                    Text {
                        width: parent.width
                        text: line.emulator.name
                        textFormat: Text.PlainText
                        color: Theme.text
                        font.pixelSize: 28 * Theme.unit
                        font.weight: line.place ? Font.Bold : Font.Normal
                        elide: Text.ElideRight
                    }

                    Text {
                        width: parent.width
                        visible: text !== ""
                        text: line.emulator.detail
                        textFormat: Text.PlainText
                        color: Theme.muted
                        font.pixelSize: 21 * Theme.unit
                        elide: Text.ElideRight
                    }
                }

                Rectangle {
                    id: badge
                    anchors { right: parent.right; rightMargin: 28 * Theme.unit; verticalCenter: parent.verticalCenter }
                    width: 56 * Theme.unit
                    height: width
                    radius: width / 2
                    color: line.place ? Theme.accent : "transparent"
                    border.width: line.place ? 0 : 3 * Theme.unit
                    border.color: Theme.muted

                    Text {
                        anchors.centerIn: parent
                        text: line.place ? line.place + "º" : ""
                        color: Theme.surface
                        font.pixelSize: 27 * Theme.unit
                        font.weight: Font.Bold
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        list.currentIndex = line.index
                        picker.toggle(line.index)
                    }
                }
            }
        }

        Row {
            id: actions
            anchors { left: parent.left; bottom: parent.bottom; margins: 40 * Theme.unit }
            spacing: 20 * Theme.unit

            Pill {
                strong: true
                key: core.labels.confirm
                label: picker.emulators[list.currentIndex] && picker.chosen.includes(picker.emulators[list.currentIndex].id) ? "Desmarcar" : "Marcar"
                onClicked: picker.toggle(list.currentIndex)
            }

            Pill {
                key: core.labels.north
                label: "Concluir"
                onClicked: picker.finish()
            }

            Pill {
                key: core.labels.back
                label: "Cancelar"
                onClicked: picker.leave()
            }
        }
    }
}
