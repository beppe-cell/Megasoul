#!/usr/bin/env python3
"""Put a weapon in the player's hand on an existing strip (walk, run, idle): no new drawing.

Hands are found per frame from the bare-skin arms (short sleeves): each arm is a skin component
below the face; its hand is the pixel farthest from the component's top (the shoulder end).
Front/back views: the two side arms (image left / image right). Side view (facing right): the near
(left) hand is the visible one; the far (right) hand, hidden and darker, is taken from the near
hand half a cycle later (the gait is symmetric), shifted back by the shoulder width.
Weapons: cutter (RIGHT hand; red handle centred on the fist, blade out) and shield (LEFT hand).
Drawing order: a weapon held on the far side of the body goes BEHIND the character, otherwise on
top, and then the fist is pasted back over the handle so the hand grips it.

  python tools/armprop.py walk16-front.png --fw 80 --view front --weapon cutter --out x.png
"""
import argparse

import numpy as np
from PIL import Image

W8 = "art/weapons/"


def skin(f):
    r, g, b, a = [f[..., i].astype(int) for i in range(4)]
    return (a > 0) & (r > 95) & (r < 235) & (g > 70) & (g < 205) & (b > 55) & (b < 190) & (r >= g) \
        & (g >= b - 8) & (r - b < 70) & (r - b > 8)


def comps(m):
    H, W = m.shape; seen = np.zeros_like(m); out = []
    for y0, x0 in zip(*np.nonzero(m)):
        if seen[y0, x0]:
            continue
        st = [(y0, x0)]; seen[y0, x0] = 1; c = []
        while st:
            y, x = st.pop(); c.append((y, x))
            for yy in range(y - 1, y + 2):
                for xx in range(x - 1, x + 2):
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = 1; st.append((yy, xx))
        out.append(np.array(c))
    return out


def arm_hands(f):
    """(x, y) of the hand of every bare arm below the face, as [(hand, arm pixels), ...]."""
    ys = np.nonzero(f[..., 3])[0]; top, bot = ys.min(), ys.max()
    out = []
    for c in comps(skin(f)):
        if len(c) < 10 or c[:, 0].max() < top + .42 * (bot - top):   # face, neck, stripe: too high
            continue
        t = c[c[:, 0].argmin()]; h = c[((c - t) ** 2).sum(1).argmax()]
        if h[0] < top + .45 * (bot - top):      # a hand is never as high as the face
            continue
        out.append(((int(h[1]), int(h[0])), c, f[c[:, 0], c[:, 1]].copy()))
    return out


def sprite_grip(img, grip_col):
    """Grip point of a weapon sprite: centroid of its handle colour."""
    a = np.array(img.convert("RGBA")).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    if grip_col == "red":
        m = (al > 0) & (r > 100) & (r > g + 40) & (r > b + 40)
    else:
        m = al > 0
    ys, xs = np.nonzero(m)
    return float(xs.mean()), float(ys.mean())


CUT = {"d": (0, 1), "dl": (-.7, .7), "dr": (.7, .7), "l": (-1, 0), "r": (1, 0),
       "u": (0, -1), "ul": (-.7, -.7), "ur": (.7, -.7)}


def fist(hand, arm, cols, r=4.6):
    """The fist: arm pixels near the hand tip, with their own colours; and its centre."""
    hx, hy = hand
    sel = ((arm[:, 0] - hy) ** 2 + (arm[:, 1] - hx) ** 2) <= r * r
    pts, cl = arm[sel], cols[sel]
    cy, cx = pts.mean(0) if len(pts) else (hy, hx)
    return pts, cl, (float(cx), float(cy))


def forearm_dir(hand, arm):
    """Unit direction elbow -> hand from the lower part of the arm."""
    hx, hy = hand
    d2 = (arm[:, 0] - hy) ** 2 + (arm[:, 1] - hx) ** 2
    near = arm[(d2 > 16) & (d2 < 144)]
    if not len(near):
        return 0.0, 1.0
    my, mx = near.mean(0); v = np.array([hx - mx, hy - my]); n = np.linalg.norm(v) + 1e-9
    return v[0] / n, v[1] / n


