"""Operatore: forme, stoffe, accessori. Guarda verso +Y, posa ad A, alto 1.80 m con l'elmetto.

Nella cartella servono gia' corpo.npz (corpo.py), panno.npz (stoffa.py) e campi.npz (campi.py).
uso: python soldier.py sculpt <cartella> [passo] [capi]     scolpisce i capi (npz)
     python soldier.py look <cartella> <viste> [aspetto]     render di controllo dell'alta risoluzione
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from sdf import *

# ------------------------------------------------------------------ scheletro (lato destro = +X)
C45 = math.sqrt(0.5)
HEAD_DY, HEAD_DZ = 0.043, -0.024  # copricapi scolpiti attorno a un centro comodo e poi portati sulla testa vera
SH, EL, WR = (0.186, -0.008, 1.434), (0.186 + 0.285 * C45, -0.018, 1.434 - 0.285 * C45), None
WR = (EL[0] + 0.255 * C45, 0.002, EL[2] - 0.255 * C45)
HIP, KN, AN, TOE = (0.100, -0.002, 0.940), (0.114, 0.012, 0.512), (0.122, -0.022, 0.095), (0.134, 0.105, 0.028)
JOINTS = [('hips', None, (0, 0, 0.975)), ('spine', 'hips', (0, -0.004, 1.085)), ('chest', 'spine', (0, -0.008, 1.225)),
          ('neck', 'chest', (0, -0.012, 1.475)), ('head', 'neck', (0, 0.018, 1.585))]
for s, k in (('R', 1), ('L', -1)):
    m = lambda p: (p[0] * k, p[1], p[2])
    JOINTS += [('clav' + s, 'chest', m((0.030, 0.004, 1.436))), ('arm' + s, 'clav' + s, m(SH)), ('fore' + s, 'arm' + s, m(EL)), ('hand' + s, 'fore' + s, m(WR)),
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
SKIN = Style((0.46, 0.27, 0.19), 0.50, weave=0.0, tint=4)
SCARF = Style((0.40, 0.375, 0.32), 0.93, weave=1.2, tint=2)
WOOL = Style((0.060, 0.060, 0.058), 0.96, weave=1.6)
CAP = Style((0.37, 0.36, 0.32), 0.88, weave=1.2, tint=2)
SMOKE = Style((0.030, 0.034, 0.040), 0.10, weave=0.0, tint=3)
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


_F = {}


def campo(n):
    if n not in _F:
        from campi import Field
        _F[n] = Field(np.load(os.path.join(SRC, 'campi.npz')), n)
    return _F[n]


SRC = '.'
tela = lambda x, y, z: campo('tela')(x, y, z)


def lato(v, R, L, gap=0.004):
    """Ogni gamba resta dalla sua parte: sotto il cavallo le due stoffe a riposo si toccano e si scambierebbero pesi e colori."""
    s = np.sign(R - L); k = (v[:, 2] < step_z) & (np.abs(v[:, 0]) < 0.05) & (np.abs(R - L) > 0.25)
    v = v.copy(); v[k, 0] = s[k] * np.maximum(s[k] * v[k, 0], gap)
    return v


step_z = 0.836  # altezza sotto cui le gambe sono separate


def cloth():
    """La tuta non si scolpisce: arriva dalla simulazione. Qui prende i colori e le cuciture."""
    import bpy
    from kit import reset, link, activate
    z = np.load(os.path.join(SRC, 'panno.npz'))
    reset()
    B = [str(b) for b in np.load(os.path.join(SRC, 'corpo.npz'))['B']]
    pv = lato(z['v'], z['W'][:, B.index('thighR')], z['W'][:, B.index('thighL')])
    me = bpy.data.meshes.new('p'); me.from_pydata(pv.tolist(), [], z['q'].tolist()); me.update()
    ob = link(bpy.data.objects.new('p', me))
    m = ob.modifiers.new('s', 'SUBSURF'); m.levels = 1
    activate(ob); bpy.ops.object.modifier_apply(modifier='s')
    me = ob.data
    v = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    n = np.empty(len(me.vertices) * 3, F); me.vertex_normals.foreach_get('vector', n); n = n.reshape(-1, 3)
    q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', q); q = q.reshape(-1, 4)
    x, y, zz = v.T
    X = np.abs(x)
    arm = (X > 0.21) & (zz > 0.98)
    shirt = zz > 1.012
    # cuciture: due bordi rialzati con un solco in mezzo
    seam = lambda d: 0.0011 * np.exp(-((np.abs(d) - 0.005) / 0.0028) ** 2) - 0.0010 * np.exp(-(d / 0.0024) ** 2)
    t, L, phi = limb(X, y, zz, SH, EL)
    leg = (zz < 0.88) & ~arm
    tl, Ll, pl = limb(X, y, zz, HIP, KN); ts, Ls, ps = limb(X, y, zz, KN, AN)
    out = np.where(leg & (tl < Ll), (pl - np.pi / 2) * 0.09, np.where(leg, (ps - np.pi / 2) * 0.075, 1.0))
    d = np.where(leg, seam(out), 0.0)
    d += np.where(arm & (t < L), seam((phi - 2.6) * 0.07), 0.0)
    d += np.where((zz > 1.30) & (X > 0.10) & (X < 0.24), seam(t - 0.012), 0.0)   # attacco della manica
    v = (v + n * d[:, None]).astype(F)
    q = q[v[q][:, :, 2].mean(1) < 1.506]
    f = np.concatenate([q[:, :3], q[:, [0, 2, 3]]]).astype(np.int32)
    a, b = SHIRT, PANTS
    col = np.where(shirt[:, None], [*a.color, a.camo], [*b.color, b.camo]).astype(F)
    prm = np.where(shirt[:, None], [a.rough, a.metal, a.weave, a.tint], [b.rough, b.metal, b.weave, b.tint]).astype(F)
    return v, f, col, prm


def tasche():
    """Tasche, polsini, toppe: strati che seguono le pieghe della tuta."""
    p = Garment('tasche', lambda x, y, z: (noise(x, y, z, 30, 8) - 0.5) * 0.002)
    def leg_box(zc, hz, hw, yc=0.010):
        def fn(x, y, z):
            X = np.abs(x)
            return np.maximum(np.maximum(np.abs(z - zc) - hz, np.abs(y - yc) - hw), 0.115 - X)
        return fn
    p.add(custom((-0.26, -0.12, 0.60), (0.26, 0.14, 0.80), shell(lambda x, y, z: 0.010 + 0.008 * step(z, 0.76, 0.64), leg_box(0.692, 0.074, 0.066), 0.010)), PANTS, 0.0)
    p.add(custom((-0.26, -0.12, 0.72), (0.26, 0.14, 0.82), shell(0.0165, leg_box(0.762, 0.021, 0.070), 0.006)), PANTS, 0.002)
    for yy in (-0.030, 0.050):
        p.add(custom((-0.26, yy - 0.02, 0.73), (0.26, yy + 0.02, 0.78), shell(0.0185, leg_box(0.752, 0.006, 0.006, yy), 0.002)), BLACK, 0.0)
    # tasca del braccio con toppa in velcro
    def arm_box(t0, t1, w):
        def fn(x, y, z):
            t, L, phi = limb(np.abs(x), y, z, SH, EL)
            a = np.abs(np.arctan2(np.sin(phi - 1.65), np.cos(phi - 1.65))) * 0.065 - w
            return np.maximum(np.maximum(t0 - t, t - t1), a)
        return fn
    A0, A1 = (-0.45, -0.12, 1.20), (0.45, 0.12, 1.50)
    p.add(custom(A0, A1, shell(0.0085, arm_box(0.085, 0.190, 0.044), 0.006)), SHIRT, 0.0)
    p.add(custom(A0, A1, shell(0.0125, arm_box(0.078, 0.106, 0.047), 0.004)), SHIRT, 0.001)
    p.add(custom(A0, A1, shell(0.0115, arm_box(0.115, 0.172, 0.028), 0.002)), KNIT, 0.0)
    # gomitiera cucita e polsino
    def elbow(x, y, z):
        t, L, phi = limb(np.abs(x), y, z, SH, EL)
        t2, _, p2 = limb(np.abs(x), y, z, EL, WR)
        u = np.where(t < L, t - L, t2)
        w = np.where(t < L, phi, p2)
        a = np.abs(np.arctan2(np.sin(w + 1.75), np.cos(w + 1.75))) * 0.052
        return (np.hypot(u / 0.078, a / 0.050) - 1) * 0.05
    p.add(custom((-0.50, -0.12, 1.12), (0.50, 0.03, 1.34), shell(0.0045, elbow, 0.003)), SHIRT, 0.0)
    def cuff(x, y, z):
        t, L, phi = limb(np.abs(x), y, z, EL, WR)
        return np.abs(t - (L - 0.030)) - 0.017
    p.add(custom((-0.60, -0.08, 1.00), (0.60, 0.08, 1.14), shell(0.0060, cuff, 0.004)), SHIRT, 0.0)
    return p


def collo(x, y, z, r):
    """Distanza dal cilindro ellittico attorno al collo (inclinato in avanti come il collo vero), raggio laterale r."""
    yc = 0.020 + (z - 1.510) * 0.30
    q = np.hypot(x / r, (y - yc) / (r * 0.965)) + 1e-6
    return (q - 1) * r


def colletto():
    """Colletto alla coreana: sta staccato dal collo quanto basta perche' scaldacollo e passamontagna ci passino dentro."""
    c = Garment('colletto', lambda x, y, z: (noise(x, y, z, 40, 9) - 0.5) * 0.0014)
    side = lambda x, y, z: np.abs(collo(x, y, z, 0.0825) - 0.55 * np.maximum(1.500 - z, 0)) - 0.0024
    c.add(custom((-0.13, -0.12, 1.44), (0.13, 0.15, 1.56), lambda x, y, z: smax(side(x, y, z), np.broadcast_to(smax(z - 1.5290 + 0.12 * y, 1.4640 - z, 0.003), np.broadcast(x, y, z).shape), 0.002)), SHIRT, 0.0)
    return c


