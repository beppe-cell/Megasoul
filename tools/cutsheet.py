#!/usr/bin/env python3
"""Cut a Gemini result made from a tools/guidesheet.py guide back into game frames.

The guide was drawn at an exact integer scale, so the result is downsampled by that scale with a
per-block majority (mode) filter, the magenta background keyed out, colours snapped to the
palette, and every cell cut out by the rectangles saved next to the guide. Each cell becomes one
frame (fw x frame_h) with the body centred and the feet on the bottom row, like the guide.

  python tools/cutsheet.py art/raw/guide/walk-right-16-gemini.jpg art/raw/guide/walk-right-16.png.json \
      --palette art/palette/player.hex --fw 64 --out art/sprites/player/frames/src/bare/w16
  -> <out>-00.png ... <out>-15.png and <out>-sheet.png (contact sheet to check)
"""
import argparse
import json
import sys
import os

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spriteclean import components  # noqa: E402

W, H = 1376, 768


def palette(path):
    cols = [l.strip().lstrip("#") for l in open(path) if l.strip() and not l.startswith(";")]
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in cols])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("img"); ap.add_argument("layout"); ap.add_argument("--palette", required=True)
    ap.add_argument("--fw", type=int, default=64); ap.add_argument("--out", required=True)
    ap.add_argument("--tol", type=int, default=90)
    ap.add_argument("--unmark", action="store_true",
                    help="turn the marker leg colours (near grey-blue, far near-black) back into trousers")
    a = ap.parse_args()
    L = json.load(open(a.layout)); s = L["scale"]
    im = Image.open(a.img).convert("RGB").resize((W, H), Image.LANCZOS)
    px = np.array(im).astype(int)
    gw, gh = W // s, H // s
    blocks = px[:gh * s, :gw * s].reshape(gh, s, gw, s, 3).transpose(0, 2, 1, 3, 4).reshape(gh, gw, s * s, 3)
    # background: a block whose majority is magenta-ish
    mag = (blocks[..., 0] > 150) & (blocks[..., 2] > 150) & (blocks[..., 1] < 110)
    # a block counts as background as soon as a quarter of it is magenta: JPEG bleeds the
    # background into the outline, and those purple fringes must not survive as pixels
    bg = mag.sum(-1) >= max(1, s * s // 4)
    # colour: the median of the non-magenta samples, snapped to the palette
    P = palette(a.palette)
    keep = ~mag[..., None]
    med = np.where(keep, blocks, np.nan)
    with np.errstate(all="ignore"):
        col = np.nanmedian(med, axis=2)
    col = np.nan_to_num(col)
    d = ((col[:, :, None, :] - P[None, None]) ** 2).sum(-1)
    snapped = P[d.argmin(-1)]
    rgba = np.zeros((gh, gw, 4), np.uint8); rgba[..., :3] = snapped; rgba[..., 3] = np.where(bg, 0, 255)
    # clean outline: every opaque pixel touching the background becomes the outline colour
    op = rgba[..., 3] > 0
    edge = op & ~(np.pad(op, 1)[:-2, 1:-1] & np.pad(op, 1)[2:, 1:-1] & np.pad(op, 1)[1:-1, :-2] & np.pad(op, 1)[1:-1, 2:])
    rgba[edge, :3] = (11, 13, 18)
    fh = L["frame_h"]; out = []
    for i, c in enumerate(L["cells"]):
        cell = rgba[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]].copy()
        lab, sz = components(cell[..., 3] > 0)
        if len(sz) > 1:                                   # drop specks
            for k in range(1, len(sz)):
                if sz[k] < 12:
                    cell[lab == k] = 0
        f = np.zeros((fh, a.fw, 4), np.uint8)
        op = cell[..., 3] > 0
        if op.any():
            ys, xs = np.nonzero(op)
            ox = a.fw // 2 - (xs.min() + xs.max()) // 2
            oy = fh - 1 - ys.max()
            for y, x in zip(ys, xs):
                ty, tx = y + oy, x + ox
                if 0 <= ty < fh and 0 <= tx < a.fw:
                    f[ty, tx] = cell[y, x]
        if a.unmark:     # the leg colours were only markers for Gemini: back to the real trousers
            M = {(0x56, 0x60, 0x7A): (37, 38, 45), (0x4A, 0x54, 0x68): (32, 34, 43), (0x3C, 0x44, 0x56): (31, 35, 44),
                 (0x2E, 0x34, 0x44): (28, 29, 36), (0x14, 0x12, 0x18): (24, 22, 28)}
            for src, dst in M.items():
                m = (f[..., 0] == src[0]) & (f[..., 1] == src[1]) & (f[..., 2] == src[2]) & (f[..., 3] > 0)
                f[m, :3] = dst
        Image.fromarray(f, "RGBA").save(f"{a.out}-{i:02d}.png"); out.append(f)
    sheet = np.concatenate(out, 1)
    bgc = np.zeros_like(sheet); bgc[..., 1] = 160; bgc[..., 3] = 255
    a_ = sheet[..., 3:4] / 255
    Image.fromarray((sheet[..., :3] * a_ + bgc[..., :3] * (1 - a_)).astype(np.uint8)).save(f"{a.out}-sheet.png")
    print(len(out), "frames ->", a.out + "-NN.png")


if __name__ == "__main__":
    main()
