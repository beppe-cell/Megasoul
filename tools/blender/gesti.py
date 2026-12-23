"""Coreografie nostre: mani per posizioni chiave, bacino e gambe calcolati. Oggetti di scena con la loro traiettoria.

Sistema del busto: x destra, y alto, z indietro, origine allo snodo del petto. Una chiave di mano e'
(istante, posizione del polso, verso delle dita, verso del palmo, dita).
"""
import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator
import anim as A
from anim import I, N, POS, OFF, qrot, qmul, qinv, norm, fk, mat2q, lerpq
from ingombro import braccio

FPS = A.FPS
PI = np.pi
#          pollice (opposizione, piega), indice, medio, anulare, mignolo, raccolte
APERTA = [0, 0, -.05, .0, -.05, .0, -.05, .0, -.05, .0, 0]
MORBIDA = [.1, .15, .25, .30, .30, .35, .35, .38, .38, .40, 0]
PUGNO = [.95, .75, 1.45, 1.55, 1.45, 1.60, 1.45, 1.60, 1.40, 1.55, 0]
PIZZICO = [1.52, 0, .30, .72, .34, .86, .32, .80, .38, .50, 1]
IMPUGNA = [.95, .45, 1.15, 1.15, 1.18, 1.15, 1.20, 1.15, 1.20, 1.15, 0]
PINZA = [.62, .10, .42, .30, .46, .30, .50, .32, .54, .34, 0]
PIATTA = [.0, .0, .06, .04, .06, .04, .06, .04, .06, .04, 0]
CORDE = [.75, .35, .60, .55, .62, .60, .65, .62, .70, .65, .25]
TASTI = [.55, .1, .85, .95, .90, 1.0, .88, 1.0, .80, 1.0, 0]

u_ = lambda v: np.asarray(v, float) / np.linalg.norm(v)
ax = lambda v, a: np.concatenate([np.asarray(v, float) * np.sin(np.asarray(a)[..., None] / 2), np.cos(np.asarray(a)[..., None] / 2)], -1)
X, Y, Z = np.eye(3)


def verso(sd, f, palmo):
    """Rotazione della mano con le dita verso f e il palmo verso palmo."""
    k = 1 if sd == 'R' else -1; f = u_(f); n = -np.asarray(palmo, float); n = u_(n - f * (n @ f)); w = np.cross(n, f) * k
    B0 = np.stack([[k * .7071068, -.7071068, 0], [0, 0, -1.0], [k * .7071068, .7071068, 0]], 1); return mat2q(np.stack([f, w, n], 1) @ B0.T)


def mani(sd, K, t, T, ciclo):
    """Chiavi -> posizione, rotazione, dita per ogni istante. Passaggi morbidi, senza superare le chiavi."""
    K = sorted(K, key=lambda k: k[0]); tt = np.array([k[0] for k in K], float); P = np.array([k[1] for k in K], float); Q = np.array([verso(sd, k[2], k[3]) for k in K]); D = np.array([k[4] for k in K], float)
    if ciclo: n = len(K); tt = np.concatenate([tt - T, tt, tt + T]); P, Q, D = (np.concatenate([v] * 3) for v in (P, Q, D))
    elif len(K) == 1: tt = np.array([0, T]); P, Q, D = (np.concatenate([v] * 2) for v in (P, Q, D))
    p = PchipInterpolator(tt, P)(np.clip(t, tt[0], tt[-1])); i = np.clip(np.searchsorted(tt, t, side='right') - 1, 0, len(tt) - 2); v = np.clip((t - tt[i]) / (tt[i + 1] - tt[i]), 0, 1); v = v * v * (3 - 2 * v)
    return p, lerpq(Q[i], Q[i + 1], v[:, None]), D[i] * (1 - v[:, None]) + D[i + 1] * v[:, None]


