"""La mappa: terreno, strade, disposizione degli edifici, vegetazione, punti bottino e nodi.

uso: python world.py <uscita>    ->  world.npz (geometria, terreno, elenchi)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from build import *
import houses as K
import decor as X
import arredo as C
import ripari
from sdf import noise, step

HN, CELL = 241, 1.75
HALF = (HN - 1) * CELL / 2          # 210 m
SEA = 0.0
rng = np.random.default_rng(2026)

# piazzole livellate: centro, semilati, quota, sfumatura
PADS = {'borgo': (-3, -5, 62, 51, 5.0, 26), 'porto': (32, -128, 56, 15, 1.7, 16), 'industria': (138, -42, 52, 46, 4.0, 22), 'avamposto': (88, 141, 43, 33, 15.0, 30),
        'fattoria': (-132, 118, 45, 37, 8.0, 26), 'motel': (-132, -42, 44, 34, 4.6, 24), 'villa': (-30, 113, 32, 27, 10.0, 22), 'faro': (152, -141, 9, 9, 6.5, 13),
        'rudere1': (28, 87, 8, 7, 8.6, 12), 'rudere2': (-98, 36, 8, 7, 6.6, 12), 'cascina': (112, 46, 12, 11, 7.2, 16), 'casamare': (-72, -112, 13, 11, 5.2, 16),
        'campeggio': (-176, 40, 12, 12, 9.0, 16), 'cascina2': (172, 88, 12, 11, 10.5, 18)}
# strade: punti, semilarghezza, tipo (0 terra, 1 asfalto, 2 ciottoli)
ROADS = [([(-215, -44), (-150, -39), (-100, -36), (-60, -33), (36, -33), (80, -36), (100, -44), (176, -46), (215, -52)], 3.6, 1),
         ([(36, -33), (39, -60), (36, -90), (33, -114)], 3.0, 1),
         ([(36, -33), (36, 10), (37, 42), (52, 70), (66, 92), (74, 112)], 2.8, 1),
         ([(-40, -33), (-40, 12), (-38, 46), (-32, 76), (-30, 90)], 2.6, 2),
         ([(-40, 46), (-70, 62), (-100, 80), (-122, 92)], 2.0, 0), ([(-30, 90), (0, 84), (28, 78), (54, 72)], 1.7, 0),
         ([(100, -44), (108, -86), (128, -118), (150, -132)], 1.9, 0), ([(33, -114), (-20, -112), (-60, -106)], 1.8, 0), ([(-60, -106), (-92, -78), (-108, -40)], 1.8, 0),
         ([(66, 92), (92, 66), (110, 56), (140, 66), (166, 80)], 1.8, 0), ([(-122, 92), (-150, 66), (-172, 50)], 1.6, 0), ([(110, 56), (128, 20), (136, 2)], 1.8, 0)]


def seg_dist(x, y, pts):
    d = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - dx * t, y - ay - dy * t))
    return d


def smooth_pts(p, n=6):
    """Catmull-Rom sui punti della strada."""
    p = np.array(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-1])
    return [tuple(v) for v in out]


ROADS = [(smooth_pts(p) if k != 1 or i > 0 else smooth_pts(p, 4), w, k) for i, (p, w, k) in enumerate(ROADS)]


def n2(x, y, f, s):
    return noise(np.asarray(x, np.float32), np.asarray(y, np.float32), np.float32(0.37 * s), f, s)


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    coast = -150 + 7 * np.sin(x / 38) + 9 * np.sin(x / 91 + 1.3)
    inland = np.maximum(y - coast, -60)
    roll = (n2(x, y, 1 / 70, 1) - .5) * 9 + (n2(x, y, 1 / 28, 2) - .5) * 3.2 + (n2(x, y, 1 / 9, 3) - .5) * .5
    base = 4.6 + roll + 4.5 * np.exp(-((x + 165) ** 2 + (y - 15) ** 2) / 45 ** 2) + 5 * np.exp(-((x - 175) ** 2 + (y - 75) ** 2) / 55 ** 2) + step(y, 40, 190) * 4
    cl = step(inland, -4, 30)
    h = base * cl + (-4.5 + 5.2 * step(inland, -30, 6)) * (1 - cl)
    # orlo di colline fuori dal campo
    e = np.maximum(np.maximum(np.abs(x) - 196, y - 196), 0)
    h = h + (e * .42 + e * e * .006) * (.6 + .8 * n2(x, y, 1 / 45, 5)) * step(inland, -10, 40)
    # piazzole
    for cx, cy, hx, hy, z, bl in PADS.values():
        d = np.hypot(np.maximum(np.abs(x - cx) - hx, 0), np.maximum(np.abs(y - cy) - hy, 0))
        w = 1 - step(d, 0, bl)
        h = h * (1 - w) + z * w
    return h


GX = np.linspace(-HALF, HALF, HN)
_X, _Y = np.meshgrid(GX, GX)           # riga = y crescente
HM = height(_X, _Y)
# le strade seguono una versione lisciata del terreno
from scipy.ndimage import gaussian_filter
_S = gaussian_filter(HM, 4.0)
_pw = np.zeros_like(HM)
for cx, cy, hx, hy, z, bl in PADS.values():
    d = np.hypot(np.maximum(np.abs(_X - cx) - hx, 0), np.maximum(np.abs(_Y - cy) - hy, 0))
    _pw = np.maximum(_pw, 1 - step(d, 0, 3))
for p, w, k in ROADS:
    d = seg_dist(_X, _Y, p)
    f = (1 - step(d, w + .5, w + 6)) * (1 - _pw)
    HM = HM * (1 - f) + _S * f
# la banchina scende a picco in mare
HM = np.where((_Y < -143.5) & (np.abs(_X - 32) < 54), np.minimum(HM, -2.4), HM)


def ground(x, y):
    """Quota del terreno, stessa interpolazione a triangoli del gioco."""
    u = np.clip((np.asarray(x, float) + HALF) / CELL, 0, HN - 1.001)
    v = np.clip((np.asarray(y, float) + HALF) / CELL, 0, HN - 1.001)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    h00, h10, h01, h11 = HM[j, i], HM[j, i + 1], HM[j + 1, i], HM[j + 1, i + 1]
    return np.where(a + b < 1, h00 + (h10 - h00) * a + (h01 - h00) * b, h11 + (h01 - h11) * (1 - a) + (h10 - h11) * (1 - b))


def splat(n=1024):
    """R terra, G asfalto, B ciottoli."""
    g = np.linspace(-HALF, HALF, n)
    X, Y = np.meshgrid(g, g)
    wob = (n2(X, Y, 1 / 3.0, 7) - .5) * 1.6 + (n2(X, Y, 1 / 1.1, 8) - .5) * .6
    out = np.zeros((n, n, 3))
    for p, w, k in ROADS:
        d = seg_dist(X, Y, p)
        if k == 0:
            f = 1 - step(d + wob * .8, w * .55, w + .7)
            out[..., 0] = np.maximum(out[..., 0], f)
        else:
            e = d + wob * (.18 if k == 1 else .3)
            f = 1 - step(e, w - .25, w + .15)
            out[..., k] = np.maximum(out[..., k], f)
            out[..., 0] = np.maximum(out[..., 0], (1 - step(d + wob, w, w + 2.2)) * .85)
    def rect(x0, x1, y0, y1, ch, soft=.4, wb=.5, amt=1.0):
        d = np.maximum(np.maximum(x0 - X, X - x1), np.maximum(y0 - Y, Y - y1)) + wob * wb
        out[..., ch] = np.maximum(out[..., ch], (1 - step(d, -soft, soft)) * amt)
    # piazza e vicoli
    rect(-20, 20, -14.5, 21, 2); rect(-37, 34, -30, -14, 2, wb=.3); rect(-20.5, -13, 10, 44, 2); rect(8, 34, 12, 21, 2); rect(5.2, 12, 20, 44, 2); rect(-40, 36, 39.5, 45, 2)
    rect(29.6, 34, -30, 44, 2); rect(-46, -31, -30, 44, 2, wb=.3)
    rect(-60, 58, -58, 46, 0, 6, 2.5, .55)
    # porto
    rect(-24, 88, -143.4, -113, 1, .3, .1);
    # industria
    rect(92, 186, -84, -4, 1, .8, .8); rect(88, 190, -90, 2, 0, 3, 2, .9)
    # avamposto
    rect(48, 128, 110, 172, 0, 4, 2.5, .95)
    # fattoria
    rect(-160, -100, 96, 126, 0, 3, 2.5, .9)
    # motel e distributore
    rect(-153, -108, -53.5, -36, 1, .4, .4); rect(-136, -110, -42, -23.6, 1, .4, .4); rect(-160, -104, -62, -14, 0, 4, 2, .7)
    # villa
    rect(-46, -14, 96, 110, 0, 2, 1.2, .8); rect(-32.5, -27.5, 88, 112, 2, .3, .3)
    rect(140, 164, -152, -130, 0, 3, 2, .8); rect(-86, -60, -122, -100, 0, 3, 2, .7); rect(100, 124, 36, 56, 0, 3, 2, .7); rect(162, 184, 78, 98, 0, 3, 2, .7); rect(-188, -164, 28, 52, 0, 4, 2, .8)
    for i, j in ((0, 1), (0, 2)): out[..., i] = np.minimum(out[..., i], 1 - out[..., j])
    out[..., 1] = np.minimum(out[..., 1], 1 - out[..., 2])
    return out


b = Builder()


def put(fn, cx, cy, rz=0, size=None, z=None, *a, **k):
    """Mette fn con il centro della pianta in (cx, cy)."""
    W, D = size or (0, 0)
    z = float(ground(cx, cy)) if z is None else z
    with b.push(cx, cy, z, rz=rz):
        with b.push(-W / 2, -D / 2):
            fn(b, *a, **k)


FOOT = []       # ingombri degli edifici: centro, semilati, rotazione


def bld(fn, cx, cy, rz, size, pad, *a, m=1.2, **k):
    z = PADS[pad][4]
    FOOT.append((cx, cy, size[0] / 2 + m, size[1] / 2 + m, rz))
    b.areas.append((pad, cx, cy, size[0], size[1], rz))
    put(fn, cx, cy, rz, size, z, *a, **k)


def borgo():
    H = K.house
    R = rng
    bld(K.church, -6, 27, 0, (9.4, 18), 'borgo', R, m=2.5)
    FOOT.append((1.8, 21.5, 3.6, 3.6, 0))
    # municipio e botteghe sulla piazza
    bld(H, -27, 1.5, 90, (14, 10.4), 'borgo', R, 14, 10.4, 3, K.OCHRE, 'plaster', 'terrace', K.GREEN, (['office', 'office', 'store'], ['office', 'living', 'office'], ['store', 'office', 'store']), nome='municipio', balcone=True)
    bld(H, 25.2, 6, -90, (12, 9), 'borgo', R, 12, 9, 2, K.CREAM, 'plaster', 'gable', K.BLUE, (['shop', 'kitchen', 'store'], ['living', 'bed', 'bed']), True, nome='alimentari')
    bld(H, 25.2, -8.2, -90, (11, 9), 'borgo', R, 11, 9, 3, K.PINK, 'plaster', 'gable', K.GREEN)
    bld(H, -13, -20.5, 180, (12, 9), 'borgo', R, 12, 9, 2, K.PINK, 'plaster', 'terrace', K.BLUE, (['shop', 'store', 'kitchen'], ['living', 'bed', 'bed']), True, nome='bar', balcone=True)
    bld(H, 3, -20.5, 180, (11, 9), 'borgo', R, 11, 9, 2, K.CREAM, 'plaster', 'gable', K.GREEN, nome='panificio')
    bld(H, 18, -21.2, 180, (11, 8.6), 'borgo', R, 11, 8.6, 2, K.OCHRE, 'plaster', 'gable', (.52, .30, .22))
    bld(H, 18, 28.5, 0, (12, 9), 'borgo', R, 12, 9, 2, K.SKY, 'plaster', 'terrace', K.BLUE)
    bld(H, -26, 31, -90, (12, 9), 'borgo', R, 12, 9, 2, K.WHITE, 'stone', 'gable', K.GREEN)
    # oltre la strada
    bld(H, -27, -45.5, 180, (12, 9.4), 'borgo', R, 12, 9.4, 2, K.OCHRE, 'plaster', 'gable', K.GREEN, nome='ferramenta')
    bld(H, -8, -46, 180, (11, 9), 'borgo', R, 11, 9, 2, K.WHITE, 'brick', 'terrace', None)
    bld(H, 13, -45.5, 180, (13, 9.6), 'borgo', R, 13, 9.6, 3, K.CREAM, 'plaster', 'gable', (.52, .30, .22))
    bld(H, 48.5, -14, -90, (12, 9), 'borgo', R, 12, 9, 2, K.SAGE, 'plaster', 'gable', K.GREEN)
    bld(H, 48.5, 5, -90, (11, 9), 'borgo', R, 11, 9, 2, K.PINK, 'plaster', 'terrace', K.BLUE)
    bld(H, 48.5, 24, -90, (12, 9), 'borgo', R, 12, 9, 2, K.WHITE, 'stone', 'gable', K.GREEN)
    bld(H, -53.5, -13, 90, (11, 9), 'borgo', R, 11, 9, 2, K.CREAM, 'plaster', 'gable', K.BLUE)
    bld(H, -53.5, 8, 90, (12, 9), 'borgo', R, 12, 9, 2, K.OCHRE, 'plaster', 'terrace', (.52, .30, .22))
    bld(H, -53.5, 28, 90, (11, 9), 'borgo', R, 11, 9, 1, K.WHITE, 'stone', 'gable', K.GREEN)
    z = 5.0
    put(K.fountain, 0, 2, 0, None, z)
    for x, y, r, c in ((-12, -8, 0, K.RED), (10, -9, 0, K.BLUE), (13, 14, 180, K.GREEN), (-12, 9, 90, K.YEL)): put(K.stall, x, y, r, (2.6, 1.7), z, rng, c)
    for x, y, r in ((-5, -5, 0), (5, -5, 0), (-6, 9, 180), (6, 9.5, 180), (-44, -4, 90), (32.4, 16, -90)): put(K.bench, x, y, r, (1.7, .45), z)
    for x, y, r in ((-18.5, -13, 45), (18.5, -13, -45), (18, 18.5, -135), (-18.5, 15, 135), (-44.3, -26, 90), (-44.3, 18, 90), (32, -28, -90), (32, 22, -90), (0, -29, 0), (-20, -37.2, 180), (22, -37.2, 180), (40.3, -2, -90)): put(K.lamp, x, y, r, None, z)
    for x, y, r, c in ((-34, -29.0, 2, (.72, .20, .14)), (12, -28.6, 180, (.86, .84, .78)), (-17.7, -37.6, 180, (.20, .34, .46)), (39.2, -22, 92, (.80, .66, .28)), (32.6, 34, -88, (.34, .42, .32)), (-43.4, 38, 80, (.55, .56, .58)), (3, -31.5, 24, (.62, .30, .18))): put(K.car, x, y, r, (4.3, 1.74), z, c)
    for x, y, r, L in ((-60, -57, 0, 30), (-60, -57, 90, 24), (57.5, -20, 90, 52), (4, -57, 0, 34), (-62, 0, 90, 38), (-20, 46.5, 0, 24), (12, 46.5, 0, 18)): put(K.stonewall, x, y, r, None, z, L)
    for x, y in ((-20.2, -14.8), (20, 14.4), (-36, 20), (33.6, 1), (8.6, 36), (-1, -39.8), (42, 14.5), (-46.8, 18.6), (-33.4, 22.5)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)):
            K.crate(b, 1.0);
            with b.push(1.15, .1): K.crate(b, .75)
            b.spot(.5, 1.6, 0)
    for x, y in ((-19, 12.6), (28.6, -14.6), (9.6, -26.2), (-6.4, -16), (42.6, -8), (-47, -5.4)):
        for i in range(2): K.barrel(b, x + i * .68, y + .1 * i, [K.BLUE, K.RED, K.GREEN][int(rng.integers(3))], z)
    # panni stesi fra le case e tombini
    with b.push(0, 0, z):
        for p, q in (((8.5, -19.2, 5.55), (12.5, -19.6, 5.55)), ((-7, -22.6, 5.6), (-2.5, -22.4, 5.6)), ((25.2 - 4.5, -2.7, 5.5), (25.2 - 4.5, 0, 5.5))): X.panni(b, p, q)
        for x, y in ((-28, -35), (4, -32), (30, -33.4), (-40, -20), (-40, 6), (36, 14), (0, -12), (-10, 14)):
            with b.push(x, y, .012, rz=float(X.rng.uniform(0, 90))): b.cyl(0, 0, -.02, .012, .40, 'metal', (.30, .30, .30), n=16, dens=.8, solid=False); b.cyl(0, 0, .010, .016, .31, 'metal', (.40, .40, .39), n=16, dens=.8, solid=False)
    # aiuole con muretto
    for x, y in ((-15, 2), (15, 2)):
        with b.push(x, y, z):
            b.box(-1.6, 1.6, -1.6, 1.6, 0, .45, 'stone', top='dirt')


def porto():
    z = 1.7
    b.quad((-22, -143.5, -3), (86, -143.5, -3), (86, -143.5, z + .02), (-22, -143.5, z + .02), 'stone', (.9, .88, .84))
    b.quad((-22, -113.5, -3), (-22, -143.5, -3), (-22, -143.5, z + .02), (-22, -113.5, z + .02), 'stone', (.9, .88, .84))
    b.quad((86, -143.5, -3), (86, -113.5, -3), (86, -113.5, z + .02), (86, -143.5, z + .02), 'stone', (.9, .88, .84))
    b.box(-22.2, 86.2, -144.0, -143.0, z - .5, z + .16, 'concrete', skip='b')
    bld(K.warehouse, 62, -126, 180, (22, 13), 'porto', rng, 22, 13, 5.6, (.42, .55, .62), K.BLUE, nome='porto')
    for x, t in ((-8, (.36, .52, .60)), (10, (.70, .32, .24))):
        def boat_house(b_, t=t): K.barn(b_, rng, 13, 9, 4.2)
        bld(lambda b_, t=t: K.barn(b_, rng, 13, 9, 4.2), x, -124, 180, (13, 9), 'porto')
    bld(K.house, 34, -122.5, 180, (12, 8.6), 'porto', rng, 12, 8.6, 1, K.SKY, 'plaster', 'terrace', K.BLUE, (['shop', 'store', 'kitchen'],), True, nome='pescheria')
    with b.push(4, -143.4, z): K.pier(b, 24)
    with b.push(34, -143.4, z): K.pier(b, 30)
    with b.push(66, -143.4, z): K.pier(b, 20)
    for x, y, r, c in ((9.4, -158, 88, (.25, .45, .62)), (1.2, -162, -86, (.70, .24, .18)), (39.4, -156, 94, (.30, .50, .36)), (31.6, -165, -92, (.88, .84, .74)), (71.6, -155, 84, (.70, .56, .22))):
        put(K.boat, x, y, r, None, -.32, c)
    for x, y, r, c in ((-17, -136, 20, (.28, .48, .58)), (22, -138.6, -8, (.72, .30, .22))): put(K.boat, x, y, r, None, z - .05, c)
    for x, y, r, o, c in ((44, -139.6, 0, 1, 0), (44, -136.6, 0, 0, 1), (52, -139.8, 0, 0, 3), (78, -137, 90, 1, 2)): put(K.container, x, y, r, (6.06, 2.44), z, K.CT[c], bool(o))
    put(K.container, 44, -136.6, 3, (6.06, 2.44), z + 2.6, K.CT[4], False)
    for x, y in ((16, -139), (28, -130.8), (-14, -118), (22, -119), (50, -133), (74, -118)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)):
            K.crate(b, 1.0)
            with b.push(1.2, 0): K.crate(b, 1.0)
            with b.push(.5, .1, 1.0): K.crate(b, .8)
            b.spot(.6, 1.6, 0)
    for x, y in ((-2, -141.5), (20, -132), (56, -141), (84, -128)):
        for i in range(3): K.barrel(b, x + i * .66, y, [K.BLUE, K.STEEL, K.RED][i], z)
    for x in (-16, 14, 48, 80): put(K.lamp, x, -142.2, 180, None, z)
    put(K.car, 27, -114.8, 176, (4.3, 1.74), z, (.80, .78, .72)); put(K.truck, 80, -117, 180, (6.3, 2.3), z, (.24, .40, .52))
    for x in (6, 24, 44, 58): b.cyl(x, -142.6, z, z + .55, .16, 'metal', K.DARK, n=10, r1=.20)


def industria():
    z = 4.0
    bld(K.warehouse, 116, -20, 0, (26, 16), 'industria', rng, 26, 16, 6.4, (.52, .60, .64), K.RED)
    bld(K.warehouse, 156, -20, 0, (28, 17), 'industria', rng, 28, 17, 7.0, (.66, .50, .34), K.YEL, nome='dep2')
    bld(K.warehouse, 158, -73, 180, (24, 15), 'industria', rng, 24, 15, 6.0, (.46, .58, .48), K.BLUE, nome='dep3')
    bld(K.house, 110, -72, 180, (13, 10), 'industria', rng, 13, 10, 3, (.82, .81, .78), 'concrete', 'terrace', None, (['office', 'office', 'store'], ['office', 'office', 'office'], ['office', 'store', 'office']))
    # piazzale dei container
    rows_ = [(120, -53, 0, 0, 0), (127, -53, 0, 1, 3), (134, -53.2, 0, 0, 1), (120, -57.6, 0, 1, 2), (127.2, -57.6, 0, 0, 4), (134, -61.8, 0, 1, 0), (127, -62, 0, 0, 5), (142, -56, 90, 0, 1), (146, -56.4, 90, 1, 3),
             (176, -40, 90, 0, 2), (176, -47.5, 90, 1, 0), (180, -44, 90, 0, 4), (96, -22, 90, 1, 1), (96, -29, 90, 0, 0), (138, -20, 90, 0, 3), (138, -12.6, 90, 1, 2)]
    for x, y, r, o, c in rows_: put(K.container, x, y, r, (6.06, 2.44), z, K.CT[c], bool(o))
    for x, y, r, c in ((120, -53, 0, 2), (134, -53.2, 2, 5), (127.2, -57.6, 0, 1), (142, -56, 92, 0), (176, -40, 88, 1), (127, -62, -2, 3), (96, -29, 90, 4)): put(K.container, x, y, r, (6.06, 2.44), z + 2.6, K.CT[c], False)
    for x, y, r in ((104, -38, 0), (150, -39, 0), (166, -54, 90), (112, -47.8, 20), (138, -36, 80), (186, -58, 90)): put(K.jersey, x, y, r, None, z, 3)
    for x, y, r, c in ((130, -36.5, 0, (.40, .44, .33)), (170, -62, 90, (.55, .30, .18))): put(K.truck, x, y, r, (6.3, 2.3), z, c)
    for x, y, r, c in ((103, -58, 90, (.62, .63, .65)), (97, -58.4, 88, (.24, .30, .42)), (118, -80.6, 0, (.70, .22, .16))): put(K.car, x, y, r, (4.3, 1.74), z, c)
    for x, y, r, L in ((88, -4, 0, 42), (146, -4, 0, 42), (188, -4, -90, 34), (188, -56, -90, 32), (88, -88, 0, 30), (130, -88, 0, 58), (88, -4, -90, 32), (88, -52, -90, 36)): put(K.metalfence, x, y, r, None, z, L)
    for x, y in ((140, -44), (108, -44), (152, -48), (168, -36), (148, -66), (122, -70), (182, -24), (102, -8), (136, -78), (178, -74)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)):
            K.crate(b, 1.2)
            with b.push(1.4, .1): K.crate(b, 1.0)
            if rng.random() < .6:
                with b.push(.2, .1, 1.2): K.crate(b, .9)
            b.spot(.6, 1.9, 0)
    for x, y in ((130, -9), (146, -33), (170, -9), (100, -48), (150, -62), (186, -36)):
        for i in range(4): K.barrel(b, x + (i % 2) * .66, y + (i // 2) * .66, [K.BLUE, K.RED, K.YEL, K.STEEL][i], z)
    # serbatoi
    for x, y in ((176, -14), (182, -14)):
        with b.push(x, y, z):
            b.cyl(0, 0, -.5, 5.2, 2.2, 'metal', (.86, .86, .84), n=18, cap=False); b.cyl(0, 0, 5.2, 5.8, 2.2, 'metal', (.80, .80, .78), n=18, r1=.4)
    for x, y, r in ((92, -40, 90), (150, -44, 0), (184, -66, -90), (120, -41, 180)): put(K.lamp, x, y, r, None, z, 6.0)


def avamposto():
    z = 15.0
    bld(K.barracks, 66, 158, 0, (15, 6.6), 'avamposto', rng, 15, 6.6, 'bunk')
    bld(K.barracks, 66, 145, 0, (15, 6.6), 'avamposto', rng, 15, 6.6, 'bunk')
    bld(K.barracks, 66, 131, 0, (13, 6.6), 'avamposto', rng, 13, 6.6, 'mess')
    bld(K.house, 96, 157, 0, (13, 9.6), 'avamposto', rng, 13, 9.6, 2, (.70, .70, .62), 'concrete', 'terrace', None, (['office', 'office', 'store'], ['office', 'office', 'office']))
    put(K.tower, 117, 124, 90, (4.6, 4.6), z)
    FOOT.append((117, 124, 4, 4, 0))
    put(K.antenna, 118, 158, 0, None, z)
    put(K.tent, 84, 122, 90, (6, 0), z); put(K.tent, 92, 122, 90, (6, 0), z); put(K.tent, 100.5, 122, 90, (6, 0), z)
    for x, y in ((84, 122), (92, 122), (100.5, 122)): FOOT.append((x, y, 3, 4, 0))
    put(K.truck, 84, 139, 10, (6.3, 2.3), z); put(K.truck, 112, 141, 96, (6.3, 2.3), z)
    # perimetro in cemento con varchi
    def wall_(x, y, r, L):
        with b.push(x, y, z, rz=r):
            n = round(L / 3)
            for i in range(n):
                b.box(i * 3 + .02, i * 3 + 2.98, -.1, .1, -1.2, 2.4, 'concrete')
                b.box(i * 3 - .14, i * 3 + .14, -.17, .17, -1.2, 2.5, 'concrete', (.9, .9, .88))
    for x, y, r, L in ((47, 173, 0, 81), (128, 173, -90, 27), (128, 138, -90, 27), (128, 110, 180, 45), (67, 110, 180, 21), (47, 110, 90, 24), (47, 144, 90, 30)): wall_(x, y, r, L)
    for x, y, r in ((70, 108, 0), (79, 105.6, 12), (44, 136, 90), (43, 143, 80), (131, 141, 90), (100, 139, 30), (76, 122, 90), (107, 131, 0), (90, 146, 0)): put(K.sandbags, x, y, r, None, z if y > 109 else None, 3.4, 5)
    for x, y in ((78, 134), (106, 148), (54, 124), (122, 146), (84, 165), (108, 117), (55, 151)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)):
            K.crate(b, 1.0, (.72, .80, .58))
            with b.push(1.2, 0): K.crate(b, 1.0, (.72, .80, .58))
            with b.push(.5, .1, 1.0): K.crate(b, .8, (.72, .80, .58))
            b.spot(.6, 1.7, 0, 1)
    for x, y in ((57, 137.6), (103, 163), (123, 132)):
        for i in range(3): K.barrel(b, x + i * .66, y, K.GREEN, z)
    for x, y, r in ((56, 116, 0), (110, 113, 0), (92, 134, 0), (54, 168, 180)): put(K.lamp, x, y, r, None, z, 5.4)


def fattoria():
    z = 8.0
    bld(K.barn, -142, 128, 0, (17, 11), 'fattoria', rng, 17, 11, 4.8)
    bld(K.house, -113, 130, 0, (12, 9), 'fattoria', rng, 12, 9, 2, K.WHITE, 'stone', 'gable', K.GREEN)
    for x, y in ((-157, 124), (-157, 130)): put(K.silo, 0, 0, 0, None, z, x, y) if False else K_silo(x, y, z)
    put(K.truck, -128, 113, 200, (6.3, 2.3), z, (.62, .24, .16)); put(K.car, -104, 118, 60, (4.3, 1.74), z, (.40, .46, .36))
    for x, y, r in ((-168, 104, 90), (-168, 104, 0), (-168, 146, 0), (-134, 146, 0), (-104, 146, 0)): put(K.fence, x, y, r, None, None, 28 if r == 0 else 40)
    put(K.fence, -96, 104, 90, None, None, 40); put(K.fence, -128, 104, 0, None, None, 18)
    for x, y, r in ((-150, 108, 20), (-146, 104.8, 80), (-155, 100, 40), (-116, 108, 10), (-100, 100, 60), (-122, 98, 100)):
        zz = float(ground(x, y))
        with b.push(0, 0, zz): K.bale(b, x, y, r)
    with b.push(-127, 122, z):
        n = 10
        b.cyl(0, 0, 0, .9, .95, 'stone', n=n, cap=False); b.cyl(0, 0, .9, 1.0, 1.02, 'stone', n=n)
        for x in (-.8, .8): b.box(x - .06, x + .06, -.06, .06, 1.0, 2.3, 'planks', skip='b')
        b.quad((-1.1, -.8, 2.2), (1.1, -.8, 2.2), (1.1, 0, 2.7), (-1.1, 0, 2.7), 'rooftile'); b.quad((1.1, .8, 2.2), (-1.1, .8, 2.2), (-1.1, 0, 2.7), (1.1, 0, 2.7), 'rooftile')
    for x, y in ((-130, 134), (-121, 122), (-150, 119.6), (-104, 136)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)): K.crate(b, 1.0); b.spot(.5, 1.6, 0)


def K_silo(x, y, z):
    with b.push(0, 0, z): K.silo(b, x, y)


def motel():
    z = 4.6
    bld(K.gas, -125, -20, 0, (12, 7.6), 'motel', rng)
    FOOT.append((-125, -28, 7.5, 4.5, 0))
    bld(K.motel, -134, -58.5, 180, (25.2, 5.6), 'motel', rng, m=2.5)
    for x, y, r, c in ((-142, -48.6, 90, (.76, .76, .74)), (-137, -48.9, 88, (.62, .18, .14)), (-126, -48.4, 268, (.22, .32, .44)), (-121.4, -31.4, 4, (.84, .72, .40)), (-104, -45, 30, (.30, .34, .30))): put(K.car, x, y, r, (4.3, 1.74), z, c)
    for x, y, r in ((-152, -51, 0), (-116, -52, 0), (-108, -24, 90)): put(K.lamp, x, y, r, None, z, 5.4)
    for x, y in ((-112, -59), (-138, -16.6), (-151, -44)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)): K.crate(b, 1.0); b.spot(.5, 1.7, 0)
    for i in range(3): K.barrel(b, -116.6 + i * .66, -16, [K.RED, K.BLUE, K.STEEL][i], z)
    with b.push(-109, -29, z):
        b.cyl(0, 0, 0, 7.5, .14, 'metal', (.9, .9, .88), n=8); b.box(-1.3, 1.3, -.14, .14, 5.6, 7.4, 'paint', K.RED, skip='')
        b.box(-1.1, 1.1, -.16, .16, 6.0, 6.9, 'paint', (.95, .94, .90), skip='tbew', solid=False)
    for x, y, r in ((-160, -32, 0), (-160, -47, 0), (-98, -30, 4)): put(K.jersey, x, y, r, None, None, 2)


def villa():
    z = 10.0
    bld(K.house, -30, 122, 0, (16, 11), 'villa', rng, 16, 11, 2, K.OCHRE, 'plaster', 'terrace', K.GREEN, (['living', 'kitchen', 'store'], ['living', 'bed', 'bed']))
    bld(K.house, -51, 108, 90, (11, 8.6), 'villa', rng, 11, 8.6, 1, K.WHITE, 'stone', 'gable', K.GREEN)
    put(K.fountain, -30, 104, 0, None, z)
    # portico davanti alla villa
    with b.push(-38, 116.5, z):
        for i in range(5): b.cyl(1.0 + i * 3.5, -2.8, 0, 2.7, .19, 'plaster', K.WHITE, n=10)
        for i in range(5): b.box(.72 + i * 3.5, 1.28 + i * 3.5, -3.08, -2.52, 2.62, 2.78, 'concrete', (.95, .92, .86), skip='')
        b.slab(.3, 15.7, -3.3, -.02, 3.0, .22, 'tile', 'planks', sides=True, side='plaster')
        b.box(.3, 15.7, -3.3, 0, -.2, .05, 'tile', skip='bn')
    for x, y, r, L in ((-62, 88, 0, 28), (-26, 88, 0, 28), (2, 88, 90, 50), (-62, 88, 90, 50), (-62, 138, 0, 64)): put(K.stonewall, x, y, r, None, z, L, 1.6)
    for x in (-34, -26):
        with b.push(x, 88, z): b.box(-.35, .35, -.35, .35, -1, 2.4, 'stone'); b.box(-.45, .45, -.45, .45, 2.4, 2.55, 'concrete', (.95, .92, .86), skip='');
    for x, y, r in ((-38, 100, 0), (-22, 100, 180)): put(K.bench, x, y, r, (1.7, .45), z)
    put(K.car, -44, 98.5, 14, (4.3, 1.74), z, (.16, .20, .26))
    for x, y in ((-14, 118), (-48, 120), (-8, 96)):
        with b.push(x, y, z, rz=rng.uniform(0, 90)): K.crate(b, .9); b.spot(.5, 1.6, 0, 1)
    b.spot(-30, 134, 0) if False else None
    for x, y in ((-10, 130), (-56, 132)):
        with b.push(x, y, z): b.spot(0, 0, 0)


PALI = []


def isolati():
    with b.push(152, -141, PADS['faro'][4], rz=0):
        with b.push(-2.5, -2.5):
            K.campanile(b, 13.0, 'plaster', ((.97, .96, .93), (.78, .20, .15)), True)
            for a, c in (((0, 0), (5, 0)), ((5, 0), (5, 5)), ((5, 5), (0, 5)), ((0, 5), (0, 0))): b.quad((*a, -1.4), (*c, -1.4), (*c, 0), (*a, 0), 'stone')
    FOOT.append((152, -141, 3.6, 3.6, 0))
    b.areas.append(('faro', 152, -141, 5, 5, 0))
    for n in ('rudere1', 'rudere2'):
        cx, cy = PADS[n][:2]
        bld(K.ruin, cx, cy, 12 if n == 'rudere1' else -20, (11, 8), n, rng, m=.2)
    bld(K.house, 112, 47, -90, (12, 9), 'cascina', rng, 12, 9, 2, K.WHITE, 'stone', 'gable', K.GREEN)
    bld(K.house, 172, 88, 200, (11, 8.6), 'cascina2', rng, 11, 8.6, 2, K.CREAM, 'plaster', 'gable', K.GREEN)
    bld(K.house, -72, -112, 0, (12, 9), 'casamare', rng, 12, 9, 2, K.SKY, 'plaster', 'terrace', K.BLUE)
    z = PADS['campeggio'][4]
    put(K.tent, -180, 44, 40, (6, 0), z, (.62, .46, .28)); put(K.tent, -172, 34, 150, (6, 0), z, (.36, .44, .52)); put(K.tent, -168, 46, -60, (6, 0), z, (.46, .50, .36))
    for x, y in ((-180, 44), (-172, 34), (-168, 46)): FOOT.append((x, y, 4, 4, 0))
    with b.push(-174, 41, z):
        for i in range(8):
            a = i / 8 * 6.283
            with b.push(math.cos(a) * .6, math.sin(a) * .6, 0, rz=i * 45): b.box(-.16, .16, -.14, .14, -.1, .22, 'rock')
        b.spot(1.6, 0, 0, 1)
    # muretti e steccati di campagna, coperture lungo i sentieri
    for x, y, r, L in ((70, 58, 40, 16), (-80, 50, 30, 18), (-92, -70, -50, 16), (62, -72, 80, 18), (12, -78, 5, 20), (-34, -84, -12, 22), (92, 20, 70, 18), (-150, 72, 20, 16), (150, 30, -20, 18), (0, 66, -8, 20), (-110, 6, 80, 16), (75, -100, 30, 16), (170, 20, 100, 16)):
        zz = float(min(ground(x, y), ground(x + math.cos(math.radians(r)) * L, y + math.sin(math.radians(r)) * L)))
        zz = float(np.mean([ground(x + math.cos(math.radians(r)) * L * t, y + math.sin(math.radians(r)) * L * t) for t in np.linspace(0, 1, 5)]))
        n = max(2, int(L // 4))
        for i in range(n):  # segue il pendio a gradoni
            cx, cy = x + math.cos(math.radians(r)) * L * i / n, y + math.sin(math.radians(r)) * L * i / n
            mx, my = x + math.cos(math.radians(r)) * L * (i + .5) / n, y + math.sin(math.radians(r)) * L * (i + .5) / n
            put(K.stonewall, cx, cy, r, None, float(ground(mx, my)), L / n, 1.0)
    for x, y, r, c in ((76, -34, 12, (.30, .34, .30)), (-78, -36, 170, (.66, .52, .34)), (60, 84, 58, (.50, .52, .54)), (40, -74, 96, (.60, .18, .14)), (196, -49, -5, (.70, .70, .66))):
        put(K.car, x, y, r, (4.3, 1.74), None, c)
    for x in range(-200, 210, 34):
        if abs(x - 36) < 8 or -64 < x < 60: continue
        yr = np.interp(x, [p[0] for p in ROADS[0][0]], [p[1] for p in ROADS[0][0]])
        put(K.pole, x, yr + 6.2, 90, None, None)
        PALI.append((x, yr + 6.2, float(ground(x, yr + 6.2))))
    for x, y in ((66, 26), (84, -78), (-84, 0), (-70, 92), (6, 104), (-104, -94), (146, 52), (64, -52), (-90, 100), (180, 24), (30, 60), (-20, -76), (-8, 160), (-70, 160), (150, 150), (186, 130), (-190, 0), (-180, 90), (-190, -90), (-150, -100)):
        zz = float(ground(x, y))
        with b.push(x, y, zz - .05, rz=rng.uniform(0, 90)):
            K.crate(b, 1.1, (.80, .84, .66))
            with b.push(1.3, .2): K.crate(b, .8, (.80, .84, .66))
            b.spot(.5, 1.8, .1, 1)


def cavi():
    """Fili fra i pali della strada provinciale, tre per campata."""
    for (x0, y0, z0), (x1, y1, z1) in zip(PALI, PALI[1:]):
        if x1 - x0 > 40: continue
        for dy in (-.8, 0, .8): X.cavo(b, (x0, y0 + dy, z0 + 7.12), (x1, y1 + dy, z1 + 7.12), .9)


def sasso(x, y, z, s, a):
    """Masso sfaccettato: icosaedro suddiviso e deformato."""
    f = (1 + 5 ** .5) / 2
    V = [np.array(v, float) for v in ((-1, f, 0), (1, f, 0), (-1, -f, 0), (1, -f, 0), (0, -1, f), (0, 1, f), (0, -1, -f), (0, 1, -f), (f, 0, -1), (f, 0, 1), (-f, 0, -1), (-f, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    r = np.random.default_rng(int(x * 71 + y * 13) & 0xffff)
    k = r.uniform(.78, 1.18, 12)
    sc = np.array((r.uniform(.8, 1.25), r.uniform(.7, 1.0), r.uniform(.5, .8))) * s * .62
    V = [v / np.linalg.norm(v) * q * sc * 1.6 for v, q in zip(V, k)]
    with b.push(x, y, z + .1 * s, rz=math.degrees(a)):
        for i, j, l in F:
            if V[i][2] + V[j][2] + V[l][2] > -.9 * s: b.tri(V[i], V[j], V[l], 'rock', (.95, .92, .86), dens=.7)


def clear_of(x, y, m):
    for cx, cy, hx, hy, rz in FOOT:
        a = math.radians(-rz)
        dx, dy = x - cx, y - cy
        u, v = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        if abs(u) < hx + m and abs(v) < hy + m: return False
    return True


def vegetazione():
    """(x, y, z, scala, rotazione, tipo): 0 pino, 1 cipresso, 2 ulivo, 3 cespuglio, 4 masso."""
    T = []
    cell = {}
    def far(x, y, r):
        i, j = int(x // 6), int(y // 6)
        for a in range(i - 1, i + 2):
            for c in range(j - 1, j + 2):
                for px, py, pr in cell.get((a, c), ()):
                    if math.hypot(px - x, py - y) < max(r, pr): return False
        cell.setdefault((i, j), []).append((x, y, r))
        return True
    def road(x, y): return min(float(seg_dist(x, y, p)) - w for p, w, k in ROADS)
    def add(x, y, t, s, r, m=.6, rd=1.4):
        z = float(ground(x, y))
        if z < 1.0 or abs(x) > 206 or y > 206: return False
        if not clear_of(x, y, m) or road(x, y) < rd: return False
        if not far(x, y, r): return False
        T.append((x, y, z, s, rng.uniform(0, 6.283), t))
        return True
    # filari di cipressi
    for x in (-35.5, -24.5):
        for y in range(92, 113, 4): add(x, y, 1, rng.uniform(.9, 1.15), 1.0, .2, .0)
    for i in range(14):
        for s in (1, -1): add(-96 + i * 4.0 - 60 if False else -62 + s * 0, 0, 1, 1, 1) if False else None
    p = ROADS[4][0]
    for i in range(2, len(p) - 2, 2):
        dx, dy = p[i + 1][0] - p[i - 1][0], p[i + 1][1] - p[i - 1][1]
        L = math.hypot(dx, dy)
        for s in (1, -1): add(p[i][0] - dy / L * 3.8 * s, p[i][1] + dx / L * 3.8 * s, 1, rng.uniform(.85, 1.2), 1.0, .5, .8)
    for x, y in ((-15, 2), (15, 2)):
        T.append((x, y, 5.45, .75, 1.0, 2))
        cell.setdefault((int(x // 6), int(y // 6)), []).append((x, y, 2))
    # uliveto a filari sotto la fattoria
    for i in range(9):
        for j in range(6): add(-196 + i * 7.5 + rng.uniform(-.5, .5), 60 + j * 7 + rng.uniform(-.5, .5), 2, rng.uniform(.85, 1.2), 2.4, 1)
    for i in range(8):
        for j in range(4): add(56 + i * 7.2, 26 + j * 7.2 + rng.uniform(-.5, .5), 2, rng.uniform(.8, 1.15), 2.4, 1)
    # boschi: densita' da rumore
    n = 0
    for _ in range(9000):
        x, y = rng.uniform(-206, 206), rng.uniform(-150, 206)
        inpad = any(abs(x - c[0]) < c[2] + 2 and abs(y - c[1]) < c[3] + 2 for c in PADS.values())
        d = float(n2(x, y, 1 / 48, 21))
        if inpad: d *= .30 if rng.random() < .1 else 0
        if d < .50 or rng.random() > (d - .44) * 3.2: continue
        t = 0 if d > .60 else (0 if rng.random() < .55 else (1 if rng.random() < .35 else 2))
        if add(x, y, t, rng.uniform(.8, 1.3), 3.2 if t == 0 else 2.2, 1.6, 1.8): n += 1
        if n > 520: break
    for _ in range(3200):
        x, y = rng.uniform(-205, 205), rng.uniform(-146, 205)
        if float(n2(x, y, 1 / 20, 22)) < .50: continue
        inpad = any(abs(x - c[0]) < c[2] - 2 and abs(y - c[1]) < c[3] - 2 for c in PADS.values())
        if inpad and rng.random() > .16: continue
        add(x, y, 3 if rng.random() < .82 else 4, rng.uniform(.7, 1.4), 1.6, .5, .6)
        if len(T) > 1250: break
    return np.array(T, np.float32)


if __name__ == '__main__':
    out = sys.argv[1]; C.carica(out)
    for f in (borgo, porto, industria, avamposto, fattoria, motel, villa, isolati, cavi):
        n0 = len(b.IDX)
        f()
        print(f'{f.__name__:10s} tri {len(b.IDX) - n0}')
    T = vegetazione()
    MESSI = ripari.disponi(b, T, PADS, ROADS, HM, ground, seg_dist, HALF)
    for x, y, z, sc, a, t in T:
        t = int(t)
        if t == 4: sasso(x, y, z, sc, a)
        elif t < 3:   # tronco solido, invisibile: lo disegna l'istanza
            r, h = ((.20, 6.0), (.45, 6.5), (.26, 1.9))[t]
            b.cyl(x, y, z - .3, z + h * sc, r * sc, 'planks', n=6, visible=False)
    T = T[T[:, 5] < 4]
    T = np.concatenate([T, np.array([(x, y, z, s, r, 3) for x, y, z, s, r in b.verde], np.float32)])      # piantine delle fioriere
    A = b.arrays()
    import bpy  # porta con se' mathutils
    from mathutils.bvhtree import BVHTree
    vi = A['IDX'][(A['FLAG'] & 1) > 0]; CP, CI, m = [A['P']], [vi], len(A['P'])
    for n, Mx, *_ in b.cose: v, I, _ = C.V[n]; CP.append(v[:, :3] @ Mx[:, :3].T + Mx[:, 3]); CI.append(I.astype(np.int64) + m); m += len(v)
    C.pareti(b, BVHTree.FromPolygons(np.concatenate(CP).tolist(), np.concatenate(CI).tolist()))
    b.cose = [c for c, t in zip(b.cose, C.sfoltisci(b.cose)) if t]
    NM = list(C.MOD); GR = list(dict.fromkeys(c[3] for c in b.cose)); print('cose', len(b.cose), 'gruppi', len(GR), 'vertici', sum(len(C.V[c[0]][0]) for c in b.cose), 'tri', sum(len(C.V[c[0]][1]) for c in b.cose), 'da lontano', sum(len(C.V[c[0]][2]) for c in b.cose))
    tri = [(p[0], p[i], p[i + 1]) for p in b.vetri for i in range(1, len(p) - 1)]
    print('schegge di vetro', len(tri), 'fioriere', len(b.verde))
    print('tri', len(A['IDX']), 'visibili', int((A['FLAG'] & 1).sum()), 'solidi', int((A['FLAG'] & 2 > 0).sum()), 'vertici', len(A['P']), 'riquadri', len(A['CHARTS']))
    ar = (A['CHARTS'][:, 0] * A['CHARTS'][:, 1] * A['CHARTS'][:, 2] ** 2).sum()
    print('area luce', round(float(ar)), 'm2; bottino', len(b.loot), 'nodi', len(b.nodes), 'alberi', np.bincount(T[:, 5].astype(int)))
    print('altri tri', len(b.IDX) - n0)
    print('quota', HM.min().round(1), HM.max().round(1))
    kinds = {'room': 0, 'door': 1, 'stair': 2}
    np.savez(f'{out}/world.npz', **A, HM=HM.astype(np.float32), SPLAT=splat().astype(np.float32), TREES=T, LOOT=np.array(b.loot, np.float32),
             NODES=np.array([(*n[:3], kinds[n[3]]) for n in b.nodes], np.float32), LINKS=np.array(b.links, np.int32), FOOT=np.array(FOOT, np.float32),
             COSE_M=np.array([c[1] for c in b.cose], np.float32), COSE_K=np.array([(NM.index(c[0]), GR.index(c[3]), c[4]) for c in b.cose], np.int32), COSE_T=np.array([c[2] for c in b.cose], np.float32), COSE_N=np.array(NM), COSE_G=np.array(GR),
             LAMPS=np.array(b.lamps, np.float32), VETRI=np.array(tri, np.float32), PADS=np.array([v for v in PADS.values()], np.float32), PADN=np.array(list(PADS)), RIPARI=np.array([m[1:4] for m in MESSI], np.float32), RIPN=np.array([m[0] for m in MESSI]))
