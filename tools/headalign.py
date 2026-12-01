#!/usr/bin/env python3
"""Steady a strip horizontally: every frame is shifted so its HEAD silhouette overlaps the head of
frame 1 as much as possible (best dx by mask overlap, not by the mean x, which jumps with every
redrawn hair lock). Vertical positions are kept (feet on the ground, flight lifts intact).

  python tools/headalign.py strip.png --fw 80 [--rows 34] [--out steady.png]
"""
import argparse

import numpy as np
from PIL import Image


def head_mask(f, rows):
    op = f[..., 3] > 0
    top = np.nonzero(op.any(1))[0].min()
    m = np.zeros_like(op); m[top:top + rows] = op[top:top + rows]
    return m, top


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--rows", type=int, default=34); ap.add_argument("--out")
    a = ap.parse_args()
    s = np.array(Image.open(a.strip).convert("RGBA"))
    fr = [s[:, a.fw * i:a.fw * (i + 1)] for i in range(s.shape[1] // a.fw)]
    ref, rtop = head_mask(fr[0], a.rows)
    out = []
    for f in fr:
        m, top = head_mask(f, a.rows)
        m = np.roll(m, rtop - top, 0)             # compare shapes, not heights
        best = max(range(-8, 9), key=lambda dx: (np.roll(m, dx, 1) & ref).sum() - .01 * abs(dx))
        out.append(np.roll(f, best, 1)); print(best, end=" ")
    print()
    o = a.out or a.strip
    Image.fromarray(np.concatenate(out, 1)).save(o); print(o)


if __name__ == "__main__":
    main()
