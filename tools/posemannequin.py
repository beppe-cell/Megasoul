#!/usr/bin/env python3
"""The mocap artist mannequin (tools/mocap.py) on our own key poses (art/anims/moveset-*.json).

The side pose angles become a 3D skeleton (pose3d.skeleton), renamed and scaled to the CMU
skeleton, and rendered by mocap.render: same shaded wooden mannequin, his left side light, right
side dark, nose showing the facing. Views: side (faces right, his left side near, like the game's
side sprites), front, back; pitch 25 by default.

  python tools/posemannequin.py art/anims/moveset-unarmed.json --view front --out f16.png
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pose3d import skeleton  # noqa: E402
import mocap  # noqa: E402

K = 7.5 / 22          # pose3d px -> CMU units (thigh)
TREE = [("Hips", None), ("LHipJoint", "Hips"), ("LeftUpLeg", "LHipJoint"), ("LeftLeg", "LeftUpLeg"),
        ("LeftFoot", "LeftLeg"), ("LeftToeBase", "LeftFoot"), ("LeftToeBase_end", "LeftToeBase"),
        ("RHipJoint", "Hips"), ("RightUpLeg", "RHipJoint"), ("RightLeg", "RightUpLeg"),
        ("RightFoot", "RightLeg"), ("RightToeBase", "RightFoot"), ("RightToeBase_end", "RightToeBase"),
        ("LowerBack", "Hips"), ("Spine", "LowerBack"), ("Spine1", "Spine"), ("Neck", "Spine1"),
        ("Neck1", "Neck"), ("Head", "Neck1"), ("Head_end", "Head"),
        ("LeftShoulder", "Spine1"), ("LeftArm", "LeftShoulder"), ("LeftForeArm", "LeftArm"),
        ("LeftHand", "LeftForeArm"), ("LeftHand_end", "LeftHand"),
        ("RightShoulder", "Spine1"), ("RightArm", "RightShoulder"), ("RightForeArm", "RightArm"),
        ("RightHand", "RightForeArm"), ("RightHand_end", "RightHand")]
JOINTS = {n: {"parent": p} for n, p in TREE}


def to_world(v):
    """pose3d (x fwd, y down, z side, his left -z) -> mocap world (y up, facing +z, his left +x)."""
    return np.array([-v[2], -v[1], v[0]]) * K


def pose_points(P, back=False):
    J = {k: to_world(v) for k, v in skeleton(dict(P, _twk=.35), drift=0).items()}   # chest kept square
    for sd in "lr":            # CMU shoulders are narrower: slide each arm chain in towards the spine
        c = (J["sh_l"] + J["sh_r"]) / 2; d = (J["sh_" + sd] - c) * (1 - 3.6 / (15 * K))
        for j in ("sh_", "elb_", "hand_"):
            J[j + sd] = J[j + sd] - d
    for sd, sg in (("l", 1), ("r", -1)):   # a real arm: a raised elbow points a little outward
        raise_ = max(0.0, (J["sh_" + sd][1] - J["elb_" + sd][1]) * -1 / (14 * K) + .5)
        out = np.array([sg * 1.3 * min(1.0, raise_), 0, 0])
        J["elb_" + sd] = J["elb_" + sd] + out; J["hand_" + sd] = J["hand_" + sd] + out * .5
    if P.get("cross"):     # slashes sweep across the body: hand (and half the elbow) moves sideways
        pr0 = P.get("prop", {})
        sides = "lr" if pr0.get("two_hands") else ("r" if pr0.get("hand", "far") == "far" else "l")
        off = np.array([P["cross"] * K, 0, 0])        # + = towards his left
        for sd in sides:
            J["hand_" + sd] = J["hand_" + sd] + off
            if not back:        # from behind the elbow stays on its own side, the hand crosses hidden in front
                J["elb_" + sd] = J["elb_" + sd] + off * .5
            elif not pr0.get("two_hands"):   # ...and a low crossing hand stays above the hips, hidden
                hip_y = (J["hip_l"][1] + J["hip_r"][1]) / 2
                h = J["hand_" + sd]
                if h[2] > 0 and abs(h[0]) < 6.5:
                    J["hand_" + sd] = np.array([h[0], max(h[1], hip_y + 3.5), h[2]])
    if back and not P.get("prop", {}).get("color"):   # (not for the shield: it would leave the cell)
        # from behind, reach into the picture reads as going UP beside the head (top camera)
        for sd in "lr":           # only a stretched (punching) arm; a guard stays at the chin
            ext = np.linalg.norm(J["hand_" + sd] - J["sh_" + sd]) / ((14 + 15) * K)
            w = min(1.0, max(0.0, (ext - .75) / .2))
            for j, k in (("elb_", .2), ("hand_", .3)):
                fwd_d = max(0.0, J[j + sd][2] - J["sh_" + sd][2])
                J[j + sd] = J[j + sd] + np.array([0, k * w * fwd_d, 0])
    hip = (J["hip_l"] + J["hip_r"]) / 2; sh = (J["sh_l"] + J["sh_r"]) / 2
    up = (J["neck"] - sh); up = up / (np.linalg.norm(up) + 1e-9)
    fwd = np.array([0, 0, 1.0])
    pos = {"Hips": hip, "LHipJoint": hip, "RHipJoint": hip, "LowerBack": hip,
           "Spine": hip + (sh - hip) * .3, "Spine1": hip + (sh - hip) * .62, "Neck": sh,
           "Neck1": J["neck"], "Head": J["neck"] + up * 1.0, "Head_end": J["neck"] + up * 2.7}
    for s, n in (("l", "Left"), ("r", "Right")):
        pos[n + "UpLeg"] = J["hip_" + s]; pos[n + "Leg"] = J["knee_" + s]; pos[n + "Foot"] = J["ank_" + s]
        pos[n + "ToeBase"] = J["ank_" + s] + fwd * 2.2 + np.array([0, -.8, 0])
        pos[n + "ToeBase_end"] = pos[n + "ToeBase"] + fwd * 1.1
        pos[n + "Shoulder"] = pos["Spine1"]; pos[n + "Arm"] = J["sh_" + s]
        pos[n + "ForeArm"] = J["elb_" + s]; pos[n + "Hand"] = J["hand_" + s]
        d = J["hand_" + s] - J["elb_" + s]
        pos[n + "Hand_end"] = J["hand_" + s] + d / (np.linalg.norm(d) + 1e-9) * 1.0
    pr = P.get("prop", {})
    if pr.get("two_hands") and not pr.get("color"):   # both hands on the handle, the right just above the left
        dd = prop_dir(P)
        pos["RightHand"] = pos["LeftHand"] + dd * 1.8
        pos["RightForeArm"] = (pos["RightArm"] + pos["RightHand"]) / 2 + np.array([-1.3, -1.0, 0])
        pos["RightHand_end"] = pos["RightHand"] + dd * 1.0
    return pos


PROP_HANDLE = (255, 220, 0)       # cutter: bright yellow handle, cyan-white blade (guide colours)
PROP_BLADE = (120, 255, 255)


def prop_dir(P):
    """Unit world direction of the held weapon (side-pose angle plus yaw about the vertical)."""
    pr = P["prop"]
    ang = pr.get("angle", P["near_arm" if pr["hand"] != "far" else "far_arm"][1])
    a = np.radians(ang)
    d = to_world((np.sin(a), np.cos(a), 0)) / K
    yw = np.radians(pr.get("yaw", 0))
    return np.array([d[0] * np.cos(yw) + d[2] * np.sin(yw), d[1], -d[0] * np.sin(yw) + d[2] * np.cos(yw)])


def prop_segments(P, pos, back=False):
    """The weapon in the hand as world segments (side-pose angle, forward-positive, 0 = down).
    From behind, a hand held in front of the body is hidden, and so is its weapon: no blade tip may
    peek out (Gemini reads it as a hand behind the back)."""
    pr = P.get("prop")
    if not pr:
        return []
    hand = pos["LeftHand" if pr["hand"] in ("near", "both") else "RightHand"]
    if pr.get("color"):        # shield: a flat slab, long side along the forearm, face across his body
        d = prop_dir(P)
        side = np.array([1.0, 0, 0]) - d * d[0]; side /= np.linalg.norm(side) + 1e-9
        nrm = np.cross(d, side); nrm = nrm if nrm[2] >= 0 else -nrm      # face points at the enemy
        hand = hand + nrm * 2.4                                         # the fist grips its back
        col = tuple(pr["color"]); segs = []
        half_l, half_w = 15 * K, 11 * K
        for v in np.linspace(-half_w, half_w, 7):
            c = hand + side * v
            segs.append((c - d * half_l, c + d * half_l, 2.0 * K, col))
        return segs
    if back and not pr.get("two_hands") and hand[2] > pos["Spine1"][2] and abs(hand[0] - pos["Spine1"][0]) < 4.5 \
            and hand[1] < pos["Neck1"][1]:
        return []
    ang = pr.get("angle", P["near_arm" if pr["hand"] != "far" else "far_arm"][1])
    a = np.radians(ang)
    d = to_world((np.sin(a), np.cos(a), 0)) / K           # unit direction in world
    yw = np.radians(pr.get("yaw", 0))                     # turn about the vertical: + towards his left
    d = np.array([d[0] * np.cos(yw) + d[2] * np.sin(yw), d[1], -d[0] * np.sin(yw) + d[2] * np.cos(yw)])
    if pr.get("head"):          # heavy weapon: red steel tube, black grip, dark hinge block at the end
        back, ln = pr.get("back", 0) * K, pr["len"] * K
        tip = hand + d * ln
        return [(hand - d * back, hand + d * 2 * K, .8, (20, 20, 20)), (hand, tip, .6, (220, 30, 30)),
                (tip, tip + d * 1.5, pr["head"] * K * .7, (70, 70, 90))]
    back, ln = pr.get("back", 0) * K, pr["len"] * K
    mid = hand + d * min(ln, 5 * K)
    return [(hand - d * back, mid, .9, PROP_HANDLE), (mid, hand + d * ln, .6, PROP_BLADE)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("spec")
    ap.add_argument("--view", choices=["side", "front", "back"], required=True)
    ap.add_argument("--pitch", type=float, default=25); ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int); ap.add_argument("--poses", help="comma list of pose indices")
    a = ap.parse_args()
    spec = json.load(open(a.spec)); w = a.w or spec.get("size", [112, 128])[0]
    poses = spec["poses"] if not a.poses else [spec["poses"][int(i)] for i in a.poses.split(",")]
    az = {"side": 90, "front": 0, "back": 180}[a.view]
    stand = pose_points({"near_leg": [0, 0], "far_leg": [0, 0], "near_arm": [5, 5], "far_arm": [5, 5]})
    _, s, _ = mocap.render(stand, JOINTS, az, a.pitch, (w, 128))
    tiles = []
    for P in poses:
        pp = pose_points(P, a.view == "back")
        t, _, _ = mocap.render(pp, JOINTS, az, a.pitch, (w, 128), ground=s, extra=prop_segments(P, pp, a.view == "back"))
        tiles.append(t[:, ::-1] if a.view == "side" else t)      # side: mirrored to face right
    Image.fromarray(np.concatenate(tiles, 1)).save(a.out); print(a.out, len(tiles), "poses")


if __name__ == "__main__":
    main()
