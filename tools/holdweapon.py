#!/usr/bin/env python3
"""Put a weapon in the player's right hand on the weapon-free ("bare") frames.

Weapons are pre-drawn sprites, one per direction (no pixel rotation):
  art/weapons/<id>/<dir>.png   dir: r dr d dl l ul u ur (flat side view, 45 degree steps),
                               toward away edge-r edge-d up34 down34 (front/back views)
Hand anchors per bare frame: art/anims/weapon_anchors.json
  {"<anim>": {"<frame 1-based>": [fist_x, fist_y, "<dir>"] | null}}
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
    op = w[..., 3] > 0
    r, g = w[..., 0].astype(int), w[..., 1].astype(int)
    red = op & (r > 90) & (r - g > 50)
    ys, xs = np.nonzero(red if red.sum() >= 3 else op)
    return int(round(xs.mean())), int(round(ys.mean()))


def hold(body, weapon, fx, fy, r_fist=4):
    out = body.copy()
    gx, gy = grip_of(weapon)
    ys, xs = np.nonzero(weapon[..., 3] > 0)
    ty, tx = ys - gy + fy, xs - gx + fx
    ok = (ty >= 0) & (ty < body.shape[0]) & (tx >= 0) & (tx < body.shape[1])
    out[ty[ok], tx[ok]] = weapon[ys[ok], xs[ok]]
    # fingers over the handle: the body's skin pixels around the fist
    r, g, b = (body[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    skin = (body[..., 3] > 0) & (lum > 80) & (r > b + 5) & (r - g < 60)
    yy, xx = np.mgrid[:body.shape[0], :body.shape[1]]
    near = (abs(yy - fy) <= r_fist) & (abs(xx - fx) <= r_fist)
    m = skin & near
    out[m] = body[m]
    return out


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
                f = hold(f, w, a[0], a[1])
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
