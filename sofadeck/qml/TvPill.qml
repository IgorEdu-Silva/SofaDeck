import QtQuick

Rectangle {
    id: pill

    property real unit: 1
    property string label: ""
    property string icon: ""
    property bool active: false
    property bool chosen: false
    property bool tab: false
    property bool usable: true
    readonly property color ink: active ? Theme.base : tab && !chosen ? Theme.muted : Theme.text

    width: content.implicitWidth + (tab ? 52 : 68) * unit
    height: (tab ? 60 : 76) * unit
    radius: height / 2
    color: active ? Theme.text : tab ? "transparent" : "#e01b2028"
    opacity: usable ? 1 : 0.35
    border { width: tab && chosen && !active ? 2 * unit : 0; color: "#30ffffff" }

    Row {
        id: content
        anchors.centerIn: parent
        spacing: 16 * pill.unit

        TvIcon {
            anchors.verticalCenter: parent.verticalCenter
            visible: pill.icon !== ""
            width: 34 * pill.unit
            height: width
            name: pill.icon
            color: pill.ink
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            visible: pill.label !== ""
            text: pill.label
            textFormat: Text.PlainText
            color: pill.ink
            font { pixelSize: (pill.tab ? 30 : 28) * pill.unit; weight: pill.chosen || pill.active ? Font.Bold : Font.Normal }
        }
    }
}
