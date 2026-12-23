"""Robot da combattimento: corazza chiara a piastre, giunti scuri, luci azzurre. Tutto rigido, un pezzo per osso."""
from personaggi import *

BIANCO = Stile((0.60, 0.61, 0.62), 0.42, 0.0, usura=0.9)
GRAFITE = Stile((0.050, 0.054, 0.060), 0.46, 0.25, usura=0.7)
NERO = Stile((0.016, 0.017, 0.019), 0.62, 0.0)
VETRO = Stile((0.010, 0.012, 0.016), 0.09, 0.55)
ACCIAIO = Stile((0.40, 0.41, 0.43), 0.28, 0.95, usura=0.3)
ARANCIO = Stile((0.80, 0.19, 0.015), 0.40, 0.0, usura=0.9)
LUCE = Stile((0.06, 0.72, 1.0), 0.35, 0.0, luce=1.0)
TO = Asse((0, 0, 1.50), (0, 0, 1.00))   # tronco: t scende da 1,50; p = x, q = y
UB = Asse(tuple(V(*EL) - BR.u * 0.05), tuple(V(*EL) + BR.u * 0.05))   # perno del gomito
nz = lambda x, y, z: (noise(x, y, z, 60, 3) - 0.5) * 0.0004

# --- cifre a segmenti, per il numero di serie sul petto
SEG7 = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
def cifra(c, u, v, h):
    w = h * 0.5; s = {'a': (0, h, w, h), 'g': (0, h / 2, w, h / 2), 'd': (0, 0, w, 0), 'f': (0, h / 2, 0, h), 'b': (w, h / 2, w, h), 'e': (0, 0, 0, h / 2), 'c': (w, 0, w, h / 2)}
    d = np.full(np.shape(u), 9.0, F)
    for k in SEG7[c]:
        a = s[k]; d = np.minimum(d, np.hypot(u - np.clip(u, a[0], a[2]), v - np.clip(v, a[1], a[3])))
    return d - h * 0.105


def testa():
    d = lambda x, y, z: nz(x, y, z) + solco(np.abs(x) - 0.030 - 0.10 * np.maximum(1.72 - z, 0)) * (z > 1.695) + solco(z - 1.700 + 0.25 * np.maximum(-y, 0)) * (y < 0.06)
    c = Capo('testa', 'r:head', 2000, d, 0.8, uv=1.45, lod=1.7)
    ov = lambda x, y, r=0.0: (np.hypot(x / (0.0800 + r), (y - 0.022) / (0.1080 + r)) - 1) * 0.088
    c.add(ell((0, 0.020, 1.692), (0.0790, 0.1010, 0.0800)), BIANCO)
    c.add(cone((0, -0.014, 1.585), (0, 0.0, 1.650), 0.062, 0.071), GRAFITE, 0.012)
    c.add(box((0, 0.064, 1.618), (0.0500, 0.0520, 0.0380), 0.022, rot(-8)), GRAFITE, 0.010)
    c.add(custom((-0.10, 0.0, 1.62), (0.10, 0.16, 1.72), lambda x, y, z: smax(smax(ov(x, y, 0.0035), np.abs(z - 1.674) - 0.0225, 0.006), np.abs(x) - 0.78 * (y + 0.045), 0.006)), VETRO, 0.0)
    c.add(custom((-0.10, 0.0, 1.62), (0.10, 0.17, 1.72), lambda x, y, z: smax(smax(ov(x, y, 0.0060), np.abs(z - 1.6745 - 0.10 * np.abs(x)) - 0.0046, 0.002), np.abs(x) - 0.064, 0.003)), LUCE, 0.0)
    # sopracciglio, guance, orecchie, cresta
    c.add(custom((-0.11, -0.02, 1.68), (0.11, 0.17, 1.74), lambda x, y, z: smax(smax(ov(x, y, 0.0075), np.abs(z - 1.7050 - 0.16 * np.abs(x)) - 0.0075, 0.004), 0.050 - y, 0.004)), BIANCO, 0.016)
    c.add(mir(custom((0.0, -0.07, 1.69), (0.10, 0.08, 1.78), lambda x, y, z: smax(smax(ell((0, 0.020, 1.692), (0.0845, 0.1060, 0.0850))[2](x, y, z), smax(0.030 + 0.25 * (1.76 - z) - x, 1.7080 - z + 0.10 * np.maximum(-y, 0), 0.004), 0.004), np.maximum(y - 0.066, -0.060 - y), 0.006))), BIANCO, 0.007)
    c.add(mir(box((0.0660, 0.0000, 1.7240), (0.0120, 0.0240, 0.0050), 0.003, rot(0, 40, 0))), GRAFITE, 0.002)
    c.add(mir(box((0.0620, 0.0560, 1.6160), (0.0125, 0.0450, 0.0360), 0.010, rot(-8, 6, -14))), BIANCO, 0.002)
    c.add(mir(disc((0.0800, 0.004, 1.672), 0.0310, 0.0150, 0, 0.005)), GRAFITE, 0.002)
    c.add(mir(disc((0.0890, 0.004, 1.672), 0.0190, 0.0120, 0, 0.004)), ARANCIO, 0.0)
    c.add(mir(disc((0.0980, 0.004, 1.672), 0.0080, 0.0060, 0, 0.002)), ACCIAIO, 0.0)
    e = ell((0, 0.020, 1.692), (0.0850, 0.1070, 0.0865))[2]
    c.add(custom((-0.02, -0.10, 1.66), (0.02, 0.13, 1.79), lambda x, y, z: smax(smax(e(x, y, z), np.abs(x) - 0.0105, 0.003), np.maximum(1.700 - z, y - 0.095), 0.004)), ARANCIO, 0.0)
    c.add(cone((0.0890, -0.012, 1.690), (0.0945, -0.034, 1.792), 0.0042, 0.0030), ACCIAIO, 0.0)
    c.add(cone((0.0890, -0.012, 1.690), (0.0900, -0.016, 1.708), 0.0062, 0.0050), NERO, 0.0)
    c.add(box((0, 0.0960, 1.5830), (0.0240, 0.0230, 0.0130), 0.010, rot(-14)), BIANCO, 0.006)
    for x in (-0.027, -0.0135, 0.0, 0.0135, 0.027): c.cut(box((x, 0.1160, 1.6130), (0.0026, 0.012, 0.0125), 0.0012, rot(-6)), 0.0008)
    for i in range(4): c.cut(box((0, -0.088, 1.668 + i * 0.0125), (0.034 - i * 0.003, 0.016, 0.0024), 0.001, rot(8 + 6 * i)), 0.0008)
    return c


