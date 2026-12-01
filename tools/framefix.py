#!/usr/bin/env python3
"""Steady a cut Gemini strip: lock the head and shape the bounce.

  python tools/framefix.py strip.png --fw 80 --out out.png \
      [--headlock 1] [--headrows 34] [--lift 7:6,8:8] [--body 2:1,3:2] [--unbrown]

--headlock N  the head of frame N (1-based) replaces the head of every frame, at that frame's
              own head position: redrawn faces and hair "boil" from frame to frame, a locked head
              does not. Only head pixels above the collar are replaced.
--lift i:px   lift the WHOLE frame i by px (flight: both feet off the ground).
--body i:px   move only the upper body (down to the shirt hem) of frame i DOWN by px (positive)
              or up (negative), feet untouched: compression at contact, stretch at push-off.
"""
import argparse

import numpy as np
from PIL import Image


def shirt_hem(f):
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    sh = op & (r > 70) & (r - g > 40)
    return np.nonzero(sh.any(1))[0].max()


def collar(f):
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    sh = op & (r > 70) & (r - g > 40)
    return np.nonzero(sh.any(1))[0].min()


def move_upper(f, dy):
    if not dy:
        return f
    sb = shirt_hem(f)
    up = f[:sb + 1].copy()
    g = np.zeros_like(f); g[sb + 1:] = f[sb + 1:]
    if dy < 0:
        for k in range(-dy):
            g[sb - k] = f[sb]
    t = np.zeros_like(f)
    t[max(0, dy):sb + 1 + dy] = up[max(0, -dy):]
    m = t[..., 3] > 0; g[m] = t[m]
    return g


def fix_brown(f):
    """Gemini drifts the charcoal trousers and black shoes to brown: below the shirt hem, map
    brownish dark pixels onto the trouser/shoe ramp by brightness."""
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    L = r * .3 + g * .59 + b * .11
    m = op & (r > b + 4) & (r - g < 40) & (L < 75)
    m[:shirt_hem(f) + 1] = False
    for sel, c in ((m & (L < 30), (9, 6, 14)), (m & (L >= 30) & (L < 44), (24, 22, 28)),
                   (m & (L >= 44) & (L < 56), (28, 29, 36)), (m & (L >= 56), (32, 34, 43))):
        f[sel, :3] = c


def pairs(s):
    return {int(k) - 1: int(v) for k, v in (p.split(":") for p in s.split(","))} if s else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--headlock", type=int); ap.add_argument("--headrows", type=int, default=34)
    ap.add_argument("--lift"); ap.add_argument("--body")
    ap.add_argument("--unbrown", action="store_true", help="brownish trouser/shoe pixels below the shirt hem back to the trouser ramp")
    a = ap.parse_args()
    s = np.array(Image.open(a.strip).convert("RGBA"))
    fr = [s[:, a.fw * i:a.fw * (i + 1)].copy() for i in range(s.shape[1] // a.fw)]
    if a.headlock:
        src = fr[a.headlock - 1]; op = src[..., 3] > 0
        top = np.nonzero(op.any(1))[0].min(); cut = min(top + a.headrows, collar(src))
        head = src[top:cut].copy()
        for i, f in enumerate(fr):
            o = f[..., 3] > 0; t = np.nonzero(o.any(1))[0].min()
            f[t:t + head.shape[0]] = 0                   # old head out (same rows: no gap at the chin)
            f[t:t + head.shape[0]][head[..., 3] > 0] = head[head[..., 3] > 0]
    if a.unbrown:
        for f in fr:
            fix_brown(f)
    for i, dy in pairs(a.body).items():
        fr[i] = move_upper(fr[i], dy)
    for i, l in pairs(a.lift).items():
        fr[i] = np.roll(fr[i], -l, 0)
    Image.fromarray(np.concatenate(fr, 1)).save(a.out); print(a.out)


if __name__ == "__main__":
    main()
