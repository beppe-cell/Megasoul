"""Capitan Osso: scheletro pirata con tricorno, monocolo d'ottone, panciotto blu, fascia rossa e lanterna accesa sul petto."""
from personaggi import *

OSSO = Stile((0.62, 0.52, 0.355), 0.52, 0.0, usura=0.10)
OSSO2 = Stile((0.30, 0.215, 0.115), 0.62, 0.0)
BUCO = Stile((0.030, 0.019, 0.012), 0.80, 0.0)
DENTE = Stile((0.72, 0.65, 0.48), 0.30, 0.0)
ORO = Stile((0.85, 0.52, 0.12), 0.22, 1.0)
OTTONE = Stile((0.50, 0.32, 0.105), 0.34, 0.95, usura=0.5)
VETRO = Stile((0.060, 0.062, 0.050), 0.08, 0.20)
LUCE = Stile((0.03, 0.86, 0.70), 0.30, 0.0, luce=1.0)
CAPPELLO = Stile((0.052, 0.036, 0.028), 0.78, 0.0, weave=0.35, usura=0.25)
BORDO = Stile((0.085, 0.052, 0.034), 0.70, 0.0, weave=0.2)
CORALLO = Stile((0.52, 0.075, 0.050), 0.60, 0.0)
CIRRIPEDE = Stile((0.46, 0.42, 0.36), 0.80, 0.0)
CREMA = Stile((0.58, 0.51, 0.37), 0.88, 0.0, weave=0.9)
BLU = Stile((0.040, 0.078, 0.140), 0.82, 0.0, weave=0.8)
GALLONE = Stile((0.46, 0.29, 0.075), 0.50, 0.45, weave=0.5)
CUOIO = Stile((0.150, 0.066, 0.034), 0.55, 0.0, weave=0.1, usura=0.25)
CUOIO2 = Stile((0.105, 0.056, 0.034), 0.60, 0.0, weave=0.1, usura=0.30)
SUOLA = Stile((0.040, 0.025, 0.018), 0.85, 0.0)
VINO = Stile((0.185, 0.026, 0.048), 0.84, 0.0, weave=0.8)
BRACHE = Stile((0.040, 0.036, 0.036), 0.90, 0.0, weave=0.9)
TOPPA = Stile((0.105, 0.075, 0.052), 0.92, 0.0, weave=1.0)
nudo = lambda x, y, z: campo('nudo')(x, y, z)
tela = lambda x, y, z: campo('tela')(x, y, z)


STOFFA, MANICA = mosso(tela, 18, 0.0090, 5), mosso(tela, 21, 0.0080, 7)
GAMBE = lambda x, y, z: smax(STOFFA(x, y, z), 0.0095 - np.abs(x) - 0.35 * np.maximum(z - 0.800, 0), 0.008)   # calzoni: due gambe staccate sotto il cavallo


def patina(x, y, z, col, prm, f=1.0):
    """Macchie d'ocra e sporco nelle ossa."""
    n = noise(x, y, z, 26, 11); t = np.clip((n - 0.52) * 3.2, 0, 0.55) * f; k = (col[:, 0] > 0.55) & (prm[:, 1] < 0.1); t = (t * k)[:, None]
    col[:] = col * (1 - t) + np.array([*OSSO2.color, 0], F) * t; return col, prm


def sporco(x, y, z, col, prm, st, f, soglia, forza, seme=0):
    n = noise(x, y, z, f, 20 + seme); t = np.clip((n - soglia) * 6, 0, 1)[:, None] * forza; col[:, :3] = (col * (1 - t))[:, :3] + (np.array([*st.color, 0], F) * t)[:, :3]


poro = lambda x, y, z: (noise(x, y, z, 55, 3) - 0.5) * 0.0011


def osso(a, b, r, ra, rb, k=0.012, s=0.16):
    """Osso lungo: canna sottile e due teste piu' larghe."""
    a, b = V(*a), V(*b); p, q = a + (b - a) * s, b - (b - a) * s
    A, B, C = cone(a, p, ra, r), cone(p, q, r), cone(q, b, r, rb); lo = np.min([A[0], B[0], C[0]], axis=0); hi = np.max([A[1], B[1], C[1]], axis=0)
    return lo, hi, lambda x, y, z: smin(smin(A[2](x, y, z), B[2](x, y, z), k), C[2](x, y, z), k)


# ------------------------------------------------------------------ testa
OC = (0.0315, 0.1000, 1.6720)

def teschio(x, y, z):
    X = np.abs(x); e = lambda c, r: ell(c, r)[2](X, y, z); k = lambda *a: cone(*a)[2](X, y, z)
    d = ell((0, 0.008, 1.700), (0.0735, 0.0930, 0.0790))[2](x, y, z)
    d = smin(d, e((0, 0.052, 1.702), (0.0600, 0.0530, 0.0520)), 0.020)
    d = smin(d, k((0.004, 0.1010, 1.6890), (0.0440, 0.0860, 1.6900), 0.0090, 0.0085), 0.014)      # arcate
    d = smin(d, k((0, 0.066, 1.655), (0, 0.082, 1.622), 0.0380, 0.0290), 0.018)                     # mascella
    d = smin(d, k((0.0430, 0.0860, 1.6500), (0.0660, 0.0480, 1.6560), 0.0115, 0.0080), 0.010); d = smin(d, k((0.0660, 0.0480, 1.6560), (0.0700, 0.0060, 1.6600), 0.0070, 0.0065), 0.008)   # zigomi
    d = smax(d, -e((0.0860, 0.0480, 1.6860), (0.0200, 0.0330, 0.0230)), 0.012)                        # tempie
    d = smax(d, -e((0.0600, 0.0560, 1.6270), (0.0240, 0.0400, 0.0190)), 0.010)                        # guance scavate
    d = smax(d, -e(OC, (0.0195, 0.0300, 0.0168)), 0.006)
    d = smax(d, -smin(e((0.0055, 0.1100, 1.6370), (0.0062, 0.0260, 0.0095)), e((0.0025, 0.1100, 1.6500), (0.0048, 0.0220, 0.0110)), 0.004), 0.003)
    d = smax(d, -smax(np.hypot((X - 0.0) / 0.0290, (y - 0.052) / 0.0330) * 0.030 - 0.0195, z - 1.6130, 0.003), 0.003)   # volta del palato
    return smax(d, 1.6070 - z, 0.004)


def mandibola(x, y, z):
    X = np.abs(x); e = lambda c, r: ell(c, r)[2](X, y, z); k = lambda *a: cone(*a)[2](X, y, z)
    d = e((0, 0.0860, 1.5690), (0.0230, 0.0140, 0.0135)); d = smin(d, k((0.0130, 0.0880, 1.5720), (0.0440, 0.0420, 1.5850), 0.0115, 0.0100), 0.012); d = smin(d, k((0.0460, 0.0400, 1.5870), (0.0590, 0.0170, 1.6480), 0.0105, 0.0075), 0.012)
    r = np.hypot(X / 0.0275, (y - 0.054) / 0.0370); return smin(d, smax(np.hypot((r - 1) * 0.031, (z - 1.5790) * 0.8) - 0.0062, 0.050 - y, 0.004), 0.006)


