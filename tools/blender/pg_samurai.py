"""Samurai futuristica: maschera di volpe in porcellana, corazza nera laccata riparata con oro acceso, tuta indaco a onde."""
from personaggi import *

LACCA = Stile((0.036, 0.037, 0.041), 0.34, 0.30, usura=0.5)
LACCA2 = Stile((0.018, 0.018, 0.021), 0.50, 0.15, usura=0.5)
INDACO = Stile((0.034, 0.038, 0.092), 0.80, 0.0, weave=0.5)
ONDA = Stile((0.066, 0.074, 0.150), 0.72, 0.0, weave=0.4)
GRIGIO = Stile((0.22, 0.23, 0.26), 0.80, 0.0, weave=0.5)
ROSSO = Stile((0.300, 0.018, 0.030), 0.72, 0.0, weave=0.6)
PORCELLANA = Stile((0.80, 0.775, 0.72), 0.20, 0.0, usura=0.10)
SEGNO = Stile((0.33, 0.014, 0.018), 0.30, 0.0)
SCURO = Stile((0.012, 0.010, 0.012), 0.45, 0.0)
OCCHIO = Stile((1.0, 0.36, 0.035), 0.30, 0.0, luce=1.0)
PUPILLA = Stile((1.0, 0.70, 0.22), 0.30, 0.0, luce=1.0)
BRUNO = Stile((0.150, 0.008, 0.012), 0.40, 0.0)
ORO = Stile((1.0, 0.45, 0.055), 0.30, 0.0, luce=1.0)
OTTONE = Stile((0.62, 0.40, 0.13), 0.30, 0.95, usura=0.2)
CORDA = Stile((0.56, 0.50, 0.40), 0.88, 0.0, weave=0.7)
CARTA = Stile((0.74, 0.68, 0.55), 0.85, 0.0)
CUOIO = Stile((0.075, 0.048, 0.038), 0.62, 0.0, weave=0.15, usura=0.15)
SUOLA = Stile((0.115, 0.080, 0.050), 0.90, 0.0, weave=0.6)
TO = Asse((0, 0, 1.50), (0, 0, 1.00))
nz = lambda x, y, z: (noise(x, y, z, 60, 3) - 0.5) * 0.0005


def vestito(x, y, z):
    """Tuta: aderente sul busto e sotto le piastre, morbida su cosce e braccia."""
    X = np.abs(x); a, b = campo('donna')(x, y, z), campo('tela')(x, y, z); t = BR(X, y, z)[0]
    k = 0.75 * step(z, 0.545, 0.60) * step(z, 0.93, 0.84) * (X < 0.30) + 0.50 * step(t, 0.06, 0.12) * step(t, 0.30, 0.25) * (z > 1.05) * (X > 0.2)
    d = a * (1 - k) + b * k - 0.0055
    d = smax(d, np.where((z > 1.02) & (X < 0.22), BASE(x, y, z) + 0.0030 - 1.6 * np.maximum(piastra(x, y, z), 0), -1.0), 0.006)
    ts = ST(X, y, z)[0]; d = smax(d, np.where((ts > 0.02) & (z < 0.50), SB(X, y, z) + 0.0030 - 1.5 * np.maximum(0.075 - ts, 0), -1.0), 0.006)
    return smax(d, np.where((z > 0.80) & (z < 1.075) & (X < 0.27), gonna(x, y, z)[0] + 0.0120 - 0.10 * np.maximum(0.86 - z, 0), -1.0), 0.010)


def arco(x, y, z):
    """Coordinate (giro, altezza) per stendere un disegno su braccia e gambe."""
    X = np.abs(x); t, p, q = BR(X, y, z); tg, pg, qg = CO(X, y, z); br = (z > 0.95) & (X > 0.19)
    return np.where(br, np.arctan2(q, p) * 0.055, np.arctan2(pg, qg) * 0.080), np.where(br, -t, z)


def tuta():
    def tinta(x, y, z, col, prm):
        u, v = arco(x, y, z); pitta(col, prm, onde(u, v, 0.024) - 0.0010, ONDA, 0.0012)
        X = np.abs(x); t = BR(X, y, z)[0]; ta = AV(X, y, z)[0]
        pitta(col, prm, np.where((X > 0.2) & (z > 1.0), np.abs(t - 0.185) - 0.0065, 9), ROSSO)       # legacci: braccio, polso, coscia
        pitta(col, prm, np.where((X > 0.3) & (z > 0.8), np.abs(ta - 0.205) - 0.0055, 9), ROSSO)
        pitta(col, prm, np.where(X < 0.3, np.abs(z - 0.655 - 0.10 * (X - 0.11)) - 0.0070, 9), ROSSO)
        return col, prm

    def d(x, y, z):
        X = np.abs(x); t = BR(X, y, z)[0]; n = noise(x, y, z, 24, 3)
        return (n - 0.5) * 0.0030 * (X < 0.9) - 0.0030 * np.exp(-((t - 0.185) / 0.010) ** 2) * (X > 0.2) * (z > 1.0) - 0.0030 * np.exp(-((z - 0.655 - 0.10 * (X - 0.11)) / 0.011) ** 2) * (X < 0.3)
    c = Capo('tuta', 'tela', 0, d, 0.85, braccia=1, tinta=tinta, gabbia=0.012)
    c.add((V(-0.60, -0.24, 0.10), V(0.60, 0.24, 1.60), lambda x, y, z: smax(smax(vestito(x, y, z), np.maximum(np.where((y > 0.0) & (np.abs(x) < 0.09), z - 1.414 - 1.42 * np.abs(x), z - 1.500), 0.135 - z), 0.003), np.where(z > 0.70, AV(np.abs(x), y, z)[0] - 0.232, -1.0), 0.003)), INDACO)
    return c


CORAZZA = curva((0.030, 0, 0.004, 0.118, 0.080), (0.08, 0, 0.012, 0.142, 0.096), (0.13, 0, 0.022, 0.154, 0.108), (0.19, 0, 0.030, 0.156, 0.112), (0.245, 0, 0.034, 0.146, 0.104), (0.32, 0, 0.038, 0.129, 0.094), (0.40, 0, 0.038, 0.130, 0.094), (0.44, 0, 0.036, 0.140, 0.100))
BASE = TO.cil(0.030, 0.440, CORAZZA, 0.004, 2.25)[2]


def piastra(x, y, z):
    """Contorno della corazza: scollo, giro delle braccia, vita. Negativo dentro."""
    ascelle = 0.0700 - np.sqrt(((np.abs(x) - SH[0]) / 0.92) ** 2 + (y - 0.004) ** 2 + ((z - 1.425) / 1.12) ** 2)
    return smax(smax(np.maximum(z - 1.432, 1.082 - z), ascelle, 0.010), np.where(z > 1.36, 0.072 - np.hypot(x, y - 0.006 - 0.25 * (z - 1.45)), -1.0), 0.006)


