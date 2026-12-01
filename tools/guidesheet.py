#!/usr/bin/env python3
"""Guide sheets for Gemini (free tier, 1K output): more frames per sheet at the game's real pixels.

Gemini free outputs 1376x768 (16:9). At our usual import grid (~5.7 source px per game pixel) that
is only ~240x135 game pixels: 4-5 poses. A guide sheet drawn at an exact integer scale (3x =>
458x256 game pixels) holds 2 rows of 8 cells of 57x128. Existing frames are pasted, pixel-exact,
in the KEY cells; the other cells stay empty and Gemini draws only those (in-betweens), copying
pixel size, palette and proportions from the frames beside them. tools/cutsheet.py cuts the
result back by cells at the same scale, so nothing is measured or rescaled by eye.

  python tools/guidesheet.py strip.png --fw 64 --order 0,_,1,_,2,_,3,_,4,_,5,_,6,_,7,_ \
      --out art/raw/guide/walk-right-16.png
  ("_" = empty cell for Gemini; numbers = frame index in the strip)
Writes <out> (attach it to Gemini) and <out>.json (cell rectangles, used by cutsheet.py).
"""
import argparse
import json

import numpy as np
from PIL import Image

W, H = 1376, 768
KEY = (255, 0, 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--order", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=int, default=3); ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--rows", type=int, default=2)
    ap.add_argument("--lines", action="store_true",
                    help="dark-magenta guide lines at the head top and ground of every row (keyed out by cutsheet)")
    a = ap.parse_args()
    strip = np.array(Image.open(a.strip).convert("RGBA"))
    fh = strip.shape[0]
    frames = [strip[:, a.fw * i:a.fw * (i + 1)] for i in range(strip.shape[1] // a.fw)]
    gw, gh = W // a.scale, H // a.scale                      # sheet in game pixels
    cw, ch = gw // a.cols, gh // a.rows
    order = a.order.split(",")
    canvas = np.zeros((gh, gw, 4), np.uint8); canvas[..., :3] = KEY; canvas[..., 3] = 255
    cells = []
    for i, o in enumerate(order):
        r, c = divmod(i, a.cols)
        x0, y0 = c * cw, r * ch
        cells.append({"x": x0, "y": y0, "w": cw, "h": ch, "src": None if o == "_" else int(o)})
        if o == "_":
            continue
        f = frames[int(o)]
        op = f[..., 3] > 0
        xs = np.nonzero(op.any(0))[0]
        cx = (xs.min() + xs.max()) // 2                       # centre the body in the cell
        ox = x0 + cw // 2 - cx
        oy = y0 + ch - fh                                     # feet on the cell's bottom row
        for yy in range(fh):
            for xx in np.nonzero(op[yy])[0]:
                tx, ty = ox + xx, oy + yy
                if x0 <= tx < x0 + cw and y0 <= ty < y0 + ch:
                    canvas[ty, tx] = f[yy, xx]
    if a.lines:                                              # head-top and ground lines: scale anchors
        keys_ = [frames[int(o)] for o in order if o != "_"]
        top = min(np.nonzero((f[..., 3] > 0).any(1))[0].min() for f in keys_) + ch - fh
        for r in range(a.rows):
            for y in (r * ch + top - 1, r * ch + ch - 1 + 0):
                if 0 <= y < gh:
                    row = canvas[y]; empty = row[..., 0] == KEY[0]
                    row[empty & (np.arange(gw) % 2 == 0)] = (192, 0, 192, 255)
    img = Image.fromarray(canvas, "RGBA").convert("RGB").resize((gw * a.scale, gh * a.scale), Image.NEAREST)
    full = Image.new("RGB", (W, H), KEY); full.paste(img, (0, 0))
    full.save(a.out)
    json.dump({"scale": a.scale, "cell_w": cw, "cell_h": ch, "cells": cells, "frame_h": fh},
              open(a.out + ".json", "w"), indent=1)
    print(a.out, f"{len(cells)} cells of {cw}x{ch} game px, scale {a.scale}")


if __name__ == "__main__":
    main()
