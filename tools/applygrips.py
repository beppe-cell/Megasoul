#!/usr/bin/env python3
"""Apply the grips placed by hand in the "Impugnatura taglierino" editor (tools/gripeditor/,
published artifact) to a bare strip: per frame the cutter at (x, y) with its angle and lengths,
then the hand pixels the user marked ("cover") drawn back over it, or the whole cutter behind the
body when "behind" is set. Same drawing and rounding as the editor.

  python tools/applygrips.py bare_strip.png grips.json --out armed_strip.png
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from holdcut import draw_cutter  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("grips"); ap.add_argument("--out", required=True)
a = ap.parse_args()
g = json.load(open(a.grips)); fw = g["fw"]
im = np.array(Image.open(a.strip).convert("RGBA")); out = []
for i, fr in enumerate(g["frames"]):
    f = im[:, i * fw:(i + 1) * fw]
    if fr.get("hand") is not None:          # side view: the right (far) hand with the cutter in it
        import math
        gx0, gy0 = math.floor(fr["x"] + .5), math.floor(fr["y"] + .5)
        layer = np.zeros_like(f); hp = {(h[0], h[1]): h[2:5] for h in fr["hand"]}
        H_, W_ = f.shape[:2]

        def put(dx, dy):
            x, y = gx0 + dx, gy0 + dy
            if 0 <= x < W_ and 0 <= y < H_:
                layer[y, x] = list(hp[(dx, dy)]) + [255]
        for k in hp:
            put(*k)
        draw_cutter(layer, fr["x"], fr["y"], fr["angle"], fr["handle"], fr["blade"])
        for dx, dy in fr["cover"]:
            if (dx, dy) in hp:
                put(dx, dy)
        if fr.get("behind"):
            c = layer.copy(); m = f[..., 3] > 0; c[m] = f[m]
        else:
            c = f.copy(); m = layer[..., 3] > 0; c[m] = layer[m]
        out.append(c); continue
    if fr.get("behind"):
        c = np.zeros_like(f); draw_cutter(c, fr["x"], fr["y"], fr["angle"], fr["handle"], fr["blade"])
        m = f[..., 3] > 0; c[m] = f[m]
    else:
        c = f.copy(); draw_cutter(c, fr["x"], fr["y"], fr["angle"], fr["handle"], fr["blade"])
        for x, y in fr["cover"]:
            c[y, x] = f[y, x]
    out.append(c)
Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out, len(out), "frames")