def crepe(x, z):
    """Crepe d'oro sul davanti: (x, z) con spessore che cala verso le punte."""
    R = [([(0.004, 1.335), (-0.022, 1.362), (-0.046, 1.372), (-0.070, 1.398), (-0.104, 1.410)], 0.0030, 0.0008), ([(0.004, 1.335), (0.026, 1.358), (0.040, 1.384), (0.064, 1.400), (0.080, 1.436)], 0.0030, 0.0008),
         ([(0.004, 1.335), (0.002, 1.306), (-0.012, 1.286), (-0.010, 1.248)], 0.0028, 0.0010), ([(0.002, 1.306), (0.034, 1.300), (0.060, 1.312), (0.092, 1.300), (0.128, 1.316)], 0.0020, 0.0007), ([(-0.012, 1.286), (-0.040, 1.280), (-0.066, 1.256), (-0.100, 1.262)], 0.0020, 0.0007),
         ([(-0.046, 1.372), (-0.052, 1.344), (-0.082, 1.330)], 0.0014, 0.0006), ([(0.040, 1.384), (0.024, 1.402), (0.028, 1.430)], 0.0014, 0.0006), ([(0.060, 1.312), (0.070, 1.286)], 0.0012, 0.0005),
         ([(0.058, 1.226), (0.066, 1.194), (0.054, 1.166), (0.072, 1.136), (0.066, 1.100)], 0.0024, 0.0008), ([(0.066, 1.194), (0.094, 1.180), (0.112, 1.190)], 0.0014, 0.0006), ([(-0.072, 1.222), (-0.060, 1.186), (-0.080, 1.156), (-0.068, 1.120)], 0.0024, 0.0008), ([(-0.060, 1.186), (-0.034, 1.172), (-0.020, 1.180)], 0.0014, 0.0006), ([(-0.080, 1.156), (-0.104, 1.148)], 0.0012, 0.0005)]
    n = (noise(x, x * 0, z, 90, 5) - 0.5) * 0.006; return np.min([tratto(x + n, z + n, p, a * 0.85, b * 0.85) for p, a, b in R], axis=0)


def petto():
    ve = lambda x, z: z - 0.22 * np.abs(x)   # le lame dell'addome scendono a V

    def spessore(x, y, z):
        q = np.where(y > 0.02, ve(x, z), z); r = np.clip((1.238 - q) / 0.052, 0, 2.999); f = r - np.floor(r)
        return np.where(q > 1.238, 0.0135, 0.0040 + 0.0055 * f)

    def tinta(x, y, z, col, prm):
        pitta(col, prm, np.where(y > 0.03, crepe(x, z), 9), ORO, 0.0009)
        di = np.where(y < -0.02, np.min([tratto(x, z, p, 0.0010, 0.0005) for p in ([(0.02, 1.13), (0.05, 1.15), (0.06, 1.19)], [(-0.07, 1.12), (-0.04, 1.15)], [(0.09, 1.40), (0.06, 1.37)])], axis=0), 9); pitta(col, prm, di, ORO, 0.0009)
        return col, prm
    c = Capo('petto', 'busto', 1150, lambda x, y, z: nz(x, y, z) - 0.0022 * np.exp(-((np.hypot(x / 0.074, (z - 1.418) / 0.030) - 1) * 0.040 / 0.004) ** 2) * (z < 1.45) * (y > 0.04), 0.62, tinta=tinta, uv=1.15)
    lo, hi = (-0.20, -0.14, 1.04), (0.20, 0.19, 1.48)
    c.add(guscio(spessore, piastra, BASE, 0.004, lo, hi, 0.004), LACCA)
    # bordo inferiore e fascia
    c.add(guscio(0.0120, lambda x, y, z: np.abs(z - 1.0880) - 0.0065, BASE, 0.004, lo, hi, 0.004), LACCA2)
    # allacciature sui fianchi
    for z in (1.145, 1.185, 1.255, 1.290): c.add(mir(custom((0.08, -0.05, z - 0.02), (0.20, 0.10, z + 0.02), lambda x, y, zz, z=z: smax(np.abs(BASE(x, y, zz) - 0.0125) - 0.0028, np.maximum(np.abs(zz - z) - 0.0042, np.abs(y - 0.022) - 0.020), 0.002))), ROSSO)
    # spallacci con cordoni e fibbie
    D = lambda x, y, z: campo('donna')(x, y, z)
    c.add(guscio(0.0150, lambda x, y, z: smax(np.abs(np.abs(x) - 0.088) - 0.0200, 1.405 - z, 0.004), D, 0.004, (-0.13, -0.13, 1.40), (0.13, 0.14, 1.54), 0.004), LACCA)
    for s in (-0.0085, 0.0085): c.add(guscio(0.0205, lambda x, y, z, s=s: smax(np.abs(np.abs(x) - 0.088 - s) - 0.0048, np.maximum(1.395 - z, z - 1.492), 0.002), D, 0.004, (-0.13, -0.13, 1.39), (0.13, 0.14, 1.52), 0.004), ROSSO)
    for z0 in (1.468,): c.add(guscio(0.0225, lambda x, y, z: smax(np.abs(np.abs(x) - 0.088) - 0.0210, np.abs(z - 1.4705) - 0.0055, 0.002), D, 0.003, (-0.13, -0.13, 1.44), (0.13, 0.14, 1.50), 0.004), LACCA2)
    return c


def bavero():
    """Collo del kimono incrociato davanti, orlo chiaro, collo nero a costine."""
    def tinta(x, y, z, col, prm):
        X = np.abs(x); lin = z - (1.424 + 1.42 * X); pitta(col, prm, np.where((y > 0.02) & (X < 0.07), np.abs(lin - 0.0000) - 0.0050, 9), GRIGIO); pitta(col, prm, np.where((y <= 0.02) | (X >= 0.056), np.abs(z - 1.5265 - 0.02 * (y < 0)) - 0.0030, 9), GRIGIO); return col, prm
    c = Capo('bavero', 'collo', 760, lambda x, y, z: nz(x, y, z) + 0.0016 * np.sin(z * 2 * np.pi / 0.0100) * (np.hypot(x, y - 0.014) < 0.0515), 0.8, tinta=tinta)
    col_ = lambda x, y, z: soldier.collo(x, y, z, 0.0600 + 0.10 * np.maximum(1.50 - z, 0))
    c.add(guscio(0.0085, lambda x, y, z: smax(np.where(y > 0.006, np.abs(z - 1.4100 - 1.42 * np.abs(x)) - 0.0190, -1.0), np.maximum(z - 1.528 - 0.02 * (y < 0), 1.44 - z), 0.004), lambda x, y, z: np.minimum(col_(x, y, z), campo('donna')(x, y, z)), 0.005, (-0.15, -0.12, 1.42), (0.15, 0.15, 1.56), 0.010), INDACO)
    c.add(cone((0, -0.002, 1.440), (0, 0.022, 1.600), 0.0520, 0.0490), LACCA2)
    return c