def metti(c, sd, K, t, T, gomito=None, osso='chest', scosse=None):
    """Mano sd dove dicono le chiavi, nel sistema di un osso; gomito: verso preferito."""
    k = 1 if sd == 'R' else -1; Q, P = c['Q'], c['P']; p, q, d = mani(sd, K, t, T, c['loop']); b = Q[:, I[osso]]
    if scosse: dp, dq = scosse(t); p = p + dp; q = norm(qmul(dq, q))
    Q[:, I['hand' + sd]] = norm(qmul(b, q)); g = gomito if gomito is not None else (k * .55, -.80, .25); g = np.broadcast_to(np.asarray(g, float), p.shape)
    a = I['clav' + sd]; Q[:, a] = norm(qmul(Q[:, I['chest']], c.get('clav' + sd, np.tile([0, 0, 0, 1.0], (len(Q), 1))))); P[:, a] = P[:, I['chest']] + qrot(Q[:, I['chest']], OFF[a]); r = I['arm' + sd]; P[:, r] = P[:, a] + qrot(Q[:, a], OFF[r])
    Q[:, r] = Q[:, a]; Q[:, I['fore' + sd]] = Q[:, a]; braccio(Q, P, sd, P[:, I[osso]] + qrot(b, p), P[:, r] + qrot(Q[:, I['chest']], g)); c['D'][:, 0 if sd == 'R' else 1] = d


def corpo(posa, T, ciclo, dh=(0, 0, 0), bacino=None, busto=None, testa=None, piedi=None):
    """Fotogrammi da una posa in piedi, con bacino (spostamento, rotazione), busto e testa che si muovono; i piedi restano a terra."""
    F = int(round(T * FPS)) + (0 if ciclo else 1); t = np.arange(F) / FPS; Q = np.tile(posa['Q'][None], (F, 1, 1)); P = np.zeros((F, len(N), 3)); un = np.tile([0, 0, 0, 1.0], (F, 1))
    P[:, 0] = posa['P'][0] + (dh(t) if callable(dh) else np.asarray(dh)); b, s, h = (f(t) if f else un for f in (bacino, busto, testa)); q0 = posa['Q']
    Q[:, 0] = norm(qmul(b, Q[:, 0])); Q[:, I['chest']] = norm(qmul(b, qmul(s, np.tile(q0[I['chest']], (F, 1))))); Q[:, I['spine']] = lerpq(Q[:, 0], Q[:, I['chest']], .5)
    Q[:, I['head']] = norm(qmul(b, qmul(h, np.tile(q0[I['head']], (F, 1))))); Q[:, I['neck']] = lerpq(Q[:, I['chest']], Q[:, I['head']], .5); fk(Q, P)
    for sd in 'RL':
        a = I['foot' + sd]; w = np.tile(posa['P'][a], (F, 1)); fq = np.tile(q0[a], (F, 1)); tq = np.tile(q0[I['toe' + sd]], (F, 1))
        if piedi: w, fq, tq = piedi(sd, t, w, fq, tq)
        Q[:, I['thigh' + sd]] = norm(qmul(b, np.tile(q0[I['thigh' + sd]], (F, 1)))); Q[:, I['shin' + sd]] = Q[:, I['thigh' + sd]]; fk(Q, P); A.solve_leg(Q, P, I['thigh' + sd], I['shin' + sd], a, w); Q[:, a] = fq; Q[:, I['toe' + sd]] = tq
    fk(Q, P); return dict(Q=Q, P=P, D=np.zeros((F, 2, 11)), dur=T, loop=int(ciclo)), t


def tiene(id, osso, p, y, z):
    """Oggetto appeso a un osso: dove sta la sua origine e dove guardano i suoi assi y e z (sistema dell'osso a riposo)."""
    y = u_(y); z = np.asarray(z, float); z = u_(z - y * (z @ y)); q = mat2q(np.stack([np.cross(y, z), y, z], 1)); return {'id': id, 'osso': osso, 'p': [round(float(v), 4) for v in p], 'q': [round(float(v), 5) for v in q]}


# mano destra a riposo: verso le dita, lato del pollice, dorso
U, W, D_ = np.array([.7071068, -.7071068, 0]), np.array([0, 0, -1.0]), np.array([.7071068, .7071068, 0])


def ss(a, b, x): v = np.clip((x - a) / (b - a), 0, 1); return v * v * (3 - 2 * v)
def busta(t, a, b, c, d): return ss(a, b, t) * (1 - ss(c, d, t))     # sale fra a e b, scende fra c e d


GIU = lambda sd: ((1 if sd == 'R' else -1) * .27, -.33, -.04)
FIANCO = lambda sd, t: (t, GIU(sd), ((1 if sd == 'R' else -1) * .10, -.98, -.12), ((-1 if sd == 'R' else 1), 0, .15), MORBIDA)