VIEW_CUT = {"front": "d", "back": "d", "right": "dr"}    # blade out of the pinky side of the fist


def handle_anchor(spr):
    """Point of the cutter that sits in the middle of the fist: on the handle, 40% of the way from
    its butt (the end away from the blade) towards the blade."""
    a = np.array(spr).astype(int); r, g, b, al = [a[..., i] for i in range(4)]
    red = (al > 0) & (r > 100) & (r > g + 40) & (r > b + 40)
    light = (al > 0) & (r > 150) & (g > 130) & (b > 100)
    ry, rx = np.nonzero(red); ly, lx = np.nonzero(light)
    c = np.array([rx.mean(), ry.mean()]); d = np.array([lx.mean(), ly.mean()]) - c
    d /= np.linalg.norm(d) + 1e-9
    t = (np.stack([rx, ry], 1) - c) @ d                    # handle extent along the blade axis
    butt = c + d * t.min()
    return butt + d * (t.max() - t.min()) * .4


def grip_cutter(c, frame, hand, arm, cols, view, darken=1.0):
    """The cutter IN the fist: its handle's upper part inside the closed hand, the rest of the
    handle and the blade coming out of the pinky side along the forearm; the whole fist (pixels
    and outline, from the frame) drawn back over it."""
    hx, hy = hand
    dx, dy = forearm_dir(hand, arm)
    fx, fy = hx - dx * 3.0, hy - dy * 3.0                  # fist centre: a little back from the tip
    spr = Image.open(W8 + "taglierino/" + VIEW_CUT[view] + ".png").convert("RGBA")
    ax, ay = handle_anchor(spr)
    sa = np.array(spr)
    al = sa[..., 3] > 0; r_, g_, b_ = [sa[..., i].astype(int) for i in range(3)]
    red = al & (r_ > 100) & (r_ > g_ + 40) & (r_ > b_ + 40); light = al & (r_ > 150) & (g_ > 130) & (b_ > 100)
    bd = np.array([np.nonzero(light)[1].mean() - np.nonzero(red)[1].mean(),
                   np.nonzero(light)[0].mean() - np.nonzero(red)[0].mean()]); bd /= np.linalg.norm(bd) + 1e-9
    yy_, xx_ = np.mgrid[0:sa.shape[0], 0:sa.shape[1]]
    sa[((xx_ - ax) * bd[0] + (yy_ - ay) * bd[1]) < -1.0] = 0     # nothing sticks out on the thumb side
    under = c.copy()
    paste(c, sa, int(round(fx - ax)), int(round(fy - ay)))
    H, W = c.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    m = ((yy - fy) ** 2 + (xx - fx) ** 2 <= 3.8 ** 2) & (frame[..., 3] > 0)   # fingers + outline
    if darken != 1.0:
        src = frame.copy(); src[..., :3] = (src[..., :3] * darken).astype(np.uint8)
    else:
        src = under
    c[m] = src[m]


