import QtQuick

Item {
    id: capture

    opacity: core.capturingShortcut ? 1 : 0
    visible: opacity > 0

    Behavior on opacity { NumberAnimation { duration: 160 } }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#e6080a0e"

        MouseArea {
            anchors.fill: parent
            onClicked: core.cancelCapture()
        }
    }

    Column {
        anchors.centerIn: parent
        width: parent.width * 0.8
        spacing: 28 * Theme.unit

        Text {
            width: parent.width
            text: core.capturedText || "Aperte os botões juntos"
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 64 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            text: "Solte para salvar. Para cancelar, espere alguns segundos."
            color: Theme.muted
            font.pixelSize: 28 * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
        }
    }
}
