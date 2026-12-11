#!/usr/bin/env python3
"""Keep the Chinese glyphs from the four regional Fusion Pixel 12px faces."""

import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.unicodedata import script_extension


DESTINATION = Path(__file__).resolve().parents[1] / "payload/usr/share/fonts/solaris-cde"
VARIANTS = {
    "zh_hans": "Simplified",
    "zh_hant": "Traditional",
    "zh_hk": "Hong Kong",
    "zh_tw": "Taiwan",
}


def build(archive, region, variant):
    filename = f"fusion-pixel-12px-monospaced-{region}.otf"
    family = f"Solaris CDE Chinese {variant}"
    postscript = family.replace(" ", "")
    with TTFont(BytesIO(archive.read(filename)), recalcTimestamp=False) as font:
        options = subset.Options(layout_features=["*"], name_IDs=[0, 5, 8, 9, 13, 14])
        chinese = subset.Subsetter(options=options)
        chinese.populate(unicodes=[
            cp for cp in font.getBestCmap()
            if cp == 0x20 or 0xFF01 <= cp <= 0xFF60 or script_extension(cp) & {"Hani", "Bopo"}
        ])
        chinese.subset(font)

        names = font["name"]
        for name_id, value in {1: family, 2: "Regular", 3: postscript, 4: family, 6: postscript}.items():
            names.setName(value, name_id, 3, 1, 0x409)
        cff = font["CFF "].cff
        cff.fontNames[0] = postscript
        top_dict = cff.topDictIndex[0]
        top_dict.FamilyName = family
        top_dict.FullName = family
        font.save(DESTINATION / f"{postscript}.otf")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Fusion Pixel 12px monospaced OTF release archive")
    args = parser.parse_args()
    DESTINATION.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.archive) as archive:
        for region, variant in VARIANTS.items():
            build(archive, region, variant)
