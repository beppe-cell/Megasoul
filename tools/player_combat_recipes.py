#!/usr/bin/env python3
"""Recipes for the player's combat animations (weapon-free 'bare' frames, right view).

Frames are placed on the torso (mean x of the red shirt) at x=100, so the body does not shake
between frames or between chained attacks; only the heavy strike lunges forward (LUNGE px).
Ground: the lowest pixel on row 127. Far-arm (off-hand) frames: tools/fararm.py. Timings: art/weapons.json (combo) and hit 390 / death 3050 ms.
  python tools/player_combat_recipes.py && for r in art/anims/player_*_right.json; do
      python tools/animkit.py build $r; done
"""
import json

import numpy as np
from PIL import Image

D = "art/sprites/player/frames/src/bare/cb-"
ANIMS = {
    # every combo move starts and ends on the same guard (atk1-b-b): chained moves do not jump
    "atk1": (["atk1-a-a", "atk1-b-a", "atk1-b-b"], [200, 170, 150]),          # reach at 200 ms
    "off1": (["atk1-b-b", "fa-half", "fa-ext", "atk1-b-b"], [70, 100, 150, 100]),  # far-arm cross at 170
    "atk2": (["atk1-b-b", "atk2-a", "atk1-b-b"], [150, 160, 150]),            # thrust at 150 ms
    "off2": (["atk1-b-b", "fa-hookhalf", "fa-hook", "atk1-b-b"], [70, 90, 160, 120]),  # far-arm hook at 160
    "heavy": (["heavy-a", "heavy-b"], [600, 400]),                            # strike at 600 ms
    "hit": (["hit-a", "hit-b"], [130, 260]),
    "death": (["death-a-a", "death-a-b", "death-b-a", "death-b-b"], [300, 500, 250, 2000]),
}
TWEENS = {"heavy", "death"}  # same-body combo frames need no morphs: they only add wobble


LUNGE = {"heavy": {1: 10}}


def torso_x(a):
    op = a[..., 3] > 0
    r, g = a[..., 0].astype(int), a[..., 1].astype(int)
    return int(round(np.nonzero(op & (r > 90) & (r - g > 50))[1].mean()))


def back_foot(a):
    op = a[..., 3] > 0
    bot = np.nonzero(op.any(1))[0].max()
    m = op.copy(); m[:bot - 4] = False
    return np.nonzero(m)[1].min(), bot


for name, (frames, dur) in ANIMS.items():
    A = {f: np.array(Image.open(D + f + ".png").convert("RGBA")) for f in frames}
    der = []
    for i, f in enumerate(frames):
        # far-arm frames share the guard's body: align them like the guard (their arm moves the
        # shirt mean)
        g = np.array(Image.open(D + "atk1-b-b.png").convert("RGBA")) if f.startswith("fa-") else A[f]
        bot = back_foot(g)[1]
        dx = 100 + LUNGE.get(name, {}).get(i, 0) - torso_x(g)
        der.append({"name": f"k{i}", "from": f, "ops": [{"op": "remove_badge"}, {"op": "shift", "dx": int(dx), "dy": int(127 - bot)}]})
    R = {"anim": f"{name}_right", "frame_size": [192, 128], "prop_hand": "near", "max_colors": 66,
         "sources": {f: D + f + ".png" for f in frames}, "derived": der, "keys": [d["name"] for d in der],
         "inbetweens": "none", "durations_ms": dur, "loop": False, "auto_tweens": name in TWEENS, "tween_ms": 50,
         "out": {"frames": f"art/sprites/player/frames/bare-{name}-right-{{}}.png",
                 "strip": f"art/sprites/player/bare/{name}-right.png",
                 "preview": f"art/preview-player-{name}-right.gif"},
         "notes": "Weapon-free combat animation (fist ready for any weapon). Torso fixed at x=100."}
    json.dump(R, open(f"art/anims/player_{name}_right.json", "w"), indent=2)
    print(name, sum(dur), "ms")
