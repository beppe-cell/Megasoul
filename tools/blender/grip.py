import os
"""Impugnature: chiude le dita sull'arma finche' toccano, senza mai entrarci.

uso: python grip.py <cartella glb> <uscita.json> [arma...] [--look cartella]
Per ogni arma: posa della mano destra e sinistra (posizione del polso e assi) e angoli di ogni falange, negli assi dell'arma (glTF).
"""
import sys, os, json, math, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from soldier import JOINTS, FJ, FR, HR, WR

SRC, OUT = sys.argv[1:3]
LOOK = sys.argv[sys.argv.index('--look') + 1] if '--look' in sys.argv else None
ALL = ('falco', 'nibbio', 'vespa', 'toro', 'lince', 'vipera', 'orso', 'airone', 'gufo', 'ariete', 'cinghiale', 'riccio')
NAMES = [a for a in sys.argv[3:] if a in ALL] or list(ALL)
PISTOLE = ('vespa', 'ariete')                               # si tengono a due mani, la sinistra a coppa sulla destra
WR = np.array(WR)
FN = ('thb', 'idx', 'mid', 'rng', 'pin')
# dita in coordinate della mano (u verso le dita, w lato pollice, n dorso), mano destra
REST = {f: np.array([HR.T @ (np.array(p) - WR) for n, _, p in FJ if n.startswith(f) and n.endswith('R')]) for f in FN}
from soldier import FING
TIP = {f: HR.T @ (np.array(FING[f][3]) - WR) for f in FN}
PW = [1.0]
SUP = {'falco': float(os.environ.get('SUP', .34))}          # avanzamento della mano sinistra quando l'attacco dell'arma non va bene


def rot(ax, a):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


# asse di flessione: per le dita il lato pollice; per il pollice la perpendicolare alla falange, verso il palmo
def flex_axis(f):
    if f != 'thb': return np.array((0, 1.0, 0))
    d = TIP['thb'] - REST['thb'][1]; d /= np.linalg.norm(d)
    t = np.array((.15, -.55, -.8)); t /= np.linalg.norm(t)
    a = np.cross(d, t)
    return a / np.linalg.norm(a)


def chain(f, base, ang):
    """Punti delle giunture e punta in coordinate mano. base = rotazione iniziale (3x3), ang = 3 flessioni."""
    J = list(REST[f]) + [TIP[f]]
    R = base
    p = J[0].copy(); pts = [p]; Rs = []
    ax = flex_axis(f)
    for i in range(3):
        R = R @ rot(ax, ang[i])
        Rs.append(R)
        p = p + R @ (J[i + 1] - J[i]); pts.append(p)
    return np.array(pts), Rs