def collo():
    c = Capo('collo', 'collo', 420, lambda x, y, z: 0.0028 * np.sin(z * 2 * np.pi / 0.0125) * (np.hypot(x, y - 0.012) < 0.058), lod=1)
    c.add(cone((0, -0.004, 1.455), (0, 0.020, 1.622), 0.0500, 0.0480), NERO)
    for a, b in (((0.046, 0.034, 1.455), (0.040, 0.062, 1.592)), ((0.046, -0.040, 1.455), (0.042, -0.028, 1.592))):
        m = [a[i] * 0.45 + b[i] * 0.55 for i in range(3)]
        c.add(mir(cone(a, m, 0.0082)), GRAFITE); c.add(mir(cone(m, b, 0.0050)), ACCIAIO)
    return c


PETTO = curva((0.005, 0, -0.010, 0.090, 0.070), (0.045, 0, -0.006, 0.142, 0.092), (0.11, 0, 0.002, 0.160, 0.110), (0.19, 0, 0.004, 0.158, 0.112), (0.285, 0, 0.002, 0.128, 0.094))


def petto():
    corpo = TO.cil(0.010, 0.282, PETTO, 0.014, 3.2)
    f = corpo[2]
    def righe(x, y, z):
        d = nz(x, y, z) + solco(z - 1.352 - 0.16 * np.abs(x)) * (np.abs(x) > 0.050) * (y > 0)
        return d + solco(np.abs(np.abs(x) - 0.092) - 0.0) * (y > 0) * (z > 1.36) * 0.8 + solco(z - 1.400) * (y < -0.02) * (np.abs(x) > 0.09)
    def tinta(x, y, z, col, prm):
        av = (y > 0.05) & (prm[:, 3] < 0.5) & (col[:, 0] > 0.4)
        s = av & (x > 0.060) & (np.abs(((z - 1.415) + (x - 0.10) * 0.9)) < 0.0075); col[s, :3] = ARANCIO.color
        n = av & (np.minimum(cifra('0', -x - 0.064, z - 1.392, 0.030), cifra('7', -x - 0.090, z - 1.392, 0.030)) < 0)
        col[n, :3] = (0.03, 0.032, 0.036)
        return col, prm
    c = Capo('petto', 'r:chest', 1900, righe, 0.95, tinta=tinta, uv=1.15)
    c.add(corpo, GRAFITE)
    lo, hi = (-0.19, -0.16, 1.20), (0.19, 0.16, 1.50)
    # piastre: pettorali, fianchi, spalle alte
    c.add(guscio(0.0140, lambda x, y, z: smax(smax(np.maximum(0.0085 - np.abs(x), np.abs(x) - 0.148), np.maximum(z - 1.452 + 0.10 * np.abs(x), 1.296 - 0.34 * np.abs(x) + 0.30 * np.maximum(0.05 - np.abs(x), 0) - z), 0.010), 0.030 - y, 0.006), f, 0.006, lo, hi), BIANCO)
    c.add(guscio(0.0085, lambda x, y, z: smax(smax(np.abs(z - 1.318) - 0.046, 0.112 - np.abs(x), 0.008), np.abs(y + 0.018) - 0.040, 0.008), f, 0.004, lo, hi), BIANCO)
    c.add(guscio(0.0100, lambda x, y, z: smax(np.maximum(1.418 - z, 0.074 - np.abs(x)), np.abs(y + 0.010) - 0.046, 0.008), f, 0.005, lo, hi), GRAFITE)
    # nucleo
    c.add(disc((0, 0.1140, 1.352), 0.0390, 0.0200, 1, 0.006), GRAFITE, 0.004)
    c.add(custom((-0.05, 0.08, 1.30), (0.05, 0.15, 1.41), lambda x, y, z: np.hypot(np.hypot(x, z - 1.352) - 0.0300, y - 0.1345) - 0.0046), ACCIAIO)
    c.add(disc((0, 0.1140, 1.352), 0.0235, 0.0225, 1, 0.004), LUCE)
    for a in (0, 60, 120): c.add(box((0, 0.1375, 1.352), (0.0300, 0.0022, 0.0021), 0.001, rot(0, a)), GRAFITE)
    # sterno e prese d'aria sotto
    c.add(box((0, 0.1070, 1.264), (0.0420, 0.0140, 0.0270), 0.007, rot(-8)), GRAFITE, 0.003)
    for i in range(3): c.cut(box((0, 0.1230, 1.250 + i * 0.0135), (0.030, 0.010, 0.0030), 0.0012, rot(-8)), 0.0008)
    c.add(box((0, 0.1040, 1.432), (0.0200, 0.0110, 0.0190), 0.006, rot(16)), ARANCIO, 0.002)
    # collare
    c.add(custom((-0.10, -0.11, 1.44), (0.10, 0.10, 1.56), lambda x, y, z: smax(np.abs(np.hypot(x, (y + 0.000) * 1.00) - 0.0740) - 0.0090, np.abs(z - 1.4960 + 0.20 * y) - 0.0290, 0.004)), GRAFITE, 0.004)
    # zaino con due bombole e feritoie
    c.add(box((0, -0.1200, 1.352), (0.1000, 0.0340, 0.0920), 0.015, rot(-2)), BIANCO, 0.004)
    c.add(box((0, -0.1470, 1.352), (0.0250, 0.0080, 0.0660), 0.004), GRAFITE, 0.002)
    for i in range(5): c.cut(box((0, -0.1560, 1.302 + i * 0.024), (0.0185, 0.008, 0.0036), 0.0014), 0.0008)
    c.add(mir(cone((0.0565, -0.1440, 1.405), (0.0565, -0.1440, 1.305), 0.0195)), ACCIAIO, 0.0)
    for z in (1.418, 1.355, 1.292): c.add(mir(cone((0.0565, -0.1440, z - 0.0060), (0.0565, -0.1440, z + 0.0060), 0.0210)), GRAFITE, 0.0)
    c.add(mir(disc((0.0565, -0.1440, 1.4285), 0.0125, 0.0040, 2, 0.002)), LUCE, 0.0)
    return c


