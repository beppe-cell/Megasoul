#!/usr/bin/env python3
"""Recipes for the player's weapon-free combat animations, FRONT view (cbf-* frames).

Same moves and the same timings as the right view (tools/player_combat_recipes.py). Frames are
placed on the centre of the feet at x=96, ground on row 127. The atk1 sheet was mirrored on import
(Gemini punched with the image-right arm; the weapon arm is the image-LEFT one from the front).
The off sheet is mirrored too (off-*m): every strike goes to the SAME side of the image (image
left, the side of his right arm), so the combo never flips sides. atk2 has no sheet yet: it
reuses the atk1 poses.
  python tools/player_combat_front.py && for r in art/anims/player_*_front.json; do
      python tools/animkit.py build $r; done
"""
import json

import numpy as np
from PIL import Image

D = "art/sprites/player/frames/src/bare/cbf-"
ANIMS = {
    "atk1": (["off-0m", "atk1-0", "atk1-1"], [200, 170, 150]),
    "off1": (["off-0m", "off-1m", "off-0m"], [170, 150, 100]),
    "atk2": (["atk1-1", "atk1-0", "atk1-1"], [150, 160, 150]),   # placeholder until its sheet
    "off2": (["off-0m", "off-2m", "off-0m"], [160, 160, 120]),
    "heavy": (["heavy-0", "heavy-1"], [600, 400]),
    "hit": (["hit-0", "hit-1", "hit-1"], [130, 100, 160]),
    "death": (["death-0", "death-1", "death-2", "death-3"], [300, 500, 250, 2000]),
}
TWEENS = {"heavy", "death"}
# hand-made in-betweens: (anim, key index) -> extra ops (hit: the stagger pose straightened up,
# halfway between the snap-back and the hunch; auto tweens only shifted the stagger)
EXTRA = {("hit", 1): [{"op": "bend", "angle": -14}]}


def feet(a):
    op = a[..., 3] > 0
    bot = np.nonzero(op.any(1))[0].max()
    xs = np.nonzero(op[bot - 5:bot + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2, bot


# off sheet mirrored: strikes on the same side as atk1
for f in ("off-0", "off-1", "off-2"):
    Image.open(D + f + ".png").transpose(Image.FLIP_LEFT_RIGHT).save(D + f + "m.png")
for name, (frames, dur) in ANIMS.items():
    A = {f: np.array(Image.open(D + f + ".png").convert("RGBA")) for f in frames}
    der = []
    for i, f in enumerate(frames):
        cx, bot = feet(A[f])
        der.append({"name": f"k{i}", "from": f, "ops": EXTRA.get((name, i), []) +
                    [{"op": "shift", "dx": int(round(96 - cx)), "dy": int(127 - bot)}]})
    R = {"anim": f"{name}_front", "frame_size": [192, 128], "prop_hand": "image_left", "max_colors": 66,
         "sources": {f: D + f + ".png" for f in frames}, "derived": der, "keys": [d["name"] for d in der],
         "inbetweens": "none", "durations_ms": dur, "loop": False, "auto_tweens": name in TWEENS,
         "tween_ms": 50, "tween_turn": 0,
         "out": {"frames": f"art/sprites/player/frames/bare-{name}-front-{{}}.png",
                 "strip": f"art/sprites/player/bare/{name}-front.png",
                 "preview": f"art/preview-player-{name}-front.gif"},
         "notes": "Weapon-free combat, front view. Feet centre at x=96."}
    json.dump(R, open(f"art/anims/player_{name}_front.json", "w"), indent=2)
    print(name, sum(dur), "ms")