def shell(th, region, k=0.006, base=None):
    """Strato che segue il vestito, tagliato da una regione (distanza negativa dentro)."""
    def fn(x, y, z):
        d = (base or tela)(x, y, z)
        return smax(d - (th(x, y, z) if callable(th) else th), np.broadcast_to(region(x, y, z), d.shape), k)
    return fn


def vest_disp(x, y, z):
    n = noise(x, y, z, 34, 5)
    return (n - 0.5) * 0.0022


def vest():
    v = Garment('vest', vest_disp)
    lo, hi = (-0.24, -0.24, 1.04), (0.24, 0.24, 1.56)
    DF, DB = 0.017, 0.012  # il torace vero e' piu' avanti: pezzi davanti e dietro spostati insieme
    slab = lambda x, y, z: np.maximum(np.abs(x) - 0.140 + 0.10 * np.maximum(z - 1.33, 0) * 4.0, np.maximum(1.095 - z, z - 1.415))
    side = lambda x, y, z: np.maximum(1.105 - z, z - 1.230) + 0 * x
    strap = lambda x, y, z: np.maximum(np.abs(np.abs(x) - 0.094 - 0.10 * np.maximum(z - 1.44, 0)) - 0.028, np.maximum(1.35 - z, 0.0925 - np.hypot(x, y - 0.014)))
    v.add(custom(lo, hi, shell(0.018, slab, 0.012)), VEST, 0.0)
    v.add(custom(lo, hi, shell(0.013, side, 0.008)), WEB, 0.004)
    v.add(custom(lo, hi, shell(0.017, strap, 0.012)), VEST, 0.008)
    # imbottitura delle spalline
    pad = lambda x, y, z: np.maximum(np.abs(np.abs(x) - 0.100) - 0.033, np.maximum(np.maximum(1.448 - z, np.abs(y + 0.008) - 0.070), 0.0925 - np.hypot(x, y - 0.014)))
    v.add(custom(lo, hi, shell(0.024, pad, 0.012)), POUCH, 0.004)
    # piastre: davanti con gli angoli alti tagliati
    v.add(box((0, 0.105 + DF, 1.255), (0.126, 0.034, 0.120), 0.026, rot(3)), VEST, 0.016)
    v.add(box((0, 0.098 + DF, 1.365), (0.092, 0.032, 0.052), 0.026, rot(9)), VEST, 0.030)
    v.add(box((0, -0.112 + DB, 1.265), (0.130, 0.032, 0.140), 0.026, rot(-3)), VEST, 0.016)
    # file di nastro
    for i in range(3):
        z = 1.300 + i * 0.030
        w = 0.112 - max(0, i - 1) * 0.008
        yy = 0.1455 + DF - 0.0006 * i * i - (z - 1.275) * 0.07
        v.add(box((0, yy, z), (w, 0.0052, 0.0098), 0.0035, rot(4)), WEB, 0.0)
        v.add(box((0, -0.1490 + DB - (z - 1.275) * 0.02, z + 0.012), (0.112, 0.0052, 0.0098), 0.0035, rot(-3)), WEB, 0.0)
        v.add(box((0, -0.1490 + DB, z - 0.118), (0.116, 0.0052, 0.0098), 0.0035, rot(-3)), WEB, 0.0)
    # punti di cucitura del nastro: tacche verticali
    for x in (-0.084, -0.042, 0.0, 0.042, 0.084):
        v.cut(box((x, 0.1535 + DF, 1.330), (0.0011, 0.0040, 0.0400), 0.0005, rot(4)), 0.001)
        v.cut(box((x, -0.1560 + DB, 1.275), (0.0011, 0.0040, 0.115), 0.0005, rot(-3)), 0.001)
    for s in (1, -1):
        for i in range(3):
            z = 1.126 + i * 0.036
            band = lambda x, y, z_, zc=z, s=s: np.maximum(np.maximum(np.abs(z_ - zc) - 0.0105, 0.105 - s * x), np.abs(y - 0.014) - 0.095)
            v.add(custom((0.09 if s > 0 else -0.24, -0.1, z - 0.02), (0.24 if s > 0 else -0.09, 0.12, z + 0.02), shell(0.0180, band, 0.003)), WEB, 0.0)
    # tasca amministrativa con toppa
    v.add(box((0, 0.136 + DF, 1.386), (0.070, 0.011, 0.032), 0.007, rot(7)), POUCH, 0.002)
    v.add(box((0, 0.1475 + DF, 1.388), (0.046, 0.0035, 0.017), 0.002, rot(7)), DARKWEB, 0.0)
    v.add(box((0, 0.1465 + DF, 1.413), (0.066, 0.0025, 0.0035), 0.001, rot(7)), BLACK, 0.0)
    # tre portacaricatori aperti
    for i, x in enumerate((-0.079, 0.0, 0.079)):
        R = rot(3, 0, -x * 140)
        yb = 0.150 + DF - abs(x) * 0.12
        v.add(box((x, yb, 1.168), (0.0355, 0.0195, 0.060), 0.009, R), POUCH, 0.003)
        v.add(box((x, yb + 0.0025, 1.206), (0.0370, 0.0200, 0.0085), 0.004, R), DARKWEB, 0.0)
        v.add(box((x * 1.0, yb - 0.001, 1.236), (0.0290, 0.0125, 0.040), 0.005, R), MAGP, 0.0)
        for j in range(3):
            v.add(box((x, yb + 0.0125, 1.238 + j * 0.011), (0.022, 0.0025, 0.0024), 0.001, R), MAGP, 0.0)
        v.add(box((x, yb + 0.020, 1.150), (0.0090, 0.0035, 0.040), 0.002, R), WEB, 0.0)
    # radio a sinistra con antenna e pulsante sulla spallina, borsa a destra
    R = rot(0, 0, 22)
    v.add(box((-0.188, 0.060, 1.190), (0.024, 0.034, 0.062), 0.010, R), POUCH, 0.003)
    v.add(box((-0.188, 0.060, 1.262), (0.017, 0.026, 0.026), 0.005, R), BLACK, 0.0)
    v.add(cone((-0.194, 0.048, 1.28), (-0.200, 0.030, 1.420), 0.0052, 0.0036), BLACK, 0.0)
    v.add(cone((-0.179, 0.072, 1.28), (-0.179, 0.072, 1.302), 0.0075, 0.007), BLACK, 0.0)
    v.add(cone((-0.170, 0.082, 1.285), (-0.118, 0.118, 1.370), 0.0032), BLACK, 0.0)
    v.add(cone((-0.118, 0.118, 1.370), (-0.094, 0.104, 1.418), 0.0032), BLACK, 0.0)
    v.add(box((-0.094, 0.110, 1.428), (0.014, 0.012, 0.022), 0.005, rot(24)), BLACK, 0.0)
    v.add(box((0.192, 0.038, 1.178), (0.030, 0.052, 0.056), 0.014, rot(0, 0, -14)), POUCH, 0.004)
    v.add(box((0.196, 0.040, 1.222), (0.031, 0.055, 0.017), 0.007, rot(0, 0, -14)), POUCH, 0.0)
    v.add(box((0.220, 0.052, 1.200), (0.0045, 0.010, 0.030), 0.002, rot(0, 0, -14)), DARKWEB, 0.0)
    # laccio emostatico sulla spallina destra
    v.add(cone((0.092, 0.118, 1.372), (0.098, 0.106, 1.420), 0.0095), DARKWEB, 0.0)
    v.add(cone((0.092, 0.119, 1.368), (0.0925, 0.117, 1.376), 0.0105), ORANGE, 0.0)
    # maniglia sulla schiena
    v.add(cone((-0.040, -0.118 + DB, 1.422), (0.040, -0.118 + DB, 1.422), 0.0075), DARKWEB, 0.004)
    for s in (1, -1):
        v.add(box((s * 0.046, -0.112 + DB, 1.408), (0.012, 0.010, 0.022), 0.004, rot(-6)), DARKWEB, 0.003)
    return v


