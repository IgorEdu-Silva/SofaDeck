import QtQuick

Item {
    id: panel

    visible: false

    function act(name) {
        switch (name) {
        case "left":
        case "l1": music.previous(); break
        case "right":
        case "r1": music.next(); break
        case "confirm":
        case "west": music.toggle(); break
        case "north":
            visible = false
            core.openMusic()
            break
        case "back":
        case "select": visible = false; break
        }
    }

    Rectangle {
        anchors { fill: parent; margins: -64 * Theme.unit }
        color: "#b3080a0e"

        MouseArea {
            anchors.fill: parent
            onClicked: panel.visible = false
        }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, 1160 * Theme.unit)
        height: 270 * Theme.unit
        radius: 32 * Theme.unit
        color: Theme.surface

        MouseArea { anchors.fill: parent }

        NowPlaying {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 * Theme.unit }
            color: "transparent"
        }

        Hints {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 32 * Theme.unit }
            items: [["◀", "Anterior"], [core.labels.confirm, music.now.playing ? "Pausar" : "Continuar"], ["▶", "Próxima"],
                [core.labels.north, "Playlists"], [core.labels.back, "Voltar"]]
        }
    }
}