# --- testa
def morbida(pts, n=5):
    """Punti di una curva morbida (Catmull-Rom) che passa per quelli dati."""
    P = np.array(pts, F); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = [P[0]]
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.linspace(0, 1, n + 1)[1:]: out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out, F)


def pennello(u, v, pts, w, p=0.75, m=0.45):
    """Pennellata: distanza da una curva che nasce e muore a punta ed e' piu' larga a m della lunghezza."""
    P = morbida(pts); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s /= s[-1]; best = np.full(np.shape(u), 9.0, F)
    for a, b, sa, sb in zip(P[:-1], P[1:], s[:-1], s[1:]):
        e = b - a; t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / max(float(e @ e), 1e-12), 0, 1); k = sa + (sb - sa) * t; k = np.where(k < m, k / m, (1 - k) / (1 - m))
        best = np.minimum(best, np.hypot(u - a[0] - e[0] * t, v - a[1] - e[1] * t) - w * np.clip(k, 0, 1) ** p)
    return best


BOCCA = [(0.0, 1.5985), (0.0090, 1.5915), (0.0230, 1.5880), (0.0365, 1.5970), (0.0450, 1.6135), (0.0560, 1.6235), (0.0700, 1.6275), (0.0900, 1.6290)]
CIGLIO = [(0.0750, 1.7100), (0.0610, 1.6950), (0.0430, 1.6845), (0.0275, 1.6700), (0.0165, 1.6400)]


def sotto(X, z):
    """Quanto un punto (|x|, z) sta sotto la linea della bocca."""
    P = morbida(BOCCA); return np.interp(X, P[:, 0], P[:, 1]) - z


def taglio(X, z, g=0.0):
    """Taglio dell'occhio: mandorla inclinata, bassa verso il naso; g la allarga."""
    a = math.radians(40); u, v = X - 0.0425, z - 1.6705; u, v = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
    return np.maximum(np.hypot(u, v + 0.0440) - 0.0532, np.hypot(u, v - 0.0470) - 0.0550) - g


def maschera(x, y, z):
    X = np.abs(x)
    d = ell((0, 0.030, 1.6820), (0.0830, 0.0810, 0.0980))[2](x, y, z)                                          # fronte e guance
    g = smin(ell((0, 0.0440, 1.6210), (0.0680, 0.0640, 0.0590))[2](x, y, z), ell((0, 0.0850, 1.5800), (0.0300, 0.0290, 0.0190))[2](x, y, z), 0.026)   # mandibola a punta
    d = smin(d, g, 0.012)
    d = smin(d, cone((0, 0.0880, 1.6760), (0, 0.1190, 1.6140), 0.0185, 0.0140)[2](x, y, z), 0.030)               # canna del naso
    d = smin(d, ell((0.0130, 0.1000, 1.6050), (0.0240, 0.0250, 0.0165))[2](X, y, z), 0.022)                      # muso
    k = step(y, 0.040, 0.066); s = sotto(X, z); t = taglio(X, z); P = morbida(CIGLIO); q = np.min([np.hypot(X - a, z - b - 0.0040) for a, b in P], axis=0)
    h = 0.0050 * np.exp(-(q / 0.0070) ** 2) - 0.0046 * step(-t, -0.0035, 0.0065) - 0.0036 * step(s, -0.0002, 0.0018)   # arcata, orbita, mandibola incassata
    h += 0.0030 * np.exp(-((X - 0.0580) / 0.0150) ** 2 - ((z - 1.6440) / 0.0090) ** 2) - 0.0022 * np.exp(-((X - 0.0300) / 0.0100) ** 2 - ((z - 1.6330) / 0.0130) ** 2)   # zigomo, incavo accanto al naso
    return d - h * k


def segni(x, z):
    """Pittura della maschera: (|x|, z) visti da davanti. Rosso, linea della bocca, taglio dell'occhio, iride."""
    X = np.abs(x); u = np.where(z > 1.7310, (1.7560 - z) / 0.0250, (z - 1.6860) / 0.0450); e = np.where(z > 1.7310, 1.25, 1.7)
    rombo = np.where((u > 0) & (u <= 1), X - 0.0108 * np.clip(u, 0, 1) ** e, 9.0)
    rosso = [rombo, pennello(X, z, CIGLIO, 0.0052, 0.6, 0.35), pennello(X, z, [(0.0715, 1.7010), (0.0650, 1.6805), (0.0480, 1.6630), (0.0205, 1.6480)], 0.0034, 0.6), taglio(X, z, 0.0022),
             pennello(X, z, [(0.0375, 1.7230), (0.0345, 1.7080), (0.0240, 1.7010), (0.0155, 1.6850)], 0.0046), pennello(X, z, [(0.0255, 1.7240), (0.0225, 1.7150), (0.0185, 1.7100)], 0.0017),
             pennello(X, z, [(0.0815, 1.6810), (0.0720, 1.6610), (0.0570, 1.6500), (0.0380, 1.6350)], 0.0040), pennello(X, z, [(0.0800, 1.6600), (0.0700, 1.6460), (0.0580, 1.6400)], 0.0022)]
    P = morbida(BOCCA); bocca = np.minimum(tratto(X, z, P, 0.0011, 0.0013), tratto(X, z, [(0.0, 1.6120), (0.0, 1.5985)], 0.0011))
    a = math.radians(24); p, q = X - 0.0400, z - 1.6685; p, q = p * math.cos(a) + q * math.sin(a), -p * math.sin(a) + q * math.cos(a)
    t = taglio(X, z); return np.min(rosso, axis=0), bocca, t, np.maximum((np.hypot(p / 0.0112, q / 0.0068) - 1) * 0.0080, t + 0.0010)


def orecchio(x, y, z):
    X = np.abs(x); a, b = V(0.0500, 0.0330, 1.7350), V(0.0630, 0.0230, 1.8520); d = b - a; L = float(np.linalg.norm(d)); d = d / L
    u = V(0.94, -0.34, 0.0); u = u - d * float(u @ d); u /= np.linalg.norm(u); w = np.cross(u, d); w = w if w[1] > 0 else -w
    px, py, pz = X - a[0], y - a[1], z - a[2]; t = (px * d[0] + py * d[1] + pz * d[2]) / L; p = px * u[0] + py * u[1] + pz * u[2]; q = px * w[0] + py * w[1] + pz * w[2]
    return t, p, q, 0.0345 * np.clip(1 - t, 0, 1) ** np.where(p > 0, 0.56, 0.80)


