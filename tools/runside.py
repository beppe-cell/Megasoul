#!/usr/bin/env python3
"""Side-view run (16 frames) from Gemini sheet A: knife always in the right hand, frames in the
order of the stride, in-betweens composed from neighbouring frames.

Keys 1-4 come from Gemini (contact, down, passing, flight of the near leg). Seen from the side
the far leg's step has the same leg silhouettes, so keys 5-8 reuse those legs with the arms of
the opposite phase. Between every two keys an in-between takes the upper body of the first key
(aligned on the waist) over the legs of the next one: the arms lag the legs by half a frame,
as in a real stride. Exact duplicates are dropped.
"""
import json
import numpy as np
from PIL import Image
from armswap import compose
from legmirror import waist_row

SRC = "art/sprites/player/frames/src/runside-{}.png"
DST = "art/sprites/player/frames/run-right-{}.png"
CYCLE_MS = 840
STRIDE_PX = 40  # one step, as measured on the drawn feet
W = 112


def load(i):
    return np.array(Image.open(SRC.format(i)).convert("RGBA"))


def pal_colour(rgb):
    pal = [tuple(int(l[i:i + 2], 16) for i in (0, 2, 4)) for l in open("art/palette/player.hex").read().split()]
    c = min(pal, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, rgb)))
    return np.array(c + (255,), np.uint8)


def add_knife_to_fist(a, fist_box):
    """Draw the box cutter in an empty right fist: blade forward-up, red handle out the back."""
    x0, y0, x1, y1 = fist_box
    out, blade, edge, red, line = a.copy(), pal_colour((205, 205, 200)), pal_colour((150, 140, 130)), \
        pal_colour((190, 40, 40)), np.array((11, 13, 18, 255), np.uint8)

    def put(x, y, c, over=False):
        if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and (over or out[y, x, 3] == 0):
            out[y, x] = c
    for k in range(5):  # blade, 2 px thick, rising forward from the top-front of the fist
        x, y = x1 - 2 + k, y0 - k
        put(x, y, blade); put(x, y + 1, edge)
        put(x, y - 1, line); put(x + 1, y + 1, line)
    put(x1 + 3, y0 - 5, line)
    for k in range(3):  # handle end below the back of the fist
        put(x0 + 1, y1 + 1 + k, red); put(x0 + 2, y1 + 1 + k, red)
        put(x0, y1 + 1 + k, line); put(x0 + 3, y1 + 1 + k, line)
    put(x0 + 1, y1 + 4, line); put(x0 + 2, y1 + 4, line)
    return out


def shift_rows(a, dy):
    out = np.zeros_like(a)
    if dy >= 0:
        out[dy:] = a[:a.shape[0] - dy]
    else:
        out[:dy] = a[-dy:]
    return out


def tween(upper_src, lower_src):
    """Upper body of one frame over the legs of another, aligned on the waist."""
    wu, wl = waist_row(upper_src), waist_row(lower_src)
    up = shift_rows(upper_src, wl - wu)
    full = (0, 0, W, 128)
    out = compose(up, lower_src, wl, full, full)
    # close the seam at the waist: a gap of up to 4 rows with body above and below is body too
    for x in range(out.shape[1]):
        col = out[:, x, 3] > 0
        for y in range(wl - 4, wl + 5):
            if 0 < y < out.shape[0] - 1 and not col[y]:
                up = [yy for yy in range(y - 1, max(y - 5, 0), -1) if col[yy]]
                dn = [yy for yy in range(y + 1, min(y + 5, out.shape[0])) if col[yy]]
                if up and dn:
                    out[y, x] = out[up[0], x]
                    col[y] = True
    # dark leftovers of the old hand sticking out beside the hips (not touching skin or blade)
    r = out[..., :3].astype(int)
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    bright = (out[..., 3] > 0) & (lum > 70)
    near_b = bright.copy()
    for _ in range(1):
        g = near_b.copy(); g[1:] |= near_b[:-1]; g[:-1] |= near_b[1:]; g[:, 1:] |= near_b[:, :-1]; g[:, :-1] |= near_b[:, 1:]
        near_b = g
    ref = [np.nonzero(out[y, :, 3] > 0)[0] for y in range(wl + 8, min(wl + 12, out.shape[0]))]
    ref = [v for v in ref if len(v)]
    if ref:
        lo = min(v.min() for v in ref) - 2; hi = max(v.max() for v in ref) + 2
        for y in range(wl - 3, min(wl + 7, out.shape[0])):
            for x in list(range(0, max(lo, 0))) + list(range(hi + 1, out.shape[1])):
                shirt = r[y, x, 0] > 90 and r[y, x, 1] < 70
                if out[y, x, 3] and lum[y, x] < 70 and not shirt and not near_b[y, x]:
                    out[y, x] = 0
    from runbuild import clean
    out = clean(out)
    return out


