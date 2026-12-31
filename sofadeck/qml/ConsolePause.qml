import QtQuick

Item {
    id: page

    readonly property var hub: core.console
    readonly property var info: hub.pauseInfo
    property var slots: []
    property string slotMode: ""
    property int slot: 0
    readonly property int columns: 5

    function reset() {
        slotMode = ""
        menu.first()
    }

    function act(name) {
        if (slotMode !== "") {
            actSlots(name)
            return
        }
        switch (name) {
        case "up": menu.move(-1); break
        case "down": menu.move(1); break
        case "confirm": run(menu.currentIndex); break
        case "back": core.continueGame(); break
        }
    }

    function run(position) {
        const row = info.rows[position]
        if (!row)
            return
        if (row.action === "salvar" || row.action === "carregar") {
            slots = hub.slots()
            slot = 0
            slotMode = row.action
            return
        }
        hub.act(row.action, row.number === undefined ? 0 : row.number)
    }

    function actSlots(name) {
        const step = { left: -1, right: 1, up: -columns, down: columns }[name] || 0
        if (slot + step >= 0 && slot + step < slots.length)
            slot += step
        if (name === "back")
            slotMode = ""
        if (name === "confirm")
            useSlot(slot)
    }

    function useSlot(position) {
        const chosen = slots[position]
        if (chosen && (slotMode === "salvar" || chosen.when !== ""))
            hub.use_slot(chosen.slot, slotMode === "carregar")
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: page.slotMode === "" ? "#80000000" : "#f20f1217"
    }

    Rectangle {
        visible: page.slotMode === ""
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: -64 * Theme.unit }
        width: 640 * Theme.unit
        color: "#f20f1217"

        Text {
            id: title
            anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 64 * Theme.unit; rightMargin: 40 * Theme.unit; topMargin: 70 * Theme.unit }
            text: page.info.name
            textFormat: Text.PlainText
            color: Theme.text
            font { pixelSize: 42 * Theme.unit; weight: Font.Bold }
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Text {
            id: detail
            anchors { left: title.left; right: title.right; top: title.bottom; topMargin: 8 * Theme.unit }
            text: page.info.detail
            textFormat: Text.PlainText
            color: Theme.muted
            font.pixelSize: 25 * Theme.unit
        }

        ConsoleRows {
            id: menu
            anchors { left: parent.left; right: parent.right; top: detail.bottom; bottom: parent.bottom }
            anchors { leftMargin: 36 * Theme.unit; rightMargin: 36 * Theme.unit; topMargin: 30 * Theme.unit; bottomMargin: 40 * Theme.unit }
            rows: page.info.rows
            clear: true
            onChosen: position => page.run(position)
        }
    }

    Text {
        id: slotTitle
        visible: page.slotMode !== ""
        anchors { left: parent.left; top: parent.top; topMargin: 16 * Theme.unit }
        text: page.slotMode === "carregar" ? "Carregar estado" : "Salvar estado"
        color: Theme.text
        font { pixelSize: 52 * Theme.unit; weight: Font.Bold }
    }

    Grid {
        visible: page.slotMode !== ""
        anchors { left: parent.left; right: parent.right; top: slotTitle.bottom; topMargin: 60 * Theme.unit }
        columns: page.columns
        spacing: 28 * Theme.unit

        Repeater {
            model: page.slots

            Rectangle {
                id: place
                required property int index
                required property var modelData
                readonly property bool active: index === page.slot
                readonly property bool free: modelData.when === ""

                width: (page.width - 28 * Theme.unit * (page.columns - 1)) / page.columns
                height: 220 * Theme.unit
                radius: 20 * Theme.unit
                color: free ? "#8c1b2028" : Theme.raised

                Rectangle {
                    anchors { fill: parent; margins: -10 * Theme.unit }
                    visible: place.active
                    radius: 28 * Theme.unit
                    color: "transparent"
                    border { width: 5 * Theme.unit; color: Theme.text }
                }

                Column {
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 26 * Theme.unit }
                    spacing: 8 * Theme.unit

                    Text {
                        text: place.modelData.title
                        color: Theme.text
                        font { pixelSize: 30 * Theme.unit; weight: Font.DemiBold }
                    }

                    Text {
                        width: parent.width
                        text: place.modelData.when || "Nada salvo"
                        color: Theme.muted
                        font.pixelSize: 23 * Theme.unit
                        elide: Text.ElideRight
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        page.slot = place.index
                        page.useSlot(place.index)
                    }
                }
            }
        }
    }

    Hints {
        anchors { left: parent.left; bottom: parent.bottom }
        visible: page.slotMode !== ""
        items: [[core.labels.confirm, page.slotMode === "carregar" ? "Carregar" : "Salvar aqui"], [core.labels.back, "Voltar"]]
    }
}
