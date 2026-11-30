#!/usr/bin/env python3
"""Left view of side animations = the right view mirrored (same timing, same frames).

  python tools/mirroranims.py atk1 off1 atk2 off2 heavy hit death
For each <anim>_right in art/sprites/player/animations.json: writes the mirrored strip next to it
(<name>-left.png), adds <anim>_left to animations.json, and mirrors its weapon anchors
(x -> width-1-x, directions r<->l, ur<->ul, dr<->dl) only when the left anchors do not exist yet.
NOTE: mirrored, the near (weapon) arm becomes the character's LEFT arm; the weapon belongs in the
RIGHT hand = the FAR arm of the mirrored frames: set the left anchors by hand on the far arm,
with "far" (tools/holdweapon.py draws it behind the torso).
"""
import json
import sys

import numpy as np
from PIL import Image

FLIP = {"r": "l", "l": "r", "ur": "ul", "ul": "ur", "dr": "dl", "dl": "dr", "u": "u", "d": "d"}
AJ = "art/sprites/player/animations.json"
ANCH = "art/anims/weapon_anchors.json"

D = json.load(open(AJ))
A = json.load(open(ANCH))
for name in sys.argv[1:]:
    e = dict(D["animations"][f"{name}_right"])
    fw = e["frame_size"][0]
    im = np.array(Image.open(e["strip"]).convert("RGBA"))
    n = im.shape[1] // fw
    out = np.concatenate([im[:, fw * i:fw * (i + 1)][:, ::-1] for i in range(n)], 1)
    e["strip"] = e["strip"].replace("-right.png", "-left.png")
    e["mirror_of"] = f"{name}_right"
    e.pop("recipe", None)
    Image.fromarray(out, "RGBA").save(e["strip"])
    D["animations"][f"{name}_left"] = e
    if f"{name}_right" in A and f"{name}_left" not in A:   # hand-set left anchors are kept
        A[f"{name}_left"] = {k: (None if v is None else [fw - 1 - v[0], v[1]] + [FLIP[d] for d in v[2:]])
                             for k, v in A[f"{name}_right"].items()}
    print(name, "->", e["strip"])
json.dump(D, open(AJ, "w"), indent=1)
json.dump(A, open(ANCH, "w"), indent=1)
