#!/usr/bin/env python3
"""Cut-out rig for side-view pixel characters: animations computed from joint angles, so the
order of the legs, the arm opposition, the scale and the number of frames are always right.

Gemini draws the character ONCE, taken apart (art/prompts/rig-parts-*.txt); every animation is
then generated here, at any frame count, with no per-frame drawing:

  python tools/rig.py walk art/rig/player --frames 16 --out art/sprites/player/rig/walk-right.png
  python tools/rig.py demo            # synthetic parts: checks the motion only

Parts folder (each part drawn hanging straight down, PNG with transparency, game pixels):
  body.png        head + torso, no arms, no legs
  thigh.png shin.png foot.png         one leg (the far leg is the same parts, darkened)
  upperarm.png forearm.png            one arm (hand included in the forearm)
  rig.json  {"hip": [x, y], "shoulder": [x, y]}   joints in body.png
            {"thigh": [top_x, top_y, bottom_x, bottom_y], "shin": [...], "upperarm": [...],
             "forearm": [...], "foot": [ankle_x, ankle_y]}   joint points inside each part
Draw order: far arm, far leg, body, near leg, near arm. The far limbs are drawn darker.

Walk (Richard Williams, art/reference/walk-williams-keys.jpg): leg A contact at t=0, leg B at
t=0.5. Thigh swings +-THIGH degrees, the knee bends a little in the stance (DOWN) and a lot in the
swing (PASSING), the foot rolls off at toe-off and lands heel first; the body is placed so the
lowest foot touches the ground, which gives the down / up bob by itself. Arms: opposite to the
legs, SWING degrees (small), elbow slightly bent.
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image

K = 4  # supersampling for rotations: nearest at 4x, then majority back down


def rot_piece(img, angle, pivot):
    """Rotate an RGBA piece by `angle` degrees (screen clockwise positive) about pivot; returns
    (image, new pivot) at 1x, pixels kept on the grid."""
    h, w = img.shape[:2]
    big = np.repeat(np.repeat(img, K, 0), K, 1)
    pad = int(max(h, w) * K * 1.5)
    canvas = np.zeros((big.shape[0] + 2 * pad, big.shape[1] + 2 * pad, 4), np.uint8)
    canvas[pad:pad + big.shape[0], pad:pad + big.shape[1]] = big
    cx, cy = pad + pivot[0] * K + K / 2, pad + pivot[1] * K + K / 2
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    H, W = canvas.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - cx, yy - cy
    sx = np.round(cx + c * dx + s * dy).astype(int)       # inverse rotation
    sy = np.round(cy - s * dx + c * dy).astype(int)
    ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    out = np.zeros_like(canvas)
    out[ok] = canvas[sy[ok], sx[ok]]
    # back to 1x with a majority vote per KxK block, aligned so the pivot stays on a pixel centre
    ox = int(round(cx - K / 2)) % K
    oy = int(round(cy - K / 2)) % K
    out = out[oy:, ox:]
    hh, ww = out.shape[0] // K, out.shape[1] // K
    blocks = out[:hh * K, :ww * K].reshape(hh, K, ww, K, 4).transpose(0, 2, 1, 3, 4).reshape(hh, ww, K * K, 4)
    opaque = blocks[..., 3] > 0
    small = np.zeros((hh, ww, 4), np.uint8)
    keep = opaque.sum(-1) > K * K // 2
    for y, x in zip(*np.nonzero(keep)):
        cols, cnt = np.unique(blocks[y, x][opaque[y, x]], axis=0, return_counts=True)
        small[y, x] = cols[cnt.argmax()]
    return small, ((cx - ox) / K - .5, (cy - oy) / K - .5)


def darker(img, f=.45):
    out = img.copy()
    out[..., :3] = (out[..., :3].astype(float) * f).astype(np.uint8)
    return out


def paste(canvas, piece, at):
    """Paste piece with its top-left at `at` (x, y), alpha over."""
    x0, y0 = int(round(at[0])), int(round(at[1]))
    h, w = piece.shape[:2]
    H, W = canvas.shape[:2]
    xs, ys = max(0, x0), max(0, y0)
    xe, ye = min(W, x0 + w), min(H, y0 + h)
    if xs >= xe or ys >= ye:
        return
    sub = piece[ys - y0:ye - y0, xs - x0:xe - x0]
    m = sub[..., 3] > 0
    canvas[ys:ye, xs:xe][m] = sub[m]


MARK_JOINTS = False  # set by the "soft" command (segments differ by colour, no borders)
JOINTS = []          # every joint point of the current frame (pose-guide markers)


def limb(parts, R, root, angles, dark):
    """Chain of pieces from `root` (screen x, y) with absolute angles; returns draw list and the
    end point of the chain."""
    draws, p = [], root
    JOINTS.append(root)
    for name, ang in angles:
        img = parts[name]
        if dark:
            img = darker(img)
        top = R[name][0:2] if len(R[name]) >= 4 else R[name]
        img2, piv = rot_piece(img, ang, top)
        draws.append((img2, (p[0] - piv[0], p[1] - piv[1])))
        if len(R[name]) >= 4:              # next joint = bottom point rotated about the top
            bx, by = R[name][2] - R[name][0], R[name][3] - R[name][1]
            a = math.radians(ang)
            p = (p[0] + bx * math.cos(a) - by * math.sin(a), p[1] + bx * math.sin(a) + by * math.cos(a))
            JOINTS.append(p)
    return draws, p


THIGH, SWING = 24, 14


def walk_pose(t):
    """Angles (degrees, 0 = hanging straight down, positive = swung FORWARD for a figure facing
    right) for one leg at cycle phase t (0 = its contact)."""
    t %= 1
    thigh = THIGH * math.cos(2 * math.pi * t)                       # forward at contact, back at toe-off
    if t < .5:                                                       # stance: small bend at DOWN
        knee = 14 * math.sin(math.pi * min(1, t / .25)) if t < .25 else 3
    else:                                                            # swing: big bend at PASSING
        knee = 55 * math.sin(math.pi * (t - .5) / .5)
    foot = (-12 if t < .06 else 0) + (25 * math.sin(math.pi * (t - .4) / .25) if .4 < t < .65 else 0)
    return thigh, knee, foot


def render_walk(parts, R, n, size=(96, 128)):
    frames = []
    for i in range(n):
        t = i / n
        layers = {}
        for leg, ph in (("A", t), ("B", t + .5)):
            th, kn, ft = walk_pose(ph)
            # screen angle: forward (right) = counter-clockwise on screen = negative in rot_piece
            angs = [("thigh", -th), ("shin", -th + kn), ("foot", -th + kn - ft)]
            layers[leg] = angs
        arm = SWING * math.cos(2 * math.pi * t)
        arms = {"A": [("upperarm", arm), ("forearm", arm - 10)],       # arm on the side of leg A: back when A is forward
                "B": [("upperarm", -arm), ("forearm", -arm - 10)]}
        if "hand" in parts:
            arms["A"].append(("hand", arm - 14)); arms["B"].append(("hand", -arm - 14))
        canvas = np.zeros((size[1] + 80, size[0], 4), np.uint8)
        JOINTS.clear()
        body = parts["body"]
        bx = size[0] // 2 - R["hip"][0]
        by = 30
        hip = (bx + R["hip"][0], by + R["hip"][1])
        sh = (bx + R["shoulder"][0], by + R["shoulder"][1])
        # leg A is the NEAR leg, leg B the FAR one; the near arm is on the same side of the body as
        # the near leg, so it swings OPPOSITE to it (arms["A"]: back when leg A is forward)
        far_leg, fe = limb(parts, R, hip, layers["B"], True)
        near_leg, ne = limb(parts, R, hip, layers["A"], False)
        far_arm, _ = limb(parts, R, sh, arms["B"], True)
        near_arm, _ = limb(parts, R, sh, arms["A"], False)
        for img, at in far_arm + far_leg:
            paste(canvas, img, at)
        paste(canvas, body, (bx, by))
        for img, at in near_leg:
            paste(canvas, img, at)
        paste(canvas, body, (bx, by))          # untucked shirt over the top of the near thigh
        for img, at in near_arm:
            paste(canvas, img, at)
        op = canvas[..., 3] > 0
        ground = np.nonzero(op.any(1))[0].max()
        out = np.zeros((size[1], size[0], 4), np.uint8)
        shift = size[1] - 1 - ground                                  # lowest foot on the ground
        ys, xs = np.nonzero(op)
        ty = ys + shift
        ok = (ty >= 0) & (ty < size[1])
        out[ty[ok], xs[ok]] = canvas[ys[ok], xs[ok]]
        frames.append(out)
    return frames


def run_pose(t):
    """Run: angles for one leg at phase t (0 = its contact). Stance 0-0.35 (knee compresses),
    then swing with a high knee; both feet are off the ground in 0.35-0.5 (flight)."""
    t %= 1
    if t < .35:
        u = t / .35
        thigh, knee, foot = 18 - 48 * u, 8 + 22 * math.sin(math.pi * u), 0 if u < .7 else -25 * (u - .7) / .3
    else:
        u = (t - .35) / .65
        thigh = -30 + 78 * math.sin(math.pi / 2 * min(1, u / .65)) if u < .65 else 48 - 30 * (u - .65) / .35
        knee = 105 * math.sin(math.pi * min(1, u / .9)) if u < .9 else 8
        foot = (-25 * (1 - u / .2) if u < .2 else 0) + 15 * math.sin(math.pi * u)
    return thigh, knee, foot


RUN_LEAN, RUN_ARM, RUN_TWIST, RUN_BOB = 14, 46, 3, 3


def run_pose_strong(t):
    """run_pose with a longer stride and a higher knee."""
    th, kn, ft = run_pose(t)
    return th * 1.2, kn * 1.1, ft


def render_run(parts, R, n, size=(96, 128)):
    """Run cycle with momentum: torso leaning forward (more at push-off), shoulders rotating with
    the arms (near shoulder forward when the near arm swings forward, hips counter-rotating),
    arms bent ~85 degrees with a big pump and a fist, body lowest just after contact and lifted
    in flight."""
    frames = []
    for i in range(n):
        t = i / n
        layers = {}
        for leg, ph in (("A", t), ("B", t + .5)):
            th, kn, ft = run_pose_strong(ph)
            layers[leg] = [("thigh", -th), ("shin", -th + kn), ("foot", -th + kn - ft)]
        c = math.cos(2 * math.pi * t)                       # +1: near leg forward, near arm back
        arm = RUN_ARM * c
        arms = {"A": [("upperarm", arm), ("forearm", arm - 85)],
                "B": [("upperarm", -arm), ("forearm", -arm - 85)]}
        if "hand" in parts:
            arms["A"].append(("hand", arm - 95)); arms["B"].append(("hand", -arm - 95))
        tt = (t % .5) / .5                                   # one step: 0 contact .. 1 next contact
        lean = RUN_LEAN + 4 * math.sin(math.pi * min(1, tt / .7))   # leans most at push-off
        canvas = np.zeros((size[1] + 80, size[0], 4), np.uint8)
        JOINTS.clear()
        bx = size[0] // 2 - R["hip"][0] - 4
        by = 30
        hip0 = (bx + R["hip"][0], by + R["hip"][1])
        body, piv = rot_piece(parts["body"], lean, R["hip"])
        bpos = (hip0[0] - piv[0], hip0[1] - piv[1])
        a = math.radians(lean)
        vx, vy = R["shoulder"][0] - R["hip"][0], R["shoulder"][1] - R["hip"][1]
        sh = (hip0[0] + vx * math.cos(a) - vy * math.sin(a), hip0[1] + vx * math.sin(a) + vy * math.cos(a))
        tw = RUN_TWIST * c                                   # shoulder twist seen from the side
        sh_near, sh_far = (sh[0] - tw, sh[1]), (sh[0] + tw, sh[1] - 1)
        hip_near, hip_far = (hip0[0] + tw * .6, hip0[1]), (hip0[0] - tw * .6, hip0[1])
        far_leg, _ = limb(parts, R, hip_far, layers["B"], True)
        near_leg, _ = limb(parts, R, hip_near, layers["A"], False)
        far_arm, _ = limb(parts, R, sh_far, arms["B"], True)
        near_arm, _ = limb(parts, R, sh_near, arms["A"], False)
        for img, at in far_arm + far_leg:
            paste(canvas, img, at)
        paste(canvas, body, bpos)
        for img, at in near_leg:
            paste(canvas, img, at)
        paste(canvas, body, bpos)
        for img, at in near_arm:
            paste(canvas, img, at)
        op = canvas[..., 3] > 0
        ground = np.nonzero(op.any(1))[0].max()
        lift = round(7 * math.sin(math.pi * (tt - .7) / .3)) if tt >= .7 else 0     # flight
        out = np.zeros((size[1], size[0], 4), np.uint8)
        shift = size[1] - 1 - ground - lift
        ys, xs = np.nonzero(op)
        ty = ys + shift
        ok = (ty >= 0) & (ty < size[1])
        out[ty[ok], xs[ok]] = canvas[ys[ok], xs[ok]]
        frames.append(out)
    return frames


def render_idle(parts, R, n, size=(96, 128)):
    """Tired idle, standing in profile: b = 0 inhale (tallest) .. 1 exhale (slumped). Knees
    bend a little and the torso leans forward on the exhale, the shoulders drop, the arms hang
    and swing a little behind the body motion (they lag a quarter cycle)."""
    frames = []
    for i in range(n):
        t = i / n
        b = (1 - math.cos(2 * math.pi * t)) / 2
        lag = (1 - math.cos(2 * math.pi * (t - .12))) / 2          # arms follow late
        kn = 6 + 8 * b
        legs = {"A": [("thigh", -(8 + kn * .5)), ("shin", -(8 + kn * .5) + kn), ("foot", 0)],      # near leg a bit forward
                "B": [("thigh", 6 - kn * .5), ("shin", 6 - kn * .5 + kn), ("foot", 0)]}
        lean = 4 + 7 * b
        arm = 3 + 5 * lag
        arms = {"A": [("upperarm", -arm + lean), ("forearm", -arm + lean - 12)],
                "B": [("upperarm", -arm + lean + 6), ("forearm", -arm + lean - 6)]}
        if "hand" in parts:
            arms["A"].append(("hand", -arm + lean - 14)); arms["B"].append(("hand", -arm + lean - 8))
        canvas = np.zeros((size[1] + 80, size[0], 4), np.uint8)
        JOINTS.clear()
        bx = size[0] // 2 - R["hip"][0]
        by = 30
        hip = (bx + R["hip"][0], by + R["hip"][1])
        body, piv = rot_piece(parts["body"], lean, R["hip"])
        bpos = (hip[0] - piv[0], hip[1] - piv[1])
        a = math.radians(lean)
        vx, vy = R["shoulder"][0] - R["hip"][0], R["shoulder"][1] - R["hip"][1]
        sh = (hip[0] + vx * math.cos(a) - vy * math.sin(a), hip[1] + vx * math.sin(a) + vy * math.cos(a) + 2 * b)
        far_leg, _ = limb(parts, R, (hip[0] - 1, hip[1]), legs["B"], True)
        near_leg, _ = limb(parts, R, (hip[0] + 1, hip[1]), legs["A"], False)
        far_arm, _ = limb(parts, R, (sh[0] + 1, sh[1] - 1), arms["B"], True)
        near_arm, _ = limb(parts, R, sh, arms["A"], False)
        for img, at in far_arm + far_leg:
            paste(canvas, img, at)
        paste(canvas, body, bpos)
        for img, at in near_leg:
            paste(canvas, img, at)
        paste(canvas, body, bpos)
        for img, at in near_arm:
            paste(canvas, img, at)
        op = canvas[..., 3] > 0
        ground = np.nonzero(op.any(1))[0].max()
        out = np.zeros((size[1], size[0], 4), np.uint8)
        ys, xs = np.nonzero(op)
        ty = ys + size[1] - 1 - ground
        ok = (ty >= 0) & (ty < size[1])
        out[ty[ok], xs[ok]] = canvas[ys[ok], xs[ok]]
        frames.append(out)
    return frames


def joint(canvas, p, r=2.6):
    """Joint marker for the pose guide: white dot with a dark ring (never drawn on the
    character; the prompt says so)."""
    H, W = canvas.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W] + .5
    d2 = (xx - p[0]) ** 2 + (yy - p[1]) ** 2
    canvas[d2 <= (r + 1) ** 2] = (11, 13, 18, 255)
    canvas[d2 <= r * r] = (245, 245, 240, 255)


def ring(a):
    """Dark 1-px border around every opaque piece of the layer (inside its silhouette edge)."""
    op = a[..., 3] > 0
    p = np.pad(op, 1)
    inner = op & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    a[inner] = (11, 13, 18, 255)
    return a


def piece(canvas, draw):
    """Draw one limb segment on its own layer, give it a border, paste it over the canvas: the
    borders show where each segment ends, i.e. where the limb bends."""
    layer = np.zeros_like(canvas)
    draw(layer)                       # no border: segments differ by colour only
    m = layer[..., 3] > 0
    canvas[m] = layer[m]


def seg(canvas, p0, p1, r, col):
    """Thick rounded segment (capsule) from p0 to p1 with radius r, painted in col."""
    H, W = canvas.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W] + .5
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1e-6
    u = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
    d2 = (xx - x0 - u * dx) ** 2 + (yy - y0 - u * dy) ** 2
    canvas[d2 <= r * r] = (*col, 255)


def ellipse(canvas, c, rx, ry, col, mask=None):
    H, W = canvas.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W] + .5
    m = ((xx - c[0]) / rx) ** 2 + ((yy - c[1]) / ry) ** 2 <= 1
    if mask is not None:
        m &= mask
    canvas[m] = (*col, 255)


def render_front_walk(n, size=(96, 128), back=False, run=False):
    """Front (or back) view walk dummy drawn directly: legs side by side; the swinging leg lifts
    its foot and bends its knee, the leg in front sits lower on screen (closer to the camera);
    arms swing opposite to the legs (the forward hand lower and a bit bigger); body bobs 1 px.
    Labels: the leg and arm on the LEFT of the image are light, those on the right are dark."""
    TR_L, TR_D, SK_L, SK_D = (70, 80, 110), (25, 25, 32), (190, 155, 140), (95, 78, 70)
    SHOE, RED, HAIR, FACE = (30, 30, 36), (150, 30, 40), (95, 75, 60), (150, 120, 110)
    frames = []
    for i in range(n):
        t = i / n
        c = np.zeros((size[1], size[0], 4), np.uint8)
        joints = []
        cx = size[0] / 2
        bob = round(1.2 * math.cos(4 * math.pi * t))           # down at contacts, up at passing
        if run:                                                 # down after contact, lifted in flight
            tt = (t % .5) / .5
            bob = round(2 * math.sin(math.pi * min(1, tt / .35))) if tt < .35 else \
                (round(-5 * math.sin(math.pi * (tt - .6) / .4)) if tt > .6 else 0)
        hy = 84 + bob
        legs = []
        for side, ph, col in ((-1, t, TR_L), (1, t + .5, TR_D)):
            ph %= 1
            f = math.cos(2 * math.pi * ph)                      # +1 forward (contact), -1 back
            lift = math.sin(math.pi * (ph - .5) / .5) if ph > .5 else 0
            hip = (cx + side * 7, hy)
            dz = -1 if back else 1                               # seen from behind, forward = away = higher
            A, KL, AL = (4, 10, 15) if run else (2.5, 4, 7)      # depth swing, knee lift, foot lift
            ank = (cx + side * 7.5, 121 + bob + dz * A * f - AL * lift) if run else \
                (cx + side * 7.5, 121 + dz * A * f - AL * lift)
            knee = (cx + side * 8, hy + 18 + dz * A * .6 * f - KL * lift)
            legs.append((f, hip, knee, ank, col, side))
        legs.sort(key=lambda l: -l[0] if back else l[0])       # the leg nearer the camera drawn last
        def shade(col, k):
            return tuple(int(min(255, v * k)) for v in col)
        for f, hip, knee, ank, col, side in legs:
            piece(c, lambda L: seg(L, hip, knee, 6, col))
            piece(c, lambda L: seg(L, knee, ank, 5, shade(col, .7 if col == TR_L else 2.0)))
            near = -f if back else f
            piece(c, lambda L: ellipse(L, (ank[0], ank[1] + 3), 6.5 + .5 * near, 3.5 + .5 * max(near, 0), SHOE))
        def torso(L):
            L[48 + bob:88 + bob, int(cx - 17):int(cx + 17)] = (*RED, 255)
        piece(c, torso)
        for side, ph, col in ((-1, t + .5, SK_L), (1, t, SK_D)):            # arm opposite its leg
            fa = math.cos(2 * math.pi * ph)
            sh = (cx + side * 16, 54 + bob)
            dz = -1 if back else 1
            if run:      # elbows bent ~90: the forward fist comes up to the chest, the back one by the hip
                el = (cx + side * (19 + 1.5 * max(-fa, 0)), 70 + bob - 3 * max(-fa, 0))
                hd = (cx + side * (15 - 4 * fa), 79 + bob - dz * 6 * fa)
            else:
                el = (cx + side * 18.5, 74 + bob + dz * 1.5 * fa)
                hd = (cx + side * (18 - 1.5 * fa), 92 + bob + dz * 3 * fa)
            piece(c, lambda L: seg(L, sh, el, 4, (185, 60, 70)))
            piece(c, lambda L: seg(L, el, hd, 3.5, col))
            grow = max(-fa, 0) if back else max(fa, 0)            # the hand nearer the camera is bigger
            piece(c, lambda L: ellipse(L, hd, 4 + .5 * grow, 4.5 + .5 * grow, shade(col, .7)))
        hb = bob + (2 if run else 0)                           # running: head pushed forward, sits lower
        ellipse(c, (cx, 31 + hb), 19, 20, HAIR)
        if not back:
            H, W = c.shape[:2]
            yy, xx = np.mgrid[0:H, 0:W] + .5
            ellipse(c, (cx, 37 + hb), 13, 12.5, FACE, mask=yy > 27 + hb)
        frames.append((c, joints))
    return outline_frames([f for f, _ in frames])


def render_front_run(n, size=(96, 128), back=False, amp=1.0):
    """Front-view run dummy after art/reference/run-front-cycle-16.png: the feet converge under the
    body, the contact leg reaches towards the viewer (foot low and big), the other leg first kicks
    up behind, then its knee comes forward and up;
    the back arm's fist crosses low in front of the belly, at passing both elbows are out with the
    fists at chest height; the body sways towards the stance leg, the raised arm's shoulder goes
    up; lowest at passing, airborne before each contact.
    Labels: leg and arm on the LEFT of the image light, on the right dark."""
    TR_L, TR_D, SK_L, SK_D = (70, 80, 110), (25, 25, 32), (190, 155, 140), (95, 78, 70)
    SHOE, RED, RED2, HAIR, FACE = (30, 30, 36), (150, 30, 40), (185, 60, 70), (95, 75, 60), (150, 120, 110)

    def shade(col, k):
        return tuple(int(min(255, v * k)) for v in col)

    frames = []
    for i in range(n):
        t = i / n
        c = np.zeros((size[1], size[0], 4), np.uint8)
        tt = (t % .5) / .5                                     # one step
        bob = 2 * amp * math.sin(math.pi * min(tt, .7) / .7) if tt < .7 else -5 * amp * math.sin(math.pi * (tt - .7) / .3)
        bob = round(bob)
        sway = 1.5 * math.cos(2 * math.pi * t)                 # towards the image-left leg at t=0
        cx = size[0] / 2 - sway
        hy = 84 + bob
        legs = []
        for side, ph, col in ((-1, t, TR_L), (1, t + .5, TR_D)):
            ph %= 1
            z = math.cos(2 * math.pi * ph)                     # +1 towards the viewer
            if back:
                z = -z                                         # from behind: the landing foot is far away
            if ph < .5:                                        # stance: foot from front to back
                u = ph / .5
                if back:                                       # lands far (higher, small), pushes off near (low)
                    ay, fs = 118 + 6 * u + (bob if u > 0 else 0), .3 + .7 * u
                else:
                    ay, fs = 124 - 8 * u + (bob if u > 0 else 0), 1 - u
                ax = side * (3 + 1 * u)
                ky, kx = hy + 20, side * 5
            else:                                              # swing: kick up behind, knee forward, reach
                u = (ph - .5) / .5
                if back:   # heel kicks up towards the viewer (sole big and high), then goes away to land
                    K = 18 * amp
                    ay = 124 - K * (u / .35) if u < .35 else (124 - K + 6 * (u - .35) / .4 if u < .75 else 130 - K + (K - 6) * (u - .75) / .25)
                    fs = 1.2 * amp if u < .45 else max(.3, 1.2 * amp - (u - .45) * 2)
                    ky = hy + 20 - 3 * math.sin(math.pi * u)
                else:
                    ay = 116 - 12 * (u / .35) if u < .35 else (104 + 6 * (u - .35) / .4 if u < .75 else 110 + 14 * (u - .75) / .25)
                    fs = max(0, (u - .6) / .4)
                    ky = hy + 20 - 10 * math.sin(math.pi * u)
                ay += bob * (u < .75)
                ax = side * (5 - 2 * math.sin(math.pi * u))
                kx = side * (5 - 2 * math.sin(math.pi * u))
            legs.append((z, side, col, (cx + side * 7, hy), (cx + kx, ky), (cx + ax, ay), fs))
        legs.sort(key=lambda l: l[0])
        for z, side, col, hip, knee, ank, fs in legs:
            piece(c, lambda L: seg(L, hip, knee, 6, col))
            piece(c, lambda L: seg(L, knee, ank, 5, shade(col, .7 if col == TR_L else 2.0)))
            piece(c, lambda L: ellipse(L, (ank[0], ank[1] + 3), 5 + 2.5 * fs, 3 + 1.2 * fs, SHOE))
        def torso(L):
            L[48 + bob:88 + bob, int(cx - 17):int(cx + 17)] = (*RED, 255)
        piece(c, torso)
        arms = []
        for side, ph, col in ((-1, t + .5, SK_L), (1, t, SK_D)):           # arm opposite its leg
            fa = math.cos(2 * math.pi * ph)                    # +1 forward (towards the viewer)
            s_ = (1 + fa) / 2
            def mix(a, b):
                return a + (b - a) * s_
            # normal run swing (the reference's arms are caricatural): elbows bent ~90, the forward
            # fist comes in front of the lower chest, the back fist goes beside the hip
            sh = (cx + side * 16, 54 + bob)
            el = (cx + side * mix(20, 19), mix(70, 73) + bob)
            hd = (cx + side * mix(19, 11), mix(84, 72) + bob)
            if back:   # seen from behind: the arm swinging BACK comes to the viewer, elbow raised and out,
                # fist by the waist; the arm swinging FORWARD goes away: elbow low and tight to the
                # side, forearm and fist hidden in front of the body
                # after art/reference/walk-3views.gif (back view): the back-swinging arm opens a
                # little, fist outside the hip, bigger; the forward arm bends, its forearm hides in
                # front of the body, only the elbow at the waist and the fist's edge peek out
                bk = 1 - s_                                   # 1 = swinging back (towards the viewer)
                # forearms always visible OUTSIDE the torso ("gli avambracci stanno nascosti dal busto")
                el = (cx + side * (20 + 2.5 * amp * bk), 74 - 6 * amp * bk + bob)
                hd = (cx + side * (19 + 4 * amp * bk), 79 + 5 * amp * bk + bob)
                sh = (cx + side * 16, 54 + bob + 1 * amp * bk)      # shoulders tilt with the swing
                fa = 1                                        # every arm drawn over the torso
            arms.append((fa, sh, el, hd, col))
        arms.sort(key=lambda a: -a[0])                         # the low crossing fist drawn over the torso last
        if back:                                               # arms going away are drawn BEHIND the torso
            for fa, sh, el, hd, col in arms:
                if fa < 0:
                    piece(c, lambda L: seg(L, sh, el, 4, RED2))
                    piece(c, lambda L: seg(L, el, hd, 3.5, col))
                    piece(c, lambda L: ellipse(L, hd, 4, 4, shade(col, .7)))
            piece(c, torso)
            arms = [a_ for a_ in arms if a_[0] >= 0]
        for fa, sh, el, hd, col in arms:
            piece(c, lambda L: seg(L, sh, el, 4, RED2))
            piece(c, lambda L: seg(L, el, hd, 3.5, col))
            piece(c, lambda L: ellipse(L, hd, 4 + .8 * max(fa, 0), 4 + .8 * max(fa, 0), shade(col, .7)))
        hb = bob + 2
        ellipse(c, (cx, 31 + hb), 19, 20, HAIR)
        if not back:
            H, W = c.shape[:2]
            yy, xx = np.mgrid[0:H, 0:W] + .5
            ellipse(c, (cx, 37 + hb), 13, 12.5, FACE, mask=yy > 27 + hb)
        frames.append(c)
    return outline_frames(frames)


def render_pose(parts, R, P, size=(96, 128)):
    """One side-view pose from a dict (see art/anims/moveset-*.json). All angles in degrees with
    0 = hanging straight down and POSITIVE = swung FORWARD (towards the right, the way the
    character faces); forearm / shin angles are absolute, not relative.
      lean        torso lean forward (negative = backwards)
      dx, air     body shift right, and height above the ground (both px)
      near_leg / far_leg   [thigh, knee_bend, foot]   (knee_bend positive = bends back)
      near_arm / far_arm   [upper, forearm]
      prop        optional weapon/shield guide: {"hand": "near"|"far"|"both", "len": px,
                  "w": px, "angle": deg (same convention; default = forearm direction),
                  "back": px of handle behind the hand, "shape": "bar"|"disc"}
    Near = the character's LEFT side (closest to the viewer when facing right)."""
    lean = P.get("lean", 0)
    canvas = np.zeros((size[1] + 80, size[0], 4), np.uint8)
    JOINTS.clear()
    bx = size[0] // 2 - R["hip"][0] - 6 + P.get("dx", 0)
    by = 30
    hip = (bx + R["hip"][0], by + R["hip"][1])
    body, piv = rot_piece(parts["body"], lean, R["hip"])
    bpos = (hip[0] - piv[0], hip[1] - piv[1])
    a = math.radians(lean)
    vx, vy = R["shoulder"][0] - R["hip"][0], R["shoulder"][1] - R["hip"][1]
    sh = (hip[0] + vx * math.cos(a) - vy * math.sin(a), hip[1] + vx * math.sin(a) + vy * math.cos(a))

    def leg(v):
        th, kn, ft = (list(v) + [0, 0, 0])[:3]
        return [("thigh", -th), ("shin", -th + kn), ("foot", -th + kn - ft)]

    def arm(v):
        up, fo = v
        ch = [("upperarm", -up), ("forearm", -fo)]
        if "hand" in parts:
            ch.append(("hand", -fo))
        return ch
    far_leg, _ = limb(parts, R, hip, leg(P.get("far_leg", [-8, 6, 0])), True)
    near_leg, _ = limb(parts, R, hip, leg(P.get("near_leg", [8, 6, 0])), False)
    tw = P.get("twist", 0)          # px: far shoulder brought forward (torso turned into a cross)
    far_arm, far_end = limb(parts, R, (sh[0] + 2 + tw, sh[1] - 1), arm(P.get("far_arm", [5, 10])), True)
    near_arm, near_end = limb(parts, R, sh, arm(P.get("near_arm", [5, 10])), False)
    prop = P.get("prop")
    PROP = tuple(prop.get("color", (225, 200, 40))) if prop else (225, 200, 40)

    def draw_prop(L):
        hand_pt = {"near": near_end, "far": far_end}
        if prop["hand"] == "both":
            p0, p1 = far_end, near_end
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            start = p0
        else:
            start = hand_pt[prop["hand"]]
            fo = (P["near_arm"] if prop["hand"] == "near" else P["far_arm"])[1]
            ang_deg = prop.get("angle", fo)
            ang = math.radians(90 - ang_deg)          # forward-positive convention -> screen
            ang = math.atan2(math.sin(ang), math.cos(ang))
            # 0 = down: screen vector (sin(-a)...): build from the convention directly
            ad = math.radians(ang_deg)
            ang = math.atan2(math.cos(ad), math.sin(ad))
        ux, uy = math.cos(ang), math.sin(ang)
        back = prop.get("back", 0)
        p_a = (start[0] - ux * back, start[1] - uy * back)
        p_b = (start[0] + ux * prop["len"], start[1] + uy * prop["len"])
        if prop.get("shape") == "disc":
            ellipse(L, start, prop["len"] / 2, prop.get("w", 4), PROP)
        else:
            seg(L, p_a, p_b, prop.get("w", 2), PROP)
            if prop.get("head"):          # heavy end (striking head), its own colour
                ellipse(L, p_b, prop["head"], prop["head"], (200, 120, 30))
    ff = P.get("far_front", False)   # raised far arm drawn over head/body so it stays readable
    for img, at in (far_leg if ff else far_arm + far_leg):
        paste(canvas, img, at)
    ellipse(canvas, (sh[0] + 2 + tw, sh[1]), 4.5, 5, (110, 62, 34))     # far shoulder, in shadow
    if prop and prop["hand"] == "far" and not ff:
        piece(canvas, draw_prop)
    paste(canvas, body, bpos)
    for img, at in near_leg:
        paste(canvas, img, at)
    paste(canvas, body, bpos)
    if prop and prop["hand"] in ("both",):
        piece(canvas, draw_prop)
    if ff:   # over the head: outline each piece and tint it so it does not melt into the hair
        for img, at in far_arm:
            im2 = img.copy(); m = im2[..., 3] > 0
            im2[m, :3] = (im2[m, :3].astype(int) * .5 + np.array([60, 70, 120]) * .5).astype(np.uint8)
            paste(canvas, ring(im2), at)
        if prop and prop["hand"] == "far":
            piece(canvas, draw_prop)
    for img, at in near_arm:
        paste(canvas, img, at)
    # shoulder (deltoid) as its own colour, so the shoulder joint and the biceps read apart
    ellipse(canvas, (sh[0], sh[1] + 1), 5, 5.5, (235, 140, 75))
    if prop and prop["hand"] == "near":
        piece(canvas, draw_prop)
    op = canvas[..., 3] > 0
    ys, xs = np.nonzero(op)
    # feet: the lowest point of the legs goes on the ground, then lift by `air`
    lc = np.zeros_like(canvas)
    for img, at in near_leg + far_leg:
        paste(lc, img, at)
    leg_low = int(np.nonzero((lc[..., 3] > 0).any(1))[0].max()) + 1
    shift = size[1] - leg_low - P.get("air", 0)
    out = np.zeros((size[1], size[0], 4), np.uint8)
    ty = ys + shift
    ok = (ty >= 0) & (ty < size[1])
    out[ty[ok], xs[ok]] = canvas[ys[ok], xs[ok]]
    return out


