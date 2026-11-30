#!/usr/bin/env python3
"""Weapon layer for the player's animations: swap weapons without redrawing the body.

Animations of a weapon CLASS are generated once with the class's reference weapon (art/weapons.json).
For each frame we store a HAND ANCHOR: grip pixel and blade direction, in
art/anims/weapon_anchors.json  {"<anim>": {"<frame>": [gx, gy, angle_deg], ...}, ...}
(angle 0 = pointing right, clockwise positive; frames where the weapon is hidden: null).

  python tools/weaponrig.py guess <strip.png> <frame_w> <anim>     # auto-guess anchors, write json
  python tools/weaponrig.py compose <anim> <weapon_id> <out.png>   # body strip + another weapon

Bodies without the weapon: art/sprites/player/<anim>-bare.png (reference weapon removed with
tools/propmask.py capsules, same as the left-facing views). compose() draws the weapon sprite
rotated about its grip onto each bare frame at the anchor, then re-outlines it.
"""
import json
import sys

import numpy as np
from PIL import Image

ANCH = "art/anims/weapon_anchors.json"


def guess(frame):
    """FIRST GUESS ONLY (the shirt is red too: check every frame by eye and fix the json).
    Grip = centre of the red handle pixels; direction = from the grip to the farthest light
    blade pixel next to the handle. Returns None when no handle is visible."""
    op = frame[..., 3] > 0
    r, g, b = (frame[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    handle = op & (r > 120) & (g < 70) & (b < 70) & (r - g > 70)       # bright red, not the shirt's maroon
    if handle.sum() < 4:
        return None
    ys, xs = np.nonzero(handle)
    gy, gx = ys.mean(), xs.mean()
    blade = op & (lum > 150) & (abs(r - b) < 25)
    by, bx = np.nonzero(blade)
    if not len(by):
        return [int(gx), int(gy), 0.0]
    d = (by - gy) ** 2 + (bx - gx) ** 2
    near = d < 30 ** 2
    if not near.any():
        return [int(gx), int(gy), 0.0]
    k = np.argmax(np.where(near, d, -1))
    return [int(gx), int(gy), float(np.degrees(np.arctan2(by[k] - gy, bx[k] - gx)))]


def draw_weapon(body, sprite, grip, anchor, k=4):
    """Rotate the weapon sprite (pointing right, grip pixel given) to anchor angle at 4x with
    nearest neighbour, bring it back with a per-block majority and paste it at the grip."""
    gx, gy, ang = anchor
    h, w = sprite.shape[:2]
    big = Image.fromarray(sprite, "RGBA").resize((w * k, h * k), Image.NEAREST)
    pad = max(w, h) * k * 2
    canvas = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
    ox, oy = pad // 2 - grip[0] * k, pad // 2 - grip[1] * k
    canvas.paste(big, (ox, oy))
    canvas = canvas.rotate(-ang, resample=Image.NEAREST, center=(pad // 2, pad // 2))
    small = np.array(canvas.resize((pad // k, pad // k), Image.NEAREST))
    out = body.copy()
    cy, cx = pad // k // 2, pad // k // 2
    ys, xs = np.nonzero(small[..., 3] > 0)
    for y, x in zip(ys, xs):
        ty, tx = gy + y - cy, gx + x - cx
        if 0 <= ty < out.shape[0] and 0 <= tx < out.shape[1]:
            out[ty, tx] = small[y, x]
    return out


def main():
    cmd = sys.argv[1]
    data = json.load(open(ANCH)) if __import__("os").path.exists(ANCH) else {}
    if cmd == "guess":
        strip, fw, anim = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        im = np.array(Image.open(strip).convert("RGBA"))
        data[anim] = {str(i + 1): guess(im[:, fw * i:fw * (i + 1)]) for i in range(im.shape[1] // fw)}
        json.dump(data, open(ANCH, "w"), indent=1)
        print(json.dumps(data[anim]))
    elif cmd == "compose":
        anim, wid, out = sys.argv[2], sys.argv[3], sys.argv[4]
        W = json.load(open("art/weapons.json"))["weapons"][wid]
        A = json.load(open("art/sprites/player/animations.json"))["animations"][anim]
        fw = A["frame_size"][0]
        body = np.array(Image.open(A["strip"].replace(".png", "-bare.png")).convert("RGBA"))
        spr = np.array(Image.open(W["sprite"]).convert("RGBA"))
        res = body.copy()
        for i in range(body.shape[1] // fw):
            a = data.get(anim, {}).get(str(i + 1))
            if a:
                res[:, fw * i:fw * (i + 1)] = draw_weapon(body[:, fw * i:fw * (i + 1)], spr, W["grip"], a)
        Image.fromarray(res, "RGBA").save(out)
        print(out)


if __name__ == "__main__":
    main()
