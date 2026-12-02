#!/usr/bin/env python3
"""Bottom of a hanging fist, the point where a held cutter comes out (pinky side), per frame.
Hand pixels: not outline (luminance >= 40), not the red polo, inside an x-range (the arm's side).
by = row under the lowest hand pixel, bx = leftmost hand pixel of that row.
  python tools/fistbottom.py strip.png --fw 80 --x0 8 --x1 30
"""
import argparse

import numpy as np
from PIL import Image


def fist_bottom(f, x0, x1, y0=60):
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    lum = .3 * r + .59 * g + .11 * b
    hand = (a > 0) & (lum >= 40) & ~((r > 110) & (g < 70)) & (r > b)   # skin, not trousers/polo
    hand[:y0] = False; hand[:, :x0] = False; hand[:, x1:] = False
    ys, xs = np.nonzero(hand)
    if not len(ys):
        return None
    yb = ys.max()
    return int(xs[ys == yb].min()), int(yb + 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--x0", type=int, required=True); ap.add_argument("--x1", type=int, required=True)
    a = ap.parse_args(); im = np.array(Image.open(a.strip).convert("RGBA"))
    for i in range(im.shape[1] // a.fw):
        print(i, fist_bottom(im[:, i * a.fw:(i + 1) * a.fw], a.x0, a.x1))
