"""Ingombro dei corpi (soldato e personaggi) e braccia che non li attraversano.

Le superfici a riposo diventano un campo di distanza per ogni parte rigida (busto, vita, bacino, testa, cosce, stinchi),
unione di tutte le figure: una clip sola va bene per tutte. Mani e avambracci sono sfere; dove entrano in un corpo,
nell'altra mano o nel suolo vengono spinti fuori, con lo spostamento reso morbido nel tempo.
"""
import json, os, pickle
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from soldier import JOINTS, FJ
from anim import N, PAR, POS, OFF, I, G, qrot, qmul, qinv, qfrom, norm, fk

H = 0.01                                                   # lato del voxel
LO, DIM = np.array([-0.55, -0.05, -0.50]), (110, 200, 100)
PARTI = {'chest': ('chest', 'neck', 'clavR', 'clavL', 'shlR', 'shlL'), 'spine': ('spine',), 'hips': ('hips', 'groR', 'groL'), 'head': ('head',),
         'thighR': ('thighR',), 'thighL': ('thighL',), 'shinR': ('shinR', 'kneR'), 'shinL': ('shinL', 'kneL')}
LA, LF = np.linalg.norm(OFF[I['foreR']]), np.linalg.norm(OFF[I['handR']])
FPOS = {n: G(p) for n, _, p in FJ}
AVAMBRACCIO = [(.18, .050), (.36, .052), (.54, .048), (.72, .043), (.88, .038), (1.0, .034)]   # frazione gomito-polso, raggio
DITA = ['thb', 'idx', 'mid', 'rng', 'pin']
RACC = [0, -.62, -.20, .22, .66]                             # di quanto ogni dito si sposta verso il medio con le dita a punta


def _punti(P, T, passo=0.006):
    """Punti fitti sulla superficie dei triangoli."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.maximum(1, np.ceil(np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1))) / passo)).astype(int)
    out = []
    for k in np.unique(n):
        m = n == k
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); ok = i + j <= k
        u, v = i[ok] / k, j[ok] / k
        out.append((a[m][:, None] * (1 - u - v)[:, None] + b[m][:, None] * u[:, None] + c[m][:, None] * v[:, None]).reshape(-1, 3))
    return np.concatenate(out)


class Corpi:
    def __new__(cls, path):
        p = path + '.pkl'                                  # i campi di distanza si calcolano una volta sola
        if os.path.exists(p) and os.path.getmtime(p) > max(os.path.getmtime(path), os.path.getmtime(__file__)):
            c = object.__new__(cls); c.__dict__ = pickle.load(open(p, 'rb')); return c
        c = object.__new__(cls); c.fai(path); pickle.dump(c.__dict__, open(p, 'wb'), 4); return c

    def fai(self, path):
        d = json.load(open(path)); self.nomi = list(d['corpi']); ossa = d['ossa']
        gr = {n: k for k, v in PARTI.items() for n in v}; self.K = list(PARTI)
        lab = np.array([self.K.index(gr[n]) if n in gr else -1 for n in ossa])
        self.occ = {}; self.vert = {}
        for f in self.nomi:
            c = d['corpi'][f]; P = np.array(c['P']).reshape(-1, 3); B = np.array(c['B']); T = np.array(c['T']).reshape(-1, 3)
            v = np.zeros(DIM, bool); q = np.floor((_punti(P, T) - LO) / H).astype(int); q = q[((q >= 0) & (q < DIM)).all(1)]; v[tuple(q.T)] = True
            v = nd.binary_closing(np.pad(v, 3), iterations=2)[3:-3, 3:-3, 3:-3]
            v = nd.binary_fill_holes(v); w = np.argwhere(v); l = lab[B][cKDTree(P).query(LO + (w + .5) * H)[1]]
            for k, n in enumerate(self.K):
                o = np.zeros(DIM, bool); o[tuple(w[l == k].T)] = True; self.occ[f, n] = o
                self.vert[f, n] = P[lab[B] == k]
        self.sdf = {n: self._sdf(np.any([self.occ[f, n] for f in self.nomi], 0)) for n in self.K}
        self.solo = {(f, n): (self._sdf(self.occ[f, n])[0], None) for f in self.nomi for n in self.K}; self.occ = None

    @staticmethod
    def _sdf(o):
        d = nd.distance_transform_edt(~o) - nd.distance_transform_edt(o)
        d = d * H - np.sign(d) * H / 2; g = np.stack(np.gradient(nd.gaussian_filter(d, 1.0), H), 0)
        return d.astype(np.float32), g.astype(np.float32)

    def campo(self, n, f=None):
        return self.sdf[n] if f is None else self.solo[f, n]

    def dist(self, n, Q, P, x, f=None, grad=True):
        """x: (F, K, 3) nel mondo. Distanza con segno dalla parte n e direzione per uscirne."""
        q = np.broadcast_to(Q[:, None, I[n]], x.shape[:-1] + (4,)); l = qrot(qinv(q), x - P[:, None, I[n]]) + POS[I[n]]
        c = np.moveaxis((l - LO) / H - .5, -1, 0); D, Gr = self.campo(n, f)
        d = nd.map_coordinates(D, c, order=1, mode='nearest')
        fuori = np.maximum(0, np.maximum(-c, c - (np.array(DIM) - 1)[:, None, None])).max(0) * H; d = d + fuori
        if not grad: return d
        g = np.stack([nd.map_coordinates(Gr[i], c, order=1, mode='nearest') for i in range(3)], -1); g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
        return d, qrot(q, g)

    def basso(self, Q, P, parti=None, f=None):
        """Quota del punto piu' basso del corpo, fotogramma per fotogramma."""
        m = np.full(len(Q), 9.0)
        for g in ([f] if f else self.nomi):
            for n in parti or self.K:
                v = self.vert[g, n]; v = v[::3] if len(v) > 900 else v
                m = np.minimum(m, (qrot(np.broadcast_to(Q[:, None, I[n]], (len(Q), len(v), 4)), v - POS[I[n]]) + P[:, None, I[n]])[..., 1].min(1))
        return m


