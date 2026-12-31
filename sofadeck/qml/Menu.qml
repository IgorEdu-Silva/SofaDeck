import QtQuick

Item {
    id: menu

    readonly property string systemGroup: "Sistema"
    readonly property string taskbarGroup: "Barra de tarefas"
    readonly property var systemItems: [
        { name: "Sair do SofaDeck", icon: "application-exit", run: () => askToLeave() },
        { name: "Reiniciar o SofaDeck", icon: "view-refresh", run: () => core.restart() },
        { name: "Reiniciar o sistema", icon: "system-reboot", run: () => confirmPower("reiniciar", "Reiniciar o sistema?") },
        { name: "Desligar o sistema", icon: "system-shutdown", run: () => confirmPower("desligar", "Desligar o sistema?") }
    ].concat(core.hiddenItems.length
        ? [{ name: "Itens ocultos (" + core.hiddenItems.length + ")", icon: "view-hidden", run: () => showHidden() }]
        : [])
    readonly property string settingsGroup: "Configurações"
    readonly property var openingNames: ({ "um_de_cada": "Um de cada", "sorteio": "Sortear", "desligada": "Desligada" })
    readonly property var settingsItems: [
        {
            name: "Abrir ao iniciar o computador", title: "Abrir ao iniciar o computador", icon: "preferences-system",
            value: core.settings.openAtLogin ? "Ligado" : "Desligado",
            run: () => core.toggleOpenAtLogin()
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
            name: "Animação de abertura", title: "Animação de abertura", icon: "preferences-system",
            url: "Aparece quando o SofaDeck é iniciado",
            value: openingNames[core.settings.opening],
            run: () => chooseNamed("Animação de abertura", "opening", openingNames)
        },
        {
            name: "Página Início", title: "Página Início", icon: "preferences-system",
            url: "Primeira tela, com o que você usou por último e o que fixou",
            value: core.settings.home_page === "sim" ? "Ligada" : "Desligada",
            run: () => core.choose("home_page", core.settings.home_page === "sim" ? "nao" : "sim")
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
        }
    ].concat([searchRow("lojas"), searchRow("recomp")]).concat(core.settings.hasRecompLauncher ? [
        ...(core.settings.hasEmulatorGames ? [] : [listGamesRow]),
        {
            name: "Pular configurações e ir direto para o jogo", title: "Pular configurações e ir direto para o jogo", icon: "input-gaming",
            url: "Jogos do RecompLauncher, quando disponível",
            value: core.settings.skip_setup ? "Sim" : "Não",
            run: () => core.choose("skip_setup", !core.settings.skip_setup)
        }
    ] : []).concat([
        {
            name: "Reportar bugs", title: "Reportar bugs", icon: "tools-report-bug",
            url: "Envia ao projeto os erros guardados neste computador",
            value: core.bugs.count ? core.bugs.count + (core.bugs.count > 1 ? " erros" : " erro") : "Nenhum erro",
            run: () => reportBugs()
        }
    ])
    readonly property var listGamesRow: ({
        name: gamesTitle, title: gamesTitle, icon: "input-gaming",
        url: "Aparecem na lista Jogos e abrem direto no jogo",
        value: core.settings.list_games ? "Sim" : "Não",
        run: () => core.choose("list_games", !core.settings.list_games)
    })
    property string searching: ""
    readonly property var searches: ({
        lojas: { title: "Procurar lojas de jogos", what: "lojas de jogos", found: "Lojas de jogos", url: "Steam, Epic, Ubisoft, GOG, EA, Heroic e outras" },
        recomp: { title: "Procurar o RecompLauncher", what: "o RecompLauncher", found: "RecompLauncher", url: "Para jogos recompilados" },
        emuladores: { title: "Procurar emuladores", what: "emuladores", found: "Emuladores", url: "Usa os jogos já configurados em cada um" }
    })
    readonly property string gamesTitle: "Mostrar os jogos " + [
        core.settings.hasEmulatorGames ? "dos emuladores" : "", core.settings.hasRecompLauncher ? "do RecompLauncher" : ""
    ].filter(name => name).join(" e ") + " na lista Jogos"
    readonly property var layoutNames: ({ automatico: "Automático", xbox: "Xbox", playstation: "PlayStation", nintendo: "Nintendo" })
    readonly property var padNames: ({ xbox: "Xbox", sony: "PlayStation", nintendo: "Nintendo" })
    readonly property string launcherSection: "Launcher"
    readonly property string padSection: "Controle"
    readonly property string emulatorSection: "Emuladores"
    readonly property string identifiedPad: core.settings.detectedPad
        ? layoutNames[core.settings.layout === "automatico" ? core.settings.detectedPad.replace("sony", "playstation") : core.settings.layout] : ""
    readonly property var setupNames: ({ sim: "Sim, configurar em todos", nao: "Não, eu mesmo configuro" })
    readonly property var updateNames: ({ perguntar: "Perguntar", sim: "Atualizar sem perguntar", nao: "Não verificar" })
    readonly property string launcherUpdateUse: updateNames[core.settings.launcher_updates]
    readonly property var launcherUpdateItems: [
        {
            name: "Atualizações do SofaDeck", title: "Atualizações do SofaDeck", icon: "system-software-update",
            url: "Perguntar ao abrir, atualizar sem perguntar ou não verificar",
            value: launcherUpdateUse,
            run: () => chooseNamed("Atualizações do SofaDeck", "launcher_updates", updateNames)
        },
        {
            name: "Procurar atualização agora", title: "Procurar atualização agora", icon: "system-software-update",
            url: core.launcherUpdate.view.checked ? "Última verificação " + core.launcherUpdate.view.checked : "Ainda não verificado",
            value: core.launcherUpdate.view.version ? "Versão " + core.launcherUpdate.view.version : "Sem versão",
            run: () => core.launcherUpdate.look()
        }
    ].concat(core.launcherUpdate.view.version ? [{
        name: "O que mudou nesta versão", title: "O que mudou nesta versão", icon: "system-software-update",
        url: "Lista de novidades da versão instalada",
        run: () => core.launcherUpdate.showNews()
    }] : [])
    readonly property var emulatorUpdateItems: core.settings.emulatorCount ? [{
        name: "Atualizações dos emuladores", title: "Atualizações dos emuladores", icon: "system-software-update",
        url: "O SofaDeck avisa, atualiza em segundo plano e avisa de novo quando ficar pronto",
        value: updateNames[core.settings.emulator_updates],
        run: () => chooseNamed("Atualizações dos emuladores", "emulator_updates", updateNames)
    }] : []
    readonly property var emulatorItems: showingSettings && sections[section] === emulatorSection
        ? emulatorUpdateItems.concat(core.emulatorUpdates.emulators.map(emulator => updateRow(emulator, core.emulatorUpdates.states[emulator.id])))
            .concat(emulatorSettings) : []
    readonly property var emulatorSettings: [searchRow("emuladores")].concat(core.settings.emulatorCount ? [{
        name: "Emuladores favoritos", title: "Emuladores favoritos", icon: "input-gaming",
        url: core.settings.favorites.length ? core.settings.favorites.join(", ") : "Acesso rápido na lista Jogos, com até 4 emuladores",
        value: core.settings.favorites.length ? core.settings.favorites.length + " de 4" : "Escolher",
        run: () => favorites.open(() => {})
    }] : []).concat(core.settings.consoles.length ? [{
        name: "Navegação Big Picture nos emuladores", title: "Navegação Big Picture nos emuladores", icon: "input-gaming",
        url: "Para emuladores sem suporte nativo. Mostra os jogos e as opções em uma tela feita para o controle",
        value: core.settings.big_picture === "sim" ? "Sim" : "Não",
        run: () => core.choose("big_picture", core.settings.big_picture === "sim" ? "nao" : "sim")
    }] : []).concat([
        {
            name: "Configurar o controle nos emuladores", title: "Configurar o controle nos emuladores", icon: "input-gaming",
            url: identifiedPad ? "De acordo com o seu controle: " + identifiedPad : "De acordo com o controle que estiver conectado",
            value: core.settings.setup_pads === "sim" ? "Ligado" : "Desligado",
            run: () => choice.open("Configurar o controle em todos os seus emuladores?",
                "Os emuladores em que você já configurou o controle não mudam", namedChoices("setup_pads", setupNames))
        },
        {
            name: "Botões do menu do jogo", title: "Botões do menu do jogo", icon: "input-gaming",
            url: "Durante o jogo do emulador, abrem o menu para salvar do jeito que está, carregar ou mudar opções",
            value: core.settings.ps2MenuShortcut || "Nenhum", keys: true,
            run: () => changePs2MenuShortcut()
        }
    ]).concat(core.settings.hasEmulatorGames ? [listGamesRow] : []).concat(core.gameSections.length && core.settings.hasEmulatorGames ? [{
        name: "Ordem dos jogos dos emuladores", title: "Ordem dos jogos dos emuladores", icon: "input-gaming",
        value: emulatorSortNames[emulatorSort],
        run: () => chooseEmulatorSort()
    }] : []).concat((core.gameSections.length && core.settings.hasEmulatorGames) || core.settings.consoles.length ? [{
        name: "Baixar capas 3D dos jogos", title: "Baixar capas 3D dos jogos", icon: "input-gaming",
        url: "Imagens de " + core.settings.coverCredits,
        value: core.settings.covers === "sim" ? "Sim" : "Não",
        run: () => core.choose("covers", core.settings.covers === "sim" ? "nao" : "sim")
    }] : []).concat(core.settings.hasAchievements ? [{
        name: "Conquistas do RetroAchievements", title: "Conquistas do RetroAchievements", icon: "input-gaming",
        url: "Opcional, para jogos de PlayStation 1 e PlayStation 2",
        value: core.settings.account || "Desligado",
        run: () => core.manageAccount()
    }] : []).concat(core.settings.consoles.map(emulator => ({
        name: "Configurar o " + emulator.name, title: "Configurar o " + emulator.name, icon: emulator.icon,
        url: "Imagem, som, pastas de jogos e outras opções do emulador",
        value: "Abrir",
        run: () => core.configureEmulator(emulator.id)
    })))
    readonly property var padItems: [
        {
            name: "Layout do controle", title: "Layout do controle", icon: "input-gaming",
            url: core.settings.detectedPad ? "Identificado como " + padNames[core.settings.detectedPad] + ". Troque se os botões não baterem com o seu"
                : "Troque se os botões não baterem com o seu controle",
            value: layoutNames[core.settings.layout],
            run: () => chooseNamed("Layout do controle", "layout", layoutNames)
        },
        {
            name: "Abrir ao conectar um controle", title: "Abrir ao conectar um controle", icon: "preferences-system",
            value: core.settings.openOnConnect ? "Ligado" : "Desligado",
            run: () => core.toggleOpenOnConnect()
        },
        {
            name: "Navegar com o analógico", title: "Navegar com o analógico", icon: "preferences-system",
            url: "Desligue se o analógico do controle se move sozinho",
            value: core.settings.stick ? "Ligado" : "Desligado",
            run: () => core.choose("stick", !core.settings.stick)
        },
        {
            name: "Botões que abrem o SofaDeck", title: "Botões que abrem o SofaDeck", icon: "preferences-system",
            url: "Funcionam em qualquer tela, mesmo com o SofaDeck fechado",
            value: core.settings.shortcut || "Nenhum", keys: true,
            run: () => changeShortcut()
        },
        ...(core.settings.officialPad || core.settings.guide_use ? [{
            name: "Botão central do controle", title: "Botão central do controle", icon: "input-gaming",
            url: core.settings.guideWaits ? "Feche a Steam uma vez para ela deixar de responder a este botão"
                : "O " + core.labels.guide + ". " + core.settings.guideRivals + (core.settings.guideRivals.includes(" e ") ? " deixam" : " deixa") + " de responder a ele",
            value: guideNames[core.settings.guide_use] || "Não usar",
            run: () => chooseNamed("Usar o botão " + core.labels.guide + " para", "guide_use", guideNames)
        }] : []),
        {
            name: "Botões que fecham o programa aberto", title: "Botões que fecham o programa aberto", icon: "preferences-system",
            url: "Segure por 1 segundo. O SofaDeck pergunta antes de forçar o fechamento",
            value: core.settings.closeShortcut || "Nenhum", keys: true,
            run: () => changeCloseShortcut()
        },
        {
            name: "Botões que alternam entre controle e mouse", title: "Botões que alternam entre controle e mouse", icon: "input-gaming",
            url: "Trocam o modo do controle dentro de um programa",
            value: core.settings.modeShortcut, keys: true,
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
    readonly property var guideNames: ({ abrir: "Abrir o SofaDeck", abrir_e_fechar: "Abrir e, segurando 3 segundos, fechar", nao: "Não usar" })
    readonly property var sortNames: ({ nome: "A–Z", mais_usados: "Mais usados", recentes: "Usados por último" })
    readonly property var emulatorSortNames: ({ agrupado: "Agrupar por console", nome: "Por nome, A–Z", console: "Por console, A–Z" })
    readonly property string emulatorSort: core.settings.emulator_sort
    readonly property var filterNames: ({ todos: "Todos", usados: "Já usados", nunca_usados: "Nunca usados" })
    readonly property var sizeNames: ({ pequeno: "Pequeno", normal: "Normal", grande: "Grande" })
    readonly property string homeGroup: "Início"
    property int homeRow: 0
    readonly property string openGroup: "Abertos"
    readonly property var openItems: core.openWindows.map(window => Object.assign({}, window, {
        run: () => core.focusWindow(window.id)
    }))
    readonly property var homeRows: core.home
    readonly property var groups: (homeRows.length ? [{ name: homeGroup, apps: [] }] : [])
        .concat(core.groups)
        .concat(openItems.length ? [{ name: openGroup, apps: openItems }] : [])
        .concat([{ name: settingsGroup, apps: settingsItems }, { name: systemGroup, apps: systemItems }])
    property string groupName: ""
    readonly property int group: Math.max(0, groups.findIndex(item => item.name === groupName))
    readonly property bool showingOpen: !library && groups[group].name === openGroup
    readonly property bool showingSettings: !library && groups[group].name === settingsGroup
    readonly property bool showingHome: !library && groups[group].name === homeGroup
    readonly property int row: Math.min(homeRow, Math.max(0, homeRows.length - 1))
    property var library: null
    readonly property bool showingGames: !library && core.gameSections.length > 0 && groups[group].name === "Jogos"
    readonly property var sections: showingSettings ? [launcherSection, padSection, emulatorSection] : showingGames ? core.gameSections.filter(name => groups[group].apps.some(app => app.section === name)) : []
    property string sectionName: ""
    readonly property int section: Math.max(0, sections.indexOf(sectionName))
    readonly property var sectionItems: showingGames ? groups[group].apps.filter(app => app.section === sections[section]) : []
    readonly property bool showingEmulated: showingGames && sections[section] === "Emuladores"
    readonly property bool showingEmulator: library !== null && library.app !== undefined && library.app.id !== "recomplauncher"
    readonly property bool grouped: showingEmulated && emulatorSort === "agrupado"
    readonly property var platforms: grouped ? [...new Set(sectionItems.map(game => game.console))] : []
    property string platformName: ""
    readonly property int platform: Math.max(0, platforms.indexOf(platformName))
    readonly property bool covered: core.opening || consent.visible || coverOffer.visible || achievements.visible || guide.visible || musicPanel.visible || choice.visible || favorites.visible || updateBox.visible
    readonly property bool circular: showingHome || showingGames || (library !== null && library.playable > 0 && core.gameSections.length > 0)
    readonly property var items: library ? library.items : showingHome ? homeRows[row].items
        : showingSettings && sections[section] === padSection ? padItems : showingSettings && sections[section] === emulatorSection ? emulatorItems
        : showingSettings ? launcherUpdateItems.concat(settingsItems) : grouped ? sectionItems.filter(game => game.console === platforms[platform]) : showingGames ? sectionItems : groups[group].apps
    readonly property var selectedItem: items[Math.min(view.currentIndex, items.length - 1)] || null
    readonly property string selectedKey: selectedItem && selectedItem.key && !showingSettings ? selectedItem.key : ""
    readonly property bool compact: !showingSettings && !circular && !(library && library.playable) && items.length > 14
    readonly property var view: showingSettings ? settingsList : circular ? carousel : compact ? grid : strip
    readonly property bool canChange: selectedItem !== null && selectedItem.key !== undefined && !showingOpen && !showingSettings && groups[group].name !== systemGroup

    Timer {
        interval: 400
        running: menu.visible && menu.showingEmulated && !menu.covered && core.view === "menu"
        onTriggered: {
            if (core.emulatorsShown())
                missingCovers.interval = 6500
        }
    }

    Timer {
        id: missingCovers
        interval: 900
        running: menu.visible && (menu.showingEmulated || menu.showingEmulator) && !menu.covered && core.view === "menu"
        onTriggered: {
            interval = 900
            core.emulatorGamesShown()
        }
    }

    Timer {
        interval: 900
        running: menu.visible && menu.circular && !menu.showingHome && !menu.covered && core.view === "menu"
        onTriggered: core.gamesShown()
    }

    function act(name) {
        if (achievements.visible) {
            achievements.act(name)
            return
        }
        if (coverOffer.visible) {
            coverOffer.act(name)
            return
        }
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
        if (updateBox.visible) {
            updateBox.act(name)
            return
        }
        if (favorites.visible) {
            favorites.act(name)
            return
        }
        if (choice.visible) {
            choice.act(name)
            return
        }
        switch (name) {
        case "left": step(showingSettings ? 0 : -1); break
        case "right": step(showingSettings ? 0 : 1); break
        case "up": grouped ? showPlatform(-1) : showingHome ? moveRow(-1) : step(showingSettings ? -1 : compact ? -grid.columns : 0); break
        case "down": grouped ? showPlatform(1) : showingHome ? moveRow(1) : step(showingSettings ? 1 : compact ? grid.columns : 0); break
        case "l1": show((group + groups.length - 1) % groups.length); break
        case "r1": show((group + 1) % groups.length); break
        case "l2": showSection(-1); break
        case "r2": showSection(1); break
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

    function selectGame() {
        const app = selectedKey ? selectedItem : null
        core.selectGame(app ? app.id : "", app && app.path || "")
    }

    onSelectedKeyChanged: selectGame()

    function reset() {
        choice.close()
        favorites.visible = false
        updateBox.close()
        guide.visible = false
        musicPanel.visible = false
        coverOffer.visible = false
        core.closeAchievements()
        core.dismissNotice()
        library = null
        selectGame()
    }

    function moveRow(amount) {
        if (homeRows.length < 2)
            return
        homeRow = (row + amount + homeRows.length) % homeRows.length
        select(0)
    }

    function showSection(amount) {
        if (sections.length < 2)
            return
        sectionName = sections[(section + amount + sections.length) % sections.length]
        select(0)
    }

    function showPlatform(amount) {
        if (platforms.length < 2)
            return
        platformName = platforms[(platform + amount + platforms.length) % platforms.length]
        select(0)
    }

    function step(amount) {
        if (circular) {
            carousel.move(amount)
            return
        }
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
        else if (item.favorites)
            favorites.open(() => {})
        else if (item.path)
            core.launchGame(item.id, item.path, item.name)
        else if (item.library)
            openLibrary(item, position)
        else
            core.launch(item.id)
    }

    function askToLeave() {
        if (!core.canStayInTray()) {
            core.quit()
            return
        }
        choice.open("Fechar o SofaDeck", "", [
            { title: "Fechar para a bandeja", url: "Continua aberto ao lado do relógio e volta na hora", run: () => core.closeToTray() },
            { title: "Fechar por completo", url: "Encerra o SofaDeck", run: () => core.quit() }
        ])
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

    function changePs2MenuShortcut() {
        const choices = [
            { title: "Escolher outros botões", run: () => core.capturePs2MenuShortcut() },
            { title: "Voltar ao padrão (" + core.labels.select + " + " + core.labels.back + ")", run: () => core.resetPs2MenuShortcut() }
        ]
        if (core.settings.ps2MenuShortcut)
            choices.push({ title: "Não usar botões", run: () => core.clearPs2MenuShortcut() })
        choice.open("Botões do menu do jogo", core.settings.ps2MenuShortcut, choices)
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

        function onProgramsFound(kind, found) {
            menu.showFound(kind, found)
        }

        function onAccountRequested() {
            menu.showAccount()
        }

        function onGroupsChanged() {
            if (menu.library && menu.library.app)
                menu.library = menu.libraryOf(menu.library.app, menu.library.position)
        }

        function onCoverOffer(name, preview, missing) {
            if ((menu.showingEmulated || menu.showingEmulator) && !menu.covered)
                coverOffer.open(name, preview, missing)
        }

        function onCloseUnfinished(name) {
            if (core.view === "menu")
                menu.askToForceClose(name)
        }
    }

    function askToForceClose(name) {
        guide.visible = false
        musicPanel.visible = false
        choice.open("A aplicação não foi fechada por completo", name + " continua aberto. Deseja fechar?", [
            { title: "Sim", url: "O que não foi salvo pode ser perdido", run: () => core.forceClose() },
            { title: "Não", run: () => {} }
        ])
    }

    function showAccount() {
        const settings = core.settings
        if (settings.account) {
            choice.open("RetroAchievements", "Conectado como " + settings.account
                + ". Para ver as conquistas, abra as opções de um jogo de PlayStation 1 ou 2.", [
                { title: "Voltar", run: () => {} },
                { title: "Desconectar", url: "Apaga a chave guardada neste computador", run: () => core.disconnectAccount() }
            ])
            return
        }
        choice.open("Conectar ao RetroAchievements", "Opcional. Mostra aqui as conquistas da sua conta. "
            + "O SofaDeck usa seu nome de usuário e a chave de consulta do site, e nunca pede a sua senha.", [
            { title: "Nome de usuário", value: settings.accountName || "Digitar", run: () => core.typeAccountName() },
            { title: "Abrir o site para copiar a chave", url: "Entre na sua conta e copie a Web API Key", run: () => core.openAccountPage() },
            { title: "Colar a chave copiada", value: settings.accountKey ? "Pronta" : "", run: () => core.pasteAccountKey() },
            { title: "Digitar a chave", run: () => core.typeAccountKey() },
            { title: "Agora não", run: () => {} }
        ])
    }

    function closeSelected() {
        if (showingOpen && selectedItem)
            core.closeWindow(selectedItem.id)
    }

    function libraryOf(app, position) {
        const games = core.libraryGames(app.id)
        return {
            app: app,
            title: "Jogos do " + app.name,
            playable: games.length,
            position: position,
            items: games.concat([{ name: "Abrir o programa " + app.name, icon: app.icon, run: () => core.launch(app.id) }])
        }
    }

    function openLibrary(app, position) {
        const opened = libraryOf(app, position)
        if (!opened.playable) {
            core.launch(app.id)
            return
        }
        library = opened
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

    function quickActions(app) {
        const quick = core.quickEmulator(app.id)
        if (!quick.allowed || app.path)
            return []
        if (quick.present)
            return [{ title: "Tirar dos emuladores favoritos", run: () => change(() => core.setQuickEmulator(app.id, false, "")) }]
        return [{
            title: "Adicionar aos emuladores favoritos",
            run: () => quick.others.length ? replaceQuick(app, quick.others) : change(() => core.setQuickEmulator(app.id, true, ""))
        }]
    }

    function replaceQuick(app, others) {
        choice.open("Você já tem " + others.length + " emuladores favoritos", "Escolha qual sai para entrar o " + app.name,
            others.map(other => ({ title: other.name, run: () => change(() => core.setQuickEmulator(app.id, true, other.id)) })))
    }

    function pinActions(app) {
        if (core.settings.home_page === "nao")
            return []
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
        const first = [{ title: "Abrir", run: () => open(view.currentIndex) }].concat(app.achievements ? [{
            title: "Conquistas", value: app.achievements !== "retro" || core.settings.account ? "" : "Ligar",
            run: () => core.showAchievements(app.id, app.path || "")
        }] : []).concat(pinActions(app)).concat(quickActions(app))
        if (library || showingHome) {
            choice.open(app.name, app.detail || "", first)
            return
        }
        if (app.path) {
            choice.open(app.name, "Está na lista " + app.category, first.concat(showingEmulated ? [
                { title: "Ordenar jogos dos emuladores", run: () => chooseEmulatorSort() }
            ] : []).concat([
                { title: "Ordenar e filtrar", run: () => showSorting() },
                { title: "Ocultar a lista " + tab, run: () => change(() => core.setTabHidden(tab, true)) }
            ]))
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

    function searchRow(kind) {
        const search = searches[kind], listed = core.settings.programs[kind].listed
        return {
            name: search.title, title: search.title, icon: "input-gaming", url: search.url,
            value: listed ? listed + " na lista" : "Procurar", run: () => offerSearch(kind)
        }
    }

    function updateRow(emulator, state) {
        const working = state.state === "baixando" || state.state === "esperando"
        return {
            name: "Atualizar o " + emulator.name, title: emulator.name, icon: emulator.icon,
            url: working ? "Baixando a " + state.new + " em segundo plano" : (state.have.startsWith("versão") ? "V" + state.have.slice(1) : "Versão " + state.have),
            value: state.state === "baixando" ? state.percent + "%" : state.state === "esperando" ? "Trocando os arquivos" : state.state === "nova" ? "Atualizar" : "Atualizado",
            fresh: working || state.state === "nova",
            run: () => working ? updateBox.open("andamento", emulator.id) : state.state === "nova" ? updateBox.open("disponivel", emulator.id)
                : core.emulatorUpdates.look(emulator.id)
        }
    }

    function showNews(news) {
        choice.open("O que mudou na versão " + core.launcherUpdate.view.version, news.length ? "" : "Não consegui buscar a lista agora",
            news.length ? news.map(entry => ({
                title: entry.title, url: entry.items[0] || "",
                run: () => choice.open(entry.title, entry.items.map(item => "• " + item).join("\n"), [{ title: "Voltar", run: () => showNews(news) }])
            })) : [{ title: "Voltar", run: () => {} }])
    }

    function chooseNamed(title, setting, names) {
        choice.open(title, "", namedChoices(setting, names))
    }

    function chooseEmulatorSort() {
        choice.open("Ordem dos jogos dos emuladores", "", Object.keys(emulatorSortNames).map(value => ({
            title: emulatorSortNames[value],
            value: emulatorSort === value ? "Atual" : "",
            run: () => {
                core.choose("emulator_sort", value)
                select(0)
            }
        })))
    }

    function showSorting() {
        choice.open("Ordenar e filtrar", core.gameSections.length && core.settings.hasEmulatorGames
                ? "Vale para todas as listas. Os jogos dos emuladores têm uma ordem própria" : "Vale para todas as listas",
            namedChoices("sort", sortNames).concat(namedChoices("filter", filterNames)
                .map(item => Object.assign(item, { title: "Mostrar: " + item.title.toLowerCase() }))))
    }

    function offerSearch(kind) {
        const search = searches[kind]
        choice.open(search.title, "Com a sua permissão, o SofaDeck olha a lista de aplicativos e depois procura " + search.what
                    + " nas pastas deste computador, pelo nome dos programas. Nada é alterado nem enviado.", [
            { title: "Permitir e procurar", run: () => startSearch(kind, "") },
            { title: "Mostrar a pasta", url: "Procura só dentro da pasta que você escolher", run: () => browseFolders(kind, "") }
        ].concat(core.settings.programs[kind].saved ? [
            { title: "Esquecer o que foi encontrado", url: "Tira da lista, sem apagar nada do computador", run: () => core.forgetPrograms(kind) }
        ] : []).concat([{ title: "Agora não", run: () => {} }]))
    }

    function startSearch(kind, folder) {
        const started = core.searchPrograms(kind, folder)
        choice.open("Procurando…", started ? folder || "Olhando a lista de aplicativos e as pastas deste computador"
                    : "Uma busca já está em andamento", [{ title: "Continuar usando o SofaDeck", run: () => searching = "" }])
        searching = kind
    }

    function showFound(kind, found) {
        const search = searches[kind]
        const waiting = searching === kind && choice.visible
        searching = ""
        if (!waiting) {
            core.announceSearch(search.title, found.length, found.filter(program => program.new).length)
            return
        }
        if (!found.length) {
            choice.open("Não encontrei " + search.what, "Não apareceu na lista de aplicativos nem na busca. Você pode mostrar a pasta onde está instalado.", [
                { title: "Mostrar a pasta", run: () => browseFolders(kind, "") },
                { title: "Agora não", run: () => {} }
            ])
            return
        }
        if (kind === "emuladores" && core.settings.emulatorCount > 4) {
            choice.close()
            favorites.open(() => listFound(kind, found))
            return
        }
        listFound(kind, found)
    }

    function listFound(kind, found) {
        choice.open(searches[kind].found, "Já estão na sua lista", [
            { title: "Pronto", run: () => {} },
            { title: "Falta algum? Mostrar a pasta", run: () => browseFolders(kind, "") }
        ].concat(found.map(program => ({ title: program.name, url: program.detail, value: program.new ? "Novo" : "", run: () => {} }))))
    }

    function browseFolders(kind, folder) {
        const place = core.foldersIn(folder)
        const actions = folder ? [
            { title: "Procurar nesta pasta", run: () => startSearch(kind, folder) },
            { title: "Pasta anterior", run: () => browseFolders(kind, place.parent) }
        ] : []
        choice.open(place.name || "Onde está instalado?", folder || "Escolha a pasta. O SofaDeck só procura dentro dela.",
                    actions.concat(place.folders.map(found => ({ title: found.name, url: found.detail, run: () => browseFolders(kind, found.path) }))))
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

            KeyCap {
                id: previous
                anchors.verticalCenter: parent.verticalCenter
                text: core.labels.l1
                ink: Theme.muted
                letters: 22 * Theme.unit
                bare: true
            }

            Tabs {
                width: Math.min(natural, header.width - 2 * ((musicChip.visible ? musicChip.width : clock.width) + previous.width + 80 * Theme.unit))
                model: menu.groups.map(group => group.name)
                selected: menu.group
                following: true
                onChosen: position => menu.show(position)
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

        KeyCap {
            id: musicKey
            anchors { left: parent.left; leftMargin: 14 * Theme.unit; verticalCenter: parent.verticalCenter }
            text: core.labels.select
            plainSize: 38 * Theme.unit
            letters: 20 * Theme.unit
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
        visible: !menu.compact && !menu.circular && !menu.showingSettings
        anchors { left: parent.left; right: parent.right; top: header.bottom; topMargin: 72 * Theme.unit }
        anchors.leftMargin: -64 * Theme.unit
        anchors.rightMargin: -64 * Theme.unit
        items: visible ? menu.items : []
        onOpened: position => menu.open(position)
    }

    Row {
        id: sectionBar
        visible: menu.sections.length > 1
        anchors { horizontalCenter: parent.horizontalCenter; top: header.bottom; topMargin: 14 * Theme.unit }
        height: 56 * Theme.unit
        spacing: 28 * Theme.unit

        KeyCap {
            anchors.verticalCenter: parent.verticalCenter
            text: core.labels.l2 || ""
            ink: Theme.muted
            letters: 20 * Theme.unit
            bare: true
        }

        Tabs {
            width: natural
            model: menu.sections
            selected: menu.section
            onChosen: position => menu.showSection(position - menu.section)
        }

        KeyCap {
            anchors.verticalCenter: parent.verticalCenter
            text: core.labels.r2 || ""
            ink: Theme.muted
            letters: 20 * Theme.unit
            bare: true
        }
    }

    Row {
        id: platformBar

        readonly property var names: menu.showingHome ? menu.homeRows.map(row => row.name) : menu.platforms

        visible: menu.showingHome || (menu.grouped && menu.platforms.some(name => name))
        anchors { horizontalCenter: parent.horizontalCenter; top: menu.showingHome ? header.bottom : sectionBar.bottom; topMargin: (menu.showingHome ? 14 : 6) * Theme.unit }
        height: visible ? 56 * Theme.unit : 0
        spacing: 24 * Theme.unit

        Text {
            anchors.verticalCenter: parent.verticalCenter
            visible: platformBar.names.length > 1
            text: "▲▼"
            color: Theme.muted
            font.pixelSize: 18 * Theme.unit
        }

        Tabs {
            width: natural
            model: platformBar.names
            selected: menu.showingHome ? menu.row : menu.platform
            onChosen: position => menu.showingHome ? menu.moveRow(position - menu.row) : menu.showPlatform(position - menu.platform)
        }
    }

    Carousel {
        id: carousel
        visible: menu.circular
        anchors { left: parent.left; right: parent.right; top: platformBar.bottom; bottom: caption.top }
        anchors.leftMargin: -64 * Theme.unit
        anchors.rightMargin: -64 * Theme.unit
        anchors.topMargin: 24 * Theme.unit
        anchors.bottomMargin: 28 * Theme.unit
        items: menu.circular ? menu.items : []
        onOpened: position => menu.open(position)
    }

    Column {
        id: caption
        visible: !menu.compact && !menu.showingSettings
        anchors { horizontalCenter: parent.horizontalCenter; bottom: actions.top; bottomMargin: 40 * Theme.unit }
        width: parent.width * 0.8
        spacing: 10 * Theme.unit

        Row {
            visible: consolePill.shown || achievementPill.shown
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 12 * Theme.unit

            Rectangle {
                id: consolePill
                readonly property bool shown: menu.circular && consoleName.text !== ""
                visible: shown
                width: consoleName.implicitWidth + 40 * Theme.unit
                height: 44 * Theme.unit
                radius: height / 2
                color: "#d9272e39"

                Text {
                    id: consoleName
                    anchors.centerIn: parent
                    text: menu.selectedItem && menu.selectedItem.console ? (menu.grouped ? "Jogos do " : "") + menu.selectedItem.console : ""
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 24 * Theme.unit
                    font.weight: Font.DemiBold
                }
            }

            Rectangle {
                id: achievementPill

                readonly property var summary: core.achievementSummary
                readonly property bool shown: menu.selectedKey !== "" && summary.key === menu.selectedKey

                visible: shown
                width: achievementCount.implicitWidth + 40 * Theme.unit
                height: 44 * Theme.unit
                radius: height / 2
                color: "#d9272e39"

                Row {
                    id: achievementCount
                    anchors.centerIn: parent
                    spacing: 14 * Theme.unit

                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: 96 * Theme.unit
                        height: 8 * Theme.unit
                        radius: height / 2
                        color: "#4d5666"

                        Rectangle {
                            width: achievementPill.shown ? parent.width * achievementPill.summary.earned / achievementPill.summary.total : 0
                            height: parent.height
                            radius: height / 2
                            color: "#e0b058"
                        }
                    }

                    Text {
                        text: achievementPill.shown ? achievementPill.summary.earned + " de " + achievementPill.summary.total + " conquistas" : ""
                        color: Theme.text
                        font.pixelSize: 24 * Theme.unit
                        font.weight: Font.DemiBold
                    }
                }
            }
        }

        Image {
            id: logo
            visible: status === Image.Ready && !menu.circular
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
            font.pixelSize: (menu.circular ? 52 : 72) * Theme.unit
            horizontalAlignment: Text.AlignHCenter
            font.weight: Font.Bold
            wrapMode: Text.Wrap
            maximumLineCount: menu.circular ? 1 : 2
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
        anchors { horizontalCenter: parent.horizontalCenter; top: sectionBar.bottom; bottom: actions.top; topMargin: 30 * Theme.unit; bottomMargin: 40 * Theme.unit }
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
                update: core.emulatorUpdates.states[cell.modelData.id] || null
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
                : menu.selectedItem && menu.selectedItem.favorites ? "Escolher" : menu.selectedItem && (menu.selectedItem.path || menu.selectedItem.category === "Jogos") ? "Jogar" : "Abrir"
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

    UpdateBox {
        id: updateBox
        anchors.fill: parent
    }

    Timer {
        interval: 400
        running: menu.visible && !menu.covered && core.view === "menu" && core.launcherUpdate.view.phase !== ""
        onTriggered: updateBox.open("launcher", "")
    }

    Timer {
        interval: 400
        running: menu.visible && !menu.covered && core.view === "menu" && core.emulatorUpdates.failure !== ""
        onTriggered: updateBox.open("falha", core.emulatorUpdates.failure)
    }

    Connections {
        target: core.emulatorUpdates

        function onAsked(id, kind) {
            updateBox.open(kind, id)
        }
    }

    Connections {
        target: core.launcherUpdate

        function onNewsReady(news) {
            menu.showNews(news)
        }
    }

    FavoritePicker {
        id: favorites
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

    Achievements {
        id: achievements
        anchors.fill: parent
    }

    CoverOffer {
        id: coverOffer
        anchors.fill: parent
    }

    Consent {
        id: consent
        anchors.fill: parent
    }

    Capture { anchors.fill: parent }
}