def zaino():
    """Zainetto da assalto, attaccato alla schiena del giubbotto."""
    v = Garment('zaino', lambda x, y, z: (noise(x, y, z, 26, 5) - 0.5) * 0.0045 + (noise(x, y, z, 60, 6) - 0.5) * 0.0015)
    D = 0.014
    v.add(box((0, -0.182 + D, 1.290), (0.116, 0.052, 0.160), 0.034, rot(-4)), VEST, 0.0)
    v.add(box((0, -0.232 + D, 1.232), (0.090, 0.028, 0.086), 0.020, rot(-4)), POUCH, 0.006)
    v.add(box((0, -0.244 + D, 1.330), (0.086, 0.017, 0.040), 0.014, rot(-7)), POUCH, 0.004)
    for z in (1.298, 1.376):
        v.add(box((0, -0.2600 + D + (z - 1.298) * 0.12, z), (0.082, 0.0030, 0.0030), 0.0014, rot(-6)), BLACK, 0.001)
    for s in (1, -1):
        v.add(box((s * 0.064, -0.236 + D, 1.27), (0.010, 0.0275, 0.118), 0.004, rot(-4)), DARKWEB, 0.0)
        v.add(box((s * 0.064, -0.266 + D, 1.300), (0.013, 0.005, 0.011), 0.002, rot(-4)), BLACK, 0.0)
        v.add(box((s * 0.064, -0.268 + D, 1.222), (0.013, 0.005, 0.011), 0.002, rot(-4)), BLACK, 0.0)
        for i in range(3):
            v.add(box((s * 0.114, -0.180 + D, 1.215 + i * 0.036), (0.0055, 0.040, 0.0095), 0.003, rot(-4)), WEB, 0.0)
        v.add(cone((s * 0.072, -0.200 + D, 1.462), (s * 0.072, -0.205 + D, 1.440), 0.007), DARKWEB, 0.003)
    v.add(cone((-0.034, -0.170 + D, 1.462), (0.034, -0.170 + D, 1.462), 0.0075), DARKWEB, 0.004)
    # telo arrotolato in cima
    v.add(cone((-0.108, -0.204 + D, 1.476), (0.108, -0.204 + D, 1.476), 0.036), POUCH, 0.0)
    for s in (1, -1):
        v.add(disc((s * 0.064, -0.204 + D, 1.476), 0.0382, 0.010, 0, 0.002), DARKWEB, 0.0)
    return v


