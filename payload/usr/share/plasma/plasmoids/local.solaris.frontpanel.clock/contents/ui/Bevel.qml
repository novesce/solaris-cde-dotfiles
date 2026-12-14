import QtQuick

Rectangle {
    id: frame
    property bool inset: false
    property color lightEdge: "#dedee7"
    property color darkEdge: "#5a636b"
    property int edge: 1
    color: "#adb5c6"

    border.width: edge
    border.color: inset ? darkEdge : lightEdge

    Rectangle {
        anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
        height: frame.edge
        color: frame.inset ? frame.lightEdge : frame.darkEdge
    }
    Rectangle {
        anchors { top: parent.top; right: parent.right; bottom: parent.bottom }
        width: frame.edge
        color: frame.inset ? frame.lightEdge : frame.darkEdge
    }
}
