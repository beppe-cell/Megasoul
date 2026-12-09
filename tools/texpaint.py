"""Hand-painted colour texture for the Meshy player model (tools/meshy3d.py paint): smooth albedo, no pixel art.

Regions come from tools/texmeshy.py (same anchors, thinner seams); colours follow the player sprite
(art/sprites/player/frames/src/bare/idle-front-1.png): pale tired skin, dark sleepless eyes, brown hair,
MEGA red polo with the yellow stripe and the cream logo, navy trousers, dark shoes, red cutter.
Every colour is an sRGB albedo; soft gradients (eye bags, flush, lips, hair roots, fabric wear, stains) are
painted from smooth fields on the 3D position, so they cross UV seams without breaks.
"""
import numpy as np
import texmeshy as tm
from texdesign import (HAIR, SKIN, SHIRT, TROUSERS, SHOES, STRIPE, LOGO, LINE, STAIN, SHADOW, HLINE, TLINE, SOLE,
                       HAIRHI, FOLD, THI, EYE, BAG, SHINE, SOCKET, MOUTH, _noise, _seg)

C = {   # base albedo (sRGB)
    'hair': (76, 58, 54), 'hair_dark': (44, 33, 33), 'hair_hi': (112, 88, 78),
    'skin': (204, 172, 152), 'skin_tired': (150, 112, 118), 'flush': (196, 128, 120), 'lip': (150, 96, 98),
    'sclera': (206, 194, 186), 'iris': (66, 44, 40), 'pupil': (20, 14, 16), 'lash': (40, 28, 30),
    'shirt': (158, 30, 34), 'shirt_seam': (96, 20, 26), 'stain': (104, 70, 70), 'stripe': (224, 190, 78),
    'logo': (216, 198, 162), 'logo_ink': (158, 30, 34),
    'trousers': (40, 44, 58), 'worn': (62, 66, 80), 'tseam': (24, 26, 36), 'belt': (34, 28, 30), 'buckle': (150, 148, 150),
    'shoe': (58, 44, 42), 'sole': (28, 24, 26),
    'cutter': (194, 44, 38), 'blade': (188, 190, 194), 'grip': (58, 52, 56),
}
ROUGH = {'hair': 0.55, 'skin': 0.6, 'cloth': 0.85, 'trousers': 0.9, 'shoe': 0.5, 'cutter': 0.35, 'blade': 0.25}


def _c(name):
    return np.array(C[name], float)


def _mix(col, mask, name, k=1.0):
    """Blend texels towards a colour by mask * k (mask in 0..1, bool or float)."""
    w = (np.asarray(mask, float) * k)[:, None]
    col[:] = col * (1 - w) + _c(name) * w


def _sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def _lock_tips(pos, nor, cand):
    """Fringe lock tips hanging inside the face outline: they stand in front of the forehead seen in the gaps
    between them. Per height, the deepest surface within +-0.02 in x is the forehead; 4 mm in front of it is hair."""
    from scipy import ndimage
    x, y, z = pos.T
    f = cand & tm._in_face(x, z) & (nor[:, 1] < -0.15) & (z > 0.235) & (z < 0.30) & (np.abs(x - tm.NOSE_X) < 0.09)
    B = lambda x, z: np.stack([np.ones(len(x)), x, x ** 2, z, z ** 2, x * z], 1)
    y = y - B(x, z) @ np.linalg.lstsq(B(x[f], z[f]), y[f], rcond=None)[0]   # depth off the forehead fit (x curvature out)
    brow = np.min([_seg(x, z, a, b) for a, b in tm.BROWS], 0) < 0.012
    m = cand & tm._in_face(x, z) & (nor[:, 1] < -0.15) & (z > 0.295) & ~brow
    if not m.any(): return m
    xi = np.clip(((x + 0.2) / 0.002).astype(int), 0, 199); zi = np.clip(((z - 0.29) / 0.002).astype(int), 0, 59)
    G = np.full((60, 200), -9.0); np.maximum.at(G, (zi[m], xi[m]), y[m])                   # deepest surface per cell
    S = np.zeros((60, 200)); C = np.zeros((60, 200))
    np.add.at(S, (zi[m], xi[m]), y[m]); np.add.at(C, (zi[m], xi[m]), 1)
    mean = np.where(C > 0, S / np.maximum(C, 1), 9.0)
    F = ndimage.maximum_filter(G, size=(3, 21))                                              # forehead seen in the gaps
    T = (C > 0) & (mean < F - 0.005)
    T = ndimage.binary_closing(ndimage.binary_opening(T, iterations=1), iterations=2)          # whole tips, no specks
    out = np.zeros(len(x), bool); out[m] = T[zi[m], xi[m]]
    return out


# region classes: the colour areas, snapped to the sculpt by meshy3d.refine
K_HAIR, K_SKIN, K_SHIRT, K_TROUSERS, K_BELT, K_SHOES, K_SOLE, K_CUTTER, K_BLADE = range(9)
KN = 9


