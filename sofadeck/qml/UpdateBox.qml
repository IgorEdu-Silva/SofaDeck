import QtQuick

Item {
    id: box

    property string kind: ""
    property string appId: ""
    readonly property var launcher: core.launcherUpdate.view
    readonly property var state: core.emulatorUpdates.states[appId] || ({ state: "", have: "", new: "", size: 0, percent: 0, done: 0, reason: "" })
    readonly property string appName: {
        const found = core.emulatorUpdates.emulators.find(emulator => emulator.id === appId)
        return found ? found.name : ""
    }
    readonly property bool busy: kind === "launcher" && (launcher.phase === "baixando" || launcher.phase === "instalando")
    readonly property var content: kind === "launcher" ? launcherContent() : kind === "" ? emptyContent : emulatorContent()
    readonly property var emptyContent: ({ title: "", detail: "", news: [], rows: [] })

    visible: kind !== ""

    onContentChanged: rows.currentIndex = Math.max(0, Math.min(rows.currentIndex, content.rows.length - 1))
    onStateChanged: {
        if (kind === "ocupado" && state.state !== "baixando" && state.state !== "esperando")
            kind = ""
    }
    onLauncherChanged: {
        if (kind === "launcher" && launcher.phase === "")
            kind = ""
    }

    function open(name, id) {
        kind = name
        appId = id
        rows.currentIndex = 0
    }

    function close() {
        kind = ""
    }

    function sizeText(size) {
        return size ? " · " + size + " MB" : ""
    }

    function launcherContent() {
        switch (launcher.phase) {
        case "nova": return {
            title: "Nova versão do SofaDeck",
            detail: "Você tem a " + launcher.version + " · a nova é a " + launcher.new + sizeText(launcher.size),
            news: launcher.news,
            rows: [
                { title: "Atualizar agora", detail: "Fecha e abre de novo sozinho", run: () => core.launcherUpdate.start() },
                { title: "Depois", detail: "Pergunta na próxima vez que abrir", run: () => core.launcherUpdate.later() },
                { title: "Pular esta versão", detail: "Só avisa quando sair outra", run: () => core.launcherUpdate.skip() }
            ]
        }
        case "baixando": return { title: "Baixando o SofaDeck " + launcher.new, detail: "Não desligue o computador", news: [], rows: [] }
        case "instalando": return { title: "Instalando o SofaDeck " + launcher.new, detail: "Ele fecha e abre de novo sozinho", news: [], rows: [] }
        case "falha": return {
            title: "Não foi possível atualizar", detail: launcher.reason + ". Nada foi mudado", news: [],
            rows: [
                { title: "Tentar de novo", detail: "", run: () => core.launcherUpdate.start() },
                { title: "Continuar na versão atual", detail: "", run: () => core.launcherUpdate.later() }
            ]
        }
        case "modificado": return {
            title: "Este SofaDeck foi modificado",
            detail: "Há arquivos alterados na pasta de instalação. Para não apagar o seu trabalho, a atualização automática não mexe nela", news: [],
            rows: [{ title: "Entendi", detail: "", run: () => core.launcherUpdate.later() }]
        }
        }
        return emptyContent
    }

    function emulatorContent() {
        const id = appId
        switch (kind) {
        case "emulador": return {
            title: "Nova versão do " + appName, detail: "Você tem a " + state.have + " · a nova é a " + state.new + sizeText(state.size), news: [],
            rows: [
                { title: "Atualizar em segundo plano", detail: "Aviso quando ficar pronto", run: () => finish(() => core.emulatorUpdates.start(id)) },
                { title: "Abrir sem atualizar", detail: "Pergunta na próxima vez", run: () => finish(() => core.emulatorUpdates.openAnyway()) },
                { title: "Pular esta versão", detail: "Só avisa quando sair outra", run: () => finish(() => {
                    core.emulatorUpdates.skip(id)
                    core.emulatorUpdates.openAnyway()
                }) }
            ]
        }
        case "disponivel": return {
            title: "Nova versão do " + appName, detail: "Você tem a " + state.have + " · a nova é a " + state.new + sizeText(state.size), news: [],
            rows: [
                { title: "Atualizar em segundo plano", detail: "Aviso quando ficar pronto", run: () => finish(() => core.emulatorUpdates.start(id)) },
                { title: "Depois", detail: "", run: () => close() },
                { title: "Pular esta versão", detail: "Só avisa quando sair outra", run: () => finish(() => core.emulatorUpdates.skip(id)) }
            ]
        }
        case "ocupado": return {
            title: "O " + appName + " está sendo atualizado",
            detail: state.state === "esperando" ? "O download terminou. Falta trocar os arquivos, com o emulador fechado"
                : state.percent + "% · " + state.done + " de " + state.size + " MB",
            news: [],
            rows: [
                { title: "Avisar quando terminar", detail: "Continua em segundo plano", run: () => close() },
                { title: "Cancelar e abrir a versão atual", detail: "A " + state.have + " continua inteira", run: () => finish(() => core.emulatorUpdates.cancelAndOpen(id)) }
            ]
        }
        case "andamento": return {
            title: "O " + appName + " está sendo atualizado",
            detail: state.state === "esperando" ? "O download terminou. Falta trocar os arquivos, com o emulador fechado"
                : state.percent + "% · " + state.done + " de " + state.size + " MB",
            news: [],
            rows: [
                { title: "Avisar quando terminar", detail: "Continua em segundo plano", run: () => close() },
                { title: "Cancelar a atualização", detail: "A " + state.have + " continua inteira", run: () => finish(() => core.emulatorUpdates.cancel(id)) }
            ]
        }
        case "falha": return {
            title: "Não foi possível atualizar o " + appName, detail: state.reason + ". A " + state.have + " continua funcionando", news: [],
            rows: [
                { title: "Tentar de novo", detail: "", run: () => finish(() => core.emulatorUpdates.start(id)) },
                { title: "Continuar na versão atual", detail: "", run: () => finish(() => core.emulatorUpdates.forgetFailure(id)) }
            ]
        }
        }
        return emptyContent
    }

    function finish(action) {
        close()
        action()
    }

    function act(name) {
        switch (name) {
        case "up": rows.decrementCurrentIndex(); break
        case "down": rows.incrementCurrentIndex(); break
        case "confirm": if (content.rows.length) content.rows[rows.currentIndex].run(); break
        case "back": leave(); break
        }
    }

    function leave() {
        if (kind !== "launcher") {
            const failed = kind === "falha"
            const id = appId
            close()
            if (failed)
                core.emulatorUpdates.forgetFailure(id)
        } else if (launcher.phase === "baixando") {
            core.launcherUpdate.cancel()
        } else if (launcher.phase !== "instalando") {
            core.launcherUpdate.later()
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#d9080a0e"

        MouseArea { anchors.fill: parent }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, 1080 * Theme.unit)
        height: column.implicitHeight + 104 * Theme.unit
        radius: 36 * Theme.unit
        color: Theme.surface

        Column {
            id: column
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 52 * Theme.unit }
            spacing: 18 * Theme.unit

            Text {
                width: parent.width
                text: box.content.title
                textFormat: Text.PlainText
                color: Theme.text
                font { pixelSize: 42 * Theme.unit; weight: Font.Bold }
                wrapMode: Text.Wrap
            }

            Text {
                width: parent.width
                text: box.content.detail
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 26 * Theme.unit
                wrapMode: Text.Wrap
            }

            Column {
                width: parent.width
                visible: box.content.news.length > 0
                spacing: 10 * Theme.unit

                Repeater {
                    model: box.content.news

                    Row {
                        id: item

                        required property string modelData

                        width: parent.width
                        spacing: 18 * Theme.unit

                        Rectangle {
                            y: 13 * Theme.unit
                            width: 9 * Theme.unit
                            height: width
                            radius: width / 2
                            color: Theme.fresh
                        }

                        Text {
                            width: item.width - 27 * Theme.unit
                            text: item.modelData
                            textFormat: Text.PlainText
                            color: Theme.text
                            font.pixelSize: 26 * Theme.unit
                            wrapMode: Text.Wrap
                        }
                    }
                }
            }

            Rectangle {
                visible: box.busy
                width: parent.width
                height: 14 * Theme.unit
                radius: height / 2
                color: Theme.raised

                Rectangle {
                    width: parent.width * (box.launcher.phase === "instalando" ? 1 : box.launcher.percent / 100)
                    height: parent.height
                    radius: height / 2
                    color: Theme.text
                }
            }

            Text {
                width: parent.width
                visible: box.busy && box.launcher.phase === "baixando"
                text: (box.launcher.size ? box.launcher.done + " de " + box.launcher.size + " MB" : box.launcher.percent + "%")
                    + " · se a internet cair, a versão atual continua funcionando"
                color: Theme.muted
                font.pixelSize: 23 * Theme.unit
                wrapMode: Text.Wrap
            }

            ListView {
                id: rows
                width: parent.width
                height: contentHeight
                visible: count > 0
                interactive: false
                spacing: 6 * Theme.unit
                model: box.content.rows.length

                delegate: Rectangle {
                    id: row

                    required property int index
                    readonly property var entry: box.content.rows[index] || ({ title: "", detail: "" })
                    readonly property bool active: ListView.isCurrentItem

                    width: rows.width
                    height: 84 * Theme.unit
                    radius: 20 * Theme.unit
                    color: active ? Theme.accent : "transparent"

                    Text {
                        id: rowTitle
                        anchors { left: parent.left; leftMargin: 30 * Theme.unit; verticalCenter: parent.verticalCenter }
                        text: row.entry.title
                        color: row.active ? Theme.accentText : Theme.text
                        font { pixelSize: 28 * Theme.unit; weight: row.active ? Font.DemiBold : Font.Normal }
                    }

                    Text {
                        anchors { left: rowTitle.right; leftMargin: 24 * Theme.unit; right: parent.right; rightMargin: 30 * Theme.unit; verticalCenter: parent.verticalCenter }
                        text: row.entry.detail
                        textFormat: Text.PlainText
                        color: row.active ? "#4a5160" : Theme.muted
                        font.pixelSize: 23 * Theme.unit
                        horizontalAlignment: Text.AlignRight
                        elide: Text.ElideRight
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: row.entry.run()
                    }
                }
            }

            Hints {
                visible: box.launcher.phase !== "instalando" || !box.busy
                items: box.busy ? [[core.labels.back, "Cancelar"]] : [[core.labels.confirm, "Escolher"], [core.labels.back, "Voltar"]]
            }
        }
    }

}
