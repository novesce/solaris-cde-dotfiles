pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "activity" as Activity

RowLayout {
    id: meter

    readonly property string readout: sensor.valid
        ? "CPU: " + Math.round(sensor.cpuUsage) + "% · Disk: " + Math.round(sensor.diskOperations) + " operations/s"
        : "Sampling CPU and disk activity…"

    spacing: 12

    Activity.SystemActivity {
        id: sensor
        running: meter.visible
    }

    // Solaris uses blue up to the threshold and red for the portion above it.
    component ActivityBar: Item {
        id: bar
        required property real value
        required property real threshold
        required property real maximum
        readonly property int filled: sensor.valid
            ? Math.ceil(height * Math.min(1, value / maximum)) : 0
        readonly property int blueHeight: Math.min(filled, Math.round(height * threshold / maximum))

        implicitWidth: 16
        implicitHeight: 37

        Rectangle {
            anchors.fill: parent
            color: "#979eae"
        }

        Rectangle {
            anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
            height: bar.filled
            color: "#ff0000"
        }

        Rectangle {
            anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
            height: bar.blueHeight
            color: "#0013ff"
        }
    }

    ActivityBar {
        value: sensor.cpuUsage
        threshold: 50
        maximum: 100
    }

    ActivityBar {
        value: sensor.diskOperations
        threshold: 20
        maximum: 40
    }
}
