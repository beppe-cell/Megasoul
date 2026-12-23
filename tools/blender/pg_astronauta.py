"""Il Disperso: astronauta con la tuta consumata, una nebulosa nella visiera e cristalli viola che gli crescono addosso."""
from personaggi import *

TUTA = Stile((0.540, 0.500, 0.425), 0.84, 0.0, weave=0.8)
GUSCIO = Stile((0.600, 0.565, 0.490), 0.38, 0.0, usura=0.25)
CORALLO = Stile((0.500, 0.092, 0.060), 0.72, 0.0, weave=0.5)
GRIGIO = Stile((0.088, 0.090, 0.096), 0.66, 0.0, weave=0.3, usura=0.15)
NERO = Stile((0.022, 0.022, 0.025), 0.70, 0.0)
METALLO = Stile((0.300, 0.305, 0.315), 0.34, 0.75, usura=0.4)
GOMMA = Stile((0.052, 0.052, 0.055), 0.82, 0.0, weave=0.2)
TOPPA = Stile((0.330, 0.285, 0.215), 0.90, 0.0, weave=1.0)
FILO = Stile((0.110, 0.095, 0.078), 0.90, 0.0)
SPORCO = Stile((0.210, 0.155, 0.105), 0.90, 0.0)
BLU = Stile((0.040, 0.105, 0.190), 0.50, 0.3)
CIELO = Stile((0.012, 0.010, 0.050), 0.06, 0.0, luce=1.0)
CRISTALLO = Stile((0.200, 0.055, 0.700), 0.14, 0.0, luce=1.0)
VERDE = Stile((0.05, 0.80, 0.20), 0.4, 0.0, luce=1.0)
ROSSA = Stile((0.95, 0.06, 0.04), 0.4, 0.0, luce=1.0)
tela = lambda x, y, z: campo('tela')(x, y, z)
S = lambda x, y, z: tela(x, y, z) - (noise(x, y, z, 15, 3) - 0.5) * 0.0110 - 0.0030


def macchie(x, y, z, col, prm, forza=0.5, soglia=0.60, f=15):
    n = noise(x, y, z, f, 31); t = np.clip((n - soglia) * 5, 0, 1)[:, None] * forza * (col[:, :1] > 0.4); col[:, :3] = col[:, :3] * (1 - t) + np.array(SPORCO.color, F) * t


# ------------------------------------------------------------------ cristalli e crepe
def piano(n):
    n = V(*n) / np.linalg.norm(n); a = np.cross(V(0, 0, 1), n); a /= np.linalg.norm(a); return n, a, np.cross(n, a)


P_SP, N_SP = (-0.2060, 0.0260, 1.4830), (-0.50, 0.42, 0.76)
P_CO, N_CO = (-0.1500, 0.0930, 0.7150), (-0.52, 0.85, 0.05)
CREPE = {'sp': [[(0, 0), (0.024, -0.020), (0.030, -0.044), (0.052, -0.062)], [(0, 0), (-0.012, -0.030), (-0.004, -0.052), (-0.020, -0.082)], [(0, 0), (-0.032, -0.008), (-0.050, -0.024), (-0.074, -0.022)], [(0, 0), (0.034, 0.012), (0.060, 0.008)], [(0.030, -0.044), (0.018, -0.066), (0.024, -0.090)], [(-0.050, -0.024), (-0.056, -0.046)]],
         'co': [[(0, 0), (0.020, 0.034), (0.012, 0.058), (0.028, 0.084)], [(0, 0), (-0.026, 0.028), (-0.050, 0.034), (-0.062, 0.056)], [(0, 0), (-0.034, -0.012), (-0.058, -0.004)], [(0, 0), (-0.012, -0.036), (0.002, -0.060), (-0.008, -0.092)], [(0, 0), (0.030, -0.022), (0.036, -0.050), (0.056, -0.066)], [(0, 0), (0.036, 0.008), (0.058, -0.006)], [(-0.012, -0.036), (-0.036, -0.056)]]}


def crepe(x, y, z, P, n, linee, w=0.0024):
    n, a, b = piano(n); dx, dy, dz = x - P[0], y - P[1], z - P[2]; u, v, h = (dx * a[0] + dy * a[1] + dz * a[2]), (dx * b[0] + dy * b[1] + dz * b[2]), np.abs(dx * n[0] + dy * n[1] + dz * n[2])
    k = (noise(x, y, z, 95, 7) - 0.5) * 0.006; return np.where(h < 0.075, np.min([tratto(u + k, v + k, L, w, w * 0.25) for L in linee], axis=0), 9)


def cristallo(p, d, L, r, giro=0.0):
    p, d = V(*p), V(*d) / np.linalg.norm(d); a = np.cross(d, V(0.3, 1, 0.1)); a /= np.linalg.norm(a); b = np.cross(d, a); D = [a * math.cos(giro + k * math.pi / 3) + b * math.sin(giro + k * math.pi / 3) for k in range(3)]; e = p + d * L

    def fn(x, y, z):
        dx, dy, dz = x - p[0], y - p[1], z - p[2]; t = dx * d[0] + dy * d[1] + dz * d[2]; m = np.max([np.abs(dx * n[0] + dy * n[1] + dz * n[2]) for n in D], axis=0)
        return np.maximum(np.maximum(m - r * (0.72 + 0.28 * np.clip(t / (L * 0.6), 0, 1)), (m + (t - L) * 0.62) * 0.85), -t - 0.012)
    return np.minimum(p, e) - r * 1.3, np.maximum(p, e) + r * 1.3, fn


