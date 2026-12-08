"""Authored material-ID texture for the 3D player (no sprite sampling, so no smears or seams).

Every texel gets a material id from rules on its 3D position and normal, laid out on the model's own anatomy
(anchors measured on art/3d/player/trellis-raw.glb, Blender coordinates: z up, front -y, character's right
x < 0, model 1 unit tall). The face is drawn as pixel art on the bake grid (1 px = 1 / PX model units), so
it stays crisp in the front views. Colours are 3-tone ramps from the player sprite palette (RAMPS); the
renderer (prototipo/player3d.html) picks the tone from the light.

Reference: art/sprites/player/frames/src/bare/idle-{front,right,back-a}-1.png.
"""
import json
import numpy as np
from PIL import Image

PX = 115.5                       # bake pixels per model unit (77 px per world unit, player 1.5 units tall)
U0 = 1 / PX
# rig3d reshapes the model after texturing (head scaled by HEAD_S about the neck, then everything by BODY_G to stay
# 1 unit tall); positions here are the pre-reshape ones, so one bake pixel is U0 / BODY_G (body), / HEAD_S more (head)
BODY_G, HEAD_S = 1.0, 1.0
U = U0


def set_reshape(g, s):
    global BODY_G, HEAD_S
    BODY_G, HEAD_S = g, s

# id: (name, [light, mid, shade, deep]) -- colours picked from the player sprites (art/palette/player.hex); the deep
# tone is where the sprite goes almost black: crevices, the far side of a form
RAMPS = {
    1: ('hair', [(92, 72, 72), (62, 48, 47), (50, 37, 39), (32, 24, 30)]),
    2: ('skin', [(195, 170, 143), (153, 126, 118), (129, 89, 93), (96, 63, 76)]),
    3: ('shirt', [(166, 37, 38), (126, 28, 32), (80, 23, 31), (50, 18, 28)]),
    4: ('trousers', [(40, 42, 52), (31, 35, 44), (27, 25, 30), (14, 12, 22)]),
    5: ('shoes', [(50, 37, 39), (32, 26, 31), (19, 11, 19), (12, 10, 18)]),
    8: ('stripe', [(221, 191, 93), (221, 191, 93), (176, 150, 72), (120, 95, 50)]),
    9: ('logo', [(195, 170, 143), (188, 164, 141), (153, 126, 118), (129, 89, 93)]),
    10: ('eye', [(27, 10, 21)] * 4),
    11: ('eye-bag', [(95, 71, 82), (85, 56, 72), (70, 40, 48), (55, 37, 48)]),
    12: ('shirt-line', [(80, 23, 31), (80, 23, 31), (62, 18, 26), (45, 15, 24)]),
    13: ('stain', [(110, 76, 84), (88, 60, 70), (70, 45, 55), (55, 35, 45)]),
    15: ('eye-shine', [(188, 164, 141), (153, 126, 118), (153, 126, 118), (129, 89, 93)]),
    16: ('skin-shadow', [(129, 89, 93), (110, 80, 84), (95, 63, 76), (70, 45, 58)]),
    17: ('mouth', [(95, 60, 66), (88, 52, 60), (70, 40, 48), (55, 32, 42)]),
    18: ('hair-line', [(50, 37, 39), (41, 30, 32), (32, 24, 30), (27, 20, 26)]),
    19: ('trousers-line', [(21, 19, 26), (15, 13, 18), (12, 11, 15), (10, 9, 13)]),
    20: ('sole', [(15, 13, 18), (12, 11, 15), (10, 9, 13), (10, 9, 13)]),
    21: ('hair-hi', [(130, 104, 96), (95, 74, 72), (70, 54, 52), (50, 37, 39)]),     # strands catching the light
    22: ('shirt-fold', [(126, 28, 32), (100, 26, 32), (70, 21, 29), (50, 18, 28)]),  # one tone under the shirt
    23: ('socket', [(85, 56, 72), (70, 40, 48), (55, 37, 48), (40, 26, 38)]),        # sleepless eye sockets
    24: ('trousers-hi', [(48, 50, 60), (40, 42, 52), (31, 35, 44), (25, 25, 30)]),    # worn fabric on thighs and knees
}
# painterly mottle per material (0 = flat): shifts the light, so tone borders wander and the surface looks hand painted
DITHER = {1: 1.0, 2: 0.6, 3: 1.0, 4: 1.0, 5: 0.8, 13: 0.8, 16: 0.5, 21: 1.0, 22: 1.0, 24: 1.0}   # Bayer strength per material
MOTTLE = {1: 1.0, 2: 0.45, 3: 0.9, 4: 0.8, 5: 0.6, 13: 0.6, 16: 0.5, 21: 0.8, 22: 0.7, 24: 0.8}
HAIR, SKIN, SHIRT, TROUSERS, SHOES = 1, 2, 3, 4, 5
STRIPE, LOGO, EYE, BAG, LINE, STAIN, SHINE, SHADOW, MOUTH, HLINE, TLINE, SOLE = 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20
HAIRHI, FOLD, SOCKET, THI = 21, 22, 23, 24

