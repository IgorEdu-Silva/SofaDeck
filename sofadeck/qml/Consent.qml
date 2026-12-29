import QtQuick

Item {
    id: consent

    readonly property var notice: core.notice
    readonly property bool missing: (notice.missing || "") !== ""

    visible: notice.name !== undefined

    function act(name) {
        if (name === "back" || (name === "confirm" && missing))
            core.dismissNotice()
        else if (name === "confirm")
            core.acceptNotice()
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#d9080a0e"

        MouseArea { anchors.fill: parent }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, 1160 * Theme.unit)
        height: body.implicitHeight + 112 * Theme.unit
        radius: 32 * Theme.unit
        color: Theme.surface

        Column {
            id: body
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 56 * Theme.unit }
            spacing: 32 * Theme.unit

            Row {
                spacing: 28 * Theme.unit

                Image {
                    id: emblem
                    width: 84 * Theme.unit
                    height: width
                    sourceSize: Qt.size(width, height)
                    source: consent.notice.icon ? "image://icone/" + encodeURIComponent(consent.notice.icon) : ""
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    width: body.width - emblem.width - 28 * Theme.unit
                    text: consent.missing ? "Falta um programa para usar " + consent.notice.name
                        : "Antes de usar " + (consent.notice.name || "")
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 42 * Theme.unit
                    font.weight: Font.Bold
                    wrapMode: Text.Wrap
                }
            }

            Text {
                width: parent.width
                visible: consent.missing
                text: consent.notice.missing || ""
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 29 * Theme.unit
                wrapMode: Text.Wrap
            }

            Repeater {
                model: consent.missing ? [] : consent.notice.lines || []

                Row {
                    id: line

                    required property string modelData

                    spacing: 18 * Theme.unit

                    Text {
                        id: mark
                        text: "•"
                        color: Theme.muted
                        font.pixelSize: 27 * Theme.unit
                    }

                    Text {
                        width: body.width - mark.width - 18 * Theme.unit
                        text: line.modelData
                        textFormat: Text.PlainText
                        color: Theme.text
                        font.pixelSize: 27 * Theme.unit
                        wrapMode: Text.Wrap
                    }
                }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                topPadding: 12 * Theme.unit
                spacing: 20 * Theme.unit

                Pill {
                    visible: !consent.missing
                    strong: true
                    key: core.labels.confirm
                    label: "Aceito e não mostrar mais"
                    onClicked: core.acceptNotice()
                }

                Pill {
                    key: core.labels.back
                    label: consent.missing ? "Voltar" : "Agora não"
                    onClicked: core.dismissNotice()
                }
            }
        }
    }
}