def denti(z0, h, oro=None):
    def fn(x, y, z):
        th = np.arctan2(x / 0.0275, (y - 0.054) / 0.0370); r = np.hypot(x / 0.0275, (y - 0.054) / 0.0370); p = math.radians(17.0); i = np.clip(np.round(th / p - 0.5), -4, 3) + 0.5; u = (th - i * p) * 0.0315
        return smax(np.maximum(np.abs(u) - 0.0040, np.abs((r - 1) * 0.0315 - 0.0005) - 0.0035), np.abs(z - z0) - h, 0.0030)
    return V(-0.04, 0.045, z0 - h), V(0.04, 0.10, z0 + h), fn


def ramo(c, pts):
    for a, b, r0, r1 in pts: c.add(cone(a, b, r0, r1), CORALLO, 0.002)


def cirripede(c, p, n, r):
    n = V(*n) / np.linalg.norm(n); a, b = V(*p), V(*p) + n * r * 0.9; K = cone(a, b, r, r * 0.62)[2]; e = b + n * r * 0.60
    c.add(custom(tuple(a - 2 * r), tuple(b + 2 * r), lambda x, y, z: smax(K(x, y, z), r * 0.62 - np.sqrt((x - e[0]) ** 2 + (y - e[1]) ** 2 + (z - e[2]) ** 2), 0.001)), CIRRIPEDE, 0.001)


def cranio():
    def tinta(x, y, z, col, prm):
        patina(x, y, z, col, prm); X = np.abs(x); k = (col[:, 0] > 0.28) & (y > 0.03)
        pitta(col, prm, np.where(k, ell(OC, (0.0180, 0.0270, 0.0153))[2](X, y, z), 9), BUCO, 0.0025); pitta(col, prm, np.where(k & (X < 0.02), ell((0.0045, 0.1050, 1.6420), (0.0062, 0.0230, 0.0140))[2](X, y, z), 9), BUCO, 0.0018)
        t = np.clip(1 - np.sqrt((x - OC[0]) ** 2 + (y - 0.082) ** 2 + (z - OC[2]) ** 2) / 0.030, 0, 1)[:, None] * 0.55; col[:, :3] = col[:, :3] * (1 - t) + np.array([0.02, 0.42, 0.36], F) * t
        pitta(col, prm, np.where((z < 1.615) & (z > 1.598) & (col[:, 0] > 0.655) & (x > -0.0088) & (x < -0.0004) & (y > 0.08), -1, 9), ORO)
        for u, v, P in ((x, z, [(0.020, 1.735), (0.028, 1.722), (0.024, 1.712), (0.036, 1.700)]), (x, z, [(-0.052, 1.730), (-0.044, 1.716), (-0.050, 1.704)])): pitta(col, prm, np.where(y > 0.04, tratto(u, v, P, 0.0008, 0.0003), 9), BUCO, 0.0006)
        pitta(col, prm, np.where(x > 0.02, tratto(y, z, [(0.030, 1.716), (0.012, 1.708), (-0.006, 1.712), (-0.022, 1.700), (-0.040, 1.704)], 0.0007, 0.0003), 9), BUCO, 0.0006); return col, prm
    c = Capo('cranio', 'r:head', 2100, lambda x, y, z: poro(x, y, z) * 0.6, 0.46, tinta=tinta, uv=1.7, lod=1.6, tieni=60)
    c.add(custom((-0.09, -0.10, 1.59), (0.09, 0.13, 1.79), teschio), OSSO); c.add(custom((-0.08, 0.0, 1.55), (0.08, 0.11, 1.66), mandibola), OSSO)
    c.add(denti(1.6055, 0.0078), DENTE, 0.0); c.add(denti(1.5895, 0.0070), DENTE, 0.0); c.add(ell((0, 0.052, 1.598), (0.0215, 0.0300, 0.0190)), BUCO, 0.0)
    c.add(ell((OC[0], 0.0850, OC[2]), (0.0118, 0.0118, 0.0118)), LUCE, 0.0)
    # monocolo a cannocchiale con laccio
    mx, mz = -0.0330, 1.6725; cy = lambda a, b, r, i: custom((mx - r, a, mz - r), (mx + r, b, mz + r), lambda x, y, z: (lambda q: smax(np.maximum(q - r, i - q), np.maximum(a - y, y - b), 0.0015))(np.hypot(x - mx, z - mz)))
    c.add(cy(0.0860, 0.1150, 0.0205, 0.0), OTTONE, 0.0); c.add(cy(0.1130, 0.1215, 0.0238, 0.0170), OTTONE, 0.0); c.add(cy(0.0900, 0.0960, 0.0240, 0.0), OTTONE, 0.0); c.add(disc((mx, 0.1155, mz), 0.0175, 0.0018, 1, 0.001), VETRO, 0.0)
    c.add(cone((mx - 0.0210, 0.117, mz - 0.0100), (mx - 0.0310, 0.112, mz - 0.0260), 0.0026, 0.0034), OTTONE, 0.0)
    T = lambda x, y, z: ell((0, 0.030, 1.692), (0.0745, 0.0800, 0.0650))[2](x, y, z)
    c.add(custom((-0.09, 0.0, 1.66), (0.05, 0.13, 1.75), lambda x, y, z: smax(np.abs(smin(teschio(x, y, z), T(x, y, z), 0.02) - 0.0012) - 0.0014, np.where(x > mx, np.abs((z - mz) - 0.72 * (x - mx)) * 0.81 - 0.0042, np.abs((z - mz) + 0.10 * (x - mx)) - 0.0042), 0.001)), CUOIO2, 0.0)
    # coralli e cirripedi
    a = (0.0700, 0.0300, 1.6900); ramo(c, [(a, (0.0820, 0.0340, 1.7060), 0.0036, 0.0028), ((0.0820, 0.0340, 1.7060), (0.0840, 0.0300, 1.7240), 0.0028, 0.0022), ((0.0820, 0.0340, 1.7060), (0.0920, 0.0420, 1.7140), 0.0026, 0.0020), (a, (0.0840, 0.0420, 1.6930), 0.0030, 0.0020), ((0.0770, 0.032, 1.700), (0.0880, 0.0220, 1.7060), 0.0024, 0.0018)])
    a = (0.0480, 0.0430, 1.5830); ramo(c, [(a, (0.0600, 0.0500, 1.5900), 0.0032, 0.0024), ((0.0600, 0.0500, 1.5900), (0.0660, 0.0500, 1.6010), 0.0022, 0.0018), (a, (0.0580, 0.0560, 1.5760), 0.0028, 0.0018)])
    for p, n, r in (((-0.0500, 0.0480, 1.5830), (-1, 0.6, -0.2), 0.0060), ((-0.0560, 0.0340, 1.5960), (-1, 0.2, 0), 0.0045), ((-0.0360, 0.0660, 1.5700), (-0.7, 0.8, -0.5), 0.0040), ((0.0300, 0.0750, 1.5680), (0.6, 0.8, -0.5), 0.0040), ((-0.0690, -0.0080, 1.6900), (-1, -0.1, 0.1), 0.0055)): cirripede(c, p, n, r)
    return c


