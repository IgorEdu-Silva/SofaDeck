import QtQuick

Item {
    id: notice

    property string icon: ""
    property string title: ""
    property string detail: ""
    property bool shown: false
    readonly property bool present: card.opacity > 0

    function show(newIcon, newTitle, newDetail, duration) {
        icon = newIcon
        title = newTitle
        detail = newDetail
        shown = true
        timer.interval = duration || 2600
        timer.restart()
    }

    Timer {
        id: timer
        interval: 2600
        onTriggered: notice.shown = false
    }

    Rectangle {
        id: card
        y: notice.shown ? 0 : -24 * Theme.unit
        anchors.right: parent.right
        width: Math.min(parent.width, content.implicitWidth + 60 * Theme.unit)
        height: 112 * Theme.unit
        radius: 28 * Theme.unit
        color: "#f0181c23"
        opacity: notice.shown ? 1 : 0

        Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: 180 } }

        Row {
            id: content
            anchors { left: parent.left; leftMargin: 24 * Theme.unit; verticalCenter: parent.verticalCenter }
            spacing: 22 * Theme.unit

            Image {
                anchors.verticalCenter: parent.verticalCenter
                width: 64 * Theme.unit
                height: width
                sourceSize: Qt.size(width, height)
                fillMode: Image.PreserveAspectFit
                source: notice.icon ? "image://icone/" + encodeURIComponent(notice.icon) : ""
            }

            Column {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2 * Theme.unit

                Text {
                    visible: text !== ""
                    text: notice.detail
                    textFormat: Text.PlainText
                    color: Theme.muted
                    font.pixelSize: 21 * Theme.unit
                }

                Text {
                    width: Math.min(implicitWidth, notice.width - 170 * Theme.unit)
                    text: notice.title
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 29 * Theme.unit
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
            }
        }
    }
}
