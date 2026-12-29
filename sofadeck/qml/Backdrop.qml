import QtQuick
import QtQuick.Effects

Item {
    id: backdrop

    property var item: null
    readonly property string hero: item && item.hero ? item.hero : ""
    readonly property string icon: item && item.icon ? item.icon : ""
    property color tint: iconColors.of(icon)

    Behavior on tint { ColorAnimation { duration: 350 } }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.blend(Theme.base, backdrop.tint, 0.34) }
            GradientStop { position: 1; color: Theme.blend(Theme.base, backdrop.tint, 0.06) }
        }
    }

    Image {
        id: emblem
        anchors { right: parent.right; rightMargin: parent.width * 0.05; verticalCenter: parent.verticalCenter }
        width: parent.height * 0.62
        height: width
        sourceSize: Qt.size(256, 256)
        source: backdrop.icon ? "image://icone/" + encodeURIComponent(backdrop.icon) : ""
        visible: false
    }

    MultiEffect {
        anchors.fill: emblem
        source: emblem
        visible: backdrop.hero === ""
        opacity: 0.32
        blurEnabled: true
        blur: 1
        blurMax: 48
        autoPaddingEnabled: true
    }

    Image {
        anchors.fill: parent
        source: backdrop.hero
        asynchronous: true
        fillMode: Image.PreserveAspectCrop
        opacity: status === Image.Ready ? 1 : 0

        Behavior on opacity { NumberAnimation { duration: 300 } }
    }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#c80b0d11" }
            GradientStop { position: 0.42; color: "#4d0b0d11" }
            GradientStop { position: 1; color: "#e60b0d11" }
        }
    }
}
