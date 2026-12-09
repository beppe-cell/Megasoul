"""Authored material-ID texture for the Meshy player model (tools/meshy3d.py build).

Same scheme as tools/texdesign.py (id + mottle + dither, 4-tone ramps from the sprite palette, read by
prototipo/player3d.html), with anchors measured on the normalised Meshy model (Blender coordinates: z up, front -y,
character's right x < 0, 1 unit tall, feet on -0.5). The sculpt already carries the forms (lids, brows, nose,
mouth, hair locks, shirt folds); the texture only gives each part its colour and adds the sprite's pixel details
(dark sleepless eyes, stripe, logo, stains, seams).

Face: art/3d/player/meshy-face.png is the skin of the face seen from the front (1 px = 0.001, x from -0.2,
z from 0.5 down): a flood fill of the front depth map from the nose, stopped by depth jumps, cut at the fringe.
Reference: art/sprites/player/frames/src/bare/idle-front-1.png, armed/idle16-front-cutter.png.
"""
import os
import numpy as np
from PIL import Image
import texdesign as td
from texdesign import (HAIR, SKIN, SHIRT, TROUSERS, SHOES, STRIPE, LOGO, EYE, BAG, LINE, STAIN, SHINE, SHADOW,
                       MOUTH, HLINE, TLINE, SOLE, HAIRHI, FOLD, SOCKET, THI, _noise, _seg, _art_ids, EYE_ART)

U = td.U0                                  # one bake pixel in model units (no reshape on this model)
CUTTER, BLADE, BELT = 25, 26, 27
td.RAMPS.update({
    CUTTER: ('cutter', [(196, 54, 46), (150, 35, 36), (104, 26, 32), (62, 18, 28)]),     # red handle, as the sprite
    BLADE: ('blade', [(214, 208, 196), (170, 166, 160), (122, 120, 124), (80, 78, 88)]),
    BELT: ('belt', [(44, 36, 40), (30, 26, 31), (19, 14, 20), (12, 10, 18)]),
})
td.MOTTLE.update({CUTTER: 0.3, BELT: 0.4}); td.DITHER.update({CUTTER: 0.4, BELT: 0.5})
td.HEAD_Z = 0.15                           # mottle(): face texels are skin above this

# ---- anchors (normalised Meshy model)
NOSE_X = 0.012                             # face centre line (the head still looks a touch to its left)
EYES = ((-0.055, 0.263, True), (0.068, 0.263, False))   # centre x, z, mirrored art (character's right eye)
EYE_TOP = 2                                # first art row 2 px above the centre: lid line on the sculpted lid
BROWS = (((-0.085, 0.298), (-0.026, 0.290)), ((0.035, 0.290), (0.092, 0.305)))
MOUTH_Z, NOSE_Z = 0.195, 0.212
EARS = ((-0.136, 0.265), (0.132, 0.262))   # front view centres (x, z)
NAPE_Z = 0.195                             # hair ends here at the back and sides
COLLAR_Z = 0.150                           # top of the polo collar in front (under the chin)
STRIPE_Z = 0.035
HEM_Z, BELT_Z, SHOE_Z, SOLE_Z = -0.128, -0.150, -0.452, -0.488
SLEEVE_Z = 0.002
ARMS = {                                   # shoulder, elbow, wrist, hand (x, y, z)
    'R': ((-0.13, 0.03, 0.09), (-0.165, 0.01, -0.07), (-0.16, -0.05, -0.17), (-0.15, -0.08, -0.22)),
    'L': ((0.13, 0.04, 0.09), (0.155, 0.09, -0.07), (0.155, 0.11, -0.17), (0.155, 0.12, -0.22)),
}
JL = dict(hip_R=(-0.055, 0.037, -0.17), knee_R=(-0.060, -0.017, -0.33), hip_L=(0.055, 0.037, -0.17), knee_L=(0.095, 0.046, -0.33))
HAND_R, HAND_L = (-0.138, -0.050, -0.222), (0.155, 0.115, -0.228)   # fist centres
CUT_A, CUT_B = np.array([-0.200, 0.030, -0.165]), np.array([-0.035, -0.170, -0.312])   # butt, tip
FIST_T = (0.24, 0.58)                      # part of the cutter inside the fist
BLADE_T = 0.82

