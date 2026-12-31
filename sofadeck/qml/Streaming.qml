import QtQuick

Item {
    id: page

    readonly property var content: streaming.view
    readonly property var rows: content.rows
    readonly property bool ready: content.state === "pronto"
    readonly property var line: ready && list.currentItem ? list.currentItem : null
    readonly property var selected: line ? line.selected : null
    property string shownKey: ""

    function act(name) {
        if (choice.visible) {
            choice.act(name)
            return
        }
        switch (name) {
        case "up": list.decrementCurrentIndex(); break
        case "down": list.incrementCurrentIndex(); break
        case "left": if (line) line.step(-1); break
        case "right": if (line) line.step(1); break
        case "l1": changeSection(-1); break
        case "r1": changeSection(1); break
        case "west": core.searchService(); break
        case "north": showOptions(); break
        case "confirm": confirm(); break
        case "back":
            if (!streaming.back())
                core.leaveService()
            break
        }
    }

    function confirm() {
        if (content.state === "entrar")
            streaming.signIn()
        else if (content.state === "erro")
            streaming.reload()
        else if (line)
            streaming.activate(list.currentIndex, line.position)
    }

    function changeSection(step) {
        const count = content.sections.length
        streaming.show((content.section + step + count) % count)
    }

    function showOptions() {
        choice.open(content.service, "", [
            { title: content.local ? "Atualizar a lista" : "Atualizar o catálogo", run: () => streaming.reload() }
        ].concat(content.account
            ? [{ title: "Entrar ou trocar de conta", url: "Abre a página oficial de " + content.service, run: () => streaming.signIn() }] : []).concat([
            { title: "Sair de " + content.service, run: () => core.leaveService() }
        ]).concat(content.ownBlocker
            ? [{ title: "Instalar o bloqueador de anúncios", url: "Abre a página oficial do uBlock Origin Lite", run: () => streaming.installBlocker() }] : []))
    }

    onRowsChanged: {
        const key = [content.service, content.section, content.title, content.state].join("|")
        if (key !== shownKey) {
            shownKey = key
            list.positions = ({})
            list.currentIndex = 0
            list.positionViewAtBeginning()
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: Theme.base
    }

    Backdrop {
        anchors { fill: parent; margins: -64 * Theme.unit }
        item: ({ icon: page.content.icon, hero: page.selected && page.selected.hero ? page.selected.hero : "" })
    }

    Item {
        id: header
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 56 * Theme.unit

        Image {
            id: logo
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            width: 52 * Theme.unit
            height: width
            sourceSize: Qt.size(width, height)
            source: page.content.icon ? "image://icone/" + encodeURIComponent(page.content.icon) : ""
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            height: parent.height
            spacing: 28 * Theme.unit
            visible: page.content.title === ""

            KeyCap {
                id: previous
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.l1
                ink: Theme.muted
                letters: 22 * Theme.unit
                bare: true
            }

            Tabs {
                width: Math.min(natural, header.width - 2 * (logo.width + previous.width + 60 * Theme.unit))
                model: page.content.sections
                selected: page.content.section
                onChosen: position => streaming.show(position)
            }

            KeyCap {
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.r1
                ink: Theme.muted
                letters: 22 * Theme.unit
                bare: true
            }
        }

        Text {
            anchors.centerIn: parent
            width: parent.width - 4 * logo.width
            visible: page.content.title !== ""
            text: page.content.title
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 30 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
    }

    ListView {
        id: list

        property var positions: ({})

        anchors { left: parent.left; right: parent.right; top: header.bottom; bottom: caption.top }
        anchors { leftMargin: -64 * Theme.unit; rightMargin: -64 * Theme.unit; topMargin: 28 * Theme.unit; bottomMargin: 20 * Theme.unit }
        visible: page.ready
        clip: true
        spacing: 18 * Theme.unit
        cacheBuffer: 600 * Theme.unit
        highlightMoveDuration: 220
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: 0
        preferredHighlightEnd: Math.min(height, 480 * Theme.unit)
        model: page.rows.length
        onCurrentIndexChanged: if (count && currentIndex >= count - 2) streaming.more()

        delegate: StreamingRow {
            required property int index

            width: list.width
            row: page.rows[index] || ({ title: "", items: [] })
            current: ListView.isCurrentItem
            initial: list.positions[index] || 0
            onMoved: position => { list.positions[index] = position }
            onOpened: position => {
                list.currentIndex = index
                streaming.activate(index, position)
            }
        }
    }

    Column {
        id: caption
        anchors { horizontalCenter: parent.horizontalCenter; bottom: actions.top; bottomMargin: 26 * Theme.unit }
        width: parent.width * 0.8
        height: 92 * Theme.unit
        visible: page.ready
        spacing: 8 * Theme.unit

        Text {
            width: parent.width
            text: page.selected ? page.selected.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 38 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            text: page.selected ? page.selected.detail : ""
            textFormat: Text.PlainText
            color: Theme.muted
            font.pixelSize: 25 * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
    }

    Column {
        anchors.centerIn: parent
        width: parent.width * 0.7
        visible: !page.ready
        spacing: 32 * Theme.unit

        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 150 * Theme.unit
            height: width
            sourceSize: Qt.size(width, height)
            source: logo.source
        }

        Text {
            width: parent.width
            text: page.content.state === "carregando" ? (page.content.local ? "Procurando vídeos" : "Carregando o catálogo") : page.content.message
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 34 * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
    }

    Row {
        id: actions
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        spacing: 20 * Theme.unit

        Pill {
            visible: page.ready || page.content.state === "entrar" || page.content.state === "erro"
            key: core.labels.confirm
            label: page.content.state === "entrar" ? "Entrar na conta" : page.content.state === "erro" ? "Tentar de novo"
                : page.selected && page.selected.folder ? "Abrir a pasta" : page.selected && page.selected.profile ? "Escolher" : page.selected && page.selected.episodes && page.selected.episodes.length ? "Ver episódios"
                : page.selected && page.selected.series ? "Abrir a página" : "Assistir"
            strong: true
            onClicked: page.confirm()
        }

        Pill {
            key: core.labels.north
            label: "Opções"
            onClicked: page.showOptions()
        }

        Pill {
            key: core.labels.west
            label: "Buscar"
            onClicked: core.searchService()
        }

        Pill {
            key: core.labels.back
            label: "Voltar"
            onClicked: page.act("back")
        }
    }

    Choice {
        id: choice
        anchors.fill: parent
    }
}