def belt():
    b = Garment('belt', None)
    band = lambda x, y, z: np.abs(z - 1.012) - 0.023 + 0 * x
    b.add(custom((-0.22, -0.18, 0.97), (0.22, 0.18, 1.05), shell(0.014, band, 0.004)), WEB, 0.0)
    inner = lambda x, y, z: np.abs(z - 1.012) - 0.012 + 0 * x
    b.add(custom((-0.22, -0.18, 0.97), (0.22, 0.18, 1.05), shell(0.0175, inner, 0.003)), DARKWEB, 0.0)
    b.add(box((0, 0.148, 1.012), (0.030, 0.009, 0.020), 0.004), BLACK, 0.0)
    b.add(box((0, 0.156, 1.012), (0.016, 0.004, 0.012), 0.002), METAL, 0.0)
    b.add(box((-0.148, 0.090, 1.000), (0.026, 0.034, 0.044), 0.012, rot(0, 0, 48)), POUCH, 0.003)
    b.add(box((-0.153, 0.095, 1.032), (0.028, 0.036, 0.013), 0.005, rot(0, 0, 48)), POUCH, 0.0)
    b.add(box((-0.146, -0.052, 0.995), (0.030, 0.046, 0.050), 0.014, rot(0, 0, -42)), POUCH, 0.003)
    b.add(box((0.0, -0.110, 1.002), (0.070, 0.024, 0.040), 0.014), POUCH, 0.003)
    b.add(box((0.0, -0.122, 1.030), (0.073, 0.022, 0.014), 0.006), POUCH, 0.0)
    return b