# ------------------------------------------------------------------ mano: palmo e dita piegate, in sfere
def mano(Qh, D, sd):
    """Centri (F, K, 3) rispetto al polso e raggi. D: (F, 11): cinque coppie (nocca, seconda falange) e quanto le dita si
    raccolgono a punta. Per il pollice il primo angolo e' l'opposizione: gira attorno all'asse della mano verso il palmo."""
    k = 1 if sd == 'R' else -1; F = len(Qh); w = POS[I['hand' + sd]]
    u, t, n = np.array([k * .7071, -.7071, 0]), np.array([0, 0, -1.0]), np.array([k * .7071, .7071, 0])
    c, r = [], []
    for a, b in ((.025, -.012), (.025, .014), (.055, -.022), (.055, .022), (.082, -.020), (.082, .024)): c.append(np.tile(u * a + t * b - n * .004, (F, 1))); r.append(.019)
    ax = lambda v, a: np.concatenate([v * np.sin(a / 2)[:, None], np.cos(a / 2)[:, None]], 1)
    for i, d in enumerate(DITA):
        j = [FPOS[f'{d}{m}{sd}'] - w for m in (1, 2, 3)]; o = [j[0], j[1] - j[0], j[2] - j[1], (j[2] - j[1]) * .85]
        q = ax(u, -k * D[:, 0]) if i == 0 else ax(n, k * RACC[i] * D[:, 10]); p = np.tile(o[0], (F, 1)); c.append(p); r.append(.013)
        for m, an in enumerate((D[:, 2 * i] * (i > 0), D[:, 2 * i + 1], D[:, 2 * i + 1] * .7)):
            q = qmul(q, ax(np.array([0, 0, 1.0]), -k * an)); p = p + qrot(q, o[m + 1]); c.append(p); r.append(.0105)
    c = np.stack(c, 1); return qrot(np.broadcast_to(Qh[:, None], c.shape[:-1] + (4,)), c), np.array(r)