def tesa(th, s):
    """Profilo della tesa del tricorno per direzione th (0 = davanti, + = destra) e avanzamento s: (raggio, z)."""
    d = lambda a: (th - a + np.pi) % (2 * np.pi) - np.pi
    lati = np.exp(-(d(1.66) / 0.42) ** 2) + np.exp(-(d(-1.66) / 0.42) ** 2); punta = np.exp(-(d(np.pi) / 0.36) ** 2); c = np.clip(lati + punta, 0, 1)
    r0 = 1 / np.hypot(np.sin(th) / 0.0800, np.cos(th) / 0.0970); fuori = 0.0260 + 0.0600 * lati + 0.0420 * punta; su = 0.0780 - 0.0520 * c - 0.0260 * np.exp(-(d(0) / 0.17) ** 2) - 0.0060 * np.cos(2 * d(0)) * (1 - c)
    return r0 + fuori * (1 - (1 - s) ** 1.7), 1.7290 + su * s ** 1.45


def cappello():
    N = 7
    def falda(x, y, z):
        th = np.arctan2(x, y - 0.010); r = np.hypot(x, y - 0.010); best = np.full(np.broadcast(x, y, z).shape, 9.0, F); a = tesa(th, 0.0)
        nick = 0.13 * np.exp(-(((th - 0.62)) / 0.035) ** 2) + 0.10 * np.exp(-(((th + 2.3)) / 0.03) ** 2) + 0.05 * np.exp(-(((th + 0.95)) / 0.05) ** 2)
        for i in range(1, N + 1):
            b = tesa(th, i / N * (1 - nick)); ex, ez = b[0] - a[0], b[1] - a[1]; t = np.clip(((r - a[0]) * ex + (z - a[1]) * ez) / np.maximum(ex * ex + ez * ez, 1e-9), 0, 1); best = np.minimum(best, np.hypot(r - a[0] - ex * t, z - a[1] - ez * t) - 0.0027 - 0.0012 * (i == N) * t); a = b
        return best * 0.9

    def tinta(x, y, z, col, prm):
        sporco(x, y, z, col, prm, Stile((0.16, 0.075, 0.035)), 30, 0.60, 0.55); th = np.arctan2(x, y - 0.010); b = tesa(th, 1.0); k = col[:, 0] < 0.2
        pitta(col, prm, np.where(k, np.hypot(np.hypot(x, y - 0.010) - b[0], z - b[1]) - 0.0070, 9), BORDO, 0.0014); return col, prm
    c = Capo('cappello', 'r:head', 1500, lambda x, y, z: (noise(x, y, z, 34, 6) - 0.5) * 0.0028, 0.62, tinta=tinta, uv=1.15, lod=1.9)
    C = ell((0, 0.008, 1.740), (0.0830, 0.1000, 0.0720))[2]
    c.add(custom((-0.09, -0.10, 1.722), (0.09, 0.12, 1.815), lambda x, y, z: smax(smax(C(x, y, z), 1.7260 - z, 0.003), 0.0700 - np.sqrt((x / 0.0790) ** 2 + ((y - 0.008) / 0.0960) ** 2 + ((z - 1.733) / 0.0660) ** 2) * 0.0700, 0.002) if False else smax(C(x, y, z), 1.7270 - z, 0.003)), CAPPELLO)
    c.add(custom((-0.19, -0.17, 1.715), (0.19, 0.15, 1.82), falda), CAPPELLO, 0.004)
    # stella marina sulla falda davanti
    t0 = 0.72; r, z0 = tesa(np.float32(t0), 0.62); r1, z1 = tesa(np.float32(t0), 0.80); p = V(math.sin(t0) * r, 0.010 + math.cos(t0) * r, z0); su = V(math.sin(t0) * (r1 - r), math.cos(t0) * (r1 - r), z1 - z0); su /= np.linalg.norm(su); la = V(math.cos(t0), -math.sin(t0), 0); n = np.cross(la, su); n = n if n[1] > 0 else -n

    def stella(x, y, z):
        dx, dy, dz = x - p[0], y - p[1], z - p[2]; a = dx * la[0] + dy * la[1] + dz * la[2]; b = dx * su[0] + dy * su[1] + dz * su[2]; h = dx * n[0] + dy * n[1] + dz * n[2]
        w = (np.arctan2(a, b) + 0.2 + np.pi / 5) % (2 * np.pi / 5) - np.pi / 5; q = np.hypot(a, b); u, v = q * np.cos(w), np.abs(q * np.sin(w)); e = (u * 0.42 + v * 1.0) - 0.0118; return smax(np.maximum(e, u - 0.0265), np.abs(h - 0.0015) - 0.0062 * np.clip(1 - v / 0.010, 0.3, 1) * np.clip(1.15 - q / 0.040, 0.3, 1), 0.003)
    c.add(custom(tuple(p - 0.035), tuple(p + 0.035), stella), CORALLO, 0.0)
    for th, s in ((-0.62, 0.72), (-0.72, 0.60), (-1.9, 0.55), (2.5, 0.7)):
        r, z = tesa(np.float32(th), s); cirripede(c, (math.sin(th) * r, 0.010 + math.cos(th) * r, z), (math.sin(th), math.cos(th), -0.6), 0.0048)
    return c


# ------------------------------------------------------------------ tronco
def vertebra(y, z, r, h): return ell((0, y, z), (r, r * 0.86, h))


def collo():
    c = Capo('collo', 'collo', 460, poro, 0.7, lod=1, tinta=patina, tieni=60)
    for i in range(7):
        t = i / 6; y, z = -0.0130 + 0.0270 * t, 1.4400 + 0.1500 * t; c.add(disc((0, y, z), 0.0190 - 0.002 * t, 0.0078, 2, 0.004), OSSO, 0.004); c.add(mir(cone((0.012, y - 0.004, z), (0.0290 - 0.004 * t, y - 0.010, z - 0.004), 0.0052, 0.0040)), OSSO, 0.003); c.add(cone((0, y - 0.012, z), (0, y - 0.034, z - 0.010), 0.0050, 0.0035), OSSO, 0.003)
    c.add(cone((0, -0.013, 1.440), (0, 0.014, 1.595), 0.0135), OSSO2, 0.002)
    return c


GA = (0, 0.012, 1.315), (0.1180, 0.0900, 0.1560)

