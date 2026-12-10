#!/usr/bin/env python3
"""Build browser-compatible outlines from the X.Org 14 px bitmap strikes."""

# (c) Copyright 1989 Sun Microsystems, Inc. Sun design patents pending in
# the U.S. and foreign countries. OPEN LOOK is a trademark of AT&T.
# Used by written permission of the owners.
# (c) Copyright Bigelow & Holmes 1986, 1985. Lucida is a registered trademark
# of Bigelow & Holmes. Permission to use the Lucida trademark is hereby
# granted only in association with the images and fonts described in the
# accompanying LICENSE.font-bh.

import gzip
from io import BytesIO
from pathlib import Path
import subprocess

from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import timestampSinceEpoch
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from PIL import ImageFont


SIZE = 14
PIXEL = 64
BITMAPS = Path("/usr/share/fonts/75dpi")
DESTINATION = Path(__file__).resolve().parents[1] / "payload/usr/share/fonts/solaris-cde"


def charset(path):
    ranges = subprocess.check_output(["fc-query", "--format=%{charset}", path], text=True)
    for item in ranges.split():
        start, _, end = item.partition("-")
        yield from range(int(start, 16), int(end or start, 16) + 1)


def trace_bitmap(bitmap, character):
    mask, (left, top) = bitmap.getmask2(character, mode="1", anchor="ls")
    width, height = mask.size
    pen = TTGlyphPen(None)
    for row in range(height):
        start = None
        for column in range(width + 1):
            if column < width and mask[row * width + column]:
                if start is None:
                    start = column
            elif start is not None:
                x1 = (left + start) * PIXEL
                x2 = (left + column) * PIXEL
                y = (-top - row) * PIXEL
                pen.moveTo((x1, y))
                pen.lineTo((x2, y))
                pen.lineTo((x2, y - PIXEL))
                pen.lineTo((x1, y - PIXEL))
                pen.closePath()
                start = None
    glyph = pen.glyph()
    advance = round(bitmap.getlength(character) * PIXEL)
    bearing = 0
    if glyph.numberOfContours:
        glyph.flags[0] |= 0x40  # Contours can touch along pixel edges.
        bearing = min(x for x, _ in glyph.coordinates)
    return glyph, (advance, bearing)


def build_font(filename, family, style, monospaced=False):
    source = BITMAPS / filename
    bitmap = ImageFont.truetype(
        BytesIO(gzip.decompress(source.read_bytes())), SIZE, layout_engine=ImageFont.Layout.BASIC
    )
    ascent, descent = bitmap.getmetrics()
    cmap = {cp: f"uni{cp:04X}" for cp in charset(source) if cp >= 0x20}
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (round(bitmap.getlength(" ") * PIXEL), 0)}
    for codepoint, name in cmap.items():
        glyphs[name], metrics[name] = trace_bitmap(bitmap, chr(codepoint))

    builder = FontBuilder(SIZE * PIXEL, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ascent * PIXEL, descent=-descent * PIXEL)
    postscript_name = family.replace(" ", "") + "-" + style
    builder.setupNameTable({
        "familyName": family,
        "styleName": style,
        "uniqueFontIdentifier": f"{postscript_name};1.0",
        "fullName": family if style == "Regular" else f"{family} {style}",
        "psName": postscript_name,
        "version": "Version 1.0",
        "copyright": "(c) Copyright 1989 Sun Microsystems, Inc. (c) Copyright Bigelow & Holmes 1986, 1985.",
        "licenseDescription": "See LICENSE.font-bh distributed with these files.",
    })
    builder.setupOS2(
        sTypoAscender=ascent * PIXEL,
        sTypoDescender=-descent * PIXEL,
        usWinAscent=ascent * PIXEL,
        usWinDescent=descent * PIXEL,
        usWeightClass=700 if style == "Bold" else 400,
        fsSelection=0x20 if style == "Bold" else 0x40,
    )
    builder.setupPost(isFixedPitch=int(monospaced))
    smoothing = newTable("gasp")
    # Allow smoothing at fractional scales while keeping the original grid.
    smoothing.gaspRange = {0xFFFF: 0x000A}
    builder.font["gasp"] = smoothing
    builder.font["head"].macStyle = int(style == "Bold")
    builder.font["head"].created = builder.font["head"].modified = timestampSinceEpoch(0)
    builder.font.recalcTimestamp = False
    builder.save(DESTINATION / f"{postscript_name}.ttf")


if __name__ == "__main__":
    DESTINATION.mkdir(parents=True, exist_ok=True)
    build_font("luRS14.pcf.gz", "Solaris CDE Pixel", "Regular")
    build_font("luBS14.pcf.gz", "Solaris CDE Pixel", "Bold")
    build_font("lutRS14.pcf.gz", "Solaris CDE Pixel Mono", "Regular", monospaced=True)
