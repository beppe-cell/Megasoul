#!/usr/bin/env python3
"""Front view: swap which leg steps by mirroring the legs (trousers and shoes below the hip)
about the middle of the hips, keeping the upper body and a carried prop where they are.

  python tools/frontlegs.py IN.png OUT.png [--hip ROW]
The hip row defaults to the lowest row of the cardigan/shirt mass. Prop pixels (light, e.g. a
white chair) stay put and are drawn behind the mirrored legs.
"""
import argparse

import numpy as np
from PIL import Image


def mirror_legs(a, hip=None):
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    cloth = op & (((r > 70) & (r < 150) & (g > 45) & (g < 110) & (b < 85) & (r - b > 22)) | ((r > 110) & (g < 95) & (r - b > 25)))
    if hip is None:
        hip = int(np.percentile(np.nonzero(cloth)[0], 97)) - 2
    h, w = op.shape
    light = op & (lum > 120)                     # the white chair
    near = light.copy()
    for _ in range(2):                           # and its dark outline
        g2 = near.copy(); g2[1:] |= near[:-1]; g2[:-1] |= near[1:]; g2[:, 1:] |= near[:, :-1]; g2[:, :-1] |= near[:, 1:]
        near = g2
    dark = op & ~near
    # trousers just under the hip line set the hip span and the mirror axis
    xs = np.nonzero(dark[hip + 2:hip + 8].any(0))[0]
    runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    run = max(runs, key=len)                     # widest dark run = the trousers
    lo, hi = run.min(), run.max()
    cx = (lo + hi) / 2
    band = np.zeros((h, w), bool)
    band[hip:, max(lo - 14, 0):min(hi + 15, w)] = True
    legs = dark & band
    out = a.copy()
    out[legs] = 0
    for y, x in zip(*np.nonzero(legs)):
        nx = int(round(2 * cx - x))
        if 0 <= nx < w:
            out[y, nx] = a[y, x]
    for _ in range(2):                           # pin-holes inside the legs
        o = out[..., 3] > 0
        for y in range(hip, h - 1):
            for x in range(1, w - 1):
                if not o[y, x] and o[y, x - 1] and o[y, x + 1] and band[y, x]:
                    out[y, x] = out[y, x - 1]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--hip", type=int)
    a = ap.parse_args()
    Image.fromarray(mirror_legs(np.array(Image.open(a.inp).convert("RGBA")), a.hip), "RGBA").save(a.out)
