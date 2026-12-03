#!/usr/bin/env python3
"""Apply the weapon grips placed by hand in the "Impugnatura transpallet" editor
(tools/palleteditor/, published artifact) to a bare strip. Per frame: one of the weapon views
(art/weapons/<weapon>/views/<view>.png, grip pixel in views.json) turned by `angle` around its grip,
scaled, optionally mirrored, put at (x, y); then the body pixels the user marked ("cover") drawn
back over it, or the whole weapon behind the body when "behind" is set. Same maths and rounding as
the editor.

  python tools/applyweapon.py bare_strip.png grips.json --views art/weapons/transpallet/views --out armed_strip.png
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image


def load_views(d):
    meta = json.load(open(os.path.join(d, "views.json")))
    return {n: (np.array(Image.open(os.path.join(d, n + ".png")).convert("RGBA")), m["grip"][0], m["grip"][1])
            for n, m in meta.items()}


def draw_sprite(buf, g, views):
    sp, gx, gy = views[g["view"]]
    sh, sw = sp.shape[:2]
    a = g["angle"] * math.pi / 180
    c, s = math.cos(a), math.sin(a)
    H, W = buf.shape[:2]
    for py in range(H):
        for px in range(W):
            dx, dy = px - g["x"], py - g["y"]
            rx, ry = (dx * c + dy * s) / g["scale"], (-dx * s + dy * c) / g["scale"]
            if g.get("flipX"):
                rx = -rx
            if g.get("flipY"):
                ry = -ry
            u, v = math.floor(rx + gx + .5), math.floor(ry + gy + .5)
            if 0 <= u < sw and 0 <= v < sh and sp[v, u, 3] >= 128:
                buf[py, px, :3] = sp[v, u, :3]
                buf[py, px, 3] = 255


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("grips")
    ap.add_argument("--views", default="art/weapons/transpallet/views")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    views = load_views(a.views)
    g = json.load(open(a.grips)); fw = g["fw"]
    im = np.array(Image.open(a.strip).convert("RGBA")); out = []
    for i, fr in enumerate(g["frames"]):
        f = im[:, i * fw:(i + 1) * fw]
        if fr.get("behind"):
            c = np.zeros_like(f); draw_sprite(c, fr, views)
            body = f[..., 3] > 0; c[body] = f[body]
        else:
            c = f.copy(); draw_sprite(c, fr, views)
            for x, y in fr["cover"]:
                c[y, x] = f[y, x]
        out.append(c)
    Image.fromarray(np.concatenate(out, 1)).save(a.out)
    print(a.out, len(out), "frames")


if __name__ == "__main__":
    main()
