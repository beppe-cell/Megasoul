"""Texture piastrellabili della mappa: colore + (normale xy, ruvidita'). Quattordici da foto, le altre generate in numpy.

uso: python textures.py <uscita> [lato=1024]   ->  cNN.png, nNN.png (poi tools/node/pack-textures.mjs), leaves.webp, foglio di controllo
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.ndimage import zoom, gaussian_filter, gaussian_filter1d, minimum_filter, binary_dilation, label, find_objects, sum as ndsum
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from build import LAYERS

N = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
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


def t_brick():
    m, a, b, fu, fv = rows(26, 8, gap=0.045, gy=0.15, seed=2)
    n, f = fbm(16, 4), fbm(80, 2)
    c = flat((.60, .335, .245)) * (0.74 + 0.46 * a[..., None])
    c = mixc(c, (.42, .26, .22), (b > .82) * .7)
    c = mixc(c, (.70, .50, .38), (b < .15) * .6)
    c = c * (0.80 + 0.35 * n[..., None])
    c = mixc(flat((.66, .62, .56)) * (.85 + .25 * f[..., None]), c, m)
    return c, m * (0.75 + .15 * a) + n * .22 + f * .12, 0.010, 0.92 - .06 * m


def grain(fy, seed):
    w = fbm(3, 3) * .10
    g = zoom(np.random.default_rng(seed).random((fy, 6)), (N / fy, N / 6), order=3, mode='grid-wrap', grid_mode=True)
    g2 = zoom(np.random.default_rng(seed + 1).random((min(fy * 2, N), 14)), (N / min(fy * 2, N), N / 14), order=1, mode='grid-wrap', grid_mode=True)
    return np.clip(g * .65 + g2 * .35, 0, 1)


def t_parquet():
    m, a, b, fu, fv = rows(20, 4, shift=.5, seed=12, gap=.010, gy=.035, rnd=1)
    g = grain(200, 8)
    c = flat((.505, .325, .195)) * (.72 + .50 * a[..., None]) * (.78 + .38 * g[..., None])
    w = st(fbm(5, 4), .5, .75)
    c = mixc(c * (.45 + .55 * m[..., None]), (.42, .33, .25), w * .35)
    return c, m * .6 + g * .10, 0.003, .42 + .30 * w + .06 * g


def t_tile():
    # cotto a mano: mattonelle 20x40 sfalsate, ognuna con il suo tono e i bordi consumati
    m, a, b, fu, fv = rows(8, 4, shift=.5, seed=13, gap=.016, gy=.032)
    n, f = fbm(10, 4), fbm(70, 2)
    c = flat((.655, .425, .300)) * (.74 + .40 * a[..., None]) * (.82 + .32 * n[..., None]) * (.94 + .12 * f[..., None])
    c = mixc(c, (.50, .285, .20), (b > .78) * .45)
    c = mixc(c, (.76, .59, .43), (b < .14) * .45)
    c = mixc(flat((.50, .455, .40)), c, m)
    return c, m * .8 + f * .10 + a * .10 + n * .15, 0.004, .72 + .14 * n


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
    p = st(fbm(9, 4), .55, .75)
    return mixc(c, (.40, .385, .36), p * .22) * (1 - .25 * seam[..., None]), f * .5 + seam * .4, 0.007, .94 - .1 * p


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


# ---------------------------------------------------------------- superfici da foto
# In tools/textures: colore (1024 px, gia' ripetibile) e, dove serve, rilievo "_h". Qui le immagini sono
# dritte (riga 0 in alto); photo() le capovolge alla fine per seguire il verso v delle altre texture.
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
G = lambda a, s: gaussian_filter(a, (s, s) + (0,) * (a.ndim - 2), mode='wrap')
LUM = np.array([.30, .59, .11], np.float32)
py, px = np.mgrid[0:N, 0:N].astype(np.float32) / N


def load(name, gray=False):
    im = Image.open(f'{SRC}/{name}.jpg').convert('L' if gray else 'RGB')
    if im.size[0] != N: im = im.resize((N, N), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def close(a, axes=(0, 1), w=14):
    """Chiude il salto di tono fra i due bordi opposti, senza toccare il disegno."""
    a = a.copy(); w = max(2, w * N // 1024)
    for ax in axes:
        b = np.moveaxis(a, ax, 0)
        d = gaussian_filter1d(b[0] - b[-1], 5 * N / 1024, axis=0, mode='wrap')
        for k in range(w):
            f = .5 * (1 - (k + .5) / w)
            b[k] -= d * f; b[-1 - k] += d * f
    return a


def match(c, hexa, chroma=1.0):
    """Porta il colore medio su quello usato per cuocere la luce."""
    t = np.array([int(hexa[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
    m = c.reshape(-1, 3).mean(0)
    g = t / m; l = (t @ LUM) / (m @ LUM)
    return np.clip(c * (l + (g - l) * chroma), 0, 1)


def even(c, k, s):
    """Attenua le chiazze larghe e le ombre di scatto: k 0..1, s raggio in pixel."""
    l = G(c @ LUM, s * N / 1024)
    return c * ((l.mean() / np.maximum(l, .05)) ** k)[..., None]


def bands(l, *bw):
    """Rilievo dalla luminosita', a bande di larghezza (pixel, peso)."""
    h = 0
    for s, w in bw:
        b = G(l, s * N / 1024) - G(l, s * 3 * N / 1024)
        h = h + b / (b.std() + 1e-6) * w
    return h


