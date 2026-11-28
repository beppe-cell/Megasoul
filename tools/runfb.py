#!/usr/bin/env python3
"""Front and back runs (16 frames each), built like the side run (tools/runside.py).

Rules: the box cutter is always in the RIGHT hand (image left from the front, image right from
behind), the left hand is always empty, arms always swing opposite to the legs.

Keys 1-4 are Gemini's step of one leg. Arm phase per key: 1 knife arm back, 2 passing, 3 and 4
knife arm forward (key 4 takes key 3's upper body). Keys 5-8 are the other leg's step: mirrored
legs with the opposite arm phase (5 forward, 6 passing, 7 and 8 back). From behind, Gemini kept the
left arm bent in every frame, so in the knife-forward keys the arms are swapped (backarms.swap) and
the box cutter is redrawn in the right fist. An in-between (tween) follows every key.
"""
import json
import numpy as np
from PIL import Image
import runside
from runside import tween as _tween, pal_colour, shift_rows, top
from legmirror import mirror_legs
from legmirror import waist_row


def swap(a, cx=48, half=14, y0=52, y1=104):
    """Back view: swap the arms by mirroring everything beside the torso band around the head
    centre (the back of the shirt stays as drawn, so its stains do not flip). The red box cutter
    that lands in the left hand is removed; add_knife puts one in the right fist."""
    out = a.copy()
    xs = np.arange(a.shape[1])
    side = (np.abs(xs - cx) > half)[None, :] & (np.arange(a.shape[0]) >= y0)[:, None] & \
        (np.arange(a.shape[0]) < y1)[:, None]
    src = a.copy()
    out[side] = 0
    for y, x in zip(*np.nonzero(side)):
        mx = int(round(2 * cx - x))
        if 0 <= mx < a.shape[1] and src[y, x, 3]:
            out[y, mx] = src[y, x]
    r = out[..., :3].astype(int)
    red = (out[..., 3] > 0) & (r[..., 0] - r[..., 2] > 40) & (r[..., 0] > 70) & (r[..., 1] < 60)
    left = (xs < cx - half)[None, :] & (np.arange(a.shape[0]) > 70)[:, None]
    out[red & left] = (11, 13, 18, 255)
    from runbuild import clean
    return clean(out, min_size=45)  # mirrored bits of the blade float off the left fist

W = 96
runside.W = W
SRC = "art/sprites/player/frames/src/run-{}-{}.png"
DST = "art/sprites/player/frames/run-{}-{}.png"
CYCLE_MS = 840


DIR = {"d": "front"}


def tween(ka, kb):
    """runside.tween, then the right hand and its box cutter of the upper frame are pasted back
    whole (the seam work could break the blade into pieces)."""
    out = _tween(ka, kb)
    dy = int(round((top(ka) + top(kb)) / 2)) - top(ka)
    fit = waist_row(kb) - waist_row(ka)
    dy = max(fit - runside.SLACK, min(fit + runside.SLACK, dy))  # same placement as runside.tween
    up = shift_rows(ka, dy)
    r = up[..., :3].astype(int)
    op = up[..., 3] > 0
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    ys = np.arange(up.shape[0])[:, None]
    zone = right_hand_zone(DIR["d"]) & (ys > 62) & (ys < 118)
    core = op & zone & ((lum > 95) | ((r[..., 0] - r[..., 2] > 40) & (r[..., 0] > 70) & (r[..., 1] < 60)))
    g = core.copy()
    g[1:] |= core[:-1]; g[:-1] |= core[1:]; g[:, 1:] |= core[:, :-1]; g[:, :-1] |= core[:, 1:]
    hand = g & op & zone
    out[hand] = up[hand]
    return out


def load(d, i):
    return np.array(Image.open(SRC.format(d, i)).convert("RGBA"))


def right_hand_zone(d):
    xs = np.arange(W)[None, :]
    return (xs < 36) if d == "front" else (xs > 60)


def add_knife(a, d):
    """Draw the red box cutter pointing down out of the right fist."""
    r = a[..., :3].astype(int)
    op = a[..., 3] > 0
    lum = r[..., 0] * .3 + r[..., 1] * .59 + r[..., 2] * .11
    ys = np.arange(a.shape[0])[:, None]
    zone = right_hand_zone(d) & (ys > 60) & (ys < 112)
    skin = op & (lum > 95) & (r[..., 0] > r[..., 2] + 8) & zone
    if not skin.any():
        return a
    sy, sx = np.nonzero(skin)
    bottom = sy.max()
    fist = skin & (ys >= bottom - 6)
    fy, fx = np.nonzero(fist)
    x0, x1, y0, y1 = fx.min(), fx.max(), fy.min(), fy.max()
    out = a.copy()
    line = np.array((11, 13, 18, 255), np.uint8)
    hand, blade, edge = pal_colour((190, 40, 40)), pal_colour((205, 205, 200)), pal_colour((150, 140, 130))
    cx = int(round((x0 + x1) / 2))

    def put(x, y, c):
        if 0 <= y < out.shape[0] and 0 <= x < out.shape[1] and out[y, x, 3] == 0:
            out[y, x] = c
    for k in range(2):  # red handle sticking out under the fist
        put(cx, y1 + 1 + k, hand); put(cx + 1, y1 + 1 + k, hand)
    for k in range(4):  # blade pointing down
        put(cx, y1 + 3 + k, blade); put(cx + 1, y1 + 3 + k, edge)
    for k in range(7):
        put(cx - 1, y1 + 1 + k, line); put(cx + 2, y1 + 1 + k, line)
    put(cx, y1 + 7, line); put(cx + 1, y1 + 7, line)
    return out


