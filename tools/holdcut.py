#!/usr/bin/env python3
"""Box cutter held RIGIDLY in the right hand over a whole strip (walk, run, idle).

Per frame the right arm is found (front: image-left arm, back: image-right arm, side: the far arm =
the near arm half a cycle later); its END is the fist and the forearm axis is elbow -> fist.
The cutter is fixed in the hand's own frame: the same grip point (fist centre) and the same angle
from the forearm in EVERY frame, so it turns with the wrist and the forearm. Fist position and
forearm angle are smoothed over neighbouring frames (cyclic median), so the grip never jumps.
The handle starts inside the fist: the fist (its pixels and outline) is drawn back over it.
A check fails loudly if a frame's fist is on the wrong side or jumps.

  python tools/holdcut.py strip.png --fw 80 --view front|back|side [--blade-only] --out x.png
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fistbottom import _comps  # noqa: E402

OUT = (11, 13, 18); RED = (178, 34, 38); RED_D = (112, 20, 26); GREY = (120, 118, 122)
BLADE = (214, 204, 186); BLADE_D = (140, 132, 122)
# angle of the cutter from the forearm (degrees, + = counter-clockwise on screen), and its length
GRIP = {"front": (20, 4, 4),       # at the viewer: out of the bottom of the fist, a little outward
        "back": (180 - 40, 4, 6),   # away from the viewer = up the screen, peeking past the forearm's outside
        "side": (-115, 5, 5)}       # forward and slightly up


def polo_cx(f):
    r, g, b, a = [f[..., k].astype(int) for k in range(4)]
    return int(np.median(np.nonzero((a > 0) & (r > 110) & (g < 70) & (b < 80))[1]))


def arm_end(f, x0, x1, y_top=52, y1=104):
    """(tip_x, tip_y, angle_deg of elbow->fist, fist pixel mask) of the biggest bare arm in [x0, x1)."""
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    lum = .3 * r + .59 * g + .11 * b
    skin = (a > 0) & (lum >= 55) & (r > b + 12) & (r < 235) & ~((r > 110) & (g < 70))
    skin[:y_top] = False; skin[y1:] = False; skin[:, :max(0, x0)] = False; skin[:, x1:] = False
    cs = [c for c in _comps(skin) if len(c) >= 15]
    if not cs:
        return None
    arm = max(cs, key=len)
    top = arm[arm[:, 0].argmin()]
    tip = arm[((arm - top) ** 2).sum(1).argmax()]
    d2 = ((arm - tip) ** 2).sum(1)
    fore = arm[(d2 > 20) & (d2 < 170)]
    v = (tip - fore.mean(0)) if len(fore) else np.array([1.0, 0.0])
    ang = math.degrees(math.atan2(v[0], v[1]))          # screen angle of (dx, dy): atan2(dy, dx)
    return float(tip[1]), float(tip[0]), ang, arm


def hand_mask(f, arm, tip_xy, ang, length=6.5):
    """The HAND's own silhouette: the arm's skin pixels within `length` px of its end along the
    forearm, plus the dark outline pixels touching them (not a circle: no polo, no trousers)."""
    tx, ty = tip_xy; dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    H, W = f.shape[:2]
    m = np.zeros((H, W), bool)
    for y, x in arm:
        if (x - tx) * dx + (y - ty) * dy > -length:
            m[y, x] = True
    for y in range(H):                                  # fill each row: the hand's shadows too
        xs_ = np.nonzero(m[y])[0]
        if len(xs_):
            m[y, xs_.min():xs_.max() + 1] = True
    for x in range(W):
        ys_ = np.nonzero(m[:, x])[0]
        if len(ys_):
            m[ys_.min():ys_.max() + 1, x] = True
    m &= f[..., 3] > 0
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    dark = (a > 0) & ((.3 * r + .59 * g + .11 * b) < 48)
    grow = np.zeros_like(m)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            grow |= np.roll(np.roll(m, oy, 0), ox, 1)
    return m | (grow & dark)


def smooth(vals, angles=False):
    """Cyclic median of each value with its two neighbours (angles unwrapped around the centre)."""
    n = len(vals); out = []
    for i in range(n):
        w = [vals[(i - 1) % n], vals[i], vals[(i + 1) % n]]
        if angles:
            w = [vals[i] + ((x - vals[i] + 180) % 360 - 180) for x in w]
        out.append(sorted(w)[1])
    return out


def draw_cutter(c, x0, y0, ang, handle, blade):
    """Cutter from (x0, y0) along screen angle `ang`: 2 px wide, outlined, handle then blade."""
    H, W = c.shape[:2]
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); nx, ny = -dy, dx
    L = handle + blade

    def put(x, y, col):
        x, y = int(round(x)), int(round(y))
        if 0 <= y < H and 0 <= x < W:
            c[y, x] = list(col) + [255]
    ts = np.arange(0, L + .01, .5)
    for t in ts:                                       # outline first
        px, py = x0 + dx * t, y0 + dy * t
        put(px - nx, py - ny, OUT); put(px + 2 * nx, py + 2 * ny, OUT)
    put(x0 + dx * (L + .5), y0 + dy * (L + .5), OUT); put(x0 + dx * (L + .5) + nx, y0 + dy * (L + .5) + ny, OUT)
    for t in ts:
        px, py = x0 + dx * t, y0 + dy * t
        if t < handle:
            body, dark = (GREY if 2 <= t < 2.5 else RED), RED_D
        else:
            body, dark = BLADE, (BLADE_D if t < L - .5 else OUT)
        put(px, py, body); put(px + nx, py + ny, dark)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--view", choices=["front", "back", "side"], required=True)
    ap.add_argument("--blade-only", action="store_true", help="side: the hidden far fist is not drawn")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    im = np.array(Image.open(a.strip).convert("RGBA")); fw = a.fw; n = im.shape[1] // fw
    frames = [im[:, i * fw:(i + 1) * fw] for i in range(n)]
    ends = []
    for i, f in enumerate(frames):
        if a.view == "side":                           # far arm = near arm half a cycle later
            src = frames[(i + n // 2) % n]; e = arm_end(src, 0, fw)
        else:
            cx = polo_cx(f)
            e = arm_end(f, 0, cx - 6) if a.view == "front" else arm_end(f, cx + 6, fw)
            if e is not None:                           # right hand side check
                ok = e[0] < cx if a.view == "front" else e[0] > cx
                assert ok, f"frame {i}: fist on the wrong side ({e[0]:.0f} vs polo {cx})"
        assert e is not None, f"frame {i}: no right arm found"
        ends.append(e)
    xs = smooth([e[0] for e in ends]); ys = smooth([e[1] for e in ends]); angs = smooth([e[2] for e in ends], True)
    rot, handle, blade = GRIP[a.view]
    out = []
    for i, f in enumerate(frames):
        tx, ty, fa = xs[i], ys[i], angs[i]
        back_in = {"front": -.5, "back": 2.5, "side": 2.5}[a.view]   # front: from the fist's bottom edge
        fx, fy = tx - math.cos(math.radians(fa)) * back_in, ty - math.sin(math.radians(fa)) * back_in
        src = frames[(i + n // 2) % n] if a.view == "side" else f
        # front/side: the fist closes over the handle; back: the cutter points away, behind the whole arm
        fist = hand_mask(src, ends[i][3], (ends[i][0], ends[i][1]), ends[i][2],
                         length=99 if a.view == "back" else 6.5)
        if a.view == "side":                           # far hand: own layer BEHIND the character
            layer = np.zeros_like(f)
            if not a.blade_only:
                layer[fist] = src[fist]; layer[fist, :3] = (src[fist, :3] * .78).astype(np.uint8)
            draw_cutter(layer, fx, fy, fa + rot, handle, blade)
            if not a.blade_only:
                layer[fist] = src[fist]; layer[fist, :3] = (src[fist, :3] * .78).astype(np.uint8)
            c = layer.copy(); m = f[..., 3] > 0; c[m] = f[m]
        else:
            c = f.copy()
            r_ = rot if a.view == "front" else -rot       # back: tilt towards the outside (image right)
            draw_cutter(c, fx, fy, fa + r_, handle, blade)
            c[fist] = f[fist]                          # the hand (or the arm) closes over the handle
        out.append(c)
    jumps = [math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]) for i in range(n)]
    print(a.out, n, "frames; max fist move between frames %.1f px" % max(jumps))
    Image.fromarray(np.concatenate(out, 1)).save(a.out)


if __name__ == "__main__":
    main()