def cristalli(nome, peso, P, n, L):
    n, a, b = piano(n)

    def tinta(x, y, z, col, prm):
        h = (x - P[0]) * n[0] + (y - P[1]) * n[1] + (z - P[2]) * n[2]; t = np.clip(h / 0.075, 0, 1)[:, None]; col[:, :3] = np.array([0.095, 0.020, 0.420], F) * (1 - t) + np.array([0.330, 0.150, 0.860], F) * t; col[:, :3] *= (0.75 + 0.5 * noise(x, y, z, 120, 5))[:, None]; return col, prm
    c = Capo(nome, peso, 300, None, 0.55, tinta=tinta, uv=1.2, lod=1.3, tieni=20)
    for i, (u, v, l, r) in enumerate(L): d = n + a * u + b * v; c.add(cristallo(V(*P) + a * u * 0.012 + b * v * 0.012 - n * 0.006, d, l, r, i * 0.5), CRISTALLO, 0.0)
    return c


# ------------------------------------------------------------------ tuta
GOM = V(*EL)
def gomito(x, y, z):
    X = np.abs(x) - EL[0]; t, p, q = (X * BR.d[0] + (y - EL[1]) * BR.d[1] + (z - EL[2]) * BR.d[2]), (X * BR.u[0] + (y - EL[1]) * BR.u[1] + (z - EL[2]) * BR.u[2]), (X * BR.w[0] + (y - EL[1]) * BR.w[1] + (z - EL[2]) * BR.w[2])
    a = np.arctan2(q, p) * 0.052; return smax(np.abs(a) - 0.0560, np.abs(t) - 0.0430, 0.012), t


def ginocchio(x, y, z):
    X = np.abs(x) - 0.1180; f = y > 0.0; return np.where(f, smax(np.abs(X) - 0.0520 + 0.10 * np.abs(z - 0.515), np.abs(z - 0.5150) - 0.0660, 0.014), smax(np.abs(X) - 0.0470, np.abs(z - 0.5200) - 0.0400, 0.014))


