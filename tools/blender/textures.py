"""Texture piastrellabili della mappa, generate in numpy: colore + (normale xy, ruvidita').

uso: python textures.py <uscita> [lato=512]   ->  world_c.webp, world_n.webp, leaves.webp, foglio di controllo
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.ndimage import zoom, gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from build import LAYERS

N = int(sys.argv[2]) if len(sys.argv) > 2 else 512
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N   # y = verso v
rng = np.random.default_rng(11)


def pn(fx, fy=None, seed=None):
    """Rumore periodico liscio 0..1."""
    fy = fy or fx
    r = rng if seed is None else np.random.default_rng(seed)
    a = r.random((fy, fx)).astype(np.float32)
    z = zoom(a, (N / fy, N / fx), order=3, mode='grid-wrap', grid_mode=True)
    return np.clip(z, 0, 1)


def fbm(f, o=5, g=0.5, fy=None):
    s, a, t = 0, 1.0, 0
    fy = fy or f
    for i in range(o):
        if max(f, fy) > N / 2: break
        s = s + a * pn(f, fy); t += a; a *= g; f *= 2; fy *= 2
    return s / t


def cells(n, seed=3, jitter=1.0, ax=1.0):
    r = np.random.default_rng(seed)
    p = r.random((n, 2)) if jitter >= 1 else None
    q = np.stack([xx.ravel(), yy.ravel()], 1)
    t = cKDTree(np.mod(p, 1.0), boxsize=1.0)
    d, i = t.query(q, k=2)
    return d[:, 0].reshape(N, N) * math.sqrt(n), d[:, 1].reshape(N, N) * math.sqrt(n), i[:, 0].reshape(N, N)


def st(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mixc(c, d, f):
    return c * (1 - f[..., None]) + np.asarray(d, np.float32) * f[..., None]


def flat(c):
    return np.ones((N, N, 3), np.float32) * np.asarray(c, np.float32)


def rows(ny, nx, shift=0.5, seed=1, gap=0.06, gy=None, rnd=0.0):
    """Mattoni o assi: ritorna maschera (1 dentro), identita' casuale, coordinate locali."""
    r = np.random.default_rng(seed)
    j = np.floor(yy * ny).astype(int)
    off = (j % 2) * shift + r.random(ny)[j % ny] * rnd
    u = xx * nx + off
    i = np.floor(u).astype(int) % nx
    fu, fv = u - np.floor(u), yy * ny - j
    gy = gy or gap * ny / nx
    ex = np.minimum(fu, 1 - fu) / gap
    ey = np.minimum(fv, 1 - fv) / gy
    m = np.minimum(ex, ey)
    ident = r.random((ny, nx))[j, i]
    id2 = r.random((ny, nx))[j, i]
    return st(m, 0.5, 1.5), ident, id2, fu, fv


def t_plaster():
    big, mid, fine = fbm(3, 5), fbm(12, 4), fbm(90, 2)
    d1, d2, _ = cells(9, 5)
    crack = (1 - st(d2 - d1, 0.0, 0.016)) * st(fbm(4, 3), 0.55, 0.66)
    h = mid * 0.5 + fine * 0.35 - crack * 0.5
    c = flat((.875, .860, .830)) * (0.90 + 0.17 * big[..., None]) * (0.96 + 0.08 * fine[..., None])
    c = mixc(c, (.62, .57, .50), st(big, .60, .80) * .30 + crack * .5)
    return c, h, 0.006, 0.90 - 0.08 * mid


def t_brick():
    m, a, b, fu, fv = rows(26, 8, gap=0.045, gy=0.15, seed=2)
    n, f = fbm(16, 4), fbm(80, 2)
    c = flat((.60, .335, .245)) * (0.74 + 0.46 * a[..., None])
    c = mixc(c, (.42, .26, .22), (b > .82) * .7)
    c = mixc(c, (.70, .50, .38), (b < .15) * .6)
    c = c * (0.80 + 0.35 * n[..., None])
    c = mixc(flat((.66, .62, .56)) * (.85 + .25 * f[..., None]), c, m)
    c = mixc(c, (.74, .71, .66), st(fbm(5, 4), .60, .76) * .35)
    return c, m * (0.75 + .15 * a) + n * .22 + f * .12, 0.010, 0.92 - .06 * m


