#!/usr/bin/env python3
"""Steady a cut Gemini strip: lock the head and shape the bounce.

  python tools/framefix.py strip.png --fw 80 --out out.png \
      [--headlock 1] [--headrows 34] [--lift 7:6,8:8] [--body 2:1,3:2] [--unbrown]

--headlock N  the head of frame N (1-based) replaces the head of every frame, at that frame's
              own head position: redrawn faces and hair "boil" from frame to frame, a locked head
              does not. Only head pixels above the collar are replaced.
--lift i:px   lift the WHOLE frame i by px (flight: both feet off the ground).
--body i:px   move only the upper body (down to the shirt hem) of frame i DOWN by px (positive)
              or up (negative), feet untouched: compression at contact, stretch at push-off.
"""
import argparse

import numpy as np
from PIL import Image


def shirt_hem(f):
    """Last row of the shirt: walk down from the collar while the rows stay red (>= 6 px), so
    red shoes or a red weapon lower down are not taken for the shirt."""
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    sh = op & (r > 70) & (r - g > 40)
    cnt = sh.sum(1)
    y = collar(f)
    while y + 1 < f.shape[0] and cnt[y + 1] >= 6:
        y += 1
    return y


def collar(f):
    """First row of the shirt: a WIDE band of red (>= 12 px). Red lips and mouth must not count,
    or the head lock stops at the mouth and keeps the frame's own mouth under the pasted head."""
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    sh = op & (r > 70) & (r - g > 40)
    rows = np.nonzero(sh.sum(1) >= 12)[0]
    # the shirt is the LONGEST run of consecutive wide-red rows; a red weapon tube or red shoes
    # make only short runs
    best, start, prev, run_start = (0, int(rows.min())), None, None, None
    for y in rows:
        if prev is None or y != prev + 1:
            run_start = y
        prev = y
        if y - run_start + 1 > best[0]:
            best = (y - run_start + 1, int(run_start))
    return best[1]


def collar_x(f):
    """Centre x of the shirt's top 6 rows (the neck line)."""
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    sh = op & (r > 70) & (r - g > 40)
    c = collar(f)
    return np.nonzero(sh[c:c + 6])[1].mean()


def move_upper(f, dy):
    if not dy:
        return f
    sb = shirt_hem(f)
    up = f[:sb + 1].copy()
    g = np.zeros_like(f); g[sb + 1:] = f[sb + 1:]
    if dy < 0:     # the torso goes up: the gap above the trousers is filled with their waist row
        for k in range(-dy):
            g[sb - k] = f[min(sb + 1, f.shape[0] - 1)]
    t = np.zeros_like(f)
    t[max(0, dy):sb + 1 + dy] = up[max(0, -dy):]
    m = t[..., 3] > 0; g[m] = t[m]
    return g


def fix_brown(f):
    """Gemini drifts the charcoal trousers and black shoes to brown: below the shirt hem, map
    brownish dark pixels onto the trouser/shoe ramp by brightness."""
    op = f[..., 3] > 0
    r, g, b = (f[..., k].astype(int) for k in range(3))
    L = r * .3 + g * .59 + b * .11
    m = op & (r > b + 4) & (r - g < 40) & (L < 75)
    m[:shirt_hem(f) + 1] = False
    for sel, c in ((m & (L < 30), (9, 6, 14)), (m & (L >= 30) & (L < 44), (24, 22, 28)),
                   (m & (L >= 44) & (L < 56), (28, 29, 36)), (m & (L >= 56), (32, 34, 43))):
        f[sel, :3] = c


def fix_seams(f):
    """Dark lines copied from the dummy's segment borders (across a wrist or an elbow): a dark
    pixel with skin on two opposite sides (within 2 px) takes the skin colour of its neighbour."""
    def skin_of(a):
        r, g, b = (a[..., k].astype(int) for k in range(3))
        lum = r * .3 + g * .59 + b * .11
        return (a[..., 3] > 0) & (lum > 45) & (r > b + 3) & (r - g < 70) & ~((r > 70) & (r - g > 40))
    top = collar(f)
    for _ in range(2):
        sk = skin_of(f)
        r, g, b = (f[..., k].astype(int) for k in range(3))
        dark = (f[..., 3] > 0) & (r * .3 + g * .59 + b * .11 < 40)
        H, W = sk.shape
        out = f.copy()
        for y, x in zip(*np.nonzero(dark)):
            if y < top:
                continue
            for dy, dx in ((1, 0), (0, 1)):
                for k1 in (1, 2):
                    for k2 in (1, 2):
                        y1, x1, y2, x2 = y - dy * k1, x - dx * k1, y + dy * k2, x + dx * k2
                        if 0 <= y1 < H and 0 <= y2 < H and 0 <= x1 < W and 0 <= x2 < W and sk[y1, x1] and sk[y2, x2] \
                                and k1 + k2 <= 3:
                            out[y, x] = f[y1, x1]
                            break
                    else:
                        continue
                    break
        f[...] = out


