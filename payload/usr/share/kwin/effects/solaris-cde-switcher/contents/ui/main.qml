// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWin

KWin.SceneEffect {
    id: effect

    Instantiator {
        model: effect.configuration.BorderActivate
        KWin.ScreenEdgeHandler {
            required property int modelData
            edge: modelData
            onActivated: effect.visible = !effect.visible
        }
    }

    KWin.ShortcutHandler {
        name: "Solaris CDE Overview"
        text: "Toggle Solaris CDE Overview"
        sequence: "Meta+Shift+W"
        onActivated: effect.visible = !effect.visible
    }

    // Use the input and accessibility handling of a button without constructing a style.
    component CdeButton: T.AbstractButton {
        id: button

        property bool selected: false
        property int alignment: Text.AlignHCenter

        hoverEnabled: true
        implicitWidth: contentItem.implicitWidth + 24
        implicitHeight: 32
        background: Rectangle {
            color: button.down ? "#5a636b" : "#dedee7"
            border.color: button.visualFocus ? "#b54a7b" : "#5a636b"
            Rectangle {
                anchors.fill: parent
                anchors.topMargin: 2
                anchors.leftMargin: 2
                anchors.rightMargin: 1
                anchors.bottomMargin: 1
                color: button.selected ? "#63639c" : button.hovered ? "#c3c8d1" : "#adb5c6"
            }
        }
        contentItem: Text {
            text: button.text
            textFormat: Text.PlainText
            color: button.selected ? "#ffffff" : "#191823"
            elide: Text.ElideRight
            horizontalAlignment: button.alignment
            verticalAlignment: Text.AlignVCenter
        }
    }

    component ScrollBar: T.ScrollBar {
        implicitWidth: 12
        implicitHeight: 12
        visible: size < 1
        background: Rectangle { color: "#979eae" }
        contentItem: Rectangle {
            color: "#dedee7"
            border.color: "#5a636b"
        }
    }

    delegate: Rectangle {
        id: view

        color: "#4d497f"
        focus: true
        property var selectedDesktop: KWin.SceneView.currentDesktop
        readonly property string screenName: KWin.SceneView.screen.name

        Keys.onEscapePressed: effect.visible = false
        Component.onCompleted: search.forceActiveFocus()

        MouseArea {
            anchors.fill: parent
            onClicked: effect.visible = false
        }

        Rectangle {
            id: panel

            readonly property int innerWidth: width - 16
            readonly property int footerHeight: switchButton.height + 14
            width: Math.min(parent.width - 24, 720)
            height: Math.min(parent.height - 24, windows.y + windows.preferredHeight + footerHeight)
            anchors.centerIn: parent
            color: "#adb5c6"
            border.color: "#dedee7"
            MouseArea { anchors.fill: parent }

            Rectangle {
                x: 8
                y: 8
                width: panel.innerWidth
                height: 30
                color: "#b54a7b"
                border.color: "#deadc6"

                Text {
                    anchors.centerIn: parent
                    text: "Workspace Overview"
                    color: "#ffffff"
                    font.pixelSize: 15
                }
            }

            ListView {
                id: desktops

                x: 8
                y: 44
                width: panel.innerWidth
                height: 32 + (contentWidth > width ? 12 : 0)
                orientation: ListView.Horizontal
                spacing: 4
                clip: true
                cacheBuffer: 0
                model: KWin.Workspace.desktops
                currentIndex: KWin.Workspace.desktops.indexOf(view.selectedDesktop)
                T.ScrollBar.horizontal: ScrollBar {}

                delegate: CdeButton {
                    required property var modelData
                    width: Math.max(80, Math.floor((desktops.width + desktops.spacing) / desktops.count) - desktops.spacing)
                    height: 32
                    text: modelData.name
                    selected: modelData === view.selectedDesktop
                    onClicked: view.selectedDesktop = modelData
                }
            }

            Rectangle {
                id: field

                x: 8
                y: desktops.y + desktops.height + 6
                width: panel.innerWidth
                height: 32
                color: "#ffffff"
                border.color: search.activeFocus ? "#b54a7b" : "#5a636b"

                TextInput {
                    id: search
                    anchors.fill: parent
                    anchors.margins: 6
                    color: "#191823"
                    selectionColor: "#63639c"
                    verticalAlignment: TextInput.AlignVCenter
                    clip: true
                    selectByMouse: true
                    activeFocusOnTab: true
                    Accessible.name: "Find a window"
                    // A steady caret avoids repainting the full-screen effect on every blink.
                    cursorDelegate: Rectangle {
                        width: 1
                        color: "#191823"
                        visible: search.activeFocus
                    }
                    onTextChanged: windows.currentIndex = 0
                    Keys.onDownPressed: {
                        if (windows.count > 0) {
                            windows.currentIndex = 0;
                            windows.forceActiveFocus();
                        }
                    }
                    onAccepted: windows.currentItem?.activate()
                }

                Text {
                    anchors.left: search.left
                    anchors.leftMargin: 3
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !search.text && !search.preeditText
                    text: "Find a window"
                    color: "#5a636b"
                }
            }

            ListView {
                id: windows

                readonly property int rowHeight: 32
                readonly property int preferredHeight: Math.min(Math.max(count, 1), 8) * rowHeight
                x: 8
                y: field.y + field.height + 6
                width: panel.innerWidth
                height: panel.height - y - panel.footerHeight
                clip: true
                keyNavigationEnabled: true
                currentIndex: 0
                cacheBuffer: 0
                reuseItems: true
                T.ScrollBar.vertical: ScrollBar { id: scroll }

                model: KWin.WindowFilterModel {
                    windowModel: KWin.WindowModel {}
                    activity: KWin.Workspace.currentActivity
                    desktop: view.selectedDesktop
                    screenName: view.screenName
                    filter: search.text
                    windowType: KWin.WindowFilterModel.Normal | KWin.WindowFilterModel.Dialog
                }

                Keys.onReturnPressed: currentItem?.activate()
                Keys.onEnterPressed: currentItem?.activate()

                delegate: CdeButton {
                    id: row

                    required property var window
                    width: windows.width - (scroll.visible ? scroll.width : 0)
                    height: windows.rowHeight
                    selected: ListView.isCurrentItem
                    text: window.caption
                    Accessible.name: text

                    function activate(): void {
                        KWin.Workspace.activeWindow = window;
                        effect.visible = false;
                    }

                    onClicked: activate()
                    leftPadding: 34
                    rightPadding: 6
                    alignment: Text.AlignLeft
                    Kirigami.Icon {
                        x: 7
                        anchors.verticalCenter: parent.verticalCenter
                        width: 20
                        height: 20
                        source: row.window.icon
                    }
                }

                Text {
                    anchors.centerIn: parent
                    visible: windows.count === 0
                    text: search.text ? "No matching windows" : "No windows on this workspace"
                    color: "#191823"
                }
            }

            CdeButton {
                id: switchButton
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.margins: 8
                text: "Switch Workspace"
                onClicked: {
                    KWin.Workspace.currentDesktop = view.selectedDesktop;
                    effect.visible = false;
                }
            }
        }
    }
}