def t_concrete():
    big, mid, fine = fbm(3, 6), fbm(14, 4), fbm(110, 2)
    d, _, _ = cells(420, 8)
    r = np.random.default_rng(4)
    pores = 1 - st(d, 0.06, 0.13)
    seam = np.minimum(np.abs(((yy * 2) % 1) - .5) / .0065, 9)
    seam = 1 - st(seam, .6, 1.4)
    c = flat((.60, .59, .565)) * (.80 + .36 * big[..., None]) * (.95 + .1 * fine[..., None])
    c = mixc(c, (.36, .35, .33), pores * .5 + seam * .45)
    streak = st(pn(40, 2) * .6 + pn(90, 3) * .4, .56, .80) * st(big, .4, .7)
    c = mixc(c, (.42, .40, .37), streak * .38)
    return c, mid * .45 + fine * .3 - pores * .5 - seam * .7, 0.007, .86 - .1 * big


def grain(fy, seed):
    w = fbm(3, 3) * .10
    g = zoom(np.random.default_rng(seed).random((fy, 6)), (N / fy, N / 6), order=3, mode='grid-wrap', grid_mode=True)
    g2 = zoom(np.random.default_rng(seed + 1).random((min(fy * 2, N), 14)), (N / min(fy * 2, N), N / 14), order=1, mode='grid-wrap', grid_mode=True)
    return np.clip(g * .65 + g2 * .35, 0, 1)


def t_planks():
    m, a, b, fu, fv = rows(12, 1, shift=0.37, seed=6, gap=.004, gy=.05, rnd=1)
    g = grain(170, 5)
    c = flat((.585, .445, .315)) * (.70 + .52 * a[..., None]) * (.74 + .46 * g[..., None])
    c = mixc(c, (.50, .48, .45), st(fbm(4, 4), .45, .75) * .55)
    nail = np.zeros((N, N), np.float32)
    for k in (.03, .97, .47, .53):
        nail = np.maximum(nail, 1 - st(np.hypot((fu - k) * 24, (fv - .5) * 1.0) / .09, .7, 1.2))
    c = mixc(c * (.35 + .65 * m[..., None]), (.16, .14, .13), nail)
    return c, m * .8 + g * .22 + a * .15, 0.010, .82 - .08 * g


def t_rooftile():
    nx, ny = 10, 5
    i = np.floor(xx * nx).astype(int)
    fu = xx * nx - i
    v = yy * ny + (i % 2) * .5
    j = np.floor(v).astype(int) % ny
    fv = v - np.floor(v)
    r = np.random.default_rng(9)
    a, b = r.random((ny, nx))[j, i], r.random((ny, nx))[j, i]
    cover = i % 2 == 0
    arc = np.sqrt(np.clip(1 - (2 * fu - 1) ** 2, 0, 1))
    h = np.where(cover, arc, 1 - arc) * .5 + .5 * cover
    lip = 1 - st(fv, .0, .035)
    h = h * .82 + (1 - fv) * .20 - lip * .10
    n, f = fbm(10, 4), fbm(80, 2)
    c = flat((.735, .425, .285)) * (.72 + .42 * a[..., None]) * (.82 + .30 * n[..., None])
    c = mixc(c, (.80, .62, .46), (b > .75) * .45)
    c = mixc(c, (.40, .28, .22), (b < .2) * .4 + lip * .45)
    c = c * np.where(cover, 1.0, .58 + .30 * np.abs(2 * fu - 1))[..., None]
    c = mixc(c, (.52, .52, .40), st(fbm(6, 5), .60, .78) * .45)
    return c, h + f * .05, 0.055, .86 + 0 * f


def t_corrug():
    k = 14
    s = np.sin(2 * math.pi * xx * k)
    n, f = fbm(6, 5), fbm(70, 2)
    h = np.tanh(s * 1.6) * .5 + .5
    c = flat((.80, .80, .79)) * (.84 + .20 * h[..., None]) * (.88 + .18 * n[..., None])
    streak = pn(56, 3)
    rust = st(n * .6 + streak * .4, .60, .72)
    seam = 1 - st(np.abs(yy - .5) / .006, .5, 1.5)
    rust = np.clip(rust + seam * .35, 0, 1)
    c = mixc(c, (.42, .25, .16), rust * .62)
    bolt = 1 - st(np.hypot(((xx * k / 2) % 1 - .625) * 2 / k * 2, ((yy + .06) % .5) - .03) / .008, .6, 1.2)
    return mixc(c, (.35, .34, .33), bolt * .8), h * .9 + bolt * .2 - seam * .2, 0.020, .48 + .34 * rust


