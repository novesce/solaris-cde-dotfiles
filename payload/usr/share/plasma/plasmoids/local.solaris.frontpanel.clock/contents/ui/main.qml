pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import QtQuick.Window
import org.kde.kwindowsystem
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.workspace.dbus as DBus
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    property bool minimized: false
    readonly property string setupCommand: "/usr/bin/python /usr/share/solaris-cde/configure.py panel-defaults"
    Layout.minimumWidth: minimized ? 72 : 670
    Layout.preferredWidth: minimized ? 72 : 954
    Layout.maximumWidth: minimized ? 72 : 954
    Layout.preferredHeight: 86

    // This applet supplies the complete Front Panel frame.
    readonly property var panelContainment: Plasmoid.containment
    Binding {
        target: root.panelContainment?.Plasmoid ?? null
        property: "backgroundHints"
        value: PlasmaCore.Types.NoBackground
        when: root.panelContainment !== null && Plasmoid.location === PlasmaCore.Types.BottomEdge
    }

    readonly property string terminalCommand: "konsole --show-menubar --hide-toolbars"
    readonly property date now: new Date(dateTimer.milliseconds)
    readonly property string guide: "https://docs.oracle.com/cd/E19253-01/806-4743/frontpanelusing-111/index.html"
    readonly property var controlsLeft: [
        { name: "Links", icon: "clock", width: 60, action: "vivaldi", entries: [
            ["Web Browser", "globe", "vivaldi"],
            ["Bookmarks", "internet", "vivaldi vivaldi://bookmarks/"]
        ]},
        { name: "Calendar", icon: "calendar", action: "calendar", entries: [["Calendar", "calendar", "calendar"]] },
        { name: "Files", icon: "home", action: "dolphin", entries: [
            ["Home Folder", "home", "dolphin"],
            ["Find Files", "folder", "dolphin --search ."]
        ]},
        { name: "Applications", icon: "editor", action: "kwrite", entries: [
            ["Text Editor", "editor", "kwrite"],
            ["Terminal", "terminal", root.terminalCommand],
            ["Application Menu", "applications", "menu"]
        ]},
        { name: "Mail", icon: "mail", width: 56, action: "kde-open mailto:", entries: [
            ["New Message", "mail", "kde-open mailto:"]
        ]}
    ]
    readonly property var controlsRight: [
        { name: "Personal Printers", icon: "print", width: 57, action: "printer", entries: [
            ["Print Manager", "print", "printer"]
        ]},
        { name: "Style Manager", icon: "settings", width: 56, action: "systemsettings", entries: [
            ["Desktop Style", "settings", "systemsettings"],
            ["Colors", "settings", "kcmshell6 kcm_colors"],
            ["Wallpaper", "folder", "kcmshell6 kcm_wallpaper"]
        ]},
        { name: "Performance Meter", icon: "performance", width: 60, action: "plasma-systemmonitor", entries: [
            ["Performance", "monitor", "plasma-systemmonitor"],
            ["This Host", "terminal", root.terminalCommand],
            ["System Information", "applications", "kinfocenter"]
        ]},
        { name: "Help", icon: "help", action: "help", entries: [
            ["Help Manager", "help", "help"],
            ["Front Panel Help", "help", guide],
            ["Solaris 9 Manuals", "help", "https://docs.oracle.com/cd/E19683-01/806-5201/intdoclist-341/index.html"],
            ["KDE Handbook", "folder", "https://docs.kde.org/"]
        ]},
        { name: "Trash", icon: "trash", width: 57, action: "kde-open trash:/", entries: [
            ["Open Trash", "trash", "kde-open trash:/"]
        ]}
    ]

    Plasma5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: (source, data) => {
            commands.disconnectSource(source);
            if (source === root.setupCommand && data["exit code"] !== 0) {
                console.warn("Solaris Front Panel setup: " + data.stderr);
            }
        }
    }

    Component.onCompleted: commands.connectSource(setupCommand)

    TaskManager.VirtualDesktopInfo {
        id: desktops
    }

    TaskManager.ActivityInfo {
        id: activityInfo
    }

    TaskManager.TasksModel {
        id: visibleWindows
        filterByCurrentVirtualDesktop: true
        filterByActivity: true
        activity: activityInfo.currentActivity
        filterHidden: true
        filterMinimized: true
        groupMode: TaskManager.TasksModel.GroupDisabled
    }

    Timer {
        id: dateTimer
        property double milliseconds: Date.now()
        interval: 60000 - (milliseconds % 60000)
        repeat: true
        running: true
        onTriggered: milliseconds = Date.now()
    }

    function call(service: string, path: string, iface: string, member: string,
                  signature: string, args: var): void {
        DBus.SessionBus.asyncCall({
            service: service, path: path, iface: iface, member: member,
            signature: signature, arguments: args
        }, function() {}, function(reply) {
            console.warn("Solaris Front Panel: " + reply.error.message);
        });
    }

    function openUtility(action: string, anchor: Item): void {
        if (action === "calendar") {
            calendar.visualParent = anchor;
            calendar.visible = true;
        } else if (action === "menu") {
            root.call("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "activateLauncherMenu", "", []);
        } else if (action === "plasma-systemmonitor") {
            commands.connectSource("kstart -- plasma-systemmonitor");
        } else if (action === "printer") {
            commands.connectSource("kstart -- kdialog --msgbox 'This computer has no print manager installed.'");
        } else if (action === "help") {
            Qt.openUrlExternally(root.guide);
        } else if (action.startsWith("https://")) {
            Qt.openUrlExternally(action);
        } else {
            commands.connectSource("kstart -- " + (action.startsWith("vivaldi") ? "solaris-cde-browser" + action.slice(7) : action));
        }
    }

    Component {
        id: clockFace
        ClockHands { time: root.now }
    }

    Component {
        id: calendarFace
        Item {
            BitmapLabel {
                width: 36
                anchors.horizontalCenter: parent.horizontalCenter
                y: 8
                text: Qt.formatDate(root.now, "MMM")
                centered: true
                dark: true
            }
            BitmapLabel {
                width: 36
                anchors.horizontalCenter: parent.horizontalCenter
                y: 23
                text: Qt.formatDate(root.now, "d")
                centered: true
                dark: true
            }
        }
    }

    component MeterFace: Item {
        readonly property PerformanceMeter meter: performanceMeter.item as PerformanceMeter
        Image {
            id: meterLabels
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 6 }
            source: "../images/meter-labels.png"
            smooth: false
        }
        Loader {
            id: performanceMeter
            source: "PerformanceMeter.qml"
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.horizontalCenterOffset: -3
            anchors.bottom: meterLabels.top
            anchors.bottomMargin: 1
        }
    }

    Component {
        id: meterFace
        MeterFace {}
    }

    component ControlTile: ColumnLayout {
        id: tile
        required property var control
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredWidth: control.width ?? 58
        spacing: 0

        Controls.Button {
            id: arrow
            Layout.fillWidth: true
            Layout.preferredHeight: 16
            Layout.minimumHeight: 16
            text: tile.control.name + " subpanel"
            padding: 0
            background: Bevel { inset: arrow.down || arrow.visualFocus }
            contentItem: Image {
                source: "../images/" + (subpanel.visible && subpanel.visualParent === tile ? "down" : "up") + ".png"
                fillMode: Image.Pad
                smooth: false
            }
            Controls.ToolTip.visible: hovered
            Controls.ToolTip.text: text
            onClicked: {
                if (subpanel.visible && subpanel.visualParent === tile) {
                    subpanel.visible = false;
                } else {
                    subpanel.visualParent = tile;
                    subpanel.heading = tile.control.name;
                    subpanel.entries = tile.control.entries;
                    subpanel.visible = true;
                }
            }
        }

        Controls.Button {
            id: button
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: tile.control.icon === "clock" ? "Clock" : tile.control.name
            padding: 0
            hoverEnabled: true
            background: Bevel { inset: button.down || button.visualFocus }
            contentItem: Item {
                Image {
                    id: art
                    anchors.centerIn: parent
                    anchors.horizontalCenterOffset: -1
                    anchors.verticalCenterOffset: -1
                    width: Math.min(48, parent.width)
                    height: Math.min(48, parent.height)
                    source: tile.control.icon === "performance" ? "" : "../images/" + tile.control.icon + ".png"
                    fillMode: Image.PreserveAspectFit
                    smooth: false
                    visible: tile.control.icon !== "performance"
                }
                Loader {
                    id: overlay
                    active: !root.minimized
                    anchors.fill: tile.control.icon === "performance" ? parent : art
                    sourceComponent: {
                        switch (tile.control.icon) {
                        case "clock": return clockFace;
                        case "calendar": return calendarFace;
                        case "performance": return meterFace;
                        default: return null;
                        }
                    }
                }
            }
            Controls.ToolTip.visible: hovered
            Controls.ToolTip.text: {
                if (hovered && tile.control.icon === "clock")
                    return Qt.formatTime(root.now, Qt.locale().timeFormat(Locale.ShortFormat)) + " · Open Browser";
                if (hovered && tile.control.icon === "performance")
                    return (overlay.item as MeterFace)?.meter?.readout ?? text;
                return text;
            }
            onClicked: root.openUtility(tile.control.action, tile)
        }
    }

    component SwitchControl: Controls.Button {
        id: button
        required property string imageName
        padding: 0
        implicitWidth: 29
        implicitHeight: 25
        hoverEnabled: true
        background: Bevel { inset: button.down || button.visualFocus }
        contentItem: Image {
            source: "../images/" + button.imageName + ".png"
            fillMode: Image.Pad
            smooth: false
        }
        Controls.ToolTip.visible: hovered
        Controls.ToolTip.text: text
    }

    fullRepresentation: Item {
        id: frontPanel

        // The CDE Front Panel can take focus itself and is the fallback on an empty workspace.
        readonly property bool activeFrame: Window.active || KWindowSystem.showingDesktop || visibleWindows.count === 0

        implicitWidth: root.Layout.preferredWidth
        implicitHeight: root.Layout.preferredHeight
        Bevel {
            anchors.fill: parent
            visible: !root.minimized
            edge: frontPanel.activeFrame ? 2 : 3
            color: frontPanel.activeFrame ? "#b24d7a" : "#adb5c6"
            lightEdge: frontPanel.activeFrame ? "#dcadc2" : "#dedee7"
            darkEdge: frontPanel.activeFrame ? "#57253b" : "#5a636b"
            RowLayout {
                anchors.fill: parent
                anchors.margins: 4
                anchors.rightMargin: 3
                spacing: 0

                Bevel {
                    Layout.preferredWidth: 21
                    Layout.fillHeight: true
                    Image {
                        anchors.fill: parent
                        anchors.margins: 2
                        source: "../images/grip.png"
                        fillMode: Image.Tile
                        smooth: false
                    }
                    Controls.Button {
                        id: applications
                        text: "Application Menu"
                        width: parent.width
                        height: 16
                        padding: 0
                        background: Bevel { inset: applications.down || applications.visualFocus }
                        contentItem: Text {
                            text: "–"; color: "#56526f"
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        }
                        onClicked: root.openUtility("menu", applications)
                    }
                }

                Repeater {
                    model: root.controlsLeft
                    delegate: ControlTile { required property var modelData; control: modelData }
                }

                Bevel {
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    Layout.preferredWidth: 326
                    Layout.minimumWidth: 212
                    inset: true

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 6
                        spacing: 5

                        ColumnLayout {
                            Layout.fillHeight: true
                            Layout.preferredWidth: 26
                            SwitchControl {
                                Layout.fillWidth: true
                                imageName: "lock"
                                text: "Lock Screen"
                                onClicked: root.call("org.freedesktop.ScreenSaver", "/ScreenSaver",
                                                     "org.freedesktop.ScreenSaver", "Lock", "", [])
                            }
                            Item { Layout.fillHeight: true }
                        }

                        GridLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.topMargin: 2
                            Layout.bottomMargin: 3
                            columns: Math.max(1, Math.ceil(desktops.numberOfDesktops / Math.max(1, desktops.desktopLayoutRows)))
                            columnSpacing: 7
                            rowSpacing: 7

                            Repeater {
                                model: desktops.desktopIds
                                Controls.Button {
                                    id: workspaceButton
                                    required property int index
                                    required property var modelData
                                    readonly property bool selected: modelData === desktops.currentDesktop
                                    property bool editing: false
                                    text: desktops.desktopNames[index]

                                    function startRename(): void {
                                        editing = true;
                                    }

                                    function finishRename(value: string): void {
                                        const name = value.trim();
                                        editing = false;
                                        if (name.length > 0 && name !== text) {
                                            root.call("org.kde.KWin", "/VirtualDesktopManager",
                                                      "org.kde.KWin.VirtualDesktopManager",
                                                      "setDesktopName", "(ss)", [String(modelData), name]);
                                        }
                                        forceActiveFocus();
                                    }
                                    Layout.fillHeight: true
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 122
                                    Layout.preferredHeight: 27
                                    padding: 0
                                    leftPadding: 7
                                    rightPadding: 7
                                    Accessible.checkable: true
                                    Accessible.checked: selected
                                    onClicked: root.call("org.kde.KWin", "/KWin", "org.kde.KWin",
                                                         "setCurrentDesktop", "(i)", [index + 1])

                                    Keys.onPressed: event => {
                                        if (event.key === Qt.Key_Menu
                                            || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
                                            workspaceMenu.open();
                                            event.accepted = true;
                                        }
                                    }

                                    TapHandler {
                                        acceptedButtons: Qt.RightButton
                                        enabled: !workspaceButton.editing
                                        onTapped: workspaceMenu.open()
                                    }

                                    Controls.Menu {
                                        id: workspaceMenu
                                        y: -height
                                        popupType: Controls.Popup.Window
                                        Controls.MenuItem {
                                            text: "Rename Workspace"
                                            onTriggered: Qt.callLater(() => workspaceButton.startRename())
                                        }
                                    }

                                    Loader {
                                        anchors.fill: parent
                                        anchors.margins: 2
                                        active: workspaceButton.editing
                                        onLoaded: {
                                            const editor = item as Controls.TextField;
                                            editor.text = workspaceButton.text;
                                            editor.forceActiveFocus();
                                            editor.selectAll();
                                        }
                                        sourceComponent: Controls.TextField {
                                            padding: 3
                                            color: "#191823"
                                            font.family: "B&H Lucida"
                                            font.pixelSize: 13
                                            Accessible.name: "Workspace name"
                                            background: Bevel { color: "#fff7e9"; inset: true }
                                            onAccepted: workspaceButton.finishRename(text)
                                            onActiveFocusChanged: {
                                                if (!activeFocus && workspaceButton.editing)
                                                    workspaceButton.editing = false;
                                            }
                                            Keys.onEscapePressed: workspaceButton.finishRename("")
                                        }
                                    }

                                    background: Bevel {
                                        id: workspaceFrame
                                        color: "#63639c"
                                        lightEdge: "#b5b5d6"
                                        darkEdge: "#29294a"
                                        inset: true

                                        Bevel {
                                            anchors.fill: parent
                                            anchors.margins: 1
                                            color: workspaceFrame.color
                                            lightEdge: workspaceFrame.lightEdge
                                            darkEdge: workspaceFrame.darkEdge
                                            edge: workspaceButton.visualFocus ? 3 : 2
                                            inset: workspaceButton.selected !== workspaceButton.down
                                        }
                                    }
                                    contentItem: BitmapLabel {
                                        text: workspaceButton.text
                                    }
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillHeight: true
                            Layout.preferredWidth: 27
                            SwitchControl {
                                id: activity
                                Layout.fillWidth: true
                                imageName: "activity"
                                text: "Open Browser"
                                onClicked: root.openUtility("vivaldi", activity)
                            }
                            Item { Layout.fillHeight: true }
                            SwitchControl {
                                Layout.fillWidth: true
                                imageName: "exit"
                                text: "Log Out"
                                onClicked: root.call("org.kde.LogoutPrompt", "/LogoutPrompt",
                                                     "org.kde.LogoutPrompt", "promptLogout", "", [])
                            }
                        }
                    }
                }

                Repeater {
                    model: root.controlsRight
                    delegate: ControlTile { required property var modelData; control: modelData }
                }

                Bevel {
                    Layout.preferredWidth: 22
                    Layout.fillHeight: true
                    Image {
                        anchors.fill: parent
                        anchors.margins: 2
                        source: "../images/grip.png"
                        fillMode: Image.Tile
                        smooth: false
                    }
                    Controls.Button {
                        id: minimizeButton
                        text: "Minimize Front Panel"
                        width: parent.width
                        height: 14
                        padding: 0
                        Controls.ToolTip.visible: hovered
                        Controls.ToolTip.text: text
                        onClicked: {
                            subpanel.visible = false;
                            calendar.visible = false;
                            root.minimized = true;
                            restoreButton.forceActiveFocus();
                        }
                        background: Item {}
                        contentItem: Image {
                            source: "../images/" + (minimizeButton.down || minimizeButton.visualFocus
                                    ? "minimize-pressed" : "minimize-button") + ".png"
                            fillMode: Image.Pad
                            smooth: false
                        }
                    }
                }
            }
        }

        Controls.Button {
            id: restoreButton
            anchors.fill: parent
            visible: root.minimized
            text: "Restore Front Panel"
            padding: 0
            Controls.ToolTip.visible: hovered
            Controls.ToolTip.text: text
            background: Bevel { inset: restoreButton.down || restoreButton.visualFocus }
            contentItem: Column {
                spacing: 2
                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    source: "../images/minimize.png"
                    width: 48
                    height: 48
                    fillMode: Image.PreserveAspectFit
                    smooth: false
                }
                Text {
                    width: parent.width
                    text: desktops.desktopNames[desktops.desktopIds.indexOf(desktops.currentDesktop)] ?? "Front Panel"
                    font.family: "B&H Lucida"
                    font.pixelSize: 12
                    color: "#191823"
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                }
            }
            onClicked: {
                root.minimized = false;
                minimizeButton.forceActiveFocus();
            }
        }
    }

    PlasmaCore.PopupPlasmaWindow {
        id: subpanel
        property string heading: ""
        property var entries: []
        popupDirection: Qt.TopEdge
        backgroundHints: PlasmaCore.Types.NoBackground
        hideOnWindowDeactivate: true
        animated: false
        width: 226
        height: 26 + entries.length * 46

        mainItem: Bevel {
            edge: 2
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 3
                spacing: 0
                Bevel {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 20
                    Text {
                        anchors.centerIn: parent
                        text: subpanel.heading
                        font.family: "B&H Lucida"
                        font.pixelSize: 13
                        color: "#191823"
                    }
                }
                Repeater {
                    model: subpanel.entries
                    Controls.Button {
                        id: entry
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        text: modelData[0]
                        padding: 4
                        Keys.onEscapePressed: subpanel.visible = false
                        onClicked: {
                            const anchor = subpanel.visualParent;
                            subpanel.visible = false;
                            root.openUtility(modelData[2], anchor);
                        }
                        background: Bevel {
                            color: entry.hovered || entry.visualFocus ? "#8dadc7" : "#adb5c6"
                            inset: entry.down
                        }
                        contentItem: RowLayout {
                            Image {
                                Layout.preferredWidth: 33
                                Layout.preferredHeight: 33
                                source: "../images/" + entry.modelData[1] + ".png"
                                fillMode: Image.PreserveAspectFit
                                smooth: false
                            }
                            Text {
                                Layout.fillWidth: true
                                text: entry.text
                                font.family: "B&H Lucida"
                                font.pixelSize: 13
                                color: "#191823"
                                elide: Text.ElideRight
                            }
                        }
                    }
                }
            }
        }
    }

    PlasmaCore.PopupPlasmaWindow {
        id: calendar
        popupDirection: Qt.TopEdge
        backgroundHints: PlasmaCore.Types.NoBackground
        hideOnWindowDeactivate: true
        width: 280
        height: 240

        mainItem: Loader {
            active: calendar.visible
            sourceComponent: Bevel {
                edge: 2
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 7
                    Controls.Label {
                        Layout.fillWidth: true
                        text: Qt.formatDate(root.now, "MMMM yyyy")
                        horizontalAlignment: Text.AlignHCenter
                        color: "#191823"
                    }
                    Controls.DayOfWeekRow { Layout.fillWidth: true; locale: month.locale }
                    Controls.MonthGrid {
                        id: month
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        month: root.now.getMonth()
                        year: root.now.getFullYear()
                    }
                }
            }
        }
    }
}