# anatomy anchors (model units)
FX = 0.0                         # face centre line (rig3d.symmetrize_head moves it to x = 0)
HEAD_Z, CHIN, EYE_Z = 0.19, 0.200, 0.320      # eyes at mid-head, as the sprite (57% down)
HAIRLINE = 0.388                 # fringe base (sprite: 46% down the head); lock tips hang below it
EAR_Y, EAR_Z = -0.012, 0.272     # ear centre (front-back, height)
COLLAR_Z, STRIPE_Z, HEM_Z, SLEEVE_Z, SHOE_Z, SOLE_Z = 0.163, 0.030, -0.165, -0.010, -0.445, -0.488

# pixel-art eye, rows from top (dz = +1 .. -3), columns dx = -2 .. +1 for the eye on screen right;
# mirrored for the other eye except the shine, which stays on the light side (screen left).
EYE_ART = [                      # sleepless eyes, as the sprite: dark pools under a heavy lid, outer corner drooping
    '.sssss...',                 # columns dx -4..+4 for the eye on screen right (outer corner on the right)
    'sLLLLLLs.',
    'sDDSDDDLs',
    '.BDDDDBLs',
    '.BBBBBBBb',
    '..bBBBBb.',
    '...bbbb..',
]
EYE_DX = 8                       # half distance between the eyes, px
EYE_TOP = 1                      # dz of the first art row


def _art_ids(ch):
    return {'D': EYE, 'L': EYE, 'S': SHINE, 'B': BAG, 'b': SHADOW, 's': SOCKET}.get(ch, 0)


def _hash(p):
    """Deterministic 3D value noise in [0, 1)."""
    h = np.sin(p @ np.array([127.1, 311.7, 74.7])) * 43758.5453
    return h - np.floor(h)


def _noise(p, f):
    """Smooth value noise at frequency f (trilinear)."""
    q = p * f; i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out = out + w * _hash(i + np.array([dx, dy, dz]))
    return out


FIST_Z = -0.195                  # fist centre height (rig3d.arm_sdf)