def t_parquet():
    m, a, b, fu, fv = rows(20, 4, shift=.5, seed=12, gap=.010, gy=.035, rnd=1)
    g = grain(200, 8)
    c = flat((.505, .325, .195)) * (.72 + .50 * a[..., None]) * (.78 + .38 * g[..., None])
    w = st(fbm(5, 4), .5, .75)
    c = mixc(c * (.45 + .55 * m[..., None]), (.42, .33, .25), w * .35)
    return c, m * .6 + g * .10, 0.003, .42 + .30 * w + .06 * g


def t_tile():
    m, a, b, fu, fv = rows(8, 8, shift=0, seed=13, gap=.028)
    n, f = fbm(10, 4), fbm(70, 2)
    c = flat((.690, .455, .345)) * (.80 + .30 * a[..., None]) * (.86 + .24 * n[..., None])
    c = mixc(flat((.60, .56, .50)), c, m)
    w = st(fbm(4, 5), .52, .78)
    return mixc(c, (.50, .42, .36), w * .30), m * .8 + f * .06 + a * .08, 0.004, .52 + .25 * w


def t_wood():
    g = grain(150, 15)
    n = fbm(5, 5)
    chip = st(fbm(18, 4), .66, .72)
    c = flat((.84, .83, .80)) * (.88 + .16 * g[..., None]) * (.90 + .14 * n[..., None])
    return mixc(c, (.50, .39, .28), chip * .75), g * .25 - chip * .4, 0.003, .62 + .16 * chip


def t_stone():
    r = np.random.default_rng(21)
    ny, pts = 11, []
    for j in range(ny):
        k = r.integers(6, 9)
        for i in range(k):
            pts.append(((i + r.random() * .5 + (j % 2) * .5) / k, (j + .5 + r.uniform(-.16, .16)) / ny))
    p = np.mod(np.array(pts), 1.0)
    wx = xx + (fbm(8, 3) - .5) * .02
    wy = yy + (fbm(8, 3) - .5) * .02
    q = np.stack([np.mod(wx, 1).ravel(), np.mod(wy, 1).ravel()], 1)
    q = np.clip(q, 0, 1 - 1e-7)
    d, i = cKDTree(p * [1, 1], boxsize=1.0).query(q, k=2)
    e = ((d[:, 1] - d[:, 0]) * 11).reshape(N, N)
    i = i[:, 0].reshape(N, N)
    m = st(e, .05, .24)
    dome = st(e, .0, .7)
    a, b = r.random(len(p))[i], r.random(len(p))[i]
    n, f = fbm(14, 5), fbm(80, 2)
    c = flat((.655, .605, .520)) * (.70 + .46 * a[..., None]) * (.76 + .40 * n[..., None])
    c = mixc(c, (.60, .52, .42), (b > .7) * .5)
    c = mixc(flat((.60, .56, .49)) * (.80 + .3 * f[..., None]), c, m)
    c = mixc(c, (.42, .45, .32), st(fbm(5, 5), .62, .80) * .40)
    return c * (.72 + .28 * m[..., None]), dome * .8 + n * .30 + f * .08, 0.030, .92 + 0 * f


def t_metal():
    n, f = fbm(5, 5), fbm(90, 2)
    scr = np.zeros((N, N), np.float32)
    im = Image.new('L', (N, N))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(31)
    for _ in range(70):
        x, y, a, l = r.random() * N, r.random() * N, r.random() * 6.28, r.random() * N * .12
        d.line([x, y, x + math.cos(a) * l, y + math.sin(a) * l], fill=int(r.integers(60, 200)))
    scr = np.asarray(im, np.float32) / 255
    rust = st(fbm(7, 6), .625, .70)
    halo = st(fbm(7, 6), .55, .70)
    c = flat((.82, .82, .81)) * (.90 + .14 * n[..., None])
    c = mixc(c, (.60, .60, .60), scr * .5)
    c = mixc(c, (.40, .23, .14), rust * .8)
    return c, f * .15 - rust * .4 - scr * .2, 0.003, .44 + .40 * rust + .08 * n


def t_paint():
    n, f = fbm(3, 5), fbm(110, 2)
    drip = fbm(26, 4, fy=3)
    c = flat((.90, .90, .89)) * (.90 + .13 * n[..., None]) * (.95 + .07 * drip[..., None])
    return c, f * .12 + n * .2, 0.0015, .34 + .22 * n


