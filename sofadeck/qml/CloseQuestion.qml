import QtQuick

Item {
    id: page

    readonly property var info: core.closeQuestion

    function reset() {
        answers.currentIndex = 1
    }

    function act(name) {
        switch (name) {
        case "up": answers.move(-1); break
        case "down": answers.move(1); break
        case "confirm": answer(answers.currentIndex); break
        case "back": core.cancelClose(); break
        }
    }

    function answer(position) {
        if (position === 0)
            core.confirmClose()
        else
            core.cancelClose()
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#a6000000"
    }

    Rectangle {
        anchors.centerIn: parent
        width: 1040 * Theme.unit
        height: content.implicitHeight + 104 * Theme.unit
        radius: 36 * Theme.unit
        color: Theme.surface

        Column {
            id: content
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 52 * Theme.unit }
            spacing: 20 * Theme.unit

            Text {
                width: parent.width
                text: "Você está forçando o fechamento do aplicativo"
                color: Theme.text
                font { pixelSize: 40 * Theme.unit; weight: Font.Bold }
                wrapMode: Text.Wrap
            }

            Text {
                width: parent.width
                text: "Deseja continuar? O que não foi salvo em " + page.info.name + " pode ser perdido"
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 28 * Theme.unit
                wrapMode: Text.Wrap
            }

            ConsoleRows {
                id: answers
                width: parent.width
                height: contentHeight
                interactive: false
                rows: [{ title: "Sim" }, { title: "Não" }]
                onChosen: position => page.answer(position)
            }
        }
    }

    Hints {
        anchors { left: parent.left; bottom: parent.bottom }
        items: [[core.labels.confirm, "Escolher"], [core.labels.back, "Voltar"]]
    }
}