def tuta():
    def cuciture(x, y, z):
        X = np.abs(x); t, p, q = BR(X, y, z); br = (z > 1.0) & (X > 0.2); tc, pc, qc = CO(X, y, z)
        d = np.where(~br & (z > 0.99) & (y > 0.05), np.abs(X - 0.0130), 9); d = np.minimum(d, np.where(~br & (z > 0.94) & (np.abs(z - 1.045) < 0.05), np.minimum(np.abs(z - 1.026), np.abs(z - 1.064)), 9))
        d = np.minimum(d, np.where(br & (p > 0), np.abs(q + 0.004), 9)); d = np.minimum(d, np.where(~br & (z < 0.92) & (pc > 0), np.abs(qc + 0.012), 9)); return np.minimum(d, np.where(br, np.minimum(np.abs(t - 0.030), np.abs(t - 0.185)), 9))

    def toppe(x, y, z):
        t, p, q = BR(np.abs(x), y, z); a = np.arctan2(q, p) * 0.058; b = np.where((x > 0.2) & (z > 1.1), np.maximum(np.abs(a - 0.018) - 0.0200, np.abs(t - 0.070) - 0.0230), 9)
        for tx, tz, w, h, k in ((0.1250, 0.900, 0.0240, 0.0260, 0.2), (-0.1300, 0.890, 0.0250, 0.0270, -0.2)): u = x - tx; b = np.minimum(b, np.where(y > 0.02, np.maximum(np.abs(u + k * (z - tz)) - w - 0.0022 * np.sign(np.sin(z * 900)), np.abs(z - tz - k * u) - h - 0.0022 * np.sign(np.sin(x * 900))), 9))
        return b

    def tinta(x, y, z, col, prm):
        macchie(x, y, z, col, prm, 0.24, 0.58, 9); macchie(x, y, z, col, prm, 0.26, 0.63, 45); X = np.abs(x); t = BR(X, y, z)[0]; ta = AV(X, y, z)[0]; br = (z > 1.0) & (X > 0.2)
        bs = np.clip((0.42 - z) * 3, 0, 0.45)[:, None] * noise(x, y, z, 30, 9)[:, None]; col[:, :3] = col[:, :3] * (1 - bs) + np.array(SPORCO.color, F) * bs
        pitta(col, prm, cuciture(x, y, z) - 0.0008, FILO, 0.0010); p = toppe(x, y, z); pitta(col, prm, p, TOPPA); pitta(col, prm, np.maximum(np.abs(p + 0.0036) - 0.0009, 0.0014 - np.abs((x + y + z) % 0.008 - 0.004)), FILO)
        pitta(col, prm, np.where((np.abs(x - 0.0) < 0.05) & (y > 0.03), np.abs(np.maximum(np.abs(x) - 0.0330 + 0.45 * np.maximum(0.935 - z, 0), np.abs(z - 0.925) - 0.040)) - 0.0010, 9), FILO)
        pitta(col, prm, np.where(br, np.abs(t - 0.1400) - 0.0125, 9), CORALLO); pitta(col, prm, np.where(X < 0.3, np.abs(z - 0.3620) - 0.0125, 9), CORALLO)
        g, tg = gomito(x, y, z); k = ginocchio(x, y, z); pitta(col, prm, np.where((X > 0.25) & (z > 1.0), g, 9), GRIGIO); pitta(col, prm, np.where(z < 0.7, k, 9), GRIGIO); pitta(col, prm, np.where((X > 0.3) & (z > 0.9), np.abs(ta - 0.0960) - 0.0040, 9), GRIGIO)
        pitta(col, prm, crepe(x, y, z, P_SP, N_SP, CREPE['sp']), CRISTALLO, 0.0009); pitta(col, prm, crepe(x, y, z, P_CO, N_CO, CREPE['co']), CRISTALLO, 0.0009)
        for (px, pz), L in (((-0.1000, 1.2900), [[(0, 0), (0.014, 0.020), (0.008, 0.040), (0.022, 0.058)], [(0, 0), (-0.018, 0.012), (-0.034, 0.030)], [(0, 0), (0.016, -0.018), (0.010, -0.036), (0.024, -0.054)], [(0.008, 0.040), (-0.008, 0.056)]]), ((0.1080, 1.3100), [[(0, 0), (0.012, 0.022), (0.004, 0.044)], [(0, 0), (-0.016, -0.014), (-0.010, -0.036)], [(0, 0), (0.020, -0.008), (0.032, -0.024)]])):
            pitta(col, prm, np.where(y > 0.04, tratto(x - px, z - pz, L[0], 0.0024, 0.0005), 9), CRISTALLO, 0.0009)
            for l in L[1:]: pitta(col, prm, np.where(y > 0.04, tratto(x - px, z - pz, l, 0.0018, 0.0004), 9), CRISTALLO, 0.0009)
        return col, prm

    def d(x, y, z):
        X = np.abs(x); g, tg = gomito(x, y, z); k = ginocchio(x, y, z); e = np.where((X > 0.25) & (z > 1.0), g, 9); o = np.where(z < 0.7, k, 9); t = BR(X, y, z)[0]; ta = AV(X, y, z)[0]
        cost = lambda s, p: 0.0016 * np.sin(s * 2 * np.pi / p); r = np.where(e < 0, 0.0036 * np.clip(-e / 0.004, 0, 1) + cost(tg, 0.0150) * (e < -0.006), 0) + np.where(o < 0, 0.0040 * np.clip(-o / 0.004, 0, 1) + cost(z, 0.0190) * (o < -0.006), 0)
        r = r + solco(cuciture(x, y, z), 0.0016, 0.0020) + 0.0012 * np.clip(-toppe(x, y, z) / 0.002, 0, 1) + 0.0012 * ((np.abs(t - 0.1400) < 0.0125) & (X > 0.2) & (z > 1.0)) + 0.0012 * (np.abs(z - 0.3620) < 0.0125) - 0.0030 * np.exp(-((ta - 0.0960) / 0.007) ** 2) * (X > 0.3) * (z > 0.9)
        return r + (noise(x, y, z, 42, 6) - 0.5) * 0.0030 * ((e > 0) & (o > 0))
    c = Capo('tuta', 'tela', 0, d, 0.85, braccia=1, tinta=tinta, gabbia=0.012)
    c.add((V(-0.60, -0.24, 0.20), V(0.60, 0.24, 1.60), lambda x, y, z: smax(smax(S(x, y, z), np.maximum(z - 1.500, 0.215 - z), 0.004), np.where(z > 0.70, AV(np.abs(x), y, z)[0] - 0.232, -1.0), 0.003)), TUTA)
    return c


# ------------------------------------------------------------------ casco
CE, RA = (0, 0.0260, 1.6880), (0.1200, 0.1330, 0.1260)
bordo = lambda x, z: (np.hypot(x / 0.1010, (z - 1.6900) / 0.0870) - 1) * 0.092


CASCO = 1.25, 1.10, 1.5360, 1.4880   # scala della calotta, scala dell'anello, quota di partenza dell'anello, quota d'arrivo


def grande(c):
    """Casco disegnato a misura d'uomo e poi ingrandito e abbassato fino alle spalle: la testa di uno scafandro e' grossa e senza collo."""
    a, b, z0, z1 = CASCO
    def giu(x, y, z): z = z0 + (z - z1) / a; k = b + (a - b) * step(z, 1.565, 1.660); return x / k, 0.022 + (y - 0.022) / k, z

    def pezzo(sh):
        lo, hi, fn = sh; su = lambda p: V(p[0] * a, 0.022 + (p[1] - 0.022) * a, z1 + (p[2] - z0) * a); return su(lo), su(hi), lambda x, y, z: fn(*giu(x, y, z)) * b
    c.parts = [(pezzo(q[0]), *q[1:]) for q in c.parts]; t, d = c.tinta, c.disp
    c.tinta = lambda x, y, z, col, prm: t(*giu(x, y, z), col, prm); c.disp = lambda x, y, z: d(*giu(x, y, z)) * a
    return c


