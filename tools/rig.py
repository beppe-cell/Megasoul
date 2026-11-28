#!/usr/bin/env python3
"""Cut-out puppet rig for the side view: animate Gemini's body parts with motion curves.

Parts come from a Gemini parts sheet (art/raw/parts-right.*), converted to its own pixel grid.
Limbs are cut at the elbow/knee and rotated around their joints, rendered at 4x and sampled back
so rotated pixels stay square, then composited far limbs -> torso -> near limbs.
"""
import math
import json
import numpy as np
from PIL import Image
from collections import deque
from pixelize import remove_background, detect_grid, grid_edges, mode_downsample, snap_palette, load_palette

UP = 4  # supersampling for rotation


def islands(nat):
    al = nat[..., 3] > 0
    h, w = al.shape
    lab = np.zeros((h, w), int)
    out, k = [], 0
    for y in range(h):
        for x in range(w):
            if al[y, x] and not lab[y, x]:
                k += 1; q = deque([(y, x)]); lab[y, x] = k; n = 0
                while q:
                    cy, cx = q.popleft(); n += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and al[ny, nx] and not lab[ny, nx]:
                                lab[ny, nx] = k; q.append((ny, nx))
                if n > 40:
                    ys, xs = np.nonzero(lab == k)
                    part = nat[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
                    part[lab[ys.min():ys.max() + 1, xs.min():xs.max() + 1] != k] = 0
                    out.append(((int(ys.min()), int(xs.min())), part))
    return out


def load_parts(path, grid=None):
    img = Image.open(path)
    rgba = remove_background(img, "#FF00FF", 110)
    if grid:
        p, ox, oy = grid, 0.0, 0.0
    else:
        p, ox, oy = detect_grid(np.array(img.convert("RGBA")))
    nat = mode_downsample(rgba, 0, 0, 0.5, grid_edges(rgba.shape[1], p, ox), grid_edges(rgba.shape[0], p, oy))
    nat = snap_palette(nat, load_palette("art/palette/player.hex"))
    isl = sorted(islands(nat), key=lambda t: (t[0][0] // 25, t[0][1]))
    return p, isl


class Piece:
    """An image with a pivot (x, y) in its own pixels."""
    def __init__(self, img, pivot):
        self.img, self.pivot = img, pivot


def split(part, frac, overlap=2):
    h = part.shape[0]
    cut = int(h * frac)
    top = part[:cut + overlap].copy()
    bot = part[cut - overlap:].copy()
    return top, bot, cut


def blit(canvas, piece, at, angle):
    """Draw piece rotated by angle (deg, positive = swing forward/right) with its pivot at `at`."""
    im = Image.fromarray(piece.img, "RGBA")
    big = im.resize((im.width * UP, im.height * UP), Image.NEAREST)
    px, py = piece.pivot[0] * UP + UP / 2, piece.pivot[1] * UP + UP / 2
    pad = int(math.hypot(big.width, big.height)) + 4
    stage = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    stage.paste(big, (int(pad - px), int(pad - py)))
    rot = stage.rotate(angle, resample=Image.NEAREST, center=(pad, pad))
    small = rot.resize((rot.width // UP, rot.height // UP), Image.NEAREST)
    s = np.array(small)
    ox = int(round(at[0] - pad / UP)); oy = int(round(at[1] - pad / UP))
    H, W = canvas.shape[:2]
    for y in range(s.shape[0]):
        cy = oy + y
        if not 0 <= cy < H:
            continue
        row = s[y]
        m = row[:, 3] > 0
        for x in np.nonzero(m)[0]:
            cx = ox + x
            if 0 <= cx < W:
                canvas[cy, cx] = row[x]


def rot(v, deg):
    a = math.radians(deg)
    # screen coords, y down; positive deg = counterclockwise on screen (swing toward +x for a down vector)
    return (v[0] * math.cos(a) + v[1] * math.sin(a), -v[0] * math.sin(a) + v[1] * math.cos(a))


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


# ---------------------------------------------------------------- side-view run
SIDE_JOINTS = {  # pixel coordinates inside each part (from the parts sheet)
    "head_neck": (12, 28), "torso_neck": (12, 2), "torso_shoulder": (9, 7), "torso_hip": (10, 33),
    "arm_shoulder": (7, 3), "arm_elbow_frac": 0.5, "farm_shoulder": (6, 3),
    "leg_hip": (8, 3), "leg_knee_frac": 0.5,
}


def limb_pieces(part, top_pivot, frac):
    top, bot, cut = split(part, frac)
    # pivot of the lower piece: the elbow/knee, centre of its top rows
    cols = np.nonzero(bot[2, :, 3] > 0)[0]
    kx = int(cols.mean()) if len(cols) else top_pivot[0]
    return Piece(top, top_pivot), Piece(bot, (kx, 2)), (kx - top_pivot[0], cut - top_pivot[1])


def run_pose(p, P=None, lean=12.0, arm_swing=38.0, hip_swing=32.0):
    """Joint angles for leg phase p (0 = near foot striking the ground in front)."""
    def leg(ph):
        ph %= 2 * math.pi
        hip = hip_swing * math.cos(ph)
        knee = 12 + 22 * math.sin(ph) if ph < math.pi else 12 + 85 * math.sin(ph - math.pi)
        return hip, hip - knee

    def arm(ph):
        sh = arm_swing * math.cos(ph)
        return sh, sh + 80 + 12 * math.sin(ph)

    return {"near_leg": leg(p), "far_leg": leg(p + math.pi),
            "near_arm": arm(p + math.pi), "far_arm": arm(p), "lean": lean}


def render_side(parts, pose, size=(128, 128)):
    J = SIDE_JOINTS
    head, torso = parts["head"], parts["torso"]
    nU, nF, nE = limb_pieces(parts["near_arm"], J["arm_shoulder"], J["arm_elbow_frac"])
    fU, fF, fE = limb_pieces(parts["far_arm"], J["farm_shoulder"], J["arm_elbow_frac"])
    nT, nS, nK = limb_pieces(parts["near_leg"], J["leg_hip"], J["leg_knee_frac"])
    fT, fS, fK = limb_pieces(parts["far_leg"], J["leg_hip"], J["leg_knee_frac"])
    canvas = np.zeros((size[1], size[0], 4), np.uint8)
    hip = (64.0, 70.0)
    lean = pose["lean"]
    th = J["torso_hip"]
    shoulder = add(hip, rot((J["torso_shoulder"][0] - th[0], J["torso_shoulder"][1] - th[1]), -lean))
    neck = add(hip, rot((J["torso_neck"][0] - th[0], J["torso_neck"][1] - th[1]), -lean))
    layers = []

    def arm(U, F, E, angles):
        sh, fo = angles
        elbow = add(shoulder, rot(E, sh))
        return [(U, shoulder, sh), (F, elbow, fo)]

    def leg(T, S, K, angles):
        hp, sn = angles
        knee = add(hip, rot(K, hp))
        return [(T, hip, hp), (S, knee, sn)]

    layers += arm(fU, fF, fE, pose["far_arm"])
    layers += leg(fT, fS, fK, pose["far_leg"])
    layers += [(Piece(torso, th), hip, -lean)]
    layers += leg(nT, nS, nK, pose["near_leg"])
    layers += [(Piece(head, J["head_neck"]), neck, -lean * 0.4)]
    layers += arm(nU, nF, nE, pose["near_arm"])
    for piece, at, ang in layers:
        blit(canvas, piece, at, ang)
    return canvas