def vita(v, put, W):
    z = v[:, 2]; a, b = step(z, 1.010, 1.085), step(z, 1.150, 1.245); put('hips', 1 - a); put('spine', a * (1 - b)); put('chest', a * b)


def addome():
    c = Capo('addome', vita, 520, lambda x, y, z: 0.0036 * np.sin(z * 2 * np.pi / 0.0190) * (np.hypot(x / 0.112, y / 0.088) < 1.0), lod=1)
    c.add(TO.cil(0.225, 0.500, costante(0, -0.002, 0.1040, 0.0820), 0.008, 2.4), NERO)
    for i in range(3): c.add(box((0, 0.0800 - 0.002 * i, 1.186 - i * 0.0480), (0.0540 - 0.005 * i, 0.0140, 0.0200), 0.006, rot(-4)), GRAFITE, 0.002)
    c.add(mir(cone((0.0960, 0.034, 1.020), (0.1000, 0.034, 1.150), 0.0135)), GRAFITE); c.add(mir(cone((0.1000, 0.034, 1.120), (0.1080, 0.034, 1.250), 0.0085)), ACCIAIO)
    c.add(mir(cone((0.0680, -0.0740, 1.020), (0.0720, -0.0780, 1.250), 0.0105)), GRAFITE, 0.0)
    return c


