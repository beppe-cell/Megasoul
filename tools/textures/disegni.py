"""Disegni delle skin: riquadri che si ripetono senza bordi. Colore = pittura o stoffa, trasparenza = quanto brilla da solo (da 0,4 a 1).
   python disegni.py <cartella di uscita> [nomi...]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 512
Y, X = np.mgrid[0:N, 0:N] / N
R = np.random.default_rng


def rumore(f, seme, ott=1, pers=.5, fx=None):
    """Rumore di Perlin periodico, circa -1..1. f celle per lato (fx in orizzontale)."""
    o = np.zeros((N, N)); amp = tot = 0; amp = 1.; r = R(seme); fx = fx or f
    for k in range(ott):
        a, b = f * 2 ** k, fx * 2 ** k; g = r.random((a, b)) * 2 * np.pi; gy, gx = np.sin(g), np.cos(g)
        y, x = Y * a, X * b; j, i = y.astype(int), x.astype(int); v, u = y - j, x - i; su, sv = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10)
        def d(jj, ii): q, p = (j + jj) % a, (i + ii) % b; return gx[q, p] * (u - ii) + gy[q, p] * (v - jj)
        o += amp * ((d(0, 0) * (1 - su) + d(0, 1) * su) * (1 - sv) + (d(1, 0) * (1 - su) + d(1, 1) * su) * sv); tot += amp; amp *= pers
    return o / tot * 1.6


def celle(n, seme, x=X, y=Y, reg=0.):
    """Celle di Voronoi periodiche: distanza dalla prima, dalla seconda, numero della cella."""
    r = R(seme); P = (np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing='ij'), -1).reshape(-1, 2) + .5 + (r.random((n * n, 2)) - .5) * (1 - reg)) / n
    d1 = np.full(x.shape, 9.); d2 = d1.copy(); w = np.zeros(x.shape, int)
    for k, (py, px) in enumerate(P):
        dy, dx = np.abs(y % 1 - py), np.abs(x % 1 - px); d = np.hypot(np.minimum(dy, 1 - dy), np.minimum(dx, 1 - dx)); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); w = np.where(m, k, w); d1 = np.where(m, d, d1)
    return d1 * n, d2 * n, w


hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def mix(a, b, k): return a + (b - a) * np.asarray(k)[..., None]
def pieno(h): return np.broadcast_to(hx(h), (N, N, 3)).copy()
def quadri(v, n): k = N // n; return v[k // 2::k, k // 2::k].repeat(k, 0).repeat(k, 1)
def strati(base, l):
    c = pieno(base)
    for h, m in l: c = mix(c, hx(h), m)
    return c
def grana(c, k=.03, seme=9): return c * (1 + k * R(seme).standard_normal((N, N, 1))) * (1 + k * rumore(6, seme + 1, 3)[..., None])
def soglia(v, q, m=.03): t = np.quantile(v, 1 - q); return ss(t - m, t + m, v)


def digitale(cols, qs, n, s):      # mimetica a quadretti: macchie grandi spezzate da quadretti piccoli
    c = pieno(cols[0])
    for i, (h, q) in enumerate(zip(cols[1:], qs)):
        v = quadri(rumore(5, s + i * 7, 3, .6, 4) + .35 * R(s + i).standard_normal((N, N)) * 0, n) + .22 * quadri(rumore(24, s + i * 7 + 3, 2), n); c = mix(c, hx(h), (v > np.quantile(v, 1 - q)) * 1.)
    return c


def macchie(cols, qs, f, s, fx=None):
    c = pieno(cols[0])
    for i, (h, q) in enumerate(zip(cols[1:], qs)): c = mix(c, hx(h), soglia(rumore(f, s + i * 5, 4, .45, fx), q))
    return c


def striature(f, fx, s, q, amp=.10):   # strisce di tigre: onde interrotte
    w = rumore(4, s, 3) * amp; r = np.abs(((Y + w) * f) % 1 - .5) * 2; sp = .55 + .75 * rumore(5, s + 3, 2, .5, fx); return ss(0, .10, sp * q * 2 - r)


def esci(d, n, c, e=None):
    im = lambda v: Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)).resize((384, 384), Image.LANCZOS); q = im(c)
    if e is not None: q.putalpha(im(.4 + .6 * np.clip(e, 0, 1)))      # mai sotto 0,4: il browser perde il colore dove la trasparenza e' piena
    q.save(f'{d}/{n}.webp', quality=82, alpha_quality=70, exact=True, method=6)


D = {}
def disegno(f): D[f.__name__] = f; return f

@disegno
def deserto(): return grana(digitale(['b89f78', 'cdb78f', '8f7550', '6b5438'], [.42, .30, .13], 64, 11)), None
@disegno
def neve(): return grana(digitale(['bfc4c8', 'd6d9db', '949ca4', '606a73'], [.40, .22, .08], 64, 23)), None
@disegno
def notte(): return grana(macchie(['1c1e22', '2b2f36', '111215', '3c424b'], [.40, .30, .10], 4, 31, 3)), None
@disegno
def urbano(): return grana(digitale(['7d838a', '9ea4aa', '4a4f56', '25282d'], [.38, .30, .14], 64, 47)), None

@disegno
def tigre():
    s = striature(9, 3, 5, .62, .10); g = rumore(3, 8, 3); return grana(mix(mix(pieno('d9791c'), hx('f0b45a'), ss(-.1, .5, g)), hx('17120e'), s), .035), None

@disegno
def laguna():      # schegge a spigoli vivi
    _, _, a = celle(7, 5); _, _, b = celle(12, 8); r = R(3); P = np.array([hx(h) for h in ('0d4a60', '17707f', '082c40', '4a9c9c', '062433', 'b9cfc8')]); c = P[r.choice(6, 49, p=[.26, .24, .2, .14, .12, .04])][a]; m = (r.random(144) < .16)[b]; return grana(mix(c, hx('082c40'), m * .8)), None

@disegno
def leopardo():
    d1, d2, w = celle(9, 12, X + .02 * rumore(9, 3, 2), Y + .02 * rumore(9, 4, 2), .35); an = rumore(16, 6, 2); g = R(4).random(81)[w]; anello = ss(.20, .24, d1 + .05 * an) * (1 - ss(.36, .41, d1 + .06 * rumore(22, 8, 1))) * (rumore(18, 14, 1) > -.42); c = mix(pieno('d3a35d'), hx('e6c48a'), ss(-.3, .5, rumore(3, 2, 2))); c = mix(c, hx('a5682f'), (1 - ss(.18, .24, d1)) * .85); return grana(mix(c, hx('1f130b'), anello), .03), None

@disegno
def fiori():       # camicia hawaiana
    K = 2; im = Image.new('RGB', (N * K, N * K), '#12495a'); dr = ImageDraw.Draw(im); r = R(21)
    def poli(x, y, pt, col):
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1): dr.polygon([((x + px + ox) * N * K, (y + py + oy) * N * K) for px, py in pt], fill=col)
    def foglia(x, y, a, L, w, col):
        t = np.linspace(0, 1, 18); l = np.sin(t * np.pi) ** .8 * w; p = np.concatenate([np.stack([t * L, l], 1), np.stack([t[::-1] * L, -l[::-1]], 1)]); c, s = np.cos(a), np.sin(a); poli(x, y, p @ np.array([[c, s], [-s, c]]), col)
    for k in range(26):
        x, y = r.random(2); a = r.random() * 6.28
        for j in range(5): foglia(x, y, a + (j - 2) * .42, .13 - .012 * abs(j - 2), .012, ('#1f7a63', '#2f9c74', '#0d5f5a')[k % 3])
    P = []
    for _ in range(900):
        q = r.random(2)
        if all(np.hypot(*np.minimum(np.abs(q - p), 1 - np.abs(q - p))) > .235 for p in P): P.append(q)
    for k, (x, y) in enumerate(P):
        a = r.random() * 6.28; s = .088 + .02 * r.random(); A, B = (('#f2efe6', '#f3c5cf'), ('#ff6a5c', '#ffa07a'), ('#ffc845', '#ffe39a'))[k % 3]
        for j in range(5): foglia(x, y, a + j * 1.2566, s, s * .40, A)
        for j in range(5): foglia(x, y, a + j * 1.2566, s * .62, s * .16, B)
        foglia(x - .012, y, 0, .024, .012, '#ffb52e' if k % 3 != 2 else '#c2451e')
    return grana(np.asarray(im.resize((N, N), Image.LANCZOS)) / 255., .025), None

@disegno
def scozzese():
    def b(v, l): return sum(((v * 2 % 1 > a) & (v * 2 % 1 < z)) * 1. for a, z in l)
    def banda(v): c = pieno('a3171f'); c = mix(c, hx('16213f'), b(v, [(.30, .52)])); c = mix(c, hx('0f3d2c'), b(v, [(.60, .82)])); c = mix(c, hx('f0e2b0'), b(v, [(.405, .425), (.955, .965)])); return mix(c, hx('0c0c10'), b(v, [(.24, .26), (.56, .575), (.86, .88)]))
    t = ((X * N + Y * N).astype(int) // 3) % 2; return grana(np.where(t[..., None] == 0, banda(X), banda(Y)), .03), None

@disegno
def lava():
    d1, d2, _ = celle(6, 9, X + .035 * rumore(5, 1, 3), Y + .035 * rumore(5, 2, 3)); e1, e2, _ = celle(15, 19, X + .012 * rumore(9, 5, 2), Y + .012 * rumore(9, 6, 2)); k = d2 - d1; v = 1 - ss(.0, .16, k); f = (1 - ss(.0, .10, e2 - e1)) * ss(.55, .05, k) * .7; q = np.clip(v + f, 0, 1); cal = ss(-.35, .5, rumore(3, 7, 2)); q = q * (.35 + .65 * cal); c = grana(mix(pieno('191414'), hx('352a27'), ss(-.2, .5, rumore(10, 4, 4))), .09); c = mix(c, hx('ff4a08'), ss(.08, .5, q)); c = mix(c, hx('ffd55a'), ss(.55, .95, q)); return c, ss(.10, .75, q)

@disegno
def circuito():
    K = 2; n = 32; im = Image.new('L', (N * K, N * K), 0); dr = ImageDraw.Draw(im); r = R(6); occ = np.zeros((n, n), bool); u = N * K / n; D8 = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    for _ in range(420):
        x, y = r.integers(0, n, 2); d = r.choice([0, 2, 4, 6]); pt = [(x, y)]; lung = r.integers(4, 15)
        if occ[y, x]: continue
        cel = [(x, y)]
        for i in range(lung):
            e = d if r.random() > .25 else (d + r.choice([-1, 1])) % 8; a, b = pt[-1][0] + D8[e][0], pt[-1][1] + D8[e][1]
            if occ[b % n, a % n] or (a % n, b % n) in [(p % n, q % n) for p, q in cel]: break
            pt.append((a, b)); cel.append((a, b)); d = e
        if len(pt) < 4: continue
        for a, b in cel: occ[b % n, a % n] = True
        w = int(r.choice([3, 3, 4, 6]))
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                q = [((a + .5 + ox * n) * u, (b + .5 + oy * n) * u) for a, b in pt]; dr.line(q, fill=255, width=w, joint='curve')
                for (a, b) in (q[0], q[-1]): dr.ellipse([a - 9, b - 9, a + 9, b + 9], fill=255); dr.ellipse([a - 4, b - 4, a + 4, b + 4], fill=0)
    l = np.asarray(im.resize((N, N), Image.LANCZOS)) / 255.; al = np.asarray(Image.fromarray((np.tile(l, (3, 3)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)))[N:2 * N, N:2 * N] / 255.; c = mix(pieno('0d1319'), hx('16222c'), quadri(rumore(8, 3, 2), 16) > .1); c = mix(c, hx('0e6f86'), al * .8); c = mix(c, hx('4df3ff'), l); return c, np.clip(l + al * .45, 0, 1)

@disegno
def oro():
    g = rumore(5, 3, 4) * .5 + rumore(60, 5, 1, .5, 3) * .35; d1, d2, _ = celle(10, 4, reg=.2); s = 1 - ss(0, .05, d2 - d1); c = mix(pieno('d59a2c'), hx('ffd873'), ss(-.4, .6, g)); return mix(c, hx('8a5a12'), s * .55), None

@disegno
def carbonio():    # tela saia 2/2
    n = 32; i, j = (X * n).astype(int), (Y * n).astype(int); su = ((i + j) % 4) < 2; u = np.where(su, X * n % 1, Y * n % 1); w = np.where(su, Y * n * 6 % 1, X * n * 6 % 1); l = np.sin(u * np.pi) ** .7; f = .82 + .18 * np.sin(w * 2 * np.pi); a = np.where(su, .165, .085); return np.dstack([a * (.45 + .75 * l) * f] * 3) * np.array([1, 1.02, 1.07]), None

@disegno
def noce():
    r = rumore(2, 5, 3, .5, 6); v = (X + .06 * rumore(1, 3, 3, .5, 4) + .02 * rumore(2, 9, 2, .5, 12)) * 9; an = np.abs(v % 1 - .5) * 2; an = ss(.1, .95, an); f = rumore(4, 13, 2, .5, 90); c = mix(mix(pieno('4a2814'), hx('8a5229'), an), hx('b07a42'), ss(.0, .7, r) * .5); return c * (1 + .22 * f[..., None]) * (1 - .35 * (rumore(8, 17, 1, .5, 110) > .42))[..., None], None

@disegno
def damasco():
    p = X + .10 * rumore(3, 3, 3) + .05 * rumore(6, 5, 2); q = Y + .12 * rumore(3, 7, 3); v = np.sin((p * 3 + q * 7) * 2 * np.pi + 5 * rumore(3, 11, 3)) * .5 + .5; w = np.sin(v * 26 + rumore(4, 12, 2) * 3) * .5 + .5; return grana(mix(pieno('3c4147'), hx('c9ced3'), ss(.25, .8, w)), .03), None

@disegno
def corsa():       # strisce da gara
    v = (X + Y) % 1; c = pieno('b5121b'); c = mix(c, hx('f4f1ea'), ss(.40, .405, v) * (1 - ss(.56, .565, v))); c = mix(c, hx('14151a'), ss(.60, .605, v) * (1 - ss(.66, .665, v))); c = mix(c, hx('14151a'), ss(.90, .905, v)); return grana(c, .015), None

@disegno
def ghiaccio():
    d1, d2, w = celle(5, 14, X + .02 * rumore(4, 1, 2), Y + .02 * rumore(4, 2, 2)); k = d2 - d1; e1, e2, _ = celle(13, 24); g = R(2).random(25)[w]; c = mix(mix(pieno('5fb0d6'), hx('cdeefb'), g), hx('2b7db0'), ss(-.1, .6, rumore(4, 8, 3)) * .6); r = (1 - ss(0, .05, k)) + (1 - ss(0, .035, e2 - e1)) * .45; return grana(mix(c, hx('ffffff'), np.clip(r, 0, 1) * .85), .02), None

@disegno
def fulmine():
    q = np.zeros((N, N))
    for s in (3, 8): v = np.abs(rumore(2, s, 5, .5)); q = np.maximum(q, 1 - ss(0, .035, v)); q = np.maximum(q, (1 - ss(0, .22, v)) * .30)
    c = mix(pieno('150d2b'), hx('33205f'), ss(-.3, .5, rumore(3, 21, 3))); c = mix(c, hx('8f5cff'), ss(.05, .4, q)); return mix(c, hx('efe6ff'), ss(.6, 1, q)), q

if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n in sys.argv[2:] or D: c, e = D[n](); esci(d, n, c, e); print(n, os.path.getsize(f'{d}/{n}.webp'))