_MASK = None


def _face_mask():
    global _MASK
    if _MASK is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', '3d', 'player', 'meshy-face.png')
        _MASK = np.array(Image.open(p).convert('L')) > 127
    return _MASK


def _in_face(x, z):
    m = _face_mask(); H, W = m.shape
    c = np.floor((x + 0.2) / 0.001).astype(int); r = np.floor((0.5 - z) / 0.001).astype(int)
    ok = (c >= 0) & (c < W) & (r >= 0) & (r < H)
    out = np.zeros(len(x), bool); out[ok] = m[r[ok], c[ok]]
    return out


def _seg3(p, a, b):
    """Distance from points to segment a-b and the segment parameter."""
    a, b = np.asarray(a, float), np.asarray(b, float); ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1), t


ARM_AXIS = {                               # arm axes measured on the sculpt (circle fits of horizontal slices)
    'R': ((-0.115, -0.020, 0.070), (-0.132, -0.030, -0.040), (-0.132, -0.045, -0.120), HAND_R),
    'L': ((0.115, 0.110, 0.070), (0.133, 0.125, -0.040), (0.143, 0.117, -0.120), HAND_L),
}


def arm_axis(pos, nor, s):
    """Distance to the measured arm axis and how much the surface faces away from it (1 on the arm's own skin,
    negative on the flank that the arm touches)."""
    J = [np.asarray(q, float) for q in ARM_AXIS[s]]
    best = np.full(len(pos), np.inf); rad = np.zeros(len(pos))
    for a, b in zip(J[:-1], J[1:]):
        ab = b - a; t = np.clip(((pos - a) @ ab) / (ab @ ab), 0, 1)
        v = pos - (a + t[:, None] * ab); d = np.linalg.norm(v, axis=1); m = d < best
        best[m] = d[m]; rad[m] = ((v[m] / (d[m, None] + 1e-9)) * nor[m]).sum(1)
    return best, rad


def arm_dist(pos, s):
    J = ARMS[s]
    return np.min([_seg3(pos, J[i], J[i + 1])[0] for i in range(3)], 0)


# cutter axis measured on the sculpt (circle fits of slices across the old CUT_A-CUT_B axis): node, t on that
# axis, radius. Butt cap at t 0.07, handle tapering to the collar at 0.81, blade 0.82-1.
CUT_AXIS = ((-0.181, 0.019, -0.178, 0.075, 0.031), (-0.160, -0.008, -0.195, 0.21, 0.032),
            (-0.096, -0.093, -0.243, 0.60, 0.025), (-0.071, -0.133, -0.270, 0.78, 0.0245),
            (-0.060, -0.144, -0.279, 0.84, 0.013), (-0.038, -0.175, -0.301, 0.99, 0.005))


# shirt hem measured on the sculpt (underside of the hem lip, every 10 deg round the waist from the front,
# angle = atan2(x, -(y - 0.03))): low in front over the belly, high at the back. The belt is 0.017 below it.
HEM_TAB = np.array([-0.125, -0.125, -0.124, -0.125, -0.126, -0.124, -0.124, -0.125, -0.125, -0.128, -0.129,
                    -0.133, -0.136, -0.137, -0.140, -0.141, -0.143, -0.144, -0.147, -0.148, -0.147, -0.147,
                    -0.147, -0.146, -0.144, -0.141, -0.138, -0.133, -0.128, -0.128, -0.129, -0.126, -0.124,
                    -0.122, -0.122, -0.124])                       # from -180 to 170 deg