def casco():
    base = ell(CE, RA)[2]; gonna = lambda x, y, z: smax((np.hypot(x / 0.0980, (y - 0.022) / 0.1040) - 1) * 0.1010, np.maximum(z - 1.6400, 1.5600 - z), 0.004)
    E_ = lambda x, y, z: smin(base(x, y, z), gonna(x, y, z), 0.020)
    fascia = lambda x, y, z: np.minimum(np.where((z > CE[2]) | (y < -0.02), np.abs(np.abs(x) - 0.0440) - 0.0058, 9), np.where(y < 0.045, np.abs(z - 1.6380 + 0.38 * np.maximum(y + 0.02, 0)) - 0.0058, 9)) + 0 * z
    zona = lambda x, y, z: np.maximum(fascia(x, y, z), np.where((np.abs(x) < 0.0500) & (z > 1.6440) | (np.abs(z - 1.6380 + 0.38 * np.maximum(y + 0.02, 0)) < 0.0059), -1, 9))

    def tinta(x, y, z, col, prm):
        g = (col[:, 0] > 0.55) & (prm[:, 1] < 0.1); pitta(col, prm, np.where(g & (z > 1.60) & ((y < 0) | (bordo(x, z) > 0.010)), zona(x, y, z), 9), CORALLO); macchie(x, y, z, col, prm, 0.35, 0.62, 28)
        v = (prm[:, 3] > 0.5) & (prm[:, 0] < 0.2)   # nebulosa nella visiera
        u, w = x * math.cos(0.45) + (z - 1.688) * math.sin(0.45), -x * math.sin(0.45) + (z - 1.688) * math.cos(0.45); n1, n2, n3 = noise(x, y, z, 26, 41), noise(x, y, z, 60, 42), noise(x, y, z, 19, 43)
        banda = np.exp(-((w + 0.030 * (n1 - 0.5)) / 0.026) ** 2) * np.exp(-(u / 0.075) ** 2); nube = np.clip((n1 * 0.6 + n2 * 0.4 - 0.36) * 2.4, 0, 1); cuore = np.exp(-((u - 0.004) ** 2 + (w * 1.6) ** 2) / 0.00022)
        A = np.array([[0.003, 0.003, 0.016], [0.022, 0.014, 0.150], [0.170, 0.045, 0.420], [0.260, 0.030, 0.130]], F); q = lambda t: t[:, None].astype(F)
        K = A[0] + A[1] * q(nube * (0.35 + 0.9 * banda)) + A[2] * q(banda * nube * 0.75) + A[3] * q(np.clip(n3 - 0.50, 0, 1) * 2.2 * nube) * 0.6 + np.array([0.50, 0.34, 0.62], F) * q(cuore)
        cel = 0.0085; G = np.floor(np.stack([x, z], 1) / cel); r = lambda k: np.mod(np.sin(G @ np.array([127.1 + k, 311.7 - k])) * 43758.5453, 1.0); sx, sz = (G[:, 0] + 0.2 + 0.6 * r(0)) * cel, (G[:, 1] + 0.2 + 0.6 * r(3)) * cel; st = np.clip(1 - np.hypot(x - sx, z - sz) / (0.0007 + 0.0009 * r(7) ** 3), 0, 1) * (r(9) > 0.62) * (0.35 + 0.65 * r(5))
        K = np.clip(K + np.array([0.9, 0.86, 1.0], F) * q(st), 0, 1); col[v, :3] = K[v]; return col, prm

    def d(x, y, z):
        return 0.0010 * ((zona(x, y, z) < 0) & ((y < 0) | (bordo(x, z) > 0.012))) + solco(z - 1.6950 - 0.35 * np.minimum(y, 0), 0.0014, 0.0016) * (y < 0.02) * (np.abs(x) > 0.055) * (bordo(x, z) > 0.012)
    c = Capo('casco', 'r:head', 1900, d, 0.55, tinta=tinta, uv=1.6, lod=1.7, tieni=60, gabbia=0.005)
    lo, hi = tuple(V(*CE) - V(*RA) - 0.012), tuple(V(*CE) + V(*RA) + 0.012)
    dav = lambda x, y, z: np.where(y > 0.0, bordo(x, z), 0.5)
    c.add(custom(lo, hi, lambda x, y, z: smax(smax(E_(x, y, z), -dav(x, y, z), 0.002), 1.5620 - z, 0.004)), GUSCIO); c.add(custom(lo, hi, lambda x, y, z: smax(base(x, y, z) + 0.0020, dav(x, y, z) - 0.002, 0.001)), CIELO, 0.0)
    c.add(custom(lo, hi, lambda x, y, z: smax(np.abs(base(x, y, z) - 0.0010) - 0.0050, np.abs(dav(x, y, z) - 0.0010) - 0.0065, 0.003)), METALLO, 0.0)
    c.add(mir(disc((0.1190, 0.0180, 1.6860), 0.0300, 0.0110, 0, 0.004)), GUSCIO, 0.002); c.add(mir(disc((0.1260, 0.0180, 1.6860), 0.0215, 0.0080, 0, 0.003)), METALLO, 0.0)
    for a in (0.6, 2.7, 4.8): c.add(mir(disc((0.1335, 0.0180 + 0.0145 * math.cos(a), 1.6860 + 0.0145 * math.sin(a)), 0.0026, 0.0016, 0, 0.0006)), GRIGIO, 0.0)
    c.add(mir(ell((0.0930, 0.0800, 1.6060), (0.0110, 0.0110, 0.0090))), GRIGIO, 0.0); c.add(box((0, -0.1010, 1.7120), (0.0190, 0.0070, 0.0170), 0.003, rot(14)), GUSCIO, 0.0); c.add(custom((-0.05, -0.12, 1.59), (0.05, -0.06, 1.63), lambda x, y, z: smax(np.abs(E_(x, y, z)) - 0.0050, np.maximum(np.abs(x) - 0.0420, np.abs(z - 1.6100) - 0.0110), 0.003)), GRIGIO, 0.001)
    # anello del collo
    A = lambda r, z0, h: custom((-0.12, -0.10, z0 - 0.02), (0.12, 0.15, z0 + 0.02), lambda x, y, z: smax(np.abs((np.hypot(x / r, (y - 0.022) / (r * 1.06)) - 1) * r) - 0.0070, np.abs(z - z0 + 0.10 * (y - 0.022)) - h, 0.003))
    c.add(A(0.0985, 1.5700, 0.0070), CORALLO, 0.0); c.add(A(0.1010, 1.5560, 0.0085), METALLO, 0.0); c.add(A(0.0940, 1.5430, 0.0060), GRIGIO, 0.0)
    for x in (-0.034, 0.0, 0.034): c.add(box((x, 0.022 + math.sqrt(max(0, 1 - (x / 0.101) ** 2)) * 0.1071 + 0.006, 1.5475), (0.0125, 0.0050, 0.0075), 0.002, rot(0, 0, -x * 500)), GRIGIO, 0.0)
    return grande(c)