def pairs(s):
    return {int(k) - 1: int(v) for k, v in (p.split(":") for p in s.split(","))} if s else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--headlock", type=int); ap.add_argument("--bodylock", type=int, help="frame whose shirt replaces every shirt");
    ap.add_argument("--shoulders", type=int, default=12, help="rows under the collar copied whole with --bodylock"); ap.add_argument("--headrows", type=int, default=34)
    ap.add_argument("--lift"); ap.add_argument("--body")
    ap.add_argument("--seams", action="store_true", help="remove dark lines across wrists/elbows (copied dummy borders)")
    ap.add_argument("--unbrown", action="store_true", help="brownish trouser/shoe pixels below the shirt hem back to the trouser ramp")
    a = ap.parse_args()
    s = np.array(Image.open(a.strip).convert("RGBA"))
    fr = [s[:, a.fw * i:a.fw * (i + 1)].copy() for i in range(s.shape[1] // a.fw)]
    if a.headlock:
        # the whole head of the source frame (top .. collar), pasted so its chin sits on each
        # frame's own collar; the frame's old head is cleared down to its collar (a head drawn
        # longer would otherwise leave a second chin/mouth under the pasted one)
        # and centred on that collar too, so the head rides on the neck as the body sways
        src = fr[a.headlock - 1]; op = src[..., 3] > 0
        top = np.nonzero(op.any(1))[0].min(); cut = collar(src)
        head = src[top:cut].copy(); hm = head[..., 3] > 0
        sx = collar_x(src)
        for f in fr:
            o = f[..., 3] > 0; t = np.nonzero(o.any(1))[0].min(); c = collar(f)
            dx = int(round(collar_x(f) - sx))
            f[t:c] = 0
            y0 = c - head.shape[0]
            ys, xs = np.nonzero(hm)
            tx = xs + dx
            ok = (tx >= 0) & (tx < f.shape[1])
            f[y0 + ys[ok], tx[ok]] = head[ys[ok], xs[ok]]
    if a.bodylock:
        # the shirt of one frame on every frame (stains and folds redrawn differently in every
        # cell make the torso vibrate): rows collar..hem, inside each frame's own torso outline,
        # aligned on the collar; skin (arms, hands) is never overwritten
        def torso(f):
            op = f[..., 3] > 0
            r, g, b = (f[..., k].astype(int) for k in range(3))
            sh = op & (r > 70) & (r - g > 40)
            c, h = collar(f), shirt_hem(f)
            inside = np.zeros_like(op)
            for y in range(c, h + 1):
                xs = np.nonzero(sh[y])[0]
                if len(xs):
                    inside[y, xs.min():xs.max() + 1] = True
            return inside, c, h
        src = fr[a.bodylock - 1]
        s_in, sc, sh_ = torso(src); sx = collar_x(src)
        for f in fr:
            f_in, c, h = torso(f)
            dx = int(round(collar_x(f) - sx))
            r, g, b = (f[..., k].astype(int) for k in range(3))
            lum = r * .3 + g * .59 + b * .11
            skin = (f[..., 3] > 0) & (lum > 45) & (r > b + 3) & (r - g < 70) & (b > .55 * r)
            # shoulder band: whole rows (outline and sleeves included) from the source, so the
            # shoulders keep one silhouette ("le spalle vibrano"); the elbows are lower
            for k in range(a.shoulders):
                y, sy = c + k, sc + k
                row = np.zeros_like(f[y])
                xs = np.arange(f.shape[1]); src_x = xs - dx
                ok = (src_x >= 0) & (src_x < f.shape[1])
                row[ok] = src[sy, src_x[ok]]
                f[y] = row
            for y in range(c + a.shoulders, h + 1):
                sy = sc + (y - c)
                if sy > sh_:
                    break
                for x in np.nonzero(f_in[y] & ~skin[y])[0]:
                    sx_ = x - dx
                    if 0 <= sx_ < f.shape[1] and s_in[sy, sx_]:
                        f[y, x] = src[sy, sx_]
    if a.unbrown:
        for f in fr:
            fix_brown(f)
    if a.seams:
        for f in fr:
            fix_seams(f)
    for i, dy in pairs(a.body).items():
        fr[i] = move_upper(fr[i], dy)
    for i, l in pairs(a.lift).items():
        fr[i] = np.roll(fr[i], -l, 0)
    Image.fromarray(np.concatenate(fr, 1)).save(a.out); print(a.out)


if __name__ == "__main__":
    main()
