#!/usr/bin/env python3
"""Check imported pose frames BEFORE building an animation, and suggest the walk order.

  python tools/sheetcheck.py collega front frames/src/cf-fw-*.png
  python tools/sheetcheck.py player right frames/src/runside-*.png

Back view: measure the head as the widest non-prop row 8-16 px below the top of the body
(Collega 28-30 px); never the shoulders: a raised arm inflates them. Gemini sheets drawn with
the reference attached are usually already at scale: import with --grid auto first.
Per frame it reports:
- head size vs art/chars/<char>.json head_px (scale: re-import with --grid if off > 2 px);
- prop side: the light prop (chair) must be on the side of the character's right hand in the
  image (front: image left; back: image right) - catches Gemini's swapped hands;
- feet (front/back): which image-side foot is in front (lower), which is lifted;
  feet (side): which foot is ahead, which lifted;
- phase guess: CONTACT / DOWN / PASSING / UP and the leg, from the feet;
- duplicates: frames that are nearly the same picture.
Then a suggested cycle order (contact, down, passing, up for each leg) and the poses missing.
"""
import json
import sys
from itertools import combinations

import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from headsize import head  # noqa: E402

RIGHT_HAND_SIDE = {"front": "L", "back": "R", "right": None, "left": None}


def feet(a, view):
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    light = op & (lum > 120)
    near = light.copy()
    for _ in range(2):
        n = near.copy(); n[1:] |= near[:-1]; n[:-1] |= near[1:]; n[:, 1:] |= near[:, :-1]; n[:, :-1] |= near[:, 1:]
        near = n
    dark = op & ~near
    ys = np.nonzero(op.any(1))[0]
    ground = ys.max()
    rows = slice(int(ground - 45), int(ground - 35))           # thighs, under the hip
    xs = np.nonzero(dark[rows].any(0))[0]
    if not len(xs):
        return None
    runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    run = max(runs, key=len)
    cx = (run.min() + run.max()) / 2
    out = {}
    for side, sl in (("L", slice(int(run.min()) - 8, int(cx))), ("R", slice(int(cx), int(run.max()) + 9))):
        m = dark[int(ground - 30):, sl]
        yy, xx = np.nonzero(m)
        if not len(yy):
            continue
        out[side] = dict(bottom=int(ground - 30 + yy.max()), x=float(sl.start + xx.mean()))
    out["ground"] = int(ground)
    out["prop_x"] = float(np.nonzero(light)[1].mean()) if light.sum() > 30 else None
    out["cx"] = cx
    return out


def phase(f, view):
    """Feet as numbers: offset of each foot above the ground line. Lifted = 8+ px off the ground.
    Front: the foot ahead is LOWER in the image; back: HIGHER; side: farther along x."""
    if not f or "L" not in f or "R" not in f:
        return "?", "?", ""
    g = f["ground"]
    off = {s: g - f[s]["bottom"] for s in "LR"}
    info = f"feet above ground L{off['L']} R{off['R']}"
    lifted = [s for s in "LR" if off[s] >= 8]
    if lifted:
        s = max(lifted, key=lambda s: off[s])
        return ("UP" if off[s] >= 14 else "PASSING"), s, info
    if view in ("front", "back"):
        d = off["R"] - off["L"]
        ahead = "L" if d > 0 else "R"                    # front: the lower foot (smaller offset) is ahead
        if view == "back":
            ahead = "R" if ahead == "L" else "L"
        return ("CONTACT" if abs(d) >= 4 else "DOWN"), ahead, info
    return "CONTACT", "?", info


def main():
    char, view, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    c = json.load(open(f"art/chars/{char}.json", encoding="utf-8"))
    A = {p: np.array(Image.open(p).convert("RGBA")) for p in files}
    rows = []
    print(f"{'frame':38s} head  scale  prop  phase")
    for p, a in A.items():
        hw, _ = head(a)
        hp = c["head_px"][view] if isinstance(c["head_px"], dict) else c["head_px"]
        f = feet(a, view)
        warn = []
        if abs(hw - hp) > 3:
            warn.append(f"SCALE: re-import with --grid x{hw / hp:.2f}")
        prop = "-"
        want = RIGHT_HAND_SIDE[view]
        if f and f["prop_x"] is not None and want and c.get("prop_light"):
            prop = "L" if f["prop_x"] < f["cx"] else "R"
            if prop != want:
                warn.append("PROP IN WRONG HAND: mirror the sheet")
        ph, legside, info = phase(f, view)
        rows.append((p, ph, legside))
        print(f"{p.rsplit('/', 1)[-1]:38s} {hw:4d}  {'ok' if abs(hw - hp) <= 3 else 'BAD':5s}  {prop:4s}  "
              f"{ph:8s} {legside}  {info}  {'  '.join(warn)}")
    masks = {p: a[..., 3] > 0 for p, a in A.items()}
    for p, q in combinations(A, 2):
        if masks[p].shape == masks[q].shape and (masks[p] != masks[q]).sum() < 250:
            print(f"DUPLICATE: {p.rsplit('/', 1)[-1]} ~ {q.rsplit('/', 1)[-1]}")
    order = []
    for legside in ("R", "L"):
        other = "L" if legside == "R" else "R"
        for ph, s in (("CONTACT", legside), ("DOWN", legside), ("PASSING", other), ("UP", other)):
            hit = [p for p, x, y in rows if x == ph and y == s]
            order.append(hit[0].rsplit("/", 1)[-1] if hit else f"MISSING {ph} ({'image ' if view in ('front', 'back') else ''}{s})")
    print("suggested cycle:", " -> ".join(order))


if __name__ == "__main__":
    main()