def _seg(px, pz, a, b):
    """Distance in the x-z plane from texels to segment a-b."""
    a, b = np.array(a), np.array(b); ab = b - a
    t = np.clip(((px - a[0]) * ab[0] + (pz - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    return np.hypot(px - a[0] - t * ab[0], pz - a[1] - t * ab[1])


def design(pos, nor, part):
    """pos, nor: (N,3) texel positions/normals; part: (N,) 0 body, 1/2 right/left arm, 3 ears, 4 nose. Returns ids (N,)."""
    U = U0 / BODY_G
    x, y, z = pos.T; nx, ny, nz = nor.T
    arm = (part == 1) | (part == 2); ears = part == 3
    lab = np.full(len(pos), SHIRT)
    head = (z > HEAD_Z) & ~arm & ~ears & (part != 4)
    legs = (z < HEM_Z) & ~arm

    # ---- body
    lab[legs] = TROUSERS
    lab[legs & (z < SHOE_Z)] = SHOES
    lab[legs & (z < SOLE_Z)] = SOLE
    lab[legs & (z >= SHOE_Z) & (z < SHOE_Z + U)] = TLINE                                    # trouser hem on the shoe
    lab[legs & (z > -0.24) & (np.abs(x) < 0.5 * U) & (ny < -0.3)] = TLINE                    # fly seam
    ax_ = np.abs(x); back = ny > 0.3; frontl = ny < -0.3
    worn = legs & frontl & (z > SHOE_Z + 0.03) & (_noise(pos + 1.3, 30) > 0.62)               # worn patches on thighs and knees
    lab[worn] = THI
    lab[legs & frontl & (_seg(ax_, z, (0.085, -0.170), (0.103, -0.215)) < 0.5 * U)] = TLINE  # front pockets
    lab[legs & frontl & (np.abs(z + 0.335 + 0.006 * np.sin(x * 260)) < 0.5 * U) & (np.abs(ax_ - 0.072) < 0.022)] = TLINE  # knee crease
    lab[legs & frontl & (np.abs(z + 0.42) < 0.5 * U) & (np.abs(ax_ - 0.07) < 0.012)] = TLINE                            # break over the shoe
    seam = legs & (np.abs(ny) < 0.10) & (nx * np.sign(x) > 0.7) & (z > SHOE_Z + U)           # outer side seam
    lab[seam] = TLINE
    pock = legs & back & (ax_ > 0.025) & (ax_ < 0.085) & (z > -0.255) & (z < -0.172)          # back pockets
    lab[pock & ((np.abs(ax_ - 0.025) < 0.6 * U) | (np.abs(ax_ - 0.085) < 0.6 * U) | (np.abs(z + 0.255) < 0.6 * U)
                | (np.abs(z + 0.185) < 0.5 * U))] = TLINE
    lab[legs & (z < SHOE_Z) & (z > SOLE_Z) & (np.abs(z - (SHOE_Z - 0.012)) < 0.5 * U) & (ny < -0.5)] = SOLE                    # toe cap
    torso = ~arm & ~legs & ~head
    lab[torso & (z >= HEM_Z) & (z < HEM_Z + U)] = LINE                                      # shirt hem
    # arms: short sleeves with a hem, then skin
    lab[arm & (z < SLEEVE_Z)] = SKIN
    lab[arm & (z >= SLEEVE_Z) & (z < SLEEVE_Z + U)] = LINE
    lab[arm & (z >= SLEEVE_Z + U) & (z < SLEEVE_Z + 2 * U) & (ny > 0.2)] = FOLD               # sleeve hem turn-up, back
    fist = arm & (z < FIST_Z + 0.022)
    knuck = fist & (ny < -0.35) & (z > FIST_Z - 0.030)                                        # curled fingers facing forward
    lab[knuck & np.isin(np.round((z - FIST_Z) / U), (4, 1, -2))] = SHADOW
    lab[fist & (x * np.sign(x) < 0.137) & (ny < 0.0) & (np.abs(z - FIST_Z - 0.012) < 0.5 * U)] = SHADOW   # thumb crease
    lab[arm & (z < FIST_Z + 0.03) & (z > FIST_Z + 0.022) & (ny > 0.3)] = SHADOW              # wrist crease, back
    lab[ears] = SKIN
    nose = part == 4
    lab[nose] = SKIN
    lab[nose & (nx > 0.35)] = SHADOW                                                          # nose, shadow side (screen right)
    lab[ears & (np.abs(nx) > 0.6) & (np.abs(z - EAR_Z) < 0.012) & (np.abs(y - EAR_Y) < 0.008)] = SHADOW   # concha
    # polo collar: ring round the neck, V-shaped flaps in front, placket with two buttons
    dxf = np.abs(x - FX)
    front = ny < -0.25
    edge = np.where(front, COLLAR_Z - 0.032 * np.clip(1 - dxf / 0.07, 0, 1), COLLAR_Z)         # lower edge of the collar
    collar = torso & (z >= edge)
    lab[collar & (z < edge + U)] = LINE
    throat = collar & front & (dxf < 0.022 * np.clip((z - edge) / 0.03, 0, 1)) & (z > COLLAR_Z - 0.02)
    lab[throat] = SKIN
    placket = torso & front & (dxf < 1.0 * U) & (z > 0.075) & (z < edge.min() + 0.01)
    lab[placket] = LINE
    for bz in (0.118, 0.090):
        lab[torso & front & (dxf < 0.6 * U) & (np.abs(z - bz) < 0.6 * U)] = LOGO              # buttons
    # stripe across chest and flanks (not the back, as in the back sprite)
    az = np.degrees(np.arctan2(x, -(y - 0.025)))                                             # 0 = front, torso axis
    lab[torso & (np.abs(z - STRIPE_Z) < U) & (np.abs(az) < 80)] = STRIPE
    # logo on the character's left chest (screen right in the front view)
    logo = torso & front & (x > FX + 0.035) & (x < FX + 0.035 + 5 * U) & (z > STRIPE_Z + 3 * U) & (z < STRIPE_Z + 5 * U)
    lab[logo] = LOGO
    # folds: from the armpits across the chest and the back, and a soft wave above the hem
    for sg in (-1, 1):
        lab[torso & (lab == SHIRT) & (_seg(x, z, (sg * 0.098, 0.085), (sg * 0.062, 0.045)) < 0.5 * U)] = FOLD
        lab[torso & (lab == SHIRT) & (_seg(x, z, (sg * 0.100, 0.000), (sg * 0.070, -0.030)) < 0.5 * U)] = FOLD
    wave = np.abs(z + 0.128 + 0.007 * np.sin(x * 70)) < 0.5 * U
    lab[torso & (lab == SHIRT) & wave & (np.abs(x) < 0.08)] = FOLD
    lab[torso & (lab == SHIRT) & back & (_seg(x, z, (0.0, 0.10), (0.012, 0.02)) < 0.5 * U)] = FOLD
    lab[arm & (lab == SHIRT) & (_seg(np.abs(x), z, (0.120, 0.060), (0.135, 0.020)) < 0.5 * U) & (ny < 0)] = FOLD
    # grime: soft blots on the shirt, like the sprite (bigger on the back)
    sh = (lab == SHIRT) & ~collar
    blot = _noise(pos + 3.1, 18) * 0.7 + _noise(pos + 7.7, 45) * 0.3
    lab[sh & (blot > np.where(back, 0.68, 0.72))] = STAIN
    lab[sh & (blot > 0.66) & (blot <= np.where(back, 0.68, 0.72))] = FOLD                    # dirty rim round each blot

    # ---- head (pixel art on the head grid: the head is scaled up after texturing)
    U = U0 / (BODY_G * HEAD_S)
    hx = x - FX
    fx = np.round(hx / U)
    lab[head] = HAIR
    # face front: fringe of 7 px locks, tips 2 px below the base, rising towards the temples
    face_front = head & (ny < -0.25) & (np.abs(hx) < 0.105)
    sweep = fx + 0.6 * np.round((z - HAIRLINE) / U)                                           # locks slant, combed to one side
    lock = np.abs(((sweep + 3.5) % 7) - 3.5) / 3.5                                            # 0 at lock centre, 1 at gap
    hairline = (HAIRLINE - (1 - lock) * 2.2 * U - 0.03 * (np.abs(hx) / 0.105) ** 2
                - 0.016 * np.clip(hx / 0.105, -1, 1))                                             # combed across: lower on screen right
    skin_face = face_front & (z < hairline)
    # head sides: hairline drops from the temple to the ear; cheeks and jaw are skin, behind the ear is hair
    # (as the side sprite: temple and cheek are skin from the fringe back to the ear, hair over and behind the ear)
    t = np.clip((y - (-0.095)) / (EAR_Y + 0.012 - (-0.095)), 0, 1)
    side_line = (HAIRLINE - 0.022) * (1 - t) + (EAR_Z + 0.032) * t
    side_skin = head & ~face_front & (y < EAR_Y + 0.012) & (z < side_line)
    lab[skin_face | side_skin] = SKIN
    lab[head & (z < CHIN + 0.01) & (y < 0.0)] = SKIN                                         # under the chin, neck
    nape = head & (y > 0.03) & (z < 0.204)                                                   # back of the neck: the collar, as in the back sprite
    lab[nape] = SHIRT
    lab[nape & (z >= 0.204 - U)] = LINE
    # ears
    ear = head & (np.abs(nx) > 0.55) & (np.abs(z - EAR_Z) < 0.024) & (np.abs(y - EAR_Y) < 0.022)
    lab[ear] = SKIN
    lab[ear & (np.abs(z - EAR_Z) < 0.5 * U) & (np.abs(y - EAR_Y) < 0.012)] = SHADOW
    # dark line under the fringe and between the locks
    fringe = face_front & (z >= hairline) & (z < hairline + 0.03)
    lab[fringe & (((sweep + 3.5) % 7) < 0.6)] = HLINE
    lab[face_front & (z >= hairline - 0.5 * U) & (z < hairline + 0.5 * U)] = HLINE
    skin_face = skin_face & (z < hairline - 0.5 * U)
    # strands: light and dark streaks combed from the crown, warped by noise
    hair = head & (lab == HAIR)
    cr = pos - np.array([0.0, 0.035, 0.50])
    az_h = np.arctan2(cr[:, 0], -cr[:, 1]) / (2 * np.pi)
    st = (az_h * 14 + 0.5 * _noise(pos + 5.5, 7)) % 1
    off_crown = np.hypot(cr[:, 0], cr[:, 1]) > 0.05                                           # no pinwheel at the crown
    lab[hair & off_crown & (st < 0.11) & (z > np.where(y > 0.02, 0.41, 0.37)) & (z < 0.47)] = HAIRHI                    # soft sheen streaks

    # ---- face, pixel art on the bake grid (front-facing texels only)
    ff = skin_face & (ny < -0.2)
    fz = np.round((z - EYE_Z) / U)
    for sgn in (-1, 1):                                                                       # screen left / right eye
        for r, row in enumerate(EYE_ART):
            for c, ch in enumerate(row):
                k = _art_ids(ch)
                if not k: continue
                dx = c - len(row) // 2
                if sgn < 0 and ch != 'S': dx = -dx                                            # mirror (shine stays on the light side)
                lab[ff & (fx == sgn * EYE_DX + dx) & (fz == EYE_TOP - r)] = k
    lab[ff & np.isin(fz, (-6, -7)) & (fx == 1)] = SHADOW                                     # nose, shadow side
    lab[ff & (fz == -7) & (fx == 2)] = SHADOW
    lab[ff & (fz == -10) & (fx >= -2) & (fx <= 1)] = MOUTH                                    # flat, tired mouth...
    lab[ff & (fz == -11) & (fx == 2)] = MOUTH                                                 # ...one corner sagging
    for bx, bz in ((10, -6), (11, -7), (10, -8), (11, -8)):                                   # scuffed cheek (screen right)
        lab[ff & (fx == bx) & (fz == bz)] = SOCKET

    return lab


def mottle(pos, lab):
    """Per-texel light offset in [0, 1] (0.5 = none): soft blotches, a fine grain and, on the hair, streaks along
    the strands from the crown."""
    n = 0.55 * _noise(pos + 0.7, 14) + 0.30 * _noise(pos + 4.2, 36) + 0.15 * _hash(pos * 517.0)
    cr = pos - np.array([0.0, 0.035, 0.50])
    az = np.arctan2(cr[:, 0], -cr[:, 1]) / (2 * np.pi)
    streak = 0.5 + 0.5 * np.sin(2 * np.pi * (az * 22 + 1.0 * _noise(pos + 9.1, 6)))
    hair = np.isin(lab, (1, 21))
    n = np.where(hair, 0.5 * streak + 0.5 * _noise(pos + 2.2, 10), n)
    amp = np.zeros(len(lab))
    for k, a in MOTTLE.items(): amp[lab == k] = a
    face = (pos[:, 2] > HEAD_Z) & np.isin(lab, (2, 16))
    amp[face] = 0.12                                                   # the sprite face is smooth...
    dith = np.zeros(len(lab))
    for k, a in DITHER.items(): dith[lab == k] = a
    dith[face] = 0                                                     # ...never dithered...
    return np.clip(0.5 + amp * (n - 0.5) * 1.8 + 0.28 * face, 0, 1), dith   # ...and lit: lifted towards the light tone


def id_png(ids, mot=None, dith=None):
    """Red: id * 8 + 4 (ids up to 31; the shader reads floor(v * 255 / 8)); green: mottle (128 = none);
    blue: dither strength (0..255)."""
    r = (ids.astype(int) * 8 + 4).clip(0, 255).astype(np.uint8)
    g = np.full_like(r, 128) if mot is None else (mot * 255).round().clip(0, 255).astype(np.uint8)
    b = np.full_like(r, 255) if dith is None else (dith * 255).round().clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], -1))


def albedo_png(ids):
    lut = np.zeros((256, 3), np.uint8)
    for k, (_, ramp) in RAMPS.items(): lut[k] = ramp[1]
    return Image.fromarray(lut[ids])


def ramps_json(path):
    json.dump({'encoding': 'id8+mottle+dither', **{str(k): {'name': n, 'ramp': r} for k, (n, r) in RAMPS.items()}}, open(path, 'w'), indent=1)