def cinghie():
    """Cinghie di fondina e ginocchiere: aderiscono alla stoffa e si piegano con lei."""
    h = Garment('cinghie', None)
    for zc in (0.835, 0.745):
        band = lambda x, y, z, zc=zc: np.maximum(np.abs(z - zc) - 0.0125, 0.012 - x) + 0 * y
        h.add(custom((0.0, -0.13, zc - 0.03), (0.24, 0.16, zc + 0.03), shell(0.0070, band, 0.003)), DARKWEB, 0.0)
    for zc in (0.560, 0.452):
        band = lambda x, y, z, zc=zc: np.abs(z - zc) - 0.011 + 0 * x
        h.add(custom((-0.24, -0.16, zc - 0.03), (0.24, 0.16, zc + 0.03), shell(0.0060, band, 0.003)), DARKWEB, 0.0)
    return h


def holster():
    """Fondina sulla coscia destra, rigida."""
    h = Garment('holster', None)
    R = rot(-6, 5, 0)
    D = 0.010
    h.add(box((0.186 + D, 0.024, 0.800), (0.010, 0.050, 0.082), 0.008, R), BLACK, 0.0)
    h.add(box((0.204 + D, 0.028, 0.806), (0.0165, 0.030, 0.074), 0.009, R), BLACK, 0.003)
    h.add(box((0.204 + D, -0.010, 0.862), (0.0125, 0.024, 0.040), 0.008, rot(24, 5, 0)), MAGP, 0.0)
    h.add(box((0.204 + D, 0.030, 0.888), (0.012, 0.030, 0.012), 0.004, R), METAL, 0.0)
    h.add(box((0.181 + D, 0.014, 0.935), (0.006, 0.020, 0.095), 0.003, rot(0, -4, 0)), DARKWEB, 0.0)
    return h


def pads(nervi=True):
    p = Garment('pads', None)
    p.add(mir(ell((0.114, 0.062, 0.507), (0.062, 0.046, 0.090))), GUARD, 0.0)
    p.add(mir(ell((0.114, 0.082, 0.517), (0.043, 0.036, 0.058))), GUARD, 0.004)
    for z in (0.500, 0.517, 0.534) if nervi else ():
        p.add(mir(box((0.114, 0.116, z), (0.026, 0.004, 0.0035), 0.002)), BLACK, 0.003)
    return p


def boots_disp(x, y, z):
    n = noise(x, y, z, 40, 9)
    X = np.abs(x)
    shaft = step(z, 0.075, 0.11) * step(z, 0.235, 0.20)
    crease = fold(z, np.arctan2(X - 0.12, y + 0.02), 22, 0.4, n, 1.0) * 0.0028 * g(z, 0.115, 0.03)
    return (n - 0.5) * 0.0016 + crease * shaft


def boots():
    b = Garment('boots', boots_disp)
    b.add(mir(cone((0.122, -0.024, 0.232), (0.122, -0.026, 0.110), 0.052, 0.047)), LEATH, 0.02)
    b.add(mir(ell((0.122, -0.046, 0.066), (0.040, 0.048, 0.054))), LEATH, 0.03)
    b.add(mir(cone((0.121, -0.020, 0.100), (0.131, 0.090, 0.056), 0.046, 0.038, (0, 0.94))), LEATH, 0.03)
    b.add(mir(ell((0.133, 0.112, 0.045), (0.046, 0.068, 0.036))), LEATH, 0.03)
    b.add(mir(ell((0.134, 0.142, 0.040), (0.041, 0.042, 0.031))), BLACK, 0.004)  # puntale
    b.add(mir(cone((0.122, -0.024, 0.236), (0.122, -0.024, 0.226), 0.0545)), BLACK, 0.004)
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
    return q


def skull(x, y, z):
    """Testa vera, nel riferimento comodo dei copricapi."""
    return campo('testa')(x, y + HEAD_DY, z + HEAD_DZ)


def head_disp(x, y, z):
    n = noise(x, y, z, 30, 4)
    neck = step(z, 1.585, 1.555)
    return (n - 0.5) * 0.0018 + neck * fold(z, np.arctan2(x, y + 0.03), 30, 0.6, n, 0.5) * 0.0060 + (1 - neck) * fold(z, np.arctan2(x, y), 40, 0.9, n, 2.0, 2.5) * 0.0014 * step(z, 1.64, 1.60)


