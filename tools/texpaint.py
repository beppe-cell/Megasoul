"""Hand-painted colour texture for the Meshy player model (tools/meshy3d.py paint): smooth albedo, no pixel art.

Regions come from tools/texmeshy.py (same anchors, thinner seams); colours follow the player sprite
(art/sprites/player/frames/src/bare/idle-front-1.png): pale tired skin, dark sleepless eyes, brown hair,
MEGA red polo with the yellow stripe and the cream logo, navy trousers, dark shoes, red cutter.
Every colour is an sRGB albedo; soft gradients (eye bags, flush, lips, hair roots, fabric wear, stains) are
painted from smooth fields on the 3D position, so they cross UV seams without breaks.
The face (eyes, lids, bags, brows, mouth) is a front decal measured on the sculpt (tools/faceart.py). The head
borders are geometric: fringe and temple locks by depth over a fitted forehead / temple (with hysteresis down to the
lock tips), side hairline, jaw underside, and the collar cut (collar()) applied per texel for a smooth line.
"""
import numpy as np
import texmeshy as tm
import faceart
from texdesign import (HAIR, SKIN, SHIRT, TROUSERS, SHOES, STRIPE, LOGO, LINE, STAIN, SHADOW, HLINE, TLINE, SOLE,
                       HAIRHI, FOLD, THI, EYE, BAG, SHINE, SOCKET, MOUTH, _noise, _seg)

C = {   # base albedo (sRGB)
    'hair': (76, 58, 54), 'hair_dark': (44, 33, 33), 'hair_hi': (112, 88, 78),
    'skin': (200, 178, 158), 'skin_tired': (150, 112, 118), 'flush': (196, 128, 120), 'lip': (150, 96, 98),
    'sclera': (206, 194, 186), 'iris': (66, 44, 40), 'pupil': (20, 14, 16), 'lash': (40, 28, 30),
    'shirt': (158, 30, 34), 'shirt_seam': (96, 20, 26), 'stain': (104, 70, 70), 'stripe': (224, 190, 78),
    'logo': (216, 198, 162), 'logo_ink': (158, 30, 34),
    'trousers': (40, 44, 58), 'worn': (62, 66, 80), 'tseam': (24, 26, 36), 'belt': (34, 28, 30), 'buckle': (150, 148, 150),
    'shoe': (58, 44, 42), 'sole': (28, 24, 26),
    'cutter': (194, 44, 38), 'blade': (188, 190, 194), 'grip': (58, 52, 56),
}
HAIRLINE = (0.362, 3.2)                             # under the fringe: z = a - b x^2 (the forehead shows between locks)
TEMPLE_TOP = (0.343, 1.5)                           # the same line where the temples run into it
SIDE_HAIRLINE = 0.245                                # sideburns: the temples above it are under the hair
TWIN = (0.004, 0.008)                                # temple min-filter window (z, y)
EAR = ((-0.006, 0.255),)                             # ear centre (y, z), both sides (symmetric head)
ROUGH = {'hair': 0.55, 'skin': 0.6, 'cloth': 0.85, 'trousers': 0.9, 'shoe': 0.5, 'cutter': 0.35, 'blade': 0.25}


def _c(name):
    return np.array(C[name], float)


def _mix(col, mask, name, k=1.0):
    """Blend texels towards a colour by mask * k (mask in 0..1, bool or float)."""
    w = (np.asarray(mask, float) * k)[:, None]
    col[:] = col * (1 - w) + _c(name) * w