def braccio(Q, P, sd, Hn, pole):
    """Due ossa: polso su Hn, gomito dalla parte di pole. La mano tiene la sua rotazione."""
    a, f, h = I['arm' + sd], I['fore' + sd], I['hand' + sd]; S = P[:, a]; d = Hn - S; L = np.linalg.norm(d, axis=1, keepdims=True); u = d / L; L = np.clip(L, .16, (LA + LF) * .995)
    x = (LA * LA - LF * LF + L * L) / (2 * L); y = np.sqrt(np.maximum(0, LA * LA - x * x)); p = pole - S; p = p - u * (p * u).sum(1, keepdims=True); p /= np.maximum(np.linalg.norm(p, axis=1, keepdims=True), 1e-6)
    E = S + u * x + p * y; A = S + u * L
    for b, off, v in ((a, OFF[f], E - S), (f, OFF[h], A - E)): Q[:, b] = norm(qmul(qfrom(qrot(Q[:, b], off), v), Q[:, b]))
    P[:, f] = E; P[:, h] = A


def liscia(x, s, ciclo):
    return nd.gaussian_filter1d(x, s, axis=0, mode='wrap' if ciclo else 'nearest') if s > 0 and len(x) > 3 else x


def polso(Q, sd, mx=1.35):
    """Il polso non si piega oltre mx rispetto all'avambraccio."""
    a, b = Q[:, I['fore' + sd]], Q[:, I['hand' + sd]]; r = qmul(qinv(a), b); r = np.where(r[:, 3:] < 0, -r, r); an = 2 * np.arccos(np.clip(r[:, 3], -1, 1))
    k = np.minimum(1, mx / np.maximum(an, 1e-6)); s = np.sin(an / 2 * k) / np.maximum(np.sin(an / 2), 1e-6); Q[:, I['hand' + sd]] = norm(qmul(a, np.concatenate([r[:, :3] * s[:, None], np.cos(an / 2 * k)[:, None]], 1)))