def t_fabric():
    k = 64
    a, b = np.sin(2 * math.pi * xx * k), np.sin(2 * math.pi * yy * k)
    chk = (np.floor(xx * k * 2) + np.floor(yy * k * 2)) % 2
    h = np.where(chk > 0, np.abs(a), np.abs(b))
    n = fbm(5, 5)
    fold = fbm(4, 3)
    return flat((.80, .79, .77)) * (.80 + .18 * h[..., None]) * (.82 + .28 * n[..., None]), h * .15 + fold * .9, 0.010, .95 + 0 * n


def t_crate():
    m, a, b, fu, fv = rows(6, 1, shift=0, seed=33, gap=.002, gy=.035)
    g = grain(180, 18)
    e = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    fr = 1 - st(e, .088, .096)
    dg = 1 - st(np.abs((xx - yy)) / 1.414, .045, .050)
    fr = np.maximum(fr, dg)
    line = np.maximum(1 - st(np.abs(e - .092) / .006, .4, 1.4), (1 - st(np.abs(np.abs(xx - yy) / 1.414 - .0475) / .005, .4, 1.4)) * (e > .09))
    gv = grain(160, 19).T
    side = (np.minimum(xx, 1 - xx) < .092) & (np.minimum(yy, 1 - yy) > np.minimum(xx, 1 - xx))
    gg = np.where(side, gv, g)
    c = flat((.640, .490, .320)) * (.74 + .34 * a[..., None]) * (.74 + .44 * gg[..., None])
    c = mixc(c, flat((.70, .55, .37)) * (.72 + .46 * gg[..., None]), fr)
    c = c * (1 - .6 * line[..., None]) * (.55 + .45 * np.maximum(m, fr)[..., None])
    nail = 0
    for u in (.045, .955):
        for v in (.12, .30, .5, .70, .88):
            nail = np.maximum(nail, 1 - st(np.hypot(xx - u, yy - v) / .008, .6, 1.2))
    return mixc(c, (.18, .16, .15), nail), fr * .7 + np.maximum(m, fr) * .25 + gg * .08, 0.022, .80 + 0 * g


def t_tar():
    f, n = fbm(120, 2), fbm(5, 5)
    seam = 1 - st(np.abs(((xx * 3) % 1) - .5) / .012, .6, 1.4)
    c = flat((.335, .330, .325)) * (.78 + .30 * n[..., None]) * (.80 + .40 * f[..., None])
    p = st(fbm(4, 4), .60, .70)
    return mixc(c, (.46, .44, .40), p * .5) * (1 - .25 * seam[..., None]), f * .5 + seam * .4, 0.007, .94 - .1 * p


def t_hay():
    im = Image.new('L', (N * 2, N * 2), 60)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(41)
    M = N * 2
    for _ in range(5200):
        x, y, a, l = r.random() * M, r.random() * M, r.normal(0, .55), r.uniform(.05, .16) * M
        v = int(r.integers(70, 255))
        for ox in (-M, 0, M):
            for oy in (-M, 0, M):
                if -l < x + ox < M and -l < y + oy < M + l:
                    d.line([x + ox, y + oy, x + ox + math.cos(a) * l, y + oy + math.sin(a) * l], fill=v, width=3)
    g = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
    n = fbm(4, 4)
    return flat((.860, .715, .395)) * (.42 + .72 * g[..., None]) * (.84 + .28 * n[..., None]), g, 0.022, .95 + 0 * g


def blades(seed, count, lo, hi, spread):
    M = N * 2
    im = Image.new('L', (M, M), 40)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y, a, l = r.random() * M, r.random() * M, -math.pi / 2 + r.normal(0, spread), r.uniform(.012, .035) * M
        v = int(r.integers(lo, hi))
        for ox in (-M, 0, M):
            for oy in (-M, 0, M):
                if -l < x + ox < M + l and -l < y + oy < M + l:
                    d.line([x + ox, y + oy, x + ox + math.cos(a) * l, y + oy + math.sin(a) * l], fill=v, width=2)
    return np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255


def t_grass():
    g = blades(51, 26000, 60, 255, .9)
    n, k = fbm(4, 5), fbm(7, 4)
    c = flat((.400, .445, .205)) * (.46 + .74 * g[..., None])
    c = mixc(c, flat((.620, .560, .310)) * (.50 + .66 * g[..., None]), st(n, .42, .68) * .72)
    c = mixc(c, (.40, .33, .23), st(k, .62, .78) * .55)
    return c, g * .8 + n * .5, 0.030, .96 + 0 * g


