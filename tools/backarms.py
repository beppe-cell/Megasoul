#!/usr/bin/env python3
"""Make both arms swing in the back-view run.

Gemini drew the left arm (left side of the image) bent and short in every back frame and the
right arm always long. In the even frames (2, 4, 6, 8) the arm pixels (skin, blade and their
outline) beside the body are mirrored around the head centre, so the left arm extends and the
right arm folds; leftovers of the old outline outside the body are then cleared.
"""
import numpy as np
from PIL import Image
from legmirror import waist_row

FR = "art/sprites/player/frames/run-back-{}.png"
Y0, Y1, HALF = 56, 97, 12


def grow(m, n):
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def swap(a, cx=48):
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    skin = op & (lum > 95) & (r[..., 0] > r[..., 2] + 8)
    blade = op & (r[..., 0] - r[..., 2] > 60) & (r[..., 0] > 120)
    xs = np.arange(a.shape[1])
    beside = np.zeros(a.shape[:2], bool)
    beside[Y0:Y1] = ((xs < cx - HALF) | (xs > cx + HALF))[None, :]
    arm = grow(skin | blade, 2) & op & beside
    out = a.copy()
    out[arm] = 0
    for y, x in zip(*np.nonzero(arm)):
        mx = int(round(2 * cx - x))
        if 0 <= mx < a.shape[1]:
            # the blade stays with the right hand: on the mirrored (empty) hand it becomes outline
            out[y, mx] = (11, 13, 18, 255) if blade[y, x] else a[y, x]
    # clear outline leftovers outside the body on the side whose arm moved away
    waist = waist_row(a)
    red = op & (r[..., 0] > 90) & (r[..., 1] < 70)
    dark = op & (lum < 62)
    new_arm = np.zeros_like(arm)
    for y, x in zip(*np.nonzero(arm)):
        mx = int(round(2 * cx - x))
        if 0 <= mx < a.shape[1]:
            new_arm[y, mx] = True
    for y in range(Y0, Y1):
        body = red[y] if y < waist else dark[y] & (np.abs(xs - cx) <= HALF + 4)
        bx = np.nonzero(body)[0]
        if not len(bx):
            continue
        lo, hi = bx.min() - 1, bx.max() + 1
        for x in list(range(0, lo)) + list(range(hi + 1, a.shape[1])):
            if out[y, x, 3] and not new_arm[y, x] and lum[y, x] < 45:
                out[y, x] = 0
    # rebuild the shirt edge hidden by the old arm: the torso is close to symmetric from behind
    shirt = (out[..., 3] > 0) & (out[..., 0].astype(int) > 90) & (out[..., 1].astype(int) < 70)
    for y in range(Y0, waist):
        sx = np.nonzero(shirt[y])[0]
        if not len(sx):
            continue
        for x in range(a.shape[1]):
            mx = int(round(2 * cx - x))
            if out[y, x, 3] == 0 and 0 <= mx < a.shape[1] and shirt[y, mx] and abs(x - cx) <= HALF + 8:
                near = sx[np.argmin(np.abs(sx - x))]
                out[y, x] = out[y, near]
    # where both sides of a row were hidden, carry the torso edge down from the rows above
    shirt = (out[..., 3] > 0) & (out[..., 0].astype(int) > 90) & (out[..., 1].astype(int) < 70)
    lo_e = np.full(a.shape[0], -1); hi_e = np.full(a.shape[0], -1)
    for y in range(Y0, waist + 1):
        sx = np.nonzero(shirt[y])[0]
        if len(sx):
            lo_e[y], hi_e[y] = sx.min(), sx.max()
    for y in range(Y0 + 6, waist + 1):
        prev_hi = hi_e[y - 6:y][hi_e[y - 6:y] >= 0]
        prev_lo = lo_e[y - 6:y][lo_e[y - 6:y] >= 0]
        sx = np.nonzero(shirt[y])[0]
        if not len(sx) or not len(prev_hi):
            continue
        for x in range(sx.max() + 1, int(prev_hi.min()) + 1):
            if out[y, x, 3] == 0 or not shirt[y, x]:
                if out[y, x, 3] == 0 or out[y, x, 0] < 60:
                    out[y, x] = out[y, sx.max()]
        for x in range(int(prev_lo.max()), sx.min()):
            if out[y, x, 3] == 0:
                out[y, x] = out[y, sx.min()]
    # close 1-2 px slits left between the arm and the shirt where the old arm overlapped it
    for y in range(Y0, Y1):
        row = out[y, :, 3] > 0
        for x in range(1, a.shape[1] - 3):
            if not row[x] and row[x - 1]:
                for wdt in (1, 2, 3, 4, 5, 6):
                    if x + wdt < a.shape[1] and row[x + wdt] and abs(x - cx) <= HALF + 8:
                        src = x - 1 if abs(x - 1 - cx) < abs(x + wdt - cx) else x + wdt
                        out[y, x:x + wdt] = out[y, src]
                        row[x:x + wdt] = True
                        break
    # trim single rows that stick out past both neighbours (leftover lines of the old arm)
    for _ in range(2):
        op2 = out[..., 3] > 0
        hi = [np.nonzero(op2[y])[0].max() if op2[y].any() else -1 for y in range(a.shape[0])]
        lo = [np.nonzero(op2[y])[0].min() if op2[y].any() else 999 for y in range(a.shape[0])]
        for y in range(Y0 + 1, Y1 - 1):
            ref = max(hi[y - 1], hi[y + 1])
            if hi[y] > ref + 2:
                out[y, ref + 1:] = 0
            ref = min(lo[y - 1], lo[y + 1])
            if lo[y] < ref - 2:
                out[y, :ref] = 0
    return out


def main():
    for i in (2, 4, 6, 8):
        a = np.array(Image.open(FR.format(i)).convert("RGBA"))
        from runbuild import clean
        Image.fromarray(clean(swap(a)), "RGBA").save(FR.format(i))
        print("swapped arms in", FR.format(i))


if __name__ == "__main__":
    main()