def relief(name, s=.8):
    return G(close(load(name + '_h', True)), s * N / 1024)


def photo(c, h, slope, ro):
    """slope = pendenza media del rilievo: decide quanto si vede, qualunque sia la scala di h."""
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
    k = slope / (math.sqrt(float((gx * gx + gy * gy).mean())) * .5 + 1e-9)
    ro = np.broadcast_to(np.asarray(ro, np.float32), h.shape)
    return c[::-1], h[::-1], k, ro[::-1]


def rusty(c):
    """0 vernice o zinco, 1 ruggine o legno nudo: si riconosce dalla tinta calda."""
    return st(G(c[..., 0] - c[..., 2], N / 1024), .10, .26)


def t_plaster():
    c = close(load('plaster')); l = c @ LUM
    return photo(match(even(c, .45, 60), 'D7D3CB'), bands(l, (1.0, 1), (3, 1.4), (10, 1)), .13, .90)


def t_concrete():
    c = close(load('concrete')); l = c @ LUM
    return photo(match(even(c, .35, 70), '96938D', .6), bands(l, (.9, 1), (2.5, 1.2), (9, .8)), .15, .86)


def t_planks():
    c = close(load('planks'), (0,)); h = G(load('planks_h', True), .7 * N / 1024)
    # dove cambia l'asse fra bordo destro e sinistro manca la fuga: si aggiunge
    row = np.floor(py * 12).astype(int) % 2 == 0
    gap = row * (1 - st(np.minimum(px, 1 - px) * 1024, .8, 2.4))
    c, h = c * (1 - .82 * gap[..., None]), h * (1 - .9 * gap)
    return photo(match(c, '7D654E', .55), h, .26, .84)


def mirror_light(c, n, x0, k):
    """Toglie la luce laterale su n elementi verticali uguali: la rende simmetrica rispetto alla cresta x0."""
    l = G(c @ LUM, 1.5 * N / 1024).mean(0); u = np.arange(N) / N * n - x0; m = 64
    p = np.zeros(m); w = np.zeros(m); b = np.floor((u % 1) * m).astype(int)
    np.add.at(p, b, l); np.add.at(w, b, 1); p = gaussian_filter1d(p / np.maximum(w, 1), 1.2, mode='wrap')
    q = np.roll(p[::-1], 1); sym = ((p + q) / 2 / p) ** k
    x = (u % 1) * m - .5
    g = np.interp(x, np.arange(-1, m + 1), np.concatenate([sym[-1:], sym, sym[:1]]))
    return c * g[None, :, None]


def t_rooftile():
    c = mirror_light(close(load('rooftile')), 10, 50 / 102.4, 1.0)
    return photo(match(even(c, .25, 9), '945D40', .5), relief('rooftile', 1.4), .55, .78)


def t_corrug():
    c = load('corrug'); r = rusty(c); c = close(c)
    # la foto ha una giunta verticale fra due riquadri: si ripete il lato buono
    cr = 70 / 73.14
    c = mirror_light(c, 14, cr, 1.0)
    l = G(c @ LUM, 2.0 * N / 1024).mean(0)
    c = c * (((l.mean() / l) ** .55)[None, :, None])
    wave = np.cos((px * 14 - cr) * 2 * math.pi) * .5 + .5
    lap = 1 - st(np.abs(py * 1024 - 513), 1.5, 5)
    return photo(match(c, 'B1AEAA'), G(wave, 1) - lap * .25 + bands(c @ LUM, (1.2, 1)) * .012, .62, .46 + .36 * r)


def t_wood():
    c = close(load('wood')); r = rusty(c); l = c @ LUM
    return photo(match(even(c, .4, 60), 'BEBAB1', .8), bands(l, (1.0, 1), (2.5, 1)) - r * 1.5, .11, .60 + .20 * r)


def t_stone():
    c = close(load('stone')); return photo(match(c, '887E6A', .45), relief('stone'), .50, .92)


