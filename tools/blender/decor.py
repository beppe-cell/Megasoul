"""Spessore e dettagli delle facciate: gronde, pluviali, cornici, balconi, tende, insegne, telai, vetri rotti, crepe.

Tutto senza collisione, tranne i balconi (solaio e ringhiera). I numeri a caso vengono da un generatore a parte:
aggiungere o togliere un dettaglio non sposta stanze, arredi e bottino.
Coordinate di facciata (vedi lato): x lungo il muro, y negativa verso fuori, z in alto.
"""
import math
import numpy as np
from build import *
from insegne import CELLE, CELLE2, LATO

rng = np.random.default_rng(77)
T = 0.25
CAL = (.95, .92, .86)          # pietra calcarea di cornici e davanzali
FERRO = (.15, .16, .17)
RAME = (.50, .36, .26)
ZINCO = (.62, .64, .64)
K = dict(solid=False)


def lato(b, s, W, D, off=0.0):
    """Entra nel sistema della facciata s (s e n w); off come nelle liste di aperture di houses.house."""
    p = {'s': (0, 0, 0), 'e': (W, 0, 90), 'n': (W, D, 180), 'w': (0, D, -90)}[s]
    b.push(p[0], p[1], 0, rz=p[2]); b.push(off, 0, 0)


def fuori(b): b.pop(); b.pop()


def spazi(ops, L, m, lo=.35):
    """Tratti liberi di una parete lunga L, a distanza m dalle aperture."""
    r, s = [], lo
    for a, c in sorted((o[0] - m, o[1] + m) for o in ops):
        if a > s: r.append((s, a))
        s = max(s, c)
    if L - lo > s: r.append((s, L - lo))
    return r


def tubo(b, pts, r, lay='metal', tint=ZINCO, n=6, dens=.5):
    """Tubo a sezione regolare lungo una spezzata."""
    pts = [np.array(p, float) for p in pts]
    for p, q in zip(pts, pts[1:]):
        d = q - p; L = np.linalg.norm(d); d /= L
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
        c = [(u * math.cos(a) + v * math.sin(a)) * r for a in np.arange(n) * 2 * math.pi / n]
        e = d * r * .4
        for i in range(n): b.quad(p - e + c[i], p - e + c[(i + 1) % n], q + e + c[(i + 1) % n], q + e + c[i], lay, tint, dens=dens, **K)


def fascia(b, W, D, z0, z1, e, lay='concrete', tint=CAL):
    """Marcapiano tutto intorno all'edificio."""
    k = dict(dens=.7, solid=False)
    b.box(-e, W + e, -e, 0, z0, z1, lay, tint, skip='n', **k); b.box(-e, W + e, D, D + e, z0, z1, lay, tint, skip='s', **k)
    b.box(W, W + e, 0, D, z0, z1, lay, tint, skip='nsw', **k); b.box(-e, 0, 0, D, z0, z1, lay, tint, skip='nse', **k)


def cantonali(b, W, D, z0, z1, lay='concrete', tint=CAL):
    """Conci alternati sugli spigoli."""
    e, n = .035, max(2, round((z1 - z0) / .42)); h = (z1 - z0) / n
    for i in range(n):
        a, c = (.52, .30) if i % 2 else (.30, .52)
        z, t = z0 + i * h + .012, z0 + (i + 1) * h - .012; q = tuple(v * f for v, f in zip(tint, [.92 + .10 * rng.random()] * 3))
        for x0, x1, y0, y1, sk in ((-e, a, -e, c, 'n'), (W - a, W + e, -e, c, 'n'), (-e, a, D - c, D + e, 's'), (W - a, W + e, D - c, D + e, 's')):
            # due lastre a L: solo le facce fuori dal muro
            sud, ovest = y0 < 0, x0 < 0
            b.box(x0, x1, -e if sud else D, 0 if sud else D + e, z, t, lay, q, skip='n' if sud else 's', dens=.5, **K)
            b.box(-e if ovest else W, 0 if ovest else W + e, 0 if sud else D - c, c if sud else D, z, t, lay, q, skip=('e' if ovest else 'w') + ('s' if sud else 'n'), dens=.5, **K)


def gronda(b, x0, x1, y, z, tint=RAME):
    """Canale di gronda lungo x: y = bordo del tetto, z = quota del labbro. Sporge verso -y."""
    p = [(0, 0), (0, -.055), (-.035, -.095), (-.10, -.095), (-.135, -.055), (-.135, 0)]
    for (a, c), (d, e) in zip(p, p[1:]): b.quad((x0, y + d, z + e), (x1, y + d, z + e), (x1, y + a, z + c), (x0, y + a, z + c), 'metal', tint, dens=.5, **K)
    b.quad((x0, y - .13, z - .022), (x1, y - .13, z - .022), (x1, y - .004, z - .022), (x0, y - .004, z - .022), 'metal', tuple(v * .45 for v in tint), dens=.4, **K)
    b.panel((x1, y, z), (0, 1, 0), (0, 0, 1), [[(v[0], v[1]) for v in p]], 'metal', tint, dens=.5, **K)
    b.panel((x0, y, z), (0, -1, 0), (0, 0, 1), [[(-v[0], v[1]) for v in reversed(p)]], 'metal', tint, dens=.5, **K)


