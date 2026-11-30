#!/usr/bin/env python3
"""Put a weapon in the player's right hand on the weapon-free ("bare") frames.

Weapons are pre-drawn sprites, one per direction (no pixel rotation):
  art/weapons/<id>/<dir>.png   dir: r dr d dl l ul u ur (flat side view, 45 degree steps),
                               toward away edge-r edge-d up34 down34 (front/back views)
Hand anchors per bare frame: art/anims/weapon_anchors.json
  {"<anim>": {"<frame 1-based>": [fist_x, fist_y, "<blade dir>", "<forearm dir>" | "none", "far"?] | null}}
"far": the weapon hand is the FAR arm (left view: the right hand): weapon drawn behind the torso.
"none": the hand is hidden, the anchor is used as given.
Hammer grip: the blade leaves the THUMB side of the fist, about 45-90 degrees from the forearm
(never along it: the butt would run into the arm); the butt shows on the little-finger side.
The forearm direction (elbow -> fist) finds the fist at the end of the arm.
The grip (centre of the red handle) goes on the fist centre; the knife is drawn over the body,
then the fist's skin pixels are drawn back over the handle, so the fingers close around it.

  python tools/holdweapon.py taglierino atk1_right atk2_right heavy_right
  -> art/sprites/player/armed/<id>/<anim>.png (+ preview gif per anim)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ANCH = "art/anims/weapon_anchors.json"


def grip_of(w):
    """Where the fist closes on the handle: on the knife's axis, between the blade end of the
    handle and its butt, GRIP_AT of the way toward the butt; the blade comes out of the thumb
    side of the fist, the butt out of the little-finger side."""
    op = w[..., 3] > 0
    r, g, b = (w[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    red = op & (r > 90) & (r - g > 50)
    blade = op & (lum > 140) & (abs(r - b) < 30)
    if red.sum() < 3 or blade.sum() < 2:
        ys, xs = np.nonzero(op)
        return int(round(xs.mean())), int(round(ys.mean()))
    hy, hx = np.nonzero(red); by, bx = np.nonzero(blade)
    c = np.array([hx.mean(), hy.mean()]); bc = np.array([bx.mean(), by.mean()])
    axis = (c - bc) / (np.linalg.norm(c - bc) + 1e-6)          # from blade to butt
    t = (np.stack([hx, hy], 1) - c) @ axis
    front = c + axis * t.min()                                   # handle end at the blade
    butt = c + axis * t.max()
    g_ = front + (butt - front) * GRIP_AT
    return int(round(g_[0])), int(round(g_[1]))


GRIP_AT = 0.45


DIRS = {"r": (1, 0), "dr": (1, 1), "d": (0, 1), "dl": (-1, 1), "l": (-1, 0), "ul": (-1, -1),
        "u": (0, -1), "ur": (1, -1)}


def skin_of(body, far=False):
    """Skin pixels; the far arm is in shadow, so it is found with a lower brightness."""
    r, g, b = (body[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    if far:
        return (body[..., 3] > 0) & (lum > 45) & (r > b + 3) & (r - g < 45) & (r - g > -5), lum
    return (body[..., 3] > 0) & (lum > 70) & (r > b + 5) & (r - g < 60), lum


def grow(m, n=1):
    for _ in range(n):
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def arm_and_fist(body, fx, fy, d, far=False):
    """The arm = skin blob nearest the anchor; the fist = its end in the blade direction d
    (pixels within 4 px of the farthest one along d). Returns arm mask, fist centre."""
    from spriteclean import components
    skin, _ = skin_of(body, far)
    lab, sizes = components(skin)
    ys, xs = np.nonzero(skin)
    k = lab[ys, xs][np.argmin((ys - fy) ** 2 + (xs - fx) ** 2)]
    arm = lab == k
    ay, ax = np.nonzero(arm)
    v = np.array(DIRS.get(d, (0, 0)), float)
    if not v.any():
        return arm, (fx, fy)
    v /= np.linalg.norm(v)
    proj = ax * v[0] + ay * v[1]
    end = proj >= proj.max() - 5
    return arm, (int(round(ax[end].mean() - v[0] * 1)), int(round(ay[end].mean() - v[1] * 1)))


def hold(body, weapon, fx, fy, d, arm_d=None, far=False):
    """Knife drawn over the body, then the fist and the forearm on the butt side drawn back over
    it: the handle goes THROUGH the closed hand (blade out of the front of the fist, butt hidden
    by the hand and the arm), with the dark outline of the hand kept."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    d_arm = arm_d or d
    if d_arm == "none":                      # hand hidden behind the body: no snapping
        arm, d_arm = np.zeros(body.shape[:2], bool), d
    else:
        arm, (fx, fy) = arm_and_fist(body, fx, fy, d_arm, far)
    out = body.copy()
    gx, gy = grip_of(weapon)
    ys, xs = np.nonzero(weapon[..., 3] > 0)
    ty, tx = ys - gy + fy, xs - gx + fx
    ok = (ty >= 0) & (ty < body.shape[0]) & (tx >= 0) & (tx < body.shape[1])
    if far:                                  # far hand: the torso covers the weapon
        ok[ok] &= (body[ty[ok], tx[ok], 3] == 0) | arm[ty[ok], tx[ok]]
    out[ty[ok], tx[ok]] = weapon[ys[ok], xs[ok]]
    _, lum = skin_of(body)
    yy, xx = np.mgrid[:body.shape[0], :body.shape[1]]
    v = np.array(DIRS.get(d_arm, (0, 0)), float)
    behind = ((xx - fx) * v[0] + (yy - fy) * v[1]) <= 1          # not ahead of the fist
    fist = arm & ((yy - fy) ** 2 + (xx - fx) ** 2 <= 20)
    hand = fist | (arm & behind)
    hand |= grow(hand) & (body[..., 3] > 0) & (lum < 45)          # its outline
    out[hand] = body[hand]
    return out, (fx, fy)


def main():
    wid, anims = sys.argv[1], sys.argv[2:]
    A = json.load(open(ANCH))
    D = json.load(open("art/sprites/player/animations.json"))["animations"]
    os.makedirs(f"art/sprites/player/armed/{wid}", exist_ok=True)
    for anim in anims:
        e = D[anim]
        fw = e["frame_size"][0]
        strip = np.array(Image.open(e["strip"]).convert("RGBA"))
        n = strip.shape[1] // fw
        frames = []
        for i in range(n):
            f = strip[:, fw * i:fw * (i + 1)]
            a = A.get(anim, {}).get(str(i + 1))
            if a:
                w = np.array(Image.open(f"art/weapons/{wid}/{a[2]}.png").convert("RGBA"))
                f, fist = hold(f, w, a[0], a[1], a[2], a[3] if len(a) > 3 else None,
                               len(a) > 4 and a[4] == "far")
                print(f"  {anim} {i + 1}: fist at {fist}")
            frames.append(f)
        out = f"art/sprites/player/armed/{wid}/{anim.replace('_', '-')}.png"
        Image.fromarray(np.concatenate(frames, 1), "RGBA").save(out)
        ims = []
        for f in frames:
            bg = Image.new("RGBA", (fw, 128), (60, 62, 70, 255)); bg.alpha_composite(Image.fromarray(f))
            ims.append(bg.resize((fw * 2, 256), Image.NEAREST).convert("P"))
        ims[0].save(out.replace(".png", ".gif"), save_all=True, append_images=ims[1:],
                    duration=e["duration_ms"], loop=0)
        print(out, n)


if __name__ == "__main__":
    main()