def _sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def _front_visible(pos, nor, m, cell=0.0004, tol=0.002):
    """Texels of mask m on the head's front surface: within tol of the nearest surface seen from the front
    (per 0.4 mm cell of the front projection), so the face decal skips what hides behind hair locks."""
    from scipy import ndimage
    x, y, z = pos.T
    box = m & (z > 0.13) & (z < 0.36) & (np.abs(x) < 0.15) & (nor[:, 1] < 0)
    xi = ((x + 0.15) / cell).astype(int); zi = ((z - 0.13) / cell).astype(int)
    W, H = int(0.30 / cell) + 1, int(0.23 / cell) + 1
    f = (z > 0.13) & (z < 0.36) & (np.abs(x) < 0.15) & (nor[:, 1] < 0)       # every front-facing texel occludes
    G = np.full((H, W), 9.0); np.minimum.at(G, (zi[f], xi[f]), y[f])
    G = ndimage.minimum_filter(G, size=3)
    out = np.zeros(len(x), bool); out[box] = y[box] < G[zi[box], xi[box]] + tol
    return out


def _forehead(pos, nor, cell=0.001):
    """Fringe over the forehead, seen from the front. The forehead (and the scalp it runs into) is fitted as a
    smooth surface y(x, z) on its deepest points; per spot, the deepest surface within 3 x 15 mm is the forehead
    in the gaps, and whatever stands 2 mm in front of it is a lock. Returns (band, lock): band = the front-facing
    polygons of the fringe zone, lock = those that are hair locks."""
    from scipy import ndimage
    x, y, z = pos.T
    band = (nor[:, 1] < -0.15) & (np.abs(x) < 0.115) & (z > 0.29) & (z < 0.37) & (y < -0.02)
    brow = (z > 0.288) & (z < 0.312) & (np.abs(x) > 0.024) & (np.abs(x) < 0.092)
    B = lambda x, z: np.stack([np.ones_like(x), x, x ** 2, z, z ** 2, x * z, x ** 2 * z, x ** 4], -1)
    m = band & ~brow; keep = np.ones(m.sum(), bool)
    for _ in range(10):                                                     # converge on the deepest points
        c = np.linalg.lstsq(B(x[m][keep], z[m][keep]), y[m][keep], rcond=None)[0]
        r = y[m] - B(x[m], z[m]) @ c; keep = r > np.percentile(r, 40) - 0.0005
    R = y - B(x, z) @ c
    xi = ((x + 0.12) / cell).astype(int); zi = ((z - 0.235) / cell).astype(int)
    G = np.full((int(0.14 / cell) + 2, int(0.24 / cell) + 2), -9.0)
    b = np.flatnonzero(band); np.maximum.at(G, (zi[b], xi[b]), R[b])
    G = ndimage.maximum_filter(G, size=(int(0.003 / cell), int(0.015 / cell)))
    G = ndimage.uniform_filter(G, size=3)
    Gp = G[zi.clip(0, G.shape[0] - 1), xi.clip(0, G.shape[1] - 1)]
    lock = _grow(pos, band & (R < Gp - 0.002), band & (R < Gp - 0.0012))    # hysteresis: the lock edges
    return band, lock


def _grow(pos, seed, cand, r=0.0015):
    """seed plus the cand points connected to it (steps of r): a lock runs on, thinner, from its core to its edges
    and tip."""
    from scipy.spatial import cKDTree
    from scipy.sparse.csgraph import connected_components
    lo = np.flatnonzero(seed | cand); out = seed.copy()
    if len(lo):
        t = cKDTree(pos[lo]); _, comp = connected_components(t.sparse_distance_matrix(t, r), directed=False)
        hit = np.zeros(comp.max() + 1, bool); hit[comp[seed[lo]]] = True
        out[lo] = hit[comp]
    return out