def collare():
    def f(x, y, z):
        yc = 0.012 + (z - 1.500) * 0.18; k = np.clip((1.5500 - z) / 0.090, 0, 1); r = 0.0880 + 0.034 * k ** 1.6; return smax(np.abs((np.hypot(x / r, (y - yc) / (r * (1.04 - 0.20 * k))) - 1) * r) - 0.0045 - 0.0016 * np.sin(z * 2 * np.pi / 0.024), np.maximum(z - 1.5520, 1.4580 - z), 0.003)
    return Capo('collare', 'collo', 420, lambda x, y, z: (noise(x, y, z, 30, 6) - 0.5) * 0.0024, 0.8, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.40, 0.58), (c, p))[1]).add(custom((-0.16, -0.14, 1.45), (0.16, 0.16, 1.56), f), TUTA)


# ------------------------------------------------------------------ busto: imbragatura, cassetta, tubi, zaino
def cinghie():
    basso = lambda x, y, z: np.where(y > -0.02, np.abs((z - 1.2760) + 0.85 * (np.abs(x) - 0.0800)) * 0.762, np.abs(z - 1.170 - 0.55 * (0.20 - np.abs(x))) * 0.876)
    alto = lambda x, y, z: np.where(z > 1.36, np.abs(np.abs(x) - 0.0920 - 0.12 * np.maximum(1.46 - z, 0) * 0), 9)
    B = lambda x, y, z: smin(S(x, y, z), tela(x, y, z) - 0.004, 0.01)
    c = Capo('cinghie', 'busto', 760, lambda x, y, z: 0.0007 * np.sin((x + z) * 1600) * 0 + (noise(x, y, z, 60, 3) - 0.5) * 0.0008, 0.8, tinta=lambda x, y, z, c, p: (pitta(c, p, np.where(c[:, 0] < 0.12, np.abs(np.where(z > 1.36, np.abs(np.abs(x) - 0.0920), basso(x, y, z)) - 0.0145) - 0.0008, 9), METALLO, 0.0008), (c, p))[1], lod=1.0)
    c.add(guscio(0.0085, lambda x, y, z: smax(alto(x, y, z) - 0.0190, 1.365 - z, 0.002), B, 0.003, (-0.13, -0.16, 1.35), (0.13, 0.17, 1.56), -0.0010), GRIGIO)
    c.add(guscio(0.0080, lambda x, y, z: smax(basso(x, y, z) - 0.0150, np.maximum(0.070 - np.abs(x), np.where(y < -0.02, z - 1.30, -9)), 0.002), B, 0.003, (-0.25, -0.16, 1.12), (0.25, 0.18, 1.32), -0.0010), GRIGIO)
    for z0, h in ((1.4200, 0.0130), (1.4480, 0.0070)): y0 = davanti(B, 0.092, z0) + 0.0100; k = math.degrees(math.atan((davanti(B, 0.092, z0 + 0.01) - davanti(B, 0.092, z0 - 0.01)) / 0.02)); c.add(mir(box((0.092, y0, z0), (0.0230, 0.0045, h), 0.0025, rot(k))), METALLO, 0.0); c.add(mir(box((0.092, y0 + 0.003, z0), (0.0140, 0.0040, h * 0.55), 0.0015, rot(k))), GRIGIO, 0.0)
    return c