def nape(x, y, z, r=0.0745, z0=1.500):
    """Regione della testa e del collo, senza le spalle."""
    return np.maximum(z0 - z, np.where(z < 1.56, collo(x, y, z, r), -1.0))


def head():
    """Passamontagna: la stoffa tende i vuoti del viso."""
    h = Garment('head', head_disp)
    h.add(custom((-0.10, -0.13, 1.48), (0.10, 0.13, 1.80), shell(0.0035, nape, 0.004, skull)), KNIT, 0.0)
    h.add(ell((0, 0.052, 1.640), (0.054, 0.049, 0.052)), KNIT, 0.022)
    h.add(ell((0, 0.030, 1.690), (0.064, 0.064, 0.050)), KNIT, 0.020)
    h.add(cone((0, -0.026, 1.535), (0, -0.018, 1.590), 0.055, 0.052), KNIT, 0.03)
    return h


def gaiter():
    """Scaldacollo tirato su fino al naso: gli occhi restano scoperti."""
    h = Garment('gaiter', head_disp)
    top = lambda x, y, z: np.maximum(nape(x, y, z, 0.0765, 1.498), z - (1.6590 + 0.10 * np.minimum(y - 0.02, 0.07)))
    h.add(custom((-0.10, -0.13, 1.47), (0.10, 0.13, 1.70), shell(0.0045, top, 0.003, skull)), SCARF, 0.0)
    h.add(custom((-0.07, -0.02, 1.57), (0.07, 0.13, 1.69), lambda x, y, z: np.maximum(ell((0, 0.054, 1.640), (0.055, 0.050, 0.054))[2](x, y, z), z - (1.6590 + 0.10 * np.minimum(y - 0.02, 0.07)))), SCARF, 0.016)
    h.add(cone((0, -0.024, 1.545), (0, -0.018, 1.590), 0.059, 0.056), SCARF, 0.03)
    return h


def scarf_disp(x, y, z):
    n = noise(x, y, z, 20, 14)
    a = np.arctan2(x, y + 0.02)
    return (n - 0.5) * 0.008 + fold(z + 0.030 * np.sin(a * 1.0 + 0.6), a, 34, 0.8, n, 1.1, 1.2) * 0.0085 + (noise(x, y, z, 55, 15) - 0.5) * 0.003


def scarf():
    """Kefiah avvolta al collo, con la punta sul petto."""
    h = Garment('scarf', scarf_disp)
    def ring(cx, cy, cz, R, r, tilt):
        def fn(x, y, z):
            q = np.hypot((x - cx) / 1.06, y - cy) - R
            return np.sqrt(q * q + ((z - cz - tilt * (y - cy)) * 0.80) ** 2) - r
        return custom((-0.14, -0.15, cz - 0.07), (0.14, 0.13, cz + 0.07), fn)
    h.add(ring(0, -0.022, 1.518, 0.066, 0.022, -0.20), SCARF, 0.0)
    h.add(ring(0.003, -0.020, 1.545, 0.062, 0.019, -0.10), SCARF, 0.006)
    h.add(cone((0, -0.036, 1.490), (0, -0.018, 1.560), 0.066, 0.060), SCARF, 0.01)
    return h


eyeline = lambda x: 1.6805 - 0.008 * np.minimum(np.abs(x) / 0.05, 1.4) ** 2


def goggles():
    q = Garment('goggles', None)
    zc = eyeline
    nose = lambda x, z: 0.010 * np.exp(-(x / 0.014) ** 2) * (z < 1.674)
    reg = lambda x, y, z: smax(np.abs(z - zc(x)) - 0.0290 + nose(x, z), 0.024 - y, 0.012)
    face = lambda x, y, z: smin(skull(x, y, z), ell((0, 0.030, 1.686), (0.066, 0.062, 0.050))[2](x, y, z), 0.02)
    q.add(custom((-0.12, 0.0, 1.62), (0.12, 0.16, 1.75), shell(0.0200, reg, 0.010, face)), BLACK, 0.0)
    band = lambda x, y, z: smax(np.abs(z - 1.6860) - 0.0135, y - 0.045, 0.002)
    q.add(custom((-0.12, -0.14, 1.65), (0.12, 0.06, 1.72), shell(0.0085, band, 0.002, skull)), DARKWEB, 0.0)
    win = lambda x, y, z: smax(np.abs(z - zc(x)) - 0.0210 + nose(x, z), 0.040 - y, 0.012)
    q.cut(custom((-0.12, 0.03, 1.62), (0.12, 0.16, 1.75), lambda x, y, z: smax(win(x, y, z), 0.0060 - face(x, y, z), 0.002)), 0.0015)
    return q


def lens():
    q = Garment('lens', None)
    nose = lambda x, z: 0.010 * np.exp(-(x / 0.014) ** 2) * (z < 1.674)
    face = lambda x, y, z: smin(skull(x, y, z), ell((0, 0.030, 1.686), (0.066, 0.062, 0.050))[2](x, y, z), 0.02)
    win = lambda x, y, z: smax(np.abs(z - eyeline(x)) - 0.0230 + nose(x, z), 0.037 - y, 0.012)
    q.add(custom((-0.12, 0.03, 1.62), (0.12, 0.16, 1.75), shell(0.0170, win, 0.004, face)), Style((0.95, 0.30, 0.04), 0.12, 0.0, weave=0.0, tint=3), 0.0)
    return q


