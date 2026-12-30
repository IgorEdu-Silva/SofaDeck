import QtQuick

Item {
    id: opening

    property bool running: false
    readonly property var items: core.openingItems
    readonly property real sofaSize: 860 * Theme.unit
    readonly property real step: sofaSize / 96
    readonly property real iconSize: 12.4 * step
    readonly property real seat: 60.5 * step
    readonly property var places: [29.8, 66.2, items.length === 3 ? 48 : 41.2, 54.8]
    readonly property int wait: 200
    readonly property int interval: 140
    readonly property int fall: 520

    onRunningChanged: if (running) show.start()

    Rectangle {
        anchors.fill: parent
        color: Theme.base

        MouseArea {
            anchors.fill: parent
            onClicked: core.finishOpening()
        }
    }

    component Drawing: Image {
        anchors.fill: parent
        sourceSize: Qt.size(width, height)
    }

    component Falling: Item {
        id: falling

        property int order: 0
        property real rest: 0
        property real tilt: 0
        property real missing: 1

        y: rest - missing * (sofa.y + rest + 1.6 * height)
        rotation: tilt * (1 + 5 * missing)

        SequentialAnimation {
            running: opening.running
            PauseAnimation { duration: opening.wait + falling.order * opening.interval }
            NumberAnimation { target: falling; property: "missing"; from: 1; to: 0; duration: opening.fall; easing.type: Easing.OutBounce }
        }

        SequentialAnimation {
            running: opening.running
            PauseAnimation { duration: opening.wait + falling.order * opening.interval + opening.fall * 0.36 }
            ScriptAction { script: impact.restart() }
        }
    }

    Item {
        id: sofa

        property real press: 0

        anchors { centerIn: parent; verticalCenterOffset: -70 * Theme.unit }
        width: opening.sofaSize
        height: width
        transform: Scale {
            origin { x: sofa.width / 2; y: 83 * opening.step }
            yScale: 1 - 0.035 * sofa.press
            xScale: 1 + 0.012 * sofa.press
        }

        Drawing { source: "../abertura/encosto.svg" }

        Drawing {
            id: controls
            source: "../abertura/botoes.svg"
            opacity: 0
        }

        Item {
            id: pile
            anchors.fill: parent
            transformOrigin: Item.Center

            Falling {
                width: 23 * opening.step
                height: width * 64 / 96
                x: (parent.width - width) / 2
                rest: opening.seat - height
                tilt: -4

                Drawing { source: "../abertura/controle.svg" }
            }

            Repeater {
                model: opening.items

                Falling {
                    id: item

                    required property int index
                    required property var modelData
                    readonly property color tint: iconColors.of(modelData.icon)

                    order: index + 1
                    width: opening.iconSize
                    height: art.status === Image.Ready ? Math.min(width * 1.4, width * art.implicitHeight / art.implicitWidth) : width
                    x: opening.places[index] * opening.step - width / 2
                    rest: opening.seat - height - (index < 2 ? 0 : 14.4 * opening.step)
                    tilt: [-5, 6, 4, -4][index]

                    Rectangle {
                        anchors.fill: parent
                        visible: art.status !== Image.Ready
                        radius: 22 * Theme.unit
                        color: Theme.blend(Theme.surface, item.tint, 0.3)

                        Image {
                            anchors.centerIn: parent
                            width: parent.width * 0.6
                            height: width
                            sourceSize: Qt.size(width, height)
                            fillMode: Image.PreserveAspectFit
                            source: "image://icone/" + encodeURIComponent(item.modelData.icon || "application-x-executable")
                        }
                    }

                    Image {
                        id: art
                        anchors.fill: parent
                        asynchronous: true
                        sourceSize.width: opening.iconSize
                        fillMode: Image.PreserveAspectFit
                        source: item.modelData.cover || ""
                    }
                }
            }
        }

        Drawing { source: "../abertura/assento.svg" }
    }

    Text {
        id: title
        anchors { horizontalCenter: parent.horizontalCenter; top: sofa.top; topMargin: 90 * opening.step }
        text: "SofaDeck"
        color: Theme.text
        opacity: 0
        font.pixelSize: 84 * Theme.unit
        font.weight: Font.Bold
    }

    SequentialAnimation {
        id: impact
        NumberAnimation { target: sofa; property: "press"; to: 1; duration: 60; easing.type: Easing.OutQuad }
        NumberAnimation { target: sofa; property: "press"; to: 0; duration: 240; easing.type: Easing.OutBack }
    }

    SequentialAnimation {
        id: show

        PauseAnimation { duration: opening.wait + opening.items.length * opening.interval + opening.fall + 100 }
        ParallelAnimation {
            NumberAnimation { target: pile; property: "scale"; to: 0.5; duration: 240; easing.type: Easing.InBack }
            NumberAnimation { target: pile; property: "opacity"; to: 0; duration: 240; easing.type: Easing.InQuad }
            SequentialAnimation {
                PauseAnimation { duration: 140 }
                ParallelAnimation {
                    NumberAnimation { target: controls; property: "opacity"; to: 1; duration: 200 }
                    NumberAnimation { target: title; property: "opacity"; to: 1; duration: 200 }
                }
            }
        }
        PauseAnimation { duration: 380 }
        ScriptAction { script: core.finishOpening() }
    }
}
