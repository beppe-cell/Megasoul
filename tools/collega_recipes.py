#!/usr/bin/env python3
"""Write the animkit recipes of the Collega for one view (frames placed by torso, toe or heel).

  python tools/collega_recipes.py right   # sources art/sprites/collega/frames/src/c-*.png
  python tools/collega_recipes.py left    # sources .../cl-*.png
Facing right the toe is the rightmost foot pixel; facing left the leftmost.
"""
import json
import sys

import numpy as np
from PIL import Image

VIEW = sys.argv[1] if len(sys.argv) > 1 else "right"
PRE = {"right": "c", "left": "cl", "front": "cf", "back": "cb"}[VIEW]
D = "art/sprites/collega/frames/src/"
SUF = {"right": "", "left": "-left", "front": "-front", "back": "-back"}[VIEW]


def load(n):
    return np.array(Image.open(D + f"{PRE}-{n}.png").convert("RGBA")).astype(int)


def torso(a):
    op = a[..., 3] > 0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = op & (r > 70) & (r < 140) & (g > 45) & (g < 105) & (b < 80) & (r - b > 25)
    return np.nonzero(m)[1].mean()


def foot(a, side):
    op = a[..., 3] > 0
    lum = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    bot = np.nonzero(op.any(1))[0].max()
    m = op & (lum < 95)
    m[:bot - 5] = False
    xs = np.nonzero(m)[1]
    front = (side == "toe") == (VIEW == "right")
    return xs.max() if front else xs.min()


def head_mid(a):
    op = a[..., 3] > 0
    top = np.nonzero(op.any(1))[0].min()
    return np.nonzero(op[top:top + 22])[1].mean()


def feet_mid(a):
    op = a[..., 3] > 0
    lum = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
    bot = np.nonzero(op.any(1))[0].max()
    m = op & (lum < 95)
    m[:bot - 5] = False
    return np.nonzero(m)[1].mean()


def bottom(a):
    return np.nonzero((a[..., 3] > 0).any(1))[0].max()


def mk(name, frames, mode, W, dur, loop, anchor=None, ref=None, extra=None, cx=None):
    A = {f: load(f) for f in frames}
    cx = W // 2 if cx is None else cx
    if VIEW in ("front", "back") and name == "collega_walk":  # walking toward the camera: the head stays centred
        sh = {f: round(cx - head_mid(A[f])) for f in frames}
    elif VIEW in ("front", "back"):  # front/back: the centre of the feet stays put (chair and body do not slide)
        sh = {f: round(cx - feet_mid(A[f])) for f in frames}
    elif mode == "torso":
        sh = {f: round(cx - torso(A[f])) for f in frames}
    else:
        r = ref or frames[-1]
        if anchor is None:
            anchor = foot(A[r], mode) + round(cx - torso(A[r]))
        sh = {f: int(anchor - foot(A[f], mode)) for f in frames}
    der = [{"name": f"k{i}", "from": f, "ops": [{"op": "shift", "dx": int(sh[f]), "dy": int(159 - bottom(A[f]))}]
            + (extra or {}).get(i, [])} for i, f in enumerate(frames)]
    short = name.replace("collega_", "").replace("_", "-") + SUF
    R = {"anim": name + {"right": "", "left": "_left", "front": "_front", "back": "_back"}[VIEW], "anim_json": "art/sprites/collega/animations.json",
         "frame_size": [W, 160], "prop_hand": "near", "max_colors": 66,
         "sources": {f: D + f"{PRE}-{f}.png" for f in frames}, "derived": der,
         "keys": [f"k{i}" for i in range(len(frames))], "inbetweens": "none", "durations_ms": dur, "loop": loop,
         **({} if loop else {"auto_tweens": True, "tween_ms": 60, **({"tween_turn": 0} if VIEW in ("front", "back") else {})}),
         "out": {"frames": f"art/sprites/collega/frames/{short}-{{}}.png", "strip": f"art/sprites/collega/{short}.png",
                 "preview": f"art/preview-collega-{short}.gif"},
         "notes": f"Collega, {VIEW} view, written by tools/collega_recipes.py. Frames placed by {mode}."}
    json.dump(R, open(f"art/anims/{name}{ {'right': '', 'left': '_left', 'front': '_front', 'back': '_back'}[VIEW] }.json", "w"), indent=2)
    return anchor


