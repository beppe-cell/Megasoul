#!/usr/bin/env python3
"""Hand-placed box cutter for single key frames: the hand is left exactly as drawn, the cutter's
handle comes out of the bottom of the fist (pinky side) and the blade follows; drawn pixel by pixel
with the cutter's own colours. Positions are given per frame by hand (fist bottom x, y, lean).

  python tools/handcut.py strip.png --fw 80 --keys "0:20,93,-0.15 4:21,94,-0.1" --out keys.png
"""
import argparse

import numpy as np
from PIL import Image

OUT = (11, 13, 18); RED = (178, 34, 38); RED_D = (112, 20, 26); GREY = (120, 118, 122)
BLADE = (214, 204, 186); BLADE_D = (140, 132, 122)


def draw_cutter(f, bx, by, lean=-.15, handle=5, blade=4):
    """Handle 2 px wide (light/dark red, grey slider) from the fist's bottom edge down, then the
    blade 1-2 px narrowing to a tip; heavy dark outline on both sides; lean = px sideways per row."""
    H, W = f.shape[:2]

    def put(x, y, col):
        if 0 <= y < H and 0 <= x < W:
            f[y, x] = list(col) + [255]
    for t in range(handle + blade + 1):
        y = by + t; x0 = bx + int(round(lean * t))
        if t < handle:
            put(x0 - 1, y, OUT); put(x0, y, GREY if t == 2 else RED); put(x0 + 1, y, RED_D); put(x0 + 2, y, OUT)
        elif t < handle + blade:
            put(x0 - 1, y, OUT); put(x0, y, BLADE); put(x0 + 1, y, BLADE_D if t < handle + blade - 1 else OUT)
            put(x0 + 2, y, OUT)
        else:
            put(x0, y, OUT)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--keys", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    im = np.array(Image.open(a.strip).convert("RGBA")); out = []
    for k in a.keys.split():
        i, v = k.split(":"); bx, by, lean = v.split(",")
        f = im[:, int(i) * a.fw:(int(i) + 1) * a.fw].copy()
        draw_cutter(f, int(bx), int(by), float(lean)); out.append(f)
    Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out)


if __name__ == "__main__":
    main()