def pluviale(b, x, yg, zg, zb, sg=1, tint=RAME, yw=-.10):
    """Discendente dalla gronda (yg, zg) al muro e giu' fino a zb, con gomito a terra."""
    tubo(b, [(x, yg - .068, zg - .09), (x, yg - .068, zg - .20), (x, yw, zg - .20 - (abs(yg) + .06) * .75), (x, yw, zb + .22), (x, yw - .12, zb + .07)], .045, tint=tint)
    z = zg - 1.3
    while z > zb + .6:
        b.box(x - .062, x + .062, yw - .06, 0, z, z + .035, 'metal', tuple(v * .8 for v in tint), skip='n', dens=.4, **K); z -= 1.9


def travetti(b, W, z, k, over, th, D):
    """Teste dei travetti sotto lo sporto delle due falde."""
    n = max(4, round((W + over) / .62)); c = (.50, .37, .26)
    for i in range(n + 1):
        x = -over + .12 + (W + 2 * over - .24 - .09) * i / n
        for s in (0, 1):
            y = lambda q: q if s == 0 else D - q
            a, d = (y(.02), z - .012), (y(-over + .05), z - (over - .05) * k - .012); h = .11
            pr = [(a[0], a[1]), (d[0], d[1]), (d[0], d[1] - h), (a[0], a[1] - h)]
            if s: pr = pr[::-1]
            b.extrude(pr, x, x + .09, 'planks', c, dens=.4, **K)


def telaio(b, s0, s1, h0, h1, tint, vetri=True):
    """Telaio fisso a meta' spessore e schegge di vetro rimaste agli angoli."""
    f, y0, y1 = .045, .09, .135; k = dict(dens=.5, solid=False)
    b.box(s0, s0 + f, y0, y1, h0, h1, 'wood', tint, skip='wtb', **k); b.box(s1 - f, s1, y0, y1, h0, h1, 'wood', tint, skip='etb', **k)
    b.box(s0 + f, s1 - f, y0, y1, h1 - f, h1, 'wood', tint, skip='tew', **k); b.box(s0 + f, s1 - f, y0, y1, h0, h0 + f, 'wood', tint, skip='bew', **k)
    if not vetri or rng.random() < .15: return
    a, c, d, e, y = s0 + f, s1 - f, h0 + f, h1 - f, (y0 + y1) / 2; w, h = c - a, e - d
    for x, z, u, v in ((a, d, 1, 1), (c, d, -1, 1), (c, e, -1, -1), (a, e, 1, -1)):
        if rng.random() < .22: continue
        p, q = rng.uniform(.14, .46) * w, rng.uniform(.14, .52) * h
        P = [(x, z), (x + u * p, z), (x + u * p * rng.uniform(.30, .62), z + v * q * rng.uniform(.25, .5)), (x, z + v * q)]
        b.vetri.append([b.at((X, y, Z)) for X, Z in P])
    for _ in range(int(rng.integers(0, 3))):      # denti lungo i lati
        x = a + w * rng.uniform(.3, .7); q = rng.uniform(.05, .14)
        z, v = (d, 1) if rng.random() < .6 else (e, -1); b.vetri.append([b.at(p) for p in ((x, y, z), (x + rng.uniform(.05, .18), y, z), (x + rng.uniform(0, .1), y, z + v * q))])


def cappello(b, s0, s1, h1, tint=CAL):
    """Cimasa di pietra sopra la finestra."""
    z = h1 + .09
    b.box(s0 - .14, s1 + .14, -.09, 0, z, z + .07, 'concrete', tint, skip='n', dens=.6, **K); b.box(s0 - .19, s1 + .19, -.14, 0, z + .07, z + .12, 'concrete', tint, skip='n', dens=.6, **K)
    for x in (s0 - .11, s1 + .03): b.box(x, x + .08, -.07, 0, z - .13, z, 'concrete', tint, skip='nt', dens=.5, **K)


def fioriera(b, s0, s1, h0):
    c = [(.66, .36, .24), (.60, .33, .22), (.74, .70, .62)][int(rng.integers(3))]
    b.box(s0 + .06, s1 - .06, -.36, -.13, h0 - .23, h0 - .03, 'concrete', c, skip='t', dens=.7, **K); b.box(s0 + .08, s1 - .08, -.34, -.15, h0 - .08, h0 - .05, 'dirt', (.6, .55, .5), skip='bnsew', dens=.6, **K)
    for x in (s0 + .18, s1 - .22): b.box(x, x + .03, -.36, 0, h0 - .26, h0 - .23, 'metal', FERRO, skip='', dens=.4, **K)
    n = max(2, round((s1 - s0 - .2) / .34))
    for i in range(n): b.verde.append((*b.at((s0 + .22 + (s1 - s0 - .44) * i / max(1, n - 1), -.245, h0 - .06)), rng.uniform(.20, .27), rng.uniform(0, 6.28)))


