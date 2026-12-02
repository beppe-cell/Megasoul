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
    if fr.get("behind"):
        c = np.zeros_like(f); draw_cutter(c, fr["x"], fr["y"], fr["angle"], fr["handle"], fr["blade"])
        m = f[..., 3] > 0; c[m] = f[m]
    else:
        c = f.copy(); draw_cutter(c, fr["x"], fr["y"], fr["angle"], fr["handle"], fr["blade"])
        for x, y in fr["cover"]:
            c[y, x] = f[y, x]
    out.append(c)
Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out, len(out), "frames")