def fist():
    """Loosely closed fist seen from the side, pointing down from the wrist (top centre): palm
    block, four knuckle bumps on the front edge, darker finger creases, thumb on the near side."""
    SK, SH, HI = (190, 155, 140), (150, 115, 105), (215, 185, 170)
    a = np.zeros((10, 9, 4), np.uint8)
    rows = ["  xxxxx  ",
            " xxxxxxx ",
            "xxxxxxxxx",
            "xxxxxxxkx",
            "xtxxxxxxk",
            "xtxxxxxkx",
            "xtxxxxxxk",
            " xxxxxxkx",
            "  xxxxxk ",
            "   xxxx  "]
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != " ":
                a[y, x] = (*{"x": SK, "k": SH, "t": HI}[ch], 255)
    a[5, 3:7] = (*SH, 255); a[7, 3:6] = (*SH, 255)          # finger creases
    return a


def soft_mannequin_parts():
    """Like mannequin_parts but with capsule limbs (rounded knees and elbows, no lines across the
    joints) and no inner outlines: only the outer silhouette gets the dark outline (see
    outline_frames). Gemini copied the block mannequin literally; this one reads as a body."""
    def capsule(w, L, col):
        h = L + w
        yy, xx = np.mgrid[0:h, 0:w] + .5
        r = w / 2
        cy = np.clip(yy, r, h - r)
        m = (xx - r) ** 2 + (yy - cy) ** 2 <= r * r
        a = np.zeros((h, w, 4), np.uint8); a[m] = (*col, 255)
        return a
    body = np.zeros((72, 34, 4), np.uint8)
    yy, xx = np.mgrid[0:40, 0:34]
    head = ((xx - 17) / 15.5) ** 2 + ((yy - 19) / 19) ** 2 <= 1
    body[0:40][head] = (95, 75, 60, 255)
    face = head & (xx > 22) & (yy > 10) & (yy < 33)
    body[0:40][face] = (150, 120, 110, 255)
    yy, xx = np.mgrid[0:34, 0:34]
    torso = (xx >= 7) & (xx <= 27) & (yy >= 1) & ((xx - 17) ** 2 / 110 + (yy - 30) ** 2 / 700 <= 1.3)
    body[38:72][torso] = (150, 30, 40, 255)
    TR, SK = (70, 80, 110), (190, 155, 140)
    parts = {"body": body, "thigh": capsule(12, 22, TR), "shin": capsule(10, 22, (52, 60, 88)),
             "foot": capsule(7, 10, (30, 30, 36)).transpose(1, 0, 2).copy(), "upperarm": capsule(8, 13, (215, 95, 105)),
             "forearm": capsule(7, 13, SK), "hand": fist()}
    R = {"hip": [17, 66], "shoulder": [17, 44], "thigh": [6, 6, 6, 28], "shin": [5, 5, 5, 27],
         "foot": [3.5, 3.5], "upperarm": [4, 4, 4, 17], "forearm": [3.5, 3.5, 3.5, 16.5],
         "hand": [4, 1]}
    return parts, R


