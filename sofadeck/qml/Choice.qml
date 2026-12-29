import QtQuick

Item {
    id: choice

    property string title: ""
    property string subtitle: ""
    property var items: []

    visible: false

    function open(heading, detail, entries) {
        title = heading
        subtitle = detail
        items = entries
        list.currentIndex = 0
        visible = true
    }

    function close() {
        visible = false
    }

    function choose(position) {
        const item = items[position]
        if (!item)
            return
        close()
        item.run()
    }

    function act(name) {
        switch (name) {
        case "up": list.decrementCurrentIndex(); break
        case "down": list.incrementCurrentIndex(); break
        case "confirm": choose(list.currentIndex); break
        case "back":
        case "north": close(); break
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#b3080a0e"

        MouseArea {
            anchors.fill: parent
            onClicked: choice.close()
        }
    }

    Rectangle {
        anchors { top: parent.top; bottom: parent.bottom; right: parent.right; margins: -24 * Theme.unit }
        width: 680 * Theme.unit
        radius: 32 * Theme.unit
        color: Theme.surface

        MouseArea { anchors.fill: parent }

        Column {
            id: heading
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 40 * Theme.unit }
            spacing: 6 * Theme.unit

            Text {
                width: parent.width
                text: choice.title
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 38 * Theme.unit
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            Text {
                width: parent.width
                visible: text !== ""
                text: choice.subtitle
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 24 * Theme.unit
                wrapMode: Text.Wrap
            }
        }

        Lines {
            id: list
            anchors { left: parent.left; right: parent.right; top: heading.bottom; bottom: hints.top }
            anchors.margins: 32 * Theme.unit
            restColor: "transparent"
            entries: choice.items
            onChosen: position => choice.choose(position)
        }

        Hints {
            id: hints
            anchors { left: parent.left; bottom: parent.bottom; margins: 40 * Theme.unit }
            items: [[core.labels.confirm, "Escolher"], [core.labels.back, "Voltar"]]
        }
    }
}
