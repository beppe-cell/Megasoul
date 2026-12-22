"""Operatore: forme, stoffe, accessori. Guarda verso +Y, posa ad A, alto 1.80 m.

uso: python soldier.py sculpt <cartella> [passo_mm]     scolpisce i capi (npz)
     python soldier.py look <cartella>                  render di controllo dell'alta risoluzione
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from sdf import *

# ------------------------------------------------------------------ scheletro (lato destro = +X)
C45 = math.sqrt(0.5)
HEAD_DZ = -0.024  # testa, occhiali ed elmetto scolpiti piu' in alto e poi abbassati
SH, EL, WR = (0.178, -0.008, 1.432), (0.178 + 0.285 * C45, -0.018, 1.432 - 0.285 * C45), None
WR = (EL[0] + 0.255 * C45, 0.002, EL[2] - 0.255 * C45)
HIP, KN, AN, TOE = (0.096, 0.0, 0.925), (0.112, 0.012, 0.510), (0.120, -0.022, 0.095), (0.132, 0.105, 0.028)
JOINTS = [('hips', None, (0, 0, 0.975)), ('spine', 'hips', (0, -0.004, 1.085)), ('chest', 'spine', (0, -0.008, 1.225)),
          ('neck', 'chest', (0, -0.018, 1.462)), ('head', 'neck', (0, -0.004, 1.565 + HEAD_DZ))]
for s, k in (('R', 1), ('L', -1)):
    m = lambda p: (p[0] * k, p[1], p[2])
    JOINTS += [('clav' + s, 'chest', m((0.030, 0.0, 1.425))), ('arm' + s, 'clav' + s, m(SH)), ('fore' + s, 'arm' + s, m(EL)), ('hand' + s, 'fore' + s, m(WR)),
               ('thigh' + s, 'hips', m(HIP)), ('shin' + s, 'thigh' + s, m(KN)), ('foot' + s, 'shin' + s, m(AN)), ('toe' + s, 'foot' + s, m(TOE))]

# mano destra: assi locali u = verso le dita, v = lato pollice, n = dorso
U, W_, N_ = V(C45, 0, -C45), V(0, 1, 0), V(C45, 0, C45)
HR = np.stack([U, W_, N_], 1)
hp = lambda a, b, c: tuple(V(*WR) + U * a + W_ * b + N_ * c)
FING = {}


def _finger(name, base, lens, spread, curls):
    pts = [np.array(base, float)]
    s = math.radians(spread)
    a = 0.0
    for L, c in zip(lens, curls):
        a += math.radians(c)
        d = np.array([math.cos(s) * math.cos(a), math.sin(s), -math.sin(a) * math.cos(s)])
        pts.append(pts[-1] + d / np.linalg.norm(d) * L)
    FING[name] = [hp(*p) for p in pts]


_finger('idx', (0.089, 0.0310, 0.001), (0.043, 0.026, 0.021), 5, (8, 11, 9))
_finger('mid', (0.093, 0.0100, 0.002), (0.047, 0.030, 0.022), 1.5, (9, 12, 9))
_finger('rng', (0.090, -0.0110, 0.001), (0.043, 0.028, 0.021), -3, (10, 13, 9))
_finger('pin', (0.082, -0.0305, -0.001), (0.035, 0.021, 0.019), -8, (12, 13, 9))
_t = [np.array((0.024, 0.026, -0.010)), np.array((0.052, 0.050, -0.018))]
for L, (dx, dy, dz) in ((0.036, (.80, .56, -.22)), (0.027, (.90, .36, -.25))):
    d = np.array((dx, dy, dz))
    _t.append(_t[-1] + d / np.linalg.norm(d) * L)
FING['thb'] = [hp(*p) for p in _t]
FR = {'idx': (.0102, .0094, .0088, .0080), 'mid': (.0104, .0097, .0090, .0082), 'rng': (.0101, .0094, .0087, .0079), 'pin': (.0092, .0085, .0079, .0072), 'thb': (.0150, .0122, .0110, .0094)}
FJ = []
for s, k in (('R', 1), ('L', -1)):
    for f in ('thb', 'idx', 'mid', 'rng', 'pin'):
        for i in range(3):
            p = FING[f][i]
            FJ.append((f'{f}{i + 1}{s}', f'hand{s}' if i == 0 else f'{f}{i}{s}', (p[0] * k, p[1], p[2])))

# ------------------------------------------------------------------ stili: colore lineare chiaro, tinta in gioco (1 = tuta, 2 = giubbotto)
SHIRT = Style((0.40, 0.39, 0.36), 0.88, camo=1.0, tint=1)
PANTS = Style((0.36, 0.35, 0.325), 0.90, camo=1.0, tint=1)
KNIT = Style((0.030, 0.031, 0.034), 0.95, weave=1.6)
VEST = Style((0.36, 0.35, 0.32), 0.84, camo=0.18, weave=1.4, tint=2)
WEB = Style((0.30, 0.29, 0.265), 0.80, camo=0.0, weave=1.8, tint=2)
DARKWEB = Style((0.028, 0.028, 0.030), 0.78, weave=1.6)
POUCH = Style((0.345, 0.335, 0.305), 0.86, camo=0.18, weave=1.4, tint=2)
BLACK = Style((0.020, 0.021, 0.023), 0.55, weave=0.15)
MAGP = Style((0.024, 0.025, 0.027), 0.60, weave=0.1)
METAL = Style((0.09, 0.09, 0.095), 0.38, metal=0.8, weave=0.0)
LEATH = Style((0.052, 0.040, 0.030), 0.62, weave=0.35)
SOLE = Style((0.016, 0.016, 0.016), 0.88, weave=0.1)
LACE = Style((0.075, 0.066, 0.052), 0.9, weave=1.0)
GLOVE = Style((0.030, 0.031, 0.034), 0.80, weave=0.45)
PALM = Style((0.105, 0.085, 0.062), 0.70, weave=0.15)
GUARD = Style((0.018, 0.019, 0.021), 0.46, weave=0.05)
HELM = Style((0.38, 0.37, 0.34), 0.72, camo=0.7, weave=0.5, tint=2)
SKIN = Style((0.46, 0.27, 0.19), 0.55, weave=0.0)
ORANGE = Style((0.80, 0.20, 0.03), 0.55, weave=0.3)


# ------------------------------------------------------------------ pieghe
def fold(t, phi, f, tw, nz, seed, sharp=1.5):
    a = 2 * np.pi * (t * f + tw * phi / (2 * np.pi) + 0.22 * np.sin(phi + seed) + 0.9 * nz)
    return (0.5 + 0.5 * np.sin(a)) ** sharp


def limb(x, y, z, a, b):
    a, b = V(*a), V(*b)
    d = b - a
    L = float(np.linalg.norm(d))
    d /= L
    e = V(0, 1, 0)
    u = np.cross(d, e); u /= np.linalg.norm(u)
    w = np.cross(u, d)
    px, py, pz = x - a[0], y - a[1], z - a[2]
    t = px * d[0] + py * d[1] + pz * d[2]
    p = px * u[0] + py * u[1] + pz * u[2]
    q = px * w[0] + py * w[1] + pz * w[2]
    return t, L, np.arctan2(p, q)  # phi = 0 davanti


def g(t, c, w):
    return np.exp(-((t - c) / w) ** 2)


def cloth_disp(x, y, z):
    s = np.where(x > 0, 0.0, 17.0).astype(F)
    X = np.abs(x)
    n1 = noise(x, y, z, 11, 1)
    n2 = noise(x, y, z, 26, 2)
    out = (n1 - 0.5) * 0.0045 + (n2 - 0.5) * 0.0018
    # braccia
    t, L, phi = limb(X, y, z, SH, EL)
    arm = step(X, 0.17, 0.22) * step(z, 0.98, 1.02)
    up = arm * (t < L)
    h = fold(t, phi + s, 23, 1.0, n1, 0.7) * (g(t, L, 0.075) * 0.0085 + g(t, 0.05, 0.06) * 0.0055 + 0.0018)
    out += up * h
    t2, L2, phi2 = limb(X, y, z, EL, WR)
    h = fold(t2, phi2 + s * 1.7, 25, -1.0, n1, 2.1) * (g(t2, 0.0, 0.07) * 0.0085 + g(t2, L2 - 0.03, 0.06) * 0.0050 + 0.0018)
    out += arm * (t >= L) * h
    # gambe
    leg = step(z, 0.90, 0.84)
    t, L, phi = limb(X, y, z, HIP, KN)
    back = 0.55 - 0.45 * np.cos(phi)
    h = fold(t, phi + s, 14, 0.8, n1, 1.3) * (g(t, L, 0.10) * (0.006 + 0.008 * back) + g(t, 0.02, 0.10) * 0.008 + 0.0028)
    out += leg * (t < L) * h
    t2, L2, phi2 = limb(X, y, z, KN, AN)
    back = 0.55 - 0.45 * np.cos(phi2)
    h = fold(t2, phi2 + s * 1.3, 16, -0.9, n1, 0.4) * (g(t2, 0.0, 0.09) * (0.004 + 0.009 * back) + g(t2, 0.24, 0.10) * 0.0115 + 0.0025)
    out += leg * (t >= L) * h
    # busto e inguine
    tor = step(z, 0.88, 0.94) * step(X, 0.22, 0.17)
    out += tor * fold(z, np.arctan2(x, y), 15, 0.5, n1, 3.0) * 0.0035
    # cuciture: esterna gamba e tasconi
    return out


def cloth():
    c = Garment('cloth', cloth_disp)
    c.add(cone((0, -0.004, 1.02), (0, -0.006, 1.30), 0.136, 0.156, (1, 0.74)), SHIRT, 0.03)
    c.add(ell((0, -0.004, 1.335), (0.182, 0.123, 0.150)), SHIRT, 0.05)
    c.add(mir(cone((0.066, -0.012, 1.456), (0.172, -0.008, 1.430), 0.064, 0.065)), SHIRT, 0.05)
    c.add(cone((0, -0.016, 1.43), (0, -0.014, 1.500), 0.078, 0.064), SHIRT, 0.03)
    c.add(mir(cone(SH, EL, 0.071, 0.058)), SHIRT, 0.045)
    c.add(mir(cone(EL, tuple(V(*WR) - U * 0.012), 0.057, 0.042)), SHIRT, 0.02)
    c.add(ell((0, -0.006, 0.975), (0.168, 0.122, 0.120)), PANTS, 0.04)
    c.add(mir(ell((0.072, -0.055, 0.935), (0.090, 0.090, 0.105))), PANTS, 0.04)
    c.add(mir(cone((HIP[0] + 0.002, 0.0, 0.89), KN, 0.095, 0.070)), PANTS, 0.035)
    c.add(mir(cone(KN, (0.120, -0.020, 0.235), 0.067, 0.066)), PANTS, 0.03)
    c.add(mir(cone((0.120, -0.020, 0.235), (0.120, -0.020, 0.205), 0.066, 0.056)), PANTS, 0.01)
    # tasconi
    Rz = rot(0, 4, -6)
    c.add(mir(box((0.186, -0.004, 0.665), (0.020, 0.066, 0.080), 0.010, Rz)), PANTS, 0.014)
    c.add(mir(box((0.196, -0.004, 0.728), (0.016, 0.070, 0.024), 0.006, Rz)), PANTS, 0.003)
    # tasca sul braccio con toppa in velcro
    A = rot(0, -45, 0)
    pc = V(*SH) * 0.55 + V(*EL) * 0.45 + V(C45, 0, C45) * 0.059
    c.add(mir(box(tuple(pc), (0.008, 0.034, 0.044), 0.005, rot(0, -45, 0))), SHIRT, 0.008)
    c.add(mir(box(tuple(pc + V(C45, 0, C45) * 0.007), (0.0035, 0.024, 0.026), 0.002, rot(0, -45, 0))), KNIT, 0.0)
    return c


def torso_d(x, y, z):
    a = cone((0, -0.004, 1.02), (0, -0.006, 1.30), 0.136, 0.156, (1, 0.74))[2](x, y, z)
    b = ell((0, -0.004, 1.335), (0.182, 0.123, 0.150))[2](x, y, z)
    s = cone((0.066, -0.012, 1.456), (0.172, -0.008, 1.430), 0.064, 0.065)[2](np.abs(x), y, z)
    return smin(smin(a, b, 0.05), s, 0.05)


def shell(th, region, k=0.006, base=torso_d):
    """Strato che segue il corpo, tagliato da una regione (distanza negativa dentro)."""
    return lambda x, y, z: smax(base(x, y, z) - th, region(x, y, z), k)


def vest_disp(x, y, z):
    n = noise(x, y, z, 34, 5)
    return (n - 0.5) * 0.0022


def vest():
    v = Garment('vest', vest_disp)
    lo, hi = (-0.24, -0.24, 1.04), (0.24, 0.24, 1.56)
    slab = lambda x, y, z: np.maximum(np.abs(x) - 0.142 + 0.10 * np.maximum(z - 1.33, 0) * 3.4, np.maximum(1.095 - z, z - 1.425))
    side = lambda x, y, z: np.maximum(1.105 - z, z - 1.225) + 0 * x
    strap = lambda x, y, z: np.maximum(np.abs(np.abs(x) - 0.092) - 0.027, 1.36 - z) + 0 * y
    v.add(custom(lo, hi, shell(0.020, slab, 0.012)), VEST, 0.0)
    v.add(custom(lo, hi, shell(0.014, side, 0.008)), WEB, 0.004)
    v.add(custom(lo, hi, shell(0.017, strap, 0.010)), VEST, 0.006)
    # piastre
    v.add(box((0, 0.105, 1.275), (0.128, 0.034, 0.142), 0.026, rot(4)), VEST, 0.016)
    v.add(box((0, -0.112, 1.275), (0.130, 0.032, 0.150), 0.026, rot(-3)), VEST, 0.016)
    # file di nastro
    for i in range(4):
        z = 1.300 + i * 0.030
        w = 0.112 - max(0, i - 1) * 0.008
        yy = 0.138 - 0.0006 * i * i - (z - 1.275) * 0.07
        if i < 3:
            v.add(box((0, yy, z), (w, 0.0052, 0.0098), 0.0035, rot(4)), WEB, 0.0)
    for s in (1, -1):
        for i in range(3):
            z = 1.126 + i * 0.036
            band = lambda x, y, z_, zc=z, s=s: np.maximum(np.maximum(np.abs(z_ - zc) - 0.0105, 0.105 - s * x), np.abs(y) - 0.095)
            v.add(custom((0.09 if s > 0 else -0.24, -0.1, z - 0.02), (0.24 if s > 0 else -0.09, 0.1, z + 0.02), shell(0.0195, band, 0.003)), WEB, 0.0)
    # toppa frontale
    v.add(box((0, 0.139, 1.385), (0.046, 0.0055, 0.013), 0.003, rot(6)), DARKWEB, 0.0)
    # tre portacaricatori aperti
    for i, x in enumerate((-0.079, 0.0, 0.079)):
        R = rot(3, 0, -x * 140)
        yb = 0.150 - abs(x) * 0.12
        v.add(box((x, yb, 1.168), (0.0355, 0.0195, 0.060), 0.009, R), POUCH, 0.003)
        v.add(box((x, yb + 0.0025, 1.206), (0.0370, 0.0200, 0.0085), 0.004, R), DARKWEB, 0.0)
        v.add(box((x * 1.0, yb - 0.001, 1.236), (0.0290, 0.0125, 0.040), 0.005, R), MAGP, 0.0)
        for j in range(3):
            v.add(box((x, yb + 0.0125, 1.238 + j * 0.011), (0.022, 0.0025, 0.0024), 0.001, R), MAGP, 0.0)
        v.add(box((x, yb + 0.020, 1.150), (0.0090, 0.0035, 0.040), 0.002, R), WEB, 0.0)
    # radio a sinistra con antenna, borsa a destra
    R = rot(0, 0, 22)
    v.add(box((-0.186, 0.052, 1.190), (0.024, 0.034, 0.062), 0.010, R), POUCH, 0.003)
    v.add(box((-0.186, 0.052, 1.262), (0.017, 0.026, 0.026), 0.005, R), BLACK, 0.0)
    v.add(cone((-0.192, 0.040, 1.28), (-0.200, 0.030, 1.475), 0.0052, 0.0036), BLACK, 0.0)
    v.add(cone((-0.177, 0.064, 1.28), (-0.177, 0.064, 1.302), 0.0075, 0.007), BLACK, 0.0)
    v.add(box((0.190, 0.030, 1.178), (0.030, 0.052, 0.056), 0.014, rot(0, 0, -14)), POUCH, 0.004)
    v.add(box((0.194, 0.032, 1.222), (0.031, 0.055, 0.017), 0.007, rot(0, 0, -14)), POUCH, 0.0)
    v.add(box((0.218, 0.044, 1.200), (0.0045, 0.010, 0.030), 0.002, rot(0, 0, -14)), DARKWEB, 0.0)
    # fibbie spalline
    for s in (1, -1):
        v.add(box((s * 0.092, 0.101, 1.425), (0.024, 0.007, 0.014), 0.003, rot(24)), BLACK, 0.0)
        v.add(box((s * 0.092, 0.092, 1.452), (0.018, 0.0060, 0.024), 0.003, rot(34)), DARKWEB, 0.0)
    # zainetto
    v.add(box((0, -0.182, 1.285), (0.112, 0.048, 0.150), 0.030, rot(-4)), VEST, 0.004)
    v.add(box((0, -0.226, 1.235), (0.088, 0.026, 0.082), 0.018, rot(-4)), POUCH, 0.006)
    v.add(box((0, -0.240, 1.312), (0.092, 0.018, 0.018), 0.007, rot(-4)), POUCH, 0.0)
    for s in (1, -1):
        v.add(box((s * 0.062, -0.236, 1.27), (0.010, 0.0230, 0.115), 0.003, rot(-4)), DARKWEB, 0.0)
        v.add(box((s * 0.062, -0.262, 1.300), (0.013, 0.005, 0.011), 0.002, rot(-4)), BLACK, 0.0)
    v.add(cone((-0.030, -0.190, 1.440), (0.030, -0.190, 1.440), 0.008), DARKWEB, 0.004)
    v.add(cone((-0.098, -0.200, 1.448), (0.098, -0.200, 1.448), 0.034), POUCH, 0.0)
    for s in (1, -1):
        v.add(disc((s * 0.060, -0.200, 1.448), 0.0362, 0.009, 0, 0.002), DARKWEB, 0.0)
    return v


def belt():
    b = Garment('belt', None)
    hips = lambda x, y, z: smin(ell((0, -0.006, 0.975), (0.168, 0.122, 0.120))[2](x, y, z), cone((0, -0.004, 1.02), (0, -0.006, 1.30), 0.136, 0.156, (1, 0.74))[2](x, y, z), 0.04)
    band = lambda x, y, z: np.abs(z - 1.012) - 0.023 + 0 * x
    b.add(custom((-0.22, -0.18, 0.97), (0.22, 0.18, 1.05), shell(0.016, band, 0.004, hips)), WEB, 0.0)
    b.add(box((0, 0.136, 1.012), (0.030, 0.010, 0.020), 0.004), BLACK, 0.0)
    b.add(box((-0.155, 0.075, 1.000), (0.026, 0.036, 0.044), 0.012, rot(0, 0, 48)), POUCH, 0.003)
    b.add(box((-0.160, 0.080, 1.032), (0.028, 0.038, 0.013), 0.005, rot(0, 0, 48)), POUCH, 0.0)
    b.add(box((-0.150, -0.075, 0.995), (0.030, 0.046, 0.050), 0.014, rot(0, 0, -42)), POUCH, 0.003)
    b.add(box((0.0, -0.140, 1.002), (0.070, 0.024, 0.040), 0.014), POUCH, 0.003)
    b.add(box((0.0, -0.152, 1.030), (0.073, 0.022, 0.014), 0.006), POUCH, 0.0)
    return b


def holster():
    """Fondina sulla coscia destra, rigida."""
    h = Garment('holster', None)
    leg = lambda x, y, z: cone((HIP[0] + 0.002, 0.0, 0.89), KN, 0.095, 0.070)[2](x, y, z)
    for zc in (0.835, 0.745):
        band = lambda x, y, z, zc=zc: np.abs(z - zc) - 0.0125 + 0 * x
        h.add(custom((0.0, -0.13, zc - 0.03), (0.22, 0.13, zc + 0.03), shell(0.0145, band, 0.003, leg)), DARKWEB, 0.0)
    R = rot(-6, 5, 0)
    h.add(box((0.206, 0.016, 0.800), (0.010, 0.050, 0.082), 0.008, R), BLACK, 0.0)
    h.add(box((0.224, 0.020, 0.806), (0.0165, 0.030, 0.074), 0.009, R), BLACK, 0.003)
    h.add(box((0.224, -0.018, 0.862), (0.0125, 0.024, 0.040), 0.008, rot(24, 5, 0)), MAGP, 0.0)
    h.add(box((0.224, 0.022, 0.888), (0.012, 0.030, 0.012), 0.004, R), METAL, 0.0)
    h.add(box((0.200, 0.006, 0.925), (0.006, 0.020, 0.090), 0.003, rot(0, -8, 0)), DARKWEB, 0.0)
    return h


def pads():
    p = Garment('pads', None)
    leg = lambda x, y, z: smin(cone(KN, (0.120, -0.020, 0.235), 0.067, 0.066)[2](np.abs(x), y, z), cone((HIP[0] + 0.002, 0.0, 0.89), KN, 0.095, 0.070)[2](np.abs(x), y, z), 0.03)
    for zc in (0.555, 0.448):
        band = lambda x, y, z, zc=zc: np.abs(z - zc) - 0.011 + 0 * x
        p.add(custom((-0.21, -0.11, zc - 0.03), (0.21, 0.11, zc + 0.03), shell(0.0125, band, 0.003, leg)), DARKWEB, 0.0)
    p.add(mir(ell((0.113, 0.058, 0.505), (0.060, 0.040, 0.088))), GUARD, 0.0)
    p.add(mir(ell((0.113, 0.074, 0.515), (0.042, 0.034, 0.056))), GUARD, 0.004)
    p.add(mir(box((0.113, 0.106, 0.515), (0.026, 0.004, 0.0035), 0.002)), BLACK, 0.003)
    p.add(mir(box((0.113, 0.104, 0.498), (0.026, 0.004, 0.0035), 0.002)), BLACK, 0.003)
    p.add(mir(box((0.113, 0.104, 0.532), (0.024, 0.004, 0.0035), 0.002)), BLACK, 0.003)
    return p


def boots_disp(x, y, z):
    n = noise(x, y, z, 40, 9)
    X = np.abs(x)
    shaft = step(z, 0.075, 0.11) * step(z, 0.235, 0.20)
    crease = fold(z, np.arctan2(X - 0.12, y + 0.02), 22, 0.4, n, 1.0) * 0.0028 * g(z, 0.115, 0.03)
    return (n - 0.5) * 0.0016 + crease * shaft


def boots():
    b = Garment('boots', boots_disp)
    b.add(mir(cone((0.120, -0.024, 0.232), (0.120, -0.026, 0.110), 0.052, 0.047)), LEATH, 0.02)
    b.add(mir(ell((0.120, -0.046, 0.066), (0.040, 0.048, 0.054))), LEATH, 0.03)
    b.add(mir(cone((0.121, -0.020, 0.100), (0.131, 0.090, 0.056), 0.046, 0.038, (0, 0.94))), LEATH, 0.03)
    b.add(mir(ell((0.133, 0.112, 0.045), (0.046, 0.068, 0.036))), LEATH, 0.03)
    b.add(mir(ell((0.134, 0.142, 0.040), (0.041, 0.042, 0.031))), BLACK, 0.004)  # puntale
    b.add(mir(cone((0.120, -0.024, 0.236), (0.120, -0.024, 0.226), 0.0545)), BLACK, 0.004)
    # suola
    def sole(x, y, z):
        X = np.abs(x)
        a = np.sqrt((X - 0.121) ** 2 + (y + 0.050) ** 2) - 0.043
        c = np.sqrt((X - 0.134) ** 2 + (y - 0.110) ** 2) - 0.0485
        t = np.clip((y + 0.05) / 0.16, 0, 1)
        m = np.abs(X - (0.121 + 0.013 * t)) - (0.040 - 0.008 * np.sin(np.pi * t) + 0.006 * t)
        d = smin(np.minimum(a, c), np.maximum(m, np.abs(y - 0.03) - 0.08), 0.012)
        d = d - 0.0018 * (np.sin(y * 420) > 0)
        return smax(d, np.abs(z - 0.0145) - 0.0145, 0.004)
    b.add(custom((-0.19, -0.10, 0.0), (0.19, 0.17, 0.03), sole), SOLE, 0.003)
    # lacci
    for i in range(6):
        t = i / 5
        y = 0.066 - 0.038 * min(1, t * 1.7)
        z = 0.094 + 0.118 * t
        sx = 0.017
        for s in (1, -1):
            b.add(mir(cone((0.1225 - s * sx, y - 0.003, z - 0.006), (0.1225 + s * sx, y - 0.003, z + 0.008), 0.0028)), LACE, 0.0)
        for s in (1, -1):
            b.add(mir(cone((0.1225 + s * (sx + 0.002), y - 0.006, z), (0.1225 + s * (sx + 0.002), y - 0.004, z + 0.001), 0.0045)), METAL, 0.0)
    return b


def hand_local(x, y, z):
    px, py, pz = x - WR[0], y - WR[1], z - WR[2]
    return px * U[0] + pz * U[2], py, px * N_[0] + pz * N_[2]


def glove_disp(x, y, z):
    a, b, c = hand_local(np.abs(x), y, z)
    n = noise(x, y, z, 70, 3)
    out = (n - 0.5) * 0.0012
    # pieghe alle nocche e al polso
    for f, pts in FING.items():
        for p in pts[1:-1]:
            d = np.sqrt((np.abs(x) - p[0]) ** 2 + (y - p[1]) ** 2 + (z - p[2]) ** 2)
            out -= 0.0011 * np.exp(-(d / 0.0115) ** 4) * (0.5 + 0.5 * np.sin(a * 1500))
    out += 0.0016 * fold(a, np.arctan2(b, c), 60, 0.3, n, 1.0) * g(a, -0.002, 0.012)
    out -= 0.0012 * (np.abs(b - 0.0000) < 0.0007) * (c > 0) * (a > 0.012) * (a < 0.07)
    return out


def gloves():
    q = Garment('gloves', glove_disp)
    q.add(mir(box(hp(0.050, 0.0005, 0.0), (0.045, 0.0400, 0.0145), 0.0140, HR)), GLOVE, 0.012)
    q.add(mir(box(hp(0.052, 0.0, -0.0085), (0.040, 0.0360, 0.0080), 0.0075, HR)), PALM, 0.006)
    q.add(mir(cone(hp(-0.030, 0, 0), hp(0.014, 0, 0), 0.0270, 0.0255, None)), GLOVE, 0.022)
    q.add(mir(cone(FING['thb'][0], FING['thb'][1], 0.0180, 0.0140)), PALM, 0.014)
    for f in ('idx', 'mid', 'rng', 'pin'):
        p, r = FING[f], FR[f]
        k0 = tuple(V(*p[0]) - U * 0.018)
        q.add(mir(cone(k0, p[0], r[0] * 1.02, r[0])), GLOVE, 0.007)
        for i in range(3):
            q.add(mir(cone(p[i], p[i + 1] if i < 2 else tuple(V(*p[3]) - (V(*p[3]) - V(*p[2])) * 0.30), r[i], r[i + 1])), PALM if i == 2 else GLOVE, 0.0022)
    p, r = FING['thb'], FR['thb']
    q.add(mir(cone(p[1], p[2], r[1], r[2])), GLOVE, 0.004)
    q.add(mir(cone(p[2], tuple(V(*p[3]) - (V(*p[3]) - V(*p[2])) * 0.30), r[2], r[3])), PALM, 0.002)
    # paranocche e piastrine
    q.add(mir(box(hp(0.0865, 0.0005, 0.0125), (0.0120, 0.0390, 0.0062), 0.0050, HR)), GUARD, 0.0012)
    for f in ('idx', 'mid', 'rng', 'pin'):
        b = FING[f][0]
        a_ = hand_local(*[np.float32(v) for v in b])
        q.add(mir(ell(hp(float(a_[0]) - 0.001, float(a_[1]), 0.0165), (0.0104, 0.0092, 0.0058))), GUARD, 0.006)
        m = V(*FING[f][0]) * 0.45 + V(*FING[f][1]) * 0.55
        q.add(mir(ell(tuple(m + N_ * (FR[f][1] * 0.62)), (0.0105, 0.0064, 0.0062))), GUARD, 0.0012)
    # cinturino del polso
    def strap(x, y, z):
        a, b, c = hand_local(np.abs(x), y, z)
        return smax(np.sqrt(b * b + c * c) - 0.0288, np.abs(a + 0.008) - 0.0125, 0.003)
    e = 0.045
    q.add(mir(custom([w - e for w in WR], [w + e for w in WR], lambda x, y, z: strap(x, y, z))), GUARD, 0.0)
    q.add(mir(box(hp(-0.008, 0.004, 0.0285), (0.0085, 0.0130, 0.0026), 0.0015, HR)), ORANGE, 0.0)
    return q


def skull(x, y, z):
    a = ell((0, -0.004, 1.680), (0.077, 0.097, 0.108))[2](x, y, z)
    b = cone((0, 0.044, 1.618), (0, 0.052, 1.606), 0.050, 0.043)[2](x, y, z)
    c = ell((0, 0.030, 1.655), (0.066, 0.068, 0.062))[2](x, y, z)
    return smin(smin(a, b, 0.05), c, 0.03)


def head_disp(x, y, z):
    n = noise(x, y, z, 30, 4)
    neck = step(z, 1.585, 1.555)
    return (n - 0.5) * 0.0025 + neck * fold(z, np.arctan2(x, y), 34, 0.6, n, 0.5) * 0.0075 + (1 - neck) * fold(z, np.arctan2(x, y), 40, 0.9, n, 2.0, 2.5) * 0.0018 * step(z, 1.64, 1.60)


def head():
    h = Garment('head', head_disp)
    h.add(custom((-0.10, -0.12, 1.55), (0.10, 0.12, 1.80), skull), KNIT, 0.0)
    h.add(cone((0, -0.016, 1.455), (0, -0.006, 1.600), 0.066, 0.058), KNIT, 0.03)
    h.add(ell((0, 0.099, 1.650), (0.0125, 0.0165, 0.022)), KNIT, 0.018)
    h.add(ell((0, 0.092, 1.612), (0.026, 0.012, 0.011)), KNIT, 0.014)
    return h


def goggles():
    q = Garment('goggles', None)
    zc = lambda x: 1.6875 - 0.010 * np.minimum(np.abs(x) / 0.05, 1.4) ** 2
    reg = lambda x, y, z: smax(np.abs(z - zc(x)) - 0.0300 + 0.010 * np.exp(-(x / 0.014) ** 2) * (z < 1.68), 0.018 - y, 0.012)
    q.add(custom((-0.12, 0.0, 1.62), (0.12, 0.16, 1.75), shell(0.0215, reg, 0.010, skull)), BLACK, 0.0)
    band = lambda x, y, z: smax(np.abs(z - 1.6905) - 0.0135, y - 0.045, 0.002)
    q.add(custom((-0.12, -0.13, 1.66), (0.12, 0.06, 1.72), shell(0.0085, band, 0.002, skull)), DARKWEB, 0.0)
    win = lambda x, y, z: smax(np.abs(z - zc(x)) - 0.0215 + 0.010 * np.exp(-(x / 0.014) ** 2) * (z < 1.68), 0.036 - y, 0.012)
    q.cut(custom((-0.12, 0.03, 1.62), (0.12, 0.16, 1.75), lambda x, y, z: smax(win(x, y, z), 0.0165 - skull(x, y, z), 0.002)), 0.0015)
    return q


def lens():
    q = Garment('lens', None)
    zc = lambda x: 1.6875 - 0.010 * np.minimum(np.abs(x) / 0.05, 1.4) ** 2
    win = lambda x, y, z: smax(np.abs(z - zc(x)) - 0.0235 + 0.010 * np.exp(-(x / 0.014) ** 2) * (z < 1.68), 0.033 - y, 0.012)
    q.add(custom((-0.12, 0.03, 1.62), (0.12, 0.16, 1.75), shell(0.0185, win, 0.004, skull)), Style((0.95, 0.30, 0.04), 0.12, 0.0, weave=0.0, tint=3), 0.0)
    return q


def helmet_disp(x, y, z):
    n = noise(x, y, z, 45, 6)
    seam = np.exp(-((np.abs(x) - 0.052) / 0.0016) ** 2) + np.exp(-((y - 0.035) / 0.0016) ** 2) * (np.abs(x) < 0.052)
    return (n - 0.5) * 0.0012 - 0.0014 * seam


def helmet():
    q = Garment('helmet', helmet_disp)
    dome = lambda x, y, z: ell((0, -0.006, 1.700), (0.111, 0.132, 0.118))[2](x, y, z)

    def cutline(y):
        front = 1.7275
        ear = 1.7180
        rear = 1.6500
        t = step(y, 0.055, 0.085)
        u = step(y, -0.040, -0.075)
        return ear + (front - ear) * t + (rear - ear) * u
    reg = lambda x, y, z: (cutline(y) - z) * 0.85
    inner = lambda x, y, z: ell((0, -0.006, 1.698), (0.098, 0.119, 0.106))[2](x, y, z)
    q.add(custom((-0.12, -0.15, 1.62), (0.12, 0.14, 1.83), lambda x, y, z: smax(dome(x, y, z), reg(x, y, z), 0.005)), HELM, 0.0)
    rim = lambda x, y, z: smax(np.abs(dome(x, y, z) + 0.001) - 0.0042, np.abs(cutline(y) - z) * 0.85 - 0.0045, 0.003)
    q.add(custom((-0.13, -0.15, 1.62), (0.13, 0.14, 1.75), rim), BLACK, 0.0)
    q.cut(custom((-0.12, -0.14, 1.60), (0.12, 0.13, 1.82), inner), 0.003)
    # rotaie, attacco frontale, contrappeso
    q.add(mir(box((0.1115, -0.004, 1.7400), (0.0060, 0.052, 0.0110), 0.003, rot(0, 7, 0))), BLACK, 0.002)
    for i in range(4):
        q.add(mir(box((0.1170, -0.040 + i * 0.024, 1.7400), (0.0030, 0.0080, 0.0060), 0.0015, rot(0, 7, 0))), GUARD, 0.0)
    q.add(box((0, 0.1200, 1.7640), (0.0200, 0.0080, 0.0230), 0.004, rot(-26)), BLACK, 0.002)
    q.add(box((0, 0.1290, 1.7620), (0.0110, 0.0060, 0.0140), 0.003, rot(-26)), METAL, 0.0)
    q.add(box((0, -0.1360, 1.7150), (0.034, 0.012, 0.026), 0.007, rot(12)), POUCH, 0.002)
    q.add(box((0, -0.004, 1.8175), (0.026, 0.040, 0.0030), 0.002), KNIT, 0.0)
    q.add(mir(box((0.085, -0.02, 1.783), (0.0030, 0.026, 0.0170), 0.002, rot(0, -45, 0))), KNIT, 0.0)
    # cuffie con microfono
    q.add(mir(ell((0.0880, -0.006, 1.6680), (0.0240, 0.0360, 0.0440))), BLACK, 0.0)
    q.add(mir(ell((0.0990, -0.006, 1.6680), (0.0175, 0.0270, 0.0350))), VEST, 0.002)
    q.add(mir(cone((0.0950, -0.006, 1.700), (0.1080, -0.006, 1.736), 0.0060)), BLACK, 0.003)
    q.add(cone((-0.0960, 0.018, 1.645), (-0.0640, 0.090, 1.612), 0.0032), BLACK, 0.0)
    q.add(ell((-0.0540, 0.100, 1.609), (0.0140, 0.0085, 0.0080)), KNIT, 0.0)
    # sottogola
    q.add(mir(cone((0.0800, 0.012, 1.655), (0.0520, 0.038, 1.590), 0.0050, 0.0050)), DARKWEB, 0.0)
    q.add(mir(cone((0.0520, 0.038, 1.590), (0.0, 0.056, 1.566), 0.0050, 0.0055)), DARKWEB, 0.004)
    q.add(mir(cone((0.0800, -0.075, 1.670), (0.0520, 0.038, 1.590), 0.0045)), DARKWEB, 0.004)
    return q


GARMENTS = {f.__name__: f for f in (cloth, vest, belt, holster, pads, boots, gloves, head, goggles, lens, helmet)}
STEP = {'cloth': 3.2, 'vest': 2.4, 'belt': 2.6, 'holster': 2.4, 'pads': 2.6, 'boots': 2.0, 'gloves': 1.3, 'head': 2.2, 'goggles': 1.5, 'lens': 2.0, 'helmet': 1.8}


def sculpt(a):
    import time
    name, out, k = a
    t = time.time()
    v, f, col, prm = GARMENTS[name]().mesh(STEP[name] * k * 0.001)
    if name in ('head', 'goggles', 'lens', 'helmet'):
        v[:, 2] += HEAD_DZ
    np.savez(f'{out}/{name}.npz', v=v, f=f, col=col, prm=prm)
    print(f'{name}: {len(f)} tri, {time.time() - t:.1f}s', flush=True)


# ------------------------------------------------------------------ Blender

def high_material(tint=None):
    """Legge i colori scolpiti sui vertici, aggiunge mimetica, trama e sporco."""
    import bpy
    m = bpy.data.materials.new('high')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def attr(n):
        a = N('ShaderNodeAttribute')
        a.attribute_name = n
        return a

    def mt(op, a, b=None, clamp=False):
        q = N('ShaderNodeMath')
        q.operation, q.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]

    def mix(f, a, b, blend='MIX'):
        q = N('ShaderNodeMix')
        q.data_type, q.blend_type = 'RGBA', blend
        for s, v in ((q.inputs[0], f), (q.inputs[6], a), (q.inputs[7], b)):
            if isinstance(v, (int, float)): s.default_value = v
            elif isinstance(v, tuple): s.default_value = (*v, 1)
            else: L(v, s)
        return q.outputs[2]

    def noise_(sc, det, off, st=None):
        c = N('ShaderNodeTexCoord').outputs['Object']
        mp = N('ShaderNodeMapping')
        mp.inputs['Location'].default_value = (off, off * 1.7, off * 0.6)
        if st: mp.inputs['Scale'].default_value = st
        L(c, mp.inputs['Vector'])
        t = N('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = sc, det
        L(mp.outputs[0], t.inputs['Vector'])
        return t.outputs[0]

    def ramp(v, a, b):
        q = N('ShaderNodeMapRange')
        q.inputs['From Min'].default_value, q.inputs['From Max'].default_value = a, b
        L(v, q.inputs['Value'])
        return q.outputs[0]
    col, prm = attr('Col'), attr('Prm')
    s = N('ShaderNodeSeparateColor')
    L(prm.outputs['Color'], s.inputs[0])
    rough, metal, weave = s.outputs[0], s.outputs[1], s.outputs[2]
    camo = col.outputs['Alpha']
    c = col.outputs['Color']
    # mimetica a macchie allungate in quattro toni
    w = noise_(9, 2, 5.0)
    st = (1.0, 1.0, 1.9)
    for sc, off, lo, tone in ((7.5, 0.0, 0.535, (0.52, 0.50, 0.47)), (10.0, 9.0, 0.565, (0.24, 0.235, 0.225)), (13.0, 21.0, 0.600, (1.38, 1.36, 1.30)), (22.0, 33.0, 0.625, (0.13, 0.13, 0.125))):
        f = mt('MULTIPLY', ramp(noise_(sc, 3.5, off, st), lo, lo + 0.012), camo)
        c = mix(f, c, mix(1.0, col.outputs['Color'], tone, 'MULTIPLY'))
    c = mix(mt('MULTIPLY', ramp(noise_(5, 5, 2.0), 0.40, 0.75), 0.30), c, mix(1.0, c, (0.45, 0.42, 0.38), 'MULTIPLY'))
    # trama a tela
    u = N('ShaderNodeTexCoord').outputs['Object']
    def wave(d, sc):
        q = N('ShaderNodeTexWave')
        q.bands_direction = d
        q.inputs['Scale'].default_value = sc
        L(u, q.inputs['Vector'])
        return q.outputs[1]
    weft = mt('MULTIPLY', mt('ADD', wave('Z', 210), mt('ADD', wave('X', 210), wave('Y', 210))), 0.33)
    fine = noise_(1500, 2, 1.0)
    hgt = mt('MULTIPLY', mt('ADD', weft, mt('MULTIPLY', fine, 0.7)), weave)
    c = mix(mt('MULTIPLY', mt('MULTIPLY', mt('SUBTRACT', 1.0, weft), weave), 0.18, True), c, (0, 0, 0))
    # polvere in basso, usura
    ps = N('ShaderNodeSeparateXYZ')
    L(u, ps.inputs[0])
    dust = mt('MULTIPLY', ramp(ps.outputs[2], 0.62, 0.02), ramp(noise_(14, 6, 4.0), 0.36, 0.66))
    c = mix(mt('MULTIPLY', dust, 0.55), c, (0.23, 0.185, 0.13))
    ao = N('ShaderNodeAmbientOcclusion')
    ao.samples = 6
    ao.inputs['Distance'].default_value = 0.022
    c = mix(mt('MULTIPLY', mt('SUBTRACT', 1.0, ao.outputs['AO']), 0.45, True), c, (0.01, 0.009, 0.008))
    rr = mt('MINIMUM', mt('ADD', rough, mt('MULTIPLY', mt('SUBTRACT', noise_(60, 4, 7.0), 0.5), 0.18)), 1.0)
    bmp = N('ShaderNodeBump')
    bmp.inputs['Distance'].default_value = 0.0006
    L(hgt, bmp.inputs['Height'])
    b = N('ShaderNodeBsdfPrincipled')
    out = N('ShaderNodeOutputMaterial')
    em = N('ShaderNodeEmission')
    em.name = 'EM'
    cc = N('ShaderNodeCombineColor')
    cc.inputs[0].default_value = 1
    L(rr, cc.inputs[1]); L(metal, cc.inputs[2])
    m['_'] = 1
    L(rr, b.inputs['Roughness']); L(metal, b.inputs['Metallic']); L(bmp.outputs[0], b.inputs['Normal'])
    cshow = c
    if tint:  # solo per i render di controllo
        tn = prm.outputs['Alpha']
        for i, t in enumerate(tint):
            cshow = mix(mt('COMPARE', tn, float(i + 1)), cshow, mix(1.0, cshow, t, 'MULTIPLY'))
        for nd in nt.nodes:
            if nd.type == 'MATH' and nd.operation == 'COMPARE':
                nd.inputs[2].default_value = 0.3
    L(cshow, b.inputs['Base Color'])
    L(b.outputs[0], out.inputs[0])

    def show(k):
        for l in list(em.inputs[0].links): nt.links.remove(l)
        if k == 'bsdf':
            L(b.outputs[0], out.inputs[0])
        else:
            L({'color': c, 'orm': cc.outputs[0]}[k], em.inputs[0])
            L(em.outputs[0], out.inputs[0])
    return m, show


def np_mesh(name, v, f, mat=None, attrs=None, smooth=True):
    import bpy
    from kit import link
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(F).ravel())
    me.loops.add(len(f) * 3); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    for n, a in (attrs or {}).items():
        at = me.attributes.new(n, 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', a.astype(F).ravel())
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


TINT = ((0.36, 0.40, 0.24), (0.62, 0.50, 0.33))


def load_high(d, names, mat):
    obs = {}
    for n in names:
        z = np.load(f'{d}/{n}.npz')
        obs[n] = np_mesh(n, z['v'], z['f'], mat, {'Col': z['col'], 'Prm': z['prm']})
    return obs


def look(d, names=None, tag='look', views=None):
    from kit import reset, studio, shoot
    sc = reset()
    m, show = high_material(TINT)
    load_high(d, names or list(GARMENTS), m)
    studio(sc, key=(2.4, 3.0, 3.6), strength=1.5)
    for n, t, f, size, lens_ in views:
        shoot(sc, f'{d}/{tag}_{n}.png', t, f, size=size, lens=lens_, samples=16)


VIEWS = {'front': ('front', (0, 0, 0.93), (0.9, 4.6, 1.35), (620, 980), 75), 'back': ('back', (0, 0, 0.93), (-1.5, -4.4, 1.5), (620, 980), 75),
         'bust': ('bust', (0, 0.02, 1.46), (0.55, 1.55, 1.62), (820, 820), 62), 'hand': ('hand', tuple(V(*WR) + U * 0.07), tuple(V(*WR) + U * 0.10 + N_ * 0.30 + V(0, 0.28, 0)), (820, 620), 60),
         'palm': ('palm', tuple(V(*WR) + U * 0.07), tuple(V(*WR) + U * 0.10 - N_ * 0.30 + V(0, 0.28, 0)), (820, 620), 60), 'boots': ('boots', (0, 0, 0.2), (0.7, 1.1, 0.5), (820, 620), 60)}

if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if mode == 'sculpt':
        from multiprocessing import Pool
        k = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
        names = sys.argv[4].split(',') if len(sys.argv) > 4 else sorted(GARMENTS, key=lambda n: n not in ('cloth', 'vest', 'helmet', 'gloves'))
        with Pool(4) as p:
            p.map(sculpt, [(n, out, k) for n in names], chunksize=1)
    elif mode == 'look':
        look(out, views=[VIEWS[v] for v in sys.argv[3].split(',')], tag='look')