def outline_frames(frames):
    """Dark outline around the outer silhouette only."""
    out = []
    for f in frames:
        op = f[..., 3] > 0
        p = np.pad(op, 1)
        ring = ~op & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
        g = f.copy(); g[ring] = (11, 13, 18, 255); out.append(g)
    return out


def demo_parts():
    """Synthetic parts (coloured blocks with an outline) to check the motion alone."""
    def block(w, h, col):
        a = np.zeros((h, w, 4), np.uint8); a[...] = (*col, 255)
        a[0, :] = a[-1, :] = a[:, 0] = a[:, -1] = (11, 13, 18, 255)
        return a
    body = np.zeros((70, 30, 4), np.uint8)
    body[0:24, 4:26] = (110, 80, 60, 255)            # head
    body[24:62, 2:28] = (150, 30, 40, 255)           # torso
    parts = {"body": body, "thigh": block(9, 26, (40, 44, 60)), "shin": block(8, 26, (40, 44, 60)),
             "foot": block(14, 6, (20, 20, 24)), "upperarm": block(7, 20, (150, 30, 40)),
             "forearm": block(6, 20, (160, 130, 120))}
    R = {"hip": [15, 60], "shoulder": [15, 28], "thigh": [4, 1, 4, 24], "shin": [4, 1, 4, 24],
         "foot": [3, 1], "upperarm": [3, 1, 3, 18], "forearm": [3, 1, 3, 18]}
    return parts, R


