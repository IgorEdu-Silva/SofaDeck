pragma Singleton
import QtQuick

QtObject {
    property real unit: 1
    readonly property color background: "#f2101318"
    readonly property color base: "#0f1217"
    readonly property color surface: "#1b2028"
    readonly property color raised: "#272e39"
    readonly property color text: "#f3efe8"
    readonly property color muted: "#a3aab6"
    readonly property color accent: "#f3efe8"
    readonly property color fresh: "#8fdc9a"
    readonly property color accentText: "#0f1217"

    function blend(base, tint, amount) {
        return Qt.rgba(base.r + (tint.r - base.r) * amount, base.g + (tint.g - base.g) * amount,
                       base.b + (tint.b - base.b) * amount, 1)
    }
}
