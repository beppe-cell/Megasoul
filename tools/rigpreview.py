#!/usr/bin/env python3
"""Render the rigged side run: 16 frames per cycle, feet planted (root motion from the stance foot)."""
import math
import json
import numpy as np
from PIL import Image, ImageDraw
from rig import load_parts, run_pose, render_side, limb_pieces, SIDE_JOINTS, rot

N, CYCLE_MS = 16, 840


def main(sheet="art/raw/parts-right.jpg", out="art/preview-rig-run-right.gif"):
    _, isl = load_parts(sheet)
    parts = {"head": isl[0][1], "torso": isl[1][1], "near_arm": isl[3][1], "far_arm": isl[5][1],
             "near_leg": isl[7][1], "far_leg": isl[9][1]}
    _, S, K = limb_pieces(parts["near_leg"], SIDE_JOINTS["leg_hip"], SIDE_JOINTS["leg_knee_frac"])
    shin = (0, S.img.shape[0] - 4)

    def foot_x(pose_leg):
        hp, sn = pose_leg
        return rot(K, hp)[0] + rot(shin, sn)[0], rot(K, hp)[1] + rot(shin, sn)[1]

    frames, xs = [], []
    for i in range(N):
        pose = run_pose(2 * math.pi * i / N)
        c = render_side(parts, pose)
        low = np.nonzero(c[..., 3].any(1))[0].max()
        c = np.roll(c, 124 - low, axis=0)
        frames.append(c)
        a, b = foot_x(pose["near_leg"]), foot_x(pose["far_leg"])
        xs.append((a, b))
    # root motion: the lower foot is planted, the body moves by minus its displacement
    root = []
    for i in range(N):
        j = (i + 1) % N
        (a0, b0), (a1, b1) = xs[i], xs[j]
        planted = 0 if a0[1] >= b0[1] else 1
        d = (a0[0] - a1[0]) if planted == 0 else (b0[0] - b1[0])
        root.append(max(0.0, d))
    # a runner keeps momentum: blend the planted-foot motion with the cycle's average speed
    avg = sum(root) / N
    root = [0.35 * r + 0.65 * avg for r in root]
    W, H, Z, x = 520, 132, 2, 0.0
    g = []
    for cyc in range(3):
        for i in range(N):
            sc = Image.new("RGBA", (W, H), (30, 32, 38, 255)); d = ImageDraw.Draw(sc)
            d.rectangle([0, 125, W, H], fill=(52, 54, 60, 255))
            for tx in range(0, W, 16):
                d.line([(tx, 125), (tx, H)], fill=(70, 72, 80, 255))
            sc.alpha_composite(Image.fromarray(frames[i], "RGBA"), (int(x) - 64, 0))
            g.append(sc.convert("RGB").resize((W * Z, H * Z), Image.NEAREST))
            x += root[i]
            if x > W:
                x -= W
    g[0].save(out, save_all=True, append_images=g[1:], duration=CYCLE_MS // N, loop=0)
    print("root motion per frame", [round(r, 1) for r in root], "per cycle", round(sum(root), 1))


if __name__ == "__main__":
    main()