def gabbia():
    G = ell(*GA)[2]

    def coste(x, y, z):
        d = G(x, y, z); X = np.abs(x); th = np.arctan2(X / GA[1][0], -(y - GA[0][1]) / GA[1][1]) / np.pi; best = np.full(np.broadcast(x, y, z).shape, 9.0, F)   # th: 0 dietro, 1 davanti
        for i in range(9):
            zc = 1.4400 - 0.0265 * i - (0.040 + 0.0035 * i) * np.sin(np.clip(th / 0.80, 0, 1) * np.pi / 2) ** 1.3 + (0.010 + 0.0075 * i) * step(th, 0.70, 1.0); fine = 1.0 if i < 7 else (0.80 if i == 7 else 0.66)
            best = np.minimum(best, np.maximum(np.hypot(d + 0.001, (z - zc) * 0.90) - (0.0062 - 0.0014 * step(th, 0.6, 1.0)), (th - fine) * 0.30))
        return best
    c = Capo('gabbia', tronco, 1900, poro, 0.75, tinta=patina, uv=0.85, lod=1.0, tieni=80)
    c.add(custom((-0.13, -0.09, 1.13), (0.13, 0.12, 1.48), coste), OSSO)
    c.add(custom((-0.03, 0.05, 1.255), (0.03, 0.12, 1.445), lambda x, y, z: smax(np.abs(G(x, y, z) - 0.0005) - 0.0052, np.maximum(np.abs(x) - 0.0125 - 0.012 * step(z, 1.385, 1.425) + 0.004 * np.cos(z * 240) * (z < 1.39), np.maximum(1.268 - z, z - 1.434)), 0.003)), OSSO, 0.005)
    c.add(mir(osso((0.0200, 0.0800, 1.4330), (0.1480, 0.0020, 1.4560), 0.0062, 0.0088, 0.0085)), OSSO, 0.003)     # clavicole
    for i in range(14):   # vertebre fino al bacino
        z = 1.0250 + 0.0300 * i; y = 0.0060 - 0.0700 * float(step(np.float32(z), 1.08, 1.30)) + 0.030 * float(step(np.float32(z), 1.36, 1.46)); r = 0.0240 - 0.0040 * i / 13
        c.add(disc((0, y, z), r, 0.0112, 2, 0.005), OSSO, 0.003); c.add(cone((0, y - 0.012, z), (0, y - 0.036, z - 0.006), 0.0060, 0.0042), OSSO, 0.003)
        if i < 6: c.add(mir(cone((0.014, y - 0.006, z), (0.0440, y - 0.012, z + 0.003), 0.0060, 0.0042)), OSSO, 0.003)
    c.add(mir(cone((0.0400, 0.0500, 1.0640), (0.1050, 0.0350, 1.0960), 0.0110, 0.0125)), OSSO, 0.004); c.add(mir(cone((0.1050, 0.0350, 1.0960), (0.0950, -0.0350, 1.0930), 0.0125, 0.0110)), OSSO, 0.01)   # creste del bacino
    return c


def apertura(z): return np.interp(z, [1.12, 1.18, 1.28, 1.36, 1.43, 1.47], [0.090, 0.068, 0.054, 0.056, 0.066, 0.078]).astype(F)


GIRO = lambda x, y, z: 0.0660 - np.sqrt(((np.abs(x) - SH[0]) / 0.86) ** 2 + (y - 0.002) ** 2 + ((z - 1.415) / 1.16) ** 2)   # giromanica
COLLO = lambda x, y, z: 0.0800 - np.hypot(x, y - 0.010 - 0.25 * (z - 1.45))
strappo = lambda x, y, z, s: 0.016 * np.abs(noise(x, y, z, 34, s) - 0.5) + 0.010 * np.maximum(noise(x, y, z, 80, s + 1) - 0.5, 0)


def panciotto():
    fondo = lambda x, y, z: 1.112 + strappo(x, y, z * 0, 5) * 1.6 - 0.018 * np.maximum(0, 1 - np.abs(np.abs(x) - 0.10) / 0.03) * (y > 0) + 0.030 * np.exp(-(x / 0.008) ** 2) * (y < 0) + 0.022 * np.exp(-((x - 0.062) / 0.006) ** 2) * (y < 0) - z
    buco = lambda x, y, z: np.where(y < 0, 0.0130 - np.hypot((x + 0.070 + 0.3 * (z - 1.36)) / 0.55, z - 1.360), -9)
    reg = lambda x, y, z: smax(smax(smax(fondo(x, y, z), GIRO(x, y, z) - 0.4 * strappo(x, y, z, 9), 0.004), COLLO(x, y, z), 0.004), np.maximum(np.where(y > 0.02, apertura(z) - np.abs(x), -9), buco(x, y, z)), 0.003)

    def tinta(x, y, z, col, prm):
        sporco(x, y, z, col, prm, Stile((0.075, 0.070, 0.070)), 24, 0.60, 0.4, 1); k = col[:, 2] > 0.09
        pitta(col, prm, np.where(k & (y > 0.02), np.abs(np.abs(x) - apertura(z) - 0.0050) - 0.0040, 9), GALLONE); pitta(col, prm, np.where(k, np.abs(fondo(x, y, z) + 0.0070) - 0.0036, 9), GALLONE); pitta(col, prm, np.where(k & (y < -0.02), np.abs(x) - 0.0010, 9), Stile((0.016, 0.034, 0.070), 0.9)); return col, prm
    c = Capo('panciotto', tronco, 1500, lambda x, y, z: -0.0012 * np.exp(-(x / 0.003) ** 2) * (y < 0), 0.8, tinta=tinta, uv=1.05, gabbia=0.006)
    c.add(guscio(0.0095, reg, mosso(nudo, 17, 0.0050, 4), 0.003, (-0.22, -0.13, 1.07), (0.22, 0.16, 1.50), -0.0040), BLU)
    for i in range(5):
        z = 1.3900 - 0.0520 * i; w = float(apertura(z)); x = w + 0.0170; y = davanti(nudo, x, z) + 0.0110; xb = w + 0.0440; yb = davanti(nudo, xb, z) + 0.0100
        c.add(mir(cone((x, y, z), (xb, yb, z + 0.002), 0.0034, 0.0030)), GALLONE, 0.0); c.add(mir(disc((x - 0.004, y + 0.001, z), 0.0078, 0.0038, 1, 0.003)), OTTONE, 0.0); c.add(mir(ell((xb + 0.002, yb, z + 0.002), (0.0052, 0.0042, 0.0052))), OTTONE, 0.0)
    return c


def camicia():
    def loc(x, y, z): t, p, q = BR(np.abs(x), y, z); return t, np.hypot(p, q)

    def maniche(x, y, z):
        t, r = loc(x, y, z); return np.maximum(np.maximum(np.maximum(r - 0.100, -0.080 - t), t - 0.216), np.minimum(-GIRO(x, y, z) - 0.0100, SH[0] - np.abs(x)))

    def buchi(x, y, z):
        X = np.abs(x); s = np.sign(x); t, p, q = BR(X, y, z); d = 9.0
        for t0, a0, l, w, v in ((0.045, 0.9, 0.020, 0.0075, 1), (0.150, -0.7, 0.016, 0.0070, 1), (0.085, 0.2, 0.017, 0.0080, -1), (0.160, 1.1, 0.013, 0.0060, -1), (0.020, 0.1, 0.014, 0.0060, 1)): d = np.minimum(d, np.where(s == v, np.maximum(np.hypot((t - t0) / l, (np.arctan2(q, p) - a0) * 0.058 / w) - 1, -1) * w, 9.0))
        return d
    rot_ = curva((0.196, 0, 0, 0.0640, 0.0640), (0.262, 0, 0, 0.0600, 0.0600))

    def risvolto(x, y, z):
        t, r = loc(x, y, z); n = noise(x, y, z, 26, 8); k = (t - 0.226) / 0.026
        return smax(np.abs(r - 0.0570 - 0.0020 * np.sin(k * 5) - 0.006 * (n - 0.5) + 0.0040 * k) - 0.0055, np.abs(t - 0.226 - 0.006 * (n - 0.5)) - 0.0250, 0.006)
    c = Capo('camicia', 'tela', 1500, None, 0.85, braccia=1.6, tinta=lambda x, y, z, c_, p_: (sporco(x, y, z, c_, p_, Stile((0.30, 0.20, 0.10)), 18, 0.58, 0.45, 2), (c_, p_))[1], uv=0.9, gabbia=0.007, lod=1.2)
    c.add(guscio(0.0005, lambda x, y, z: smax(maniche(x, y, z), -buchi(x, y, z), 0.002), MANICA, 0.003, (-0.46, -0.13, 1.18), (0.46, 0.13, 1.53), 0.0045), CREMA)
    c.add(mir(custom((0.24, -0.09, 1.16), (0.46, 0.09, 1.38), risvolto)), CREMA, 0.004)
    return c