def paste(canvas, spr, x, y):
    """Alpha-paste spr (RGBA array) with its (0,0) at x, y, clipped."""
    H, W = canvas.shape[:2]; h, w = spr.shape[:2]
    for yy in range(h):
        ty = y + yy
        if not 0 <= ty < H:
            continue
        for xx in range(w):
            tx = x + xx
            if 0 <= tx < W and spr[yy, xx, 3]:
                canvas[ty, tx] = spr[yy, xx]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--view", choices=["right", "front", "back"], required=True)
    ap.add_argument("--weapon", choices=["cutter", "shield"], required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    im = np.array(Image.open(a.strip).convert("RGBA")); fw = a.fw; n = im.shape[1] // fw
    frames = [im[:, i * fw:(i + 1) * fw].copy() for i in range(n)]
    hands = []
    for f in frames:
        hs = arm_hands(f)
        xs = [h[0][0] for h in hs]
        if a.view == "right":     # visible (near, left) hand: the lowest arm end
            hands.append(max(hs, key=lambda h: h[0][1]) if hs else None)
        else:
            if len(hs) == 1:          # the arm in shadow is often missed: mirror the other one about the polo
                r_, g_, b_, a_ = [f[..., k].astype(int) for k in range(4)]
                cx = int(np.median(np.nonzero((a_ > 0) & (r_ > 110) & (g_ < 70) & (b_ < 80))[1]))
                (hx, hy), arm, cols = hs[0]
                mirror = arm.copy(); mirror[:, 1] = 2 * cx - mirror[:, 1]
                ok = (mirror[:, 1] >= 0) & (mirror[:, 1] < fw)
                hs.append(((2 * cx - hx, hy), mirror[ok], cols[ok]))
            hands.append((min(hs, key=lambda h: h[0][0]), max(hs, key=lambda h: h[0][0])) if len(hs) >= 2 else None)
    out = []
    for i, f in enumerate(frames):
        c = np.zeros_like(f)
        if a.view == "right":
            near = hands[i]; far = hands[(i + n // 2) % n]
            if a.weapon == "cutter":       # right hand = far arm, BEHIND the body, cutter in its fist
                if far is None:
                    out.append(f); continue
                (hx, hy), farm, fcols = far
                off = np.array([0, 3])                      # far shoulder a little ahead of the near one
                back = np.zeros_like(f)                     # the far arm, darker, on its own layer
                for (y, x), col in zip(farm + off, fcols):
                    if 0 <= y < f.shape[0] and 0 <= x < f.shape[1]:
                        back[y, x] = list((col[:3] * .8).astype(np.uint8)) + [255]
                grip_cutter(back, back.copy(), (hx + 3, hy), farm + off, fcols, "right")
                c[:] = back; paste(c, f, 0, 0)              # the character over it
                out.append(c); continue
            else:                          # shield in the near (left) hand, on top, nearly edge-on
                if near is None:
                    out.append(f); continue
                (hx, hy), arm, _ = near
                s = np.array(Image.open(W8 + "coperchio/tq-right.png").convert("RGBA"))
                paste(c, f, 0, 0); paste(c, s, hx - s.shape[1] // 2 + 3, hy - s.shape[0] // 2 - 2)
                out.append(c); continue
        if hands[i] is None:
            out.append(f); continue
        img_left, img_right = hands[i]
        right_hand = img_left if a.view == "front" else img_right     # his right
        left_hand = img_right if a.view == "front" else img_left
        if a.weapon == "cutter":
            c[:] = f
            grip_cutter(c, f, right_hand[0], right_hand[1], right_hand[2], a.view)
        else:
            (hx, hy), arm, cols = left_hand
            # carried at the side, face turned outward: seen three-quarter from the front and the back
            name = "tq-right.png" if a.view == "front" else "tq-left.png"
            s = np.array(Image.open(W8 + "coperchio/" + name).convert("RGBA"))
            ox, oy = hx - s.shape[1] // 2, hy - s.shape[0] // 2 - 4
            if a.view == "front":           # outer face at the viewer, over the hand
                paste(c, f, 0, 0); paste(c, s, ox, oy)
            else:                           # inner side with the tape handle, hand on it
                paste(c, f, 0, 0); paste(c, s, ox, oy)
                pts, cl, _ = fist((hx, hy), arm, cols)        # the fist on the tape handle
                for (y, x), col in zip(pts, cl):
                    c[y, x] = col
        out.append(c)
    Image.fromarray(np.concatenate(out, 1)).save(a.out); print(a.out, n, "frames")


if __name__ == "__main__":
    main()
