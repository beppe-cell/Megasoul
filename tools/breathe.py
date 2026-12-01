#!/usr/bin/env python3
"""Idle breathing from ONE clean frame (Gemini idle sheets come out almost static with random
redraw noise, which boils): the upper body (down to the shirt hem) and the hands sink on the
exhale, the head leans forward a little, the legs never move.

  python tools/breathe.py frame.png --out strip.png [--n 16] [--drop 2] [--lean 1]
"""
import argparse
import math

import numpy as np
from PIL import Image


def masks(f):
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    shirt = op & (r > 70) & (r - g > 40)
    sy = np.nonzero(shirt.any(1))[0]
    collar, hem = sy.min(), sy.max()
    lum = r * .3 + g * .59 + b * .11
    skin = op & (lum > 45) & (r > b + 3) & (r - g < 70) & ~shirt
    upper = op.copy(); upper[hem + 1:] = False
    hands = skin.copy(); hands[:hem + 1] = False
    for _ in range(2):                                   # take the hand's outline and shading too
        p = np.pad(hands, 1)
        hands = op & (hands | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    hands[:hem + 1] = False
    head = op.copy(); head[collar + 2:] = False
    return upper | hands, head


def shift(f, m, dx, dy):
    out = f.copy(); out[m] = 0
    ys, xs = np.nonzero(m)
    ty, tx = ys + dy, xs + dx
    ok = (ty >= 0) & (ty < f.shape[0]) & (tx >= 0) & (tx < f.shape[1])
    out[ty[ok], tx[ok]] = f[ys[ok], xs[ok]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frame"); ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=16); ap.add_argument("--drop", type=float, default=2)
    ap.add_argument("--lean", type=float, default=1)
    a = ap.parse_args()
    f = np.array(Image.open(a.frame).convert("RGBA"))
    body, head = masks(f)
    fr = []
    for i in range(a.n):
        b = (1 - math.cos(2 * math.pi * i / a.n)) / 2
        g = shift(f, body, 0, round(a.drop * b))
        bh = (g[..., 3] > 0) & np.roll(head, round(a.drop * b), 0)
        g = shift(g, bh, round(a.lean * b), 0)
        fr.append(g)
    Image.fromarray(np.concatenate(fr, 1)).save(a.out); print(a.out, a.n, "frames")


if __name__ == "__main__":
    main()