def t_dirt():
    n, f = fbm(5, 6), fbm(100, 2)
    d, _, i = cells(700, 61)
    r = np.random.default_rng(62)
    sz = r.random(700)[i]
    peb = (1 - st(d, .16, .30)) * (sz > .55)
    c = flat((.560, .455, .335)) * (.72 + .46 * n[..., None]) * (.88 + .22 * f[..., None])
    c = mixc(c, flat((.62, .57, .50)) * (.7 + .5 * sz[..., None]), peb * .85)
    return c, n * .6 + peb * .4 + f * .2, 0.030, .95 + 0 * n


def t_asphalt():
    d, _, i = cells(5200, 71)
    r = np.random.default_rng(72)
    s = r.random(5200)[i]
    n, big = fbm(6, 5), fbm(2, 5)
    ag = (1 - st(d, .25, .48))
    d1, d2, _ = cells(8, 73)
    e = (d2 - d1) + (fbm(20, 3) - .5) * .06
    crack = (1 - st(np.abs(e), .004, .020)) * st(big, .48, .60)
    c = flat((.365, .360, .355)) * (.78 + .32 * n[..., None])
    c = mixc(c, flat((.50, .49, .47)) * (.45 + .85 * s[..., None]), ag * .55)
    c = mixc(c, (.13, .13, .13), crack * .85)
    return c, ag * .35 - crack * 1.0 + n * .2, 0.009, .90 + 0 * n


def t_cobble():
    m, a, b, fu, fv = rows(20, 16, shift=.5, seed=81, gap=.085, gy=.10, rnd=.3)
    dome = np.minimum(1, (np.minimum(fu, 1 - fu) * 3.2)) * np.minimum(1, np.minimum(fv, 1 - fv) * 3.2)
    n, f = fbm(8, 5), fbm(90, 2)
    c = flat((.565, .535, .490)) * (.66 + .52 * a[..., None]) * (.80 + .32 * n[..., None])
    c = mixc(c, (.52, .43, .36), (b > .75) * .5)
    c = mixc(flat((.42, .37, .30)) * (.8 + .3 * f[..., None]), c, m)
    return c, m * .5 + dome * .5 + f * .08, 0.020, .80 + .12 * (1 - m)


def t_sand():
    n, f = fbm(4, 5), fbm(130, 1)
    rip = np.sin(2 * math.pi * (yy * 16 + (fbm(3, 3) - .5) * 5)) * .5 + .5
    c = flat((.835, .735, .560)) * (.84 + .20 * n[..., None]) * (.93 + .12 * f[..., None]) * (.95 + .07 * rip[..., None])
    return c, rip * .55 + n * .5 + f * .1, 0.022, .95 + 0 * n


def t_rock():
    a = 1 - np.abs(2 * fbm(4, 6, .55) - 1)
    b = 1 - np.abs(2 * fbm(6, 6, .55, fy=14) - 1)
    f, n = fbm(100, 2), fbm(3, 5)
    h = a * .55 + b * .55
    c = flat((.600, .555, .490)) * (.50 + .55 * h[..., None]) * (.84 + .28 * n[..., None]) * (.94 + .1 * f[..., None])
    c = mixc(c, (.44, .45, .33), st(fbm(5, 5), .60, .78) * .40)
    return c, h, 0.12, .92 + 0 * n


