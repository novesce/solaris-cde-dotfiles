#!/usr/bin/env python3
"""Convert the X11 cursor font and Motif hourglass to an Xcursor theme."""

import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image


DESTINATION = Path(__file__).resolve().parents[1] / "payload/usr/share/icons/SolarisCDECursors/cursors"
# Wayland, Qt, GTK, and X11 names for roles with a matching classic shape.
ALIASES = {
    "left_ptr": ("default", "wayland-cursor"),
    "X_cursor": ("x-cursor",),
    "xterm": ("text", "ibeam"),
    "hourglass": ("wait", "progress", "left_ptr_watch", "half-busy",
                  "08e8e1c95fe2fc01f976f1e063a24ccd", "3ecb610c1bf2410f44200f48c40d3599"),
    "hand2": ("pointer", "pointing_hand", "9d800788f1b08800ae810202380a0822", "e29285e634086352946a0e7090d73106"),
    "fleur": ("move", "all-scroll", "size_all", "dnd-move"),
    "question_arrow": ("help", "left_ptr_help", "whats_this", "d9ce0ab605698f320427677b458ad60b"),
    "circle": ("not-allowed", "crossed_circle", "no-drop", "forbidden", "dnd-no-drop"),
    "top_left_corner": ("nw-resize", "nwse-resize", "size_fdiag", "size-fdiag"),
    "top_right_corner": ("ne-resize", "nesw-resize", "size_bdiag", "size-bdiag"),
    "bottom_left_corner": ("sw-resize",),
    "bottom_right_corner": ("se-resize",),
    "top_side": ("n-resize",),
    "bottom_side": ("s-resize",),
    "left_side": ("w-resize",),
    "right_side": ("e-resize",),
    "sb_h_double_arrow": ("size_hor", "size-hor", "h_double_arrow", "ew-resize", "col-resize", "split_h"),
    "sb_v_double_arrow": ("size_ver", "size-ver", "v_double_arrow", "ns-resize", "row-resize", "split_v"),
    "plus": ("cell",),
}


def x11_glyphs(file):
    glyphs = {}
    pattern = r"^STARTCHAR (\S+)\n.*?^BBX ([^\n]+)\nBITMAP\n(.*?)^ENDCHAR"
    for name, bbox, bitmap in re.findall(pattern, file.read_text(), re.MULTILINE | re.DOTALL):
        width, height, x, y = map(int, bbox.split())
        image = Image.frombytes("1", (width, height), bytes.fromhex(bitmap))
        glyphs[name] = image, -x, height + y
    return glyphs


def xbm(file):
    source = file.read_text()
    properties = {key: int(value) for key, value in re.findall(r"#define \w+_(width|height|x_hot|y_hot) (\d+)", source)}
    bits = bytes(int(value, 16) for value in re.findall(r"0x([\da-fA-F]+)", source.split("{", 1)[1]))
    image = Image.frombytes("1", (properties["width"], properties["height"]), bits, "raw", "1;R")
    return image, properties.get("x_hot", 0), properties.get("y_hot", 0)


def rasterize(source, mask):
    glyph, glyph_x, glyph_y = source
    silhouette, hot_x, hot_y = mask
    image = Image.new("RGBA", silhouette.size)
    image.paste("white", mask=silhouette)
    ink = Image.new("1", silhouette.size)
    ink.paste(glyph, (hot_x - glyph_x, hot_y - glyph_y))
    # The X11 mask controls opacity even if the source bitmap has extra bits.
    image.paste("black", mask=Image.composite(ink, Image.new("1", silhouette.size), silhouette))
    return image, hot_x, hot_y


def write_cursor(destination, frames, staging):
    rows = []
    for size, scale, (image, hot_x, hot_y) in frames:
        name = f"{size}.png"
        image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST).save(staging / name)
        rows.append(f"{size} {hot_x * scale} {hot_y * scale} {name}\n")
    subprocess.run(["xcursorgen", "-", str(destination)], cwd=staging, input="".join(rows), text=True, check=True)


def build(font, motif_bitmaps):
    glyphs = x11_glyphs(font)
    DESTINATION.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        staging = Path(tmp)
        for name, source in glyphs.items():
            if name.endswith("_mask"):
                continue
            cursor = rasterize(source, glyphs[f"{name}_mask"])
            write_cursor(DESTINATION / name, [(16 * scale, scale, cursor) for scale in (1, 2, 3, 4)], staging)

        hourglasses = {}
        for size in (16, 32):
            image, x, y = xbm(motif_bitmaps / f"xm_hour{size}")
            mask, _, _ = xbm(motif_bitmaps / f"xm_hour{size}m")
            hourglasses[size] = rasterize((image, x, y), (mask, x, y))
        write_cursor(DESTINATION / "hourglass", [
            (16, 1, hourglasses[16]), (32, 1, hourglasses[32]),
            (48, 3, hourglasses[16]), (64, 2, hourglasses[32]),
        ], staging)

    for target, names in ALIASES.items():
        for name in names:
            path = DESTINATION / name
            path.unlink(missing_ok=True)
            path.symlink_to(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path, help="X.Org font-cursor-misc cursor.bdf")
    parser.add_argument("motif_bitmaps", type=Path, help="Motif bitmaps directory with xm_hour16 and xm_hour32")
    args = parser.parse_args()
    build(args.font, args.motif_bitmaps)