def testa():
    def tinta(x, y, z, col, prm):
        m = (np.abs(maschera(x, y, z)) < 0.004) & (y > 0.040) & (col[:, 0] > 0.3); r, b, o, i = segni(x, z); k = lambda d: np.where(m, d, 9)
        pitta(col, prm, k(r), SEGNO, 0.0007); pitta(col, prm, k(b), SEGNO, 0.0007); pitta(col, prm, k(o), SCURO, 0.0009); pitta(col, prm, k(i), OCCHIO, 0.0016); pitta(col, prm, k(i + 0.0048), PUPILLA, 0.0022)
        t, p, q, w = orecchio(x, y, z); n = (z > 1.735) & (q > -0.004 - 8.0 * p * p) & (q + 8.0 * p * p < 0.0088) & (col[:, 0] > 0.3); f = np.maximum(np.abs(p) - (w - 0.0072), 0.10 - t); pitta(col, prm, np.where(n, f, 9), SEGNO)
        pitta(col, prm, np.where(n & (f < 0), np.abs((t * 0.118 + 9.0 * p * p) % 0.0085 - 0.0042) - 0.0011, 9), BRUNO)
        return col, prm
    c = Capo('testa', 'r:head', 3300, lambda x, y, z: nz(x, y, z) * 0.4, 0.46, tinta=tinta, uv=2.4, lod=1.8)
    lo, hi = (-0.11, -0.02, 1.53), (0.11, 0.19, 1.80)
    # elmo: calotta con cresta, dischi, falda a tre lame
    e = ell((0, -0.004, 1.682), (0.0900, 0.1060, 0.0960))[2]
    c.add(custom((-0.11, -0.13, 1.60), (0.11, 0.06, 1.80), lambda x, y, z: smax(e(x, y, z) - 0.0022 * np.exp(-(x / 0.007) ** 2) - 0.0016 * np.exp(-((np.abs(x) - 0.052) / 0.004) ** 2), y - 0.050, 0.004)), LACCA)
    c.add(custom((-0.12, -0.02, 1.60), (0.12, 0.09, 1.81), lambda x, y, z: smax(np.abs(ell((0, 0.010, 1.680), (0.0880, 0.1400, 0.1010))[2](x, y, z)) - 0.0055, np.abs(y - 0.034) - 0.0120, 0.003)), LACCA2)

    def falda(x, y, z):
        r = np.clip((1.660 - z) / 0.036, 0, 2.999); f = r - np.floor(r); k = np.clip((1.660 - z) / 0.110, 0, 1.2); a, b = 0.0940 + 0.034 * k, 0.1100 + 0.032 * k
        d = (np.hypot(x / a, (y + 0.004) / b) - 1) * (a + b) / 2
        return smax(np.maximum(d - 0.0026 - 0.0060 * f, -0.0040 - d), np.maximum(np.maximum(z - 1.664, 1.552 - z), y - 0.030 + 0.25 * (1.66 - z)), 0.002)
    c.add(custom((-0.15, -0.16, 1.54), (0.15, 0.05, 1.67), falda), LACCA)
    # legature rosse della falda
    for i in range(3):
        for th in (0, 26, 52, 78):
            z = 1.6435 - i * 0.036; k = (1.660 - z) / 0.110; a, b = 0.0940 + 0.034 * k + 0.005, 0.1100 + 0.032 * k + 0.005; t = math.radians(th); q = (a * math.sin(t), -0.004 - b * math.cos(t), z)
            c.add(mir(box(q, (0.0040, 0.0030, 0.0085), 0.0016, rot(-14, 0, 0) if th < 45 else rot(0, -14, 0))), ROSSO)
    c.add(mir(disc((0.0930, 0.012, 1.676), 0.0260, 0.0110, 0, 0.004)), LACCA); c.add(mir(disc((0.1010, 0.012, 1.676), 0.0170, 0.0060, 0, 0.003)), LACCA2)
    # sottogola nero e guscio della mandibola, poi la maschera e il naso
    c.add(ell((0, 0.020, 1.600), (0.0660, 0.0720, 0.0560)), SCURO)
    c.add(custom((-0.09, -0.03, 1.54), (0.09, 0.12, 1.69), lambda x, y, z: smax(smin(ell((0, 0.0360, 1.6180), (0.0725, 0.0640, 0.0640))[2](x, y, z), ell((0, 0.0720, 1.5730), (0.0310, 0.0300, 0.0205))[2](x, y, z), 0.020), y - 0.0560 - 0.95 * np.maximum(1.5950 - z, 0) + 0.25 * np.maximum(z - 1.6250, 0), 0.0025)), LACCA)
    c.add(custom(lo, hi, lambda x, y, z: smax(maschera(x, y, z), np.maximum(0.034 - y + 0.62 * np.maximum(1.6280 - z, 0), 1.5590 - z), 0.003)), PORCELLANA)
    c.add(custom((-0.02, 0.10, 1.60), (0.02, 0.16, 1.63), lambda x, y, z: smax(maschera(x, y, z) - 0.0024, np.maximum(np.maximum(np.abs(x) - 0.0125 + 0.95 * np.maximum(1.6195 - z, 0), z - 1.6215), 1.6085 - z), 0.0022)), SEGNO, 0.0)

    def orecchia(x, y, z):
        t, p, q, w = orecchio(x, y, z); return smax(smax(np.abs(p) - w, np.maximum(-t, t - 1) * 0.12, 0.003), np.abs(q + 8.0 * p * p + 0.0030 * step(np.abs(p), w - 0.0060, w - 0.0095) * step(t, 0.10, 0.16) * step(w, 0.0110, 0.0190) * (q > -0.002)) - 0.0075 * np.clip(1.15 - t, 0.3, 1), 0.003)
    c.add(custom((-0.12, -0.03, 1.72), (0.12, 0.07, 1.88), orecchia), PORCELLANA, 0.010)
    return c


# --- vita
def corda():
    cy, a, b, z0 = 0.036, 0.1480, 0.1110, 1.0700
    def anello(x, y, z):
        th = np.arctan2(x / a, (y - cy) / b); r = np.hypot(x / a, (y - cy) / b); p = (r - 1) * (a + b) / 2; q = z - z0 + 0.006 * np.cos(th)
        return np.min([np.hypot(p - 0.0082 * np.cos(th * 13 + f), q - 0.0082 * np.sin(th * 13 + f)) for f in (0, 2.0944, 4.1888)], axis=0) - 0.0100
    c = Capo('corda', 'cintura', 1000, lambda x, y, z: nz(x, y, z) * 1.5, 0.75, uv=1.0, lod=1.0)
    c.add(custom((-0.18, -0.10, 1.03), (0.18, 0.17, 1.11), anello), CORDA)
    for a_, b_, r in (((-0.030, 0.158, 1.074), (0.030, 0.160, 1.060), 0.0135), ((0.028, 0.160, 1.078), (-0.026, 0.164, 1.056), 0.0125), ((0.0, 0.166, 1.082), (0.0, 0.170, 1.046), 0.0115)): c.add(cone(a_, b_, r), CORDA, 0.002)
    return c