def machevuoi(posa):
    T = 4.0; w = 2 * PI * 2.5
    c, t = corpo(posa, T, True, dh=lambda t: np.stack([.012 * np.sin(2 * PI * t / T), -.006 + .004 * np.sin(w * t), 0 * t], 1), busto=lambda t: qmul(ax(Y, .10 * np.cos(2 * PI * t / T)), ax(X, -.10 + .012 * np.sin(w * t))),
                 testa=lambda t: qmul(ax(Y, .10 * np.cos(2 * PI * t / T)), qmul(ax(Z, .13 * np.sin(2 * PI * t / T + .6)), ax(X, .04 + .045 * np.sin(w * t + .5)))))
    s = lambda a: lambda t: (np.stack([0 * t, .022 * np.sin(w * t), .050 * np.sin(w * t)], 1) * a(t)[:, None], ax(X, .30 * np.sin(w * t + .35) * a(t)))
    su = lambda k, t: (t, (k * .165, .130, -.315), (-k * .08, .86, -.50), (-k * .26, .42, .87), PIZZICO)
    metti(c, 'R', [su(1, 0), su(1, 2)], t, T, scosse=s(lambda t: np.ones_like(t))); metti(c, 'L', [FIANCO('L', .0), FIANCO('L', 1.35), su(-1, 1.85), su(-1, 3.45)], t, T, scosse=s(lambda t: busta(t, 1.6, 1.9, 3.3, 3.6)))
    return c


def bacio(posa):
    T = 2.75; e = lambda t: busta(t, .15, .55, .90, 1.02); f = lambda t: busta(t, .92, 1.12, 1.95, 2.55)
    c, t = corpo(posa, T, False, dh=lambda t: np.stack([0 * t, -.008 * e(t) + .004 * f(t), -.012 * f(t)], 1), busto=lambda t: qmul(ax(Y, .06 * e(t) - .16 * f(t)), ax(X, -.07 * e(t) + .07 * f(t))), testa=lambda t: qmul(ax(Y, .05 * e(t) - .14 * f(t)), qmul(ax(Z, .09 * f(t)), ax(X, -.12 * e(t) + .20 * f(t)))))
    b = (.075, .195, -.315); fb = (-.36, .60, .72); pb = (-.45, -.75, .45)
    metti(c, 'R', [FIANCO('R', 0), FIANCO('R', .08), (.55, b, fb, pb, PIZZICO), (.93, (.075, .197, -.310), fb, pb, PIZZICO), (1.13, (.30, .20, -.47), (.28, .62, -.73), (-.25, .62, .60), APERTA), (1.90, (.33, .19, -.45), (.34, .60, -.72), (-.25, .62, .60), APERTA), FIANCO('R', 2.55), FIANCO('R', T)], t, T)
    metti(c, 'L', [FIANCO('L', 0), FIANCO('L', T)], t, T); return c


def boh(posa):
    T = 2.3; e = lambda t: busta(t, .12, .48, 1.45, 2.05); c, t = corpo(posa, T, False, dh=lambda t: np.stack([.01 * e(t), -.012 * e(t), 0 * t], 1), busto=lambda t: ax(X, .05 * e(t)), testa=lambda t: qmul(ax(Z, -.24 * e(t)), qmul(ax(Y, .16 * e(t) * np.sin(6 * t)), ax(X, -.05 * e(t)))))
    for sd, k in (('R', 1), ('L', -1)):
        c['clav' + sd] = ax(Z, k * .34 * e(t)); s = lambda d: (d, (k * .375, -.040, -.255), (k * .62, .14, -.77), (k * -.10, .95, .20), APERTA)
        metti(c, sd, [FIANCO(sd, 0), FIANCO(sd, .08), s(.50), s(1.42), FIANCO(sd, 2.08), FIANCO(sd, T)], t, T, gomito=(k * .45, -.85, .15))
    return c