def bacino():
    c = Capo('bacino', 'r:hips', 700, lambda x, y, z: nz(x, y, z) + solco(np.abs(x) - 0.052) * (y > 0), uv=1.0)
    c.add(box((0, -0.002, 0.992), (0.1200, 0.0880, 0.0370), 0.020), GRAFITE)
    c.add(box((0, 0.0720, 0.9920), (0.1080, 0.0240, 0.0300), 0.010, rot(-6)), BIANCO, 0.003)
    c.add(box((0, 0.0720, 0.9240), (0.0330, 0.0210, 0.0560), 0.012, rot(10)), BIANCO, 0.006)
    c.add(box((0, 0.0960, 0.9860), (0.0170, 0.0060, 0.0130), 0.004, rot(-4)), ARANCIO)
    c.add(ell((0, 0.004, 0.9180), (0.0420, 0.0600, 0.0480)), GRAFITE, 0.020)
    c.add(box((0, -0.0800, 0.9720), (0.0900, 0.0200, 0.0460), 0.012, rot(6)), BIANCO, 0.004)
    c.add(mir(box((0.1290, 0.000, 1.0000), (0.0140, 0.0480, 0.0290), 0.008, rot(0, -10))), ARANCIO, 0.003)
    return c


def spalle():
    c0 = BR.p(0.018, 0.016, 0.0); e = ell(c0, (0.0850, 0.0820, 0.0770)); n = V(0.66, 0, 0.75); n2 = V(0.98, 0, -0.18)
    taglio = lambda x, y, z: -((x - c0[0]) * n[0] + (z - c0[2]) * n[2]) - 0.012
    c = Capo('spalle', 'r:shl*', 900, lambda x, y, z: nz(x, y, z) + solco(((np.abs(x) - c0[0]) * n[0] + (z - c0[2]) * n[2]) - 0.030) + solco(np.abs(y) - 0.030) * (((np.abs(x) - c0[0]) * n[0] + (z - c0[2]) * n[2]) > 0.031), braccia=1)
    c.add(mir(ell(SH, (0.0520, 0.0520, 0.0520))), NERO)
    c.add(mir(custom(e[0], e[1], lambda x, y, z: smax(e[2](x, y, z), taglio(x, y, z), 0.008))), BIANCO, 0.0)
    b = ell(c0, (0.0878, 0.0848, 0.0798))[2]
    c.add(mir(custom(e[0] - 0.005, e[1] + 0.005, lambda x, y, z: smax(b(x, y, z), np.abs(taglio(x, y, z) + 0.0065) - 0.0060, 0.002))), ARANCIO, 0.0)
    c.add(mir(cone(tuple(V(*c0) + V(0.66, 0, 0.75) * 0.072), tuple(V(*c0) + V(0.66, 0, 0.75) * 0.0815), 0.0120, 0.0100)), GRAFITE)
    return c