if VIEW == "back":
    # walk only so far: Gemini's 8-pose sheet (collega-back-walk-g4), duplicate r2-b dropped:
    # both feet down, right-of-image foot lifts (3), both down, left-of-image foot lifts (2)
    mk("collega_walk", ["bw-r1-a", "bw-r1-b", "bw-r1-c", "bw-r1-d", "bw-r2-a", "bw-r2-c", "bw-r2-d"], "torso", 192,
       [180, 170, 170, 170, 180, 165, 165], True)
    a = mk("collega_standup", ["up-1", "up-2", "up-3", "up-4"], "toe", 192, [190, 250, 210, 290], False)
    mk("collega_sleep", ["sleep-1", "sleep-2"], "toe", 192, [1100, 1300], True, anchor=a)
    # wind-up (mirrored: Gemini swapped the hands), raised, swing, thrust away from the camera
    # (impact 1120 ms), slam held as recovery
    # 9 Gemini poses: wind-up, lift 1/2, lift 2/2, raised, swing, thrust (impact 1120 ms), chair
    # down, slam, crouched rest beside the upright chair (from 1720 ms); no auto in-betweens
    mk("collega_attack", ["atk-1", "atk-lift1", "atk-lift2", "atk-2", "atk-swing", "atk-3", "atk-down", "atk-slam",
                          "atk-rest"], "heel", 256, [260, 60, 60, 680, 60, 400, 60, 140, 900], False, ref="atk-1")
    import json as _j
    _p = "art/anims/collega_attack_back.json"; _R = _j.load(open(_p)); _R.pop("auto_tweens", None)
    _j.dump(_R, open(_p, "w"), indent=2)
    mk("collega_hit", ["hit-1", "hit-2"], "torso", 192, [130, 260], False)
    mk("collega_death", ["die-1", "die-2"], "toe", 192, [320, 2200], False, ref="die-1")
    raise SystemExit
a = mk("collega_standup", ["up-1", "up-2", "up-3", "up-4"], "toe", 192, [190, 250, 210, 290], False)  # 940 ms, approved
mk("collega_sleep", ["sleep-1", "sleep-2"], "toe", 192, [1100, 1300], True, anchor=a)
walk = "collega_walk_right" if VIEW == "right" else "collega_walk"
if VIEW == "front":
    walk = "collega_walk"
    # Gemini drew only the left leg stepping (image right); the right leg's step is the same poses
    # with the legs mirrored (tools/frontlegs.py)
WALK = ([f"w{i}-{s}" for i in range(1, 5) for s in "ab"] if VIEW != "front" else
        # right-of-image leg steps (contact, down), left-of-image leg passes and lifts, lands
        # (feet together), right-of-image leg passes and lifts: 7 Gemini poses, 1200 ms
        # fw-s1-b dropped: it has the right-of-image foot forward where the left one must land.
        # Missing: left-of-image contact and down (prompt in enemy-collega-front-walk-left-leg.txt, W7)
        # all from the frontal seed's batch: right-of-image contact and down (walk-L3-alt), left leg
        # lifts (L1), left contact and down (L3), right leg lifts (R1)
        # fw-R3-b dropped: sheetcheck reads it as the LEFT leg's down pose (same as fw-L3-b)
        ["fw-R3-a", "fw-L1-a", "fw-L1-b", "fw-L3-a", "fw-L3-b", "fw-R1-a", "fw-R1-b"])
mk(walk, WALK, "torso", 192, [150] * 8 if VIEW != "front" else [300, 150, 150, 150, 150, 150, 150], True)
if VIEW == "front":
    # Gemini front sheets: wind-up, lift (chair upright overhead), raised (flipped back), swing,
    # chair thrust toward the viewer, recovery crouched beside the upright chair. Impact at 1120 ms and 2620 ms in all, like the side views.
    mk("collega_attack", ["atk-1", "atk-lift", "atk-2", "atk-swing", "atk-3", "atk-rest"], "heel", 256,
       [260, 120, 680, 60, 600, 900], False, ref="atk-1")
elif VIEW == "right":
    # the recovery pose Gemini drew has the chair behind him; use the slam pose instead, held,
    # then the same pose straightened a little (catching his breath over the chair)
    mk("collega_attack", ["atk-1", "atk-2", "atk-3", "atk-3"], "heel", 256, [320, 800, 600, 900], False,
       ref="atk-1", extra={3: [{"op": "bend", "angle": -5}]}, cx=104 if VIEW == "right" else None)
else:
    # same beats as the right view: impact at 1120 ms (in-betweens borrow time from the key
    # before them), recovery from 1720 ms, 2620 ms in all
    mk("collega_attack", ["atk-1", "atk-2", "atk-3", "atk-4"], "heel", 256, [320, 800, 600, 900], False, ref="atk-1")
hit = ["hit-1", "up-4"] if VIEW == "left" else ["hit-1", "hit-2"]  # left: Gemini drew the stagger from the front
mk("collega_hit", hit, "torso", 192, [130, 260], False)
mk("collega_death", ["die-1", "die-2"], "toe", 192, [320, 2200], False, ref="die-1")