def leaves(out):
    """Atlante 2x2 con alfa: chioma larga, cipresso, erba, olivo."""
    S, K = 512, 3
    M = S * K
    at = np.zeros((S * 2, S * 2, 4), np.float32)

    def tile(ix, iy, fn, bg):
        im = Image.new('RGBA', (M, M), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im), np.random.default_rng(100 + ix + iy * 2))
        a = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255
        # colore di fondo sotto l'alfa: niente aloni scuri nei mip
        al = a[..., 3:4]
        rgb = np.where(al > .02, a[..., :3] / np.maximum(al, .02) * np.minimum(1, al * 50), 0)
        col = np.where(al > .35, a[..., :3], np.array(bg, np.float32))
        at[iy * S:(iy + 1) * S, ix * S:(ix + 1) * S] = np.concatenate([col, al], -1)

    def leaf(d, x, y, a, l, w, c):
        ca, sa = math.cos(a), math.sin(a)
        p = [(0, 0), (.25, .75), (.5, 1), (.78, .62), (1, 0), (.78, -.62), (.5, -1), (.25, -.75)]
        q = [(x + u * l * ca - v * w * sa, y + u * l * sa + v * w * ca) for u, v in p]
        d.polygon(q, fill=(*c, 255))
        k = tuple(int(v * .80) for v in c)
        d.polygon([q[0], q[1], q[2], q[3], q[4]], fill=(*k, 255))

    def shade(r, base, lo=.55, hi=1.15):
        k = r.uniform(lo, hi)
        return tuple(int(min(255, max(0, v * k + r.normal(0, 5)))) for v in base)

    def blob(d, r, n, base, l, w, R=.46):
        for i in range(n):
            t = i / n
            a, q = r.random() * 6.283, math.sqrt(r.random()) * R
            wob = 1 + .22 * math.sin(a * 5 + 1) + .12 * math.sin(a * 9)
            x, y = M * (.5 + math.cos(a) * q * wob * .92), M * (.5 + math.sin(a) * q * wob * .92)
            c = shade(r, base, .42 + .45 * t, .62 + .62 * t)
            leaf(d, x, y, a + r.normal(0, .8), l * M * r.uniform(.7, 1.2), w * M * r.uniform(.8, 1.2), c)
    tile(0, 0, lambda d, r: blob(d, r, 1100, (104, 128, 52), .075, .020), (.25, .32, .13))
    tile(1, 0, lambda d, r: blob(d, r, 2100, (62, 88, 44), .060, .008, .45), (.15, .22, .11))
    tile(1, 1, lambda d, r: blob(d, r, 1500, (138, 146, 98), .070, .010), (.34, .37, .24))

    def tuft(d, r):
        for i in range(210):
            x = M * r.uniform(.12, .88)
            h = M * r.uniform(.35, .95) * (1 - abs(x / M - .5) * .9)
            b = r.normal(0, .16) * h
            w = M * r.uniform(.004, .009)
            c = shade(r, (150, 146, 74) if r.random() < .45 else (112, 128, 54), .60, 1.15)
            pts = [(x - w, M), (x - w * .8 + b * .3, M - h * .5), (x + b, M - h), (x + w * .8 + b * .3, M - h * .5), (x + w, M)]
            d.polygon(pts, fill=(*c, 255))
    tile(0, 1, tuft, (.42, .43, .22))
    im = Image.fromarray((np.clip(at, 0, 1) * 255 + .5).astype(np.uint8))
    im.save(f'{out}/leaves.webp', quality=88, method=6, exact=True)
    return im


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    C, Q, mean = [], [], {}
    for name, (i, size) in LAYERS.items():
        c, h, amp, ro = globals()['t_' + name]()
        s = amp * N / size
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * s
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * s
        n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        # occlusione locale nel colore
        ao = np.clip(1 - (gaussian_filter(h, N / 90, mode='wrap') - h) * .9 * min(1, amp * 60), .55, 1.08)
        c = np.clip(c * ao[..., None], 0, 1)
        mean[name] = c.reshape(-1, 3).mean(0)
        C.append(c[::-1]); Q.append(np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(ro, 0, 1)], -1)[::-1])
    u8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    u8(np.concatenate(C)).save(f'{out}/world_c.webp', quality=82, method=6)
    u8(np.concatenate(Q)).save(f'{out}/world_n.webp', quality=86, method=6)
    np.savez(f'{out}/means.npz', **mean)
    lv = leaves(out)
    k = 7
    sh = np.ones((4 * 256, k * 256, 3))
    for i, c in enumerate(C):
        y, x = divmod(i, k)
        L = np.array([-.5, .5, .7]); L = L / np.linalg.norm(L)
        n = Q[i][..., :2] * 2 - 1
        lam = n[..., 0] * L[0] + n[..., 1] * L[1] + np.sqrt(np.clip(1 - (n ** 2).sum(-1), 0, 1)) * L[2]
        im = np.clip(c * (lam / L[2])[..., None], 0, 1)
        sh[y * 256:(y + 1) * 256, x * 256:(x + 1) * 256] = np.asarray(u8(im).resize((256, 256), Image.LANCZOS)) / 255
    u8(sh).save(f'{out}/tex_sheet.png')
    bg = Image.new('RGBA', lv.size, (120, 150, 190, 255)); bg.alpha_composite(lv); bg.convert('RGB').resize((768, 768)).save(f'{out}/leaves_sheet.png')
    for f in ('world_c', 'world_n', 'leaves'):
        print(f, os.path.getsize(f'{out}/{f}.webp') // 1024, 'KB')