def _temples(pos, nor, cell=0.001):
    """Side locks over the temples (between the eye and the ear), seen from the side: the temple is fitted as a
    smooth surface |x| = g(y, z) on its deepest points; whatever stands 2 mm out of the deepest surface within
    4 x 8 mm (lock tips hanging over the cheek are narrow) is a lock. Returns (band, lock)."""
    from scipy import ndimage
    x, y, z = pos.T; ax = np.abs(x); sx = np.sign(x)
    ear = np.zeros(len(x), bool)
    for ex, ez in EAR:
        ear |= np.hypot((y - ex) / 0.024, (z - ez) / 0.042) < 1
    band = (ax > 0.095) & (ax < 0.16) & (y < -0.005) & (y > -0.11) & (z > 0.205) & (z < 0.33) & (sx * nor[:, 0] > 0.15)
    lock = np.zeros(len(x), bool); low_ = np.zeros(len(x), bool)
    B = lambda y, z: np.stack([np.ones_like(y), y, y ** 2, z, z ** 2, y * z], -1)
    for side in (1, -1):
        m = band & ~ear & (sx == side); keep = np.ones(m.sum(), bool)
        if m.sum() < 30: continue
        for _ in range(10):
            c = np.linalg.lstsq(B(y[m][keep], z[m][keep]), ax[m][keep], rcond=None)[0]
            r = ax[m] - B(y[m], z[m]) @ c; keep = r < np.percentile(r, 60) + 0.0005
        R = np.full(len(x), 9.0); R[m] = ax[m] - B(y[m], z[m]) @ c
        yi = ((y + 0.11) / cell).astype(int).clip(0, None); zi = ((z - 0.21) / cell).astype(int).clip(0, None)
        G = np.full((int(0.13 / cell) + 2, int(0.12 / cell) + 2), 9.0)
        b = np.flatnonzero(m); np.minimum.at(G, (zi[b], yi[b]), R[b])
        G = ndimage.minimum_filter(G, size=(int(TWIN[0] / cell), int(TWIN[1] / cell)))   # narrow: the cheek curves
        G = ndimage.uniform_filter(np.minimum(G, 0.02), size=3)
        lock[b] = R[b] > G[zi[b], yi[b]] + 0.0025
        low_[b] = R[b] > G[zi[b], yi[b]] + 0.0008
    # below the sideburn line a lock is a tip hanging from the hair above: keep the flagged patches that reach up
    # to the line, drop the islands on the cheek
    from scipy.spatial import cKDTree
    from scipy.sparse.csgraph import connected_components
    lock = _grow(pos, lock, low_)                    # hysteresis: from the 2.5 mm core down to 0.8 mm, tips too
    low = np.flatnonzero(lock & (z < SIDE_HAIRLINE))
    if len(low):
        A = cKDTree(pos[low]).sparse_distance_matrix(cKDTree(pos[low]), 0.0025)
        _, comp = connected_components(A, directed=False)
        top = np.zeros(comp.max() + 1); np.maximum.at(top, comp, z[low])
        lock[low[top[comp] < SIDE_HAIRLINE - 0.003]] = False
    return band, lock


def fringe(pos, nor):
    """(band, class): in the fringe zone the locks are hair, the forehead between them skin up to the hairline
    under the fringe, the brow bars skin. Geometric and exact, so meshy3d.paint puts it back after refine."""
    x, y, z = pos.T
    band, lock = _forehead(pos, nor)
    ax = np.abs(x); bb = faceart._curvec(faceart.BROW_BOT, ax); bt = faceart._curvec(faceart.BROW_TOP, ax)
    nolock = (z < bt + 0.004) & (ax > 0.020) & (ax < 0.105)     # brows, lids and the brow tail's corner stand out
    lock &= ~nolock                                              # too; no lock that low
    k = np.where(lock | (z > HAIRLINE[0] - HAIRLINE[1] * x ** 2), K_HAIR, K_SKIN)
    k[band & (z > bt + 0.006) & (nor[:, 2] < -0.25)] = K_HAIR      # facing down above the brows: under a lock
    zone = (z > bb - 0.012) & (z < bt + 0.003) & (ax > 0.020) & (ax < 0.092) & (y < -0.04)   # brows and the fold under
    k[zone] = K_SKIN
    face = (ax < 0.10) & (z > 0.15) & (z < 0.29) & (y < -0.03) & (nor[:, 1] < -0.3) & ~band   # the face itself
    k[face] = K_SKIN
    tb, tl = _temples(pos, nor); tl &= ~nolock       # temples: side locks hair, the skin under them up to the
    hl = SIDE_HAIRLINE + (TEMPLE_TOP[0] - TEMPLE_TOP[1] * x ** 2 - SIDE_HAIRLINE) * _sm(-0.06, -0.085, y)
    k[tb] = np.where(tl | (z > hl), K_HAIR, K_SKIN)[tb]      # side hairline; in front it runs up to the fringe
    neck = (z > 0.11) & (z < 0.215) & (np.hypot(x, y - 0.02) < 0.060)    # inside the collar: the neck
    k[neck] = K_SKIN
    jaw = (z > 0.141) & (z < 0.20) & (nor[:, 2] < -0.25) & (y < 0.04) & (np.hypot(x, y - 0.02) < 0.135)
    k[jaw] = K_SKIN                                  # under the jaw: faces down, above the collar
    return band | zone | face | tb | neck | jaw, k


