#!/usr/bin/env python3
"""Front and back views of the side-view key poses (art/anims/moveset-*.json), by projection.

The side pose (angles, forward-positive, 0 = hanging down; see rig.py render_pose) is rebuilt as a
3D skeleton: x = forward, y = down, z = sideways (character's LEFT = -z). The front view looks at
the character from in front (the viewer is at +x): screen x = -z (his left on the image right),
depth = +x. The back view: screen x = +z (his left on the image left), depth = -x. Limbs that reach
forward are foreshortened, hands closer to the viewer drawn bigger and later; a reaching hand
drifts towards the centre line (punches cross in front of the chest).
Colours: his LEFT side light (leg blue-grey, arm skin, shoulder orange, biceps pink), his RIGHT
side dark, weapon yellow with an orange head, shield cyan slab.

  python tools/pose3d.py art/anims/moveset-unarmed.json --view front --out front16.png [--w 112]
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import seg, ellipse, piece, outline_frames  # noqa: E402

L = {"torso": 24, "neck": 4, "thigh": 22, "shin": 22, "upper": 14, "fore": 15}
SH_Z, HIP_Z = 15, 9
COL = {"leg_l": (70, 80, 110), "shin_l": (52, 60, 88), "leg_r": (25, 25, 32), "shin_r": (50, 50, 64),
       "upper_l": (215, 95, 105), "fore_l": (190, 155, 140), "hand_l": (150, 115, 105),
       "upper_r": (110, 50, 55), "fore_r": (95, 78, 70), "hand_r": (70, 55, 50),
       "sh_l": (235, 140, 75), "sh_r": (110, 62, 34), "torso": (150, 30, 40), "hair": (95, 75, 60),
       "face": (150, 120, 110), "shoe": (30, 30, 36), "pelvis": (38, 40, 50), "belt": (18, 18, 22),
       "collar": (110, 20, 28), "brow": (70, 52, 42), "eye": (30, 22, 22), "nose": (125, 96, 88)}


def vec(a):                       # forward-positive angle -> (forward, down)
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def skeleton(P, drift=.75):
    """3D joints (x fwd, y down, z side) with the hip centre at the origin."""
    lean = P.get("lean", 0); tw = P.get("twist", 0)
    J = {}
    fx, fy = vec(180 + lean)       # up the spine, leaning forward
    sh = (fx * L["torso"], fy * L["torso"])
    J["neck"] = (sh[0] + vec(180 + lean)[0] * L["neck"], sh[1] + vec(180 + lean)[1] * L["neck"], 0)
    # twist: the right shoulder comes forward, the left goes back (px -> radians on a 15 px radius)
    tw_a = max(-1.2, min(1.2, tw / 8.0)) * P.get("_twk", 1)
    for side, s in (("l", -1), ("r", 1)):
        dz = s * SH_Z * math.cos(tw_a); dx = s * SH_Z * math.sin(tw_a)
        J["sh_" + side] = (sh[0] + dx, sh[1], dz)
        J["hip_" + side] = (0 - s * 2 * math.sin(tw_a), 0, s * HIP_Z)
    for side, key in (("l", "near"), ("r", "far")):
        th, kn, ft = (list(P.get(key + "_leg", [8, 6])) + [0, 0, 0])[:3]
        h = J["hip_" + side]
        a1 = vec(th); kne = (h[0] + a1[0] * L["thigh"], h[1] + a1[1] * L["thigh"], h[2])
        a2 = vec(th - kn); ank = (kne[0] + a2[0] * L["shin"], kne[1] + a2[1] * L["shin"], h[2] * .8)
        J["knee_" + side], J["ank_" + side] = kne, ank
        up, fo = P.get(key + "_arm", [5, 10])
        s0 = J["sh_" + side]
        a1 = vec(up); elb = (s0[0] + a1[0] * L["upper"], s0[1] + a1[1] * L["upper"], s0[2] * 1.05)
        a2 = vec(fo)
        reach = max(0.0, a2[0])       # forearm pointing forward: the hand drifts to the centre line
        hz = s0[2] * (1 - drift * reach)
        hnd = (elb[0] + a2[0] * L["fore"], elb[1] + a2[1] * L["fore"], hz)
        J["elb_" + side], J["hand_" + side] = elb, hnd
    return J


def render(P, view, size=(112, 128)):
    W, H = size
    back = view == "back"
    # from behind, a reaching arm is drawn beside the head (it would hide behind it otherwise)
    J = skeleton(dict(P, _twk=.35), drift=-.8 if back else .35)   # chest kept square to the camera
    sgn = 1 if back else -1                       # screen x = sgn * z
    dep = (lambda p: -p[0]) if back else (lambda p: p[0])

    K = .45      # camera looking down (~55 deg): nearer points lower on screen, farther ones higher

    KA = .85     # arms: a fist thrown at the viewer drops well below the chest (readable from the top camera)

    def scr(p, k=K):
        return (W / 2 + sgn * p[2] + P.get("dx", 0) * .2, p[1] + k * dep(p))
    # vertical placement: lowest ankle on the ground (+ air)
    low = max(J["ank_l"][1] + K * dep(J["ank_l"]), J["ank_r"][1] + K * dep(J["ank_r"])) + 5
    oy = H - 1 - low - P.get("air", 0)
    S = lambda p: (scr(p)[0], scr(p)[1] + oy)     # noqa: E731
    SA = lambda p: (scr(p, KA if not back else K)[0], scr(p, KA if not back else K)[1] + oy)  # noqa: E731
    items = []                                    # (depth, draw)

    def add(d, f):
        items.append((d, f))
    for sd in "lr":
        hip, kne, ank = J["hip_" + sd], J["knee_" + sd], J["ank_" + sd]
        add((dep(hip) + dep(kne)) / 2 + .1, lambda c, a=S(hip), b=S(kne), k="leg_" + sd: seg(c, a, b, 6, COL[k]))
        add((dep(kne) + dep(ank)) / 2 + .1, lambda c, a=S(kne), b=S(ank), k="shin_" + sd: seg(c, a, b, 5, COL[k]))
        add(dep(ank) + .2, lambda c, a=S(ank): ellipse(c, (a[0], a[1] + 3), 5.5, 3.5, COL["shoe"]))
    # torso: quad between shoulders and hips
    shl, shr, hl, hr = S(J["sh_l"]), S(J["sh_r"]), S(J["hip_l"]), S(J["hip_r"])

    def quad(c, tl, tr, bl, br, col):      # filled trapezoid, rows interpolated between top and bottom
        y0, y1 = int(min(tl[1], tr[1])), int(max(bl[1], br[1]))
        for y in range(max(0, y0), min(c.shape[0], y1 + 1)):
            t = 0 if y1 == y0 else (y - y0) / (y1 - y0)
            xl = tl[0] + (bl[0] - tl[0]) * t; xr = tr[0] + (br[0] - tr[0]) * t
            c[y, max(0, int(round(xl))):int(round(xr)) + 1] = (*col, 255)

    def torso(c):          # a human chest: shoulders wide, waist narrower, trousers' waistband and seat
        cx = (shl[0] + shr[0]) / 2; hx = (hl[0] + hr[0]) / 2
        sw = max(30, abs(shl[0] - shr[0]) + 6) / 2
        top = min(shl[1], shr[1]) - 3; waist = max(hl[1], hr[1]) - 1
        quad(c, (cx - sw, top), (cx + sw, top), (hx - 11, waist), (hx + 11, waist), COL["torso"])
        quad(c, (hx - 11, waist), (hx + 11, waist), (hx - 12, waist + 7), (hx + 12, waist + 7), COL["pelvis"])
        c[int(waist):int(waist) + 2, int(hx - 11):int(hx + 12)] = (*COL["belt"], 255)
        if not back:                      # polo collar: a V that shows the chest faces the viewer
            for i in range(6):
                c[int(top) + i, int(neck[0] - 4 + i * .6):int(neck[0] + 5 - i * .6)] = (*COL["collar"], 255)
        else:
            c[int(top):int(top) + 2, int(neck[0] - 5):int(neck[0] + 6)] = (*COL["collar"], 255)
    neck = S(J["neck"])
    add(0, torso)
    hc = (neck[0], neck[1] - 15)
    add(.2, lambda c, a=S(J["neck"]): seg(c, (a[0], a[1] - 6), (a[0], a[1] + 4), 4, COL["face"]))

    def head(c):           # oval skull, ears, hair; from the front a face (eyes, brows, nose, mouth)
        ellipse(c, (hc[0] - 12, hc[1] + 2), 3, 4.5, COL["face"]); ellipse(c, (hc[0] + 12, hc[1] + 2), 3, 4.5, COL["face"])
        ellipse(c, hc, 12.5, 15.5, COL["face"])
        if back:
            ellipse(c, (hc[0], hc[1] - 1), 13.5, 15, COL["hair"])
            return
        H_, W_ = c.shape[:2]
        yy = np.mgrid[0:H_, 0:W_][0] + .5
        ellipse(c, (hc[0], hc[1] - 4), 14, 12, COL["hair"], mask=yy < hc[1] - 4)   # fringe
        x, y = int(hc[0]), int(hc[1])
        for ex in (x - 6, x + 3):
            c[y - 2:y - 1, ex:ex + 4] = (*COL["brow"], 255)          # brows
            c[y:y + 2, ex + 1:ex + 3] = (*COL["eye"], 255)           # eyes
        c[y + 2:y + 6, x - 1:x + 1] = (*COL["nose"], 255)            # nose
        c[y + 8:y + 9, x - 3:x + 3] = (*COL["eye"], 255)             # mouth
    add(dep(J["neck"]) + .5, head)
    for sd in "lr":
        s0, e, h = J["sh_" + sd], J["elb_" + sd], J["hand_" + sd]
        add(dep(s0) + .3, lambda c, a=S(s0), k="sh_" + sd: ellipse(c, a, 5, 5.5, COL[k]))
        fwd = 0 if back else 2 * max(0, dep(h))      # a punch at the viewer is drawn over the torso
        add((dep(s0) + dep(e)) / 2 + .4 + fwd, lambda c, a=S(s0), b=SA(e), k="upper_" + sd: seg(c, a, b, 4.5, COL[k]))
        add((dep(e) + dep(h)) / 2 + .4 + fwd, lambda c, a=SA(e), b=SA(h), k="fore_" + sd: seg(c, a, b, 4, COL[k]))
        r = 4 + (.16 if not back else .08) * max(0, dep(h))
        ins = 1 if (sd == "l") != back else -1          # thumb on the inner side, towards the body centre
        add(dep(h) + .5 + fwd, lambda c, a=SA(h), r=r, k="hand_" + sd, i=ins: (
            ellipse(c, a, r * 1.1, r * .9, COL[k]),
            ellipse(c, (a[0] + sgn * i * r * .8, a[1] + r * .2), r * .45, r * .55, COL["fore_" + k[-1]]),
            c.__setitem__((slice(int(a[1] - r * .2), int(a[1] - r * .2) + 1), slice(int(a[0] - r * .7), int(a[0] + r * .7))),
                          (*[max(0, v - 35) for v in COL[k]], 255))))
    pr = P.get("prop")
    if pr:
        hand = J["hand_l"] if pr["hand"] in ("near", "both") else J["hand_r"]
        a = vec(pr.get("angle", P["near_arm" if pr["hand"] != "far" else "far_arm"][1]))
        back_ = pr.get("back", 0); ln = pr["len"]
        p0 = (hand[0] - a[0] * back_, hand[1] - a[1] * back_, hand[2])
        p1 = (hand[0] + a[0] * ln, hand[1] + a[1] * ln, hand[2])
        colr = tuple(pr.get("color", (225, 200, 40)))
        if pr.get("color"):           # shield: a slab facing its own direction
            face = abs(a[0]) < .5     # upright: its face looks at the front view
            wd = 20 if (face and not back) or (face and back) else 6
            ctr = S(hand)

            def slab(c, ctr=ctr, wd=wd, hh=ln * 2 * max(.35, abs(a[1]))):
                c[int(ctr[1] - hh / 2):int(ctr[1] + hh / 2), int(ctr[0] - wd / 2):int(ctr[0] + wd / 2)] = (*colr, 255)
            add(dep(hand) + (1.5 if not back else -1.5), lambda c, f=slab: piece(c, f))
        else:
            add((dep(p0) + dep(p1)) / 2 + .6, lambda c, A=S(p0), B=S(p1): seg(c, A, B, pr.get("w", 2), colr))
            if pr.get("head"):
                add(dep(p1) + .7, lambda c, B=S(p1), r=pr["head"]: ellipse(c, B, r, r, (200, 120, 30)))
    c = np.zeros((H, W, 4), np.uint8)
    for _, f in sorted(items, key=lambda t: t[0]):
        f(c)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--view", choices=["front", "back"], required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--w", type=int)
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    w = a.w or spec.get("size", [112, 128])[0]
    frames = outline_frames([render(P, a.view, (w, 128)) for P in spec["poses"]])
    Image.fromarray(np.concatenate(frames, 1)).save(a.out); print(a.out, len(frames), "poses")


if __name__ == "__main__":
    main()
