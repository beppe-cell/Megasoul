#!/usr/bin/env python3
"""Bottom of a hanging fist, the point where a held cutter comes out (pinky side), per frame.
Hand pixels: not outline (luminance >= 40), not the red polo, inside an x-range (the arm's side).
by = row under the lowest hand pixel, bx = the outer edge of that row (left or right arm).
  python tools/fistbottom.py strip.png --fw 80 --x0 8 --x1 30
"""
import argparse

import numpy as np
from PIL import Image


def fist_bottom(f, x0, x1, y0=60, outer="left", y1=104):
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    lum = .3 * r + .59 * g + .11 * b
    hand = (a > 0) & (lum >= 40) & ~((r > 110) & (g < 70)) & (r > b)   # skin, not trousers/polo
    hand[:y0] = False; hand[y1:] = False; hand[:, :x0] = False; hand[:, x1:] = False   # not the shoes
    ys, xs = np.nonzero(hand)
    if not len(ys):
        return None
    yb = ys.max()
    row = xs[ys == yb]
    return (int(row.min()) if outer == "left" else int(row.max()) - 1), int(yb + 1)


def _comps(m):
    H, W = m.shape; seen = np.zeros_like(m); out = []
    for y0_, x0_ in zip(*np.nonzero(m)):
        if seen[y0_, x0_]:
            continue
        st = [(y0_, x0_)]; seen[y0_, x0_] = 1; c = []
        while st:
            y, x = st.pop(); c.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = 1; st.append((yy, xx))
        out.append(np.array(c))
    return out


def fist_tip(f, x0, x1, outer="left", y_top=52, y1=104):
    """Bottom of the fist at the END of the arm, also when the arm is bent (running): the arm is
    the biggest bare-skin component on that side; its hand is the point farthest from the arm's top
    (the shoulder); the fist is the skin within 5 px of it; returns its outer-edge x and the row
    under it."""
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    lum = .3 * r + .59 * g + .11 * b
    skin = (a > 0) & (lum >= 55) & (r > b + 12) & (r < 235) & ~((r > 110) & (g < 70))
    skin[:y_top] = False; skin[y1:] = False; skin[:, :x0] = False; skin[:, x1:] = False
    cs = [c for c in _comps(skin) if len(c) >= 15]
    if not cs:
        return None
    arm = max(cs, key=len)
    top = arm[arm[:, 0].argmin()]
    tip = arm[((arm - top) ** 2).sum(1).argmax()]
    fist = arm[((arm - tip) ** 2).sum(1) <= 25]
    yb = fist[:, 0].max(); row = fist[fist[:, 0] == yb][:, 1]
    return (int(row.min()) if outer == "left" else int(row.max()) - 1), int(yb + 1)


def fist_axis(f, x0, x1, y_top=52, y1=104):
    """(tip x, tip y, dx, dy): the arm's end point and the forearm direction elbow -> fist."""
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    lum = .3 * r + .59 * g + .11 * b
    skin = (a > 0) & (lum >= 55) & (r > b + 12) & (r < 235) & ~((r > 110) & (g < 70))
    skin[:y_top] = False; skin[y1:] = False; skin[:, :x0] = False; skin[:, x1:] = False
    cs = [c for c in _comps(skin) if len(c) >= 15]
    if not cs:
        return None
    arm = max(cs, key=len)
    top = arm[arm[:, 0].argmin()]
    tip = arm[((arm - top) ** 2).sum(1).argmax()]
    d2 = ((arm - tip) ** 2).sum(1)
    fore = arm[(d2 > 25) & (d2 < 160)]
    if not len(fore):
        return int(tip[1]), int(tip[0]), 0.0, 1.0
    v = tip - fore.mean(0); v = v / (np.linalg.norm(v) + 1e-9)
    return int(tip[1]), int(tip[0]), float(v[1]), float(v[0])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--x0", type=int, required=True); ap.add_argument("--x1", type=int, required=True)
    ap.add_argument("--outer", choices=["left", "right"], default="left",
                    help="which edge of the fist is the outside (the handle hugs it)")
    a = ap.parse_args(); im = np.array(Image.open(a.strip).convert("RGBA"))
    for i in range(im.shape[1] // a.fw):
        print(i, fist_bottom(im[:, i * a.fw:(i + 1) * a.fw], a.x0, a.x1, outer=a.outer))