def cassetta():
    y, z0 = 0.1480, 1.3300; c = Capo('cassetta', 'r:chest', 760, None, 0.62, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.35, 0.60, 30), (c, p))[1], uv=1.2, lod=1.0, tieni=30)
    c.add(custom((-0.10, 0.10, 1.25), (0.10, 0.18, 1.40), lambda x, yy, z: smax(smax(np.maximum(np.abs(x) - 0.0840, np.abs(z - z0) - 0.0480), np.abs(yy - y + 0.004) - 0.0220, 0.007), (np.abs(x) + np.abs(z - z0)) * 0.707 - 0.0830, 0.004)), GUSCIO)
    f = y + 0.0180
    c.add(box((0, f - 0.001, z0), (0.0110, 0.0030, 0.0290), 0.002), GRIGIO, 0.0); c.add(box((0, f + 0.002, z0 + 0.010), (0.0060, 0.0030, 0.0060), 0.0015), METALLO, 0.0)
    for x, z, r in ((0.0480, 0.0180, 0.0165), (0.0480, -0.0220, 0.0100), (-0.0480, 0.0200, 0.0130)): c.add(disc((x, f + 0.001, z0 + z), r, 0.0040, 1, 0.002), GRIGIO, 0.0); c.add(disc((x, f + 0.006, z0 + z), r * 0.72, 0.0060, 1, 0.002), METALLO if r < 0.012 else GRIGIO, 0.0); c.add(box((x, f + 0.0115, z0 + z), (0.0016, 0.0018, r * 0.62), 0.0008, rot(0, 30, 0)), GUSCIO, 0.0)
    for i in range(2): c.add(box((-0.0480, f, z0 - 0.0140 - 0.0130 * i), (0.0160, 0.0028, 0.0048), 0.001), GRIGIO, 0.0)
    c.add(box((-0.0560, f + 0.0024, z0 - 0.0140), (0.0044, 0.0016, 0.0026), 0.0008), VERDE, 0.0); c.add(box((-0.0560, f + 0.0024, z0 - 0.0270), (0.0044, 0.0016, 0.0026), 0.0008), ROSSA, 0.0)
    for x in (-0.050, 0.050): c.add(box((x, y - 0.002, z0 + 0.0510), (0.0130, 0.0100, 0.0060), 0.003), GRIGIO, 0.0)
    c.add(mir(box((0.0560, y - 0.004, z0 - 0.0500), (0.0120, 0.0090, 0.0060), 0.002)), GRIGIO, 0.0)
    return c


TUBI = [[(0.0700, None, 1.2020), (0.1080, 0.1480, 1.1860), (0.1480, 0.1200, 1.1800), (0.1880, 0.0600, 1.1960), (0.1880, -0.0100, 1.2150), (0.1560, -0.0800, 1.2300), (0.1100, -0.1350, 1.2350)],
        [(0.0700, None, 1.1400), (0.1080, 0.1450, 1.1240), (0.1460, 0.1160, 1.1180), (0.1800, 0.0600, 1.1300), (0.1780, -0.0100, 1.1450), (0.1480, -0.0750, 1.1580), (0.1050, -0.1350, 1.1650)]]


def tubi():
    c = Capo('tubi', tronco, 1000, None, 0.6, uv=0.9, lod=0.9, tieni=40, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.3, 0.6, 40), (c, p))[1])
    for P in TUBI:
        y0 = davanti(S, P[0][0], P[0][2]); K = np.array([(P[0][0], y0 + 0.0240, P[0][2])] + P[1:], float)
        # curva morbida per i punti dati
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; from scipy.interpolate import CubicSpline
        q = np.linspace(0, s[-1], 26); C = CubicSpline(s, K)(q).astype(F)

        def tubo(x, y, z, C=C, q=q):
            best = np.full(np.broadcast(x, y, z).shape, 9.0, F); arc = np.zeros_like(best)
            for a, b, qa, qb in zip(C[:-1], C[1:], q[:-1], q[1:]):
                e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1] + (z - a[2]) * e[2]) / float(e @ e), 0, 1); dd = np.sqrt((x - a[0] - e[0] * t) ** 2 + (y - a[1] - e[1] * t) ** 2 + (z - a[2] - e[2] * t) ** 2); k = dd < best; best = np.where(k, dd, best); arc = np.where(k, qa + (qb - qa) * t, arc)
            return best - 0.0098 - 0.0013 * np.sin(arc * 2 * np.pi / 0.0095)
        c.add(mir((C.min(0) - 0.014, C.max(0) + 0.014, tubo)), GUSCIO, 0.001)
        x0, z = P[0][0], P[0][2]
        for s_ in (1, -1): st = BLU if (s_ < 0 and z > 1.17) else CORALLO; c.add(disc((x0 * s_, y0 + 0.0030, z), 0.0205, 0.0060, 1, 0.003), st, 0.0); c.add(disc((x0 * s_, y0 + 0.0100, z), 0.0145, 0.0080, 1, 0.003), GRIGIO, 0.0); c.add(cone((x0 * s_, y0 + 0.018, z), tuple(C[2] * V(s_, 1, 1)), 0.0128, 0.0118), GRIGIO, 0.001)
    return c


