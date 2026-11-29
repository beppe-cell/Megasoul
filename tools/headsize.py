#!/usr/bin/env python3
"""Measure the head of a sprite frame (size of the blob that holds the topmost pixels, cloth
colours excluded), to keep the same scale across animations and views.

  python tools/headsize.py FRAME.png ...      # prints head width x height per frame
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from spriteclean import components  # noqa: E402


def head(a):
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    cardigan = (r > 70) & (r < 150) & (g > 45) & (g < 110) & (b < 85) & (r - b > 22)
    shirt = (r > 110) & (g < 90) & (r - b > 30)                 # red or pink shirt
    trousers = (lum < 55) & (b >= r - 12)
    outline = lum < 30
    m = op & ~cardigan & ~shirt & ~trousers & ~outline
    lab, sizes = components(m)
    ys = np.nonzero(op.any(1))[0]
    if not len(ys):
        return 0, 0
    top = ys.min()
    cands = [k for k in np.unique(lab[top:top + 6]) if k]
    if not cands:
        return 0, 0
    k = max(cands, key=lambda k: sizes[k])
    yy, xx = np.nonzero(lab == k)
    return xx.max() - xx.min() + 1, yy.max() - yy.min() + 1


if __name__ == "__main__":
    for p in sys.argv[1:]:
        w, h = head(np.array(Image.open(p).convert("RGBA")))
        print(f"{p}: head {w}x{h}")
