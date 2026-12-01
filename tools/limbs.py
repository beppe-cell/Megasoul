#!/usr/bin/env python3
"""Find every limb of a side-view player frame, and order walk frames by what the legs do.

  python tools/limbs.py show  <strip.png> --fw 96 [--out debug.png]
  python tools/limbs.py order <strip.png> --fw 96
  python tools/limbs.py swap  <strip.png> --fw 96 [--out step-b.png]   # same poses, legs swapped

Parts (by colour, the frames are palette-snapped):
  torso      MEGA-red shirt and sleeves
  head       everything above the collar (hair, face, ears)
  near arm   skin below the chin, the lighter tones (in front of the torso)
  far arm    skin below the chin, the darker tones (behind the torso)
  near leg   trousers of the bluish family (blue minus red >= 7)
  far leg    trousers of the purplish/darker family (blue minus red < 7)
  shoes      near-black pixels at the bottom of each leg, given to the leg they touch
Rule that makes it work: the leg (and arm) in the BACKGROUND is drawn darker. Sheets that do not
follow it give unreliable results: ask Gemini for "the far leg clearly darker" first.

`show` paints the parts (near leg red, far leg cyan, near arm yellow, far arm green, head white)
so the split can be checked at a glance. `order` prints for every frame: which leg is in front,
how far apart the feet are, how high each foot is, the head height, the Williams phase
(CONTACT / DOWN / PASSING / UP) and the step (which leg carries the weight), then the frames
sorted into a cycle: near-leg step (contact, down, passing, up), far-leg step (same).
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw

OUTLINE = (11, 13, 18)


def biggest(m):
    """Keep the largest connected piece (stray specks of the other family are dropped)."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from spriteclean import components
    lab, sz = components(m)
    if len(sz) < 2:
        return m
    k = int(np.argmax(sz[1:])) + 1
    return lab == k


def parts(a):
    op = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    shirt = op & (r > 70) & (r - g > 40)
    sy = np.nonzero(shirt.any(1))[0]
    top, waist = sy.min(), sy.max()
    head = op.copy(); head[top + 2:] = False
    skin = op & (lum > 45) & (r > b + 3) & (r - g < 70) & ~shirt
    skin[:top + 4] = False
    arms_near = skin & (lum > 95)
    arms_far = skin & (lum <= 95)
    low = op.copy(); low[:waist - 2] = False
    outline = (r == OUTLINE[0]) & (g == OUTLINE[1]) & (b == OUTLINE[2])
    cloth = low & ~outline & ~skin & ~shirt & ((lum < 50) | (((b - r) >= 10) & (lum < 120)))   # marker grey-blue too
    shoe = cloth & (lum < 14)
    trous = cloth & ~shoe
    near = trous & ((b - r) >= 7)
    far = trous & ((b - r) < 7)
    # majority clean-up: a pixel takes the family most common in its 5x5 neighbourhood
    def box(m):
        p = np.pad(m.astype(int), 2)
        return sum(p[dy:dy + m.shape[0], dx:dx + m.shape[1]] for dy in range(5) for dx in range(5))
    bn, bf = box(near), box(far)
    near, far = trous & (bn >= bf), trous & (bn < bf)
    # shoes go to the leg whose trousers are closest above them
    ys, xs = np.nonzero(shoe)
    for y, x in zip(ys, xs):
        y0 = max(0, y - 8)
        dn = near[y0:y + 1, max(0, x - 3):x + 4].sum(); df = far[y0:y + 1, max(0, x - 3):x + 4].sum()
        (near if dn >= df else far)[y, x] = True
    near, far = biggest(near), biggest(far)
    return {"head": head, "torso": shirt, "arm_near": arms_near, "arm_far": arms_far,
            "leg_near": near, "leg_far": far, "waist": waist, "top": top, "op": op}


def leg_info(m):
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    bot = ys.max()
    foot = xs[ys >= bot - 3]
    return {"x": float(foot.mean()), "y": int(bot), "front": float(xs.max())}


def features(a):
    P = parts(a)
    ground = np.nonzero(P["op"].any(1))[0].max()
    n, f = leg_info(P["leg_near"]), leg_info(P["leg_far"])
    head_top = np.nonzero(P["op"].any(1))[0].min()
    out = {"head": int(head_top), "ground": int(ground)}
    if n and f:
        out.update(near_x=n["x"], far_x=f["x"], near_lift=ground - n["y"], far_lift=ground - f["y"],
                   stride=abs(n["x"] - f["x"]), front="near" if n["x"] > f["x"] else "far")
    return out