def bavero():
    """Collo della camicia aperto con le punte, e i due lembi sotto il panciotto."""
    c = Capo('bavero', tronco, 860, lambda x, y, z: (noise(x, y, z, 30, 9) - 0.5) * 0.0012, 0.75, tinta=lambda x, y, z, c_, p_: (sporco(x, y, z, c_, p_, Stile((0.30, 0.20, 0.10)), 18, 0.60, 0.45, 2), (c_, p_))[1], gabbia=0.006)
    c.add(guscio(0.0035, lambda x, y, z: smax(np.maximum(np.where(y > 0.0, apertura(z) - 0.0120 - np.abs(x), -9), np.maximum(1.150 - z, np.where(y > 0.0, np.abs(x) - apertura(z) - 0.030, 1.36 - z))), np.maximum(GIRO(x, y, z), COLLO(x, y, z) - 0.012), 0.003), nudo, 0.003, (-0.18, -0.13, 1.13), (0.18, 0.15, 1.52), 0.0010), CREMA)

    def colletto(x, y, z):
        yc = 0.004 + (z - 1.500) * 0.30; r = np.hypot(x, (y - yc) * 1.02); th = np.abs(np.arctan2(x, y - yc)); R = 0.0620 + 0.62 * np.maximum(1.5080 - z, 0) + 0.10 * np.maximum(z - 1.508, 0); fondo_ = 1.4600 - 0.0480 * np.exp(-((th - 0.80) / 0.26) ** 2)
        return smax(np.abs(r - R) * 0.86 - 0.0046, np.maximum(np.maximum(z - 1.5180 - 0.010 * (th > 1.5), fondo_ - z), (0.42 + 5.0 * np.maximum(1.50 - z, 0) - th) * 0.07 - 0.0), 0.002)
    c.add(custom((-0.16, -0.12, 1.39), (0.16, 0.14, 1.535), colletto), CREMA, 0.003)
    c.add(custom((-0.08, -0.08, 1.45), (0.08, 0.09, 1.53), lambda x, y, z: (lambda yc: smax(np.abs(np.hypot(x, y - yc) - 0.0605) - 0.0044, np.maximum(np.maximum(z - 1.5180, 1.455 - z), np.where(y > 0, 0.030 + 0.5 * (1.52 - z) - np.abs(x), -9)), 0.002))(0.004 + (z - 1.500) * 0.30)), CREMA, 0.003)
    return c


def tracolla():
    dist = lambda x, z: ((z - 1.4600) - 1.30 * (x - 0.0850)) / 1.640
    sup = lambda x, y, z: smin(nudo(x, y, z), ell((0, 0.012, 1.30), (0.150, 0.110, 0.200))[2](x, y, z), 0.02)

    def tinta(x, y, z, col, prm):
        e = dist(x, z); pitta(col, prm, np.where(col[:, 0] < 0.2, np.abs(np.abs(e) - 0.0150) - 0.0009, 9), SUOLA); u = x * 0.61 + z * 0.79
        pitta(col, prm, np.where((y > 0) & (x < -0.01), np.hypot(e, (u + 0.012) % 0.026 - 0.013) - 0.0024, 9), SUOLA); return col, prm
    c = Capo('tracolla', tronco, 620, lambda x, y, z: (noise(x, y, z, 40, 3) - 0.5) * 0.0014, 0.8, tinta=tinta, lod=1.0)
    c.add(guscio(0.0165, lambda x, y, z: smax(np.abs(dist(x, z)) - 0.0185, np.maximum(1.150 - z, 0.052 - np.hypot(x, y - 0.0)), 0.002), sup, 0.002, (-0.20, -0.14, 1.13), (0.17, 0.17, 1.52), -0.0105), CUOIO)
    x0, z0 = 0.0400, 1.4600 + 1.30 * (0.0400 - 0.0850); y0 = davanti(sup, x0, z0) + 0.0180; a = math.degrees(math.atan(1.30)); nx = (davanti(sup, x0 + 0.01, z0) - davanti(sup, x0 - 0.01, z0)) / 0.02; nz_ = (davanti(sup, x0, z0 + 0.01) - davanti(sup, x0, z0 - 0.01)) / 0.02
    R = rot(math.degrees(math.atan(nz_)), 0, math.degrees(math.atan(nx))) @ rot(0, -a, 0); O = box((x0, y0, z0), (0.0190, 0.0030, 0.0240), 0.0028, R); I = box((x0, y0, z0), (0.0125, 0.0100, 0.0175), 0.002, R)
    c.add((O[0], O[1], lambda x, y, z: smax(O[2](x, y, z), -I[2](x, y, z), 0.001)), OTTONE, 0.0); c.add(box((x0, y0 + 0.001, z0), (0.0022, 0.0026, 0.0220), 0.0018, R), OTTONE, 0.0)
    return c


def lanterna():
    c = Capo('lanterna', tronco, 340, None, 0.6, uv=1.3, lod=1.0, tieni=40); x, y, z = -0.0330, 0.1290, 1.3500
    c.add(cone((x, y, z - 0.0110), (x, y, z + 0.0090), 0.0122, 0.0110), LUCE); c.add(disc((x, y, z + 0.0220), 0.0100, 0.0050, 2, 0.002), OTTONE, 0.0); c.add(disc((x, y, z - 0.0235), 0.0120, 0.0034, 2, 0.002), OTTONE, 0.0); c.add(disc((x, y, z + 0.0165), 0.0128, 0.0024, 2, 0.001), OTTONE, 0.0)
    for a in range(4): t = math.radians(45 + 90 * a); c.add(cone((x + 0.0125 * math.cos(t), y + 0.0125 * math.sin(t), z - 0.022), (x + 0.0125 * math.cos(t), y + 0.0125 * math.sin(t), z + 0.017), 0.0018), OTTONE, 0.0)
    c.add(cone((x, y, z + 0.0270), (x + 0.001, y - 0.004, z + 0.0420), 0.0030), OTTONE, 0.0)
    for s in (-1, 1): c.add(cone((x, y - 0.003, z + 0.040), (x * 0.4 + s * 0.030, 0.0820, 1.4550), 0.0021), SUOLA, 0.0); c.add(cone((x * 0.4 + s * 0.030, 0.0820, 1.4550), (s * 0.050, 0.0400, 1.4900), 0.0021), SUOLA, 0.0)
    return c


# ------------------------------------------------------------------ vita
def cinta(x, y, z): return smin(tela(x, y, z), nudo(x, y, z) - 0.006, 0.01)


