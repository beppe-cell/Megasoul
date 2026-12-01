#!/usr/bin/env python3
"""A clean jog from an approved walk strip, without new drawings: faster timing, a stronger
bounce (low at each contact, up between), a side sway towards the standing leg and the upper
body hunched lower. Used for the back run, where Gemini sheets kept vibrating.

  python tools/walk2run.py walk16-back.png --fw 80 --out run16-back.png --gif preview.gif
      [--bounce 3] [--sway 1.5] [--hunch 1] [--ms 40]
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from framefix import move_upper  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, default=80)
    ap.add_argument("--out", required=True); ap.add_argument("--gif", required=True)
    ap.add_argument("--bounce", type=float, default=3); ap.add_argument("--sway", type=float, default=1.5)
    ap.add_argument("--hunch", type=int, default=1); ap.add_argument("--ms", type=int, default=40)
    a = ap.parse_args()
    s = np.array(Image.open(a.strip).convert("RGBA"))
    n = s.shape[1] // a.fw
    out = []
    for i in range(n):
        f = s[:, a.fw * i:a.fw * (i + 1)].copy()
        if a.hunch:
            f = move_upper(f, a.hunch)
        step = (i % (n // 2)) / (n // 2)                        # 0 at each contact
        up = round(a.bounce * math.sin(math.pi * step))          # lifted between contacts
        dx = round(a.sway * math.cos(2 * math.pi * i / n))
        f = np.roll(np.roll(f, -up, 0), dx, 1)
        out.append(f)
    Image.fromarray(np.concatenate(out, 1)).save(a.out)
    big = []
    for f in out:
        b = Image.new("RGBA", (a.fw, f.shape[0]), (60, 60, 70, 255)); b.alpha_composite(Image.fromarray(f))
        big.append(b.resize((a.fw * 3, f.shape[0] * 3), Image.NEAREST).convert("RGB").quantize(64))
    big[0].save(a.gif, save_all=True, append_images=big[1:], duration=a.ms, loop=0)
    print(a.out, a.gif)


if __name__ == "__main__":
    main()