def libera(C, c, altri=(), giri=110, aria=.004, suolo=True, sigma=1.6, salta=()):
    """Porta mani e avambracci fuori da corpi, suolo e dall'altro braccio. altri: solidi in piu' (funzioni distanza)."""
    Q, P, D, ciclo = c['Q'], c['P'], c['D'], c['loop']; F = len(Q); S = {}
    for s in 'RL': S[s] = dict(H0=P[:, I['hand' + s]].copy(), E0=P[:, I['fore' + s]].copy(), dH=np.zeros((F, 3)), dE=np.zeros((F, 3)), q=Q[:, I['hand' + s]].copy())
    # dove la sorgente attraversa il corpo da parte a parte non c'e' un verso giusto per uscire: si passa dai fotogrammi buoni vicini
    qc = Q[:, I['chest']]; pc = P[:, I['chest']]
    for s in 'RL':
        E, W = S[s]['E0'], S[s]['H0']; x = np.stack([E * .6 + W * .4, E * .3 + W * .7, W, W + qrot(S[s]['q'], np.array([(1 if s == 'R' else -1) * .7071, -.7071, 0]) * .08)], 1)
        fondo = np.max([-C.dist(n, Q, P, x, None, False).min(1) for n in ('chest', 'spine', 'hips', 'head')], 0) > .012; fondo = nd.binary_dilation(fondo, iterations=2) if fondo.any() else fondo
        if fondo.any() and not fondo.all():
            i = np.arange(F); b = i[~fondo]
            for k in ('H0', 'E0'):
                l = qrot(qinv(qc), S[s][k] - pc); l = np.stack([np.interp(i, b, l[b, j], period=F if ciclo else None) for j in range(3)], 1); S[s][k] = pc + qrot(qc, l)

    def posa():
        for s in 'RL': braccio(Q, P, s, S[s]['H0'] + S[s]['dH'], S[s]['E0'] + S[s]['dE']); Q[:, I['hand' + s]] = S[s]['q']; polso(Q, s)
    def sfere(s):
        E, W = P[:, I['fore' + s]], P[:, I['hand' + s]]; m, r = mano(Q[:, I['hand' + s]], D[:, 0 if s == 'R' else 1], s)
        t = np.array([a[0] for a in AVAMBRACCIO]); f = E[:, None] + (W - E)[:, None] * t[None, :, None]
        return np.concatenate([f, W[:, None] + m], 1), np.concatenate([[a[1] for a in AVAMBRACCIO], r]), np.concatenate([t, np.ones(m.shape[1])])
    for g in range(giri):
        posa(); X = {s: sfere(s) for s in 'RL'}; mxp = 0
        for s in 'RL':
            x, r, t = X[s]; best = np.zeros(F); v = np.zeros((F, 3)); tt = np.ones(F)
            def prova(d, n):
                nonlocal best, v, tt
                p = r[None] + aria - d; i = p.argmax(1); q = np.arange(F); m = p[q, i] > best
                best = np.where(m, p[q, i], best); v = np.where(m[:, None], n[q, i], v); tt = np.where(m, t[i], tt)
            for n in C.K:
                if (s, n) in salta or n in salta: continue
                prova(*C.dist(n, Q, P, x))
            for fn in altri: prova(*fn(Q, P, x))
            if suolo: prova(x[..., 1], np.broadcast_to([0, 1.0, 0], x.shape))
            y, ry, _ = X['L' if s == 'R' else 'R']; d = x[:, :, None] - y[:, None]; L = np.linalg.norm(d, axis=-1); k = (L - ry).reshape(F, x.shape[1], -1); j = k.argmin(-1); a = np.take_along_axis(k, j[..., None], -1)[..., 0]
            nn = np.take_along_axis(d, j[..., None, None], 2)[:, :, 0]; nn = nn / np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-6); prova(a + (r[None] + aria - a) * .5, nn)
            push = v * best[:, None]; mxp = max(mxp, best.max()); push = np.maximum(best, 1e-9)[:, None] * v
            S[s]['pH'] = push * (.25 + .75 * tt)[:, None]; S[s]['pE'] = push * (1.2 * (1 - tt))[:, None]
        for s in 'RL':
            sg = sigma if g < giri - 14 else .5
            for a, b in (('dH', 'pH'), ('dE', 'pE')): S[s][a] = liscia(S[s][a] + S[s][b] * 1.0, sg if g % 3 == 0 else 0, ciclo)
        if mxp < aria * .5 + .0005 and g > 4: break
    posa(); fk(Q, P); return c


def misura(C, c):
    """Quanto mani e avambracci entrano ancora in ogni figura (mm), e fra loro."""
    Q, P, D = c['Q'], c['P'], c['D']; out = {}; X = {}
    for s in 'RL':
        E, W = P[:, I['fore' + s]], P[:, I['hand' + s]]; m, r = mano(Q[:, I['hand' + s]], D[:, 0 if s == 'R' else 1], s); t = np.array([a[0] for a in AVAMBRACCIO])
        X[s] = np.concatenate([E[:, None] + (W - E)[:, None] * t[None, :, None], W[:, None] + m], 1), np.concatenate([[a[1] for a in AVAMBRACCIO], r])
        for f in C.nomi:
            for n in C.K:
                p = X[s][1][None] - C.dist(n, Q, P, X[s][0], f, False); v = p.max() * 1000
                if v > out.get(f, (0,))[0]: i = np.unravel_index(p.argmax(), p.shape); out[f] = (round(float(v), 1), s, n, int(i[0]), int(i[1]))
    d = np.linalg.norm(X['R'][0][:, :, None] - X['L'][0][:, None], axis=-1) - X['R'][1][None, :, None] - X['L'][1][None, None]; out['mani'] = round(float(-d.min() * 1000), 1)
    return out
