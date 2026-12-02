#!/usr/bin/env python3
"""Artist-mannequin renders from real motion capture (BVH, e.g. CMU mocap boxing 14_01).

Forward kinematics of the BVH skeleton, then a small z-buffer renderer: every bone is a chain of
shaded spheres (smooth wooden-mannequin limbs), head an egg with a nose, chest and pelvis blocks,
mitten hands, shoe feet. Camera: azimuth (0 = front, 180 = back, 90 = his right side) and pitch
(degrees looking down, game camera ~55, drawing guides ~20). Left side light, right side dark, so
the arms can never be confused.

  python tools/mocap.py sheet 14_01.bvh --start 0 --end 2000 --step 40 --out contact.png
  python tools/mocap.py frames 14_01.bvh --frames 120,140,160 --az 0 --pitch 20 --out row.png
"""
import argparse
import math

import numpy as np
from PIL import Image


def parse(path):
    lines = open(path).read().split("\n")
    joints, stack, order = {}, [], []
    i = 0
    while not lines[i].strip().startswith("MOTION"):
        t = lines[i].split()
        if t and t[0] in ("ROOT", "JOINT", "End"):
            name = t[1] if t[0] != "End" else stack[-1] + "_end"
            joints[name] = {"parent": stack[-1] if stack else None, "chan": [], "off": None}
            order.append(name); cur = name
        elif t and t[0] == "{":
            stack.append(cur)
        elif t and t[0] == "}":
            stack.pop()
        elif t and t[0] == "OFFSET":
            joints[cur]["off"] = np.array(list(map(float, t[1:4])))
        elif t and t[0] == "CHANNELS":
            joints[cur]["chan"] = t[2:]
        i += 1
    n = int(lines[i + 1].split()[1]); dt = float(lines[i + 2].split()[2])
    data = np.array([list(map(float, l.split())) for l in lines[i + 3:i + 3 + n] if l.strip()])
    return joints, order, data, dt


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {"X": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
            "Y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "Z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def fk(joints, order, row):
    pos, R, k = {}, {}, 0
    for name in order:
        j = joints[name]; vals = row[k:k + len(j["chan"])]; k += len(j["chan"])
        M = np.eye(3); p = j["off"].copy()
        for ch, v in zip(j["chan"], vals):
            if ch.endswith("position"):
                p["XYZ".index(ch[0])] += v
            else:
                M = M @ rot(ch[0], v)
        if j["parent"] is None:
            R[name] = M; pos[name] = p
        else:
            pr = j["parent"]; pos[name] = pos[pr] + R[pr] @ p; R[name] = R[pr] @ M
    return pos


LIGHT_L = (200, 170, 150)      # his left: light wood
DARK_R = (95, 75, 70)          # his right: dark wood
MID = (150, 130, 115)


# every body part its own colour (his left side light/warm, right side dark/cold)
PART = {"head": (175, 165, 150), "neck": (160, 140, 125), "torso": (170, 45, 50), "pelvis": (60, 60, 72),
        "Lshoulder": (240, 145, 70), "Rshoulder": (130, 70, 30),
        "Lupper": (220, 100, 115), "Rupper": (110, 40, 55),
        "Lfore": (225, 185, 150), "Rfore": (115, 85, 70),
        "Lhand": (250, 220, 120), "Rhand": (120, 100, 30),
        "Lthigh": (95, 120, 185), "Rthigh": (35, 45, 85),
        "Lshin": (140, 170, 220), "Rshin": (55, 70, 115),
        "Lfoot": (90, 190, 170), "Rfoot": (25, 85, 75)}


def part(name):
    """Colour of the bone that ends at joint `name` (CMU naming: the bone is named by its child)."""
    sd = "L" if name.startswith("L") else "R" if name.startswith("R") else ""
    base = name.replace("_end", "")
    for key, prt in (("HandIndex", "hand"), ("Thumb", "hand"), ("FingerBase", "hand"), ("ToeBase", "foot"),
                     ("ForeArm", "upper"), ("Hand", "fore"), ("Arm", "shoulder"), ("UpLeg", "pelvis"),
                     ("HipJoint", "pelvis"), ("Leg", "thigh"), ("Foot", "shin")):
        if key in base:
            if name.endswith("_end") and prt == "fore":
                return PART[sd + "hand"]
            return PART[prt] if prt == "pelvis" else PART[sd + prt]
    if "Head" in base:
        return PART["head"]
    if "Neck" in base:
        return PART["neck"]
    return PART["torso"]


def side(name):
    return LIGHT_L if name.startswith("L") else DARK_R if name.startswith("R") else MID


# bone radii (BVH units; CMU skeleton ~ 1.6 units per inch-ish scale, body height ~ 30)
RAD = {"UpLeg": 1.05, "Leg": .95, "Foot": .7, "ToeBase": .55, "Arm": .8, "ForeArm": .65, "Hand": .7,
       "Spine": 1.35, "Spine1": 1.55, "Neck": .7, "Neck1": .7, "Head": 1.5, "LowerBack": 1.25, "HipJoint": .9}


def radius(child):
    for k in sorted(RAD, key=len, reverse=True):
        if child.endswith(k):
            return RAD[k]
    return 0


THICK = 1.9      # CMU bones are thin: fatten them into an artist's mannequin


def facing(pos):
    """Azimuth (deg) of the character's facing in the ground plane, from the hips."""
    lr = pos["RightUpLeg"] - pos["LeftUpLeg"]
    f = np.cross(np.array([0, 1, 0]), lr)
    return math.degrees(math.atan2(f[0], f[2]))


def render(pos, joints, az, pitch, size=(112, 128), height_px=115, ground=None, center=None, extra=()):
    """extra: props as (p0, p1, radius, colour) world segments, z-buffered with the body."""
    W, H = size
    a, p = math.radians(az), math.radians(pitch)
    # world: y up, character faces +z in CMU. Camera at azimuth a around y, looking down by p.
    ca, sa = math.cos(a), math.sin(a)
    a = math.radians(az + facing(pos)); ca, sa = math.cos(a), math.sin(a)   # az relative to his facing

    def cam(v):
        x = ca * v[0] - sa * v[2]; z = sa * v[0] + ca * v[2]          # rotate about y
        y = v[1]
        y2 = math.cos(p) * y - math.sin(p) * z; z2 = math.sin(p) * y + math.cos(p) * z
        return np.array([x, y2, z2])             # screen x (viewer right), up, depth toward viewer
    P = {k: cam(v) for k, v in pos.items()}
    ys = [v[1] for v in P.values()]
    top, bot = max(ys) + 2.0, min(ys) - .8
    s = height_px / (top - bot) if ground is None else ground
    cx = np.mean([P["Hips"][0]]) if center is None else center
    img = np.zeros((H, W, 3)); zb = np.full((H, W), -1e9); alpha = np.zeros((H, W), bool)
    L = np.array([-.4, .6, .7]); L /= np.linalg.norm(L)
    yy, xx = np.mgrid[0:H, 0:W] + .5

    def sphere(c, r, col):
        sx = W / 2 + (c[0] - cx) * s; sy = H - 2 - (c[1] - bot) * s; rr = r * s
        x0, x1 = int(max(0, sx - rr - 1)), int(min(W, sx + rr + 2))
        y0, y1 = int(max(0, sy - rr - 1)), int(min(H, sy + rr + 2))
        if x0 >= x1 or y0 >= y1:
            return
        dx = (xx[y0:y1, x0:x1] - sx) / rr; dy = (yy[y0:y1, x0:x1] - sy) / rr
        d2 = dx * dx + dy * dy; m = d2 <= 1
        dz = np.sqrt(np.clip(1 - d2, 0, 1)); z = c[2] * s + dz * rr
        m &= z > zb[y0:y1, x0:x1]
        n = np.stack([dx, -dy, dz], -1); sh = np.clip(n @ L, 0, 1) * .65 + .35
        sub = img[y0:y1, x0:x1]; sub[m] = (np.array(col)[None] * sh[m][:, None])
        zb[y0:y1, x0:x1][m] = z[m]; alpha[y0:y1, x0:x1][m] = True

    for name, j in joints.items():
        par = j["parent"]
        if par is None or name.endswith("_end") and not par.endswith(("Head", "Hand", "ToeBase")):
            continue
        r = radius(name if not name.endswith("_end") else par) * THICK
        if r == 0:
            continue
        a3, b3 = P[par], P[name]
        col = part(name)
        n = max(2, int(np.linalg.norm(b3 - a3) / (r * .15)) + 1)
        for t in np.linspace(0, 1, n):
            sphere(a3 + (b3 - a3) * t, r, col)
    # solid trunk: a lattice of spheres between the shoulder line and the hip line (no gaps between
    # the spine, the shoulders and the hips, so the body never looks disjointed)
    sl, sr = P["LeftArm"], P["RightArm"]; hl, hr = P["LeftUpLeg"], P["RightUpLeg"]
    for v in np.linspace(0, 1, 14):
        a3 = sl + (hl - sl) * v; b3 = sr + (hr - sr) * v
        a3 = a3 + (b3 - a3) * .22; b3 = b3 + (a3 - b3) * .22      # a little inside the joints
        rr = (1.15 - .2 * math.sin(v * math.pi)) * THICK          # chest and seat wider than the waist
        for t in np.linspace(0, 1, 8):
            sphere(a3 + (b3 - a3) * t, rr, PART["torso"] if v < .62 else PART["pelvis"])
    # head egg and nose (facing), shoulders' cap
    hd, he = P["Head"], P.get("Head_end", P["Head"])
    hc = hd + (he - hd) * .6
    sphere(hc, 2.2 * THICK * .8, PART["head"])
    for sd in ("Left", "Right"):              # a fist at every wrist
        sphere(P[sd + "Hand"] + (P.get(sd + "Hand_end", P[sd + "Hand"]) - P[sd + "Hand"]) * .3, 1.0 * THICK * .75,
               PART[sd[0] + "hand"])
    fwd = cam(pos["Head"] + (pos["Head_end"] - pos["Head"]) * .6 + np.array([0, 0, 1.0]) * 0) - hc
    # nose: 2.2 units along the character's facing (from hips' left->right cross up)
    lr = pos["RightUpLeg"] - pos["LeftUpLeg"]; face = np.cross(np.array([0, 1, 0]), lr)
    face = face / (np.linalg.norm(face) + 1e-9)
    sphere(cam(pos["Head"] + (pos["Head_end"] - pos["Head"]) * .5 + face * 3.4), .9, PART["head"])
    for a3, b3, r, col in extra:
        a3, b3 = cam(np.asarray(a3, float)), cam(np.asarray(b3, float))
        n = max(2, int(np.linalg.norm(b3 - a3) / (r * .3)) + 1)
        for t in np.linspace(0, 1, n):
            sphere(a3 + (b3 - a3) * t, r, col)
    out = np.zeros((H, W, 4), np.uint8); out[..., :3] = np.clip(img, 0, 255); out[..., 3] = alpha * 255
    return out, s, cx


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("bvh")
    ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int)
    ap.add_argument("--step", type=int, default=30); ap.add_argument("--frames")
    ap.add_argument("--az", type=float, default=90); ap.add_argument("--pitch", type=float, default=20)
    ap.add_argument("--w", type=int, default=112); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    joints, order, data, dt = parse(a.bvh)
    ids = list(map(int, a.frames.split(","))) if a.frames else list(range(a.start, a.end or len(data), a.step))
    # one scale and one ground for the whole row: measured on the first frame standing
    _, s, _ = render(fk(joints, order, data[ids[0]]), joints, a.az, a.pitch, (a.w, 128))
    tiles = []
    for f in ids:
        pos = fk(joints, order, data[f])
        t, _, _ = render(pos, joints, a.az, a.pitch, (a.w, 128), ground=s)
        tiles.append(t)
    if a.cmd == "sheet":
        cols = 10; rows = math.ceil(len(tiles) / cols)
        sheet = np.zeros((rows * 128, cols * a.w, 4), np.uint8)
        for i, t in enumerate(tiles):
            sheet[(i // cols) * 128:(i // cols + 1) * 128, (i % cols) * a.w:(i % cols + 1) * a.w] = t
        Image.fromarray(sheet).save(a.out)
    else:
        Image.fromarray(np.concatenate(tiles, 1)).save(a.out)
    print(a.out, len(tiles), "frames of", len(data), "dt", dt)


if __name__ == "__main__":
    main()