def phase(ft, head_low):
    """Williams phase from the feet and the head (head_low = the lowest head of the sheet)."""
    if "stride" not in ft:
        return "?", "?"
    lifted = max(ft["near_lift"], ft["far_lift"])
    support = "near" if ft["near_lift"] < ft["far_lift"] else "far"
    if lifted <= 2:                                # both feet down
        ph = "DOWN" if ft["head"] >= head_low - 2 else "CONTACT"
        support = ft["front"]                      # the front leg takes the weight
    elif ft["stride"] < 24:
        ph = "PASSING"
    else:
        swing = "near" if support == "far" else "far"
        ph = "UP" if ft["front"] == swing else "DOWN"
    return ph, support


def swap_legs(a):
    """The other step: same pose, the near and far leg colours swapped (shoes kept)."""
    P = parts(a); out = a.copy()
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = r * .3 + g * .59 + b * .11
    NEAR = [(37, 38, 45), (32, 34, 43), (31, 35, 44), (28, 29, 36)]
    FAR = [(27, 25, 30), (26, 24, 29), (24, 22, 28), (21, 19, 26)]
    for m, dst in ((P["leg_near"], FAR), (P["leg_far"], NEAR)):
        m = m & (lum >= 14)
        L = lum[m]
        ranks = np.where(L > 33, 0, np.where(L > 29, 1, np.where(L > 25, 2, 3)))
        out[m, :3] = np.array(dst)[ranks]
    return out


def split(path, fw):
    s = np.array(Image.open(path).convert("RGBA"))
    return [s[:, fw * i:fw * (i + 1)] for i in range(s.shape[1] // fw)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["show", "order", "swap"]); ap.add_argument("strip"); ap.add_argument("--fw", type=int, required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    frames = split(a.strip, a.fw)
    if a.cmd == "swap":       # write the other step: every frame with its legs swapped
        out = a.out or a.strip.replace(".png", "-swapped.png")
        Image.fromarray(np.concatenate([swap_legs(f) for f in frames], 1)).save(out); print(out); return
    if a.cmd == "show":
        COL = {"leg_near": (230, 60, 60), "leg_far": (40, 200, 230), "arm_near": (240, 220, 60),
               "arm_far": (70, 200, 90), "head": (235, 235, 235)}
        outs = []
        for f in frames:
            P = parts(f); v = f.copy()
            for k, c in COL.items():
                v[P[k], :3] = c
            outs.append(v)
        im = Image.new("RGBA", (a.fw * len(frames), 128), (255, 0, 255, 255))
        im.alpha_composite(Image.fromarray(np.concatenate(outs, 1)))
        d = ImageDraw.Draw(im)
        for i in range(len(frames)):
            d.text((a.fw * i + 2, 2), str(i + 1), fill=(255, 255, 255))
        out = a.out or a.strip.replace(".png", "-limbs.png")
        im.resize((im.width * 2, 256), Image.NEAREST).save(out)
        print(out)
        return
    F = [features(f) for f in frames]
    head_ref = max(x["head"] for x in F)
    rows = []
    print(f"{'#':>3} {'front':5} {'stride':>6} {'lift N/F':>9} {'head':>5}  phase    weight on")
    for i, ft in enumerate(F):
        ph, sup = phase(ft, head_ref)
        rows.append((i + 1, ph, sup))
        if "stride" in ft:
            print(f"{i + 1:>3} {ft['front']:5} {ft['stride']:6.0f} {ft['near_lift']:>4}/{ft['far_lift']:<4} {ft['head']:>5}  {ph:8} {sup}")
        else:
            print(f"{i + 1:>3} legs not found")
    order = []
    for sup in ("near", "far"):
        for ph in ("CONTACT", "DOWN", "PASSING", "UP"):
            hit = [n for n, p, s in rows if p == ph and s == sup]
            order.append(f"{hit[0]}" if hit else f"MISSING {ph}/{sup}")
    print("cycle (near-leg step, then far-leg step):", " -> ".join(order))


if __name__ == "__main__":
    main()
