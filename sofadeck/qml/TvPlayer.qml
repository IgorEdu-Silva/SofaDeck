import QtQuick

Item {
    id: player

    readonly property var playing: streaming.playing
    readonly property bool panel: playing.zone === "temporadas" || playing.zone === "episodios"
    readonly property bool choosing: playing.zone === "escolha"
    readonly property bool leaving: playing.zone === "sair"
    readonly property var buttons: playing.buttons || []
    readonly property var labels: ({ legendas: "Legendas", qualidade: "Qualidade", episodios: "Temporadas e episódios" })
    readonly property var icons: ({ legendas: "subtitles", qualidade: "quality", episodios: "list", voltar: "back", avancar: "forward" })
    readonly property bool still: playing.kind === "imagem"
    readonly property bool sound: playing.kind === "audio"
    readonly property bool atTrack: playing.zone === "linha"
    readonly property bool atButtons: playing.zone === "botoes"
    readonly property real unit: Math.min(width / 1920, height / 1080)
    readonly property real share: playing.duration ? Math.min(1, playing.time / playing.duration) : 0

    function clock(seconds) {
        const total = Math.floor(seconds || 0)
        const parts = [Math.floor(total / 3600), Math.floor(total / 60) % 60, total % 60]
        return (parts[0] ? parts : parts.slice(1)).map((part, index) => index ? String(part).padStart(2, "0") : part).join(":")
    }

    function state(name) {
        return buttons.find(button => button.name === name) || null
    }

    Rectangle {
        anchors.fill: parent
        visible: player.sound
        color: Theme.base

        TvCard {
            anchors { centerIn: parent; verticalCenterOffset: -60 * player.unit }
            width: 480 * player.unit
            height: width
            unit: player.unit
            named: false
            item: ({ picture: player.playing.picture || "", icon: "music" })
        }
    }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#cc000000" }
            GradientStop { position: 0.3; color: "#00000000" }
            GradientStop { position: 0.55; color: "#00000000" }
            GradientStop { position: 1; color: "#e6000000" }
        }
    }

    Column {
        x: 80 * player.unit
        y: 60 * player.unit
        width: parent.width - 160 * player.unit
        spacing: 8 * player.unit

        Text {
            width: parent.width
            text: player.playing.advert ? "Anúncio" : player.playing.title || ""
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: 46 * player.unit; weight: Font.Bold }
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            text: player.playing.detail || ""
            textFormat: Text.PlainText
            color: "#d5d8de"
            font.pixelSize: 30 * player.unit
            elide: Text.ElideRight
        }
    }

    Rectangle {
        anchors.centerIn: parent
        visible: player.playing.paused === true && !player.sound
        width: 150 * player.unit
        height: width
        radius: width / 2
        color: "#c00f1217"

        TvIcon {
            anchors.centerIn: parent
            width: 72 * player.unit
            height: width
            name: "pause"
        }
    }

    Item {
        id: time
        visible: !player.still
        anchors { left: parent.left; right: parent.right; margins: 80 * player.unit; bottom: parent.bottom; bottomMargin: 220 * player.unit }
        height: 42 * player.unit

        Text {
            id: passed
            anchors.verticalCenter: parent.verticalCenter
            text: player.clock(player.playing.time)
            color: Theme.text
            font.pixelSize: 27 * player.unit
        }

        Text {
            id: total
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            text: player.clock(player.playing.duration)
            color: Theme.text
            font.pixelSize: 27 * player.unit
        }

        Rectangle {
            id: track
            anchors { left: passed.right; right: total.left; margins: 28 * player.unit; verticalCenter: parent.verticalCenter }
            height: (player.atTrack ? 16 : 10) * player.unit
            radius: height / 2
            color: "#59ffffff"

            Rectangle {
                width: parent.width * player.share
                height: parent.height
                radius: height / 2
                color: player.playing.tint || Theme.text
            }

            Rectangle {
                x: parent.width * player.share - width / 2
                anchors.verticalCenter: parent.verticalCenter
                width: (player.atTrack ? 42 : 24) * player.unit
                height: width
                radius: width / 2
                color: Theme.text
            }
        }
    }

    Row {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 100 * player.unit }
        spacing: 28 * player.unit

        Repeater {
            model: ["voltar", "pausar", "avancar"]

            Rectangle {
                id: round

                required property string modelData
                readonly property bool active: player.atButtons && player.playing.button === modelData

                visible: player.state(modelData) !== null

                width: 92 * player.unit
                height: width
                radius: width / 2
                color: active ? Theme.text : "#d01b2028"

                TvIcon {
                    anchors.centerIn: parent
                    width: 46 * player.unit
                    height: width
                    name: round.modelData === "pausar" ? (player.playing.paused ? "play" : "pause") : player.icons[round.modelData]
                    color: round.active ? Theme.base : Theme.text
                }

                Text {
                    anchors { centerIn: parent; verticalCenterOffset: 2 * player.unit }
                    visible: round.modelData !== "pausar"
                    text: "10"
                    color: round.active ? Theme.base : Theme.text
                    font { pixelSize: 15 * player.unit; weight: Font.Bold }
                }
            }
        }
    }

    Row {
        x: 80 * player.unit
        anchors { bottom: parent.bottom; bottomMargin: 108 * player.unit }
        spacing: 18 * player.unit

        Repeater {
            model: ["legendas", "qualidade"]

            TvPill {
                required property string modelData
                readonly property var button: player.state(modelData)

                visible: button !== null
                unit: player.unit
                icon: player.icons[modelData]
                label: player.labels[modelData]
                usable: button !== null && button.enabled
                active: player.atButtons && player.playing.button === modelData
            }
        }
    }

    TvPill {
        anchors { right: parent.right; rightMargin: 80 * player.unit; bottom: parent.bottom; bottomMargin: 108 * player.unit }
        visible: player.state("episodios") !== null
        unit: player.unit
        icon: "list"
        label: player.labels.episodios
        active: player.atButtons && player.playing.button === "episodios"
    }

    Hints {
        x: 80 * player.unit
        anchors { bottom: parent.bottom; bottomMargin: 34 * player.unit }
        visible: !player.choosing && !player.leaving
        items: [["◀ ▶", player.still ? "Trocar imagem" : "Mover"]].concat(player.still ? [] : [[core.labels.confirm, player.playing.skippable ? "Pular anúncio" : "Usar"]]).concat([[core.labels.back, player.sound ? "Sair" : "Esconder ou sair"]])
            .concat(player.playing.subtitles ? [[core.labels.north, "Legendas"]] : [])
            .concat(player.playing.files > 1 && !player.still ? [[core.labels.l1 + " " + core.labels.r1, "Trocar de arquivo"]] : [])
            .concat(player.playing.skipLabel ? [[core.labels.west, player.playing.skipLabel]] : [])
    }

    Rectangle {
        anchors.fill: parent
        visible: player.panel || player.choosing || player.leaving
        color: "#77000000"
    }

    Rectangle {
        id: panel
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        visible: player.panel
        width: 1120 * player.unit
        color: Theme.base

        Text {
            id: name
            x: 50 * player.unit
            y: 60 * player.unit
            width: parent.width - 110 * player.unit
            text: player.playing.library || ""
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: 42 * player.unit; weight: Font.Bold }
            elide: Text.ElideRight
        }

        ListView {
            id: seasons
            x: 50 * player.unit
            y: 146 * player.unit
            width: 250 * player.unit
            height: parent.height - 260 * player.unit
            clip: true
            spacing: 12 * player.unit
            model: player.playing.seasons || []
            currentIndex: player.playing.season || 0

            delegate: Rectangle {
                id: season

                required property int index
                required property string modelData
                readonly property bool chosen: index === player.playing.season
                readonly property bool active: chosen && player.playing.zone === "temporadas"

                width: seasons.width
                height: 76 * player.unit
                radius: 20 * player.unit
                color: active ? Theme.text : chosen ? Theme.surface : "transparent"

                Text {
                    anchors { fill: parent; leftMargin: 26 * player.unit; rightMargin: 16 * player.unit }
                    text: season.modelData
                    textFormat: Text.PlainText
                    color: season.active ? Theme.base : season.chosen ? Theme.text : Theme.muted
                    font { pixelSize: 28 * player.unit; weight: season.chosen ? Font.DemiBold : Font.Normal }
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
            }
        }

        Text {
            x: 340 * player.unit
            y: 166 * player.unit
            visible: player.playing.searching === true
            text: "Carregando os episódios…"
            color: Theme.muted
            font.pixelSize: 28 * player.unit
        }

        ListView {
            id: episodes
            x: 340 * player.unit
            y: 146 * player.unit
            width: 720 * player.unit
            height: parent.height - 260 * player.unit
            clip: true
            spacing: 12 * player.unit
            model: player.playing.episodes || []
            currentIndex: player.playing.episode || 0
            highlightMoveDuration: 200

            delegate: Rectangle {
                id: episode

                required property int index
                required property var modelData
                readonly property bool active: index === player.playing.episode && player.playing.zone === "episodios"
                readonly property bool current: index === player.playing.current

                width: episodes.width
                height: 146 * player.unit
                radius: 20 * player.unit
                color: active ? Theme.text : "transparent"

                TvCard {
                    x: 14 * player.unit
                    anchors.verticalCenter: parent.verticalCenter
                    width: 208 * player.unit
                    height: 117 * player.unit
                    unit: player.unit
                    radius: 12 * player.unit
                    named: false
                    wanted: episode.index < (player.playing.episode || 0) + 7
                    item: episode.modelData
                    tint: player.playing.tint || Theme.text
                }

                Column {
                    anchors { left: parent.left; leftMargin: 246 * player.unit; right: parent.right; rightMargin: (episode.current ? 170 : 20) * player.unit; verticalCenter: parent.verticalCenter }
                    spacing: 6 * player.unit

                    Text {
                        width: parent.width
                        text: episode.modelData.title
                        textFormat: Text.PlainText
                        color: episode.active ? Theme.base : Theme.text
                        font { pixelSize: 27 * player.unit; weight: Font.DemiBold }
                        wrapMode: Text.Wrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }

                    Text {
                        text: episode.modelData.detail
                        textFormat: Text.PlainText
                        color: episode.active ? "#555b66" : Theme.muted
                        font.pixelSize: 22 * player.unit
                    }
                }

                Rectangle {
                    anchors { right: parent.right; rightMargin: 14 * player.unit; verticalCenter: parent.verticalCenter }
                    visible: episode.current
                    width: watching.implicitWidth + 36 * player.unit
                    height: 42 * player.unit
                    radius: height / 2
                    color: player.playing.tint || Theme.raised

                    Text {
                        id: watching
                        anchors.centerIn: parent
                        text: "Assistindo"
                        color: "#ffffff"
                        font { pixelSize: 21 * player.unit; weight: Font.DemiBold }
                    }
                }
            }
        }

        Hints {
            x: 50 * player.unit
            anchors { bottom: parent.bottom; bottomMargin: 34 * player.unit }
            items: [[core.labels.confirm, "Assistir"], [core.labels.back, "Fechar a lista"]]
        }
    }

    Rectangle {
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        visible: player.choosing
        width: 680 * player.unit
        color: Theme.base

        Text {
            x: 50 * player.unit
            y: 60 * player.unit
            text: player.labels[player.playing.choice] || ""
            color: Theme.text
            font { pixelSize: 42 * player.unit; weight: Font.Bold }
        }

        ListView {
            id: choices
            x: 50 * player.unit
            y: 146 * player.unit
            width: parent.width - 100 * player.unit
            height: parent.height - 260 * player.unit
            clip: true
            spacing: 10 * player.unit
            model: player.playing.choices || []
            currentIndex: player.playing.cursor || 0
            highlightMoveDuration: 160

            delegate: Rectangle {
                id: option

                required property int index
                required property var modelData
                readonly property bool active: index === player.playing.cursor

                width: choices.width
                height: 84 * player.unit
                radius: 20 * player.unit
                color: active ? Theme.text : "transparent"

                Text {
                    anchors { fill: parent; leftMargin: 28 * player.unit; rightMargin: 84 * player.unit }
                    text: option.modelData.name
                    textFormat: Text.PlainText
                    color: option.active ? Theme.base : option.modelData.chosen ? Theme.text : Theme.muted
                    font { pixelSize: 30 * player.unit; weight: option.modelData.chosen ? Font.Bold : Font.Normal }
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }

                TvIcon {
                    anchors { right: parent.right; rightMargin: 28 * player.unit; verticalCenter: parent.verticalCenter }
                    visible: option.modelData.chosen
                    width: 38 * player.unit
                    height: width
                    name: "check"
                    color: option.active ? Theme.base : player.playing.tint || Theme.text
                }
            }
        }

        Hints {
            x: 50 * player.unit
            anchors { bottom: parent.bottom; bottomMargin: 34 * player.unit }
            items: [[core.labels.confirm, "Escolher"], [core.labels.back, "Fechar a lista"]]
        }
    }

    Rectangle {
        anchors.centerIn: parent
        visible: player.leaving
        width: 1000 * player.unit
        height: 380 * player.unit
        radius: 36 * player.unit
        color: Theme.base

        Column {
            anchors.centerIn: parent
            spacing: 56 * player.unit

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: player.still ? "Deseja sair da imagem?" : player.sound ? "Deseja sair do áudio?" : "Deseja sair do vídeo?"
                color: Theme.text
                font { pixelSize: 46 * player.unit; weight: Font.Bold }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 28 * player.unit

                TvPill {
                    unit: player.unit
                    label: player.still ? "Continuar vendo" : player.sound ? "Continuar ouvindo" : "Continuar assistindo"
                    active: player.playing.leaves !== true
                }

                TvPill {
                    unit: player.unit
                    label: "Sair"
                    active: player.playing.leaves === true
                }
            }
        }
    }
}
