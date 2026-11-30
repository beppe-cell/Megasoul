#!/usr/bin/env python3
"""Recipes for the player's combat animations (weapon-free 'bare' frames, right view).

Frames are placed on the back foot (leftmost foot pixel when facing right): lunges and steps move
forward from where he stands. Timings: art/weapons.json (combo) and hit 390 / death 3050 ms.
  python tools/player_combat_recipes.py && for r in art/anims/player_*_right.json; do
      python tools/animkit.py build $r; done
"""
import json

import numpy as np
from PIL import Image

D = "art/sprites/player/frames/src/bare/cb-"
ANIMS = {
    "atk1": (["atk1-a-a", "atk1-a-b", "atk1-b-a", "atk1-b-b"], [90, 110, 170, 150]),   # reach at 200 ms
    "off1": (["off-a-a", "off-a-b"], [170, 250]),                                    # hook at 170 ms
    "atk2": (["atk1-b-b", "atk2-a", "atk2-b"], [150, 160, 150]),                      # thrust at 150 ms
    "off2": (["atk2-b", "off-b-a", "off-b-b"], [160, 140, 140]),                      # shove at 160 ms
    "heavy": (["heavy-a", "heavy-b"], [600, 400]),                                    # strike at 600 ms
    "hit": (["hit-a", "hit-b"], [130, 260]),
    "death": (["death-a-a", "death-a-b", "death-b-a", "death-b-b"], [300, 500, 250, 2000]),
}


def back_foot(a):
    op = a[..., 3] > 0
    bot = np.nonzero(op.any(1))[0].max()
    m = op.copy(); m[:bot - 4] = False
    return np.nonzero(m)[1].min(), bot


for name, (frames, dur) in ANIMS.items():
    A = {f: np.array(Image.open(D + f + ".png").convert("RGBA")) for f in frames}
    x0 = back_foot(A[frames[0]])[0]
    der = []
    for i, f in enumerate(frames):
        bx, bot = back_foot(A[f])
        der.append({"name": f"k{i}", "from": f, "ops": [{"op": "shift", "dx": int(70 - bx), "dy": int(127 - bot)}]})
    R = {"anim": f"{name}_right", "frame_size": [192, 128], "prop_hand": "near", "max_colors": 66,
         "sources": {f: D + f + ".png" for f in frames}, "derived": der, "keys": [d["name"] for d in der],
         "inbetweens": "none", "durations_ms": dur, "loop": False, "auto_tweens": True, "tween_ms": 50,
         "out": {"frames": f"art/sprites/player/frames/bare-{name}-right-{{}}.png",
                 "strip": f"art/sprites/player/bare/{name}-right.png",
                 "preview": f"art/preview-player-{name}-right.gif"},
         "notes": "Weapon-free combat animation (fist ready for any weapon). Back foot fixed at x=70."}
    json.dump(R, open(f"art/anims/player_{name}_right.json", "w"), indent=2)
    print(name, sum(dur), "ms")