def classes(pos, nor, flood=None):
    """Rule-based region class per sample (before snapping to the sculpt)."""
    tm.U = 0.0035
    lab = tm.design(pos, nor)
    x, y, z = pos.T; ny = nor[:, 1]
    head = z > tm.COLLAR_Z
    face_px = np.isin(lab, (EYE, BAG, SHINE, SOCKET, MOUTH))
    skin = (lab == SKIN) | face_px | ((lab == SHADOW) & head) | ((lab == HLINE) & head & tm._in_face(x, z))
    if flood is not None:
        skin &= ~(head & tm._in_face(x, z) & (ny < -0.15) & (y < -0.02) & ~flood & (z > 0.28))
    k = np.full(len(pos), K_SHIRT)
    k[np.isin(lab, (TROUSERS, THI, TLINE))] = K_TROUSERS
    k[lab == tm.BELT] = K_BELT
    k[lab == SHOES] = K_SHOES
    k[lab == SOLE] = K_SOLE
    k[np.isin(lab, (HAIR, HAIRHI, HLINE)) | (head & ~skin & ~np.isin(lab, (SHIRT, LINE, FOLD, STAIN)))] = K_HAIR
    k[skin] = K_SKIN
    cut = np.isin(lab, (tm.CUTTER, tm.BLADE)) | ((lab == LINE) & tm.cutter_mask(pos)[0])
    k[cut] = K_CUTTER
    k[lab == tm.BLADE] = K_BLADE
    return k


