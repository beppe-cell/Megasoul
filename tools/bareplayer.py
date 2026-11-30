#!/usr/bin/env python3
"""Make the weapon-free ("bare") player strips, so any weapon can be drawn in the hand later.

  python tools/bareplayer.py            # all animations -> art/sprites/player/bare/<anim>.png

- side views: the left-facing strips are already the right-facing frames with the cutter
  removed (propmask capsules) and mirrored; right-bare = those frames mirrored back.
- front / back: the cutter hangs below the right fist (image left from the front, image right
  from behind). In that half, below the fist's top, red/maroon handle pixels and light blade
  pixels that are not skin and the dark outline around them are removed; the fist is closed
  with an outline; spriteclean tidies the edge.
Each bare frame keeps the fist: art/anims/weapon_anchors.json records where the weapon goes.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spriteclean import clean_frame, components  # noqa: E402

OUT = "art/sprites/player/bare"
OUTLINE = (11, 13, 18, 255)


def strip_fb(a, view):
    """Front/back: below the top of the bare forearm on the hand side nothing is red except the
    cutter (the sleeve ends above it). The red cutter pixels give its box; in that box (grown 3 px)
    everything goes except the fist (skin above the cutter's middle) and the bluish trousers; then
    the edge is re-outlined. The blade has the skin colour, so it is found only through the box."""
    a = a.copy()
    h, w = a.shape[:2]
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    xs = np.arange(w)[None, :].repeat(h, 0)
    ys = np.arange(h)[:, None].repeat(w, 1)
    cols = np.nonzero(op.any(0))[0]
    mid = (cols.min() + cols.max()) / 2
    half = (xs < mid) if view == "front" else (xs > mid)
    skin = op & (lum > 95) & (r > b + 5) & (r - g < 60)
    top = np.nonzero(op.any(1))[0].min()
    arm = skin & half & (ys > top + 25)
    if not arm.any():
        return a, None
    arm_top = np.nonzero(arm)[0].min()
    red = op & half & (ys > arm_top + 4) & (r > 55) & (r - g > 25) & (r - b > 15)
    lab, s = components(red)
    if len(s) < 2:
        return a, None
    seed = np.zeros_like(red)
    for k in range(1, len(s)):
        if s[k] >= 3:
            seed |= lab == k
    if not seed.any():
        return a, None
    sy, sx = np.nonzero(seed)
    y0, y1, x0, x1 = sy.min() - 2, sy.max() + 5, sx.min() - 3, sx.max() + 3
    box = (ys >= y0) & (ys <= y1) & (xs >= x0) & (xs <= x1) & half
    fist = skin & (ys < sy.mean()) & box
    trousers = op & (lum < 60) & (b > r + 2) & (lum > 9)
    prop = box & op & ~fist & ~trousers
    a[prop] = 0
    op2 = a[..., 3] > 0
    lab2, s2 = components(op2)
    for k in range(1, len(s2)):
        if s2[k] < 25:
            a[lab2 == k] = 0
    fy, fx = np.nonzero(arm)
    low = fy >= fy.max() - 5
    anchor = [int(round(fx[low].mean())), int(min(fy.max(), sy.mean())), 90.0]
    return clean_frame(a), anchor


def main():
    os.makedirs(OUT, exist_ok=True)
    D = json.load(open("art/sprites/player/animations.json", encoding="utf-8"))["animations"]
    anchors = {}
    for name, e in D.items():
        fw = e["frame_size"][0]
        im = np.array(Image.open(e["strip"]).convert("RGBA"))
        n = im.shape[1] // fw
        frames = [im[:, fw * i:fw * (i + 1)] for i in range(n)]
        view = name.rsplit("_", 1)[-1]
        if view == "left":
            out = frames
        elif view == "right" and f"{name[:-6]}_left" in D:
            L = np.array(Image.open(D[f"{name[:-6]}_left"]["strip"]).convert("RGBA"))
            lw = D[f"{name[:-6]}_left"]["frame_size"][0]
            out = [np.ascontiguousarray(L[:, lw * i:lw * (i + 1)][:, ::-1]) for i in range(n)]
        elif view in ("front", "back") and os.path.exists(f"art/raw/bare/{name}.txt"):
            # front/back bare frames come from weapon-free Gemini sheets rebuilt with the same
            # recipes (strip_fb below is too rough: the shirt is red like the cutter)
            res = [strip_fb(f, view) for f in frames]
            out = [r[0] for r in res]
            anchors[name] = {str(i + 1): r[1] for i, r in enumerate(res)}
        else:
            print("skip (no bare source yet):", name)
            continue
        Image.fromarray(np.concatenate(out, 1), "RGBA").save(f"{OUT}/{name.replace('_', '-')}.png")
        print(name, n)
    path = "art/anims/weapon_anchors.json"
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(anchors)
    json.dump(old, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