def glasses():
    """Occhiali balistici: lente unica avvolgente a due lobi, montatura sottile solo in alto."""
    q = Garment('glasses', None)
    def wrap(x, y, z):   # cilindro ellittico liscio attorno al viso, un po' inclinato
        a, b, y0 = 0.0760, 0.0905 + 0.16 * (z - 1.680), 0.018
        r = np.sqrt((x / a) ** 2 + ((y - y0) / b) ** 2) + 1e-6
        return (r - 1) * np.hypot(x, y - y0) / r
    X_ = lambda x: np.abs(x)
    top = lambda x: 1.6990 - 0.0050 * (X_(x) / 0.07) ** 2 - 0.0022 * np.exp(-(x / 0.012) ** 2)
    def low(x):
        X = X_(x)
        return 1.6590 + 0.0155 * np.exp(-(X / 0.0135) ** 2) + 0.0200 * step(X, 0.040, 0.074)
    def win(x, y, z, e=0.0):
        return smax(smax(z - top(x) - e, low(x) - e - z, 0.004), 0.034 - y, 0.004)
    q.add(custom((-0.10, 0.02, 1.64), (0.10, 0.13, 1.72), lambda x, y, z: smax(np.abs(wrap(x, y, z)) - 0.0016, win(x, y, z), 0.0015)), SMOKE, 0.0)
    q.add(custom((-0.10, 0.02, 1.64), (0.10, 0.13, 1.72), lambda x, y, z: smax(np.abs(wrap(x, y, z)) - 0.0028, np.maximum(win(x, y, z, 0.0015), top(x) - 0.0045 - z), 0.0015)), BLACK, 0.0)
    q.add(mir(cone((0.0765, 0.040, 1.6915), (0.0790, -0.030, 1.6890), 0.0032)), BLACK, 0.002)
    return q


def cap_disp(x, y, z):
    a = np.arctan2(x, y - 0.0)
    seam = np.exp(-(np.sin(a * 3) / 0.05) ** 2) * step(z, 1.72, 1.735)
    return (noise(x, y, z, 26, 9) - 0.5) * 0.0024 - 0.0011 * seam


def cap():
    """Berretto con visiera curva e toppa."""
    q = Garment('cap', cap_disp)
    dome = lambda x, y, z: smin(ell((0, 0.002, 1.702), (0.083, 0.111, 0.098))[2](x, y, z), skull(x, y, z) - 0.008, 0.02)
    line = lambda y: 1.7060 - 0.020 * step(y, 0.02, -0.07)
    q.add(custom((-0.11, -0.13, 1.66), (0.11, 0.14, 1.82), lambda x, y, z: smax(dome(x, y, z), (line(y) - z) * 0.95, 0.004)), CAP, 0.0)
    def brim(x, y, z):
        X = np.abs(x)
        zz = 1.7130 - 4.2 * x * x - 0.30 * np.maximum(y - 0.085, 0)
        out = np.hypot(x / 0.078, (y - 0.085) / 0.092) - 1
        return smax(np.abs(z - zz) * 0.8 - 0.0020, np.maximum(out * 0.075, 0.075 - y), 0.002)
    q.add(custom((-0.085, 0.07, 1.65), (0.085, 0.185, 1.73), brim), CAP, 0.004)
    q.add(custom((-0.11, -0.13, 1.66), (0.11, 0.14, 1.75), lambda x, y, z: smax(dome(x, y, z) - 0.0016, np.abs(z - line(y) - 0.010) - 0.0100, 0.002)), CAP, 0.001)
    q.add(ell((0, 0.002, 1.8005), (0.0085, 0.0085, 0.0050)), CAP, 0.001)
    q.add(custom((-0.04, 0.08, 1.73), (0.04, 0.13, 1.78), lambda x, y, z: smax(dome(x, y, z) - 0.0026, np.maximum(np.abs(x) - 0.030, np.abs(z - 1.752) - 0.0165), 0.001)), KNIT, 0.0)
    return q


def beanie():
    """Berretto di lana a coste con risvolto."""
    a_ = lambda x, y: np.arctan2(x, y + 0.004)
    q = Garment('beanie', lambda x, y, z: 0.0011 * np.sin(a_(x, y) * 74) * step(z, 1.800, 1.780) + (noise(x, y, z, 24, 12) - 0.5) * 0.005 * step(z, 1.735, 1.76))
    dome = lambda x, y, z: smin(ell((0, -0.008, 1.712), (0.082, 0.110, 0.100))[2](x, y, z), skull(x, y, z) - 0.007, 0.02)
    line = lambda y: 1.7070 - 0.030 * step(y, 0.05, -0.07)
    q.add(custom((-0.12, -0.14, 1.65), (0.12, 0.14, 1.83), lambda x, y, z: smax(dome(x, y, z), line(y) - z, 0.003)), WOOL, 0.0)
    q.add(custom((-0.12, -0.14, 1.65), (0.12, 0.14, 1.78), lambda x, y, z: smax(dome(x, y, z) - 0.0048, np.abs(z - line(y) - 0.022) - 0.022, 0.006)), WOOL, 0.001)
    return q