def zaino():
    y0, z0 = -0.1620, 1.2900; c = Capo('zaino', 'r:chest', 1300, None, 0.85, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.40, 0.58, 22), (c, p))[1], lod=1.4, tieni=40)

    def corpo(x, y, z):
        X = np.abs(x); return smax(smax(np.maximum(X - 0.1120, np.abs(z - z0) - 0.1880), np.abs(y - y0) - 0.0480, 0.010), np.maximum((X + np.abs(z - z0)) * 0.707 - 0.1880, (X + (y0 - y) * 1.0) * 0.707 - 0.0980), 0.006) + 0.0025 * np.exp(-((np.abs(X - 0.0540)) / 0.0018) ** 2) * (y < y0 - 0.02) + 0.0025 * np.exp(-(np.abs(z - z0 - 0.050) / 0.0018) ** 2) * (y < y0 - 0.02) * (X < 0.054)
    c.add(custom((-0.12, y0 - 0.055, z0 - 0.20), (0.12, y0 + 0.055, z0 + 0.20), corpo), GUSCIO)
    c.add(mir(cone((0.0880, y0 - 0.0400, z0 - 0.1050), (0.0880, y0 - 0.0400, z0 + 0.0900), 0.0300)), GUSCIO, 0.002)
    for z in (-0.075, 0.062): c.add(mir(disc((0.0880, y0 - 0.0400, z0 + z), 0.0325, 0.0080, 2, 0.002)), GRIGIO, 0.0)
    c.add(mir(cone((0.0880, y0 - 0.0400, z0 + 0.115), (0.0880, y0 - 0.0400, z0 + 0.138), 0.0085)), METALLO, 0.0); c.add(mir(disc((0.0880, y0 - 0.0400, z0 + 0.1370), 0.0160, 0.0045, 2, 0.002)), GRIGIO, 0.0)
    f = y0 - 0.0480
    c.add(box((0, f, z0 + 0.1650), (0.0300, 0.0060, 0.0090), 0.003), GRIGIO, 0.0); c.add(box((0, f, z0 - 0.1500), (0.0420, 0.0050, 0.0180), 0.004), GRIGIO, 0.0); c.add(box((-0.0260, f, z0 - 0.0100), (0.0130, 0.0040, 0.0280), 0.002), GRIGIO, 0.0)
    for z, s in ((0.004, ROSSA), (-0.010, VERDE), (-0.024, METALLO)): c.add(box((-0.0260, f - 0.004, z0 + z), (0.0055, 0.0022, 0.0042), 0.001), s, 0.0)
    for x in (-0.044, 0.044):
        for z in (0.140, 0.062, 0.036, -0.120): c.add(disc((x, f - 0.0005, z0 + z), 0.0034, 0.0018, 1, 0.0008), METALLO, 0.0)
    return c


def tasca():
    """Tascone sulla coscia destra e fermagli in vita: seguono la stoffa."""
    tx, tz = 0.1520, 0.7300; loc = lambda x, y, z: (lambda t, p, q: (np.arctan2(p, q) - 0.80) * 0.085)(*CO(x, y, z)); c = Capo('tasca', 'tela', 420, lambda x, y, z: (noise(x, y, z, 30, 6) - 0.5) * 0.0030, 0.8, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.42, 0.56, 24), (c, p))[1], lod=1.0, tieni=60)
    G = lambda x, y, z: tela(x, y, z) - 0.0040
    c.add(guscio(0.0150, lambda x, y, z: np.where(x > 0.02, smax(np.abs(loc(x, y, z)) - 0.0400, np.abs(z - tz) - 0.0560, 0.006), 9), G, 0.006, (0.05, -0.05, 0.66), (0.24, 0.17, 0.81), -0.0010), TUTA)
    c.add(guscio(0.0195, lambda x, y, z: np.where(x > 0.02, smax(np.abs(loc(x, y, z)) - 0.0430, np.abs(z - tz - 0.0420 - 0.10 * np.abs(loc(x, y, z))) - 0.0180, 0.004), 9), G, 0.003, (0.05, -0.05, 0.72), (0.24, 0.17, 0.81), -0.0120), TUTA, 0.001)
    y = davanti(G, 0.105, 1.045); c.add(mir(box((0.1050, y + 0.0060, 1.0450), (0.0140, 0.0050, 0.0180), 0.003, rot(0, 0, -22))), GRIGIO, 0.0); c.add(mir(box((0.1050, y + 0.0100, 1.0450), (0.0080, 0.0040, 0.0100), 0.002, rot(0, 0, -22))), METALLO, 0.0)
    return c


# ------------------------------------------------------------------ mani, polsi, stivali
def mani():
    G = soldier.gloves(); c = Capo('mani', 'mano', 2300, soldier.glove_disp, 0.62, braccia=2.4, uv=1.2, gabbia=0.005, lod=1.1, tinta=lambda x, y, z, c, p: (macchie(x, y, z, c, p, 0.40, 0.58, 40), (c, p))[1])
    M = {id(soldier.GLOVE): TUTA, id(soldier.PALM): GRIGIO, id(soldier.GUARD): GRIGIO}
    for sh, st, k in G.parts: c.parts.append((sh, M.get(id(st), GRIGIO), k))
    c.cuts = G.cuts; c.add(mir(box(hp(0.0440, 0.0000, 0.0150), (0.0240, 0.0290, 0.0040), 0.0032, HR)), GRIGIO, 0.001); return c


