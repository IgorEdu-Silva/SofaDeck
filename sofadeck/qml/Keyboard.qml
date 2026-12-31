import QtQuick

Item {
    id: keyboard

    readonly property var letters: ["1234567890", "qwertyuiop", "asdfghjklç", "zxcvbnm,.-", "áàâãéêíóôõ", "ú@/:_?!&+="]
    readonly property var symbols: ["1234567890", "!@#$%&*()_", "-+=/\\|<>[]", "{}'\"`~^;:?", ".,ºª§°€£¢¬", "«»–—…•©®™²"]
    readonly property var rows: symbolic ? symbols : letters
    property bool shifted: false
    property bool symbolic: false
    property int row: 1
    property int column: 0
    property string text: ""

    function reset() {
        text = core.keyboard.text
        shifted = false
        symbolic = false
        row = 1
        column = 0
    }

    function keyAt(line, position) {
        const key = rows[line][position]
        return shifted && !symbolic ? key.toUpperCase() : key
    }

    function insert(key) {
        text += key
        shifted = false
    }

    function act(name) {
        switch (name) {
        case "left": column = (column + 9) % 10; break
        case "right": column = (column + 1) % 10; break
        case "up": row = (row + rows.length - 1) % rows.length; break
        case "down": row = (row + 1) % rows.length; break
        case "confirm": insert(keyAt(row, column)); break
        case "north": insert(" "); break
        case "west": text = Array.from(text).slice(0, -1).join(""); break
        case "l1": shifted = !shifted; break
        case "r1": symbolic = !symbolic; break
        case "start": core.submitText(text, true); break
        case "select": core.submitText(text, false); break
        case "back": core.cancelKeyboard(); break
        }
    }

    Column {
        anchors { left: parent.left; right: parent.right; bottom: hints.top; bottomMargin: 28 * Theme.unit }
        spacing: 20 * Theme.unit

        Text {
            text: core.keyboard.title
            color: Theme.muted
            font.pixelSize: 26 * Theme.unit
        }

        Rectangle {
            width: parent.width
            height: 88 * Theme.unit
            radius: 16 * Theme.unit
            color: Theme.surface

            Text {
                anchors { fill: parent; leftMargin: 28 * Theme.unit; rightMargin: 28 * Theme.unit }
                verticalAlignment: Text.AlignVCenter
                text: keyboard.text + "▏"
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 34 * Theme.unit
                elide: Text.ElideLeft
            }
        }

        Repeater {
            model: keyboard.rows.length

            Row {
                id: line

                required property int index

                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 10 * Theme.unit

                Repeater {
                    model: 10

                    Rectangle {
                        id: key

                        required property int index
                        readonly property bool active: line.index === keyboard.row && index === keyboard.column

                        width: 112 * Theme.unit
                        height: 72 * Theme.unit
                        radius: 12 * Theme.unit
                        color: active ? Theme.accent : Theme.raised

                        Text {
                            anchors.centerIn: parent
                            text: keyboard.keyAt(line.index, key.index)
                            textFormat: Text.PlainText
                            color: key.active ? Theme.accentText : Theme.text
                            font.pixelSize: 32 * Theme.unit
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: keyboard.insert(keyboard.keyAt(line.index, key.index))
                        }
                    }
                }
            }
        }
    }

    Hints {
        id: hints
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        spacing: 26 * Theme.unit
        items: (core.keyboard.submits ? [[core.labels.start, "Enviar"], [core.labels.select, "Só inserir"]] : [[core.labels.start, "Inserir"]]).concat([
                [core.labels.west, "Apagar"],
                [core.labels.north, "Espaço"], [core.labels.l1, "Maiúscula"], [core.labels.r1, "Símbolos"],
                [core.labels.back, "Cancelar"]])
    }
}
