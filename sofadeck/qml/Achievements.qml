import QtQuick

Item {
    id: panel

    readonly property var game: core.achievements
    readonly property bool ready: game.state === "pronto"
    readonly property bool canOpenEmulator: game.state !== undefined && !game.ready

    visible: game.state !== undefined

    function act(name) {
        switch (name) {
        case "up": list.decrementCurrentIndex(); break
        case "down": list.incrementCurrentIndex(); break
        case "back": core.closeAchievements(); break
        case "confirm":
            if (canOpenEmulator)
                core.openAchievementsEmulator()
            break
        }
    }

    onReadyChanged: list.currentIndex = 0

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#080a0e"

        MouseArea { anchors.fill: parent }
    }

    Column {
        id: side
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        width: 460 * Theme.unit
        spacing: 24 * Theme.unit

        Image {
            visible: Boolean(panel.game.cover)
            width: parent.width
            height: 440 * Theme.unit
            asynchronous: true
            mipmap: true
            source: panel.game.cover || ""
            sourceSize.height: Math.ceil(height)
            fillMode: Image.PreserveAspectFit
        }

        Text {
            width: parent.width
            text: panel.game.name || ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 38 * Theme.unit
            font.weight: Font.Bold
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Rectangle {
            visible: panel.ready
            width: parent.width
            height: 14 * Theme.unit
            radius: height / 2
            color: Theme.raised

            Rectangle {
                width: parent.width * (panel.game.total ? panel.game.earned / panel.game.total : 0)
                height: parent.height
                radius: height / 2
                color: "#e0b058"
            }
        }

        Text {
            visible: panel.ready
            width: parent.width
            text: panel.ready ? panel.game.earned + " de " + panel.game.total + " conquistas"
                + (panel.game.allPoints ? "\n" + panel.game.points + " de " + panel.game.allPoints + " pontos" : "") : ""
            color: Theme.text
            font.pixelSize: 28 * Theme.unit
        }

        Text {
            visible: panel.ready && !panel.game.sure
            width: parent.width
            text: "Encontrado pelo nome. A sua versão do jogo pode não registrar conquistas."
            color: Theme.muted
            font.pixelSize: 23 * Theme.unit
            wrapMode: Text.Wrap
        }

        Text {
            visible: panel.canOpenEmulator
            width: parent.width
            text: "As conquistas estão desligadas no " + (panel.game.emulator || "")
                + ". Para ganhar enquanto joga, abra o programa e entre na sua conta em Configurações → Conquistas."
            textFormat: Text.PlainText
            color: "#e0b058"
            font.pixelSize: 23 * Theme.unit
            wrapMode: Text.Wrap
        }
    }

    Text {
        anchors.centerIn: list
        visible: text !== ""
        width: list.width * 0.8
        text: panel.game.message || (panel.ready ? "" : "Buscando as conquistas…")
        textFormat: Text.PlainText
        color: Theme.muted
        font.pixelSize: 32 * Theme.unit
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
    }

    ListView {
        id: list
        anchors { left: side.right; right: parent.right; top: parent.top; bottom: hints.top }
        anchors.leftMargin: 64 * Theme.unit
        anchors.bottomMargin: 28 * Theme.unit
        model: panel.ready ? panel.game.entries.length : 0
        spacing: 12 * Theme.unit
        clip: true
        highlightMoveDuration: 120
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: height * 0.3
        preferredHighlightEnd: height * 0.7

        delegate: Rectangle {
            id: line

            required property int index
            readonly property var entry: panel.ready && panel.game.entries[index] || ({})
            readonly property bool active: ListView.isCurrentItem

            width: list.width
            height: 124 * Theme.unit
            radius: 20 * Theme.unit
            color: active ? Theme.raised : Theme.surface
            border.width: active ? 4 * Theme.unit : 0
            border.color: Theme.accent

            Image {
                id: badge
                anchors { left: parent.left; leftMargin: 20 * Theme.unit; verticalCenter: parent.verticalCenter }
                width: line.entry.badge ? 84 * Theme.unit : 0
                height: 84 * Theme.unit
                asynchronous: true
                source: line.entry.badge || ""
                opacity: line.entry.earned ? 1 : 0.6
            }

            Text {
                id: state
                anchors { right: parent.right; rightMargin: 28 * Theme.unit; verticalCenter: parent.verticalCenter }
                text: [line.entry.points ? line.entry.points + " pontos" : "", line.entry.date || ""].filter(Boolean).join("\n")
                color: line.entry.earned ? "#e0b058" : Theme.muted
                font.pixelSize: 24 * Theme.unit
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignRight
            }

            Column {
                anchors { left: badge.right; right: state.left; verticalCenter: parent.verticalCenter }
                anchors.leftMargin: 24 * Theme.unit
                anchors.rightMargin: 24 * Theme.unit
                spacing: 4 * Theme.unit

                Text {
                    width: parent.width
                    text: line.entry.title || ""
                    textFormat: Text.PlainText
                    color: line.entry.earned ? Theme.text : Theme.muted
                    font.pixelSize: 28 * Theme.unit
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }

                Text {
                    width: parent.width
                    text: line.entry.detail || ""
                    textFormat: Text.PlainText
                    color: Theme.muted
                    font.pixelSize: 22 * Theme.unit
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
            }
        }
    }

    Hints {
        id: hints
        anchors { left: list.left; bottom: parent.bottom }
        items: (panel.canOpenEmulator ? [[core.labels.confirm, "Abrir o " + panel.game.emulator]] : [])
            .concat([[core.labels.back, "Voltar"]])
    }
}
