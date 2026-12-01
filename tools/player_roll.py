#!/usr/bin/env python3
"""Roll (dodge) animations of the player, weapon-free, right / front / back (left = right mirrored).

Frames from art/raw/bare/player-roll-<view>.jpg, imported at the idle head scale (Gemini drew them
smaller: right --grid 4.56, front 5.17, back 4.34). Every frame is placed on the centre of its
body at x=96 with the lowest pixel on row 127: the prototype moves the sprite itself, so the
frames must not drift. 560 ms like the roll in the prototype (ROLL_MS).
  python tools/player_roll.py && for v in right front back; do python tools/animkit.py build art/anims/player_roll_$v.json; done
  python tools/mirroranims.py roll
"""
import json

import numpy as np
from PIL import Image

D = "art/sprites/player/frames/src/bare/crl-"
DUR = [100, 130, 130, 200]
for v in ("right", "front", "back"):
    frames = [f"{v}-{i}" for i in range(4)]
    der = []
    for i, f in enumerate(frames):
        a = np.array(Image.open(D + f + ".png").convert("RGBA"))
        op = a[..., 3] > 0
        ys, xs = np.nonzero(op)
        der.append({"name": f"k{i}", "from": f, "ops": [{"op": "shift", "dx": int(round(96 - (xs.min() + xs.max()) / 2)),
                                                          "dy": int(127 - ys.max())}]})
    R = {"anim": f"roll_{v}", "frame_size": [192, 128], "prop_hand": "near", "max_colors": 66,
         "sources": {f: D + f + ".png" for f in frames}, "derived": der, "keys": [d["name"] for d in der],
         "inbetweens": "none", "durations_ms": DUR, "loop": False,
         "out": {"frames": f"art/sprites/player/frames/bare-roll-{v}-{{}}.png",
                 "strip": f"art/sprites/player/bare/roll-{v}.png",
                 "preview": f"art/preview-player-roll-{v}.gif"},
         "notes": "Roll (dodge), weapon-free. Body centre at x=96."}
    json.dump(R, open(f"art/anims/player_roll_{v}.json", "w"), indent=2)
    print(v, sum(DUR), "ms")