def thin(c, keep, seed):
    """Toglie una parte delle macchie: ogni macchia scelta e' coperta con vernice pulita presa altrove nella foto."""
    r = np.random.default_rng(seed)
    d = np.clip(G(c, 40 * N / 1024) @ LUM - c @ LUM, 0, 1) + np.clip(c[..., 0] - c[..., 2] - .05, 0, 1)
    dirty = binary_dilation(d > .10, iterations=max(1, 4 * N // 1024))
    lab, n = label(binary_dilation(dirty & (d > .12), iterations=max(1, 7 * N // 1024)))
    out = c.copy(); bad = ndsum(dirty, lab, np.arange(1, n + 1))
    for i, box in enumerate(find_objects(lab), 1):
        if bad[i - 1] < 60 * (N / 1024) ** 2 or r.random() < keep: continue
        y0, y1, x0, x1 = box[0].start, box[0].stop, box[1].start, box[1].stop
        if y0 == 0 or x0 == 0 or y1 == N or x1 == N: continue
        best = None
        for _ in range(400):
            oy, ox = r.integers(0, N, 2)
            iy, ix = np.ix_((np.arange(y0, y1) + oy) % N, (np.arange(x0, x1) + ox) % N)
            e = dirty[iy, ix].mean() * 4 + np.abs(c[iy, ix].mean((0, 1)) - np.median(c[y0:y1, x0:x1], (0, 1))).mean()
            if best is None or e < best[0]: best = (e, iy, ix)
        m = gaussian_filter((lab[y0:y1, x0:x1] == i).astype(np.float32), 3 * N / 1024)[..., None]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - np.minimum(1, m * 1.6)) + c[best[1], best[2]] * np.minimum(1, m * 1.6)
    return out


def t_metal():
    c = thin(close(load('metal')), .34, 4); r = rusty(c); l = c @ LUM
    return photo(match(even(c, .3, 80), 'C1BDB9', .7), bands(l, (1.0, .8), (2.5, .6)) - r * 1.2, .07, .42 + .42 * r)


def t_grass():
    c = close(load('grass')); l = c @ LUM
    return photo(match(even(c, .5, 45), '5A5F2E', .75), bands(l, (.8, 1), (2, 1.3), (7, 1)), .34, .95)


def t_dirt():
    c = close(load('dirt')); l = c @ LUM
    return photo(match(even(c, .5, 60), '887054', .7), bands(l, (1.0, .8), (3, 1.3), (8, .8)), .26, .95)


def t_asphalt():
    c = close(load('asphalt')); l = c @ LUM
    return photo(match(even(c, .5, 60), '5C5A58', .6), bands(l, (.9, 1), (2.2, 1.2), (6, .4)), .22, .80)


def t_cobble():
    h = relief('cobble'); return photo(match(close(load('cobble')), '71685C', .5), h, .42, .95 - .38 * st(h, .3, .55))      # pietre lucidate dal passo, fughe opache


def t_sand():
    c = close(load('sand')); l = c @ LUM
    # la luce viene dall'alto della foto: la luminosita' e' la pendenza, l'altezza si ottiene integrando
    f, fx = np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None, :]
    F = np.fft.fft2(G(l, 2.5 * N / 1024) - l.mean()); D = 2j * math.pi * f
    h = np.real(np.fft.ifft2(F * np.conj(D) / (np.abs(D) ** 2 + (2 * math.pi * fx * .5) ** 2 + (2 * math.pi / 260) ** 2)))
    h = h / h.std() + bands(l, (1.0, 1)) * .05
    return photo(match(even(c, .62, 7), 'C1AA82', .7), h, .17, .95)


def t_rock():
    c = close(load('rock')); return photo(match(c, '8A8170', .6), relief('rock', 1.0), .55, .92)



def leaves(out):
    """Atlante 2x2 con alfa: chioma larga, cipresso, erba, olivo. Ritaglio da fondo magenta."""
    im = np.asarray(Image.open(f'{SRC}/leaves.jpg').convert('RGB'), np.float32) / 255
    H = im.shape[0] // 2
    S = 512
    at = np.zeros((S * 2, S * 2, 4), np.float32)
    # riquadro -> (margine laterale, base a terra, altezza, colore medio, tetto di rosso e di blu rispetto al verde)
    for (ix, iy), (pad, ground, tall, tone, lr, lb) in {(0, 0): (.0, False, 1, (83, 102, 41), 1.0, .72), (1, 0): (.0, False, 1, (47, 67, 33), .90, .78),
                                                      (0, 1): (.01, True, .86, (111, 117, 53), 1.12, .70), (1, 1): (.0, False, 1, (106, 112, 75), 1.02, .88)}.items():
        c = im[iy * H:(iy + 1) * H, ix * H:(ix + 1) * H]
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        mag = np.minimum(r, b) - g                       # 1 sul fondo, negativo sulle foglie
        al = 1 - st(mag, .10, .62)
        # Vicino al bordo il magenta sporca la tinta (JPEG): la tinta viene dalle foglie interne piu' vicine,
        # il disegno dal canale verde, che nel magenta vale zero.
        c = np.stack([np.minimum(r, g * lr), g, np.minimum(b, g * lb)], -1)
        core = (minimum_filter(al, 7) > .97) & (mag < .0)
        w = core.astype(np.float32)[..., None]; near, nw = 0, 0
        for q, e in ((3, 1), (8, .05), (25, .002), (80, 1e-5)):
            near = near + gaussian_filter(c * w, (q, q, 0)) * e; nw = nw + gaussian_filter(w, (q, q, 0)) * e
        near = near / np.maximum(nw, 1e-9)
        lum = np.clip(g / np.maximum(al, .25) / np.maximum(near[..., 1], .02), .35, 1.9)[..., None]
        soft = gaussian_filter(core.astype(np.float32), 1.5)[..., None]
        rgb = np.clip(c * soft + near * lum * (1 - soft), 0, 1)
        m = rgb[al > .6].mean(0); rgb = np.clip(rgb * (1 + (np.array(tone) / 255 / m - 1) * .8), 0, 1)
        ys, xs = np.where(al > .5)
        x0, x1 = np.percentile(xs, [.05, 99.95]); y0, y1 = np.percentile(ys, [.02, 99.98])
        if ground: y1 = y1 - 7            # via la riga scura del taglio a terra
        # sotto l'alfa resta il colore delle foglie vicine: niente aloni nei livelli lontani
        rgb = rgb + (near - rgb) * (1 - st(al, .2, .8))[..., None]
        W = int(round(S * (1 - 2 * pad)))
        box = (float(x0), float(y0), float(x1 + 1), float(y1 + 1))
        Hh = int(round(S * tall)) if ground else W
        res = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, Hh), Image.LANCZOS, box=box))
        t = np.stack([res(rgb[..., i]) for i in range(3)] + [res(al)], -1)
        X, Y = ix * S + (S - W) // 2, iy * S + (S - Hh)
        bg = rgb[al > .9].mean(0)
        at[iy * S:(iy + 1) * S, ix * S:(ix + 1) * S, :3] = bg
        at[Y:Y + Hh, X:X + W] = t
    im = Image.fromarray((np.clip(at, 0, 1) * 255 + .5).astype(np.uint8))
    im.save(f'{out}/leaves.webp', quality=90, method=6, exact=True)
    return im


