import QtQuick

Item {
    id: introduction

    property bool shown: false
    property int page: 0
    readonly property bool last: page === pages.length - 1
    readonly property var labels: core.labels
    property string guideUse: "abrir"
    readonly property var guideUses: [
        { value: "abrir", title: "Abrir o SofaDeck" },
        { value: "abrir_e_fechar", title: "Abrir e, segurando 3 segundos, fechar" },
        { value: "nao", title: "Não usar" }
    ]
    readonly property var pages: [
        {
            visual: emblem,
            title: "Boas-vindas ao SofaDeck",
            text: "Um launcher para computador feito para ser usado só com o controle, direto do sofá. "
                + "É gratuito e de código aberto."
        },
        {
            visual: programs,
            title: "Tudo em um só lugar",
            text: "O SofaDeck encontra seus jogos, emuladores, lojas e programas e separa tudo em listas."
        },
        {
            visual: homeQuestion,
            asks: "home_page",
            title: "Deseja usar a página Início?",
            text: "Ela reúne em uma tela só os jogos, aplicativos e emuladores usados por último e o que você fixar. "
                + "Dá para mudar depois em Configurações."
        },
        {
            visual: media,
            title: "Vídeos e música",
            text: "Veja os catálogos, os vídeos do computador e suas playlists sem largar o controle."
        },
        {
            visual: buttons,
            title: "Os botões principais",
            text: "Valem sempre que o SofaDeck está na tela."
        },
        {
            visual: padMode,
            title: "Modo controle",
            text: "Nos jogos, os botões vão direto para o jogo. Nos vídeos, eles comandam o player."
        },
        {
            visual: mouseMode,
            title: "Modo mouse e teclado",
            text: "Entra sozinho em programas e páginas que não entendem controle. Nesse modo, use estes botões."
        },
        {
            visual: shortcuts,
            title: "Atalhos prontos para usar",
            text: "Eles já vêm escolhidos. Para trocar ou ver todos os comandos, abra Configurações e escolha a seção Controle."
        },
        ...(core.settings.officialPad ? [{
            visual: guideQuestion,
            asks: "guide_use",
            title: "Deseja usar o botão " + labels.guide + "?",
            text: "Seu controle foi identificado. Este botão abre o SofaDeck mesmo com ele fechado. "
                + core.settings.guideRivals + (core.settings.guideRivals.includes(" e ") ? " deixam" : " deixa") + " de responder a ele."
        }] : []),
        {
            visual: guideButton,
            title: "Volte quando quiser",
            text: "Aperte " + labels.guide + " dentro de qualquer jogo ou programa para voltar ao SofaDeck."
        }
    ]

    opacity: shown ? 1 : 0
    visible: opacity > 0

    Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.InOutQuad } }

    function act(name) {
        switch (name) {
        case "confirm":
        case "right":
        case "r1": advance(name === "confirm"); break
        case "back":
        case "left":
        case "l1": turn(page - 1); break
        case "up":
        case "down":
            choose(name === "up" ? -1 : 1)
            break
        case "start": finish(); break
        }
    }

    function advance(finishing) {
        if (!last)
            turn(page + 1)
        else if (finishing)
            finish()
    }

    function choose(amount) {
        if (pages[page].asks === "home_page")
            core.choose("home_page", amount < 0 ? "sim" : "nao")
        if (pages[page].asks !== "guide_use")
            return
        const position = guideUses.findIndex(use => use.value === guideUse) + amount
        guideUse = guideUses[Math.max(0, Math.min(guideUses.length - 1, position))].value
    }

    function finish() {
        if (core.settings.officialPad)
            core.choose("guide_use", guideUse)
        core.finishIntroduction()
    }

    function turn(position) {
        if (position < 0 || position === page)
            return
        slide.offset = (position > page ? 70 : -70) * Theme.unit
        page = position
        slide.restart()
    }

    Rectangle {
        anchors.fill: parent
        color: "#d90b0d11"

        MouseArea {
            anchors.fill: parent
            onClicked: introduction.advance(false)
        }
    }

    Column {
        id: content

        property real shift: 0

        anchors { centerIn: parent; verticalCenterOffset: -30 * Theme.unit; horizontalCenterOffset: shift }
        width: Math.min(parent.width - 128 * Theme.unit, 1240 * Theme.unit)
        spacing: 32 * Theme.unit

        Item {
            width: parent.width
            height: 340 * Theme.unit

            Loader {
                anchors.centerIn: parent
                sourceComponent: introduction.pages[introduction.page].visual
            }
        }

        Text {
            width: parent.width
            text: introduction.pages[introduction.page].title
            color: Theme.text
            font.pixelSize: 64 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(parent.width, 1040 * Theme.unit)
            height: 130 * Theme.unit
            text: introduction.pages[introduction.page].text
            color: Theme.text
            opacity: 0.86
            font.pixelSize: 33 * Theme.unit
            lineHeight: 1.2
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
        }
    }

    ParallelAnimation {
        id: slide

        property real offset: 0

        NumberAnimation { target: content; property: "shift"; from: slide.offset; to: 0; duration: 380; easing.type: Easing.OutCubic }
        NumberAnimation { target: content; property: "opacity"; from: 0; to: 1; duration: 320 }
    }

    Item {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 64 * Theme.unit }
        height: 76 * Theme.unit

        Hints {
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            items: (introduction.last ? [] : [[introduction.labels.confirm, "Continuar"]])
                .concat(introduction.pages[introduction.page].asks ? [["▲  ▼", "Escolher"]] : [])
                .concat(introduction.page > 0 ? [[introduction.labels.back, "Voltar"]] : [])
        }

        Row {
            anchors.centerIn: parent
            spacing: 14 * Theme.unit

            Repeater {
                model: introduction.pages.length

                Rectangle {
                    required property int index
                    readonly property bool current: index === introduction.page

                    width: (current ? 44 : 14) * Theme.unit
                    height: 14 * Theme.unit
                    radius: height / 2
                    color: Theme.text
                    opacity: current ? 1 : 0.32

                    Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                    Behavior on opacity { NumberAnimation { duration: 260 } }
                }
            }
        }

        Pill {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            strong: true
            key: introduction.last ? introduction.labels.confirm : introduction.labels.start
            label: introduction.last ? "Começar" : "Pular"
            onClicked: introduction.finish()
        }
    }

    component Card: Column {
        id: card

        property alias icon: tile.icon
        property alias tint: tile.tint
        property string label: ""

        width: 208 * Theme.unit
        spacing: 20 * Theme.unit

        Tile {
            id: tile
            width: parent.width
            height: width
        }

        Text {
            width: parent.width
            text: card.label
            color: Theme.text
            font.pixelSize: 26 * Theme.unit
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
        }
    }

    component Command: Row {
        id: command

        property string key: ""
        property string label: ""

        width: 590 * Theme.unit
        spacing: 22 * Theme.unit

        Item {
            id: cap
            width: Math.max(150 * Theme.unit, symbol.implicitWidth)
            height: 64 * Theme.unit

            KeyCap {
                id: symbol
                anchors.centerIn: parent
                text: command.key
                size: 64 * Theme.unit
                plainSize: 64 * Theme.unit
                letters: 28 * Theme.unit
            }
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            width: command.width - cap.width - command.spacing
            text: command.label
            color: Theme.text
            font.pixelSize: 29 * Theme.unit
            elide: Text.ElideRight
        }
    }

    Component {
        id: emblem

        Image {
            width: 300 * Theme.unit
            height: width
            sourceSize: Qt.size(width, height)
            source: "../sofadeck.svg"
        }
    }

    Component {
        id: programs

        Row {
            spacing: 36 * Theme.unit

            Repeater {
                model: core.introducedGroups

                Card {
                    required property var modelData

                    icon: modelData.icon
                    tint: modelData.tint
                    label: modelData.name
                }
            }
        }
    }

    component Answer: Rectangle {
        id: answer

        property string title: ""
        property bool chosen: false
        signal clicked()

        width: 760 * Theme.unit
        height: 100 * Theme.unit
        radius: 26 * Theme.unit
        color: chosen ? Theme.text : Theme.surface

        Text {
            anchors.centerIn: parent
            text: answer.title
            color: answer.chosen ? Theme.base : Theme.text
            font { pixelSize: 32 * Theme.unit; weight: answer.chosen ? Font.DemiBold : Font.Normal }
        }

        MouseArea {
            anchors.fill: parent
            onClicked: answer.clicked()
        }
    }

    Component {
        id: homeQuestion

        Column {
            spacing: 20 * Theme.unit

            Repeater {
                model: [{ value: "sim", title: "Sim, mostrar a página Início" }, { value: "nao", title: "Não, começar pelas listas" }]

                Answer {
                    required property var modelData

                    title: modelData.title
                    chosen: core.settings.home_page === modelData.value
                    onClicked: core.choose("home_page", modelData.value)
                }
            }
        }
    }

    Component {
        id: guideQuestion

        Row {
            spacing: 60 * Theme.unit

            KeyCap {
                anchors.verticalCenter: parent.verticalCenter
                text: introduction.labels.guide
                size: 220 * Theme.unit
            }

            Column {
                spacing: 20 * Theme.unit

                Repeater {
                    model: introduction.guideUses

                    Answer {
                        required property var modelData

                        title: modelData.title
                        chosen: introduction.guideUse === modelData.value
                        onClicked: introduction.guideUse = modelData.value
                    }
                }
            }
        }
    }

    Component {
        id: media

        Row {
            spacing: 36 * Theme.unit

            Repeater {
                model: core.introducedApps

                Card {
                    required property var modelData

                    icon: modelData.icon
                    label: modelData.name
                }
            }
        }
    }

    Component {
        id: buttons

        Grid {
            columns: 2
            columnSpacing: 48 * Theme.unit
            rowSpacing: 26 * Theme.unit

            Command { key: introduction.labels.l1 + "  " + introduction.labels.r1; label: "Trocar de seção" }
            Command { key: introduction.labels.confirm; label: "Abrir" }
            Command { key: introduction.labels.north; label: "Opções" }
            Command { key: introduction.labels.back; label: "Voltar" }
            Command { key: introduction.labels.west; label: "Buscar" }
            Command { key: introduction.labels.select; label: "Controlar a música" }
        }
    }

    Component {
        id: padMode

        Grid {
            columns: 2
            columnSpacing: 48 * Theme.unit
            rowSpacing: 26 * Theme.unit

            Command { key: introduction.labels.guide; label: "Mostrar o SofaDeck" }
            Command { key: "Outros botões"; label: "O que o jogo definir" }
            Command { key: introduction.labels.confirm; label: "Pausar o vídeo" }
            Command { key: "◀  ▶"; label: "Escolher no player" }
            Command { key: introduction.labels.back; label: "Sair do vídeo" }
            Command { key: introduction.labels.north; label: "Legendas" }
        }
    }

    Component {
        id: mouseMode

        Grid {
            columns: 2
            columnSpacing: 48 * Theme.unit
            rowSpacing: 26 * Theme.unit

            Command { key: "Analógico esquerdo"; label: "Mover o mouse" }
            Command { key: "Analógico direito"; label: "Rolar a página" }
            Command { key: introduction.labels.confirm; label: "Clicar" }
            Command { key: introduction.labels.north; label: "Abrir o teclado" }
            Command { key: introduction.labels.west; label: "Apagar" }
            Command { key: introduction.labels.r1; label: "Enter" }
        }
    }

    Component {
        id: shortcuts

        Column {
            spacing: 26 * Theme.unit

            Command { width: 1000 * Theme.unit; key: core.settings.modeShortcut; label: "Trocar entre controle e mouse" }
            Command { width: 1000 * Theme.unit; visible: key !== ""; key: core.settings.closeShortcut; label: "Segure 1 segundo para forçar o fechamento" }
            Command { width: 1000 * Theme.unit; key: introduction.labels.select + " + " + introduction.labels.west; label: "Tela cheia nos sites" }
            Command { width: 1000 * Theme.unit; visible: key !== ""; key: core.settings.shortcut; label: "Abrir o SofaDeck de qualquer tela" }
        }
    }

    Component {
        id: guideButton

        KeyCap {
            text: introduction.labels.guide
            size: 260 * Theme.unit
        }
    }
}
