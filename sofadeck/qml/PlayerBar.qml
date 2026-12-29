import QtQuick

Rectangle {
    id: bar

    readonly property var playing: streaming.playing
    readonly property bool controlled: playing.controlled === true

    radius: 28 * Theme.unit
    color: "#f20f1217"

    function clock(seconds) {
        const total = Math.floor(seconds || 0)
        const parts = [Math.floor(total / 3600), Math.floor(total / 60) % 60, total % 60]
        return (parts[0] ? parts : parts.slice(1)).map((part, index) => index ? String(part).padStart(2, "0") : part).join(":")
    }

    Column {
        anchors { fill: parent; margins: 28 * Theme.unit }
        spacing: 18 * Theme.unit

        Item {
            width: parent.width
            height: 40 * Theme.unit

            Text {
                anchors { left: parent.left; right: time.left; rightMargin: 24 * Theme.unit; verticalCenter: parent.verticalCenter }
                text: bar.playing.advert ? "Anúncio" : bar.playing.title || ""
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 30 * Theme.unit
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }

            Text {
                id: time
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                text: !bar.controlled ? "" : (bar.playing.paused ? "Pausado   " : "") + bar.clock(bar.playing.time)
                    + (bar.playing.duration ? " / " + bar.clock(bar.playing.duration) : "")
                color: Theme.muted
                font.pixelSize: 25 * Theme.unit
            }
        }

        Rectangle {
            visible: bar.controlled
            width: parent.width
            height: 8 * Theme.unit
            radius: height / 2
            color: Theme.raised

            Rectangle {
                width: bar.playing.duration ? parent.width * Math.min(1, bar.playing.time / bar.playing.duration) : 0
                height: parent.height
                radius: height / 2
                color: Theme.text
            }
        }

        Hints {
            anchors.horizontalCenter: parent.horizontalCenter
            items: !bar.controlled && core.modeName === "mouse" ? [
                ["Analógico", "Mover o mouse"], [core.labels.confirm, "Clicar"], [core.labels.north, "Teclado"],
                [core.settings.modeShortcut, "Modo controle"], [core.labels.guide, "Menu"]
            ] : [[core.labels.confirm, bar.playing.skippable ? "Pular anúncio" : bar.playing.paused ? "Continuar" : "Pausar"], ["◀ ▶", "Avançar e voltar"]]
                .concat(bar.playing.local ? [["▲ ▼", "Volume"]] : [])
                .concat(bar.playing.files > 1 ? [[core.labels.l1 + " " + core.labels.r1, "Trocar de vídeo"]] : [])
                .concat(bar.playing.subtitles ? [[core.labels.north, "Legendas"]] : [])
                .concat(bar.playing.skipLabel ? [[core.labels.west, bar.playing.skipLabel]] : [])
                .concat(bar.controlled ? [] : [[core.labels.north, "Tela cheia"], [core.settings.modeShortcut, "Usar mouse"]])
                .concat([[core.labels.back, bar.playing.local ? "Voltar à lista" : "Voltar ao catálogo"]])
        }
    }
}
