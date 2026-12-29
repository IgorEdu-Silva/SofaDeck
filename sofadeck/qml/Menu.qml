import QtQuick

Item {
    id: menu

    readonly property string systemGroup: "Sistema"
    readonly property string taskbarGroup: "Barra de tarefas"
    readonly property var systemItems: [
        { name: "Sair do SofaDeck", icon: "application-exit", run: () => core.quit() },
        { name: "Reiniciar o SofaDeck", icon: "view-refresh", run: () => core.restart() },
        { name: "Reiniciar o sistema", icon: "system-reboot", run: () => confirmPower("reiniciar", "Reiniciar o sistema?") },
        { name: "Desligar o sistema", icon: "system-shutdown", run: () => confirmPower("desligar", "Desligar o sistema?") }
    ].concat(core.hiddenItems.length
        ? [{ name: "Itens ocultos (" + core.hiddenItems.length + ")", icon: "view-hidden", run: () => showHidden() }]
        : [])
    readonly property string settingsGroup: "Configurações"
    readonly property var settingsItems: [
        {
            name: "Abrir ao iniciar o computador", title: "Abrir ao iniciar o computador", icon: "preferences-system",
            value: core.settings.openAtLogin ? "Ligado" : "Desligado",
            run: () => core.toggleOpenAtLogin()
        },
        {
            name: "Abrir ao conectar um controle", title: "Abrir ao conectar um controle", icon: "preferences-system",
            value: core.settings.openOnConnect ? "Ligado" : "Desligado",
            run: () => core.toggleOpenOnConnect()
        },
        {
            name: "Tela", title: "Tela", icon: "preferences-system",
            url: "Onde o SofaDeck e os programas aparecem",
            value: core.settings.monitor || "Automática",
            run: () => chooseMonitor()
        },
        {
            name: "Tamanho da interface", title: "Tamanho da interface", icon: "preferences-system",
            value: sizeNames[core.settings.size],
            run: () => chooseNamed("Tamanho da interface", "size", sizeNames)
        },
        {
            name: "Sons", title: "Sons", icon: "preferences-system",
            value: core.settings.sounds ? "Ligado" : "Desligado",
            run: () => core.choose("sounds", !core.settings.sounds)
        },
        {
            name: "Navegar com o analógico", title: "Navegar com o analógico", icon: "preferences-system",
            url: "Desligue se o analógico do controle se move sozinho",
            value: core.settings.stick ? "Ligado" : "Desligado",
            run: () => core.choose("stick", !core.settings.stick)
        },
        {
            name: "Ordem das listas", title: "Ordem das listas", icon: "preferences-system",
            value: sortNames[core.settings.sort],
            run: () => chooseNamed("Ordem das listas", "sort", sortNames)
        },
        {
            name: "Mostrar nas listas", title: "Mostrar nas listas", icon: "preferences-system",
            value: filterNames[core.settings.filter],
            run: () => chooseNamed("Mostrar nas listas", "filter", filterNames)
        },
        {
            name: "Reportar bugs", title: "Reportar bugs", icon: "tools-report-bug",
            url: "Envia ao projeto os erros guardados neste computador",
            value: core.bugs.count ? core.bugs.count + (core.bugs.count > 1 ? " erros" : " erro") : "Nenhum erro",
            run: () => reportBugs()
        }
    ]
    readonly property string buttonsGroup: "Botões"
    readonly property var buttonItems: [
        {
            name: "Botões que abrem o SofaDeck", title: "Botões que abrem o SofaDeck", icon: "preferences-system",
            url: "Funcionam em qualquer tela, mesmo com o SofaDeck fechado",
            value: core.settings.shortcut || "Nenhum",
            run: () => changeShortcut()
        },
        {
            name: "Botões que fecham o programa aberto", title: "Botões que fecham o programa aberto", icon: "preferences-system",
            url: "Segure por 1 segundo para fechar e voltar ao SofaDeck",
            value: core.settings.closeShortcut || "Nenhum",
            run: () => changeCloseShortcut()
        },
        {
            name: "Botões que alternam entre controle e mouse", title: "Botões que alternam entre controle e mouse", icon: "input-gaming",
            url: "Trocam o modo do controle dentro de um programa",
            value: core.settings.modeShortcut,
            run: () => changeModeShortcut()
        },
        {
            name: "Como funciona o modo controle", title: "Como funciona o modo controle", icon: "input-gaming",
            url: "Os botões vão direto para o jogo ou programa",
            run: () => guide.open(0)
        },
        {
            name: "Como funciona o modo mouse e teclado", title: "Como funciona o modo mouse e teclado", icon: "input-mouse",
            url: "O controle move o mouse, clica e digita",
            run: () => guide.open(1)
        },
        {
            name: "Botões no menu do SofaDeck", title: "Botões no menu do SofaDeck", icon: "input-gaming",
            url: "Navegar, buscar e controlar a música",
            run: () => guide.open(2)
        }
    ]
    readonly property var sortNames: ({ nome: "A–Z", mais_usados: "Mais usados", recentes: "Usados por último" })
    readonly property var filterNames: ({ todos: "Todos", usados: "Já usados", nunca_usados: "Nunca usados" })
    readonly property var sizeNames: ({ pequeno: "Pequeno", normal: "Normal", grande: "Grande" })
    readonly property string homeGroup: "Início"
    property int homeRow: 0
    property var homeLists: []
    readonly property string openGroup: "Abertos"
    readonly property var openItems: core.openWindows.map(window => Object.assign({}, window, {
        run: () => core.focusWindow(window.id)
    }))
    readonly property var homeRows: core.home
    readonly property var groups: (homeRows.length ? [{ name: homeGroup, apps: [] }] : [])
        .concat(core.groups)
        .concat(openItems.length ? [{ name: openGroup, apps: openItems }] : [])
        .concat([{ name: buttonsGroup, apps: buttonItems }, { name: settingsGroup, apps: settingsItems }, { name: systemGroup, apps: systemItems }])
    property string groupName: ""
    readonly property int group: Math.max(0, groups.findIndex(item => item.name === groupName))
    readonly property bool showingOpen: !library && groups[group].name === openGroup
    readonly property bool showingSettings: !library && [settingsGroup, buttonsGroup].includes(groups[group].name)
    readonly property bool showingHome: !library && groups[group].name === homeGroup
    readonly property int row: Math.min(homeRow, Math.max(0, homeRows.length - 1))
    property var library: null
    readonly property var items: library ? library.items : showingHome ? homeRows[row].items : groups[group].apps
    readonly property var selectedItem: items[Math.min(view.currentIndex, items.length - 1)] || null
    readonly property bool compact: !showingHome && !showingSettings && items.length > 14
    readonly property var view: showingHome && homeLists[row] ? homeLists[row] : showingSettings ? settingsList : compact ? grid : strip
    readonly property bool canChange: selectedItem !== null && selectedItem.key !== undefined && !showingOpen && !showingSettings && groups[group].name !== systemGroup

    function act(name) {
        if (consent.visible) {
            consent.act(name)
            return
        }
        if (guide.visible) {
            guide.act(name)
            return
        }
        if (musicPanel.visible) {
            musicPanel.act(name)
            return
        }
        if (choice.visible) {
            choice.act(name)
            return
        }
        switch (name) {
        case "left": step(showingSettings ? 0 : -1); break
        case "right": step(showingSettings ? 0 : 1); break
        case "up": showingHome ? moveRow(-1) : step(showingSettings ? -1 : compact ? -grid.columns : 0); break
        case "down": showingHome ? moveRow(1) : step(showingSettings ? 1 : compact ? grid.columns : 0); break
        case "l1": show((group + groups.length - 1) % groups.length); break
        case "r1": show((group + 1) % groups.length); break
        case "confirm": open(view.currentIndex); break
        case "back":
            if (library)
                closeLibrary()
            else
                core.hide()
            break
        case "north": showOptions(); break
        case "select": musicPanel.visible = music.now.running; break
        case "west": showingOpen ? closeSelected() : core.openSearch(); break
        }
    }

    function reset() {
        choice.close()
        guide.visible = false
        musicPanel.visible = false
        core.dismissNotice()
        library = null
    }

    function moveRow(amount) {
        homeRow = Math.max(0, Math.min(row + amount, homeRows.length - 1))
    }

    function step(amount) {
        const target = view.currentIndex + amount
        if (target >= 0 && target < items.length)
            view.currentIndex = target
        else if (amount > 1 && Math.floor(view.currentIndex / amount) < Math.floor((items.length - 1) / amount))
            view.currentIndex = items.length - 1
    }

    function select(position) {
        view.currentIndex = Math.max(0, Math.min(position, items.length - 1))
    }

    function show(position) {
        library = null
        homeRow = 0
        groupName = groups[position].name
        select(0)
    }

    function open(position) {
        const item = items[position]
        if (!item)
            return
        if (item.run)
            item.run()
        else if (item.path)
            core.launchGame(item.id, item.path, item.name)
        else if (item.library)
            openLibrary(item, position)
        else
            core.launch(item.id)
    }

    function reportBugs() {
        const bugs = core.bugs
        if (!bugs.count) {
            choice.open("Reportar bugs", "Nenhum erro foi registrado até agora.", [{ title: "Voltar", run: () => {} }])
            return
        }
        if (bugs.waiting) {
            choice.open("Reportar bugs", "Você terminou de enviar os erros pela página do GitHub?", [
                { title: "Sim, já enviei", run: () => core.confirmBugsSent() },
                { title: "Não, abrir a página de novo", run: () => core.sendBugs() }
            ])
            return
        }
        choice.open("Reportar bugs", "Os erros serão publicados em " + bugs.project + ", onde outras pessoas podem ver. "
            + "Seu nome de usuário, e-mails e nomes de arquivos pessoais são retirados antes. "
            + (bugs.usesAccount ? "O envio usa a conta do GitHub conectada neste computador."
                : "A página do GitHub abre no navegador, e você confirma o envio com a sua conta."), [
            { title: bugs.count > 1 ? "Enviar " + bugs.count + " erros" : "Enviar 1 erro", run: () => core.sendBugs() },
            { title: "Agora não", run: () => {} }
        ])
    }

    function changeModeShortcut() {
        choice.open("Botões que alternam entre controle e mouse", core.settings.modeShortcut, [
            { title: "Escolher outros botões", run: () => core.captureModeShortcut() },
            { title: "Voltar ao padrão (" + core.labels.select + " + " + core.labels.start + ")", run: () => core.resetModeShortcut() }
        ])
    }

    function changeCloseShortcut() {
        if (!core.settings.closeShortcut) {
            core.captureCloseShortcut()
            return
        }
        choice.open("Botões que fecham o programa aberto", core.settings.closeShortcut, [
            { title: "Escolher outros botões", run: () => core.captureCloseShortcut() },
            { title: "Não usar botões", run: () => core.clearCloseShortcut() }
        ])
    }

    function changeShortcut() {
        if (!core.settings.shortcut) {
            core.captureShortcut()
            return
        }
        choice.open("Botões que abrem o SofaDeck", core.settings.shortcut, [
            { title: "Escolher outros botões", run: () => core.captureShortcut() },
            { title: "Não usar botões", run: () => core.clearShortcut() }
        ])
    }

    Connections {
        target: core

        function onSearched(text, items) {
            menu.showResults(text, items)
        }
    }

    function closeSelected() {
        if (showingOpen && selectedItem)
            core.closeWindow(selectedItem.id)
    }

    function openLibrary(app, position) {
        const games = core.libraryGames(app.id).map(game => ({
            id: app.id, key: app.id + "|" + game.path, name: game.name, icon: app.icon, run: () => core.launchGame(app.id, game.path, game.name)
        }))
        library = {
            title: "Jogos do " + app.name,
            playable: games.length,
            position: position,
            items: games.concat([{ name: "Abrir o programa " + app.name, icon: app.icon, run: () => core.launch(app.id) }])
        }
        select(0)
    }

    function closeLibrary() {
        const position = library.position
        library = null
        select(position)
    }

    function change(action) {
        const position = view.currentIndex
        action()
        select(position)
    }

    function pinActions(app) {
        const pinned = core.isPinned(app.key)
        const actions = [{
            title: pinned ? "Desafixar do Início" : "Fixar no Início",
            run: () => change(() => core.setPinned(app.key, app.name, !pinned))
        }]
        if (!showingHome || homeRows[row].name !== "Fixados")
            return actions
        return actions.concat([
            { title: "Mover para a esquerda", run: () => movePin(app, -1) },
            { title: "Mover para a direita", run: () => movePin(app, 1) }
        ])
    }

    function movePin(app, amount) {
        const position = view.currentIndex + amount
        core.movePin(app.key, amount)
        select(position)
    }

    function showOptions() {
        if (!canChange)
            return
        const app = selectedItem
        const tab = groups[group].name
        const first = [{ title: "Abrir", run: () => open(view.currentIndex) }].concat(pinActions(app))
        if (library || showingHome) {
            choice.open(app.name, app.detail || "", first)
            return
        }
        choice.open(app.name, "Está na lista " + app.category, first.concat([
            { title: "Ordenar e filtrar", run: () => showSorting() },
            { title: "Mudar de lista", run: () => showCategories(app) },
            { title: "Remover da lista", run: () => change(() => core.setAppHidden(app.id, true)) },
            { title: "Ocultar a lista " + tab, run: () => change(() => core.setTabHidden(tab, true)) }
        ]).concat(tab !== taskbarGroup && core.groups.some(item => item.name === taskbarGroup)
            ? [{ title: "Ocultar a lista " + taskbarGroup, run: () => change(() => core.setTabHidden(taskbarGroup, true)) }]
            : []))
    }

    function namedChoices(setting, names) {
        return Object.keys(names).map(value => ({
            title: names[value],
            value: core.settings[setting] === value ? "Atual" : "",
            run: () => core.choose(setting, value)
        }))
    }

    function chooseNamed(title, setting, names) {
        choice.open(title, "", namedChoices(setting, names))
    }

    function showSorting() {
        choice.open("Ordenar e filtrar", "Vale para todas as listas",
            namedChoices("sort", sortNames).concat(namedChoices("filter", filterNames)
                .map(item => Object.assign(item, { title: "Mostrar: " + item.title.toLowerCase() }))))
    }

    function chooseMonitor() {
        const screens = [{ name: "", title: "Automática", detail: "" }].concat(core.screens)
        choice.open("Tela", "O SofaDeck reinicia para mudar de tela", screens.map(screen => ({
            title: screen.title, url: screen.detail,
            value: core.settings.monitor === screen.name ? "Atual" : "",
            run: () => core.chooseMonitor(screen.name)
        })))
    }

    function showResults(text, items) {
        library = { title: items.length ? "Resultados para “" + text + "”" : "Nada encontrado para “" + text + "”",
                    playable: 0, position: view.currentIndex, items: items }
        select(0)
    }

    function showCategories(app) {
        choice.open("Mudar de lista", app.name, core.categories
            .filter(category => category !== app.category)
            .map(category => ({ title: category, run: () => change(() => core.moveApp(app.id, category)) })))
    }

    function showHidden() {
        choice.open("Itens ocultos", "Escolha o que deve voltar a aparecer", core.hiddenItems.map(item => ({
            title: item.title,
            run: () => change(() => item.kind === "lista" ? core.setTabHidden(item.id, false) : core.setAppHidden(item.id, false))
        })))
    }

    function confirmPower(action, question) {
        choice.open(question, "Os programas abertos serão fechados", [
            { title: "Cancelar", run: () => {} },
            { title: action === "desligar" ? "Desligar" : "Reiniciar", run: () => core.power(action) }
        ])
    }

    Backdrop {
        anchors { fill: parent; margins: -64 * Theme.unit }
        item: menu.selectedItem
    }

    Item {
        id: header
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 56 * Theme.unit

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            height: parent.height
            spacing: 28 * Theme.unit
            visible: !menu.library

            Text {
                id: previous
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.l1
                color: Theme.muted
                font.pixelSize: 22 * Theme.unit
            }

            Tabs {
                width: Math.min(natural, header.width - 2 * ((musicChip.visible ? musicChip.width : clock.width) + previous.width + 80 * Theme.unit))
                model: menu.groups.map(group => group.name)
                selected: menu.group
                onChosen: position => menu.show(position)
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.r1
                color: Theme.muted
                font.pixelSize: 22 * Theme.unit
            }
        }

        Text {
            anchors.centerIn: parent
            width: parent.width - 2 * (clock.width + 40 * Theme.unit)
            visible: menu.library !== null
            text: menu.library ? menu.library.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 30 * Theme.unit
            font.weight: Font.Bold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
    }

    Rectangle {
        id: musicChip

        readonly property var now: music.now

        visible: now.running && now.title !== ""
        anchors { left: parent.left; verticalCenter: header.verticalCenter }
        width: Math.min(340 * Theme.unit, header.width * 0.2)
        height: 64 * Theme.unit
        radius: height / 2
        color: "#a61b2028"

        MouseArea {
            anchors.fill: parent
            onClicked: musicPanel.visible = true
        }

        Rectangle {
            id: musicKey
            anchors { left: parent.left; leftMargin: 14 * Theme.unit; verticalCenter: parent.verticalCenter }
            width: Math.max(height, musicLabel.implicitWidth + 20 * Theme.unit)
            height: 38 * Theme.unit
            radius: height / 2
            color: Theme.raised

            Text {
                id: musicLabel
                anchors.centerIn: parent
                text: core.labels.select
                color: Theme.text
                font.pixelSize: 20 * Theme.unit
                font.weight: Font.DemiBold
            }
        }

        Column {
            anchors { left: musicKey.right; right: parent.right; leftMargin: 14 * Theme.unit; rightMargin: 26 * Theme.unit; verticalCenter: parent.verticalCenter }

            Text {
                width: parent.width
                text: "♪ " + musicChip.now.title
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: 21 * Theme.unit
                elide: Text.ElideRight
            }

            Text {
                width: parent.width
                text: musicChip.now.playing ? musicChip.now.artist : "Pausado"
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 18 * Theme.unit
                elide: Text.ElideRight
            }
        }
    }

    Text {
        id: clock

        function update() {
            text = Qt.formatTime(new Date(), "HH:mm")
        }

        anchors { right: parent.right; verticalCenter: header.verticalCenter }
        color: Theme.text
        font.pixelSize: 32 * Theme.unit

        Timer {
            interval: 1000
            running: menu.visible
            repeat: true
            triggeredOnStart: true
            onTriggered: clock.update()
        }
    }

    Strip {
        id: strip
        visible: !menu.compact && !menu.showingSettings && !menu.showingHome
        anchors { left: parent.left; right: parent.right; top: header.bottom; topMargin: 72 * Theme.unit }
        anchors.leftMargin: -64 * Theme.unit
        anchors.rightMargin: -64 * Theme.unit
        items: visible ? menu.items : []
        onOpened: position => menu.open(position)
    }

    Column {
        id: home

        readonly property real room: menu.height - header.height - actions.height - 300 * Theme.unit

        visible: menu.showingHome
        anchors { left: parent.left; right: parent.right; top: header.bottom; topMargin: 32 * Theme.unit }
        anchors.leftMargin: -64 * Theme.unit
        anchors.rightMargin: -64 * Theme.unit
        spacing: 8 * Theme.unit

        Repeater {
            id: homeStrips
            model: menu.homeRows
            onItemAdded: (position, item) => {
                const lists = menu.homeLists.slice()
                lists[position] = item.list
                menu.homeLists = lists
            }
            onItemRemoved: position => {
                const lists = menu.homeLists.slice()
                lists[position] = null
                menu.homeLists = lists
            }

            Column {
                id: line

                required property int index
                required property var modelData
                readonly property alias list: row

                width: home.width
                spacing: 4 * Theme.unit

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: line.modelData.name
                    color: line.index === menu.row ? Theme.text : Theme.muted
                    font.pixelSize: 24 * Theme.unit
                    font.weight: Font.DemiBold
                }

                Strip {
                    id: row
                    width: parent.width
                    items: line.modelData.items
                    focused: line.index === menu.row
                    large: Math.min(228 * Theme.unit, home.room / menu.homeRows.length - 68 * Theme.unit)
                    onOpened: position => {
                        menu.homeRow = line.index
                        menu.open(position)
                    }
                }
            }
        }
    }

    Column {
        visible: !menu.compact && !menu.showingSettings
        anchors { horizontalCenter: parent.horizontalCenter; bottom: actions.top; bottomMargin: 40 * Theme.unit }
        width: parent.width * 0.8
        spacing: 10 * Theme.unit

        Image {
            id: logo
            visible: status === Image.Ready && !menu.showingHome
            anchors.horizontalCenter: parent.horizontalCenter
            width: 520 * Theme.unit
            height: 230 * Theme.unit
            asynchronous: true
            source: menu.selectedItem && menu.selectedItem.logo ? menu.selectedItem.logo : ""
            fillMode: Image.PreserveAspectFit
            horizontalAlignment: Image.AlignHCenter
            verticalAlignment: Image.AlignBottom
        }

        Text {
            width: parent.width
            visible: !logo.visible
            text: menu.selectedItem ? menu.selectedItem.name : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: (menu.showingHome ? 52 : 72) * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            font.weight: Font.Bold
            wrapMode: Text.Wrap
            maximumLineCount: menu.showingHome ? 1 : 2
            elide: Text.ElideRight
        }

        Text {
            width: parent.width
            visible: text !== ""
            text: menu.selectedItem && menu.selectedItem.detail ? menu.selectedItem.detail : ""
            textFormat: Text.PlainText
            color: Theme.muted
            font.pixelSize: 28 * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
    }

    Lines {
        id: settingsList
        visible: menu.showingSettings
        anchors { horizontalCenter: parent.horizontalCenter; top: header.bottom; bottom: actions.top; topMargin: 60 * Theme.unit; bottomMargin: 40 * Theme.unit }
        width: Math.min(parent.width, 1200 * Theme.unit)
        entries: menu.showingSettings ? menu.items : []
        onChosen: position => {
            currentIndex = position
            menu.open(position)
        }
    }

    Text {
        id: compactName
        visible: menu.compact
        anchors { left: parent.left; right: parent.right; top: header.bottom; topMargin: 32 * Theme.unit }
        text: menu.selectedItem ? menu.selectedItem.name : ""
        textFormat: Text.PlainText
        color: Theme.text
        font.pixelSize: 48 * Theme.unit
        font.weight: Font.Bold
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
    }

    GridView {
        id: grid

        readonly property int columns: Math.max(1, Math.floor(width / (200 * Theme.unit)))

        visible: menu.compact
        anchors { left: parent.left; right: parent.right; top: compactName.bottom; bottom: actions.top }
        anchors.leftMargin: -16 * Theme.unit
        anchors.rightMargin: -16 * Theme.unit
        anchors.topMargin: 16 * Theme.unit
        anchors.bottomMargin: 24 * Theme.unit
        cellWidth: Math.floor(width / columns)
        cellHeight: cellWidth + 44 * Theme.unit
        clip: true
        highlightMoveDuration: 140
        highlightRangeMode: GridView.ApplyRange
        preferredHighlightBegin: 0
        preferredHighlightEnd: height
        model: menu.compact ? menu.items : []

        delegate: Item {
            id: cell

            required property int index
            required property var modelData
            readonly property bool active: GridView.isCurrentItem

            width: grid.cellWidth
            height: grid.cellHeight

            Tile {
                id: picture
                x: 16 * Theme.unit
                y: 16 * Theme.unit
                width: parent.width - 32 * Theme.unit
                height: width
                icon: cell.modelData.icon
                cover: cell.modelData.cover || ""
                active: cell.active
                onClicked: {
                    grid.currentIndex = cell.index
                    menu.open(cell.index)
                }
            }

            Text {
                anchors { top: picture.bottom; topMargin: 14 * Theme.unit; left: picture.left; right: picture.right }
                text: cell.modelData.name
                textFormat: Text.PlainText
                color: cell.active ? Theme.text : Theme.muted
                font.pixelSize: 21 * Theme.unit
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }
        }
    }

    Row {
        id: actions
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        spacing: 20 * Theme.unit

        Pill {
            strong: true
            key: core.labels.confirm
            visible: menu.selectedItem !== null
            label: menu.showingSettings ? (menu.selectedItem && menu.selectedItem.value === undefined ? "Ver" : "Alterar") : menu.showingOpen ? "Ir para"
                : menu.library && menu.view.currentIndex < menu.library.playable ? "Jogar"
                : menu.selectedItem && (menu.selectedItem.path || menu.selectedItem.category === "Jogos") ? "Jogar" : "Abrir"
            onClicked: menu.open(menu.view.currentIndex)
        }

        Pill {
            visible: menu.canChange
            key: core.labels.north
            label: "Opções"
            onClicked: menu.showOptions()
        }

        Pill {
            visible: !menu.library && !menu.showingOpen
            key: core.labels.west
            label: "Buscar"
            onClicked: core.openSearch()
        }

        Pill {
            visible: menu.library !== null
            key: core.labels.back
            label: "Voltar"
            onClicked: menu.act("back")
        }

        Pill {
            visible: menu.showingOpen
            key: core.labels.west
            label: "Fechar programa"
            onClicked: menu.closeSelected()
        }
    }

    Text {
        anchors { right: parent.right; verticalCenter: actions.verticalCenter }
        text: core.padConnected ? "" : "Nenhum controle conectado"
        color: Theme.muted
        font.pixelSize: 24 * Theme.unit
    }

    Choice {
        id: choice
        anchors.fill: parent
    }

    Guide {
        id: guide
        anchors.fill: parent
    }

    MusicPanel {
        id: musicPanel
        anchors.fill: parent
    }

    Consent {
        id: consent
        anchors.fill: parent
    }

    Capture { anchors.fill: parent }
}