def cuffie():
    """Cuffie con microfono e archetto dietro la testa."""
    q = Garment('cuffie', None)
    q.add(mir(ell((0.0840, -0.008, 1.6680), (0.0200, 0.0340, 0.0410))), BLACK, 0.0)
    q.add(mir(ell((0.0940, -0.008, 1.6680), (0.0165, 0.0260, 0.0330))), VEST, 0.002)
    q.add(mir(box((0.1085, -0.008, 1.6680), (0.0030, 0.0120, 0.0160), 0.002)), BLACK, 0.001)
    band = lambda x, y, z: np.maximum(np.abs(z - 1.6660 + 0.12 * y) - 0.0070, y + 0.020)
    q.add(custom((-0.12, -0.15, 1.63), (0.12, 0.0, 1.72), shell(0.0125, band, 0.003, lambda x, y, z: np.maximum(ell((0, -0.004, 1.690), (0.080, 0.106, 0.098))[2](x, y, z), skull(x, y, z)))), BLACK, 0.002)
    q.add(cone((-0.0920, 0.018, 1.645), (-0.0600, 0.092, 1.618), 0.0030), BLACK, 0.0)
    q.add(ell((-0.0520, 0.102, 1.615), (0.0130, 0.0085, 0.0080)), KNIT, 0.0)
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
    def chin(x, y, z):
        X = np.abs(x)
        a = np.abs((z - 1.6550) * 0.42 + (y - 0.012) * 0.90 - 0.0) - 0.0075            # davanti all'orecchio, giu' fino al mento
        b = np.abs(y - 0.044) - 0.0085
        return np.maximum(np.where(z > 1.600, a, b), np.maximum(z - 1.690, 0.015 - X * 0.0 - (y + 0.03)))
    q.add(custom((-0.10, -0.03, 1.54), (0.10, 0.09, 1.70), shell(0.0075, chin, 0.002, skull)), DARKWEB, 0.0)
    return q


BODY = ('cloth', 'colletto', 'tasche', 'cinghie', 'vest', 'belt', 'holster', 'pads', 'boots', 'gloves')
HEADS = ('head', 'goggles', 'lens', 'helmet', 'viso', 'barba', 'glasses', 'cap', 'cuffie', 'scarf', 'gaiter', 'beanie')
# aspetti: quali pezzi oltre al corpo
LOOKS = {'casco': ('head', 'goggles', 'lens', 'helmet', 'zaino'), 'visiera': ('viso', 'glasses', 'helmet'), 'berretto': ('barba', 'glasses', 'cap', 'cuffie', 'scarf', 'zaino'), 'lana': ('viso', 'gaiter', 'beanie', 'cuffie')}
from volto import viso, barba  # noqa: E402  (il viso arriva dal corpo umano di base)
GARMENTS = {f.__name__: f for f in (cloth, colletto, tasche, cinghie, vest, belt, holster, pads, boots, gloves, zaino, head, goggles, lens, helmet, viso, barba, glasses, cap, cuffie, scarf, gaiter, beanie)}
STEP = {'colletto': 1.5, 'tasche': 2.4, 'cinghie': 2.2, 'vest': 2.4, 'belt': 2.6, 'holster': 2.4, 'pads': 2.6, 'boots': 2.0, 'gloves': 1.3, 'zaino': 2.6, 'head': 2.2, 'goggles': 1.5, 'lens': 2.0, 'helmet': 1.8, 'glasses': 1.0, 'cap': 1.5, 'cuffie': 1.7, 'scarf': 1.8, 'gaiter': 2.0, 'beanie': 1.7}


def sculpt(a):
    import time
    name, out, k = a
    t = time.time()
    global SRC
    SRC = out
    if name in STEP:
        v, f, col, prm = GARMENTS[name]().mesh(STEP[name] * k * 0.001)
    else:
        v, f, col, prm = GARMENTS[name]()
    if name in HEADS and name in STEP:
        v += V(0, HEAD_DY, HEAD_DZ)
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
         'bust': ('bust', (0, 0.02, 1.50), (0.55, 1.55, 1.66), (820, 820), 62), 'hand': ('hand', tuple(V(*WR) + U * 0.07), tuple(V(*WR) + U * 0.10 + N_ * 0.30 + V(0, 0.28, 0)), (820, 620), 60),
         'palm': ('palm', tuple(V(*WR) + U * 0.07), tuple(V(*WR) + U * 0.10 - N_ * 0.30 + V(0, 0.28, 0)), (820, 620), 60), 'elbow': ('elbow', (-0.36, -0.01, 1.22), (-0.9, -0.9, 1.35), (640, 640), 70), 'boots': ('boots', (0, 0, 0.2), (0.7, 1.1, 0.5), (820, 620), 60),
         'face': ('face', (0, 0.03, 1.64), (0.30, 0.95, 1.67), (640, 640), 70), 'side': ('side', (0, 0.02, 1.64), (1.0, 0.12, 1.68), (640, 640), 70), 'nape': ('nape', (0, 0.02, 1.62), (-0.5, -0.9, 1.74), (640, 640), 70)}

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
        a = sys.argv[4] if len(sys.argv) > 4 else 'casco'
        look(out, BODY + LOOKS[a], views=[VIEWS[v] for v in sys.argv[3].split(',')], tag=a)