def braccio():
    d = lambda x, y, z: nz(x, y, z) + solco(BR(np.abs(x), y, z)[0] - 0.176)
    c = Capo('braccio', 'r:arm*', 620, d, braccia=2)
    c.add(mir(BR.cil(0.030, 0.262, costante(0, 0, 0.0390, 0.0390))), NERO)
    c.add(mir(BR.cil(0.078, 0.208, curva((0.078, 0.004, 0, 0.0510, 0.0530), (0.12, 0.005, 0, 0.0550, 0.0570), (0.208, 0.002, 0, 0.0480, 0.0500)), 0.008, 2.7)), BIANCO)
    c.add(mir(BR.cil(0.212, 0.224, costante(0, 0, 0.0460, 0.0475), 0.003, 2.7)), ARANCIO)
    c.add(mir(BR.box((0.140, 0.0560, 0), (0.040, 0.0050, 0.0150), 0.003)), GRAFITE)
    c.add(mir(cone(BR.p(0.060, 0.010, -0.0530), BR.p(0.150, 0.010, -0.0570), 0.0100)), GRAFITE); c.add(mir(cone(BR.p(0.150, 0.010, -0.0570), BR.p(0.214, 0.006, -0.0500), 0.0062)), ACCIAIO)
    return c


def gomito():
    c = Capo('gomito', 'r:elb*', 420, None, braccia=2)
    c.add(mir(ell(EL, (0.0430, 0.0430, 0.0430))), NERO)
    c.add(mir(UB.cil(0.008, 0.092, costante(0, 0, 0.0330, 0.0330))), GRAFITE)
    c.add(mir(UB.cil(0.004, 0.096, costante(0, 0, 0.0170, 0.0170))), ACCIAIO); c.add(mir(UB.cil(0.001, 0.099, costante(0, 0, 0.0080, 0.0080), 0.002)), ARANCIO)
    return c


def avambraccio():
    def d(x, y, z):
        t, p, q = AV(np.abs(x), y, z); return nz(x, y, z) + solco(t - 0.066) + solco(np.abs(q) - 0.026) * (t > 0.067) * (t < 0.180) + solco(t - 0.180)
    c = Capo('avambraccio', 'r:foreM*', 800, d, 0.9, braccia=3, uv=1.1)
    c.add(mir(AV.cil(0.022, 0.216, costante(0, 0, 0.0290, 0.0290))), NERO)
    c.add(mir(AV.cil(0.034, 0.206, curva((0.034, 0.002, 0, 0.0430, 0.0460), (0.085, 0.004, 0, 0.0540, 0.0570), (0.150, 0.003, 0, 0.0490, 0.0510), (0.206, 0, 0, 0.0370, 0.0385)), 0.007, 2.9)), BIANCO)
    c.add(mir(AV.box((0.122, 0.0510, 0), (0.0500, 0.0060, 0.0170), 0.004)), GRAFITE, 0.002)
    c.add(mir(AV.box((0.122, 0.0560, 0), (0.0400, 0.0030, 0.0034), 0.0016)), LUCE)
    c.add(mir(AV.box((0.120, 0, 0.0540), (0.0300, 0.0140, 0.0050), 0.003)), GRAFITE, 0.0)
    c.add(mir(AV.cil(0.194, 0.204, costante(0, 0, 0.0405, 0.0420), 0.003, 2.9)), ARANCIO)
    return c


