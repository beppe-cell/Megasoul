#!/usr/bin/env python3
"""Make left-facing side animations: mirror the right-facing frames and take the box cutter away.

Facing left, the hand nearest to the viewer is the LEFT hand, which must be empty (the weapon is
in the right hand, hidden behind the body). The box cutter is found as the small red pieces that
are not part of the shirt (the shirt is the biggest red region), plus their dark outline; the blade
tip left floating is dropped; holes where the cutter crossed the body are filled from the
neighbouring pixels.

  python tools/unarm.py            # walk, run and idle: right strips -> left strips
"""
import json
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from runbuild import clean  # noqa: E402

ANIMS = ["walk", "idle"]  # run_left has its own recipe (art/anims/run_left.json)
MASKS = {}
# frames where the handle sits on the belly, merged with the shirt: boxes (x0, y0, x1, y1) in the
# right-facing frame where every non-skin pixel is handle (checked by eye)
MANUAL = {("run", 4): [(86, 73, 97, 82)], ("run", 8): [(58, 68, 67, 82)], ("run", 9): [(58, 68, 67, 82)]}
STRIP = "art/sprites/player/{}-{}.png"
OUTLINE = np.array((11, 13, 18, 255), np.uint8)


def components(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), int)
    sizes = [0]
    k = 0
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not lab[y, x]:
                k += 1; n = 0; q = deque([(y, x)]); lab[y, x] = k
                while q:
                    cy, cx = q.popleft(); n += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                                lab[ny, nx] = k; q.append((ny, nx))
                sizes.append(n)
    return lab, sizes


