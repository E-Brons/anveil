#!/usr/bin/env python3
"""CDG colorize — post-process rendered PNG to apply wire color conventions.

Reads wire_colors.json (emitted by generate.py alongside the CDDX) and
redraws each wire segment in its designated color over the black-on-white PNG.

Usage:
    python colorize.py <circuit.png> [--colors <wire_colors.json>]
"""

import argparse
import json
import pathlib
import sys

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("ERROR: pip install Pillow")
    sys.exit(1)

WIRE_COLORS = {
    "gnd":            (32,   32,  32),   # #202020 — GND (near-black)
    "vcc":            (21,  101, 192),   # #1565C0 — main 3.3 V rail (blue)
    "vcc_5v":         (239, 108,   0),   # #EF6C00 — 5 V / VBUS (orange)
    "signal_analog":  (0,   172, 193),   # #00ACC1 — analog signals (cyan, rare)
    "signal_digital": (46,  125,  50),   # #2E7D32 — digital/GPIO (green, dominant)
    "control":        (46,  125,  50),   # #2E7D32 — control/dashed (green)
    "earth":          (200, 176,   0),   # #C8B000 — earth/PE (yellow)
}

LINE_WIDTH = 3  # px — slightly wider than circuit-diagram's default 2 px


def colorize(png_path, colors_path, out_path=None):
    img  = Image.open(png_path).convert("RGB")
    draw = ImageDraw.Draw(img)

    with open(colors_path) as f:
        segments = json.load(f)

    for seg in segments:
        x1, y1, x2, y2, wtype = seg
        color = WIRE_COLORS.get(wtype, WIRE_COLORS["signal_digital"])
        draw.line([(x1, y1), (x2, y2)], fill=color, width=LINE_WIDTH)

    out = out_path or png_path
    img.save(str(out))
    print(f"Colorized: {out}  ({len(segments)} segments)")
    return out


def main():
    parser = argparse.ArgumentParser(description="CDG Wire Colorizer")
    parser.add_argument("png",      help="Path to rendered circuit PNG")
    parser.add_argument("--colors", help="Path to wire_colors.json (default: <png_dir>/wire_colors.json)")
    args = parser.parse_args()

    png_path    = pathlib.Path(args.png)
    colors_path = pathlib.Path(args.colors) if args.colors else png_path.parent / "wire_colors.json"

    if not png_path.exists():
        print(f"ERROR: {png_path} not found")
        sys.exit(1)
    if not colors_path.exists():
        print(f"ERROR: {colors_path} not found — run generate.py first")
        sys.exit(1)

    colorize(str(png_path), str(colors_path))


if __name__ == "__main__":
    main()