def hem_z(x, y):
    a = np.degrees(np.arctan2(x, -(y - 0.03)))
    return np.interp(a, np.arange(-180, 190, 10), np.r_[HEM_TAB, HEM_TAB[0]])


def cutter_mask(pos):
    """Samples on the cutter (handle or blade, not the fist wrapped round it), by distance to its measured axis."""
    best = np.full(len(pos), np.inf); tt = np.zeros(len(pos)); rr = np.zeros(len(pos))
    for (*a, ta, ra), (*b, tb, rb) in zip(CUT_AXIS[:-1], CUT_AXIS[1:]):
        a, b = np.array(a), np.array(b); ab = b - a; f = ((pos - a) @ ab) / (ab @ ab)
        lo = -0.02 / np.linalg.norm(ab) if ta == CUT_AXIS[0][3] else 0.0          # butt cap, blade tip
        f = np.clip(f, lo, 1.02 if tb == CUT_AXIS[-1][3] else 1.0); g = np.clip(f, 0, 1)
        d = np.linalg.norm(pos - (a + f[:, None] * ab), axis=1)
        m = d < best; best[m] = d[m]; tt[m] = (ta + g * (tb - ta))[m]; rr[m] = (ra + g * (rb - ra))[m]
    fist = (tt > FIST_T[0]) & (tt < FIST_T[1])
    return best < rr + np.where(fist, 0.003, 0.006), tt