def balcone(b, s0, s1, tint=CAL):
    """Balcone praticabile davanti a una portafinestra: solaio, mensole, ringhiera."""
    a, c, d = s0 - .55, s1 + .55, 1.05
    b.box(a, c, -d, 0, -.16, -.02, 'concrete', tint, skip='n', top='tile', solid=True); b.box(a - .04, c + .04, -d - .04, 0, -.07, -.03, 'concrete', tint, skip='n', dens=.6, **K)
    b.box(s0, s1, -.02, T, -.10, 0.0, 'stone', CAL, skip='bn', solid=True)
    for x in (a + .18, (a + c) / 2 - .07, c - .32): b.extrude([(0, -.50), (0, -.16), (-.78, -.16), (-.78, -.24), (-.42, -.30), (-.16, -.40)], x, x + .14, 'concrete', tint, dens=.6, **K)
    k = dict(dens=.35, solid=False); h, z = .92, -.02
    for p, q in (((a + .05, 0), (a + .05, -d + .05)), ((a + .05, -d + .05), (c - .05, -d + .05)), ((c - .05, -d + .05), (c - .05, 0))):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        with b.push(p[0], p[1], z, rz=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
            b.box(0, L, -.025, .025, h - .035, h, 'metal', FERRO, skip='ew', **k); b.box(0, L, -.015, .015, .07, .095, 'metal', FERRO, skip='ew', **k)
            n = max(2, round(L / .15))
            for i in range(n + 1): b.box(L * i / n - .009, L * i / n + .009, -.009, .009, 0, h - .03, 'metal', FERRO, skip='tb', **k)
            b.quad((0, 0, 0), (L, 0, 0), (L, 0, h), (0, 0, h), 'metal', visible=False, solid=True)
    m = (s0 + s1) / 2
    b.node(m, -.55, -.02, 'door'); b.node(m, T / 2, 0, 'door')


def persiane(b, s0, s1, h0, h1, tint, n=5):
    k = (s1 - s0) / 2
    for x in (s0 - k - .10, s1 + .10):
        b.box(x, x + k, -.085, -.045, h0 - .02, h1 + .02, 'wood', tint, skip='', dens=.7, **K)
        for i in range(n):
            q = h0 + .1 + i * (h1 - h0 - .15) / n; b.box(x + .06, x + k - .06, -.10, -.085, q, q + .13 * 5 / n * (h1 - h0) / 1.3, 'wood', tuple(v * .82 for v in tint), skip='bn', dens=.4, **K)


def tenda(b, s0, s1, z, tint):
    """Tenda da sole a strisce sopra la vetrina."""
    n = max(4, round((s1 - s0) / .42)); w = (s1 - s0) / n; out, dz = 1.15, .52
    for i in range(n):
        c = tint if i % 2 == 0 else (.95, .93, .87); x0, x1 = s0 + i * w, s0 + (i + 1) * w
        b.quad((x0, -out, z - dz), (x1, -out, z - dz), (x1, -.02, z), (x0, -.02, z), 'fabric', c, **K); b.quad((x1, -out, z - dz - .02), (x0, -out, z - dz - .02), (x0, -.02, z - .02), (x1, -.02, z - .02), 'fabric', c, **K)
        v = [(0, 0), (0, -.17), (w * .25, -.225), (w * .5, -.24), (w * .75, -.225), (w, -.17), (w, 0)]
        b.panel((x0, -out, z - dz), (1, 0, 0), (0, 0, 1), [v], 'fabric', c, **K); b.panel((x1, -out + .01, z - dz), (-1, 0, 0), (0, 0, 1), [[(w - q[0], q[1]) for q in reversed(v)]], 'fabric', c, **K)
    for x in (s0 + .04, s1 - .04): tubo(b, [(x, -.02, z - .62), (x, -out + .04, z - dz - .03)], .014, tint=FERRO, n=4, dens=.3)


def foglio(b, n, x, z, y=-.012, sc=1.0, sp=0.0, tint=W, storto=0.0):
    """Insegna o manifesto dalla cella n dell'atlante, angolo in basso a sinistra in (x, z). sp = spessore del pannello."""
    S_ = 'signs' if n in CELLE else 'signs2'; cx, cy, w, h = (CELLE if n in CELLE else CELLE2)[n]; li = LAYERS[S_]; e = .006
    LAYERS[S_] = (li[0], li[1] * sc)
    ang = math.radians(storto); u, v = (math.cos(ang), 0, math.sin(ang)), (-math.sin(ang), 0, math.cos(ang))
    b.panel((x, y - sp, z), u, v, [[(e, e), (w * sc - e, e), (w * sc - e, h * sc - e), (e, h * sc - e)]], S_, tint, off=(cx * sc, cy * sc), dens=1.0, **K)
    LAYERS[S_] = li
    if sp: b.box(x - .03, x + w * sc + .03, y - sp + .004, 0, z - .03, z + h * sc + .03, 'metal', FERRO, skip='n', dens=.5, **K)


def macchia(b, x, z, r, tint):
    """Intonaco caduto: chiazza di mattoni con il bordo della crosta."""
    n = int(rng.integers(9, 14)); a = np.sort((np.arange(n) + rng.uniform(-.32, .32, n)) / n * 2 * math.pi); q = r * rng.uniform(.62, 1.12, n); sx = rng.uniform(1.0, 1.7)
    p = lambda f, g: [(math.cos(t) * k * f * sx + g, max(-z + .015, math.sin(t) * k * f)) for t, k in zip(a, q)]
    b.panel((x, -.007, z), (1, 0, 0), (0, 0, 1), [p(1.0, 0)], 'concrete', tuple(min(1.15, v * 1.12) for v in tint), dens=.8, **K)
    b.panel((x, -.013, z), (1, 0, 0), (0, 0, 1), [p(.90, .012)], 'brick', (.95, .92, .90), dens=.8, off=(rng.uniform(0, 2), rng.uniform(0, 2)), **K)


def crepa(b, x, z, L, ang):
    """Crepa a zigzag che si assottiglia."""
    n = max(4, int(L / .16)); w = .016; p = np.array([x, z], float); a = math.radians(ang); S, D_ = [], []
    for i in range(n + 1):
        t = i / n; k = w * (1 - t) ** .7 + .001; d = np.array([math.cos(a), math.sin(a)]); m = np.array([-d[1], d[0]]); S.append(p + m * k); D_.append(p - m * k)
        p = p + d * L / n; a = math.radians(ang + rng.uniform(-48, 48))
    b.panel((0, -.008, 0), (1, 0, 0), (0, 0, 1), [[tuple(D_[i]), tuple(D_[i + 1]), tuple(S[i + 1]), tuple(S[i])] for i in range(n)], 'dirt', (.34, .32, .30), dens=.6, **K)


def clima(b, x, z):
    """Unita' esterna del condizionatore su staffe, con il tubo nel muro."""
    c = (.86, .86, .82)
    b.box(x, x + .80, -.40, -.10, z, z + .56, 'metal', c, skip='', dens=.8, **K); b.box(x + .06, x + .54, -.412, -.40, z + .05, z + .51, 'metal', (.20, .21, .22), skip='n', dens=.7, **K)
    for i in range(6): b.box(x + .06, x + .54, -.424, -.412, z + .08 + i * .073, z + .10 + i * .073, 'metal', c, skip='n', dens=.4, **K)
    for q in (x + .10, x + .66): b.box(q, q + .04, -.38, 0, z - .05, z, 'metal', ZINCO, skip='n', dens=.4, **K); b.box(q, q + .04, -.04, 0, z - .34, z - .05, 'metal', ZINCO, skip='n', dens=.4, **K)
    tubo(b, [(x + .74, -.14, z + .15), (x + .90, -.05, z + .15), (x + .90, -.05, z + .75), (x + .90, .02, z + .78)], .025, 'paint', (.90, .89, .84), n=5, dens=.4)


def lanterna(b, x, z):
    b.box(x - .06, x + .06, -.02, 0, z - .10, z + .12, 'metal', FERRO, skip='n', dens=.4, **K); tubo(b, [(x, -.01, z + .05), (x, -.24, z + .12), (x, -.24, z + .05)], .012, tint=FERRO, n=4, dens=.3)
    b.box(x - .075, x + .075, -.315, -.165, z - .20, z + .02, 'paint', (1.0, .93, .74), skip='', dens=.5, **K); b.cyl(x, -.24, z + .02, z + .10, .13, 'metal', FERRO, n=6, r1=.02, cap=False, bottom=True, dens=.4, **K); b.box(x - .09, x + .09, -.33, -.15, z - .225, z - .20, 'metal', FERRO, skip='', dens=.4, **K)


def quadro(b, x, z, su):
    """Contatore con la canalina che sale."""
    b.box(x, x + .34, -.13, 0, z, z + .48, 'metal', (.66, .67, .64), skip='n', dens=.7, **K); b.box(x + .03, x + .31, -.142, -.13, z + .04, z + .44, 'metal', (.74, .75, .72), skip='n', dens=.6, **K)
    tubo(b, [(x + .17, -.035, z + .46), (x + .17, -.035, su)], .018, 'paint', (.52, .52, .50), n=5, dens=.4)


def antenna(b, x, y, z):
    tubo(b, [(x, y, z), (x, y, z + 1.9)], .018, tint=ZINCO, n=5, dens=.3)
    for i in range(6): w = .46 - i * .05; tubo(b, [(x - w, y - .45 + i * .16, z + 1.7), (x + w, y - .45 + i * .16, z + 1.7)], .008, tint=ZINCO, n=3, dens=.3)
    tubo(b, [(x, y - .5, z + 1.7), (x, y + .45, z + 1.7)], .012, tint=ZINCO, n=4, dens=.3)


def parabola(b, x, z):
    """Antenna satellitare a muro."""
    with b.push(x, -.34, z, rx=62, rz=18): b.cyl(0, 0, 0, .07, .30, 'metal', (.88, .88, .86), n=12, r1=.36, cap=True, bottom=True, dens=.6, **K)
    tubo(b, [(x, -.01, z - .15), (x, -.28, z - .02)], .018, tint=ZINCO, n=4, dens=.3); tubo(b, [(x, -.36, z - .28), (x + .08, -.74, z + .02)], .010, tint=ZINCO, n=4, dens=.3)


def panni(b, p, q, n=6):
    """Filo da bucato fra due muri con i panni stesi, coordinate locali correnti."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; f = lambda t: p + (q - p) * t - np.array((0, 0, .10)) * 4 * t * (1 - t)
    tubo(b, [f(t) for t in np.linspace(0, 1, 7)], .007, tint=(.80, .80, .78), n=3, dens=.3); C = [(.92, .91, .87), (.62, .24, .20), (.30, .42, .56), (.86, .76, .50), (.90, .90, .92), (.40, .50, .40)]
    s = .35
    while s < L - .6:
        w, h = rng.uniform(.35, .75), rng.uniform(.45, .85); a, c = f(s / L), f((s + w) / L); g = np.array((0, 0, h)); m = np.cross(d, (0, 0, 1)) * rng.uniform(-.06, .06); col = C[int(rng.integers(6))]
        b.quad(a - g + m, c - g + m, c, a, 'fabric', col, **K); b.quad(c - g + m, a - g + m, a, c, 'fabric', tuple(v * .92 for v in col), **K); s += w + rng.uniform(.06, .25)


def cavo(b, p, q, freccia, r=.014, n=9):
    """Cavo sospeso fra due pali, in coordinate di mappa: nastro a croce, sottile."""
    p, q = np.array(p, float), np.array(q, float); P = [p + (q - p) * t - np.array((0, 0, freccia)) * 4 * t * (1 - t) for t in np.linspace(0, 1, n)]
    tubo(b, P, r, 'metal', (.10, .10, .11), n=3, dens=.12)


def travi(b, x0, x1, y0, y1, z, evita=(), c=(.40, .28, .19)):
    """Travi a vista sotto il solaio."""
    n = max(2, round((x1 - x0) / 1.15))
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n
        if any(abs(x - e) < .28 for e in evita): continue
        b.box(x - .07, x + .07, y0, y1, z - .17, z, 'planks', c, skip='tns', dens=.6, turn=False, **K)


def facciata(b, s, W, D, off, L, ops, f, floors, H, lay, tint, shut, tr, cap, negozio, prog):
    """Dettagli di una parete a un piano."""
    lato(b, s, W, D, off); z = f * H
    with b.push(0, 0, z):
        fin = [o for o in ops if o[2] > .3]
        for o in fin:
            telaio(b, *o, tr, True)
            if cap and not negozio and lay != 'brick': cappello(b, o[0], o[1], o[3])
            if o[1] - o[0] < 1.4 and prog.random() < (.34 if s == 's' else .12): fioriera(b, o[0], o[1], o[2])
        if f == 0 and lay in ('plaster', 'brick'):      # zoccolo di pietra, interrotto dalle porte
            ov = .03 if off == 0 else -.0
            for a, c in spazi([o for o in ops if o[2] < .1], L, .09, 0.0): b.box(a - (ov if a == 0 else 0), c + (ov if c == L else 0), -.03, 0, -.05, .40, 'stone', (.90, .87, .80), skip='nb', dens=.8, **K)
        m = .82 if shut else .24
        lib = [g for g in spazi(ops, L, m) if g[1] - g[0] > .5]
        if lay == 'plaster':
            for g in lib:
                if prog.random() < (.50 if f == 0 else .20):
                    r = prog.uniform(.22, .52); r = min(r, (g[1] - g[0]) * .26); macchia(b, prog.uniform(g[0] + r * 1.7, max(g[0] + r * 1.7 + .01, g[1] - r * 1.7)), prog.uniform(.05, .9) if f == 0 else prog.uniform(.5, 2.2), r, tint)
            for o in fin:
                if prog.random() < .30: crepa(b, o[int(prog.integers(2))], o[2] - .10, prog.uniform(.5, .85), -90 + prog.uniform(-38, 38))
        if f == 0 and lay != 'stone' and not negozio:
            big = [g for g in lib if g[1] - g[0] > 1.0]
            if big and prog.random() < .55:
                g = big[int(prog.integers(len(big)))]; x = g[0] + .06 + prog.uniform(0, max(0, g[1] - g[0] - 1.0)); N = ['sagra', 'circo', 'evacua', 'concerto', 'vendesi']; prog.shuffle(N)
                for n in N[:int(prog.integers(1, 4))]:
                    if x + .8 > g[1]: break
                    foglio(b, n, x, 1.05 + prog.uniform(-.05, .08), storto=prog.uniform(-1.6, 1.6), y=-.018); x += .84
    fuori(b)


def casa(b, W, D, H, floors, tint, lay, roof, shut, S, E, N, O, negozio, balc, seme):
    """Tutto quello che sta attorno a houses.house. S E N O = aperture per piano; balc = (piano, s0, s1) o None."""
    prog = np.random.default_rng(seme); Z = floors * H; tr = [(.88, .86, .80), (.42, .30, .21), (.80, .80, .78)][int(prog.integers(3))] if lay != 'stone' else (.42, .30, .21)
    cap = prog.random() < .6; col = [RAME, ZINCO, (.36, .38, .37)][int(prog.integers(3))]
    for f in range(floors):
        for s, off, L, ops in (('s', 0, W, S[f]), ('e', T, D - 2 * T, E[f]), ('n', 0, W, N[f]), ('w', T, D - 2 * T, O[f])):
            facciata(b, s, W, D, off, L, ops, f, floors, H, lay, tint, bool(shut), tr, cap, negozio and f == 0 and s == 's', prog)
        if f and lay != 'stone': fascia(b, W, D, f * H - .13, f * H + .03, .045)
    if lay == 'plaster' and prog.random() < .55 or lay == 'brick': cantonali(b, W, D, .04, Z - (.30 if roof == 'gable' else .16))
    if roof == 'gable':
        rise, over, th = D * .24, .40, .16; k = rise / (D / 2); zl = Z - over * k
        if lay != 'stone': fascia(b, W, D, Z - .30, Z - .20, .05); fascia(b, W, D, Z - .20, Z - .06, .10)
        travetti(b, W, Z, k, over, th, D)
        for s in 'sn':
            lato(b, s, W, D); gronda(b, -over - .02, W + over + .02, -over - .004, zl + th - .015, col)
            x = .16 if s == 's' else W - .16; pluviale(b, x, -over - .004, zl + th - .015, 0.0, tint=col, yw=-.15); fuori(b)
        antenna(b, W * .72 + .35, D * .28 + .30, Z + D * .10 + 1.8)
    else:
        fascia(b, W, D, Z - .16, Z - .06, .06); fascia(b, W, D, Z - .06, Z + .07, .14)
        for s in 'sn':
            lato(b, s, W, D); x = .18 if s == 's' else W - .18
            b.box(x - .13, x + .13, -.30, -.14, Z - .02, Z + .20, 'metal', col, skip='', dens=.5, **K); pluviale(b, x, -.16, Z + .02, 0.0, tint=col, yw=-.15); fuori(b)
    if balc:
        f, s0, s1 = balc
        with b.push(0, 0, f * H):
            balcone(b, s0, s1)
            if shut: persiane(b, s0, s1, .06, 2.25, shut, 8)
            if cap and lay != 'brick': cappello(b, s0, s1, 2.25)
    # impianti sui lati, dove c'e' posto
    for s, off, L, ops in (('e', T, D - 2 * T, E), ('w', T, D - 2 * T, O), ('n', 0, W, N)):
        lato(b, s, W, D, off)
        for f in range(floors):
            g = [a for a in spazi(ops[f], L, .82 if shut else .20, .5) if a[1] - a[0] > 1.0]
            if not g: continue
            a = g[int(prog.integers(len(g)))]; r = prog.random()
            if f > 0 and r < .45: clima(b, a[0] + .02, f * H + .75)
            elif f > 0 and r < .62: parabola(b, (a[0] + a[1]) / 2, f * H + 1.7)
            elif f == 0 and r < .40: quadro(b, a[0] + .2, .75, Z - .35)
        fuori(b)
    d = S[0][[i for i, o in enumerate(S[0]) if o[2] < .1][0]]
    lanterna(b, d[1] + (.42 if not negozio else .20), 2.28 if not negozio else 2.62)


def bottega(b, W, nome, tint, z=2.62):
    """Insegna sopra la porta e tende sulle due vetrine."""
    for s0, s1 in ((.82, 3.18), (W - 3.78, W - 1.02)): tenda(b, s0, s1, z + .24, tint)
    a, c = 4.95, W - 4.1; k = min(1.2, (c - a) / 2.0); foglio(b, nome, (a + c) / 2 - k, 1.80, y=-.02, sc=k, sp=.05)


def portoncino(b, x, w=1.25, h=2.2, out=1.0, tint=(.40, .42, .44)):
    """Pensilina di lamiera sopra una porta di servizio."""
    z = h + .34
    b.box(x - .25, x + w + .25, -out, 0, z, z + .06, 'corrug', tint, skip='n', dens=.7, **K)
    for q in (x - .18, x + w + .18): tubo(b, [(q, -out + .08, z), (q, 0, z - .42)], .018, tint=FERRO, n=4, dens=.3)


def faro(b, x, z):
    """Lampada a collo d'oca."""
    tubo(b, [(x, 0, z), (x, -.22, z + .18), (x, -.55, z + .16), (x, -.62, z + .04)], .02, tint=FERRO, n=5, dens=.3)
    b.cyl(x, -.62, z - .12, z + .06, .19, 'metal', (.24, .30, .28), n=10, r1=.05, bottom=False, dens=.5, **K); b.cyl(x, -.62, z - .11, z - .09, .15, 'paint', (1, .95, .8), n=10, bottom=True, dens=.4, **K)


def capannone(b, W, D, h, rise, tint, nome):
    """Capannone industriale: gronde, discendenti, sfiati sul colmo, costole, insegna, tubi."""
    prog = np.random.default_rng(int(rng.integers(1 << 30))); over, th = .35, .10; k = rise / (D / 2); zl = h - over * k; sc = tuple(v * .72 for v in tint)
    for s in 'sn':
        lato(b, s, W, D); gronda(b, -over, W + over, -over - .004, zl + th - .01, ZINCO)
        for x in (.30, W - .30): pluviale(b, x, -over - .004, zl + th - .01, 0.0, tint=ZINCO, yw=-.13)
        faro(b, W / 2 - 3.0, 4.75); faro(b, W / 2 + 3.0, 4.75); fuori(b)
    lato(b, 's', W, D); foglio(b, nome, W / 2 - 3.1, 4.72, y=-.17, sc=3.1 * .84); portoncino(b, 3.0); foglio(b, 'pericolo', 4.75, 1.5, sp=.012); quadro(b, W - 2.3, .9, 3.2); fuori(b)
    lato(b, 'n', W, D); portoncino(b, 4.0); foglio(b, 'divieto', 5.8, 1.5, sp=.012); fuori(b)
    for s, L in (('e', D), ('w', D)):      # costole verticali e zoccolatura
        lato(b, s, W, D)
        for x in (.10, 4.75 if s == 'e' else L - 2.0, L - .30): b.box(x, x + .20, -.045, .0, 1.1, h, 'metal', sc, skip='nb', dens=.5, **K)
        b.box(0, L, -.075, 0, 1.06, 1.14, 'metal', sc, skip='nb', dens=.5, **K)
        if s == 'e': tubo(b, [(L * .62, -.16, .3), (L * .62, -.16, 3.1), (L * .84, -.16, 3.1), (L * .84, -.16, h + .9)], .09, tint=(.62, .60, .56), n=8); tubo(b, [(L * .70, -.12, .3), (L * .70, -.12, 2.6), (L * .70, .1, 2.6)], .05, tint=(.70, .32, .20), n=6)
        fuori(b)
    for x0, x1, y, r in ((0, W / 2 - 2.5, 0, 0), (W / 2 + 2.5, W, 0, 0)):
        for rz in (0, 180):
            with b.push(0 if rz == 0 else W, 0 if rz == 0 else D, 0, rz=rz): b.box(x0 + (1.3 + 3.0 if x0 == 0 else 0), x1, -.075, 0, 1.06, 1.14, 'metal', sc, skip='nb', dens=.5, **K)
    for i in range(3):
        x = W * (i + 1) / 4
        with b.push(x, D / 2, h + rise + .16): b.cyl(0, 0, -.2, .45, .30, 'metal', ZINCO, n=10, cap=False, dens=.5, **K); b.cyl(0, 0, .45, .62, .46, 'metal', ZINCO, n=10, r1=.10, bottom=True, dens=.5, **K)


def fienile(b, W, D, h, rise):
    over, th = .5, .10; k = rise / (D / 2); zl = h - over * k
    for s in 'sn':
        lato(b, s, W, D); gronda(b, -over, W + over, -over - .004, zl + th - .01, ZINCO); pluviale(b, .22 if s == 's' else W - .22, -over - .004, zl + th - .01, 0.0, tint=ZINCO, yw=-.12)
        for x in (0, W - .16): b.box(x, x + .16, -.03, 0, 0, h, 'wood', (.92, .90, .85), skip='nb', dens=.5, **K)
        a, c = W / 2 - 1.99, W / 2 + 1.99      # battenti scorrevoli aperti, appesi alla guida
        b.box(a - 1.95, c + 1.95, -.11, -.05, 3.62, 3.70, 'metal', FERRO, skip='', dens=.4, **K)
        for x in (a - 1.55, c - .0):
            if x < 1.0 and W < 14: continue
            b.box(x + .02, x + 1.53, -.10, -.05, .06, 3.58, 'planks', (.70, .30, .22), skip='', dens=.8, **K)
        fuori(b)


def baracca(b, W, D, h, rise, tint, n):
    over, th = .4, .08; k = rise / (D / 2); zl = h - over * k
    for s in 'sn':
        lato(b, s, W, D); gronda(b, -over, W + over, -over - .004, zl + th - .01, ZINCO); pluviale(b, .15 if s == 's' else W - .15, -over - .004, zl + th - .01, 0.0, tint=ZINCO, yw=-.12)
        portoncino(b, 1.6 if s == 's' else 1.4, out=.8, tint=tuple(v * .8 for v in tint)); fuori(b)
    lato(b, 's', W, D); foglio(b, n, .62, 1.35, sp=.012); lanterna(b, 3.12, 2.2); fuori(b)
    lato(b, 'e', W, D); clima(b, .7, .9); quadro(b, D - 1.0, .8, h - .3); fuori(b)
    with b.push(W * .7, D * .32, h): b.cyl(0, 0, .0, rise + .9, .10, 'metal', (.30, .30, .30), n=8, dens=.5, **K); b.cyl(0, 0, rise + .98, rise + 1.12, .19, 'metal', (.30, .30, .30), n=8, r1=.03, bottom=True, dens=.4, **K)


def locanda(b, W, D, g, H, n, rw):
    """Motel: condizionatori sul retro, discendenti, cornici, lampade sulle porte."""
    prog = np.random.default_rng(5); c = (.25, .45, .48)
    for f in range(2):
        lato(b, 'n', W, D)
        for i in range(n):
            if prog.random() < .75: clima(b, i * rw + 2.95, f * H + .35)
            telaio(b, i * rw + 1.5, i * rw + 2.7, f * H + 1.0, f * H + 2.0, (.88, .88, .84))
        fuori(b)
        for i in range(n): telaio(b, i * rw + 2.0, i * rw + 3.6, f * H + .9, f * H + 2.2, (.88, .88, .84)); lanterna(b, i * rw + 1.80, f * H + 2.12)
    fascia(b, W, D, H - .12, H + .02, .04, 'concrete', (.95, .90, .82))
    for s in 'ew': lato(b, s, W, D); pluviale(b, D - .3 if s == 'e' else .3, -.30, 2 * H + .10, 0.0, tint=c, yw=-.10); fuori(b)
    b.box(-.34, W + .34, -g - .24, -g - .20, 2 * H - .02, 2 * H + .27, 'paint', c, skip='n', dens=.6, **K)
    foglio(b, 'motel', W - 3.4 + .15, 2 * H + .36, y=-g - .26, sc=1.35)


def chiesa(b, W, D, h):
    """Facciata con portale, rosone, lesene, cornicione; lesene sui fianchi."""
    c, m = CAL, W / 2; k = dict(dens=.7, solid=False); rise = W * .36
    for x in (0, W - .55): b.box(x, x + .55, -.18, .05, 0, h - .35, 'stone', c, skip='nb', **k)
    b.box(-.12, W + .12, -.24, .05, h - .35, h - .12, 'concrete', c, skip='n', **k); b.box(-.20, W + .20, -.32, .05, h - .12, h + .02, 'concrete', c, skip='n', **k)
    for x in (m - 1.55, m + 1.19): b.box(x, x + .36, -.22, .05, 0, 3.2, 'concrete', c, skip='nb', **k); b.box(x - .06, x + .42, -.28, .05, 3.2, 3.38, 'concrete', c, skip='n', **k)
    n = 13      # arco a conci
    for i in range(n):
        a, d = math.pi * i / n + .012, math.pi * (i + 1) / n - .012; R, r = 1.62, 1.22; P = lambda t, q: (m + math.cos(t) * q, 3.38 + math.sin(t) * q); t = tuple(v * (.92 + .10 * (i % 2)) for v in c)
        q = [P(a, r), P(a, R), P(d, R), P(d, r)]; b.panel((0, -.24, 0), (1, 0, 0), (0, 0, 1), [q], 'concrete', t, **k)
        b.quad((q[1][0], .05, q[1][1]), (q[2][0], .05, q[2][1]), (q[2][0], -.24, q[2][1]), (q[1][0], -.24, q[1][1]), 'concrete', t, **k); b.quad((q[0][0], -.24, q[0][1]), (q[3][0], -.24, q[3][1]), (q[3][0], .05, q[3][1]), (q[0][0], .05, q[0][1]), 'concrete', t, **k)
    b.panel((m, -.09, 3.38), (1, 0, 0), (0, 0, 1), [[(math.cos(t) * 1.23, math.sin(t) * 1.23) for t in np.linspace(0, math.pi, 13)]], 'plaster', (.62, .56, .46), dens=.9, **K)
    z, n = h + 1.18, 16      # rosone
    for i in range(n):
        a, d = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for R, r, y in ((1.02, .80, -.14), (.80, .72, -.08)):
            q = [(m + math.cos(t) * v, z + math.sin(t) * v) for t, v in ((a, r), (a, R), (d, R), (d, r))]; b.panel((0, y, 0), (1, 0, 0), (0, 0, 1), [q], 'concrete', c, **k)
            b.quad((q[0][0], y, q[0][1]), (q[3][0], y, q[3][1]), (q[3][0], .05, q[3][1]), (q[0][0], .05, q[0][1]), 'concrete', c, **k)
            if R > 1: b.quad((q[1][0], .05, q[1][1]), (q[2][0], .05, q[2][1]), (q[2][0], y, q[2][1]), (q[1][0], y, q[1][1]), 'concrete', c, **k)
    b.panel((m, -.012, z), (1, 0, 0), (0, 0, 1), [[(math.cos(t) * .74, math.sin(t) * .74) for t in np.arange(16) / 16 * 2 * math.pi]], 'paint', (.10, .13, .20), dens=.8, **K)
    for i in range(8):
        with b.push(m, 0, z, ry=i * 45): b.box(.10, .74, -.07, .02, -.025, .025, 'concrete', c, skip='newb' if False else 'new', dens=.4, **K)
    b.cyl(m, .02, 0, .09, .13, 'concrete', c, n=10, axis='y', dens=.5, **K) if False else None
    with b.push(m, -.08, z, rx=90): b.cyl(0, 0, -.10, .0, .14, 'concrete', c, n=10, cap=True, bottom=True, dens=.5, **K)
    for s in 'ew':
        lato(b, s, W, D)
        for i in range(5): x = .45 + i * 3.4; b.box(x, x + .50, -.20, .05, 0, h - .55, 'stone', c, skip='nb', **k); b.box(x - .04, x + .54, -.25, .05, h - .55, h - .42, 'concrete', c, skip='n', **k)
        gronda(b, -.35, D + .35, -.355, h - .35 * .72 + .145, RAME); fuori(b)


def porte_container(b, L, w, h, tint):
    """Battenti, barre di chiusura e targhe sul lato corto."""
    with b.push(L, 0, 0, rz=90):
        for x in (.04, w / 2 + .01): b.box(x, x + w / 2 - .05, -.03, 0, .16, h - .16, 'corrug', tuple(v * 1.05 for v in tint), skip='n', dens=.7, **K)
        for x in (.32, .86, w - .90, w - .36):
            tubo(b, [(x, -.065, .14), (x, -.065, h - .14)], .022, tint=(.55, .56, .56), n=5, dens=.3); b.box(x - .02, x + .22, -.10, -.06, 1.12, 1.16, 'metal', (.50, .51, .51), skip='n', dens=.3, **K)
            for z in (.3, 1.3, h - .34): b.box(x - .05, x + .05, -.09, -.03, z, z + .07, 'metal', (.40, .41, .41), skip='n', dens=.3, **K)
        b.box(w * .60, w * .60 + .44, -.034, -.03, 1.72, 2.02, 'paint', (.88, .87, .82), skip='n', dens=.6, **K)
