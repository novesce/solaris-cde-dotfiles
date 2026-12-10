pragma ComponentBehavior: Bound

import QtQuick
import "BitmapAdvances.js" as BitmapFont

Item {
    id: label

    required property string text
    property bool centered: false
    property bool dark: false
    readonly property url sheet: dark ? "../images/calendar-labels.png" : "../images/workspace-labels.png"
    readonly property list<int> glyphs: {
        const indices = [];
        for (const character of text) {
            const code = character.codePointAt(0);
            if (code >= 0x20 && code < 0x7f) {
                indices.push(code - 0x20);
            } else if (code >= 0xa0 && code <= 0xff) {
                indices.push(code - 0xa0 + 95);
            } else {
                return [];
            }
        }
        return indices;
    }
    readonly property bool useBitmap: glyphs.length === text.length && glyphRow.width <= width

    implicitHeight: 16
    Accessible.ignored: true

    // The original Lucida bitmaps are sampled at whole pixels on HiDPI displays.
    // (c) Copyright 1989 Sun Microsystems, Inc. (c) Copyright Bigelow & Holmes 1986, 1985.
    // Lucida is a registered trademark of Bigelow & Holmes. See LICENSE.font-bh.
    Row {
        id: glyphRow
        anchors.verticalCenter: parent.verticalCenter
        x: label.centered ? Math.round((label.width - width) / 2) : 0
        visible: label.useBitmap

        Repeater {
            model: label.glyphs

            Item {
                required property int modelData
                width: BitmapFont.advances[modelData]
                height: 16

                Image {
                    x: -2
                    source: label.sheet
                    sourceClipRect: Qt.rect((parent.modelData % 16) * 20,
                                            Math.floor(parent.modelData / 16) * 16, 20, 16)
                    smooth: false
                }
            }
        }
    }

    Text {
        anchors.fill: parent
        visible: !label.useBitmap
        text: label.text
        font.pixelSize: 14
        color: label.dark ? "#000000" : "#ffffff"
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: label.centered ? Text.AlignHCenter : Text.AlignLeft
        elide: Text.ElideRight
    }
}