def paint(pos, nor, cls, cav=None):
    """cls: region class per texel (classes(), snapped to the sculpt); cav: per texel curvature cavity in -1..1
    (+ = groove). Returns (N,3) sRGB albedo, (N,) roughness, (N,) metallic."""
    tm.U = 0.0035                                    # thin seams at this resolution
    lab = tm.design(pos, nor)
    x, y, z = pos.T; nx, ny, nz = nor.T
    n1 = _noise(pos + 0.7, 40); n2 = _noise(pos + 4.2, 120); n3 = _noise(pos + 9.9, 9)
    skin, hair = cls == K_SKIN, cls == K_HAIR
    col = np.zeros((len(pos), 3)); rough = np.full(len(pos), ROUGH['cloth']); metal = np.zeros(len(pos))

    # ---- skin: pale, greyish, a touch of flush on nose, ears and cheeks
    col[skin] = _c('skin') * (0.97 + 0.06 * n1[skin, None])
    rough[skin] = ROUGH['skin']
    face = skin & tm._in_face(x, z) & (ny < -0.15)
    for ex, ez, _ in tm.EYES:
        g = np.exp(-(((x - ex) / 0.030) ** 2 + ((z - ez - 0.010) / 0.014) ** 2))   # sockets: whole eye area greyed
        _mix(col, skin * g, 'skin_tired', 0.45)
        bag = np.exp(-(((x - ex) / 0.030) ** 2 + ((z - ez + 0.013) / 0.010) ** 2))  # dark bags under the eye
        _mix(col, skin * bag, 'skin_tired', 0.75)
        ch = np.exp(-(((x - ex * 1.15) / 0.03) ** 2 + ((z - 0.215) / 0.02) ** 2))  # cheeks
        _mix(col, face * ch, 'flush', 0.18)
    nose = np.exp(-(((x - tm.NOSE_X) / 0.014) ** 2 + ((z - 0.218) / 0.012) ** 2))
    _mix(col, face * nose, 'flush', 0.35)
    ears = np.zeros(len(pos))
    for ex, ez in tm.EARS:
        ears = np.maximum(ears, np.exp(-((x - ex) ** 2 + (z - ez) ** 2) / 0.025 ** 2))
    _mix(col, skin * ears * (np.abs(x) > 0.11), 'flush', 0.35)
    # lips: thin dark line, soft lower lip
    lip = np.exp(-(((x - tm.NOSE_X) / 0.022) ** 2)) * np.exp(-((z - tm.MOUTH_Z) / 0.0028) ** 2)
    _mix(col, face * lip, 'lip', 0.9)
    low = np.exp(-(((x - tm.NOSE_X) / 0.018) ** 2 + ((z - tm.MOUTH_Z + 0.008) / 0.005) ** 2))
    _mix(col, face * low, 'flush', 0.3)
    # brows: soft hair strokes on the sculpted ridge
    for a, b in tm.BROWS:
        d = _seg(x, z, a, b); t = np.clip((x - a[0]) / (b[0] - a[0]), 0, 1)
        _mix(col, face * (1 - _sm(0.002, 0.0045, d)) * (0.5 + 0.5 * np.sin(np.pi * t)), 'hair', 0.85)
    # eyes: half-closed, the lid low over a dark iris; lash line on the lid
    for ex, ez, _ in tm.EYES:
        e = ((x - ex) / 0.026) ** 2 + ((z - ez + 0.002) / 0.0075) ** 2
        inside = face * (1 - _sm(0.8, 1.0, e))
        _mix(col, inside, 'sclera', 1.0)
        ir = np.hypot(x - ex - 0.002, (z - ez + 0.003) * 1.1)
        _mix(col, inside * (1 - _sm(0.009, 0.011, ir)), 'iris', 1.0)
        _mix(col, inside * (1 - _sm(0.004, 0.005, ir)), 'pupil', 1.0)
        lid = face * np.exp(-((z - (ez + 0.0055 - 0.004 * ((x - ex) / 0.026) ** 2)) / 0.0022) ** 2) * (e < 1.6)
        _mix(col, lid, 'lash', 0.95)
        _mix(col, face * (1 - _sm(0.9, 1.25, e)) * (z < ez - 0.004), 'skin_tired', 0.5)   # lower rim

    # ---- hair: dark roots, strands, lighter crown sheen
    hc = _c('hair') * (0.85 + 0.3 * n2[:, None]) * (0.9 + 0.2 * n3[:, None])
    col[hair] = hc[hair]
    cr = pos - np.array([0.01, 0.02, 0.50])
    az = np.arctan2(cr[:, 0], -cr[:, 1])
    strand = 0.5 + 0.5 * np.sin(az * 46 + 6 * n3)
    _mix(col, hair * strand * _sm(0.36, 0.46, z), 'hair_hi', 0.35)
    _mix(col, hair * (1 - _sm(0.20, 0.30, z)) * (y > 0), 'hair_dark', 0.35)
    rough[hair] = ROUGH['hair']

    # ---- shirt
    cut = np.isin(cls, (K_CUTTER, K_BLADE))
    shirt = cls == K_SHIRT
    col[shirt] = _c('shirt') * (0.93 + 0.1 * n2[shirt, None])
    blot = _noise(pos + 3.1, 18) * 0.7 + _noise(pos + 7.7, 45) * 0.3
    _mix(col, shirt * _sm(0.70, 0.80, blot) * (z < 0.13), 'stain', 0.45)
    _mix(col, (lab == LINE) & shirt, 'shirt_seam', 0.8)
    az_t = np.degrees(np.arctan2(x, -(y - 0.04)))
    stripe = shirt & (np.abs(z - tm.STRIPE_Z) < 0.0085) & (np.abs(az_t) < 80)
    col[stripe] = _c('stripe') * (0.95 + 0.08 * n2[stripe, None])
    _mix(col, shirt & (np.abs(np.abs(z - tm.STRIPE_Z) - 0.0085) < 0.0012) & (np.abs(az_t) < 80), 'shirt_seam', 0.6)
    logo = shirt & (ny < -0.3) & (x > 0.040) & (x < 0.083) & (z > tm.STRIPE_Z + 0.02) & (z < tm.STRIPE_Z + 0.046)
    col[logo] = _c('logo')
    ink = logo & (np.abs(z - tm.STRIPE_Z - 0.033) < 0.0045) & (np.abs(x - 0.0615) < 0.016)     # red bar of the badge
    col[ink] = _c('logo_ink')
    for bz in (0.118, 0.092):
        col[shirt & (ny < -0.3) & (np.hypot(x - tm.NOSE_X, z - bz) < 0.0045)] = _c('logo')

    # ---- trousers, belt, shoes
    tr = cls == K_TROUSERS
    col[tr] = _c('trousers') * (0.92 + 0.14 * n2[tr, None])
    _mix(col, tr * _sm(0.55, 0.8, _noise(pos + 1.3, 22)) * (ny < 0), 'worn', 0.6)            # worn thighs and knees
    _mix(col, tr & (lab == TLINE), 'tseam', 0.85)
    rough[tr] = ROUGH['trousers']
    belt = cls == K_BELT
    col[belt] = _c('belt'); rough[belt] = 0.5
    buckle = belt & (np.abs(x - 0.004) < 0.014) & (ny < -0.4)
    col[buckle] = _c('buckle'); metal[buckle] = 1; rough[buckle] = 0.35
    sh = cls == K_SHOES
    col[sh] = _c('shoe') * (0.9 + 0.2 * n1[sh, None]); rough[sh] = ROUGH['shoe']
    so = cls == K_SOLE
    col[so] = _c('sole'); rough[so] = 0.8

    # ---- cutter
    cu = cls == K_CUTTER
    col[cu] = _c('cutter'); rough[cu] = ROUGH['cutter']
    bl = cls == K_BLADE
    col[bl] = _c('blade'); rough[bl] = ROUGH['blade']; metal[bl] = 1
    col[(lab == LINE) & cu] = _c('grip')

    left = col.sum(1) == 0
    col[left] = _c('shirt')
    if cav is not None:                                                                       # the sculpt's reliefs:
        col *= (1 - 0.28 * np.clip(cav, 0, 1) + 0.08 * np.clip(-cav, 0, 1))[:, None]          # grooves dark, ridges lit
    return np.clip(col, 0, 255), rough, metal