def tarantella(posa):
    """Otto saltelli: quattro calci alternati col tamburello in alto, poi un giro su se stessi battendolo sull'altra mano."""
    B = 9 / FPS; T = 8 * B; ph = lambda t: (t / B) % 1; giro = lambda t: 2 * PI * ss(4 * B, 7.6 * B, t)
    hop = lambda t: np.sin(PI * np.clip((ph(t) - .12) / .76, 0, 1)) ** 1.3; R = lambda t: ax(Y, giro(t))
    def piedi(sd, t, w, fq, tq):
        k = 1 if sd == 'R' else -1; n = np.floor(t / B).astype(int); mio = (n % 2) == (0 if sd == 'R' else 1); e = np.sin(PI * ph(t)) ** 1.2 * mio; a = w.copy(); a[:, 0] = k * (.095 - .02 * e); a[:, 2] = .015 - .46 * e
        a[:, 1] = w[:, 1] + .25 * e + .050 * hop(t) * ~mio; pq = ax(X, -.10 * e - .32 * hop(t) * ~mio); return qrot(R(t), a), norm(qmul(R(t), qmul(pq, fq))), norm(qmul(R(t), qmul(ax(X, -.10 * e + .05 * hop(t) * ~mio), tq)))
    c, t = corpo(posa, T, True, dh=lambda t: np.stack([0 * t, -.045 + .075 * hop(t), 0 * t], 1), bacino=lambda t: qmul(R(t), ax(Y, .16 * np.sin(PI * t / B))), busto=lambda t: qmul(ax(Y, -.20 * np.sin(PI * t / B)), qmul(ax(Z, .06 * np.sin(PI * t / B)), ax(X, .03))), testa=lambda t: qmul(ax(Z, -.10 * np.sin(PI * t / B)), ax(X, .06)), piedi=piedi)
    P = c['P']; P[:, 0, [0, 2]] = 0; w = 2 * PI / B * 2
    alto = lambda q: (q * B, (.265, .555, -.12), (-.22, .97, .02), (-.75, .05, -.65), PINZA); batti = lambda q: (q * B, (.115, .055, -.350), (-.45, .72, -.45), (-.88, -.30, .10), PINZA)
    fianco = lambda q: (q * B, (-.285, -.185, -.050), (.52, -.60, .55), (.50, .10, -.85), PUGNO); palma = lambda q, d=0: (q * B, (-.175 - d, .035 - d * .5, -.350), (.28, .80, -.50), (.95, -.18, .10), PIATTA)
    sc = lambda t: (np.zeros((len(t), 3)), ax(Y, .30 * np.sin(w * t) * busta(t, 0, .1, 3.6 * B, 4.0 * B)))
    metti(c, 'R', [alto(0), alto(1.8), alto(3.5), (4.15 * B, (.20, .16, -.36), (-.45, .72, -.45), (-.88, -.3, .1), PINZA), batti(4.5), (5.0 * B, (.21, .13, -.35), (-.45, .72, -.45), (-.88, -.3, .1), PINZA), batti(5.5), (6.0 * B, (.21, .13, -.35), (-.45, .72, -.45), (-.88, -.3, .1), PINZA), batti(6.5), alto(7.4)], t, T, scosse=sc)
    metti(c, 'L', [fianco(0), fianco(3.4), palma(4.15, .06), palma(4.5), palma(5.0, .06), palma(5.5), palma(6.0, .06), palma(6.5), fianco(7.4)], t, T, gomito=(-.8, -.45, .35)); c['scena'] = tiene('tamburello', 'handR', U * .168 + W * .066 - D_ * .034, U * .6 + W * .8, D_); return c