def grow(m, n=1):
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def remove_prop(a):
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    red = op & (r[..., 0] > 70) & (r[..., 1] < 60) & (r[..., 0] - r[..., 2] > 40)
    top = int(np.nonzero(op.any(1))[0].min())
    from legmirror import waist_row
    waist = waist_row(a)
    # the near hand: the lowest patch of skin below the face
    skin = op & (lum > 95) & (r[..., 0] > r[..., 2] + 8)
    skin[: top + 38] = False
    slab, ssz = components(skin)
    hands = []
    for k in range(1, len(ssz)):
        ys, xs = np.nonzero(slab == k)
        if ssz[k] >= 6:
            hands.append((ys.max(), ys.mean(), xs.mean()))
    lab, sizes = components(red)
    # torso hull: per row, the span of the main shirt region; below its lowest row the last span
    # continues for 16 rows. Red inside the hull is shirt (pieces cut off by an arm crossing it).
    main = lab == int(np.argmax(sizes))
    hull = np.zeros_like(red)
    rows = np.nonzero(main.any(1))[0]
    last = None
    for y in range(rows.min(), min(rows.max() + 17, a.shape[0])):
        xs = np.nonzero(main[y])[0]
        if len(xs):
            last = (xs.min(), xs.max())
        if last:
            hull[y, last[0]:last[1] + 1] = True
    knife = np.zeros_like(red)
    for k in range(1, len(sizes)):
        if ((lab == k) & hull).sum() > 0.6 * sizes[k]:
            continue
        ys, xs = np.nonzero(lab == k)
        cy, cx = ys.mean(), xs.mean()
        below = (ys > waist + 1).mean() > 0.6
        near_hand = any(abs(cy - hy) < 12 and abs(cx - hx) < 12 for _, hy, hx in hands)
        if sizes[k] < 70 and (below or near_hand):
            knife |= lab == k
    # the blade: light pixels in thin strokes (not the solid mass of a hand or arm) close to the
    # removed handle or to the hand
    yellow = (r[..., 0] > 150) & (r[..., 1] > 120) & (r[..., 2] < 110) & (r[..., 0] - r[..., 2] > 70)
    light = op & (lum > 95) & ~yellow  # the yellow shirt stripe is thin and light, not a blade
    core = light.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            core &= np.roll(np.roll(light, dy, 0), dx, 1)
    core = grow(core, 2) & light
    near = grow(knife, 6)
    for _, hy, hx in hands:
        y0, x0 = int(hy), int(hx)
        near[max(y0 - 14, 0):y0 + 15, max(x0 - 14, 0):x0 + 15] = True
    blade = light & ~core & near
    blade[: top + 38] &= False
    knife |= blade
    # a handle held in front of the belly touches the shirt and joins its red region: near the
    # hand, red sticking out past the shirt's front edge (taken from the rows above) is handle
    for hb, hy, hx in hands:
        y0, y1 = int(hy) - 8, int(hy) + 9
        ref = [np.nonzero(op[y] & ~skin[y])[0] for y in range(max(y0 - 10, 0), max(y0 - 2, 0))]
        ref = [v for v in ref if len(v)]
        if not ref:
            continue
        front = int(np.median([v.max() for v in ref]))  # facing right in the source: front = max x
        for y in range(max(y0, 0), min(y1, a.shape[0])):
            for x in range(front + 2, min(int(hx) + 12, a.shape[1])):
                if red[y, x]:
                    knife[y, x] = True
    rim = grow(knife, 1) & op & (lum < 45) & ~red
    cut = knife | rim
    out = a.copy()
    out[cut] = 0
    for _ in range(2):  # fill what sat over the body: enclosed within 3 px left/right or up/down
        for y, x in zip(*np.nonzero(cut)):
            if out[y, x, 3]:
                continue
            row = out[y, :, 3] > 0
            col = out[:, x, 3] > 0
            l = next((i for i in range(x - 1, max(x - 4, -1), -1) if row[i]), None)
            rr = next((i for i in range(x + 1, min(x + 4, a.shape[1])) if row[i]), None)
            u = next((i for i in range(y - 1, max(y - 4, -1), -1) if col[i]), None)
            d = next((i for i in range(y + 1, min(y + 4, a.shape[0])) if col[i]), None)
            if l is not None and rr is not None:
                out[y, x] = out[y, l]
            elif u is not None and d is not None:
                out[y, x] = out[d, x]
    # dark outline strokes of the blade left hanging off the hand: thin dark lines near the hand
    for _ in range(3):
        o2 = out[..., 3] > 0
        r2 = out[..., :3].astype(int)
        l2 = r2[..., 0] * .3 + r2[..., 1] * .59 + r2[..., 2] * .11
        nb = sum(np.roll(np.roll(o2, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        thin = o2 & (l2 < 45) & (nb <= 3) & near
        out[thin] = 0
    for _ in range(2):  # pin-holes boxed in by body within 3 px on all four sides
        o3 = out[..., 3] > 0
        for y in range(3, out.shape[0] - 3):
            for x in range(3, out.shape[1] - 3):
                if not o3[y, x] and o3[y, x - 3:x].any() and o3[y, x + 1:x + 4].any() \
                        and o3[y - 3:y, x].any() and o3[y + 1:y + 4, x].any():
                    xl = x - 1 - int(np.argmax(o3[y, x - 3:x][::-1]))
                    out[y, x] = out[y, xl]
    return clean(out, min_size=40)


def left_frame(f, boxes=(), caps=None):
    """Right-facing frame -> left-facing frame with an empty near hand. With `caps` (hand-placed
    capsules from art/anims/propmasks.json) only those are used; otherwise automatic detection."""
    f = f.copy()
    if caps is not None:
        from propmask import remove
        from spriteclean import clean_frame
        return clean_frame(np.ascontiguousarray(remove(f, caps)[:, ::-1]))
    for (x0, y0, x1, y1) in boxes:
        rr = f[..., :3].astype(int)
        lm = rr[..., 0] * .3 + rr[..., 1] * .59 + rr[..., 2] * .11
        skin = (lm > 95) & (rr[..., 0] > rr[..., 2] + 8)
        box = np.zeros(f.shape[:2], bool); box[y0:y1, x0:x1] = True
        f[box & ~skin] = 0
    from spriteclean import clean_frame
    return clean_frame(np.ascontiguousarray(remove_prop(f)[:, ::-1]))


def main():
    global MASKS
    MASKS = json.load(open("art/anims/propmasks.json", encoding="utf-8"))
    data = json.load(open("art/sprites/player/animations.json", encoding="utf-8"))
    for anim in ANIMS:
        src = Image.open(STRIP.format(anim, "right")).convert("RGBA")
        info = data["animations"][f"{anim}_right"]
        fw, fh = info["frame_size"] if "frame_size" in info else (64, 128)
        n = src.width // fw
        left = Image.new("RGBA", src.size, (0, 0, 0, 0))
        for i in range(n):
            f = np.array(src.crop((i * fw, 0, (i + 1) * fw, fh)))
            caps = MASKS.get(anim, {}).get(str(i + 1))
            f = left_frame(f, MANUAL.get((anim, i + 1), []), caps)
            left.paste(Image.fromarray(np.ascontiguousarray(f), "RGBA"), (i * fw, 0))
        left.save(STRIP.format(anim, "left"))
        gif = []
        for i in range(n):
            fr = left.crop((i * fw, 0, (i + 1) * fw, fh))
            b = Image.new("RGBA", (fw, fh), (46, 48, 56, 255)); b.alpha_composite(fr)
            gif.append(b.convert("RGB").resize((fw * 3, fh * 3), Image.NEAREST))
        gif[0].save(f"art/preview-{anim}-left.gif", save_all=True, append_images=gif[1:],
                    duration=info["duration_ms"], loop=0)
        entry = dict(info, strip=STRIP.format(anim, "left"), note="mirror of the right strip, no box cutter")
        data["animations"][f"{anim}_left"] = entry
        print(anim, n, "frames ->", STRIP.format(anim, "left"))
    json.dump(data, open("art/sprites/player/animations.json", "w", encoding="utf-8"), indent=2)


if __name__ == "__main__":
    main()
