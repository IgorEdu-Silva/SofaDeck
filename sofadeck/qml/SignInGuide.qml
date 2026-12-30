import QtQuick

Rectangle {
    id: guide

    readonly property var content: streaming.guide
    readonly property var steps: content.service ? [
        "Aperte " + core.labels.north + " para abrir o teclado, coloque seu e-mail e clique em “" + content.next + "”",
        "Aperte " + core.labels.north + " de novo e coloque sua senha",
        "Clique em “" + content.enter + "”" + (content.profiles ? ", escolha o perfil" : "") + " e aguarde carregar por completo: o SofaDeck volta sozinho"
    ] : []

    radius: 28 * Theme.unit
    color: Theme.base
    border { width: Math.max(1, 2 * Theme.unit); color: Theme.raised }

    Text {
        id: title
        anchors { left: parent.left; top: parent.top; leftMargin: 40 * Theme.unit; topMargin: 24 * Theme.unit }
        text: "Entrar: " + (guide.content.service || "")
        color: Theme.text
        font { pixelSize: 30 * Theme.unit; weight: Font.Bold }
    }

    Text {
        anchors { right: parent.right; baseline: title.baseline; rightMargin: 40 * Theme.unit }
        text: "Controle no modo mouse: o analógico esquerdo move e " + core.labels.confirm + " clica   ·   " + core.labels.guide + " desiste e volta"
        color: Theme.muted
        font.pixelSize: 23 * Theme.unit
    }

    Row {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 40 * Theme.unit; bottomMargin: 26 * Theme.unit }
        height: 112 * Theme.unit
        spacing: 36 * Theme.unit

        Repeater {
            model: guide.steps

            Row {
                id: step

                required property int index
                required property string modelData
                readonly property bool done: index < guide.content.step
                readonly property bool active: index === guide.content.step

                width: (parent.width - 72 * Theme.unit) / 3
                spacing: 18 * Theme.unit
                opacity: done ? 0.55 : 1

                Rectangle {
                    width: 52 * Theme.unit
                    height: width
                    radius: width / 2
                    color: step.active ? guide.content.tint : Theme.raised

                    Text {
                        anchors.centerIn: parent
                        text: step.done ? "✓" : step.index + 1
                        color: Theme.text
                        font { pixelSize: 26 * Theme.unit; weight: Font.Bold }
                    }
                }

                Text {
                    width: parent.width - 70 * Theme.unit
                    text: step.modelData
                    color: step.active ? Theme.text : Theme.muted
                    font.pixelSize: 25 * Theme.unit
                    wrapMode: Text.WordWrap
                    maximumLineCount: 4
                }
            }
        }
    }
}