def pizzaiolo(posa):
    """L'impasto gira sui palmi, vola in alto e torna giu'. La traiettoria del disco esce insieme alla clip."""
    T = 3.0; a, b, g = .95, 2.05, 9.81; y0, y1 = .115, .335
    alt = lambda t: y0 + .020 * np.sin(2 * PI * t / .5) * (1 - ss(.45, .6, t)) * (t < a) - .10 * busta(t, .45, .72, .74, .90) + (y1 - y0) * busta(t, .74, a, b, b + .28)
    c, t = corpo(posa, T, True, dh=lambda t: np.stack([.015 * np.sin(2 * PI * t / T), -.012 - .060 * busta(t, .45, .72, .74, .92) + .015 * busta(t, .80, .95, 1.1, 1.4) - .035 * busta(t, 1.95, 2.25, 2.3, 2.7), 0 * t], 1), busto=lambda t: ax(X, -.05 - .05 * busta(t, .45, .72, .74, .92) + .14 * busta(t, .85, 1.1, 1.75, 2.1)), testa=lambda t: ax(X, -.24 + .72 * busta(t, .82, 1.1, 1.75, 2.12)))
    q = t.copy(); vol = (q > a) & (q < b)
    for sd, k in (('R', 1), ('L', -1)):
        h = alt(q); lar = .105 + .085 * busta(q, a, a + .25, b - .35, b - .05); K = [(float(x), (k * lar[i], h[i] + .03 * busta(x, a + .1, a + .3, b - .4, b - .1), -.385 + .03 * busta(x, a, a + .3, b - .4, b)), (-k * .22, .16, -.95), (k * .02, 1, .10), PIATTA) for i, x in enumerate(q)]
        metti(c, sd, K, t, T, gomito=(k * .40, -.90, .10))
    hR, hL = (c['P'][:, I['hand' + s]] + qrot(c['Q'][:, I['hand' + s]], np.array([k * .7071, -.7071, 0]) * .085) for s, k in (('R', 1), ('L', -1))); m = (hR + hL) / 2; m[:, 1] += .036; d = m.copy(); i0, i1 = np.argmax(q >= a), np.argmax(q >= b); dt = q[i1] - q[i0]
    for i in range(i0, i1 + 1): x = q[i] - q[i0]; v = (m[i1, 1] - m[i0, 1]) / dt + g / 2 * dt; d[i] = m[i0] * (1 - x / dt) + m[i1] * x / dt; d[i, 1] = m[i0, 1] + v * x - g / 2 * x * x
    sp = 2 * PI * 5 * t / T; e = np.where((q >= q[i0]) & (q <= q[i1]), np.sin(PI * np.clip((q - q[i0]) / dt, 0, 1)), 0)
    c['scena'] = {'id': 'impasto', 't': [[round(float(v), 3) for v in (d[i, 0], d[i, 1], d[i, 2], sp[i], .06 * np.sin(sp[i]) + .42 * e[i] * np.sin(3 * PI * (q[i] - q[i0]) / dt), 1.22 + .30 * e[i])] for i in range(len(t))]}; return c


def assolo(c):
    """Corpo dalla clip libera; le mani vanno sulla chitarra, appesa al busto."""
    T = c['dur']; t = np.arange(len(c['Q'])) / FPS; o = np.array([.055, -.125, -.292]); an = 1.20; n = np.array([-np.sin(an), np.cos(an), 0]); su = np.array([np.cos(an), np.sin(an), 0]); b = T / 8
    pl = np.sin(2 * PI * t / b); p0 = o + np.array([.098, .062, -.030]); c['D'][:] = 0
    metti(c, 'R', [(0, p0, (-.82, -.50, .27), (-.25, -.05, .97), CORDE)], t, T, gomito=(.75, -.45, .45), scosse=lambda t: (np.outer(pl, su) * .045, ax(Z, -.16 * pl)))
    z = [.30, .36, .27, .41, .33, .38, .28, .43]; K = [((i + d) * b, o + n * z[i] - np.array([.10, .99, 0]) * .078 + np.array([0, 0, -.012]), (.10, .985, .12), (.05, -.12, .99), TASTI) for i in range(8) for d in (0, .72)]
    metti(c, 'L', K, t, T, gomito=(-.55, -.80, -.10)); c['scena'] = tiene('assolo', 'chest', o, n, (0, 0, 1)); return c


def cantante(c):
    """La destra porta il microfono davanti alla bocca, la sinistra resta quella della clip."""
    T = c['dur']; t = np.arange(len(c['Q'])) / FPS; L = {n: c['Q'][:, I[n]].copy() for n in ('clavL', 'armL', 'foreL', 'handL')}
    s = tiene('microfono', 'handR', U * .082 - D_ * .032, W * .96 + U * .28, D_); f = u_((-.72, .52, -.46)); w = np.array([-.10, .62, .78]); w = u_(w - f * (w @ f)); pal = -np.cross(f, w)
    cap = np.array(s['p']) + u_(W * .96 + U * .28) * .100; b = np.array([.004, -.006, -.224]) - qrot(verso('R', f, pal), cap)    # la capsula sta davanti alla bocca
    metti(c, 'R', [(0, b, f, pal, IMPUGNA)], t, T, osso='head', gomito=(.50, -.85, .05)); c['scena'] = s; return c


NOSTRE = {'machevuoi': machevuoi, 'bacio': bacio, 'boh': boh, 'tarantella': tarantella, 'pizzaiolo': pizzaiolo}
SOPRA = {'assolo': assolo, 'cantante': cantante}
