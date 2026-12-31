import QtQuick
import QtQuick.Effects
import org.kde.layershell as LayerShell

Window {
    id: root

    readonly property var pages: ({ "menu": menu, "teclado": keyboard, "carregando": loading, "streaming": streaming.view.television ? television : catalogue, "musica": songs, "console": emulator, "pausa": gamePause, "fechar": closeQuestion })
    readonly property bool open: core.view !== "" && !core.leaving
    property string shownView: "menu"
    property string askedOver: ""
    property bool moving: false

    component Page: Item {
        property bool current: false

        anchors { fill: parent; margins: 64 * Theme.unit }
        opacity: current ? 1 : 0
        visible: opacity > 0

        Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.InOutQuad } }
    }

    title: "SofaDeck"
    visible: !moving && (open || stage.opacity > 0)
    onVisibleChanged: if (!visible && !moving && !core.leaving) core.interfaceHidden()
    color: "transparent"
    width: Screen.width
    height: Screen.height

    LayerShell.Window.scope: "sofadeck"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
        | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.screen: core.screen
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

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

        function onScreenChanged() {
            root.moving = true
            settled.restart()
        }

        function onToast(icon, title, detail) {
            notice.show(icon, title, detail)
        }

        function onHint(icon, title, detail) {
            notice.show(icon, title, detail, 6000)
        }
    }

    Timer {
        id: settled
        interval: 60
        onTriggered: root.moving = false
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
        visible: !root.moving && (!core.inTray || backdrop.opacity > 0)
        color: "transparent"
        width: Screen.width
        height: Screen.height

        LayerShell.Window.scope: "sofadeck-fundo"
        LayerShell.Window.layer: LayerShell.Window.LayerBottom
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
            | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.screen: core.screen
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false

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
        visible: !root.moving && (wanted || playerBar.opacity > 0)
        color: "transparent"
        flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        width: Math.min(root.width * 0.8, 1500 * Theme.unit)
        height: (playerBar.controlled ? 190 : 160) * Theme.unit

        LayerShell.Window.scope: "sofadeck-video"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
        LayerShell.Window.margins.bottom: 40 * Theme.unit
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.screen: core.screen
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false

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
        visible: !root.moving && (wanted || televisionPlayer.opacity > 0)
        color: "transparent"
        flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        width: Screen.width
        height: Screen.height

        LayerShell.Window.scope: "sofadeck-video"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
            | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.screen: core.screen
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false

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
        visible: !root.moving && wanted
        color: "transparent"
        flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        width: Math.min(root.width - 80 * Theme.unit, 1720 * Theme.unit)
        height: 224 * Theme.unit

        LayerShell.Window.scope: "sofadeck-aviso"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
        LayerShell.Window.margins.bottom: 32 * Theme.unit
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.screen: core.screen
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false

        SignInGuide { anchors.fill: parent }
    }

    Window {
        id: toast

        transientParent: null
        visible: !root.moving && (notice.shown || notice.present)
        color: "transparent"
        flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        width: 1000 * Theme.unit
        height: 140 * Theme.unit

        LayerShell.Window.scope: "sofadeck-aviso"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
        LayerShell.Window.margins.top: 48 * Theme.unit
        LayerShell.Window.margins.right: 48 * Theme.unit
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.screen: core.screen
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false

        Notice {
            id: notice
            anchors.fill: parent
        }
    }
}