def build_back():
    """Back view. Gemini's keys kick a different foot in every frame (2: left, 3: right, 4: left),
    so they are regrouped by leg: step A = key 1 (right foot forward), key 2 (left foot kicks up
    behind), key 4 (flight, left foot still up); step B = the same three with mirrored legs.
    Arms always oppose the legs: right (knife) arm back when the right foot is forward."""
    s = {i: load("back", i) for i in range(1, 5)}
    a = s[3].copy()  # arms only: right arm bent forward, left arm extended (see swap)
    a[82:94, 64:78] = 0
    for x in range(64, 78):
        col = np.nonzero(a[60:82, x, 3])[0]
        if len(col):
            a[60 + col.max(), x] = (11, 13, 18, 255)
    fwd = add_knife(swap(a), "back")          # upper body with the knife arm forward
    s[2] = add_knife(s[2], "back")
    m = {i: mirror_legs(s[i])[0] for i in (1, 2, 4)}
    keys = [s[1],                 # A contact: right foot forward, knife arm back
            s[2],                 # A: left foot kicks up behind, arms passing
            tween(fwd, s[4]),     # A flight: knife arm swinging forward
            tween(fwd, m[1]),     # B contact: left foot forward, knife arm forward
            m[2],                 # B: right foot kicks up behind, arms passing
            tween(s[1], m[4])]    # B flight: knife arm swinging back
    frames = []
    for i in range(len(keys)):
        frames.append(keys[i])
        frames.append(tween(keys[(i + 1) % len(keys)], keys[i]))
    return frames


def build(d):
    if d == "back":
        return build_back()
    k = {i: load(d, i) for i in range(1, 5)}
    if d == "back":
        # key 3: take the box cutter off the long right arm first (it hangs at x 63-77, rows
        # 82-93, under the fist), close the fist with an outline, then swap the arms
        a = k[3].copy()
        a[82:94, 64:78] = 0
        for x in range(64, 78):
            col = np.nonzero(a[60:82, x, 3])[0]
            if len(col):
                a[60 + col.max(), x] = (11, 13, 18, 255)
        k[3] = swap(a)  # right arm forward (bent), left arm back (extended)
    # checked by eye on the Gemini keys: from the front every key holds the box cutter; from
    # behind keys 2 and 4 show an empty right fist and key 3 lost it in the arm swap
    if d == "back":
        for i in (2, 3, 4):
            k[i] = add_knife(k[i], d)
    k[4] = tween(k[3], k[4])            # flight: arms keep the knife-forward phase
    m = {i: mirror_legs(k[i])[0] for i in range(1, 5)}
    k[5] = tween(k[3], m[1])            # other leg lands, knife arm forward
    k[6] = m[2]                         # passing
    k[7] = tween(k[1], m[3])            # knife arm back
    k[8] = tween(k[1], m[4])
    frames = []
    for i in range(1, 9):
        frames.append(k[i])
        frames.append(tween(k[i % 8 + 1], k[i]))  # arms lead, legs follow
    return frames


def main():
    path = "art/sprites/player/animations.json"
    data = json.load(open(path, encoding="utf-8"))
    for d in ("front", "back"):
        DIR["d"] = d
        frames = build(d)
        n = len(frames)
        import glob, os
        for f in glob.glob(DST.format(d, "*")):
            os.remove(f)
        strip = Image.new("RGBA", (W * n, 128), (0, 0, 0, 0))
        g = []
        for i, f in enumerate(frames, 1):
            im = Image.fromarray(np.ascontiguousarray(f), "RGBA")
            im.save(DST.format(d, i)); strip.paste(im, (W * (i - 1), 0))
            b = Image.new("RGBA", (W, 128), (46, 48, 56, 255)); b.alpha_composite(im)
            g.append(b.convert("RGB").resize((W * 3, 384), Image.NEAREST))
        strip.save(f"art/sprites/player/run-{d}.png")
        dur = [round(CYCLE_MS / n)] * n
        g[0].save(f"art/preview-run-{d}.gif", save_all=True, append_images=g[1:], duration=dur[0], loop=0)
        data["animations"][f"run_{d}"] = {
            "strip": f"art/sprites/player/run-{d}.png", "frame_size": [W, 128], "frames": n, "loop": True,
            "duration_ms": dur, "root_motion_px": [5.0] * n,
            "godot": {"speed_fps": 10, "frame_duration": [t / 100 for t in dur]}}
        tops = [int(np.nonzero(f[..., 3].any(1))[0].min()) for f in frames]
        print(d, n, "frames, head heights", tops)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2)


if __name__ == "__main__":
    main()