# Superfici grigie: la compressione ETC1S sporca i grigi appena tinti con blocchetti rosa e verdi.
# Si salva il grigio puro e la tinta media la rimette lo shader (TONE in js/gfx.js). 1 = la ruggine resta a colori.
NEUTRAL = {'plaster': 0, 'concrete': 0, 'asphalt': 0, 'tar': 0, 'paint': 0, 'fabric': 0, 'metal': 1, 'wood': 1, 'corrug': 1}


def neutral(c, keep):
    m = c.reshape(-1, 3).mean(0); t = m / (m @ LUM); g = c / t; l = (g @ LUM)[..., None]
    return np.clip(l + (g - l) * (rusty(c)[..., None] if keep else 0), 0, 1), t


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    C, Q, mean = [], [], {}
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None    # prova veloce di poche texture
    if only: LAYERS = {k: v for k, v in LAYERS.items() if k in only}
    for name, (i, size) in LAYERS.items():
        c, h, amp, ro = globals()['t_' + name]()
        foto = os.path.exists(f'{SRC}/{name}.jpg')
        s = amp if foto else amp * N / size * (.3 if name == 'hay' else 1)
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * s
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * s
        n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        # occlusione locale nel colore
        if not foto:
            ao = np.clip(1 - (gaussian_filter(h, N / 90, mode='wrap') - h) * .9 * min(1, amp * 60), .55, 1.08)
            c = np.clip(c * ao[..., None], 0, 1)
        print(f'{name:9s} pendenza {math.sqrt(float((dx * dx + dy * dy).mean())):.3f}  medio #' + ''.join('%02X' % int(v * 255) for v in c.reshape(-1, 3).mean(0)))
        mean[name] = c.reshape(-1, 3).mean(0)
        if name in NEUTRAL:
            c, t = neutral(c, NEUTRAL[name]); print('          TONE', name, [round(float(v) ** 2.2, 3) for v in t])
        C.append(c[::-1]); Q.append(np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(ro, 0, 1)], -1)[::-1])
    u8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    for (name, (i, _)), c, q in zip(LAYERS.items(), C, Q):
        u8(c).save(f'{out}/c{i:02d}.png', compress_level=1); u8(q).save(f'{out}/n{i:02d}.png', compress_level=1)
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
    print('leaves', os.path.getsize(f'{out}/leaves.webp') // 1024, 'KB')
