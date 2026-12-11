#!/usr/bin/env python3
"""Build pixel fonts from X.Org bitmap strikes or the Google Sans variable face."""

# (c) Copyright 1989 Sun Microsystems, Inc. Sun design patents pending in
# the U.S. and foreign countries. OPEN LOOK is a trademark of AT&T.
# Used by written permission of the owners.
# (c) Copyright Bigelow & Holmes 1986, 1985. Lucida is a registered trademark
# of Bigelow & Holmes. Permission to use the Lucida trademark is hereby
# granted only in association with the images and fonts described in the
# accompanying LICENSE.font-bh.

import argparse
import gzip
from io import BytesIO
from pathlib import Path
import subprocess

from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import timestampSinceEpoch
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.unicodedata import script, script_extension
from fontTools.varLib.instancer import instantiateVariableFont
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
    glyph = pixel_outline(bitmap, character, PIXEL)
    advance = round(bitmap.getlength(character) * PIXEL)
    bearing = min(x for x, _ in glyph.coordinates) if glyph.numberOfContours else 0
    return glyph, (advance, bearing)


def pixel_outline(bitmap, character, units_per_pixel):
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
                x1 = round((left + start) * units_per_pixel)
                x2 = round((left + column) * units_per_pixel)
                y = round((-top - row) * units_per_pixel)
                bottom = round((-top - row - 1) * units_per_pixel)
                pen.moveTo((x1, y))
                pen.lineTo((x2, y))
                pen.lineTo((x2, bottom))
                pen.lineTo((x1, bottom))
                pen.closePath()
                start = None
    glyph = pen.glyph()
    if glyph.numberOfContours:
        glyph.flags[0] |= 0x40  # Contours can touch along pixel edges.
    return glyph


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


def build_international_font(source, style, weight):
    family = "Solaris CDE Pixel International"
    postscript_name = f"SolarisCDEPixelInternational-{style}"
    size = 16
    with TTFont(source, recalcTimestamp=False) as original:
        if original["name"].getDebugName(1) != "Google Sans" or "fvar" not in original:
            raise ValueError("Expected the Google Sans variable font from Google Fonts")
        font = instantiateVariableFont(original, {"opsz": 17, "wght": weight, "GRAD": 0})

    # Keep script-specific letters and marks, plus combining marks needed by those scripts.
    codepoints = font.getBestCmap()
    scripts = {script(cp) for cp in codepoints} - {"Latn", "Zinh", "Zyyy", "Zzzz"}
    options = subset.Options(layout_features=["*"], name_IDs=[0, 5, 8, 9, 13, 14], hinting=False)
    subsetter = subset.Subsetter(options=options)
    keep = {cp for cp in codepoints if script_extension(cp) & scripts}
    keep.update({0x20, 0xA0, 0x0E3F})  # Word spaces and the Thai baht sign.
    subsetter.populate(unicodes=keep)
    subsetter.subset(font)

    # Give Pillow access to contextual forms and ligatures by mapping each glyph to a
    # private-use character in a temporary copy. The installed font keeps its original cmap.
    glyphs = font.getGlyphOrder()[1:]
    raster_map = CmapSubtable.newSubtable(12)
    raster_map.platformID, raster_map.platEncID, raster_map.language = 3, 10, 0
    raster_map.cmap = {0xF0000 + index: name for index, name in enumerate(glyphs)}
    cmap_tables = font["cmap"].tables
    font["cmap"].tables = [raster_map]
    raster_source = BytesIO()
    font.save(raster_source)
    font["cmap"].tables = cmap_tables
    raster_source.seek(0)
    bitmap = ImageFont.truetype(raster_source, size, layout_engine=ImageFont.Layout.BASIC)

    # Preserve advances and OpenType shaping. Move only the visible outlines to the grid.
    units_per_pixel = font["head"].unitsPerEm / size
    outlines = font["glyf"]
    metrics = font["hmtx"].metrics
    for codepoint, name in raster_map.cmap.items():
        glyph = pixel_outline(bitmap, chr(codepoint), units_per_pixel)
        if glyph.numberOfContours:
            outlines[name] = glyph
            metrics[name] = (metrics[name][0], min(x for x, _ in glyph.coordinates))

    names = font["name"]
    full_name = family if style == "Regular" else f"{family} {style}"
    for name_id, value in {1: family, 2: style, 3: postscript_name, 4: full_name, 6: postscript_name}.items():
        names.setName(value, name_id, 3, 1, 0x409)
    names.setName("See OFL-GoogleSans.txt distributed with this font.", 13, 3, 1, 0x409)
    font["OS/2"].achVendID = "NONE"
    font["head"].created = font["head"].modified = timestampSinceEpoch(0)
    font.recalcTimestamp = False
    font.save(DESTINATION / f"{postscript_name}.ttf")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--google-sans", type=Path, help="build the international faces from this variable TTF")
    args = parser.parse_args()
    DESTINATION.mkdir(parents=True, exist_ok=True)
    if args.google_sans:
        build_international_font(args.google_sans, "Regular", 400)
        build_international_font(args.google_sans, "Bold", 700)
    else:
        build_font("luRS14.pcf.gz", "Solaris CDE Pixel", "Regular")
        build_font("luBS14.pcf.gz", "Solaris CDE Pixel", "Bold")
        build_font("lutRS14.pcf.gz", "Solaris CDE Pixel Mono", "Regular", monospaced=True)