def collar(pos, nor):
    """Skin that is really the collar (turn it to shirt where the class says skin): the collar top faces up, the
    flaps beside the throat, the V under it, the inside of the collar facing the neck. The sculpt runs on from the
    throat into the flaps without a crease, so these are cut by position; per texel the cut is a smooth line."""
    x, y, z = pos.T; nz = nor[:, 2]
    rad = np.hypot(x, y - 0.02); out = (nor[:, 0] * x + nor[:, 1] * (y - 0.02)) / np.maximum(rad, 1e-6)
    top = (z > 0.125) & (z < 0.205) & (nz > 0.45) & (y > -0.03) & (rad < 0.10)
    flap = (z > 0.10) & (z < 0.156) & (np.abs(x) > 0.028) & (y > -0.07) & (y < 0.03) & (rad < 0.085) & (nz > -0.5)
    vee = (z > 0.09) & (z < 0.128) & (rad < 0.09) & (y < 0.03)
    inner = (z > 0.10) & (z < 0.215) & (rad > 0.050) & (out < -0.15) & (nz > -0.25)
    return top | flap | vee | inner


def _brow(pos, nor):
    x, y, z = pos.T; ax = np.abs(x)
    bb = faceart._curvec(faceart.BROW_BOT, ax); bt = faceart._curvec(faceart.BROW_TOP, ax)
    return (z > bb - 0.002) & (z < bt + 0.002) & (ax > 0.025) & (ax < 0.091) & (y < -0.06) & (nor[:, 1] < -0.2)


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
    k[_brow(pos, nor)] = K_SKIN                      # the sculpted brow bars: painted by the face decal
    band, kb = fringe(pos, nor)
    k[band] = kb[band]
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
    ears = np.zeros(len(pos))
    for ex, ez in tm.EARS:
        ears = np.maximum(ears, np.exp(-((x - ex) ** 2 + (z - ez) ** 2) / 0.025 ** 2))
    _mix(col, skin * ears * (np.abs(x) > 0.11), 'flush', 0.35)
    # face: the front decal drawn on the sculpt's features (tools/faceart.py), on the skin seen from the front
    ax = np.abs(x); bb = faceart._curvec(faceart.BROW_BOT, ax); bt = faceart._curvec(faceart.BROW_TOP, ax)
    inb = (ax > 0.025) & (ax < 0.092) & (y < -0.06)                    # brow bars: front, top and bottom walls
    bar = skin & inb & (((z > bb - 0.0015) & (z < bt + 0.0015)) | ((z > bb - 0.003) & (z < bt + 0.003) & (np.abs(nz) > 0.45)))
    vis = _front_visible(pos, nor, skin) | bar
    if vis.any():
        zd = np.where(bar, np.clip(z, bb + 0.0006, bt - 0.0006), z)    # walls take the bar's colour
        rgb, a = faceart.decal(x[vis], zd[vis])
        w = (a * np.where(bar[vis], 1.0, _sm(-0.05, -0.30, ny[vis])))[:, None]
        col[vis] = col[vis] * (1 - w) + rgb * w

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
