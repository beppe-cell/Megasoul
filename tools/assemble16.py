#!/usr/bin/env python3
"""Whole pipeline for a 16-cell Gemini sheet made from a dummy guide:
precolor -> cutsheet -> drop stray pieces -> centre on the head, feet on the ground ->
headalign -> framefix (head lock on the collar, unbrown, seams, body bob and flight from the
dummy) -> strip + preview GIF.

  python tools/assemble16.py gemini.jpg guide.png.json dummy16.png \
      --out art/sprites/player/frames/src/bare/run16-back.png --gif art/preview-player-run16-back.gif \
      [--no-stripe] [--headlock 1] [--ms 40] [--dfw 96]
"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from spriteclean import components  # noqa: E402


def run(*a):
    subprocess.run([sys.executable, *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("img"); ap.add_argument("layout"); ap.add_argument("dummy")
    ap.add_argument("--out", required=True); ap.add_argument("--gif", required=True)
    ap.add_argument("--no-stripe", action="store_true"); ap.add_argument("--headlock", type=int, default=1)
    ap.add_argument("--bodylock", type=int, help="also lock the shirt of this frame (back views: stains boil)")
    ap.add_argument("--ms", type=int, default=40); ap.add_argument("--dfw", type=int, default=96)
    ap.add_argument("--fw", type=int, default=80)
    a = ap.parse_args()
    T = tempfile.mkdtemp()
    fixed = os.path.join(T, "fixed.png")
    run(os.path.join(HERE, "precolor.py"), a.img, "--out", fixed, *(["--no-stripe"] if a.no_stripe else []))
    run(os.path.join(HERE, "cutsheet.py"), fixed, a.layout, "--palette", "art/palette/player.hex",
        "--fw", str(a.fw), "--out", os.path.join(T, "c"))
    d = np.array(Image.open(a.dummy).convert("RGBA"))
    n = d.shape[1] // a.dfw
    out, act, dum, lift = [], [], [], []
    for i in range(n):
        f = np.array(Image.open(os.path.join(T, f"c-{i:02d}.png")).convert("RGBA"))
        lab, sz = components(f[..., 3] > 0)
        keep = np.isin(lab, [k for k in range(1, len(sz)) if sz[k] > 40]); f[~keep] = 0
        op = f[..., 3] > 0; ys = np.nonzero(op.any(1))[0]
        cx = int(round(np.nonzero(op[ys.min():ys.min() + 30])[1].mean()))
        o = np.zeros((128, a.fw, 4), np.uint8)
        yy, xx = np.nonzero(op)
        X, Y = xx + a.fw // 2 - cx, yy + 127 - ys.max()
        ok = (X >= 0) & (X < a.fw)
        o[Y[ok], X[ok]] = f[yy[ok], xx[ok]]
        out.append(o)
        dd = np.nonzero((d[:, a.dfw * i:a.dfw * (i + 1)][..., 3] > 0).any(1))[0]
        l = int(127 - dd.max()); lift.append(l); dum.append(int(dd.min() + l)); act.append(int(ys.min() + 127 - ys.max()))
    strip = os.path.join(T, "strip.png"); Image.fromarray(np.concatenate(out, 1)).save(strip)
    al = os.path.join(T, "al.png")
    run(os.path.join(HERE, "headalign.py"), strip, "--fw", str(a.fw), "--out", al)
    # pass 1: locks and clean-up only
    locked = os.path.join(T, "locked.png")
    run(os.path.join(HERE, "framefix.py"), al, "--fw", str(a.fw), "--out", locked,
        "--headlock", str(a.headlock), "--unbrown", "--seams", *(["--bodylock", str(a.bodylock)] if a.bodylock else []))
    # pass 2: measure the head tops AFTER the lock (the locked head has its own height) and move
    # the upper body so they follow the dummy's bob exactly; then lift the flight frames
    L = np.array(Image.open(locked))
    act = [int(np.nonzero((L[:, a.fw * i:a.fw * (i + 1)][..., 3] > 0).any(1))[0].min()) for i in range(n)]
    c = int(round(np.median(np.array(act) - np.array(dum))))
    raw = [(dum[i] + c) - act[i] for i in range(n)]
    dys = [max(-2, min(2, v)) for v in raw]            # more than 2 px tears the waist
    for i, v in enumerate(raw):                        # in the air: the rest becomes extra lift
        if v < -2 and lift[i] > 0:
            lift[i] += -v - 2
    body = ",".join(f"{i + 1}:{v}" for i, v in enumerate(dys) if v)
    lifts = ",".join(f"{i + 1}:{v}" for i, v in enumerate(lift) if v)
    args = [os.path.join(HERE, "framefix.py"), locked, "--fw", str(a.fw), "--out", a.out]
    if body:
        args += ["--body", body]
    if lifts:
        args += ["--lift", lifts]
    run(*args)
    s = np.array(Image.open(a.out))
    big = []
    for i in range(n):
        b = Image.new("RGBA", (a.fw, 128), (60, 60, 70, 255)); b.alpha_composite(Image.fromarray(s[:, a.fw * i:a.fw * (i + 1)]))
        big.append(b.resize((a.fw * 3, 384), Image.NEAREST).convert("RGB").quantize(64))
    big[0].save(a.gif, save_all=True, append_images=big[1:], duration=a.ms, loop=0)
    print(a.out, a.gif, "body", body, "lift", lifts)


if __name__ == "__main__":
    main()
