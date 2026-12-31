import QtQuick

Item {
    id: page

    readonly property var hub: core.console
    readonly property var info: hub.info
    readonly property var tabs: hub.tabs
    property string tabName: "Todos"
    readonly property int tab: Math.max(0, tabs.indexOf(tabName))
    readonly property bool showingTools: tabs[tab] === "Ferramentas"
    readonly property bool showingSettings: tabs[tab] === "Configurações"
    readonly property bool showingGames: !showingTools && !showingSettings
    readonly property var games: showingGames ? hub.games.filter(game => tab === 0 || game.system === tabs[tab]) : []
    readonly property var game: games[Math.min(shelf.currentIndex, games.length - 1)] || null
    property bool inside: false
    property int category: 0
    property var settingRows: []
    readonly property var setting: showingSettings && inside ? settingRows[options.currentIndex] || null : null
    readonly property color tint: iconColors.of(info.icon)
    property string shownApp: ""
    property bool offered: false
    property bool cameStraight: false

    function reset() {
        choice.close()
        if (info.id !== shownApp) {
            shownApp = info.id
            tabName = "Todos"
            category = 0
            offered = false
            shelf.currentIndex = 0
        }
        const straight = hub.waits || hub.opensInSettings
        if (straight)
            tabName = "Configurações"
        else if (cameStraight)
            tabName = "Todos"
        cameStraight = straight
        inside = false
        loadRows()
    }

    function loadRows() {
        settingRows = hub.rows(category)
    }

    function showTab(position) {
        tabName = tabs[position]
        inside = false
        shelf.currentIndex = 0
        if (showingTools)
            toolList.first()
        if (showingSettings)
            loadRows()
    }

    function showCategory(position) {
        category = Math.max(0, Math.min(hub.categories.length - 1, position))
        loadRows()
        options.first()
    }

    function enter() {
        inside = true
        options.first()
    }

    function moveShelf(amount) {
        shelf.currentIndex = Math.max(0, Math.min(games.length - 1, shelf.currentIndex + amount))
    }

    function act(name) {
        if (choice.visible) {
            choice.act(name)
            return
        }
        if (name === "l1" || name === "r1") {
            showTab((tab + (name === "r1" ? 1 : tabs.length - 1)) % tabs.length)
            return
        }
        if (name === "back" && !(showingSettings && inside)) {
            if (hub.wanted)
                hub.filter_games("")
            else
                core.leaveConsole()
            return
        }
        if (showingTools)
            actTools(name)
        else if (showingSettings)
            inside ? actOptions(name) : actCategories(name)
        else
            actGames(name)
    }

    function actGames(name) {
        switch (name) {
        case "left": moveShelf(-1); break
        case "right": moveShelf(1); break
        case "confirm": game ? hub.play(game.path, game.name) : browse("", false, "Onde estão os seus jogos?", folder => hub.set_folder(folder, true)); break
        case "north": showOptions(); break
        case "west": core.searchConsole(); break
        }
    }

    function actTools(name) {
        switch (name) {
        case "up": toolList.move(-1); break
        case "down": toolList.move(1); break
        case "confirm": openTool(toolList.currentIndex); break
        }
    }

    function actCategories(name) {
        switch (name) {
        case "up": showCategory(category - 1); break
        case "down": showCategory(category + 1); break
        case "right":
        case "confirm": enter(); break
        }
    }

    function actOptions(name) {
        switch (name) {
        case "up": options.move(-1); break
        case "down": options.move(1); break
        case "left": hub.step(category, options.currentIndex, -1); break
        case "right": hub.step(category, options.currentIndex, 1); break
        case "confirm": openSetting(options.currentIndex); break
        case "north":
            if (setting && setting.resets)
                hub.reset(category, options.currentIndex)
            break
        case "back": inside = false; break
        }
    }

    function openTool(position) {
        const tool = hub.tools[position]
        if (!tool || tool.group !== undefined)
            return
        if (tool.action)
            hub.play(tool.action, tool.title)
        else
            hub.open_original(tool.title, tool.tip)
    }

    function openSetting(position) {
        const row = settingRows[position]
        if (!row || row.group !== undefined)
            return
        const place = [category, position]
        switch (row.kind) {
        case "ligar": hub.step(place[0], place[1], 1); break
        case "escolha": chooseValue(row, place); break
        case "numero":
        case "texto": hub.type(place[0], place[1]); break
        case "pasta":
        case "arquivo": choosePath(row, place); break
        case "original": hub.open_original(row.title, row.tip); break
        case "adicionar": browse("", false, "Onde estão os seus jogos?", folder => hub.set_folder(folder, true)); break
        case "pasta_escolhida":
            choice.open("Parar de procurar jogos nesta pasta?", row.title + "\nNada é apagado do computador", [
                { title: "Parar de procurar", run: () => hub.set_folder(row.title, false) },
                { title: "Cancelar", run: () => {} }
            ])
            break
        }
    }

    function chooseValue(row, place) {
        choice.open(row.title, row.url || "", row.values.map((value, position) => ({
            title: value, value: value === row.value ? "Atual" : "",
            run: () => hub.pick(place[0], place[1], position)
        })))
    }

    function choosePath(row, place) {
        const files = row.kind === "arquivo"
        const actions = [{ title: files ? "Escolher outro arquivo" : "Escolher outra pasta", run: () => browse("", files, row.title, path => hub.put(place[0], place[1], path)) }]
        if (row.raw)
            actions.push({ title: "Voltar ao padrão do emulador", run: () => hub.put(place[0], place[1], "") })
        choice.open(row.title, row.raw || row.url || "Usando o padrão do emulador", actions)
    }

    function browse(folder, files, title, chosen) {
        const place = hub.browse(folder, files)
        const actions = folder ? (files ? [] : [{ title: "Usar esta pasta", run: () => chosen(folder) }])
            .concat([{ title: "Pasta anterior", run: () => browse(place.parent, files, title, chosen) }]) : []
        choice.open(folder ? place.name : title, folder || (files ? "Escolha o arquivo" : "Escolha a pasta"), actions
            .concat(place.folders.map(found => ({ title: found.name, url: found.detail, run: () => browse(found.path, files, title, chosen) })))
            .concat((place.files || []).map(found => ({ title: found.name, value: "Arquivo", run: () => chosen(found.path) }))))
    }

    function showOptions() {
        const actions = []
        const chosen = game
        if (chosen) {
            const last = hub.last_state(chosen.path)
            actions.push({ title: "Jogar", run: () => hub.play(chosen.path, chosen.name) })
            if (last.when)
                actions.push({ title: "Continuar do último estado salvo", url: last.when, run: () => hub.resume_state(chosen.path, chosen.name, last.slot) })
            actions.push({ title: "Jogar com os menus do " + info.title, url: "Em janela, com todas as funções. O controle vira mouse", run: () => hub.play_windowed(chosen.path, chosen.name) })
        }
        choice.open(chosen ? chosen.name : info.title, chosen ? chosen.system : "", actions.concat([
            { title: "Adicionar uma pasta de jogos", run: () => browse("", false, "Onde estão os seus jogos?", folder => hub.set_folder(folder, true)) },
            { title: "Procurar jogos de novo", run: () => hub.search_games() }
        ]))
    }

    function offerCovers() {
        offered = true
        choice.open("Baixar as capas dos jogos?", "As imagens vêm de " + core.settings.coverCredits + ". Só o código de cada jogo é usado na busca", [
            { title: "Baixar as capas", run: () => { core.answerCovers(true); hub.download_covers() } },
            { title: "Agora não", run: () => core.answerCovers(false) }
        ])
    }

    Timer {
        interval: 900
        running: core.view === "console" && page.showingGames && !choice.visible && !page.offered && page.hub.missingCovers > 0
        onTriggered: page.offerCovers()
    }

    Connections {
        target: page.hub

        function onValuesChanged() { page.loadRows() }
        function onSettingsChanged() { page.loadRows() }
    }

    Connections {
        target: core

        function onCloseUnfinished(name) {
            if (core.view === "console")
                choice.open("A aplicação não foi fechada por completo", name + " continua aberto. Deseja fechar?", [
                    { title: "Sim", url: "O que não foi salvo pode ser perdido", run: () => core.forceClose() },
                    { title: "Não", run: () => {} }
                ])
        }
    }

    Backdrop {
        anchors { fill: parent; margins: -64 * Theme.unit }
        item: page.info
    }

    Item {
        id: header
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 60 * Theme.unit

        Row {
            id: brand
            anchors.verticalCenter: parent.verticalCenter
            spacing: 18 * Theme.unit

            Rectangle {
                width: 8 * Theme.unit
                height: 40 * Theme.unit
                color: page.tint
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: page.info.title
                color: Theme.text
                font { pixelSize: 30 * Theme.unit; weight: Font.Bold }
            }

            Item { width: 14 * Theme.unit; height: 1 }

            KeyCap {
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.l1
                bare: true
            }
        }

        ListView {
            id: tabBar
            anchors { left: brand.right; leftMargin: 14 * Theme.unit; verticalCenter: parent.verticalCenter }
            width: Math.min(contentWidth, header.width - brand.width - clock.width - 180 * Theme.unit)
            height: parent.height
            orientation: ListView.Horizontal
            spacing: 6 * Theme.unit
            clip: true
            model: page.tabs
            currentIndex: page.tab
            highlightMoveDuration: 160

            delegate: TvPill {
                required property int index
                required property string modelData

                unit: Theme.unit
                tab: true
                label: modelData
                active: index === page.tab

                MouseArea {
                    anchors.fill: parent
                    onClicked: page.showTab(parent.index)
                }
            }
        }

        KeyCap {
            anchors { left: tabBar.right; leftMargin: 14 * Theme.unit; verticalCenter: parent.verticalCenter }
            text: core.labels.r1
            bare: true
        }

        Text {
            id: clock
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            color: Theme.muted
            font.pixelSize: 28 * Theme.unit

            function update() {
                text = Qt.formatTime(new Date(), "hh:mm")
            }

            Component.onCompleted: update()

            Timer {
                interval: 5000
                running: page.visible
                repeat: true
                triggeredOnStart: true
                onTriggered: clock.update()
            }
        }
    }

    Column {
        id: heading
        visible: page.showingGames
        anchors { left: parent.left; top: header.bottom; topMargin: 56 * Theme.unit }
        width: parent.width * 0.75
        spacing: 14 * Theme.unit

        Text {
            width: parent.width
            text: page.game ? page.game.name : page.hub.searching ? "Procurando os seus jogos…" : page.hub.wanted ? "Nada encontrado para “" + page.hub.wanted + "”" : "Nenhum jogo por aqui ainda"
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: 60 * Theme.unit; weight: Font.Bold }
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            text: page.game ? [page.game.system, page.game.detail || "Nunca jogado"].filter(part => part).join(" · ")
                : page.hub.searching || page.hub.wanted ? "" : "Coloque os jogos na pasta do " + page.info.title + " ou aperte o botão abaixo para mostrar onde eles estão"
            textFormat: Text.PlainText
            color: Theme.muted
            font.pixelSize: 28 * Theme.unit
            wrapMode: Text.Wrap
        }
    }

    ListView {
        id: shelf
        visible: page.showingGames
        anchors { left: parent.left; right: parent.right; bottom: hints.top; bottomMargin: 80 * Theme.unit }
        anchors.leftMargin: -64 * Theme.unit
        anchors.rightMargin: -64 * Theme.unit
        height: 440 * Theme.unit
        orientation: ListView.Horizontal
        spacing: 34 * Theme.unit
        leftMargin: 80 * Theme.unit
        rightMargin: 80 * Theme.unit
        cacheBuffer: 1200 * Theme.unit
        highlightMoveDuration: 220
        preferredHighlightBegin: 80 * Theme.unit
        preferredHighlightEnd: width * 0.68
        highlightRangeMode: ListView.ApplyRange
        model: page.games.length

        delegate: Item {
            id: slot
            required property int index

            width: card.width
            height: shelf.height

            ConsoleCard {
                id: card
                anchors.verticalCenter: parent.verticalCenter
                game: page.games[slot.index] || ({ name: "", cover: "", icon: "" })
                active: slot.ListView.isCurrentItem
                tint: page.tint
                onClicked: {
                    shelf.currentIndex = slot.index
                    page.hub.play(game.path, game.name)
                }
            }
        }
    }

    ConsoleRows {
        id: toolList
        visible: page.showingTools
        anchors { left: parent.left; right: parent.right; top: header.bottom; bottom: hints.top; topMargin: 30 * Theme.unit; bottomMargin: 30 * Theme.unit }
        rows: page.showingTools ? page.hub.tools : []
        tint: page.tint
        onChosen: position => page.openTool(position)
    }

    ListView {
        id: side
        visible: page.showingSettings
        anchors { left: parent.left; top: header.bottom; bottom: hints.top; topMargin: 40 * Theme.unit; bottomMargin: 30 * Theme.unit }
        width: 400 * Theme.unit
        spacing: 8 * Theme.unit
        clip: true
        model: page.hub.categories
        currentIndex: page.category

        delegate: Rectangle {
            id: entry
            required property int index
            required property string modelData
            readonly property bool chosen: index === page.category
            readonly property bool active: chosen && !page.inside

            width: side.width
            height: 72 * Theme.unit
            radius: 20 * Theme.unit
            color: active ? Theme.text : chosen ? Theme.surface : "transparent"

            Text {
                anchors { fill: parent; leftMargin: 26 * Theme.unit; rightMargin: 16 * Theme.unit }
                verticalAlignment: Text.AlignVCenter
                text: entry.modelData
                color: entry.active ? Theme.base : entry.chosen ? Theme.text : Theme.muted
                font { pixelSize: 28 * Theme.unit; weight: entry.chosen ? Font.DemiBold : Font.Normal }
                elide: Text.ElideRight
            }

            MouseArea {
                anchors.fill: parent
                onClicked: {
                    page.inside = false
                    page.showCategory(entry.index)
                }
            }
        }
    }

    Text {
        id: warning
        visible: page.showingSettings && page.hub.waits
        anchors { left: side.right; leftMargin: 86 * Theme.unit; top: header.bottom; topMargin: 24 * Theme.unit }
        height: visible ? 34 * Theme.unit : 0
        text: "O jogo está aberto. As mudanças valem quando você abrir o jogo de novo"
        color: Theme.muted
        font.pixelSize: 24 * Theme.unit
    }

    ConsoleRows {
        id: options
        visible: page.showingSettings
        anchors { left: side.right; leftMargin: 60 * Theme.unit; right: parent.right; top: warning.visible ? warning.bottom : header.bottom; bottom: hints.top }
        anchors.topMargin: (warning.visible ? 10 : 30) * Theme.unit
        anchors.bottomMargin: 30 * Theme.unit
        rows: page.showingSettings ? page.settingRows : []
        focused: page.inside
        tint: page.tint
        onChosen: position => {
            page.inside = true
            page.openSetting(position)
        }
    }

    Hints {
        id: hints
        anchors { left: parent.left; bottom: parent.bottom }
        items: {
            const labels = core.labels
            const leave = [labels.back, page.hub.waits ? "Voltar ao jogo" : page.hub.wanted ? "Mostrar todos" : "Voltar ao SofaDeck"]
            const sections = [labels.l1 + " " + labels.r1, "Trocar de seção"]
            if (page.showingSettings && page.inside) {
                const row = page.setting
                return (row && row.steps ? [["◀ ▶", "Mudar"]] : []).concat([[labels.confirm, row && row.kind === "numero" ? "Digitar" : row && row.kind === "ligar" ? "Mudar" : "Escolher"]])
                    .concat(row && row.resets ? [[labels.north, row.known ? "Voltar ao padrão" : "Voltar ao que estava"]] : []).concat([[labels.back, "Voltar"]])
            }
            if (page.showingSettings)
                return [[labels.confirm, "Entrar"], leave, sections]
            if (page.showingTools)
                return [[labels.confirm, "Abrir"], leave, sections]
            return [[labels.confirm, page.game ? "Jogar" : "Mostrar a pasta"], [labels.north, "Opções"], [labels.west, "Buscar"], leave, sections]
        }
    }

    Choice {
        id: choice
        anchors.fill: parent
    }
}