def per_gamba(v, put, W):
    """Ogni pannello segue la sua coscia: niente stoffa tirata tra le due gambe."""
    z = v[:, 2]; a, b = step(z, 1.030, 0.985), step(z, 0.985, 0.915); put('hips', 1 - a); put('gro*', a * (1 - b)); put('thigh*', a * b)


def carte():
    c = Capo('carte', per_gamba, 160, None, 0.8, lod=1)
    for i in range(4): c.add(mir(box((0.034 + 0.011 * (i % 2) + 0.004 * i, 0.158 + 0.0042 * i, 1.028 - i * 0.0290), (0.0125, 0.0024, 0.0185), 0.0015, rot(-6, 24 if i % 2 else -10, 0))), CARTA)
    return c


def scosto(t, z): return 0.013 * np.clip(-np.cos(t) * 1.3, 0, 1) * step(np.asarray(z, F), 1.010, 0.930)   # dietro le falde girano larghe, se no la coscia le buca camminando


def gonna(x, y, z):
    """Distanza dalla campana su cui stanno le falde, e giro in metri."""
    k = np.clip((1.052 - z) / 0.25, -0.1, 1.2); a, b, c = 0.1560 + 0.064 * k, 0.1170 + 0.046 * k, 0.032 - 0.022 * k
    t = np.arctan2(x / a, (y - c) / b); return (np.hypot(x / a, (y - c) / b) - 1) * (a + b) / 2 - scosto(t, z), t * (a + b) / 2, np.pi * (a + b) / 2


def falde_leggere(H=0.0520, Z0=1.0300):
    """Il modello leggero delle falde si costruisce a mano: scaglie cosi' sottili si spezzano se ridotte in automatico."""
    V_, T = [], []

    def p(u, z, d):
        k = min(max((1.052 - z) / 0.25, -0.1), 1.2); a, b, c = 0.1560 + 0.064 * k, 0.1170 + 0.046 * k, 0.032 - 0.022 * k
        t = 2 * u / (a + b); q = 1 + 2 * (d + float(scosto(t, z))) / (a + b); return (a * q * np.sin(t), c + b * q * np.cos(t), z)

    def foglio(righe):
        """Striscia di quadrilateri da una griglia di punti: vertici suoi, quindi spigoli netti."""
        n, m, o = len(righe), len(righe[0]), len(V_); V_.extend(q for g in righe for q in g)
        for i in range(n - 1):
            for j in range(m - 1): a, b, c, d = o + i * m + j, o + i * m + j + 1, o + (i + 1) * m + j + 1, o + (i + 1) * m + j; T.extend(((a, c, d), (a, b, c)))
    mezzo = lambda z: np.pi * (0.273 + 0.110 * min(max((1.052 - z) / 0.25, -0.1), 1.2)) / 2
    for verso in (1, -1):
        for u0, u1, giro, fondo, su in ((lambda z: 0.0034, lambda z: 0.0940, 0, 0.800, 0.0040), (lambda z: mezzo(z) / 2 - 0.0480, lambda z: mezzo(z) / 2 + 0.0760, 0, 0.812, -0.0005), (lambda z: mezzo(z) - 0.0980, lambda z: mezzo(z) - 0.0034, 0, 0.800, 0.0040)):
            quote = [Z0 - H * i for i in range(4)] + [fondo]; U = np.linspace(0, 1, 5)
            riga = lambda z, d: [p(verso * (u0(z) * (1 - q) + u1(z) * q), z, d) for q in (U if verso > 0 else U[::-1])]
            for a, b in zip(quote, quote[1:]):
                f = 0.0070 * min(1, (a - b) / H); foglio([riga(a, su), riga(b, su + f)]); foglio([riga(b, su + f), riga(b, -0.0040)])
                for e in (0, -1): g = [[riga(a, -0.0040)[e], riga(a, su)[e]], [riga(b, -0.0040)[e], riga(b, su + f)[e]]]; foglio(g if e == 0 else [q[::-1] for q in g])
            foglio([riga(quote[0], -0.0040), riga(quote[0], su)]); foglio([riga(q, -0.0040)[::-1] for q in (quote[0], quote[2], quote[-1])])
    giro = np.linspace(-1, 1, 33); foglio([[p(mezzo(z) * q, z, d) for q in giro] for z, d in ((1.062, -0.0020), (1.020, -0.0020), (0.985, -0.0020), (0.985, -0.0100))])
    return np.array(V_, F), np.array(T, np.int32)


def falde():
    H, Z0 = 0.0520, 1.0300

    def zone(x, y, z):
        _, u, s = gonna(x, y, z); U_ = np.abs(u)
        av, la, di = U_ - 0.0940, np.abs(U_ - s / 2 - 0.014) - 0.0620, s - U_ - 0.0980     # davanti, fianchi, dietro (larghezze sulla circonferenza)
        return av, la, di

    def lame(x, y, z):
        d = gonna(x, y, z)[0]; f = np.clip((Z0 - z) / H, 0, 3.999); f -= np.floor(f); av, la, di = zone(x, y, z)
        r = np.maximum(np.minimum(np.minimum(np.maximum(av, 0.800 - z), np.maximum(la, 0.812 - z)), np.maximum(di, 0.800 - z)), 0.0028 - np.abs(x))   # un pannello per gamba
        return smax(np.maximum(d - 0.0040 - 0.0070 * f + 0.0045 * (la < np.minimum(av, di)), -0.0040 - d), np.maximum(r, z - Z0), 0.0025)

    def pieghe(x, y, z):
        d, u, _ = gonna(x, y, z); return smax(np.abs(d + 0.0060 - 0.0022 * np.sin(u * 2 * np.pi / 0.0105)) - 0.0030, np.maximum(z - 1.062, 0.985 - z), 0.002)

    def tinta(x, y, z, col, prm):
        d, u, s = gonna(x, y, z); u = np.where(np.abs(u) > s * 0.62, s - np.abs(u), u); f = (Z0 - z) / H; g = f - np.floor(f); av, la, di = zone(x, y, z); k = np.minimum(np.minimum(av, la), di); ok = (z < Z0 - 0.004) & (k < -0.010) & (d > -0.004) & (col[:, 0] < 0.1)
        c = (u + 0.0135) % 0.027 - 0.0135; pitta(col, prm, np.where(ok, np.maximum(np.abs(c) - 0.0034, np.abs(g - 0.24) * H - 0.0090), 9), ROSSO)
        pitta(col, prm, np.where(ok, np.maximum(np.abs(np.abs(c) - 0.0) - 0.0016, 0.5 * H - np.abs(g - 0.5) * H - 9), 9), ROSSO)
        pitta(col, prm, np.where((d > -0.004) & (z < 0.835) & (np.minimum(av, di) < 0), -np.minimum(av, di) + (z - 0.800) - 0.0260, 9), OTTONE)
        return col, prm

    def d(x, y, z):
        e, u, s = gonna(x, y, z); u = np.where(np.abs(u) > s * 0.62, s - np.abs(u), u); f = (Z0 - z) / H; g = f - np.floor(f); c = (u + 0.0135) % 0.027 - 0.0135
        return nz(x, y, z) + 0.0012 * (np.abs(c) < 0.0034) * (np.abs(g - 0.24) * H < 0.0090) * (z < Z0 - 0.004)
    c = Capo('falde', per_gamba, 1700, d, 0.72, tinta=tinta, uv=0.95, tieni=100)
    lo, hi = (-0.25, -0.20, 0.79), (0.25, 0.22, 1.07)
    c.add(custom(lo, hi, lame), LACCA); c.add(custom(lo, hi, pieghe), ROSSO); c.leggera = falde_leggere
    return c


