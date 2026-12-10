pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasma5support as Plasma5Support

RowLayout {
    id: meter

    property var previousSample: null
    property bool hasSample: false
    property real cpuUsage: 0
    property real diskOperations: 0
    readonly property string readout: hasSample
        ? "CPU: " + Math.round(cpuUsage) + "% · Disk: " + Math.round(diskOperations) + " operations/s"
        : "Sampling CPU and disk activity…"
    readonly property string sampleCommand: {
        const url = Qt.resolvedUrl("../scripts/performance-sample.py").toString();
        const path = decodeURIComponent(url.slice("file://".length));
        return "python3 -I '" + path.replace(/'/g, "'\\''") + "'";
    }

    spacing: 12

    Plasma5Support.DataSource {
        engine: "executable"
        connectedSources: meter.visible ? [meter.sampleCommand] : []
        interval: 2000
        onNewData: (_source, data) => {
            if (data["exit code"] === 0 && data.stdout) {
                meter.updateMeters(JSON.parse(data.stdout));
            } else {
                meter.previousSample = null;
                meter.hasSample = false;
            }
        }
    }

    function updateMeters(current: var): void {
        const previous = previousSample;
        previousSample = current;
        if (!previous || current.time <= previous.time || current.total <= previous.total) {
            return;
        }

        const elapsed = current.time - previous.time;
        const total = current.total - previous.total;
        const idle = current.idle - previous.idle;
        cpuUsage = Math.max(0, Math.min(100, 100 * (total - idle) / total));

        let operations = 0;
        for (const [device, count] of Object.entries(current.disks)) {
            const priorCount = previous.disks[device];
            if (Number.isFinite(priorCount) && count >= priorCount) {
                operations += count - priorCount;
            }
        }
        diskOperations = operations / elapsed;
        hasSample = true;
    }

    // Solaris uses blue up to the threshold and red for the portion above it.
    component ActivityBar: Item {
        id: bar
        required property real value
        required property real threshold
        required property real maximum
        readonly property int filled: meter.hasSample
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
        value: meter.cpuUsage
        threshold: 50
        maximum: 100
    }

    ActivityBar {
        value: meter.diskOperations
        threshold: 20
        maximum: 40
    }
}