def polsi():
    A = lambda x, y, z: AV(np.abs(x), y, z); r = lambda x, y, z: (lambda t, p, q: (t, np.hypot(p, q)))(*A(x, y, z)); c = Capo('polsi', 'r:foreM*', 420, None, 0.62, braccia=3.0, lod=1.0, tieni=40)
    anello = lambda t0, h, R, s: custom((0.40, -0.06, 0.95), (0.58, 0.07, 1.16), lambda x, y, z: (lambda t, q: smax(np.abs(q - R) - s, np.abs(t - t0) - h, 0.002))(*r(x, y, z)))
    c.add(mir(anello(0.2160, 0.0120, 0.0385, 0.0050)), GRIGIO); c.add(mir(anello(0.2160, 0.0045, 0.0410, 0.0045)), METALLO, 0.0); c.add(mir(AV.box((0.2160, 0.0, 0.0440), (0.0100, 0.0130, 0.0040), 0.002)), GRIGIO, 0.0)
    # pannello sull'avambraccio sinistro
    for h, s, b in (((0.0290, 0.0060, 0.0190), GUSCIO, 0.0480), ((0.0200, 0.0030, 0.0120), GRIGIO, 0.0540), ((0.0120, 0.0020, 0.0070), Stile((0.05, 0.36, 0.62), 0.2, 0.0, luce=1.0), 0.0565)): c.add(flip(AV.box((0.1480, b, 0.0060), h, min(h) * 0.6)), s, 0.0)
    return c


def stivali():
    ax, ay = AN[0], AN[1]; B = soldier.boots(); M = {id(soldier.LEATH): TUTA, id(soldier.BLACK): GRIGIO, id(soldier.SOLE): GOMMA}

    def tinta(x, y, z, col, prm):
        X = np.abs(x); k = z > 0.030; pitta(col, prm, np.where(k, np.maximum(0.1040 - y + 0.25 * (z - 0.05), z - 0.090), 9), GRIGIO); pitta(col, prm, np.where(k, np.maximum(y + 0.052 - 0.10 * (z - 0.09), z - 0.112 - 0.35 * np.maximum(-0.06 - y, 0)), 9), GRIGIO)
        pitta(col, prm, np.where(z > 0.10, np.abs(z - 0.2000 - 0.05 * (y - ay)) - 0.0085, 9), GRIGIO); pitta(col, prm, np.where((z > 0.05) & (y > -0.05), np.abs(z - 0.1180 + 0.62 * (y - 0.020)) * 0.85 - 0.0090, 9), GRIGIO); macchie(x, y, z, col, prm, 0.55, 0.52, 26); return col, prm

    def d(x, y, z):
        n = noise(x, y, z, 26, 4); return (n - 0.5) * 0.0036 * (z > 0.03) + 0.0024 * (np.abs(z - 0.2000 - 0.05 * (y - ay)) < 0.0085) * (z > 0.1) + 0.0024 * (np.abs(z - 0.1180 + 0.62 * (y - 0.020)) * 0.85 < 0.0090) * (z > 0.05) * (y > -0.05)
    c = Capo('stivali', 'stivale', 1150, d, 0.8, tinta=tinta, lod=1.4)
    for sh, st, k in B.parts:
        if id(st) in M: c.parts.append((sh, M[id(st)], k))
    c.add(mir(cone((ax, ay - 0.002, 0.2380), (ax, ay - 0.002, 0.2280), 0.0590)), GRIGIO, 0.002)
    c.add(mir(box((ax + 0.0400, 0.030, 0.1080), (0.0060, 0.0130, 0.0100), 0.002, rot(-30, 0, -12))), METALLO, 0.0); c.add(mir(box((ax + 0.0200, ay + 0.0520, 0.2020), (0.0110, 0.0040, 0.0110), 0.002, rot(0, 0, -20))), METALLO, 0.0)
    return c


def capi():
    return [tuta(), casco(), collare(), cinghie(), cassetta(), tubi(), zaino(), tasca(), polsi(), mani(), stivali(),
            cristalli('cristalli_spalla', 'r:shl*', P_SP, N_SP, [(0.10, 0.0, 0.098, 0.0125), (-0.65, 0.15, 0.066, 0.0095), (0.75, 0.10, 0.060, 0.0090), (-0.15, -0.70, 0.056, 0.0088), (0.45, -0.75, 0.042, 0.0072), (-0.85, -0.55, 0.040, 0.0070), (0.30, 0.70, 0.050, 0.0078)]),
            cristalli('cristalli_coscia', 'r:thigh*', P_CO, N_CO, [(0.45, 0.60, 0.078, 0.0110), (-0.35, 0.65, 0.058, 0.0090), (0.95, 0.05, 0.056, 0.0085), (-0.85, 0.05, 0.044, 0.0075), (0.10, -0.60, 0.046, 0.0078), (0.65, -0.60, 0.038, 0.0065), (0.0, 0.05, 0.050, 0.0095)])]


def nascosta(w):
    """Tuta sempre coperta: dietro lo zaino e dentro gli stivali."""
    x, y, z = w.T.astype(F); return (y < -0.075) & (np.abs(x) < 0.080) & (z > 1.14) & (z < 1.42)