def main():
    k = {i: load(i) for i in range(1, 5)}
    k[4] = add_knife_to_fist(k[4], (66, 56, 77, 68))
    full = (0, 0, W, 128)
    # second step: same leg silhouettes, arms of the opposite phase
    k[5] = tween(k[3], k[1])   # far foot lands, knife arm coming forward
    k[6] = k[2]                # down: arms pass the body
    k[7] = tween(k[1], k[3])   # passing, knife arm back
    k[8] = tween(k[1], k[4])   # flight, knife arm fully back
    seq = []
    for i in range(1, 9):
        nxt = i % 8 + 1
        seq.append(k[i])
        seq.append(tween(k[i], k[nxt]))
    frames = []
    for f in seq:
        if not frames or not np.array_equal(frames[-1], f):
            frames.append(f)
    def same(a, b):  # nearly identical frames would only stall the motion
        return ((a[..., 3] > 0) != (b[..., 3] > 0)).sum() < 25
    frames = [f for i, f in enumerate(frames) if i == 0 or not same(f, frames[i - 1])]
    while len(frames) > 1 and same(frames[-1], frames[0]):
        frames.pop()
    n = len(frames)
    for f in list(__import__("glob").glob(DST.replace("{}", "*"))):
        import os; os.remove(f)
    for i, f in enumerate(frames, 1):
        Image.fromarray(np.ascontiguousarray(f), "RGBA").save(DST.format(i))
    dur = [round(CYCLE_MS / n)] * n
    root = [round(2 * STRIDE_PX / n, 2)] * n
    strip = Image.new("RGBA", (W * n, 128), (0, 0, 0, 0))
    left = Image.new("RGBA", (W * n, 128), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        im = Image.fromarray(np.ascontiguousarray(f), "RGBA")
        strip.paste(im, (W * i, 0)); left.paste(im.transpose(Image.FLIP_LEFT_RIGHT), (W * i, 0))
    strip.save("art/sprites/player/run-right.png"); left.save("art/sprites/player/run-left.png")
    path = "art/sprites/player/animations.json"
    data = json.load(open(path, encoding="utf-8"))
    for d in ("right", "left"):
        data["animations"][f"run_{d}"] = {
            "strip": f"art/sprites/player/run-{d}.png", "frame_size": [W, 128], "frames": n, "loop": True,
            "duration_ms": dur, "root_motion_px": root,
            "godot": {"speed_fps": 10, "frame_duration": [t / 100 for t in dur]}}
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2)
    print("frames", n, "duration each", dur[0], "ms")
    from PIL import ImageDraw
    SW, SH, Z, x, g = 520, 136, 2, 0.0, []
    for cyc in range(3):
        for i in range(n):
            sc = Image.new("RGBA", (SW, SH), (30, 32, 38, 255)); dr = ImageDraw.Draw(sc)
            dr.rectangle([0, 128, SW, SH], fill=(52, 54, 60, 255))
            for tx in range(0, SW, 16):
                dr.line([(tx, 128), (tx, SH)], fill=(70, 72, 80, 255))
            sc.alpha_composite(Image.fromarray(np.ascontiguousarray(frames[i]), "RGBA"), (int(x), 0))
            g.append(sc.convert("RGB").resize((SW * Z, SH * Z), Image.NEAREST))
            x += root[i]
            if x > SW - W:
                x -= SW - W
    g[0].save("art/preview-run-right-floor.gif", save_all=True, append_images=g[1:], duration=dur[0], loop=0)
    g2 = []
    for f in frames:
        b = Image.new("RGBA", (W, 128), (46, 48, 56, 255)); b.alpha_composite(Image.fromarray(np.ascontiguousarray(f), "RGBA"))
        g2.append(b.convert("RGB").resize((W * 3, 384), Image.NEAREST))
    g2[0].save("art/preview-run-right.gif", save_all=True, append_images=g2[1:], duration=dur[0], loop=0)


if __name__ == "__main__":
    main()