def fascia():
    def pieghe(x, y, z):
        th = np.arctan2(x, y - 0.03); return 0.0020 * np.sin((z + 0.012 * np.sin(th * 2 + 0.6)) * 2 * np.pi / 0.0145) + (noise(x, y, z, 30, 2) - 0.5) * 0.0040
    c = Capo('fascia', 'cintura', 900, pieghe, 0.8, uv=0.95, tinta=lambda x, y, z, c_, p_: (sporco(x, y, z, c_, p_, Stile((0.060, 0.012, 0.020)), 30, 0.55, 0.6, 3), (c_, p_))[1])
    c.add(guscio(0.0125, lambda x, y, z: np.abs(z - 1.0560 - 0.006 * np.sin(np.arctan2(x, y - 0.03) + 0.5)) - 0.0400, cinta, 0.008, (-0.22, -0.14, 0.99), (0.22, 0.18, 1.12), 0.0040), VINO)
    c.add(ell((-0.1080, 0.1080, 1.0560), (0.0230, 0.0190, 0.0260)), VINO, 0.012)
    c.add(custom((-0.20, -0.12, 1.06), (0.20, 0.16, 1.12), lambda x, y, z: smax(cinta(x, y, z) - 0.002, np.abs(z - 1.0790 - 0.0035 * np.sin(np.hypot(x, y * 1.3) * 190 + 2 * np.sin(np.arctan2(x, y) * 3))) - 0.0070, 0.004)), Stile((0.080, 0.012, 0.022), 0.9, 0.0, weave=0.6), 0.0)   # stoffa rimboccata: copre il bacino
    return c


def lembo():
    """Capo della fascia che pende sul fianco sinistro, sfrangiato."""
    asse = lambda z: -0.1080 - 0.10 * (1.05 - z); lar = lambda z: 0.0240 + 0.075 * (1.05 - z)
    c = Capo('lembo', 'tela', 420, None, 0.8, tinta=lambda x, y, z, c_, p_: (sporco(x, y, z, c_, p_, Stile((0.060, 0.012, 0.020)), 26, 0.52, 0.65, 3), (c_, p_))[1], gabbia=0.007)
    c.add(guscio(0.0165, lambda x, y, z: np.maximum(np.maximum(np.abs(x - asse(z)) - lar(z), np.maximum(z - 1.050, 0.808 + 0.022 * np.abs(((x + 0.13) * 34) % 2 - 1) + 0.010 * np.sin(x * 160) - z)), 0.02 - y), lambda x, y, z: cinta(x, y, z) - 0.0034 * (1 + np.sin((x - asse(z)) / lar(z) * 7.5 + 0.6)), 0.002, (-0.22, 0.0, 0.79), (-0.06, 0.18, 1.07), -0.0085), VINO)
    return c


def cintura():
    c = Capo('cintura', 'cintura', 640, lambda x, y, z: (noise(x, y, z, 40, 3) - 0.5) * 0.0010, 0.55, lod=1.0, tinta=lambda x, y, z, c_, p_: (pitta(c_, p_, np.where((c_[:, 0] > 0.12) & (c_[:, 0] < 0.2), np.abs(np.abs(z - 1.0560) - 0.0165) - 0.0009, 9), SUOLA), (c_, p_))[1])
    c.add(guscio(0.0215, lambda x, y, z: np.abs(z - 1.0560) - 0.0205, cinta, 0.002, (-0.23, -0.15, 1.02), (0.23, 0.19, 1.09), -0.0110), CUOIO)
    y = davanti(cinta, 0.0, 1.056) + 0.0285
    def stella(x, yy, z):
        a, b = x, z - 1.0560; q = np.hypot(a, b); w = np.arctan2(a, b); s4 = (w + np.pi / 4) % (np.pi / 2) - np.pi / 4; s8 = (w) % (np.pi / 2) - np.pi / 4; punta = lambda s, L, k: q * np.cos(s) / L + np.abs(q * np.sin(s)) / k - 1
        return smax(np.minimum(punta(s4, 0.0250, 0.0075), punta(s8, 0.0165, 0.0062)) * 0.0050, np.abs(yy - y - 0.0035) - 0.0042 * np.clip(1.1 - q / 0.022, 0.25, 1), 0.001)
    c.add(disc((0, y - 0.0030, 1.0560), 0.0310, 0.0042, 1, 0.003), CUOIO2, 0.0)
    c.add(custom((-0.035, y - 0.01, 1.021), (0.035, y + 0.01, 1.091), lambda x, yy, z: np.hypot(np.hypot(x, z - 1.0560) - 0.0285, yy - y - 0.001) - 0.0040), ORO, 0.0); c.add(custom((-0.035, y - 0.01, 1.021), (0.035, y + 0.015, 1.091), stella), ORO, 0.0)
    # passante e coda della cintura
    c.add(guscio(0.0245, lambda x, y_, z: np.maximum(np.abs(np.abs(x) - 0.0520) - 0.0050, np.maximum(np.abs(z - 1.0560) - 0.0245, 0.07 - y_)), cinta, 0.002, (-0.08, 0.05, 1.02), (0.08, 0.20, 1.09), -0.0110), OTTONE, 0.0)
    return c


def coda():
    c = Capo('coda', 'tela', 170, None, 0.8, lod=1.0, gabbia=0.007)
    c.add(guscio(0.0170, lambda x, y, z: np.maximum(np.abs(x - 0.0700 - 0.10 * (1.05 - z)) - 0.0145, np.maximum(np.maximum(z - 1.045, 0.905 - z + 0.7 * np.abs(x - 0.0700 - 0.10 * (1.05 - z))), 0.02 - y)), cinta, 0.002, (0.04, 0.03, 0.89), (0.12, 0.18, 1.06), -0.0110), CUOIO)
    c.add(guscio(0.0185, lambda x, y, z: np.maximum(np.abs(x - 0.0700 - 0.10 * (1.05 - z)) - 0.0155, np.maximum(np.maximum(z - 0.930, 0.903 - z + 0.7 * np.abs(x - 0.0700 - 0.10 * (1.05 - z))), 0.02 - y)), cinta, 0.002, (0.04, 0.03, 0.89), (0.12, 0.18, 0.95), -0.0100), OTTONE, 0.0)
    return c