def mano():
    def d(x, y, z):
        a, b, k = hand_local(np.abs(x), y, z); return nz(x, y, z) - 0.0016 * (0.5 + 0.5 * np.sin(a * 2 * np.pi / 0.0085)) * (a < 0.004)
    c = Capo('mano', 'mano', 2400, d, 0.62, braccia=2.6, uv=1.25, gabbia=0.005, lod=1.1)
    c.add(mir(cone(hp(-0.044, 0, 0), hp(0.014, 0, 0), 0.0262, 0.0250)), NERO)
    c.add(mir(box(hp(0.050, 0.0005, -0.0010), (0.0440, 0.0390, 0.0130), 0.0110, HR)), GRAFITE, 0.010)
    c.add(mir(cone(FING['thb'][0], FING['thb'][1], 0.0172, 0.0132)), GRAFITE, 0.010)
    c.add(mir(box(hp(0.0480, 0.0000, 0.0135), (0.0300, 0.0320, 0.0050), 0.0045, HR)), BIANCO, 0.0)
    c.add(mir(box(hp(0.0480, 0.0000, 0.0180), (0.0200, 0.0040, 0.0025), 0.0015, HR)), LUCE, 0.0)
    for f in ('idx', 'mid', 'rng', 'pin'):
        p, r = [V(*q) for q in FING[f]], FR[f]
        c.add(mir(cone(tuple(p[0] - U * 0.018), tuple(p[0]), r[0] * 0.95)), NERO, 0.004)
        c.add(mir(ell(tuple(p[0] + N_ * 0.004), (0.0112, 0.0100, 0.0112))), ACCIAIO, 0.0)
        for i in range(3):
            a, b = p[i], p[i + 1]; e = b if i < 2 else b - (b - a) * 0.30
            c.add(mir(cone(tuple(a), tuple(e), r[i] * 0.86, r[i + 1] * 0.86)), NERO, 0.0)
            c.add(mir(cone(tuple(a + (b - a) * 0.26), tuple(a + (b - a) * (0.74 if i < 2 else 0.66)), r[i] * 1.0, r[i + 1] * 1.03)), GRAFITE if i == 2 else BIANCO, 0.0)
    p, r = [V(*q) for q in FING['thb']], FR['thb']
    for i in (1, 2):
        a, b = p[i], p[i + 1]; e = b if i < 2 else b - (b - a) * 0.30
        c.add(mir(cone(tuple(a), tuple(e), r[i] * 0.88, r[i + 1] * 0.88)), NERO, 0.0)
        c.add(mir(cone(tuple(a + (b - a) * 0.26), tuple(a + (b - a) * (0.74 if i < 2 else 0.66)), r[i] * 1.0, r[i + 1] * 1.03)), GRAFITE if i == 2 else BIANCO, 0.0)
    return c


def anche():
    c = Capo('anche', 'r:gro*', 220, None, lod=1)
    c.add(mir(ell((HIP[0], HIP[1], HIP[2] - 0.004), (0.0640, 0.0680, 0.0680))), NERO)
    return c


def cosce():
    def d(x, y, z):
        t, p, q = CO(np.abs(x), y, z); return nz(x, y, z) + solco(t - 0.120 - 0.35 * np.maximum(q, 0)) + solco(t - 0.300) + solco(np.abs(p - 0.0) - 0.034) * (q > 0) * (t > 0.150) * (t < 0.300)
    c = Capo('cosce', 'r:thigh*', 900, d)
    c.add(mir(CO.cil(0.030, 0.400, costante(0, 0, 0.0500, 0.0520))), NERO)
    c.add(mir(CO.cil(0.060, 0.350, curva((0.060, 0.012, 0.004, 0.0720, 0.0820), (0.15, 0.012, 0.004, 0.0790, 0.0890), (0.25, 0.008, 0.003, 0.0720, 0.0810), (0.350, 0.002, 0.002, 0.0600, 0.0680)), 0.010, 2.7)), BIANCO)
    c.add(mir(CO.box((0.205, 0.0850, 0), (0.0780, 0.0070, 0.0260), 0.004)), GRAFITE, 0.003)
    c.add(mir(CO.box((0.205, 0.0910, 0), (0.0600, 0.0030, 0.0036), 0.0016)), LUCE)
    c.add(mir(CO.box((0.200, 0.008, 0.0870), (0.0560, 0.0200, 0.0070), 0.005)), GRAFITE, 0.002)
    c.add(mir(CO.cil(0.336, 0.346, costante(0.002, 0.002, 0.0640, 0.0725), 0.003, 2.7)), ARANCIO)
    c.add(mir(cone(CO.p(0.130, 0.006, -0.0860), CO.p(0.250, 0.004, -0.0800), 0.0120)), GRAFITE); c.add(mir(cone(CO.p(0.250, 0.004, -0.0800), CO.p(0.380, 0, -0.0560), 0.0080)), ACCIAIO)
    return c


def ginocchia():
    K = Asse((KN[0] - 0.062, KN[1], KN[2]), (KN[0] + 0.062, KN[1], KN[2]))
    c = Capo('ginocchia', 'r:kne*', 520, lambda x, y, z: nz(x, y, z) + solco(z - KN[2] - 0.020) * (y > 0.055))
    c.add(mir(ell(KN, (0.0510, 0.0540, 0.0550))), NERO)
    for r, w, s in ((0.0330, 0.004, GRAFITE), (0.0200, 0.0, ACCIAIO), (0.0090, -0.003, ARANCIO)): c.add(mir(K.cil(w, 0.124 - w, costante(0, 0, r, r), 0.003)), s)
    c.add(mir(box((KN[0], KN[1] + 0.0560, KN[2] + 0.004), (0.0420, 0.0135, 0.0560), 0.011, rot(-4))), BIANCO, 0.003)
    c.add(mir(box((KN[0], KN[1] + 0.0700, KN[2] + 0.004), (0.0170, 0.0040, 0.0340), 0.003, rot(-4))), ARANCIO, 0.0)
    return c