def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    js = json.loads(b[20:20 + n]); bn = b[28 + n:]
    def acc(i):
        a = js['accessors'][i]; v = js['bufferViews'][a['bufferView']]
        t = {5126: '<f4', 5121: 'u1', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(bn, t, a['count'] * k, o).reshape(-1, k)
    return js, acc


def weapon(name):
    js, acc = read_glb(f'{SRC}/{name}.glb')
    P, I, S, n0 = [], [], {}, 0
    B = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
    for nd in js['nodes']:
        t = B(np.array(nd.get('translation', (0, 0, 0)), float))
        if 'mesh' in nd:
            for pr in js['meshes'][nd['mesh']]['primitives']:
                p = B(acc(pr['attributes']['POSITION']).astype(float)) + t
                P.append(p); I.append(acc(pr['indices']).reshape(-1, 3).astype(int) + n0); n0 += len(p)
            if nd['name'] == 'trigger': S['trigger'] = P[-1]
        else: S[nd['name']] = t
        if nd['name'] in ('mag', 'cyl', 'barrel'): S['parte'] = (nd['name'], np.array(nd.get('translation', (0, 0, 0)), float))
    return np.concatenate(P), np.concatenate(I), S


class Contact:
    def __init__(s, P, I):
        s.t = BVHTree.FromPolygons([Vector(p) for p in P.tolist()], I.tolist())
        s.caps = []
    def dist(s, p):
        r = s.t.find_nearest(Vector(p), .2)
        d = r[3] if r[0] is not None else .2
        for a, b, ra in s.caps:
            ab = b - a; k = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
            d = min(d, np.linalg.norm(p - a - ab * k) - ra)
        return d
    def inside(s, p):
        c = 0
        for d in ((0, 0, 1), (.3, .2, -1), (1, .1, .2)):
            q = Vector(p); d = Vector(d).normalized(); k = 0
            for _ in range(24):
                h = s.t.ray_cast(q, d, .5)
                if h[0] is None: break
                k += 1 if h[1].dot(d) > 0 else -1
                q = h[0] + d * 1e-5
            c += k > 0
        return c >= 2
    def seg(s, a, b, r0, r1, n=6):
        """Margine minimo (distanza - raggio) lungo la capsula."""
        m = 9
        for i in range(n + 1):
            t = i / n; p = a + (b - a) * t
            m = min(m, s.dist(p) - (r0 + (r1 - r0) * t))
        return m


def curl(C, f, M, O, base, mx, start=(0, 0, 0), eps=.0004, floor=(0, 0, 0)):
    """Chiude una falange alla volta fino al contatto."""
    ang = list(start)
    def margin(a, i0):
        p, _ = chain(f, base, a)
        w = p @ M.T + O
        return min(C.seg(w[i], w[i + 1], FR[f][i], FR[f][i + 1]) for i in range(i0, 3))
    st = math.radians(1.5)
    for i in range(3):
        while ang[i] < mx[i]:
            q = list(ang); q[i] += st
            if margin(q, i) < eps: break
            ang = q
        ang[i] = max(ang[i], floor[i])
    p, _ = chain(f, base, ang)
    w = p @ M.T + O
    return ang, [C.seg(w[i], w[i + 1], FR[f][i], FR[f][i + 1]) for i in range(3)]


PALM = [((.026, -.022, -.004), .0190), ((.034, .014, -.006), .0185), ((.060, .000, -.001), .0150), ((.082, .026, .000), .0125), ((.084, -.004, .000), .0125), ((.078, -.028, -.001), .0115), ((.050, .036, -.010), .0125)]


def push(C, M, O, d, lim=.09, eps=.0006):
    """Avvicina la mano all'arma lungo d fino al contatto del palmo."""
    s = 0
    f = lambda s: min(C.dist(M @ np.array(p) + O + d * s) - r for p, r in PALM)
    while s < lim and f(s) > eps: s += max(.0004, min(.004, f(s) * .5))
    return O + d * s, s


def fr(u, w):
    """Assi della mano: u verso le dita, w lato pollice; n di conseguenza."""
    u = np.array(u, float); u /= np.linalg.norm(u)
    w = np.array(w, float); w = w - u * np.dot(u, w); w /= np.linalg.norm(w)
    return np.stack([u, w, np.cross(u, w)], 1)


def solve_right(name, P, I, S):
    C = Contact(P, I)
    g = S['grip']
    # asse dell'impugnatura: centro della sezione a due quote
    def mid(z):
        ys = np.arange(g[1] + .034, g[1] - .085, -.0015)
        ins = np.array([C.inside((.001, y, z)) for y in ys] + [False])
        best, st = (0, 0), None
        for i, v in enumerate(ins):
            if v and st is None: st = i
            if not v and st is not None:
                if i - st > best[1] - best[0]: best = (st, i)
                st = None
        return (ys[best[0]] + ys[best[1] - 1]) / 2, ys[best[0]] - ys[best[1] - 1]
    dz = .018 if name not in PISTOLE else .014
    (y1, d1), (y0, d0) = mid(g[2] + dz), mid(g[2] - dz)
    ax = np.array((0, y1 - y0, 2 * dz)); ax /= np.linalg.norm(ax)
    if name == 'toro': ax = np.array((0, .42, .9)); ax /= np.linalg.norm(ax)
    print(name, 'impugnatura: centro y', round((y1 + y0) * 500, 1), 'spessore', round((d1 + d0) * 500, 1), 'inclinazione', round(math.degrees(math.atan2(y1 - y0, 2 * dz)), 1))
    yaw = math.radians(34)
    fwd = np.cross(np.array((1.0, 0, 0)), ax) * -1        # avanti, perpendicolare all'impugnatura
    fwd = np.cross(ax, np.array((1.0, 0, 0)))
    # l'impugnatura corre in obliquo nel palmo: l'asse della mano resta piu' dritto di quello dell'arma
    ah = np.array((0, ax[1] * .30, ax[2])); ah /= np.linalg.norm(ah)
    fwd = np.cross(ah, np.array((1.0, 0, 0)))
    u = rot(ah, yaw) @ fwd
    M = fr(u, ah)
    # il medio passa subito sotto la guardia del grilletto
    fy = (y1 + y0) / 2 + (d1 + d0) / 4
    zg = min((h[0].z for h in (C.t.ray_cast(Vector((0, fy + k, -.3)), Vector((0, 0, 1)), .5) for k in (.014, .020, .026, .032, .038, .044, .050)) if h[0] is not None), default=g[2] + .04)
    zg = float(np.clip(zg, g[2] - .005, g[2] + .06))
    zc = zg - .0215
    c = np.array((0, (y1 + y0) / 2 + (zc - g[2]) * ax[1] / ax[2], zc))
    print('   guardia', round(zg * 1000, 1), 'centro mano', (c * 1000).round(1))
    # la mano parte dietro a destra e arriva al contatto
    d = -M[:, 2] * .45 + M[:, 0] * .90; d /= np.linalg.norm(d)
    O = c - M @ np.array((.062, 0.0, -.036)) - d * .07
    O, s = push(C, M, O, d)
    O2, s2 = push(C, M, O + M[:, 2] * .001, -M[:, 2], .02)      # poi appoggia il palmo sul fianco
    res = {'O': O, 'M': M, 'f': {}}
    lim = [math.radians(v) for v in (92, 100, 70)]
    for f in ('mid', 'rng', 'pin'):
        sp = {'mid': 0, 'rng': 2, 'pin': 5}[f]
        base = rot((0, 0, 1), math.radians(sp)) @ rot((0, 1, 0), math.radians(-14))
        a, m = curl(C, f, M, O, base, lim)
        res['f'][f] = (base, a, m)
        p, _ = chain(f, base, a); w = p @ M.T + O
        res.setdefault('caps', []).extend((w[i], w[i + 1], (FR[f][i] + FR[f][i + 1]) / 2) for i in range(3))
    # indice sul grilletto: il polpastrello tocca la faccia anteriore
    t = S['trigger']; k = t[:, 2] < np.percentile(t[:, 2], 55)
    tp = np.array((0, t[k][:, 1].max(), np.percentile(t[:, 2], 30)))
    best = None
    r = np.random.default_rng(1)
    x = np.array([math.radians(v) for v in (4, -5, 25, 40, 25)]); sg = np.array([.18, .2, .5, .5, .35])
    lo, hi = np.radians((-14, -22, 0, 0, 0)), np.radians((22, 60, 80, 95, 60))
    def cost(q):
        base = rot((0, 0, 1), q[0]) @ rot((0, 1, 0), q[1])
        p, Rs = chain('idx', base, q[2:]); w = p @ M.T + O
        pad = w[3] + (w[2] - w[3]) * .35 + M @ (Rs[2] @ np.array((0, 0, -.0065)))
        e = np.linalg.norm((pad - (tp + np.array((.001, .001, 0)))) * (.7, 1, 1)) * 1000
        m = min(C.seg(w[i], w[i + 1], FR['idx'][i], FR['idx'][i + 1], 5) for i in range(3))
        ov = 0
        for i in range(3):
            for ca, cb, cr in res['caps'][:3]:
                for s_ in (0, .5, 1):
                    q_ = w[i] + (w[i + 1] - w[i]) * s_; ab = cb - ca; kk = np.clip(np.dot(q_ - ca, ab) / np.dot(ab, ab), 0, 1)
                    ov = max(ov, (FR['idx'][i] + cr) - np.linalg.norm(q_ - ca - ab * kk))
        return e + PW[0] * (max(0, -.0022 - m) * 9000 + max(0, ov - .003) * 3000) + abs(q[4] - q[3] * .6) * 1.2, m, e
    cb = (1e9,)
    for x0 in ((4, -5, 25, 40, 25), (0, -15, 20, 30, 20), (12, 5, 35, 50, 30), (-6, 0, 10, 60, 30)):
        y0_ = np.radians(np.array(x0, float))
        PW[0] = .08; c0 = cost(y0_)
        for it in range(1500):
            if it in (400, 700): PW[0] = .35 if it == 400 else 1.0; c0 = cost(y0_)
            y = np.clip(y0_ + r.normal(0, 1, 5) * sg * (.9 if it < 700 else .3 if it < 1100 else .08), lo, hi)
            cy = cost(y)
            if cy[0] < c0[0]: y0_, c0 = y, cy
        if c0[0] < cb[0]: x, cb = y0_, c0
    base = rot((0, 0, 1), x[0]) @ rot((0, 1, 0), x[1])
    res['f']['idx'] = (base, list(x[2:]), [cb[1]]); res['idx_err'] = cb[2]
    p, _ = chain('idx', base, x[2:]); w = p @ M.T + O
    res['caps'].extend((w[i], w[i + 1], (FR['idx'][i] + FR['idx'][i + 1]) / 2) for i in range(3))
    # pollice: attorno al lato sinistro
    res['f']['thb'] = thumb(C, M, O, res['caps'], np.array((-.30, .95, -.05)))
    return res, C


def thumb(C, M, O, caps, want=None):
    """Cerca la posa del pollice piu' chiusa possibile che tocca l'arma senza entrarci."""
    r = np.random.default_rng(2)
    lo, hi = np.radians((-25, -40, -30, -5, -5)), np.radians((75, 45, 45, 60, 65))
    x = np.radians((25., 0, 0, 15, 15)); sg = np.array([.4, .3, .3, .35, .35])
    def cost(q):
        base = rot((1, 0, 0), -q[0]) @ rot((0, 0, 1), q[1]) @ rot((0, 1, 0), q[2])
        p, _ = chain('thb', base, (0, q[3], q[4])); w = p @ M.T + O
        ms = [C.seg(w[i], w[i + 1], FR['thb'][i], FR['thb'][i + 1], 6) for i in range(3)]
        pen = max(0, -.0004 - min(ms[1:])) * 14000 + max(0, -.004 - ms[0]) * 6000
        ins = 6 * C.inside(w[3]) + 6 * C.inside((w[2] + w[3]) / 2) + 4 * C.inside(w[2])
        ov = 0
        for i in (1, 2):
            for ca, cb, cr in caps:
                for s_ in (0, .5, 1):
                    q_ = w[i] + (w[i + 1] - w[i]) * s_; ab = cb - ca; kk = np.clip(np.dot(q_ - ca, ab) / np.dot(ab, ab), 0, 1)
                    ov = max(ov, (FR['thb'][i] + cr) - np.linalg.norm(q_ - ca - ab * kk))
        touch = abs(ms[2]) * 500 + abs(ms[1]) * 150
        rest = np.sum((q - np.radians((30, 0, 0, 18, 18))) ** 2) * 1.0
        wd = 0 if want is None else (1 - np.dot((w[3] - w[1]) / np.linalg.norm(w[3] - w[1]), want)) * 5
        return pen + ins * 3 + max(0, ov - .002) * 6000 + touch + rest + wd, ms, (base, [0, q[3], q[4]])
    cb = cost(x)
    for it in range(3000):
        y = np.clip(x + r.normal(0, 1, 5) * sg * (1 if it < 1200 else .3 if it < 2200 else .08), lo, hi)
        cy = cost(y)
        if cy[0] < cb[0]: x, cb = y, cy
    return cb[2][0], cb[2][1], cb[1]


def solve_left(name, P, I, S, right):
    """Mano sinistra. Si lavora con l'arma specchiata: cosi' vale tutto quello che vale per la destra."""
    Pm = P * (-1, 1, 1)
    C = Contact(Pm, I[:, ::-1])
    s = S['support'] * (-1, 1, 1)
    s[1] = SUP.get(name, s[1])
    X = np.array((-1.0, 1, 1))
    if name in PISTOLE:
        # a coppa davanti alla destra: le dita sopra quelle dell'altra mano
        C.caps = [(a * X, b * X, r) for a, b, r in right['caps']]
        for p, r in PALM: 
            w = (right['M'] @ np.array(p) + right['O']) * X
            C.caps.append((w, w + np.array((0, 0, 1e-4)), r))
        M = fr((-.52, .84, -.16), (.10, .22, 1))
        O = s - M @ np.array((.066, .004, -.045)) + np.array((.03, -.0, .000))
        O, k = push(C, M, O + M[:, 2] * .05, -M[:, 2], .12)
        spr, back = {'idx': -2, 'mid': 0, 'rng': 2, 'pin': 4}, -8
        want = np.array((-.1, 1, .15))
    else:
        # palmo sotto l'astina, dita che risalgono sul lato opposto; avambraccio da dietro e dal basso
        M = fr((-.62, .76, .08), (.66, .60, .12))
        O = s - M @ np.array((.066, .006, -.018)) - np.array((0, 0, .05))
        O, k = push(C, M, O, np.array((0, 0, 1.0)), .12)
        if name == 'falco':
            # astina ottagonale: cerca scostamento e rollio che posano davvero tutto il palmo
            best = None
            for ro in range(-30, 31, 6):
                M1 = rot((0, 1, 0), math.radians(ro)) @ M
                for dx in np.arange(-.024, .0241, .006):
                    O1 = s - M1 @ np.array((.066, .006, -.018)) - np.array((-dx, 0, .05))
                    O1, k1 = push(C, M1, O1, np.array((0, 0, 1.0)), .12)
                    gap = [C.dist(M1 @ np.array(p) + O1) - r for p, r in PALM]
                    c = sum(max(g, 0) for g in gap) / len(gap) + abs(ro) * .00004
                    if best is None or c < best[0]: best = (c, ro, dx, M1, O1)
            print('impugnatura palmo', best[:3]); M, O = best[3:]
        spr, back = {'idx': 0, 'mid': 0, 'rng': 1, 'pin': 3}, -10
        want = np.array((.15, .8, .5))
    res = {'O': O, 'M': M, 'f': {}, 'caps': []}
    lim = [math.radians(v) for v in (85, 85, 60)]
    for f in ('idx', 'mid', 'rng', 'pin'):
        base = rot((0, 0, 1), math.radians(spr[f])) @ rot((0, 1, 0), math.radians(back))
        a, m = curl(C, f, M, O, base, lim)
        res['f'][f] = (base, a, m)
        p, _ = chain(f, base, a); w = p @ M.T + O
        res['caps'].extend((w[i], w[i + 1], (FR[f][i] + FR[f][i + 1]) / 2) for i in range(3))
    res['f']['thb'] = thumb(C, M, O, res['caps'], want / np.linalg.norm(want))
    return res, C


def bones(res, left):
    """Rotazioni locali delle ossa negli assi glTF. La mano a riposo ha gli assi HR."""
    G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)     # blender -> glTF
    X = np.diag((-1.0, 1, 1))
    M, O = res['M'], res['O']
    Rh = M @ HR.T                                                # rotazione della mano nel mondo dell'arma (assi blender), destra
    out = {}
    fix = (lambda R: G @ (X @ R @ X if left else R) @ G.T)
    out['hand'] = fix(Rh); out['pos'] = G @ (O * (-1, 1, 1) if left else O)
    for f, (base, a, _) in res['f'].items():
        ax = flex_axis(f)
        L = [base @ rot(ax, a[0]), rot(ax, a[1]), rot(ax, a[2])]
        for i in range(3): out[f'{f}{i + 1}'] = fix(HR @ L[i] @ HR.T)
    return out