def brache():
    orlo = lambda x, y, z: 0.592 + 0.030 * np.abs(((np.arctan2(np.abs(x) - 0.112, y) * 2.4) % 2) - 1) + 1.6 * strappo(x, y, z * 0, 3)
    toppe = ((0.150, 0.110, 0.690, 0.026, 0.028, 1), (0.150, 0.085, 0.665, 0.024, 0.030, -1), (0.070, -0.070, 0.760, 0.022, 0.026, 1))

    def tinta(x, y, z, col, prm):
        sporco(x, y, z, col, prm, Stile((0.115, 0.070, 0.042)), 16, 0.56, 0.55, 4)
        for tx, ty, tz, a, b, s in toppe:
            u = np.where(np.sign(ty) > 0, np.abs(x) - tx, np.abs(x) - tx); k = (x * s > 0) & (np.sign(y) == np.sign(ty)); d = np.maximum(np.abs(u + 0.12 * (z - tz)) - a, np.abs(z - tz + 0.15 * u) - b)
            pitta(col, prm, np.where(k, d, 9), TOPPA); pitta(col, prm, np.where(k, np.maximum(np.abs(d + 0.004) - 0.0010, 0.0016 - np.abs(((u + z) % 0.009) - 0.0045)), 9), CREMA)
        pitta(col, prm, np.where((y > 0.03) & (z > 0.90), np.abs(np.abs(x - 0.004) - 0.013) - 0.0008, 9), SUOLA); return col, prm

    def d(x, y, z):
        e = np.zeros(len(x), F)
        for tx, ty, tz, a, b, s in toppe: u = np.abs(x) - tx; e = e + 0.0014 * ((x * s > 0) & (np.sign(y) == np.sign(ty)) & (np.abs(u + 0.12 * (z - tz)) < a) & (np.abs(z - tz + 0.15 * u) < b))
        return e
    c = Capo('brache', due_gambe, 1900, d, 0.95, tinta=tinta, gabbia=0.010, uv=0.85, lod=1.3)
    c.add(guscio(0.0015, lambda x, y, z: np.maximum(np.maximum(z - 1.040, orlo(x, y, z) - z), np.where(z < 0.95, np.abs(x) - 0.26, -9)), GAMBE, 0.003, (-0.26, -0.16, 0.58), (0.26, 0.18, 1.05), 0.0050), BRACHE)
    for p, n, r in (((-0.0700, 0.1270, 0.985), (-0.2, 1, 0), 0.0065), ((-0.0830, 0.1240, 0.975), (-0.3, 1, 0), 0.0050), ((-0.0740, 0.1260, 0.970), (-0.2, 1, -0.2), 0.0045), ((0.0800, -0.0830, 0.990), (0.2, -1, 0), 0.0060), ((0.0930, -0.0800, 0.985), (0.2, -1, 0), 0.0045)): cirripede(c, p, n, r)
    return c


# ------------------------------------------------------------------ ossa di braccia e gambe
def omero():
    c = Capo('omero', 'r:arm*', 220, poro, 0.7, braccia=2.4, tinta=patina, tieni=60)
    c.add(mir(cone(BR.p(0.010), BR.p(0.245), 0.0125, 0.0140)), OSSO); c.add(mir(cone(BR.p(0.245), BR.p(0.272, 0, 0), 0.0140, 0.0190)), OSSO, 0.01)
    c.add(mir(cone(BR.p(0.278, 0.0, -0.0200), BR.p(0.278, 0.0, 0.0200), 0.0150, 0.0160)), OSSO, 0.010)
    return c


def braccio_pesi(v, put, W):
    t = AV(np.abs(v[:, 0]), v[:, 1], v[:, 2])[0]; a, b = step(t, 0.03, 0.13), step(t, 0.17, 0.25) * 0.5; put('fore*', 1 - a); put('foreM*', a * (1 - b)); put('hand*', a * b)


def avambraccio():
    c = Capo('avambraccio', braccio_pesi, 620, poro, 0.62, braccia=3.0, tinta=patina, tieni=60, uv=1.1)
    c.add(mir(osso(AV.p(-0.012, -0.016, -0.004), AV.p(0.238, -0.004, -0.0165), 0.0072, 0.0165, 0.0085, s=0.20)), OSSO); c.add(mir(cone(AV.p(-0.014, -0.020, -0.004), AV.p(0.012, -0.017, -0.004), 0.0145, 0.0150)), OSSO, 0.006)     # ulna
    c.add(mir(osso(AV.p(0.016, 0.004, 0.0140), AV.p(0.240, 0.0, 0.0110), 0.0080, 0.0115, 0.0150, s=0.18)), OSSO, 0.003)       # radio
    fl = lambda p: (-p[0], p[1], p[2]); a, b, d = AV.p(0.095, 0.006, 0.0150), AV.p(0.086, 0.030, 0.0230), AV.p(0.070, 0.046, 0.0240)
    ramo(c, [(fl(a), fl(b), 0.0038, 0.0030), (fl(b), fl(d), 0.0030, 0.0022), (fl(b), fl(AV.p(0.092, 0.046, 0.0330)), 0.0027, 0.0020), (fl(AV.p(0.090, 0.018, 0.019)), fl(AV.p(0.074, 0.030, 0.0120)), 0.0026, 0.0020), (fl(d), fl(AV.p(0.060, 0.050, 0.0180)), 0.0021, 0.0016)])
    for t, p, q, r, s in ((0.110, 0.004, 0.018, 0.0062, -1), (0.122, 0.002, 0.019, 0.0045, -1), (0.100, -0.008, -0.020, 0.0058, 1), (0.112, -0.006, -0.021, 0.0042, 1), (0.150, 0.006, 0.018, 0.0045, 1)):
        P = AV.p(t, p, q); Q = AV.p(t, p * 3, q * 2); n = V(*Q) - V(*P); cirripede(c, (P[0] * s, P[1], P[2]), (n[0] * s, n[1], n[2]), r)
    return c


def mani():
    c = Capo('mani', 'mano', 2300, lambda x, y, z: (noise(x, y, z, 90, 3) - 0.5) * 0.0006, 0.48, braccia=2.6, tinta=patina, uv=1.3, gabbia=0.004, lod=0.9, tieni=30); g = N_ * -0.0022
    for a, b, h, r in ((0.004, 0.0150, 0.000, 0.0100), (0.004, 0.0010, 0.001, 0.0100), (0.004, -0.0120, 0.000, 0.0090), (0.018, 0.0200, -0.001, 0.0088), (0.019, 0.0070, 0.002, 0.0092), (0.018, -0.0060, 0.001, 0.0092), (0.016, -0.0180, -0.001, 0.0082)): c.add(mir(ell(hp(a, b, h), (r * 1.02, r * 0.92, r * 0.90))), OSSO, 0.0015)
    for f, b0 in (('idx', 0.0185), ('mid', 0.0060), ('rng', -0.0065), ('pin', -0.0180)):
        P = [V(*p) + g for p in FING[f]]; r = FR[f]; c.add(mir(osso(hp(0.0290, b0, 0.0), tuple(P[0] - U * 0.0040), 0.0048, 0.0070, 0.0082, 0.006)), OSSO, 0.002)
        for i in range(3):
            a, b = P[i], P[i + 1]; e = (b - a) / np.linalg.norm(b - a); q = r[i] * 0.76
            c.add(mir(osso(tuple(a + e * 0.0035), tuple(b - e * (0.0042 if i < 2 else 0.0050)), q * 0.60, q, q * (0.92 if i < 2 else 0.62), 0.005, 0.22)), OSSO, 0.0008)
    P = [V(*p) for p in FING['thb']]; r = FR['thb']
    c.add(mir(osso(tuple(P[0]), tuple(P[1] - (P[1] - P[0]) * 0.10), 0.0060, 0.0085, 0.0090, 0.006)), OSSO, 0.002)
    for i in (1, 2): a, b = P[i], P[i + 1]; e = (b - a) / np.linalg.norm(b - a); q = r[i] * 0.72; c.add(mir(osso(tuple(a + e * 0.0035), tuple(b - e * 0.0045), q * 0.62, q, q * (0.90 if i == 1 else 0.62), 0.005, 0.22)), OSSO, 0.0008)
    return c


