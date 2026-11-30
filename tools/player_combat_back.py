#!/usr/bin/env python3
"""Recipes for the player's weapon-free combat animations, BACK view (cbb-* frames).

Same moves and timings as the right and front views. Frames placed on the centre of the feet at
x=96, ground on row 127. Every strike uses the IMAGE-RIGHT arm (his right): in the off sheet
Gemini used the image-left arm for chamber and hook, those frames are mirrored (off-*m).
  python tools/player_combat_back.py && for r in art/anims/player_{atk1,off1,atk2,off2,heavy,hit,death}_back.json; do
      python tools/animkit.py build $r; done
"""
import json

import numpy as np
from PIL import Image

D = "art/sprites/player/frames/src/bare/cbb-"
ANIMS = {
    "atk1": (["atk1-0", "atk1-1", "atk1-2"], [200, 170, 150]),
    "off1": (["off-0m", "off-1", "off-0m"], [170, 150, 100]),
    "atk2": (["atk2-1", "atk1-1", "atk1-2"], [150, 160, 150]),
    "off2": (["off-0m", "off-2m", "off-0m"], [160, 160, 120]),
    "heavy": (["heavy-0", "heavy-1"], [600, 400]),
    "hit": (["hit-0", "hit-1", "hit-1"], [130, 100, 160]),
    "death": (["death-0", "death-1", "death-2", "death-3"], [300, 500, 250, 2000]),
}
TWEENS = {"heavy"}  # death: auto tweens made the kneel bob up and down
# hand-made in-betweens: (anim, key index) -> extra ops (hit: the stagger pose straightened up,
# halfway between the snap-back and the hunch; auto tweens only shifted the stagger)
EXTRA = {("hit", 1): [{"op": "bend", "angle": -14}]}


def feet(a):
    op = a[..., 3] > 0
    bot = np.nonzero(op.any(1))[0].max()
    xs = np.nonzero(op[bot - 5:bot + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2, bot


for name, (frames, dur) in ANIMS.items():
    A = {f: np.array(Image.open(D + f + ".png").convert("RGBA")) for f in frames}
    der = []
    for i, f in enumerate(frames):
        cx, bot = feet(A[f])
        der.append({"name": f"k{i}", "from": f, "ops": EXTRA.get((name, i), []) +
                    [{"op": "shift", "dx": int(round(96 - cx)), "dy": int(127 - bot)}]})
    R = {"anim": f"{name}_back", "frame_size": [192, 128], "prop_hand": "image_right", "max_colors": 66,
         "sources": {f: D + f + ".png" for f in frames}, "derived": der, "keys": [d["name"] for d in der],
         "inbetweens": "none", "durations_ms": dur, "loop": False, "auto_tweens": name in TWEENS,
         "tween_ms": 50, "tween_turn": 0,
         "out": {"frames": f"art/sprites/player/frames/bare-{name}-back-{{}}.png",
                 "strip": f"art/sprites/player/bare/{name}-back.png",
                 "preview": f"art/preview-player-{name}-back.gif"},
         "notes": "Weapon-free combat, back view. Feet centre at x=96."}
    json.dump(R, open(f"art/anims/player_{name}_back.json", "w"), indent=2)
    print(name, sum(dur), "ms")
