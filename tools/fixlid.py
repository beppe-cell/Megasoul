#!/usr/bin/env python3
"""Lighten the lid face in a shield sheet drawn by Gemini.

Gemini paints the lid's face in near-black blue-greys, (37,38,45) and (32,34,43), almost the same as a
dark background, so the lid reads as holed. Per frame this finds the lid (its pale and dark steel
pixels, biggest blob, convex hull) and remaps the dark steel inside the hull to the coperchio ramp
(art/weapons/coperchio). The black outline, skin, shirt and pants are left alone.

  python tools/fixlid.py sheet.png FRAMES [--out out.png]
"""
import argparse
import numpy as np
from PIL import Image

MAP = {(37, 38, 45): (69, 89, 95), (32, 34, 43): (56, 73, 80), (28, 29, 36): (49, 62, 70)}
SEED = [(37, 38, 45), (32, 34, 43)]


def is_col(f, c):
    return (f[..., 0] == c[0]) & (f[..., 1] == c[1]) & (f[..., 2] == c[2]) & (f[..., 3] > 0)


def pale(f):
    r, g, b = [f[..., i].astype(int) for i in range(3)]
    lum = .3 * r + .59 * g + .11 * b
    return (f[..., 3] > 0) & (b > r + 4) & (lum > 45)


def biggest(m):
    lab = np.zeros(m.shape, int); best, bn, n = None, 0, 0
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n; pts = []
        while st:
            cy, cx = st.pop(); pts.append((cy, cx))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; st.append((yy, xx))
        if len(pts) > bn: best, bn = pts, len(pts)
    return best or []


def hull(pts):
    pts = sorted(set((x, y) for y, x in pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def fix_frame(f):
    seed = pale(f)
    for c in SEED: seed |= is_col(f, c)
    # bridge 1-px gaps so the lid is one blob
    d = seed.copy(); d[1:] |= seed[:-1]; d[:-1] |= seed[1:]; d[:, 1:] |= seed[:, :-1]; d[:, :-1] |= seed[:, 1:]
    pts = [p for p in biggest(d) if seed[p]]
    if len(pts) < 20: return f, 0
    from PIL import ImageDraw
    mk = Image.new('L', (f.shape[1], f.shape[0])); ImageDraw.Draw(mk).polygon(hull(pts), fill=1, outline=1)
    inside = np.array(mk) > 0
    out = f.copy(); n = 0
    for c, t in MAP.items():
        m = inside & is_col(f, c); out[m, :3] = t; n += int(m.sum())
    return out, n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('sheet'); ap.add_argument('frames', type=int); ap.add_argument('--out')
    a = ap.parse_args()
    im = np.array(Image.open(a.sheet).convert('RGBA')); fw = im.shape[1] // a.frames
    outs = []
    for i in range(a.frames):
        o, n = fix_frame(im[:, i * fw:(i + 1) * fw]); outs.append(o); print(i, n, 'px')
    Image.fromarray(np.concatenate(outs, 1)).save(a.out or a.sheet)


if __name__ == '__main__':
    main()