def cosciali():
    """Guardia di scaglie sul fianco delle cosce, sotto le falde."""
    def reg(x, y, z):
        t, p, q = CO(np.abs(x), y, z); a = np.arctan2(p, q); return np.maximum(np.maximum(np.abs(a - 1.02) * 0.085 - 0.0720, 0.655 - z + 0.05 * (np.abs(x) - 0.12)), z - 0.860)

    def tinta(x, y, z, col, prm):
        t, p, q = CO(np.abs(x), y, z); a = np.arctan2(p, q) * 0.085; r = reg(x, y, z); f = ((z - 0.655) % 0.034); c = (a + 0.0 + 0.011 * (np.floor((z - 0.655) / 0.034) % 2)) % 0.022
        pitta(col, prm, np.minimum(f, np.minimum(c, 0.022 - c)) - 0.0014, LACCA2); pitta(col, prm, -r - 0.0065, Stile((0.085, 0.055, 0.075), 0.8, 0.0, weave=0.5)); return col, prm
    def scaglie(x, y, z):
        t, p, q = CO(np.abs(x), y, z); a = np.arctan2(p, q) * 0.085; f = (z - 0.655) % 0.034; c = (a + 0.011 * (np.floor((z - 0.655) / 0.034) % 2)) % 0.022
        return nz(x, y, z) + 0.0014 * f / 0.034 + solco(np.minimum(f, np.minimum(c, 0.022 - c)), 0.0016, 0.0018)
    c = Capo('cosciali', 'tela', 460, scaglie, 0.85, tinta=tinta)
    c.add(guscio(0.0090, reg, vestito, 0.004, (-0.24, -0.20, 0.63), (0.24, 0.20, 0.88), 0.004), LACCA)
    return c


# --- braccia
def spalla_pesi(v, put, W):
    t = BR(np.abs(v[:, 0]), v[:, 1], v[:, 2])[0]; c, w = step(t, 0.010, -0.030), step(t, 0.000, 0.070); put('clav*', c); put('shl*', (1 - c) * (1 - w)); put('arm*', (1 - c) * w)


def spallacci():
    H = 0.0340
    def loc(x, y, z):
        t, p, q = BR(np.abs(x), y, z); a = np.arctan2(q, p + 0.012); r = np.hypot(p + 0.012, q * 0.94); return t, a, r

    def lame(x, y, z):
        t, a, r = loc(x, y, z); f = np.clip((t + 0.012) / H, 0, 4.999); f -= np.floor(f)
        return smax(np.maximum(r - 0.0760 - 0.0060 * f, 0.0680 - r) + 0.004 * np.maximum(0.02 - t, 0) / 0.02, np.maximum(np.abs(a) * 0.075 - 0.0720, np.maximum(-0.012 - t, t - 0.150)), 0.0025)

    def tinta(x, y, z, col, prm):
        t, a, r = loc(x, y, z); u = a * 0.075; f = (t + 0.012) / H; g = f - np.floor(f); c = (u + 0.012) % 0.024 - 0.012; ok = (r > 0.070) & (np.abs(u) < 0.064) & (t < 0.150) & (t > -0.004) & (col[:, 0] < 0.1)
        pitta(col, prm, np.where(ok, np.maximum(np.abs(c) - 0.0030, np.abs(g - 0.30) * H - 0.0070), 9), ROSSO); return col, prm

    def d(x, y, z):
        t, a, r = loc(x, y, z); u = a * 0.075; f = (t + 0.012) / H; g = f - np.floor(f); c = (u + 0.012) % 0.024 - 0.012
        return nz(x, y, z) + 0.0011 * (np.abs(c) < 0.0030) * (np.abs(g - 0.30) * H < 0.0070) * (np.abs(u) < 0.064)
    c = Capo('spallacci', spalla_pesi, 1000, d, 0.72, tinta=tinta, tieni=100, braccia=1)
    c.add(mir(custom((0.12, -0.10, 1.24), (0.40, 0.10, 1.54), lame)), LACCA)
    # calotta sopra la spalla e pinna
    e = ell(BR.p(0.012, 0.004, 0.0), (0.0700, 0.0680, 0.0680))[2]
    c.add(mir(custom((0.10, -0.09, 1.38), (0.30, 0.09, 1.54), lambda x, y, z: smax(np.abs(e(x, y, z)) - 0.0035, np.maximum(1.462 - z + 0.55 * (x - 0.186), 0.128 - x), 0.003))), LACCA)
    c.add(mir(custom((0.12, -0.05, 1.47), (0.19, 0.06, 1.545), lambda x, y, z: smax(np.abs(x - 0.150 - 0.25 * (z - 1.49)) - 0.0040, np.hypot((y - 0.004) / 0.036, (z - 1.488) / 0.046) * 0.036 - 0.036, 0.003))), LACCA2, 0.003)
    return c


B0 = AV.cil(0.0, 0.215, curva((0.0, 0.002, 0.0, 0.0450, 0.0450), (0.06, 0.002, -0.002, 0.0465, 0.0470), (0.12, 0.001, -0.002, 0.0420, 0.0420), (0.205, 0.0, 0.0, 0.0330, 0.0340)))[2]


