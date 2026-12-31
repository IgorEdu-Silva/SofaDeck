import QtQuick
import QtQuick.Effects

Window {
    id: root

    readonly property var pages: ({ "menu": menu, "teclado": keyboard, "carregando": loading, "streaming": streaming.view.television ? television : catalogue, "musica": songs, "console": emulator, "pausa": gamePause, "fechar": closeQuestion })
    readonly property bool open: core.view !== "" && !core.leaving
    property string shownView: "menu"
    property string askedOver: ""
    readonly property var area: core.area
    readonly property int hiddenFromTaskbar: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    readonly property int overlay: hiddenFromTaskbar | Qt.WindowStaysOnTopHint

    component Page: Item {
        property bool current: false

        anchors { fill: parent; margins: 64 * Theme.unit }
        opacity: current ? 1 : 0
        visible: opacity > 0

        Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.InOutQuad } }
    }

    title: "SofaDeck"
    visible: open || stage.opacity > 0
    onVisibleChanged: {
        if (visible)
            raise()
        else if (!core.leaving)
            core.interfaceHidden()
    }
    color: "transparent"
    flags: overlay
    x: area.x
    y: area.y
    width: area.width
    height: area.height

    Binding {
        target: Theme
        property: "unit"
        value: Math.max(0.4, Math.min(root.width / 1920, root.height / 1080) * core.settings.scale)
    }

    Connections {
        target: core

        function onAction(name) {
            if (core.opening) {
                core.finishOpening()
                return
            }
            if (introduction.shown) {
                introduction.act(name)
                return
            }
            const page = root.pages[core.view]
            if (page)
                page.act(name)
        }

        function onViewChanged() {
            const previous = root.shownView
            if (core.view !== "")
                root.shownView = core.view
            if (previous === "fechar" && core.view === root.askedOver)
                return
            if (core.view === "fechar") {
                root.askedOver = core.closeQuestion.overGame ? "" : previous
                closeQuestion.reset()
            } else if (core.view === "carregando")
                loading.start()
            else if (core.view === "teclado")
                keyboard.reset()
            else if (core.view === "menu")
                menu.reset()
            else if (core.view === "console" && previous !== "teclado")
                emulator.reset()
            else if (core.view === "pausa")
                gamePause.reset()
        }

        function onToast(icon, title, detail) {
            notice.show(icon, title, detail)
        }

        function onHint(icon, title, detail) {
            notice.show(icon, title, detail, 6000)
        }
    }

    Item {
        id: stage

        anchors.fill: parent
        opacity: 0
        scale: 1.04

        states: State {
            name: "aberto"
            when: root.open
            PropertyChanges { stage { opacity: 1; scale: 1 } }
        }

        transitions: [
            Transition {
                to: "aberto"
                NumberAnimation { properties: "opacity,scale"; duration: 380; easing.type: Easing.OutCubic }
            },
            Transition {
                from: "aberto"
                NumberAnimation { properties: "opacity,scale"; duration: 320; easing.type: Easing.InOutQuad }
            }
        ]

        Rectangle {
            anchors.fill: parent
            color: Theme.background
            opacity: root.shownView === "pausa" || (root.shownView === "fechar" && core.closeQuestion.overGame) ? 0 : root.shownView === "teclado" ? 0.9 : 1
        }

        Item {
            anchors.fill: parent
            opacity: opening.opacity < 1 ? 1 : 0
            layer.enabled: introduction.opacity > 0
            layer.effect: MultiEffect {
                blurEnabled: true
                blur: introduction.opacity
                blurMax: 64
                autoPaddingEnabled: false
            }

            Page { current: root.shownView === "menu"; Menu { id: menu; anchors.fill: parent } }
            Page { current: root.shownView === "streaming" && !streaming.view.television; Streaming { id: catalogue; anchors.fill: parent } }
            Page { current: root.shownView === "streaming" && streaming.view.television === true; Tv { id: television } }
            Page { current: root.shownView === "musica"; Music { id: songs; anchors.fill: parent } }
            Page { current: root.shownView === "console"; Console { id: emulator; anchors.fill: parent } }
            Page { current: root.shownView === "pausa"; ConsolePause { id: gamePause; anchors.fill: parent } }
            Page { current: root.shownView === "fechar"; CloseQuestion { id: closeQuestion; anchors.fill: parent } }
            Page { current: root.shownView === "teclado"; Keyboard { id: keyboard; anchors.fill: parent } }
            Page {
                id: loadingPage
                current: root.shownView === "carregando"
                Loading { id: loading; anchors.fill: parent; running: loadingPage.visible && root.visible }
            }
        }

        Introduction {
            id: introduction
            anchors.fill: parent
            shown: core.introducing && !core.opening && root.shownView === "menu"
        }

        Loader {
            id: opening
            anchors.fill: parent
            active: core.opening || opacity > 0
            opacity: core.opening ? 1 : 0
            sourceComponent: Opening { running: core.opening && root.open }

            Behavior on opacity { NumberAnimation { duration: 260; easing.type: Easing.InOutQuad } }
        }
    }

    Window {
        transientParent: null
        visible: !core.inTray || backdrop.opacity > 0
        color: "transparent"
        flags: root.hiddenFromTaskbar | Qt.WindowTransparentForInput | Qt.WindowStaysOnBottomHint
        x: root.area.x
        y: root.area.y
        width: root.area.width
        height: root.area.height

        Rectangle {
            id: backdrop
            anchors.fill: parent
            color: Theme.base
            opacity: core.leaving || core.inTray ? 0 : 1

            Behavior on opacity { NumberAnimation { duration: 320 } }
        }
    }

    Window {
        id: player

        readonly property bool wanted: core.view === "" && streaming.playing.shown === true && !streaming.playing.television

        transientParent: null
        visible: wanted || playerBar.opacity > 0
        color: "transparent"
        flags: root.overlay | Qt.WindowTransparentForInput
        width: Math.min(root.width * 0.8, 1500 * Theme.unit)
        height: (playerBar.controlled ? 190 : 160) * Theme.unit
        x: root.area.x + (root.area.width - width) / 2
        y: root.area.y + root.area.height - height - 40 * Theme.unit
        onVisibleChanged: if (visible) raise()

        PlayerBar {
            id: playerBar
            anchors.fill: parent
            opacity: player.wanted ? 1 : 0

            Behavior on opacity { NumberAnimation { duration: 200 } }
        }
    }

    Window {
        id: televisionWindow

        readonly property bool wanted: core.view === "" && streaming.playing.shown === true && streaming.playing.television === true

        transientParent: null
        visible: wanted || televisionPlayer.opacity > 0
        color: "transparent"
        flags: root.overlay | Qt.WindowTransparentForInput
        x: root.area.x
        y: root.area.y
        width: root.area.width
        height: root.area.height
        onVisibleChanged: if (visible) raise()

        TvPlayer {
            id: televisionPlayer
            anchors.fill: parent
            opacity: televisionWindow.wanted ? 1 : 0

            Behavior on opacity { NumberAnimation { duration: 200 } }
        }
    }

    Window {
        id: signInWindow

        readonly property bool wanted: core.view === "" && Boolean(streaming.guide.service)

        transientParent: null
        visible: wanted
        color: "transparent"
        flags: root.overlay | Qt.WindowTransparentForInput
        width: Math.min(root.area.width - 80 * Theme.unit, 1720 * Theme.unit)
        height: 224 * Theme.unit
        x: root.area.x + (root.area.width - width) / 2
        y: root.area.y + root.area.height - height - 32 * Theme.unit
        onVisibleChanged: if (visible) raise()

        SignInGuide { anchors.fill: parent }
    }

    Window {
        id: toast

        transientParent: null
        visible: notice.shown || notice.present
        color: "transparent"
        flags: root.overlay | Qt.WindowTransparentForInput
        width: 1000 * Theme.unit
        height: 140 * Theme.unit
        x: root.area.x + root.area.width - width - 48 * Theme.unit
        y: root.area.y + 48 * Theme.unit
        onVisibleChanged: if (visible) raise()

        Notice {
            id: notice
            anchors.fill: parent
        }
    }
}
