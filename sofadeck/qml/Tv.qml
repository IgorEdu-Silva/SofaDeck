import QtQuick
import QtQuick.Effects

Item {
    id: page

    readonly property var content: streaming.view
    readonly property var rows: content.rows
    readonly property var details: content.details || null
    readonly property var episodes: details ? details.episodes : []
    readonly property bool ready: content.state === "pronto"
    readonly property string screen: details ? "titulo" : content.searching ? "busca" : ready && content.people ? "perfis" : "catalogo"
    readonly property var found: screen === "busca" ? rows.reduce((all, line) => all.concat(line.items), []) : []
    readonly property string key: [content.service, screen, content.section, screen === "titulo" ? details.id : content.title].join("|")
    readonly property real unit: Math.min(width / 1920, height / 1080)
    readonly property color tint: content.tint || Theme.text
    readonly property var letters: "abcdefghijklmnopqrstuvwxyz0123456789".split("")
    readonly property var selected: screen === "catalogo" && ready && row > 0 && rows[row - 1] ? rows[row - 1].items[column] || null : null
    readonly property int seen: 6
    property int row: 1
    property int column: 0
    property var columns: ({})
    property var memory: ({})
    property string shownKey: ""
    property string typed: ""
    property bool inResults: false

    anchors { fill: parent; margins: -64 * Theme.unit }

    function clamp(value, last) {
        return Math.max(0, Math.min(last, value))
    }

    function columnOf(line) {
        return columns[line] || 0
    }

    function place(line, position) {
        const kept = Object.assign({}, columns)
        kept[line] = position
        columns = kept
        row = line
        column = position
        memory[key] = { row: row, columns: columns, inResults: inResults }
    }

    onKeyChanged: {
        const fromTop = screen === "catalogo" && shownKey.split("|")[1] === "catalogo" && row === 0
        const kept = memory[key]
        shownKey = key
        inResults = Boolean(kept && kept.inResults)
        columns = kept ? kept.columns : ({})
        row = fromTop ? 0 : kept ? kept.row : screen === "catalogo" ? 1 : 0
        column = fromTop ? content.section + 1 : columnOf(row)
    }

    onRowsChanged: {
        if (screen !== "catalogo" || !ready || row === 0)
            return
        row = Math.max(1, Math.min(rows.length, row))
        column = clamp(columnOf(row), rows[row - 1].items.length - 1)
    }

    onEpisodesChanged: if (screen === "titulo" && row === 2) column = clamp(column, Math.max(0, episodes.length - 1))

    function act(name) {
        if (content.busy)
            return
        if (choice.visible) {
            choice.act(name)
            return
        }
        if (name === "back")
            back()
        else if (name === "north")
            showOptions()
        else if (name === "west" && screen !== "busca")
            openSearch()
        else if (screen === "perfis")
            actPeople(name)
        else if (screen === "busca")
            actSearch(name)
        else if (screen === "titulo")
            actTitle(name)
        else
            actCatalogue(name)
    }

    function back() {
        if (screen === "busca" && inResults)
            inResults = false
        else if (!streaming.back())
            core.leaveService()
    }

    function openSearch() {
        typed = ""
        memory[[content.service, "busca", content.section, "Buscar"].join("|")] = undefined
        streaming.openSearch()
    }

    function actPeople(name) {
        const people = rows[0].items
        if (name === "left" || name === "right")
            place(0, clamp(column + (name === "right" ? 1 : -1), people.length - 1))
        else if (name === "confirm")
            streaming.activate(0, column)
    }

    function actCatalogue(name) {
        if (name === "l1" || name === "r1") {
            const count = content.sections.length
            streaming.show((content.section + (name === "r1" ? 1 : -1) + count) % count)
        } else if (name === "confirm") {
            if (row === 0)
                column ? streaming.show(column - 1) : openSearch()
            else if (content.state === "entrar")
                streaming.signIn()
            else if (content.state === "erro" || content.state === "vazio")
                streaming.reload()
            else if (selected)
                streaming.activate(row - 1, column)
        } else if (name === "left" || name === "right") {
            const last = row === 0 ? content.sections.length : ready ? rows[row - 1].items.length - 1 : 0
            place(row, clamp(column + (name === "right" ? 1 : -1), last))
        } else if (name === "up") {
            if (row === 1)
                place(0, content.section + 1)
            else if (row > 1)
                place(row - 1, clamp(columnOf(row - 1), rows[row - 2].items.length - 1))
        } else if (name === "down") {
            if (row === 0)
                place(1, columnOf(1))
            else if (ready && row < rows.length)
                place(row + 1, clamp(columnOf(row + 1), rows[row].items.length - 1))
            if (ready && row >= rows.length - 1)
                streaming.more()
        }
    }

    function actTitle(name) {
        const seasons = details.seasons.length
        if (name === "confirm") {
            if (row === 1)
                streaming.chooseSeason(column)
            else
                streaming.playEpisode(row === 2 ? column : -1)
        } else if (name === "left" || name === "right") {
            const last = row === 1 ? seasons - 1 : row === 2 ? episodes.length - 1 : 0
            place(row, clamp(column + (name === "right" ? 1 : -1), Math.max(0, last)))
        } else if (name === "down") {
            if (row === 0 && seasons)
                place(1, details.season)
            else if (row === 1 && episodes.length)
                place(2, clamp(columnOf(2), episodes.length - 1))
        } else if (name === "up" && row > 0) {
            place(row - 1, row === 2 ? details.season : 0)
        }
    }

    function actSearch(name) {
        if (inResults) {
            if (name === "confirm") {
                let position = column
                const line = rows.findIndex(each => {
                    if (position < each.items.length)
                        return true
                    position -= each.items.length
                    return false
                })
                streaming.activate(line, position)
            } else if (name === "left" && column % 3 === 0) {
                inResults = false
                place(0, 5)
            } else {
                const step = { left: -1, right: 1, up: -3, down: 3 }[name] || 0
                if (column + step >= 0 && column + step < found.length)
                    place(100, column + step)
            }
            return
        }
        if (name === "confirm")
            type()
        else if (name === "left")
            place(row, Math.max(0, column - 1))
        else if (name === "right" && column === (row === 6 ? 1 : 5)) {
            if (found.length) {
                inResults = true
                place(100, 0)
            }
        } else if (name === "right")
            place(row, column + 1)
        else if (name === "up" && row > 0)
            place(row - 1, row === 6 ? column * 3 : column)
        else if (name === "down" && row < 6)
            place(row + 1, row === 5 ? Math.floor(column / 3) : column)
    }

    function type() {
        typed = row < 6 ? typed + letters[row * 6 + column] : column ? typed.slice(0, -1) : typed + " "
        waiting.restart()
    }

    function showOptions() {
        choice.open(content.service, "", [
            { title: "Atualizar o catálogo", run: () => streaming.reload() }
        ].concat(content.profiles
            ? [{ title: "Trocar de perfil", url: "Volta para “Quem está assistindo?”", run: () => streaming.changeProfile() }] : []).concat(content.account
            ? [{ title: "Entrar ou trocar de conta", url: "Abre a página oficial de " + content.service, run: () => streaming.signIn() }] : []).concat([
            { title: "Sair de " + content.service, run: () => core.leaveService() }
        ]))
    }

    Timer {
        id: waiting
        interval: 700
        onTriggered: if (page.screen === "busca") streaming.find(page.typed)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.base
    }

    Item {
        id: backdrop

        readonly property string picture: page.details ? page.details.picture : page.selected ? page.selected.hero || page.selected.picture : ""

        anchors { right: parent.right; top: parent.top }
        width: 1340 * page.unit
        height: 760 * page.unit
        visible: page.screen === "titulo" || page.screen === "catalogo"

        Image {
            anchors.fill: parent
            asynchronous: true
            source: backdrop.picture
            fillMode: Image.PreserveAspectCrop
            opacity: status === Image.Ready ? 1 : 0

            Behavior on opacity { NumberAnimation { duration: 260 } }
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.base }
                GradientStop { position: 0.27; color: "#eb0f1217" }
                GradientStop { position: 0.6; color: "#000f1217" }
            }
        }

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#f20f1217" }
                GradientStop { position: 0.14; color: "#e00f1217" }
                GradientStop { position: 0.26; color: "#000f1217" }
                GradientStop { position: 0.5; color: "#000f1217" }
                GradientStop { position: 1; color: Theme.base }
            }
        }
    }

    Row {
        id: top

        x: 80 * page.unit
        y: 40 * page.unit
        height: 64 * page.unit
        spacing: 20 * page.unit
        visible: page.screen !== "perfis"

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 8 * page.unit
            height: 38 * page.unit
            color: page.tint
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            rightPadding: 20 * page.unit
            text: page.content.service
            color: Theme.text
            font { pixelSize: 28 * page.unit; weight: Font.Bold }
        }

        TvPill {
            anchors.verticalCenter: parent.verticalCenter
            visible: page.screen !== "titulo"
            unit: page.unit
            tab: true
            icon: "search"
            label: page.screen === "busca" ? "Buscar" : ""
            chosen: page.screen === "busca"
            active: page.screen === "catalogo" && page.row === 0 && page.column === 0
        }

        Repeater {
            model: page.screen === "catalogo" ? page.content.sections : []

            TvPill {
                required property int index
                required property string modelData

                anchors.verticalCenter: parent.verticalCenter
                unit: page.unit
                tab: true
                label: modelData
                chosen: index === page.content.section
                active: page.row === 0 && page.column === index + 1
            }
        }
    }

    Item {
        id: avatar
        anchors { right: parent.right; rightMargin: 80 * page.unit }
        y: 42 * page.unit
        width: 60 * page.unit
        height: width
        visible: page.screen === "catalogo" && page.content.avatar !== ""

        TvCard {
            anchors.fill: parent
            unit: page.unit
            radius: width / 2
            named: false
            item: ({ picture: page.content.avatar })
        }
    }

    Column {
        id: summary

        readonly property real room: 330 * page.unit

        x: 80 * page.unit
        y: 170 * page.unit
        width: 860 * page.unit
        spacing: 18 * page.unit
        visible: page.screen === "titulo" || page.selected !== null

        Text {
            id: heading
            width: parent.width
            text: page.details ? page.details.name : page.selected ? page.selected.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: (text.length > 24 ? 52 : 68) * page.unit; weight: Font.Bold }
            lineHeight: 1.05
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Text {
            id: about
            width: parent.width
            visible: text !== ""
            text: page.details ? page.details.detail : page.selected ? page.selected.detail : ""
            textFormat: Text.PlainText
            color: Theme.muted
            font.pixelSize: 27 * page.unit
            elide: Text.ElideRight
        }

        Text {
            readonly property real space: summary.room - heading.height - (about.visible ? about.height + summary.spacing : 0) - summary.spacing

            width: 800 * page.unit
            visible: text !== ""
            text: page.details ? page.details.text : page.selected ? page.selected.text || "" : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 30 * page.unit
            lineHeight: 1.2
            wrapMode: Text.Wrap
            maximumLineCount: Math.max(1, Math.min(3, Math.floor(space / (synopsis.lineSpacing * lineHeight))))
            elide: Text.ElideRight
        }
    }

    FontMetrics {
        id: synopsis
        font.pixelSize: 30 * page.unit
    }

    ListView {
        id: list

        anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 516 * page.unit; bottom: parent.bottom; bottomMargin: 106 * page.unit }
        visible: page.screen === "catalogo" && page.ready
        clip: true
        interactive: false
        cacheBuffer: 1400 * page.unit
        model: page.screen === "catalogo" ? page.rows.length : 0
        currentIndex: Math.max(0, page.row - 1)
        highlightMoveDuration: 240
        highlightRangeMode: ListView.StrictlyEnforceRange
        preferredHighlightBegin: 0
        preferredHighlightEnd: 384 * page.unit

        delegate: Item {
            id: line

            required property int index
            readonly property var row: page.rows[index] || ({ title: "", items: [] })

            width: list.width
            height: 384 * page.unit

            Text {
                x: 80 * page.unit
                text: line.row.title
                textFormat: Text.PlainText
                color: Theme.text
                font { pixelSize: 30 * page.unit; weight: Font.Bold }
            }

            ListView {
                y: 62 * page.unit
                width: parent.width
                height: 310 * page.unit
                orientation: ListView.Horizontal
                interactive: false
                spacing: 28 * page.unit
                leftMargin: 80 * page.unit
                rightMargin: 80 * page.unit
                cacheBuffer: 3400 * page.unit
                model: line.row.items
                currentIndex: page.columns[line.index + 1] || 0
                highlightMoveDuration: 240
                highlightRangeMode: ListView.ApplyRange
                preferredHighlightBegin: 80 * page.unit
                preferredHighlightEnd: width - 420 * page.unit

                delegate: TvCard {
                    required property int index
                    required property var modelData

                    y: 18 * page.unit
                    width: 400 * page.unit
                    height: 225 * page.unit
                    unit: page.unit
                    item: modelData
                    tint: page.tint
                    wanted: line.index <= Math.max(1, page.row) && index < page.columnOf(line.index + 1) + page.seen
                    active: page.row === line.index + 1 && page.column === index
                }
            }
        }
    }

    Column {
        anchors.centerIn: parent
        width: parent.width * 0.7
        visible: page.screen === "catalogo" && !page.ready
        spacing: 36 * page.unit

        Text {
            width: parent.width
            text: page.content.state === "carregando" ? page.content.message || "Carregando o catálogo…" : page.content.message
            textFormat: Text.PlainText
            color: page.content.state === "carregando" ? Theme.muted : Theme.text
            font.pixelSize: 34 * page.unit
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }

        TvPill {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: page.content.state !== "carregando"
            unit: page.unit
            label: page.content.state === "entrar" ? (page.content.checking ? "Abrir a página oficial" : "Fazer login") : "Tentar de novo"
            active: page.row > 0
        }
    }

    Column {
        anchors.centerIn: parent
        visible: page.screen === "perfis"
        spacing: 64 * page.unit

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Quem está assistindo?"
            color: Theme.text
            font { pixelSize: 60 * page.unit; weight: Font.Bold }
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 48 * page.unit

            Repeater {
                model: page.screen === "perfis" ? page.rows[0].items : []

                Column {
                    id: person

                    required property int index
                    required property var modelData

                    spacing: 30 * page.unit

                    TvCard {
                        width: 220 * page.unit
                        height: width
                        unit: page.unit
                        radius: width / 2
                        named: false
                        item: ({ picture: person.modelData.picture })
                        active: page.column === person.index
                    }

                    Text {
                        width: 220 * page.unit
                        text: person.modelData.title
                        textFormat: Text.PlainText
                        color: page.column === person.index ? Theme.text : Theme.muted
                        font.pixelSize: 32 * page.unit
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }

    TvPill {
        x: 80 * page.unit
        y: 545 * page.unit
        visible: page.screen === "titulo"
        unit: page.unit
        label: page.details && page.details.progress > 0 ? "Continuar" : "Assistir"
        active: page.row === 0
    }

    ListView {
        x: 0
        y: 636 * page.unit
        width: parent.width
        height: 60 * page.unit
        visible: page.screen === "titulo"
        orientation: ListView.Horizontal
        interactive: false
        spacing: 14 * page.unit
        leftMargin: 80 * page.unit
        rightMargin: 80 * page.unit
        model: page.details ? page.details.seasons : []
        currentIndex: page.row === 1 ? page.column : page.details ? page.details.season : 0
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: 80 * page.unit
        preferredHighlightEnd: width - 320 * page.unit

        delegate: TvPill {
            required property int index
            required property string modelData

            unit: page.unit
            tab: true
            label: modelData
            chosen: page.details !== null && index === page.details.season
            active: page.row === 1 && page.column === index
        }
    }

    ListView {
        y: 706 * page.unit
        width: parent.width
        height: 300 * page.unit
        visible: page.screen === "titulo"
        orientation: ListView.Horizontal
        interactive: false
        spacing: 28 * page.unit
        leftMargin: 80 * page.unit
        rightMargin: 80 * page.unit
        model: page.episodes
        currentIndex: page.columns[2] || 0
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: 80 * page.unit
        preferredHighlightEnd: width - 420 * page.unit

        delegate: Item {
            id: episode

            required property int index
            required property var modelData

            width: 330 * page.unit
            height: 290 * page.unit

            TvCard {
                y: 14 * page.unit
                width: parent.width
                height: 186 * page.unit
                unit: page.unit
                named: false
                item: episode.modelData
                tint: page.tint
                wanted: episode.index < page.columnOf(2) + page.seen
                active: page.row === 2 && page.column === episode.index
            }

            Text {
                y: 216 * page.unit
                width: parent.width
                text: episode.modelData.title
                textFormat: Text.PlainText
                color: Theme.text
                font { pixelSize: 24 * page.unit; weight: Font.DemiBold }
                elide: Text.ElideRight
            }

            Text {
                y: 250 * page.unit
                text: episode.modelData.detail
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 21 * page.unit
            }
        }
    }

    Text {
        x: 80 * page.unit
        y: 760 * page.unit
        visible: page.screen === "titulo" && page.details.loading
        text: page.details && page.details.seasons.length ? "Carregando os episódios…" : "Carregando as informações…"
        color: Theme.muted
        font.pixelSize: 30 * page.unit
    }

    Item {
        anchors.fill: parent
        visible: page.screen === "busca"

        Rectangle {
            x: 80 * page.unit
            y: 170 * page.unit
            width: 564 * page.unit
            height: 92 * page.unit
            radius: 24 * page.unit
            color: Theme.surface

            TvIcon {
                x: 28 * page.unit
                anchors.verticalCenter: parent.verticalCenter
                width: 40 * page.unit
                height: width
                name: "search"
            }

            Text {
                anchors { left: parent.left; leftMargin: 88 * page.unit; right: parent.right; rightMargin: 28 * page.unit; verticalCenter: parent.verticalCenter }
                text: page.typed || "Digite um nome"
                textFormat: Text.PlainText
                color: page.typed ? Theme.text : Theme.muted
                font.pixelSize: 36 * page.unit
                elide: Text.ElideLeft
            }
        }

        Repeater {
            model: page.letters.concat(["Espaço", "Apagar"])

            Rectangle {
                required property int index
                required property string modelData
                readonly property bool wide: index >= 36
                readonly property int line: wide ? 6 : Math.floor(index / 6)
                readonly property int place: wide ? index - 36 : index % 6
                readonly property bool active: !page.inResults && page.row === line && page.column === place

                x: (80 + place * (wide ? 288 : 96)) * page.unit
                y: (300 + line * 88) * page.unit
                width: (wide ? 276 : 84) * page.unit
                height: 76 * page.unit
                radius: 16 * page.unit
                color: active ? Theme.text : Theme.surface

                Text {
                    anchors.centerIn: parent
                    text: parent.modelData
                    color: parent.active ? Theme.base : Theme.text
                    font.pixelSize: (parent.wide ? 26 : 32) * page.unit
                }
            }
        }

        Text {
            x: 740 * page.unit
            y: 170 * page.unit
            text: page.content.message || (page.found.length ? "Resultados" : "")
            textFormat: Text.PlainText
            color: page.found.length ? Theme.text : Theme.muted
            font { pixelSize: 30 * page.unit; weight: Font.Bold }
        }

        GridView {
            x: 726 * page.unit
            y: 220 * page.unit
            width: 1090 * page.unit
            height: parent.height - 310 * page.unit
            clip: true
            interactive: false
            cellWidth: 358 * page.unit
            cellHeight: 256 * page.unit
            model: page.found
            currentIndex: page.inResults ? page.column : 0
            highlightRangeMode: GridView.ApplyRange
            preferredHighlightBegin: 0
            preferredHighlightEnd: height - 20 * page.unit

            delegate: Item {
                id: result

                required property int index
                required property var modelData

                width: 358 * page.unit
                height: 256 * page.unit

                TvCard {
                    x: 17 * page.unit
                    y: 17 * page.unit
                    width: 324 * page.unit
                    height: 182 * page.unit
                    unit: page.unit
                    item: result.modelData
                    tint: page.tint
                    wanted: result.index < (Math.floor((page.inResults ? page.column : 0) / 3) + 4) * 3
                    active: page.inResults && page.column === result.index
                }
            }
        }
    }

    Hints {
        x: 80 * page.unit
        anchors { bottom: parent.bottom; bottomMargin: 34 * page.unit }
        items: page.screen === "perfis" ? [["◀ ▶", "Escolher"], [core.labels.confirm, "Entrar"], [core.labels.back, "Voltar"]]
            : page.screen === "busca" ? [[core.labels.confirm, page.inResults ? "Abrir" : "Escolher"], [core.labels.back, "Voltar"]].concat(page.found.length && !page.inResults ? [["▶", "Ir para os resultados"]] : [])
            : page.screen === "titulo" ? [[core.labels.confirm, page.row === 1 ? "Ver temporada" : "Assistir"], [core.labels.back, "Voltar"]]
            : [[core.labels.confirm, "Abrir"], [core.labels.back, "Voltar"], [core.labels.west, "Buscar"], [core.labels.l1 + " " + core.labels.r1, "Trocar de seção"], [core.labels.north, "Opções"]]
    }

    Choice {
        id: choice
        anchors { fill: parent; margins: 64 * Theme.unit }
    }
}