def femore():
    c = Capo('femore', 'r:thigh*', 260, poro, 0.8, tinta=patina, tieni=60, lod=1); k = KN[0]
    c.add(mir(cone((k - 0.003, 0.010, 0.690), (k, 0.008, 0.560), 0.0150, 0.0170)), OSSO); c.add(mir(cone((k, 0.008, 0.560), (k, 0.008, 0.532), 0.0170, 0.0280)), OSSO, 0.01); c.add(mir(ell((k - 0.0200, 0.004, 0.5270), (0.0185, 0.0280, 0.0215))), OSSO, 0.008); c.add(mir(ell((k + 0.0200, 0.004, 0.5270), (0.0185, 0.0280, 0.0215))), OSSO, 0.008)
    return c


def tibia():
    c = Capo('tibia', 'r:shin*', 260, poro, 0.8, tinta=patina, tieni=60, lod=1); k = KN[0]
    c.add(mir(ell((k, 0.004, 0.4900), (0.0370, 0.0260, 0.0150))), OSSO); c.add(mir(cone((k, 0.010, 0.486), (k + 0.001, 0.008, 0.440), 0.0250, 0.0150)), OSSO, 0.010); c.add(mir(cone((k + 0.001, 0.008, 0.440), (k + 0.004, 0.0, 0.340), 0.0150, 0.0130)), OSSO, 0.006)
    c.add(mir(osso((k + 0.0330, -0.012, 0.476), (k + 0.0260, -0.014, 0.340), 0.0070, 0.0110, 0.0080)), OSSO, 0.003)
    return c


def rotula():
    c = Capo('rotula', 'r:kne*', 70, None, 0.8, tinta=patina, tieni=20, lod=1); c.add(mir(ell((KN[0], 0.0420, 0.5230), (0.0185, 0.0100, 0.0200))), OSSO); return c


def stivali():
    ax, ay = AN[0], AN[1]; S = ST.cil(0.055, 0.40, curva((0.05, 0.002, -0.004, 0.0600, 0.0620), (0.16, 0.003, -0.008, 0.0530, 0.0580), (0.28, 0.003, -0.004, 0.0460, 0.0500), (0.36, 0.001, 0.0, 0.0445, 0.0480), (0.40, 0.0, 0.002, 0.0460, 0.0500)), 0.006)
    vuoto = ST.cil(0.020, 0.108, curva((0.02, 0.002, -0.004, 0.0530, 0.0550), (0.11, 0.003, -0.008, 0.0400, 0.0450)), 0.006)[2]

    def gamba(x, y, z): return smax(S[2](x, y, z), -vuoto(x, y, z), 0.003)

    def risvolto(x, y, z):
        t, p, q = ST(x, y, z); r = np.hypot(p - 0.002, (q + 0.004) / 1.03); a = np.arctan2(p, q); k = (t - 0.052) / 0.090; orlo = 0.1440 + 0.006 * np.sin(a * 3 + 1) - 0.030 * np.maximum(1 - np.abs(a - 0.35) / 0.12, 0) - 0.022 * np.maximum(1 - np.abs(a + 2.2) / 0.10, 0)
        return smax(np.maximum(r - 0.0695 - 0.0040 * np.clip(k, 0, 1), 0.0560 - 0.0040 * k - r), np.maximum(0.0500 - t, t - orlo), 0.004)

    def d(x, y, z):
        X = np.abs(x); t = ST(X, y, z)[0]; n = noise(x, y, z, 22, 4); return (n - 0.5) * 0.0034 + 0.0022 * fold_(t, np.arctan2(X - ax, y - ay), n) * step(z, 0.30, 0.24) * step(z, 0.09, 0.13)
    fold_ = lambda t, a, n: np.sin((t + 0.010 * np.sin(a * 2)) * 2 * np.pi / 0.030 + n * 5)

    def tinta(x, y, z, col, prm):
        sporco(x, y, z, col, prm, Stile((0.170, 0.110, 0.070)), 20, 0.60, 0.40, 5); X = np.abs(x); k = (col[:, 0] > 0.06)
        pitta(col, prm, np.where(k & (z < 0.12), np.abs(y - 0.075 + 0.9 * (z - 0.05)) - 0.0010, 9), SUOLA); pitta(col, prm, np.where(k & (y < ay - 0.02) & (z < 0.33), np.abs(X - ax) - 0.0010, 9), SUOLA); return col, prm
    c = Capo('stivali', 'stivale', 1500, d, 0.85, tinta=tinta, uv=0.95, lod=1.4)
    lo, hi = (0.03, -0.12, 0.30), (0.22, 0.12, 0.48)
    c.add(mir((S[0], S[1], gamba)), CUOIO2); c.add(mir(custom(lo, hi, risvolto)), CUOIO2, 0.004)
    c.add(mir(ell((ax, -0.0440, 0.0720), (0.0400, 0.0460, 0.0560))), CUOIO2, 0.03); c.add(mir(cone((ax, -0.020, 0.105), (ax + 0.009, 0.090, 0.058), 0.0450, 0.0370, (0, 0.92))), CUOIO2, 0.03); c.add(mir(ell((ax + 0.0120, 0.1180, 0.0490), (0.0430, 0.0680, 0.0340))), CUOIO2, 0.03)

    def suola(x, y, z):
        X = np.abs(x); t = np.clip((y + 0.05) / 0.16, 0, 1); d = smin(np.minimum(np.hypot(X - 0.121, y + 0.050) - 0.0440, np.hypot((X - 0.134) / 0.92, (y - 0.122) / 1.22) - 0.0490), np.maximum(np.abs(X - 0.121 - 0.013 * t) - 0.0370, np.abs(y - 0.03) - 0.08), 0.012)
        return smax(d, np.maximum(z - 0.0290, np.where(y < -0.005, -z, 0.0120 - 0.004 * step(y, 0.0, 0.04) - 0.008 * step(y, 0.02, 0.06) - z)), 0.003)
    c.add(custom((-0.19, -0.10, 0.0), (0.19, 0.19, 0.035), suola), SUOLA, 0.002)
    for p, n, r, s in (((0.166, 0.030, 0.395), (0.8, 0.6, 0), 0.0068, -1), ((0.158, 0.044, 0.380), (0.6, 0.8, 0), 0.0050, -1), ((0.100, 0.036, 0.215), (-0.2, 1, 0), 0.0050, 1), ((0.110, 0.038, 0.205), (0, 1, 0), 0.0040, 1), ((0.160, -0.030, 0.090), (1, 0, 0), 0.0055, 1), ((0.158, -0.045, 0.080), (1, -0.2, 0), 0.0042, 1)): cirripede(c, (p[0] * s, p[1], p[2]), (n[0] * s, n[1], n[2]), r)
    return c


def capi():
    return [cranio(), cappello(), collo(), gabbia(), bavero(), camicia(), panciotto(), tracolla(), lanterna(), fascia(), lembo(), cintura(), coda(), brache(), omero(), avambraccio(), mani(), femore(), tibia(), rotula(), stivali()]


def coperto(nome, x, y, z):
    if nome == 'brache': return (GAMBE(x, y, z) < -0.0020) & (z > 0.630) | (z > 1.030)
    if nome == 'camicia': return (BR(np.abs(x), y, z)[0] < 0.185) & (MANICA(x, y, z) < -0.0020)
    return None
