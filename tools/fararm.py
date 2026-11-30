#!/usr/bin/env python3
"""Make a FAR-arm (back arm) punch in a side view from frames Gemini drew with the near arm.

Gemini draws every side-view action with the NEAR arm. This tool takes the punching arm out of a
near-arm frame, shades it (far side, in shadow), and pastes it BEHIND the torso of a guard frame:
only the pixels the body does not cover show, so the shoulder stays hidden and the near arm stays
in guard. Same base body in every frame = no shaking between frames.

  python tools/fararm.py BASE ARM_SRC OUT [--dx 0 --dy 0 --shade 0.72 --retract 0]
ARM_SRC: frame facing right whose NEAR arm punches; the arm = pixels in front of the belly line,
below the chin. --retract N moves the arm N px back (into the body) for chamber/half frames.
"""
import argparse

import numpy as np
from PIL import Image


def load(p):
    return np.array(Image.open(p).convert("RGBA"))


def palette():
    cols = [l.strip().lstrip("#") for l in open("art/palette/player.hex") if l.strip()]
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in cols])


def shirt(a):
    op = a[..., 3] > 0
    r, g = a[..., 0].astype(int), a[..., 1].astype(int)
    return op & (r > 90) & (r - g > 50)


def torso_x(a):
    return int(round(np.nonzero(shirt(a))[1].mean()))


def arm_of(a):
    """Pixels of the forward arm: in front of the belly line, between shirt top and waist."""
    s = shirt(a)
    ys = np.nonzero(s.any(1))[0]
    top, bot = ys.min(), ys.max()
    belly = s[bot - 8:bot - 2]
    front = np.nonzero(belly.any(0))[0].max()
    op = a[..., 3] > 0
    m = op.copy()
    m[:top + 1] = False
    m[bot - 6:] = False
    m[:, :front + 2] = False
    return m, front, top


def shade(a, m, k):
    P = palette()
    out = a.copy()
    rgb = a[m][:, :3].astype(float) * k
    d = ((rgb[:, None, :] - P[None]) ** 2).sum(-1)
    out[m, :3] = P[d.argmin(1)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base"); ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--dx", type=int, default=0); ap.add_argument("--dy", type=int, default=0)
    ap.add_argument("--shade", type=float, default=0.72); ap.add_argument("--retract", type=int, default=0)
    a = ap.parse_args()
    B, S = load(a.base), load(a.src)
    m, sfront, stop = arm_of(S)
    # the arm root sits at the base's chest front, at the base's shoulder height
    sb = shirt(B); bys = np.nonzero(sb.any(1))[0]
    bbot = bys.max()
    bfront = np.nonzero(sb[bbot - 8:bbot - 2].any(0))[0].max()
    ox = bfront - sfront - a.retract + a.dx
    oy = bys.min() - stop + a.dy
    arm = shade(S, m, a.shade)
    out = B.copy()
    ys, xs = np.nonzero(m)
    ty, tx = ys + oy, xs + ox
    ok = (ty >= 0) & (ty < B.shape[0]) & (tx >= 0) & (tx < B.shape[1])
    ys, xs, ty, tx = ys[ok], xs[ok], ty[ok], tx[ok]
    behind = B[ty, tx, 3] == 0                      # far arm: only where the body leaves room
    out[ty[behind], tx[behind]] = arm[ys[behind], xs[behind]]
    Image.fromarray(out, "RGBA").save(a.out)


if __name__ == "__main__":
    main()