def bracciali():
    A = lambda x, y, z: AV(np.abs(x), y, z); b = lambda x, y, z: B0(np.abs(x), y, z)

    def d(x, y, z):
        t, p, q = A(x, y, z); return nz(x, y, z) + 0.0020 * np.exp(-(q / 0.004) ** 2) * (p > 0) + solco(np.abs(q) - 0.0235, 0.0014, 0.0014) * (p > 0)

    def tinta(x, y, z, col, prm):
        t, p, q = A(x, y, z); ok = (p > 0) & (x > 0); pitta(col, prm, np.where(ok, np.minimum(tratto(q, t, [(0.030, 0.060), (0.012, 0.078), (0.016, 0.100), (-0.006, 0.122), (-0.002, 0.150)], 0.0020, 0.0006), tratto(q, t, [(0.012, 0.078), (-0.012, 0.070), (-0.028, 0.082)], 0.0013, 0.0005)), 9), ORO, 0.0009)
        for t0 in (0.050, 0.170): pitta(col, prm, np.where(p > 0, np.hypot(np.abs(q) - 0.0235, t - t0) - 0.0032, 9), OTTONE, 0.0008)
        return col, prm
    c = Capo('bracciali', 'r:foreM*', 520, d, 0.7, tinta=tinta, braccia=3.2, uv=1.15)
    c.add(guscio(0.0062, lambda x, y, z: (lambda t, p, q: np.maximum(0.004 - p, np.maximum(0.016 + 0.6 * np.maximum(np.abs(q) - 0.012, 0) - t, t - 0.198)))(*A(x, y, z)), b, 0.003, (-0.60, -0.10, 0.90), (0.60, 0.10, 1.30), 0.004), LACCA)
    for t0 in (0.072, 0.186):
        for k in (-0.0032, 0.0032): c.add(guscio(0.0092 if k else 0, lambda x, y, z, t0=t0, k=k: np.abs(A(x, y, z)[0] - t0 - k) - 0.0030, b, 0.003, (-0.60, -0.10, 0.90), (0.60, 0.10, 1.30), 0.006), ROSSO)
    return c


def gomiti():
    c = Capo('gomiti', 'r:elb*', 200, lambda x, y, z: nz(x, y, z), 0.8, braccia=2, lod=1)
    g_ = V(*EL) + BR.u * 0.0470
    c.add(mir(custom(tuple(g_ - 0.05), tuple(g_ + 0.05), lambda x, y, z: (lambda t, p, q: smax(np.abs(p - 0.0480 + 9.0 * (t ** 2 + q ** 2)) - 0.0045, np.maximum(np.abs(q) - 0.0270, np.maximum(np.abs(t) - 0.0360, np.abs(q) * 0.6 + np.abs(t) * 0.8 - 0.0370)), 0.003))(x * 0 + (x - EL[0]) * BR.d[0] + (y - EL[1]) * BR.d[1] + (z - EL[2]) * BR.d[2], (x - EL[0]) * BR.u[0] + (y - EL[1]) * BR.u[1] + (z - EL[2]) * BR.u[2], (x - EL[0]) * BR.w[0] + (y - EL[1]) * BR.w[1] + (z - EL[2]) * BR.w[2]))), LACCA)
    return c


def mani():
    """Guanti di cuoio del soldato, con placca sul dorso e nocche laccate."""
    def tinta(x, y, z, col, prm):
        X = np.abs(x); d = np.full(len(x), 9.0, F)
        for f in ('idx', 'mid', 'rng', 'pin'):
            p = FING[f][0]; a, k = (X - p[0]) * U[0] + (z - p[2]) * U[2], (X - p[0]) * N_[0] + (z - p[2]) * N_[2]; d = np.minimum(d, np.where(k > 0.007, np.hypot(a / 0.0115, (y - p[1]) / 0.0080) * 0.0095 - 0.0095, 9))
        pitta(col, prm, d, LACCA); return col, prm
    G = soldier.gloves(); c = Capo('mani', 'mano', 2300, soldier.glove_disp, 0.62, tinta=tinta, braccia=2.4, uv=1.2, gabbia=0.005, lod=1.1)
    for sh, st, k in G.parts: c.parts.append((sh, CUOIO, k))
    c.cuts = G.cuts
    c.add(mir(box(hp(0.0450, 0.0000, 0.0172), (0.0235, 0.0310, 0.0034), 0.0032, HR)), LACCA, 0.0)
    c.add(mir(box(hp(0.0450, 0.0000, 0.0206), (0.0150, 0.0200, 0.0014), 0.0012, HR)), LACCA2, 0.0)
    for f in ('idx', 'mid', 'rng', 'pin'):
        p = V(*FING[f][0]); c.add(mir(custom(tuple(p - 0.03), tuple(p + 0.03), lambda x, y, z, p=p: (lambda a, b, k: ell((0, 0, 0.0128), (0.0108, 0.0084, 0.0070))[2](a, b, k))((x - p[0]) * U[0] + (z - p[2]) * U[2], y - p[1], (x - p[0]) * N_[0] + (z - p[2]) * N_[2]))), LACCA, 0.0)
    return c


# --- gambe
SB = ST.cil(0.0, 0.40, curva((0.02, 0.007, -0.014, 0.0560, 0.0620), (0.062, 0.009, -0.020, 0.0570, 0.0620), (0.163, 0.010, -0.024, 0.0540, 0.0590), (0.264, 0.010, -0.0165, 0.0400, 0.0460), (0.345, 0.006, -0.006, 0.0330, 0.0400), (0.40, 0.004, -0.002, 0.0350, 0.0400)))[2]