def design(pos, nor):
    x, y, z = pos.T; nx, ny, nz = nor.T
    lab = np.full(len(pos), SHIRT)
    arm = np.zeros(len(pos), bool); darm = np.full(len(pos), np.inf)
    for sd in 'RL':                                       # the arm's own surface faces away from its axis; the flank
        d, rad = arm_axis(pos, nor, sd)                   # it touches faces towards it
        arm |= (z < 0.11) & (((d < np.where(z < 0.03, 0.064, 0.052)) & (rad > 0.15)) | (d < 0.030)); darm = np.minimum(darm, d)
    for h, sd in ((HAND_R, 'R'), (HAND_L, 'L')):                                              # fists, not the thigh they touch
        leg = _seg3(pos, JL[f'hip_{sd}'], JL[f'knee_{sd}'])[0]
        v = pos - np.array(h); dh = np.linalg.norm(v, axis=1)
        radh = ((v / (dh[:, None] + 1e-9)) * nor).sum(1)                                     # the thigh it touches faces it
        arm |= (dh < 0.085) & (dh / 0.052 < leg / 0.065) & ((radh > 0.0) | (dh < 0.035))
    cut, ct = cutter_mask(pos)
    arm &= ~cut
    head = (z > COLLAR_Z) & ~arm
    hem = hem_z(x, y); HZ, BZ = hem - 0.0015, hem - 0.015                                     # waist, measured
    legs = (z < HZ) & ~arm & ~cut

    # ---- trousers and shoes
    lab[legs] = TROUSERS
    lab[legs & (z < SHOE_Z)] = SHOES
    lab[legs & (z < SOLE_Z)] = SOLE
    lab[legs & (z >= SHOE_Z) & (z < SHOE_Z + U)] = TLINE                                   # hem on the shoe
    lab[legs & (z > BZ - 0.002) & (z < HZ)] = BELT                                   # belt
    lab[legs & (np.abs(z - BZ + 0.002) < 0.5 * U)] = TLINE
    front = ny < -0.3; back = ny > 0.3
    ax_ = np.abs(x)
    worn = legs & front & (z > SHOE_Z + 0.03) & (z < BZ - U) & (_noise(pos + 1.3, 30) > 0.68)
    lab[worn] = THI
    lab[legs & front & (z > -0.235) & (z < BZ - U) & (np.abs(x - 0.004) < 0.5 * U)] = TLINE   # fly
    for s in (-1, 1):                                                                       # front pockets
        lab[legs & front & (_seg(x * s, z, (0.072, BELT_Z - U), (0.098, -0.205)) < 0.5 * U)] = TLINE
    seam = legs & (np.abs(ny) < 0.12) & (nx * np.sign(x) > 0.7) & (z > SHOE_Z + U) & (z < BZ - U)
    lab[seam] = TLINE
    pock = legs & back & (ax_ > 0.025) & (ax_ < 0.085) & (z > -0.25) & (z < BZ - 0.012)
    lab[pock & ((np.abs(ax_ - 0.025) < 0.6 * U) | (np.abs(ax_ - 0.085) < 0.6 * U) | (np.abs(z + 0.25) < 0.6 * U)
                | (np.abs(z - BZ + 0.02) < 0.5 * U))] = TLINE
    lab[legs & (z < SHOE_Z) & (z > SOLE_Z) & (np.abs(z - (SHOE_Z - 0.014)) < 0.5 * U) & (ny < -0.5)] = SOLE   # toe cap

    # ---- shirt
    torso = ~arm & ~legs & ~head & ~cut
    lab[torso & (z < HZ + U)] = LINE                                                     # hem
    # sleeve hem: the sleeve stands off the arm (radius >= 0.045 round the axis, the bare arm <= 0.040)
    bare = arm & ((z < -0.03) | ((z < 0.03) & (darm < 0.0425)))
    lab[bare] = SKIN
    lab[arm & ~bare & (z < 0.03) & (darm < 0.0425 + 0.4 * U)] = LINE
    az = np.degrees(np.arctan2(x, -(y - 0.04)))                                             # 0 = front, torso axis
    lab[torso & (np.abs(z - STRIPE_Z) < U) & (np.abs(az) < 80)] = STRIPE                     # MEGA stripe
    logo = torso & front & (x > 0.040) & (x < 0.040 + 5 * U) & (z > STRIPE_Z + 3 * U) & (z < STRIPE_Z + 5.5 * U)
    lab[logo] = LOGO
    placket = torso & front & (np.abs(x - NOSE_X) < 1.0 * U) & (z > 0.07) & (z < 0.135)
    lab[placket] = LINE
    for bz in (0.118, 0.092):
        lab[torso & front & (np.abs(x - NOSE_X) < 0.6 * U) & (np.abs(z - bz) < 0.6 * U)] = LOGO   # buttons
    # collar: the sculpted flaps; a dark line under their edge and the throat skin in the V
    neck_r = np.hypot(x - 0.0, y - 0.02)
    throat = torso & (z > 0.115) & (neck_r < 0.075)                                          # neck inside the collar
    lab[throat] = SKIN
    sh = (lab == SHIRT) & ~(z > 0.12)
    blot = _noise(pos + 3.1, 18) * 0.7 + _noise(pos + 7.7, 45) * 0.3
    lab[sh & (blot > np.where(back, 0.70, 0.74))] = STAIN
    lab[sh & (blot > 0.68) & (blot <= np.where(back, 0.70, 0.74))] = FOLD


    # ---- cutter
    lab[cut] = CUTTER
    lab[cut & (ct > BLADE_T)] = BLADE
    lab[cut & (np.abs(ct - BLADE_T) < 0.012)] = LINE

    # ---- head: hair everywhere, then the face, ears and neck
    lab[head] = HAIR
    face = head & _in_face(x, z) & (ny < -0.15) & (y < -0.02)
    ear = np.zeros(len(pos), bool)
    for ex, ez in EARS:
        ear |= head & (np.hypot(x - ex, z - ez) < 0.028) & (np.abs(x) > 0.112) & (y > -0.10) & (y < 0.0)
    # cheeks and jaw seen from the side: skin from the face back to the ear, under the temple locks (as the side sprite)
    side = head & ~face & (np.abs(nx) > 0.35) & (y < 0.012 - 0.35 * (z - 0.20)) & (z < 0.282) & (np.hypot(x, y - 0.009) < 0.138)   # not the locks over it
    nape = head & (z < NAPE_Z) & ~face & (np.hypot(x, y - 0.02) < 0.085)                      # neck, not the lock tips
    lab[face | ear | side | nape] = SKIN
    # neck band (measured: neck r < 0.07 round (0, 0.02), polo collar 0.075..0.10, jaw > 0.10 in front)
    rn = np.hypot(x, y - 0.02); an = np.degrees(np.arctan2(x, -(y - 0.02)))
    zone = (z > 0.115) & (z < 0.20) & ~face & ~arm & ~cut & ~ear
    keep = (lab == HAIR) & (rn > 0.093) & (z > 0.185)                                         # lock tips at the nape
    neck = zone & (rn < 0.072)
    jaw = zone & (((np.abs(an) < 75) & (rn > 0.10) & (z > 0.14) & (nz < 0.3)) | ((nz < -0.3) & (z > 0.13) & (np.abs(an) < 110)))   # jaw and its underside, not the shoulders
    lab[zone & ~keep] = SHIRT
    jaw &= (z > 0.152) | (rn < 0.076)                                                        # lower: the collar flaps
    lab[neck | jaw] = SKIN
    lab[zone & ~keep & (nz > 0.35) & (rn > 0.06) & (z < 0.17)] = SHIRT                         # collar tops face up, the neck does not
    lab[ear & (np.hypot(x - np.where(x < 0, EARS[0][0], EARS[1][0]), z - np.where(x < 0, EARS[0][1], EARS[1][1]))
               < 0.010) & (np.abs(nx) > 0.5)] = SHADOW                                     # concha
    # hair sheen streaks from the crown
    hair = head & (lab == HAIR)
    cr = pos - np.array([0.01, 0.02, 0.50])
    az_h = np.arctan2(cr[:, 0], -cr[:, 1]) / (2 * np.pi)
    st = (az_h * 14 + 0.5 * _noise(pos + 5.5, 7)) % 1
    lab[hair & (np.hypot(cr[:, 0], cr[:, 1]) > 0.05) & (st < 0.11) & (z > 0.38) & (z < 0.47)] = HAIRHI
    # dark line along the fringe edge (skin texels touching hair, front)
    edge = face & ~_in_face(x, z + U)
    lab[edge] = SHADOW

    # ---- face: pixel art on the bake grid, front-facing skin only
    ff = face & (lab == SKIN) & (ny < -0.3)
    for ex, ez, mir in EYES:
        fx = np.round((x - ex) / U); fz = np.round((z - ez) / U)
        for r, row in enumerate(EYE_ART):
            for c, ch in enumerate(row):
                k = _art_ids(ch)
                if not k: continue
                dx = c - len(row) // 2
                if mir and ch != 'S': dx = -dx
                lab[ff & (fx == dx) & (fz == EYE_TOP - r)] = k
    for a, b in BROWS:                                                                      # brows: the sculpted ridge, one tone down
        lab[ff & (_seg(x, z, a, b) < 0.6 * U)] = SHADOW
    fx = np.round((x - NOSE_X) / U)
    fzm = np.round((z - MOUTH_Z) / U)
    lab[ff & (fzm == 0) & (fx >= -2) & (fx <= 2)] = MOUTH                                   # flat, tired mouth...
    lab[ff & (fzm == -1) & (fx == 3)] = MOUTH                                               # ...one corner sagging
    fzn = np.round((z - NOSE_Z) / U)
    lab[ff & (fzn == 0) & (fx >= 0) & (fx <= 1)] = SHADOW                                  # nostrils
    for bx, bz in ((9, 3), (10, 2), (9, 1), (10, 1)):                                       # scuffed cheek (screen right)
        lab[ff & (fx == bx) & (fzn == bz)] = SOCKET
    return lab


def mottle(pos, lab):
    return td.mottle(pos, lab)


id_png, albedo_png, ramps_json = td.id_png, td.albedo_png, td.ramps_json
