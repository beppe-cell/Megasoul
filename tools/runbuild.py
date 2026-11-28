#!/usr/bin/env python3
"""Build the 8-frame run cycles from the 4 cleaned Gemini frames in frames/src/.

Fixes over the first version:
  - Gemini's "down" frame crouches ~10 px, which reads as a jolt. The thighs of the down frame
    are lengthened (one trouser row repeated) so the dip is about 4 px.
  - Front and back: the second step now also swaps the arm swing. Frame 5 takes the upper body of
    frame 3 (opposite arms) over the mirrored legs of frame 1, frame 7 the upper body of frame 1
    over the mirrored legs of frame 3. Frames 6 and 8 keep their own arms (arms pass the body).
  - Side: frame 5 = upper 4 + legs 1, 6 = down, 7 = upper 1 + legs 3, 8 = upper 1 + legs 4.
"""
import numpy as np
from PIL import Image
from armswap import compose
from legmirror import mirror_legs, waist_row

SRC = "art/sprites/player/frames/src/run-{}-{}.png"
DST = "art/sprites/player/frames/run-{}-{}.png"
TARGET_DIP = 4


def load(d, i):
    return np.array(Image.open(SRC.format(d, i)).convert("RGBA"))


def top(a):
    return int(np.nonzero(a[..., 3].any(1))[0].min())


def soften_dip(down, ref, offset=5):
    """Repeat one row of the legs (`offset` px below the waist; below the hands for front/back
    views) so the down frame is only TARGET_DIP px lower than the contact frame."""
    k = top(down) - top(ref) - TARGET_DIP
    if k <= 0:
        return down
    r = waist_row(down) + offset
    out = np.zeros_like(down)
    out[: r + 1 - k] = down[k: r + 1]
    out[r + 1 - k: r + 1] = down[r]
    out[r + 1:] = down[r + 1:]
    return out


def clean(a, min_size=20):
    """Drop detached bits (leftover blade or hand outlines) smaller than min_size pixels."""
    from collections import deque
    al = a[..., 3] > 0
    h, w = al.shape
    seen = np.zeros((h, w), bool)
    for y in range(h):
        for x in range(w):
            if al[y, x] and not seen[y, x]:
                comp, q = [], deque([(y, x)])
                seen[y, x] = True
                while q:
                    cy, cx = q.popleft(); comp.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and al[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True; q.append((ny, nx))
                if len(comp) < min_size:
                    for cy, cx in comp:
                        a[cy, cx] = 0
    return a


def main():
    full = (0, 0, 96, 128)
    for d in ("right", "front", "back"):
        f = {i: load(d, i) for i in range(1, 5)}
        f[2] = soften_dip(f[2], f[1])
        if d == "right":
            cut = waist_row(f[1])
            out = {1: f[1], 2: f[2], 3: f[3], 4: f[4],
                   5: compose(f[4], f[1], cut, full, full), 6: f[2],
                   7: compose(f[1], f[3], cut, full, full), 8: compose(f[1], f[4], cut, full, full)}
        else:
            m = {i: mirror_legs(f[i])[0] for i in range(1, 5)}
            out = {1: f[1], 2: f[2], 3: f[3], 4: f[4],
                   5: compose(f[3], m[1], waist_row(m[1]), full, full), 6: m[2],
                   7: compose(f[1], m[3], waist_row(m[3]), full, full), 8: m[4]}
        if d == "front":  # hand fix: blade outline tail left beside the lifted foot
            out[7] = out[7].copy(); out[7][110:119, 59:64] = 0
        for i, a in out.items():
            Image.fromarray(clean(np.ascontiguousarray(a)), "RGBA").save(DST.format(d, i))
        print(d, "tops", [top(out[i]) for i in range(1, 9)])
    import backarms  # back view: swap the arms in even frames so the left arm also extends
    backarms.main()


if __name__ == "__main__":
    main()
