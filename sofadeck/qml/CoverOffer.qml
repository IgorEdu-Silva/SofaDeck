import QtQuick

Item {
    id: offer

    property string game: ""
    property int missing: 0

    visible: false

    function open(name, picture, amount) {
        game = name
        missing = amount
        preview.source = ""
        preview.source = picture
        visible = true
    }

    function answer(wanted) {
        visible = false
        core.answerCovers(wanted)
    }

    function act(name) {
        if (name === "confirm")
            answer(true)
        else if (name === "back")
            answer(false)
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#d9080a0e"

        MouseArea { anchors.fill: parent }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, 1240 * Theme.unit)
        height: 640 * Theme.unit
        radius: 32 * Theme.unit
        color: Theme.surface

        Image {
            id: preview
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 56 * Theme.unit }
            width: 380 * Theme.unit
            asynchronous: true
            cache: false
            mipmap: true
            fillMode: Image.PreserveAspectFit
        }

        Column {
            anchors { left: preview.right; right: parent.right; verticalCenter: parent.verticalCenter; margins: 56 * Theme.unit }
            spacing: 24 * Theme.unit

            Text {
                width: parent.width
                text: "Baixar as capas dos jogos em formato 3D?"
                color: Theme.text
                font.pixelSize: 42 * Theme.unit
                font.weight: Font.Bold
                wrapMode: Text.Wrap
            }

            Text {
                width: parent.width
                text: (offer.missing > 1 ? offer.missing + " jogos dos emuladores estão" : "1 jogo dos emuladores está")
                    + " sem capa 3D. Ao lado, uma prévia de como fica " + offer.game + "."
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 29 * Theme.unit
                wrapMode: Text.Wrap
            }

            Text {
                width: parent.width
                text: "Imagens de " + core.settings.coverCredits
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 24 * Theme.unit
                wrapMode: Text.Wrap
            }

            Row {
                topPadding: 12 * Theme.unit
                spacing: 20 * Theme.unit

                Pill {
                    strong: true
                    key: core.labels.confirm
                    label: "Baixar"
                    onClicked: offer.answer(true)
                }

                Pill {
                    key: core.labels.back
                    label: "Agora não"
                    onClicked: offer.answer(false)
                }
            }
        }
    }
}
