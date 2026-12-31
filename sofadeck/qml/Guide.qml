import QtQuick

Item {
    id: guide

    readonly property var labels: core.labels
    readonly property string modeButtons: core.settings.modeShortcut
    readonly property string closeButtons: core.settings.closeShortcut
    readonly property var closeLine: closeButtons ? [[closeButtons, "Segurar por 1 segundo: fechar o programa aberto"]] : []
    readonly property var pages: [
        {
            name: "Modo controle",
            text: "O controle funciona como controle: os botões vão direto para o jogo ou programa. "
                + "Entra sozinho nos jogos e nos programas com tela própria para controle.",
            groups: [
                { name: "Em qualquer jogo ou programa", lines: [
                    [labels.guide, "Mostrar ou esconder o SofaDeck"], [modeButtons, "Mudar para o modo mouse e teclado"]
                ].concat(closeLine).concat([["Outros botões", "Fazem o que o jogo ou programa definir"]]) },
                { name: "Nos vídeos do YouTube, da Netflix e do VLC", lines: [
                    [labels.confirm, "Pausar ou continuar"], ["◀  ▶", "Voltar ou avançar"], ["▲  ▼", "Volume"],
                    [labels.l1 + "  " + labels.r1, "10 segundos (YouTube) ou trocar de vídeo (VLC)"],
                    [labels.north, "Legendas (YouTube e VLC)"], [labels.west, "Pular abertura (Netflix)"],
                    [labels.back, "Voltar ao catálogo ou à lista"]
                ] }
            ]
        },
        {
            name: "Modo mouse e teclado",
            text: "O controle faz o papel do mouse e do teclado, para programas e páginas que não entendem controle. "
                + "Entra sozinho nesses programas.",
            groups: [
                { name: "Mouse", lines: [
                    ["Analógico esquerdo", "Mover o mouse"], ["Analógico direito", "Rolar a página"],
                    [labels.confirm, "Clicar"], [labels.back, "Clicar com o botão direito"],
                    [labels.guide, "Mostrar ou esconder o SofaDeck"], [modeButtons, "Mudar para o modo controle"]
                ].concat(closeLine) },
                { name: "Teclado", lines: [
                    [labels.north, "Abrir o teclado na tela"], [labels.west, "Apagar"], [labels.l1, "Esc"], [labels.r1, "Enter"],
                    ["◀  ▶  ▲  ▼", "Setas do teclado"]
                ] }
            ]
        },
        {
            name: "Menu do SofaDeck",
            text: "Valem quando o SofaDeck está na tela, em qualquer um dos dois modos.",
            groups: [
                { name: "No menu", lines: [
                    [labels.l1 + "  " + labels.r1, "Trocar de seção"], [labels.confirm, "Abrir"], [labels.north, "Opções"],
                    [labels.west, "Buscar"], [labels.back, "Voltar"], [labels.select, "Controlar a música do Spotify"]
                ] },
                { name: "Na tela do Spotify", lines: [
                    [labels.confirm, "Ver músicas ou tocar"], [labels.west, "Pausar ou continuar"],
                    [labels.l1 + "  " + labels.r1, "Música anterior ou próxima"], ["◀  ▶", "Ir das playlists para as músicas"]
                ] }
            ]
        }
    ]
    property int page: 0

    visible: false

    function open(position) {
        page = position
        visible = true
    }

    function act(name) {
        switch (name) {
        case "left":
        case "l1": page = (page + pages.length - 1) % pages.length; break
        case "right":
        case "r1": page = (page + 1) % pages.length; break
        case "back":
        case "confirm": visible = false; break
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: Theme.base

        MouseArea {
            anchors.fill: parent
            onClicked: guide.visible = false
        }
    }

    Tabs {
        id: heading
        anchors { top: parent.top; horizontalCenter: parent.horizontalCenter }
        width: Math.min(natural, parent.width)
        spacing: 88 * Theme.unit
        model: guide.pages.map(page => page.name)
        selected: guide.page
        onChosen: position => { guide.page = position }
    }

    Text {
        id: explanation
        anchors { top: heading.bottom; topMargin: 24 * Theme.unit; horizontalCenter: parent.horizontalCenter }
        width: Math.min(parent.width, 1240 * Theme.unit)
        text: guide.pages[guide.page].text
        color: Theme.text
        font.pixelSize: 28 * Theme.unit
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
    }

    Row {
        anchors { top: explanation.bottom; topMargin: 32 * Theme.unit; horizontalCenter: parent.horizontalCenter }
        spacing: 64 * Theme.unit

        Repeater {
            model: guide.pages[guide.page].groups

            Column {
                id: group

                required property var modelData

                width: Math.min(620 * Theme.unit, (guide.width - 64 * Theme.unit) / 2)
                spacing: 12 * Theme.unit

                Text {
                    text: group.modelData.name
                    color: Theme.text
                    font.pixelSize: 30 * Theme.unit
                    font.weight: Font.DemiBold
                    bottomPadding: 8 * Theme.unit
                }

                Repeater {
                    model: group.modelData.lines

                    Column {
                        required property var modelData

                        width: group.width

                        KeyCap {
                            text: parent.modelData[0]
                            size: 42 * Theme.unit
                            letters: 25 * Theme.unit
                            plainSize: 34 * Theme.unit
                            bare: true
                        }

                        Text {
                            width: parent.width
                            text: parent.modelData[1]
                            color: Theme.muted
                            font.pixelSize: 23 * Theme.unit
                            elide: Text.ElideRight
                        }
                    }
                }
            }
        }
    }

    Hints {
        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
        items: [[guide.labels.l1 + "  " + guide.labels.r1, "Trocar de aba"], [guide.labels.back, "Voltar"]]
    }
}