def stinchi():
    def d(x, y, z):
        t, p, q = ST(np.abs(x), y, z); return nz(x, y, z) + solco(t - 0.105 - 0.3 * np.maximum(q, 0)) + solco(t - 0.290) + solco(np.abs(p) - 0.022) * (q > 0) * (t > 0.12) * (t < 0.29)
    c = Capo('stinchi', 'r:shin*', 900, d)
    c.add(mir(ST.cil(0.025, 0.400, costante(0, -0.002, 0.0390, 0.0400))), NERO)
    c.add(mir(ST.cil(0.062, 0.345, curva((0.062, 0.003, 0.000, 0.0570, 0.0620), (0.13, 0.005, -0.008, 0.0640, 0.0760), (0.21, 0.004, -0.006, 0.0590, 0.0690), (0.345, 0, -0.002, 0.0470, 0.0530)), 0.009, 2.7)), BIANCO)
    c.add(mir(ST.box((0.190, 0.002, 0.0620), (0.0880, 0.0110, 0.0070), 0.005, (0, 0, 0))), GRAFITE, 0.002)
    c.add(mir(ST.box((0.170, 0.0640, -0.006), (0.0580, 0.0060, 0.0170), 0.004)), GRAFITE, 0.002); c.add(mir(ST.box((0.170, 0.0690, -0.006), (0.0440, 0.0026, 0.0032), 0.0014)), LUCE)
    for i in range(4): c.cut(mir(ST.box((0.120 + i * 0.022, 0.003, -0.0830), (0.0040, 0.0250, 0.0120), 0.0015, (0, 0, 0))), 0.0008)
    c.add(mir(ST.cil(0.330, 0.341, costante(0, -0.002, 0.0505, 0.0565), 0.003, 2.7)), ARANCIO)
    return c


def piedi():
    ax, ay = AN[0], AN[1]
    d = lambda x, y, z: nz(x, y, z) + solco(y - 0.098) * (z > 0.024) + solco(z - 0.0300)
    c = Capo('piedi', 'stivale', 900, d, 0.9)
    c.add(mir(ell((ax, ay, 0.0980), (0.0340, 0.0360, 0.0340))), NERO)
    c.add(mir(cone((ax, ay - 0.002, 0.100), (ax, ay, 0.165), 0.0350)), NERO)
    c.add(mir(disc((ax, ay, 0.0980), 0.0200, 0.0440, 0, 0.004)), ACCIAIO)
    c.add(mir(box((ax + 0.004, 0.0300, 0.0420), (0.0450, 0.0960, 0.0280), 0.016, rot(0, 0, -5))), GRAFITE)
    c.add(mir(box((ax + 0.004, 0.0420, 0.0700), (0.0350, 0.0580, 0.0150), 0.010, rot(-13, 0, -5))), BIANCO, 0.004)
    c.add(mir(box((ax + 0.0120, 0.1270, 0.0400), (0.0460, 0.0300, 0.0260), 0.014, rot(-8, 0, -5))), BIANCO, 0.003)
    c.add(mir(box((ax - 0.001, -0.0680, 0.0500), (0.0390, 0.0200, 0.0370), 0.012, rot(6, 0, -5))), BIANCO, 0.003)
    c.add(mir(box((ax + 0.0130, 0.1300, 0.0615), (0.0060, 0.0180, 0.0050), 0.003, rot(-10, 0, -5))), ARANCIO)
    c.add(mir(box((ax + 0.006, 0.0360, 0.0110), (0.0490, 0.1220, 0.0110), 0.006, rot(0, 0, -5))), NERO)
    for i in range(9): c.cut(mir(box((ax + 0.006, -0.068 + i * 0.026, 0.0), (0.06, 0.0045, 0.006), 0.001, rot(0, 0, -5))), 0.0006)
    return c


def capi():
    return [testa(), collo(), petto(), addome(), bacino(), spalle(), braccio(), gomito(), avambraccio(), mano(), anche(), cosce(), ginocchia(), stinchi(), piedi()]