def quat(R):
    from mathutils import Matrix
    q = Matrix(R.tolist()).to_quaternion()
    return [round(v, 5) for v in (q.x, q.y, q.z, q.w)]


def look(name, P, I, right, left):
    """Controllo a occhio: braccia posate sull'arma."""
    js, acc = read_glb(f'{SRC}/arms.glb')
    pr = js['meshes'][0]['primitives'][0]['attributes']
    G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    V_ = acc(pr['POSITION']).astype(float); Jn, Wt = acc(pr['JOINTS_0']).astype(int), acc(pr['WEIGHTS_0']).astype(float)
    F_ = acc(js['meshes'][0]['primitives'][0]['indices']).reshape(-1, 3).astype(int)
    names = [js['nodes'][k]['name'] for k in js['skins'][0]['joints']]
    par = {}
    for k in js['skins'][0]['joints']:
        for c in js['nodes'][k].get('children', []): par[js['nodes'][c]['name']] = js['nodes'][k]['name']
    rest = {n: (G @ np.array(p)) for n, _, p in JOINTS + FJ}
    Rw, Tw = {}, {}
    for s, d in (('R', right), ('L', left)):
        Rw['hand' + s], Tw['hand' + s] = d['hand'], d['pos']
        # avambraccio e braccio plausibili, solo per la vista
        fw = d['pos']; k = 1 if s == 'R' else -1
        sh = np.array((.17 * k, -.20, (.50 if name in PISTOLE else .34) if s == 'R' else (.50 if name in PISTOLE else .20)))
        a, b_ = .285, .256
        D_ = fw - sh; L = np.linalg.norm(D_); L = min(L, a + b_ - .004); u = D_ / np.linalg.norm(D_)
        x = (a * a - b_ * b_ + L * L) / (2 * L); h = math.sqrt(max(0, a * a - x * x))
        pole = np.array((1.0, -.55, .1)) if s == 'R' else np.array((-.55, -1, .1)); pole = pole - u * np.dot(pole, u); pole /= np.linalg.norm(pole)
        el = fw - u * (L - x) + pole * h
        def aim(d0, d1):
            d0, d1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1)
            v = np.cross(d0, d1); c = np.dot(d0, d1)
            return rot(v, math.atan2(np.linalg.norm(v), c)) if np.linalg.norm(v) > 1e-6 else np.eye(3)
        Rw['fore' + s] = aim(rest['hand' + s] - rest['fore' + s], fw - el); Tw['fore' + s] = el
        Rw['arm' + s] = aim(rest['fore' + s] - rest['arm' + s], el - (fw - u * L)); Tw['arm' + s] = fw - u * L
        ang = math.degrees(math.acos(np.clip(np.dot((fw - el) / np.linalg.norm(fw - el), d['hand'] @ (G @ HR[:, 0] * ((k, 1, 1) if True else 1))), -1, 1)))
        print('   polso', s, round(ang), 'gradi')
        for f in FN:
            for i in range(3):
                n = f'{f}{i + 1}{s}'; p = f'hand{s}' if i == 0 else f'{f}{i}{s}'
                Rw[n] = Rw[p] @ d[f'{f}{i + 1}']; Tw[n] = Tw[p] + Rw[p] @ (rest[n] - rest[p])
    out = np.zeros_like(V_)
    for q in range(4):
        for bi in np.unique(Jn[:, q]):
            m = Jn[:, q] == bi; n = names[bi]
            if n not in Rw: n = {'R': 'armR', 'L': 'armL'}.get(n[-1], 'armR') if n not in ('chest', 'spine', 'hips', 'neck', 'head') else 'armR'
            out[m] += Wt[m, q:q + 1] * ((V_[m] - rest[n]) @ Rw[n].T + Tw[n])
    B = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
    C = Contact(P, I); q = B(out)
    lo, hi = P.min(0) - .01, P.max(0) + .01
    near = np.flatnonzero(((q > lo) & (q < hi)).all(1))
    dp = [C.dist(q[i]) for i in near if C.inside(q[i])]
    print('   vertici dentro oltre 2 mm:', sum(d > .002 for d in dp), 'massimo', round(max(dp, default=0) * 1000, 1), 'mm')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    B = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
    def add(nm, p, i, col):
        me = bpy.data.meshes.new(nm); me.from_pydata(p.tolist(), [], i.tolist()); me.update()
        o = bpy.data.objects.new(nm, me); s.collection.objects.link(o)
        mt = bpy.data.materials.new(nm); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
        me.materials.append(mt)
        return o
    add('w', P, I, (.10, .11, .13)); o = add('a', B(out), F_, (.55, .42, .28)); o.data.shade_smooth()
    s.render.engine = 'CYCLES'; s.cycles.samples = 6; s.cycles.use_denoising = True; s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ.get('THREADS', '2'))
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .7, 1)
    l = bpy.data.lights.new('k', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('k', l); lo.rotation_euler = (.6, .5, .3); s.collection.objects.link(lo)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); s.camera = co
    s.render.resolution_x, s.render.resolution_y = 480, 380
    m = B(np.stack([right['pos'], left['pos']])).mean(0) + (0, .06, .0)
    for vn, d_, f in (('sx', (-.75, .10, .12), 38), ('dx', (.75, .10, .10), 38), ('fp', (-.02, -.42, .20), 62), ('giu', (-.35, .35, -.55), 42)):
        p = Vector(m + np.array(d_)); co.location = p; co.rotation_euler = (Vector(m) - p).to_track_quat('-Z', 'Y').to_euler(); c.angle = math.radians(f); c.clip_start = .01
        s.render.filepath = f'{LOOK}/_g_{name}_{vn}.png'; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    R = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n in NAMES:
        P, I, S = weapon(n)
        r, C = solve_right(n, P, I, S)
        l, CL = solve_left(n, P, I, S, r)
        mm = lambda d: {f: [round(x * 1000, 1) for x in v[2]] for f, v in d['f'].items()}
        print(n, 'destra', mm(r), 'indice', round(r['idx_err'], 1), 'mm')
        print(n, 'sinistra', mm(l))
        br, bl = bones(r, False), bones(l, True)
        R[n] = {s: {k: ([round(float(x), 5) for x in v] if k == 'pos' else quat(v)) for k, v in d.items()} for s, d in (('R', br), ('L', bl))}
        # dove va la sinistra per ricaricare, vista da fuori: caricatore, tamburo o culatta delle canne
        if 'parte' in S: k, p = S['parte']; R[n]['mag'] = [round(float(x), 4) for x in p + {'mag': (-.03, -.10, .03), 'cyl': (-.05, -.04, .05), 'barrel': (-.05, -.03, .10)}[k]]
        if LOOK: look(n, P, I, br, bl)
    json.dump(R, open(OUT, 'w'))