def schinieri():
    A = lambda x, y, z: ST(np.abs(x), y, z); b = lambda x, y, z: SB(np.abs(x), y, z)

    def d(x, y, z):
        t, p, q = A(x, y, z); return nz(x, y, z) + 0.0028 * np.exp(-((p - 0.006) / 0.004) ** 2) * (q > 0) + solco(np.abs(p - 0.006) - 0.024, 0.0016, 0.0018) * (q > 0) + solco(t - 0.215 - 0.5 * np.abs(p - 0.008), 0.0016, 0.0018) * (q < 0)

    def tinta(x, y, z, col, prm):
        t, p, q = A(x, y, z); ok = (q > 0) & (x > 0); pitta(col, prm, np.where(ok, np.minimum(tratto(p, t, [(0.026, 0.105), (0.004, 0.135), (0.010, 0.165), (-0.010, 0.200), (-0.004, 0.240)], 0.0026, 0.0007), tratto(p, t, [(0.010, 0.165), (0.030, 0.185), (0.028, 0.215)], 0.0016, 0.0005)), 9), ORO, 0.0010)
        pitta(col, prm, np.where((q > 0) & (x < 0), tratto(p, t, [(-0.024, 0.190), (-0.008, 0.215), (-0.016, 0.245)], 0.0018, 0.0006), 9), ORO, 0.0010)
        for t0 in (0.090, 0.300): pitta(col, prm, np.where(q > 0, np.maximum(np.abs(np.abs(p - 0.006) - 0.024) - 0.0022, np.abs(t - t0) - 0.0080), 9), OTTONE, 0.0008)
        return col, prm
    c = Capo('schinieri', 'r:shin*', 760, d, 0.8, tinta=tinta)
    lo, hi = (-0.24, -0.16, 0.08), (0.24, 0.14, 0.52)
    c.add(guscio(0.0055, lambda x, y, z: (lambda t, p, q: np.maximum(0.040 + 0.35 * np.maximum(-q, 0) - 0.25 * np.maximum(q, 0) - t, t - 0.352))(*A(x, y, z)), b, 0.003, lo, hi, 0.005), LACCA)
    for t0 in (0.066, 0.318):
        for k in (-0.0036, 0.0036): c.add(guscio(0.0095, lambda x, y, z, t0=t0, k=k: np.abs(A(x, y, z)[0] - t0 - k) - 0.0034, b, 0.003, lo, hi, 0.006), ROSSO)
        q0 = 0.054 if t0 < 0.1 else 0.045
        for s in (-1, 1): c.add(mir(cone(ST.p(t0, 0.006, q0), ST.p(t0 + 0.012, 0.006 + s * 0.016, q0 + 0.002), 0.0052, 0.0040)), ROSSO); c.add(mir(cone(ST.p(t0, 0.006, q0), ST.p(t0 + 0.034, 0.006 + s * 0.008, q0 - 0.001), 0.0034, 0.0030)), ROSSO)
    return c


def ginocchia():
    c = Capo('ginocchia', 'r:kne*', 260, lambda x, y, z: nz(x, y, z) + 0.0024 * np.exp(-((np.abs(x) - KN[0] - 0.003) / 0.004) ** 2) * (y > 0.03), 0.8, lod=1)
    c.add(guscio(0.0125, lambda x, y, z: smax(np.maximum(np.abs(np.abs(x) - KN[0] - 0.003) - 0.0440, (np.abs(np.abs(x) - KN[0] - 0.003) * 0.62 + np.abs(z - KN[2] - 0.006)) - 0.0700), 0.026 - y, 0.004), campo('donna'), 0.004, (-0.20, 0.0, 0.42), (0.20, 0.13, 0.60), 0.002), LACCA)
    return c


def piedi():
    ax, ay = AN[0], AN[1]; R = rot(0, 0, -5)
    c = Capo('piedi', 'stivale', 900, lambda x, y, z: nz(x, y, z) * 1.5, 0.8)
    c.add(mir(cone((ax, ay, 0.165), (ax, ay, 0.085), 0.0360, 0.0380)), INDACO)
    c.add(mir(ell((ax, -0.0480, 0.0560), (0.0340, 0.0400, 0.0420))), INDACO, 0.03)
    c.add(mir(cone((ax, -0.010, 0.075), (ax + 0.010, 0.095, 0.042), 0.0390, 0.0280)), INDACO, 0.03)
    c.add(mir(ell((ax + 0.0220, 0.1260, 0.0340), (0.0250, 0.0420, 0.0200))), INDACO, 0.02); c.add(mir(ell((ax - 0.0130, 0.1330, 0.0350), (0.0150, 0.0420, 0.0200))), INDACO, 0.012)   # punta divisa
    c.cut(mir(box((ax + 0.0020, 0.1500, 0.0420), (0.0018, 0.0360, 0.0300), 0.0010, R)), 0.004)
    c.add(mir(custom((0.05, -0.12, 0.0), (0.21, 0.20, 0.03), lambda x, y, z: smax(np.minimum(np.minimum(np.hypot((x - ax) / 0.0390, (y + 0.0480) / 0.0470) * 0.042 - 0.042, np.hypot((x - ax - 0.0090) / 0.0460, (y - 0.1150) / 0.0660) * 0.052 - 0.052), np.maximum(np.abs(x - ax - 0.0030 - 0.055 * y) - 0.0360 - 0.040 * np.maximum(y, 0), np.maximum(-0.048 - y, y - 0.115))), np.abs(z - 0.0085) - 0.0085, 0.003))), SUOLA)
    c.add(mir(box((ax + 0.0050, 0.0400, 0.0790), (0.0300, 0.0420, 0.0045), 0.0040, rot(-20, 0, -5))), LACCA, 0.0)
    c.add(mir(box((ax + 0.0080, 0.0820, 0.0620), (0.0330, 0.0170, 0.0045), 0.0040, rot(-24, 0, -5))), LACCA, 0.0)
    c.add(mir(custom((0.06, -0.09, 0.10), (0.19, 0.06, 0.17), lambda x, y, z: smax(np.abs(np.hypot(x - ax, y - ay) - 0.0430) - 0.0030, np.maximum(np.maximum(0.108 - z + 0.25 * np.abs(x - ax), z - 0.155), 0.0 - y - 0.03), 0.002))), LACCA)
    for y0, w in ((0.0640, 0.0060), (0.1010, 0.0050)): c.add(mir(custom((0.06, y0 - 0.03, 0.0), (0.20, y0 + 0.03, 0.11), lambda x, y, z, y0=y0, w=w: smax(cone((ax, -0.010, 0.075), (ax + 0.010, 0.095, 0.042), 0.0415, 0.0315)[2](x, y, z), np.maximum(np.abs(y - y0 - 0.25 * (z - 0.05)) - w, 0.012 - z), 0.002))), CUOIO)
    return c


def capi():
    return [tuta(), petto(), bavero(), testa(), corda(), carte(), falde(), cosciali(), spallacci(), bracciali(), gomiti(), mani(), schinieri(), ginocchia(), piedi()]


def nascosta(w):
    """Parti della tuta sempre sotto la corazza."""
    x, y, z = w.T.astype(F); return (BASE(x, y, z) < -0.002) & (z > 1.09) & (z < 1.395) | (z < 0.42) & (SB(np.abs(x), y, z) < -0.002) & (z > 0.17)


def coperto(nome, x, y, z):
    if nome == 'petto': return (BASE(x, y, z) < 0.0025) & (z < 1.40) & (z > 1.09)
    if nome == 'schinieri': return SB(np.abs(x), y, z) < 0.0010
    if nome == 'bracciali': return B0(np.abs(x), y, z) < 0.0010
    if nome == 'cosciali': return vestito(x, y, z) < 0.0010
    if nome == 'ginocchia': return campo('donna')(x, y, z) < 0.0015
    return None
