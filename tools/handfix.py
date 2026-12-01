#!/usr/bin/env python3
"""Replace Gemini's melted hands with the concept's real fists. The fists are cut from a good
frame (default: the front idle): the bottom HAND_ROWS rows of each skin component, left and right.
In every frame of the strip each arm's skin component gets the matching fist pasted at its
bottom centre (old hand pixels cleared first).

  python tools/handfix.py strip.png --fw 80 --src art/sprites/player/frames/src/bare/idle-front-1.png --out out.png
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spriteclean import components  # noqa: E402

HAND_ROWS = 10


def skin(a):
    r, g, b = (a[..., k].astype(int) for k in range(3))
    lum = r * .3 + g * .59 + b * .11
    shirt = (r > 70) & (r - g > 40)
    return (a[..., 3] > 0) & (lum > 45) & (r > b + 3) & (r - g < 70) & (b > .55 * r) & ~shirt


def arm_blobs(a):
    """Skin components below the chin, biggest two, sorted left to right."""
    op = a[..., 3] > 0
    r, g, b = (a[..., k].astype(int) for k in range(3))
    shirt = op & (r > 70) & (r - g > 40)
    collar = np.nonzero(shirt.any(1))[0].min()
    m = skin(a); m[:collar + 6] = False
    lab, sz = components(m)
    ids = sorted(range(1, len(sz)), key=lambda k: -sz[k])[:2]
    blobs = [lab == k for k in ids if sz[k] > 15]
    return sorted(blobs, key=lambda bm: np.nonzero(bm)[1].mean())


def cut_fist(a, bm):
    ys, xs = np.nonzero(bm)
    bot = ys.max(); top = bot - HAND_ROWS + 1
    cols = xs[ys >= top]
    x0, x1 = cols.min() - 1, cols.max() + 2
    piece = a[top - 1:bot + 2, x0:x1].copy()
    # keep skin + its outline only
    keep = skin(piece)
    p = np.pad(keep, 1); ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & (piece[..., 3] > 0)
    piece[~(keep | ring)] = 0
    return piece


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--src", default="art/sprites/player/frames/src/bare/idle-front-1.png")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src = np.array(Image.open(a.src).convert("RGBA"))
    fists = [cut_fist(src, bm) for bm in arm_blobs(src)]
    s = np.array(Image.open(a.strip).convert("RGBA"))
    out = []
    for i in range(s.shape[1] // a.fw):
        f = s[:, a.fw * i:a.fw * (i + 1)].copy()
        blobs = arm_blobs(f)
        r0, g0, b0 = (f[..., k2].astype(int) for k2 in range(3))
        shirt = (f[..., 3] > 0) & (r0 > 70) & (r0 - g0 > 40)
        inside = np.zeros_like(shirt)                   # pixels within the torso's outline, row by row
        for yy in np.nonzero(shirt.any(1))[0]:
            xs_ = np.nonzero(shirt[yy])[0]
            inside[yy, xs_.min():xs_.max() + 1] = True
        SHIRT = np.array([113, 28, 34, 255], np.uint8)

        def clear(m):
            f[m & inside] = SHIRT                       # over the torso: shirt, not a hole
            f[m & ~inside] = 0
        for k, bm in enumerate(blobs):
            fist = fists[min(k, len(fists) - 1)] if len(blobs) == 2 else fists[0]
            ys, xs = np.nonzero(bm)
            bot = ys.max(); hand = bm & (np.arange(f.shape[0])[:, None] > bot - HAND_ROWS)
            cx = int(round(xs[ys > bot - HAND_ROWS].mean()))
            clear(hand)
            # also clear the old hand's outline
            p = np.pad(hand, 2)
            near = np.zeros_like(hand)
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    near |= p[2 + dy:2 + dy + hand.shape[0], 2 + dx:2 + dx + hand.shape[1]]
            r, g, b = (f[..., k2].astype(int) for k2 in range(3))
            dark = (f[..., 3] > 0) & (r * .3 + g * .59 + b * .11 < 22)
            clear(near & dark & (np.arange(f.shape[0])[:, None] > bot - HAND_ROWS + 1))
            h, w = fist.shape[:2]
            y0, x0 = bot + 2 - h, cx - w // 2
            for yy in range(h):
                for xx in range(w):
                    if fist[yy, xx, 3] and 0 <= y0 + yy < f.shape[0] and 0 <= x0 + xx < f.shape[1]:
                        f[y0 + yy, x0 + xx] = fist[yy, xx]
        out.append(f)
    Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out)


if __name__ == "__main__":
    main()