def main():
    global MARK_JOINTS
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["walk", "demo", "mannequin", "soft", "pose"]); ap.add_argument("parts", nargs="?")
    ap.add_argument("--frames", type=int, default=16); ap.add_argument("--out")
    ap.add_argument("--ms", type=int, default=65)
    ap.add_argument("--amp", type=float, default=1.0, help="motion amplitude (front/back run)")
    ap.add_argument("--gait", choices=["walk", "run", "idle", "front-walk", "back-walk", "front-run", "back-run"], default="walk")
    a = ap.parse_args()
    if a.cmd == "demo":
        parts, R = demo_parts()
    elif a.cmd == "mannequin":
        parts, R = mannequin_parts()
    elif a.cmd == "soft":
        MARK_JOINTS = True
        parts, R = soft_mannequin_parts()
    elif a.cmd == "walk":
        R = json.load(open(os.path.join(a.parts, "rig.json")))
        parts = {k: np.array(Image.open(os.path.join(a.parts, k + ".png")).convert("RGBA"))
                 for k in ("body", "thigh", "shin", "foot", "upperarm", "forearm")}
    if a.cmd == "pose":
        import json as _j
        MARK_JOINTS = True
        parts, R = soft_mannequin_parts()
        spec = _j.load(open(a.parts))
        frames = outline_frames([render_pose(parts, R, P, size=tuple(spec.get("size", [112, 128])))
                                 for P in spec["poses"]])
        out = a.out or "rig-pose.png"
        Image.fromarray(np.concatenate(frames, 1)).save(out); print(out, len(frames), "poses"); return
    if a.gait in ("front-run", "back-run"):
        frames = render_front_run(a.frames, back=a.gait == "back-run", amp=a.amp)
        out = a.out or "rig-walk.png"
        Image.fromarray(np.concatenate(frames, 1)).save(out); print(out, len(frames), "frames"); return
    if a.gait in ("front-walk", "back-walk", "front-run", "back-run"):
        frames = render_front_walk(a.frames, back=a.gait.startswith("back"), run=a.gait.endswith("run"))
        out = a.out or "rig-walk.png"
        Image.fromarray(np.concatenate(frames, 1)).save(out); print(out, len(frames), "frames"); return
    frames = {"run": render_run, "idle": render_idle}.get(a.gait, render_walk)(parts, R, a.frames)
    if a.cmd == "soft":
        frames = outline_frames(frames)
    out = a.out or "rig-walk.png"
    Image.fromarray(np.concatenate(frames, 1)).save(out)
    gif = []
    for f in frames:
        bg = Image.new("RGBA", (f.shape[1], f.shape[0]), (60, 62, 70, 255)); bg.alpha_composite(Image.fromarray(f))
        gif.append(bg.resize((f.shape[1] * 3, f.shape[0] * 3), Image.NEAREST).convert("P"))
    gif[0].save(out.replace(".png", ".gif"), save_all=True, append_images=gif[1:], duration=a.ms, loop=0)
    print(out, len(frames), "frames")


if __name__ == "__main__":
    main()
