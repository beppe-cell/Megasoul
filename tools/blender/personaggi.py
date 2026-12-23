"""Personaggi interi per il negozio: dalla scultura al modello di gioco, sullo stesso scheletro del soldato.

Ogni personaggio e' un file pg_<nome>.py con la lista CAPI: un capo dice che forma ha, a quali ossa si attacca, quanti triangoli gli spettano.
Cartelle: <base> contiene corpo.npz, panno.npz e campi.npz del soldato; <lavoro> riceve tutto il resto.

uso: python personaggi.py base    <base> <mpfb/data>                          corpo intero e corpo femminile come campi di distanza
     python personaggi.py scolpi  <nome> <base> <lavoro> [passo] [capi]       capi ad alta risoluzione
     python personaggi.py guarda  <nome> <base> <lavoro> <viste>              render di controllo
     python personaggi.py leggero <nome> <base> <lavoro> corpo|braccia        modello di gioco, UV, livelli, GLB
     python personaggi.py cuoci   <nome> <base> <lavoro> corpo|braccia <passata>   color, orm, normal, ao (si lanciano insieme)
     python personaggi.py unisci  <nome> <base> <lavoro> corpo|braccia
"""
import sys, os, math, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from sdf import *
import soldier
from soldier import SH, EL, WR, HIP, KN, AN, TOE, FING, FR, HR, U, W_, N_, hp, hand_local, noise, limb, F

LIVELLI = (1.0, 0.36, 0.105)
LATO = {'corpo': 2048, 'braccia': 1024}
B = {}   # cartella di base, riempita all'avvio
_C = {}


def campo(n):
    """Distanza da: tela (tuta del soldato), testa, nudo (corpo intero), donna."""
    if n not in _C:
        from campi import Field
        f = 'campi.npz' if n in ('tela', 'testa') else 'campi2.npz'
        _C[n] = Field(np.load(os.path.join(B['dir'], f)), n)
    return _C[n]


# ------------------------------------------------------------------ riferimenti locali
class Asse:
    """Riferimento di un arto: t lungo l'osso (metri da a), p verso l'esterno, q verso davanti."""

    def __init__(self, a, b):
        self.a, self.b = V(*a), V(*b)
        d = self.b - self.a
        self.L = float(np.linalg.norm(d)); d = d / self.L
        u = np.cross(d, V(0, 1, 0)); u = u / np.linalg.norm(u)
        if u[0] < 0: u = -u
        w = np.cross(u, d); w = w if w[1] > 0 else -w
        self.d, self.u, self.w = d.astype(F), u.astype(F), w.astype(F)
        self.R = np.stack([self.d, self.u, self.w], 1)

    def __call__(self, x, y, z):
        px, py, pz = x - self.a[0], y - self.a[1], z - self.a[2]
        return tuple(px * e[0] + py * e[1] + pz * e[2] for e in (self.d, self.u, self.w))

    def p(self, t, p=0, q=0):
        return tuple(float(k) for k in self.a + self.d * t + self.u * p + self.w * q)

    def box(self, c, h, r=0.004, giro=None):
        return box(self.p(*c), h, r, self.R if giro is None else (self.R @ rot(*giro)).astype(F))

    def cil(self, t0, t1, prof, e=0.004, n=2.0, giu=0.0):
        """Solido lungo l'osso: prof(t) -> (centro p, centro q, raggio p, raggio q); n = quanto e' squadrata la sezione (2 = ellisse)."""
        ts = np.linspace(t0, t1, 9); P = np.array([[float(k) for k in prof(np.float32(t))] for t in ts])
        R = float((np.abs(P[:, :2]) + P[:, 2:]).max()) * 1.45 + 0.01
        ends = np.stack([self.a + self.d * t0, self.a + self.d * t1])
        lo, hi = ends.min(0) - R, ends.max(0) + R

        def fn(x, y, z):
            t, p, q = self(x, y, z)
            cp, cq, rp, rq = prof(np.clip(t, t0, t1))
            m = np.minimum(rp, rq)
            a, b = np.abs((p - cp) / rp), np.abs((q - cq) / rq)
            r = (a ** n + b ** n) ** (1.0 / n) if n != 2 else np.sqrt(a * a + b * b)
            side = (r - 1) * m
            cap = np.maximum(t0 - t, t - t1)
            s, c = np.broadcast_arrays(side + e, cap + e)
            return np.minimum(np.maximum(s, c), 0) + np.sqrt(np.maximum(s, 0) ** 2 + np.maximum(c, 0) ** 2) - e
        return V(*lo), V(*hi), fn


BR, AV, CO, ST = Asse(SH, EL), Asse(EL, WR), Asse(HIP, KN), Asse(KN, AN)
costante = lambda *v: (lambda t: v)


def retta(t0, a, t1, b):
    """Profilo che va da a (in t0) a b (in t1)."""
    a, b = np.array(a, F), np.array(b, F)
    return lambda t: tuple(a[i] + (b[i] - a[i]) * np.clip((t - t0) / (t1 - t0), 0, 1) for i in range(4))


def curva(*nodi):
    """Profilo per punti: (t, cp, cq, rp, rq) ..."""
    N = np.array(nodi, F)
    return lambda t: tuple(np.interp(t, N[:, 0], N[:, i]).astype(F) if np.ndim(t) else F(np.interp(t, N[:, 0], N[:, i])) for i in range(1, 5))


def guscio(sp, regione, base, k=0.004, lo=(-0.6, -0.24, 0.0), hi=(0.6, 0.24, 1.8), dentro=0.012):
    """Strato di spessore sp sopra un corpo, ritagliato da una regione (negativa dentro)."""
    def fn(x, y, z):
        d = base(x, y, z)
        s = sp(x, y, z) if callable(sp) else sp
        r = np.broadcast_to(regione(x, y, z), d.shape)
        return smax(smax(d - s, -d - dentro, 0.002), r, k)
    return V(*lo), V(*hi), fn


def davanti(base, x, z, verso=1):
    """y della superficie di un corpo, vista da davanti (verso=1) o da dietro (-1), nel punto (x, z)."""
    y = 0.30 * verso; X, Z = np.array([[[x]]], F), np.array([[[z]]], F)
    for _ in range(80): y -= verso * 0.8 * float(base(X, np.array([[[y]]], F), Z)[0, 0, 0])
    return y


def tronco(v, put, W):
    """Pesi del tronco: bacino, vita, petto e un po' di clavicola, uguali per tutto cio' che lo veste."""
    z, X = v[:, 2], np.abs(v[:, 0]); h, b = step(z, 1.09, 1.00), step(z, 1.06, 1.24); c = step(z, 1.40, 1.46) * step(X, 0.05, 0.12) * 0.40
    put('hips', h * (1 - c)); put('spine', (1 - h) * (1 - b) * (1 - c)); put('chest', (1 - h) * b * (1 - c)); put('clav*', c)


def falda_pesi(v, put, W):
    """Pesi di falde e lembi appesi alla vita: bacino in alto, cosce in basso."""
    x, z = v[:, 0], v[:, 2]; a = step(z, 1.035, 0.965); b = step(z, 0.975, 0.880); r = step(x, -0.055, 0.055)
    put('hips', 1 - a); put('groR', a * (1 - b) * r); put('groL', a * (1 - b) * (1 - r)); put('thighR', a * b * r); put('thighL', a * b * (1 - r))


def due_gambe(v, put, W):
    """Pesi della tuta, ma sotto il cavallo ogni gamba del pantalone segue solo la sua coscia."""
    import rig
    W[:] = TU().weights(v, 12, 0.016); s = step(v[:, 2], 0.900, 0.835); D = v[:, 0] >= 0
    for b in [q[:-1] for q in rig.BI if q.endswith('R') and q[:-1] + 'L' in rig.BI]:
        for lato, mio, suo in ((D, 'R', 'L'), (~D, 'L', 'R')): i, j = rig.BI[b + mio], rig.BI[b + suo]; m = W[lato, j] * s[lato]; W[lato, i] += m; W[lato, j] -= m


def mosso(base, f, a, seme=0):
    """Corpo con pieghe morbide: lo strato che ci sta sopra ondeggia tutto insieme e non si buca."""
    return lambda x, y, z: base(x, y, z) - (noise(x, y, z, f, seme) - 0.5) * a


def solco(d, w=0.0012, h=0.0016):
    """Linea incisa: d = distanza dalla linea."""
    return -h * np.exp(-(d / w) ** 4)


def pitta(col, prm, d, st, m=0.0011):
    """Dipinge uno stile dove d < 0, con il bordo sfumato su 2 m."""
    t = np.clip(0.5 - d / (2 * m), 0, 1).astype(F)[:, None]
    col[:] = col * (1 - t) + np.array([*st.color, st.camo], F) * t
    prm[:] = prm * (1 - t) + np.array([st.rough, st.metal, st.weave, st.tint], F) * t


def tratto(u, v, pts, w0, w1=None):
    """Distanza da una spezzata disegnata su (u, v), con lo spessore che va da w0 a w1."""
    w1 = w0 if w1 is None else w1; P = np.array(pts, F); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s /= s[-1]; best = np.full(np.shape(u), 9.0, F)
    for a, b, sa, sb in zip(P[:-1], P[1:], s[:-1], s[1:]):
        e = b - a; t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / max(float(e @ e), 1e-12), 0, 1); k = sa + (sb - sa) * t
        best = np.minimum(best, np.hypot(u - a[0] - e[0] * t, v - a[1] - e[1] * t) - (w0 + (w1 - w0) * k))
    return best


def onde(u, v, s):
    """Motivo a squame d'onda: distanza dal bordo degli archi, s = raggio di una squama."""
    d, fatto = np.full(np.shape(u), 9.0, F), np.zeros(np.shape(u), bool); j0 = np.floor(v / (s / 2)).astype(int)
    for k in range(-2, 1):   # le squame piu' basse stanno sopra
        j = j0 + k; o = s * (j & 1); r = np.hypot((u - o + s) % (2 * s) - s, v - j * s / 2); q = (r < s) & ~fatto
        d[q] = np.min([np.abs(r[q] - s * f) for f in (0.99, 0.70, 0.40)], axis=0); fatto |= q
    return d


# ------------------------------------------------------------------ stili: colore, ruvidita', metallo, trama, usura degli spigoli, luce propria
class Stile(Style):
    def __init__(self, color, rough=0.6, metal=0.0, weave=0.0, usura=0.0, luce=0.0):
        super().__init__(color, rough, metal, camo=usura, weave=weave, tint=luce)


class Capo(Garment):
    """peso: 'r:osso' (rigido; con * va col lato), 'tela', 'mano', 'stivale', 'collo', 'busto', 'cintura', oppure funzione(v) -> pesi.
    tri: triangoli da vicino. braccia: entra nelle braccia in prima persona. tinta(x, y, z, col, prm): ritocca i colori punto per punto."""

    def __init__(self, name, peso, tri, disp=None, passo=1.0, braccia=False, tinta=None, gabbia=0.008, uv=1.0, lod=1.4, tieni=300):
        super().__init__(name, disp)
        self.leggera = None   # funzione che da' il modello leggero gia' pronto (punti, triangoli)
        self.peso, self.tri, self.passo, self.braccia, self.tinta, self.gabbia, self.uv, self.lod, self.tieni = peso, tri, passo, braccia, tinta, gabbia, uv, lod, tieni


    def mesh(self, h):
        """Come il capo del soldato, ma dove due colori si toccano il confine e' sfumato su un passo di griglia: niente seghettature."""
        v, f, col, prm = super().mesh(h)
        x, y, z = v.T; n = len(v); d1, d2 = np.full(n, 1e3, F), np.full(n, 1e3, F); i1, i2 = np.zeros(n, int), np.zeros(n, int); m = 0.02
        S, chi = [], []
        for (sh, st, _) in self.parts:
            if st not in S: S.append(st)
            chi.append(S.index(st))
        D = np.full((len(S), n), 1e3, F)
        for (sh, _, _), k in zip(self.parts, chi):
            q = np.all((v > sh[0] - m) & (v < sh[1] + m), axis=1)
            if q.any(): D[k, q] = np.minimum(D[k, q], sh[2](x[q], y[q], z[q]))
        A = np.array([[*q.color, q.camo] for q in S], F); P = np.array([[q.rough, q.metal, q.weave, q.tint] for q in S], F)
        o = np.argsort(D, axis=0); r = np.arange(n); i1 = o[0]; i2 = o[min(1, len(S) - 1)]
        t = np.clip(0.5 + 0.5 * (D[i2, r] - D[i1, r]) / (0.8 * h), 0.5, 1)[:, None] if len(S) > 1 else np.ones((n, 1), F)
        return v, f, A[i1] * t + A[i2] * (1 - t), P[i1] * t + P[i2] * (1 - t)


STANDARD = 0.0025


def scolpisci(a):
    nome, base, out, passo, capo = a
    B['dir'] = base; soldier.SRC = base
    c = {q.name: q for q in importlib.import_module('pg_' + nome).capi()}[capo]
    t = time.time()
    v, f, col, prm = c.mesh(STANDARD * c.passo * passo)
    if c.tinta: col, prm = c.tinta(*v.T, col.copy(), prm.copy())
    # il modello leggero nasce dalla forma senza solchi ne' soffietti: quelli li porta la texture
    c.disp = None; lv, lf = Garment.mesh(c, STANDARD * c.passo * passo)[:2] if capo not in getattr(importlib.import_module('pg_' + nome), 'RUVIDI', ()) else (v, f)
    np.savez(f'{out}/{nome}-{capo}.npz', v=v, f=f, col=col, prm=prm, lv=lv, lf=lf)
    print(f'{capo}: {len(f)} tri, {time.time() - t:.1f}s', flush=True)


# ------------------------------------------------------------------ pesi
def pesi(c, v):
    import rig
    R = v[:, 0] >= 0
    W = np.zeros((len(v), len(rig.BONES)), np.float32)

    def put(b, w):
        if b.endswith('*'):
            W[R, rig.BI[b[:-1] + 'R']] += w[R]; W[~R, rig.BI[b[:-1] + 'L']] += w[~R]
        else: W[:, rig.BI[b]] += w
    p = c.peso
    if callable(p): p(v, put, W)
    elif p[:2] == 'r:': put(p[2:], np.ones(len(v), np.float32))
    elif p == 'tela': W[:] = TU().weights(v, 12, 0.016)
    elif p == 'morbida': W[:] = TU().weights(v, 40, 0.035)
    elif p in ('mano', 'stivale', 'collo', 'busto', 'cintura'):
        return PESI_SOLDATO()({'mano': 'gloves', 'stivale': 'boots', 'collo': 'head', 'busto': 'vest', 'cintura': 'belt'}[p], v)
    else: raise ValueError(p)
    W = np.maximum(W, 0)
    i = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, i, 1)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6); i[w < 1e-3] = 0; w[w < 1e-3] = 0
    return i, w / w.sum(1, keepdims=True)


def PESI_SOLDATO():
    """Regole del soldato: tenute da parte, perche' durante l'esportazione rig.weights viene sostituita."""
    import rig
    if 'pesi' not in _C: _C['pesi'] = rig.weights
    return _C['pesi']


def TU():
    import rig
    if rig.TU is None: rig.TU = rig.Tuta(B['dir'])
    return rig.TU


# ------------------------------------------------------------------ materiale: colori dei vertici, spigoli consumati, sporco, trama
def materiale():
    import bpy
    m = bpy.data.materials.new('alto'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new

    def attr(n):
        a = N('ShaderNodeAttribute'); a.attribute_name = n; return a

    def mt(op, a, b=None, clamp=False):
        q = N('ShaderNodeMath'); q.operation, q.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]

    def mix(f, a, b, blend='MIX'):
        q = N('ShaderNodeMix'); q.data_type, q.blend_type = 'RGBA', blend
        for s, v in ((q.inputs[0], f), (q.inputs[6], a), (q.inputs[7], b)):
            if isinstance(v, (int, float)): s.default_value = v if s.type == 'VALUE' else (v, v, v, 1)
            elif isinstance(v, tuple): s.default_value = (*v, 1)
            else: L(v, s)
        return q.outputs[2]

    def nz(sc, det, off):
        mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (off, off * 1.7, off * 0.6)
        L(N('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        t = N('ShaderNodeTexNoise'); t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = sc, det
        L(mp.outputs[0], t.inputs['Vector']); return t.outputs[0]

    def ramp(v, a, b):
        q = N('ShaderNodeMapRange'); q.inputs['From Min'].default_value, q.inputs['From Max'].default_value = a, b
        L(v, q.inputs['Value']); return q.outputs[0]
    col, prm = attr('Col'), attr('Prm')
    s = N('ShaderNodeSeparateColor'); L(prm.outputs['Color'], s.inputs[0])
    rough, metal, weave, luce, usura = s.outputs[0], s.outputs[1], s.outputs[2], prm.outputs['Alpha'], col.outputs['Alpha']
    c = col.outputs['Color']
    spenta = mt('SUBTRACT', 1.0, luce, True)
    # tono che varia un poco, macchie larghe
    c = mix(mt('MULTIPLY', ramp(nz(6, 5, 2.0), 0.42, 0.72), mt('MULTIPLY', spenta, 0.20)), c, mix(1.0, c, (0.55, 0.52, 0.48), 'MULTIPLY'))
    # spigoli consumati: dove la superficie e' convessa torna il materiale sotto
    pt = N('ShaderNodeNewGeometry').outputs['Pointiness']
    ed = mt('MULTIPLY', mt('MULTIPLY', ramp(pt, 0.525, 0.565), ramp(nz(45, 6, 3.0), 0.38, 0.58)), usura, True)
    gr = mt('MULTIPLY', ramp(nz(120, 8, 11.0), 0.655, 0.70), mt('MULTIPLY', usura, 0.7), True)
    ed = mt('MAXIMUM', ed, gr)
    c = mix(ed, c, (0.32, 0.31, 0.30)); metal = mix(ed, metal, 0.85); rough = mix(ed, rough, 0.38)
    # trama a tela
    u = N('ShaderNodeTexCoord').outputs['Object']

    def wave(d, sc):
        q = N('ShaderNodeTexWave'); q.bands_direction = d; q.inputs['Scale'].default_value = sc; L(u, q.inputs['Vector']); return q.outputs[1]
    weft = mt('MULTIPLY', mt('ADD', wave('Z', 210), mt('ADD', wave('X', 210), wave('Y', 210))), 0.33)
    hgt = mt('MULTIPLY', mt('ADD', weft, mt('MULTIPLY', nz(1500, 2, 1.0), 0.7)), weave)
    c = mix(mt('MULTIPLY', mt('MULTIPLY', mt('SUBTRACT', 1.0, weft), weave), 0.18, True), c, (0, 0, 0))
    # polvere in basso
    ps = N('ShaderNodeSeparateXYZ'); L(u, ps.inputs[0])
    dust = mt('MULTIPLY', ramp(ps.outputs[2], 0.42, 0.0), ramp(nz(14, 6, 4.0), 0.36, 0.66))
    c = mix(mt('MULTIPLY', mt('MULTIPLY', dust, 0.40), spenta), c, (0.23, 0.185, 0.13))
    ao = N('ShaderNodeAmbientOcclusion'); ao.name = 'AO'; ao.samples = 8; ao.inputs['Distance'].default_value = 0.018
    c = mix(mt('MULTIPLY', mt('MULTIPLY', mt('SUBTRACT', 1.0, ao.outputs['AO']), 0.75, True), spenta), c, (0.008, 0.007, 0.006))
    rr = mt('MAXIMUM', 0.04, mt('MINIMUM', mt('ADD', rough, mt('MULTIPLY', mt('SUBTRACT', nz(60, 4, 7.0), 0.5), 0.16)), 1.0))
    bmp = N('ShaderNodeBump'); bmp.inputs['Distance'].default_value = 0.0006; L(hgt, bmp.inputs['Height'])
    b = N('ShaderNodeBsdfPrincipled'); out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); em.name = 'EM'
    # canale blu: fino a 0,8 il metallo, da 0,9 in su la luce propria
    cc = N('ShaderNodeCombineColor'); cc.inputs[0].default_value = 1; L(rr, cc.inputs[1])
    L(mt('MAXIMUM', mt('MULTIPLY', metal, 0.8), luce), cc.inputs[2])
    L(rr, b.inputs['Roughness']); L(metal, b.inputs['Metallic']); L(bmp.outputs[0], b.inputs['Normal']); L(c, b.inputs['Base Color'])
    L(c, b.inputs['Emission Color']); L(mt('MULTIPLY', luce, 2.2), b.inputs['Emission Strength']); L(b.outputs[0], out.inputs[0])

    def show(k):
        for l in list(em.inputs[0].links): nt.links.remove(l)
        if k == 'bsdf': L(b.outputs[0], out.inputs[0])
        else: L({'color': c, 'orm': cc.outputs[0]}[k], em.inputs[0]); L(em.outputs[0], out.inputs[0])
    return m, show


VISTE = {'davanti': ((0, 0, 0.93), (1.0, 4.6, 1.30), (560, 980), 78), 'dietro': ((0, 0, 0.93), (-1.6, -4.4, 1.45), (560, 980), 78), 'lato': ((0, 0, 0.93), (4.6, 0.6, 1.2), (560, 980), 78),
         'busto': ((0, 0.02, 1.47), (0.62, 1.70, 1.62), (820, 820), 62), 'schiena': ((0, 0.0, 1.42), (-0.75, -1.70, 1.62), (820, 820), 60), 'mano': (tuple(V(*WR) + U * 0.05), tuple(V(*WR) + U * 0.08 + N_ * 0.32 + V(0, 0.30, 0)), (820, 620), 55),
         'palmo': (tuple(V(*WR) + U * 0.05), tuple(V(*WR) + U * 0.08 - N_ * 0.30 + V(0, 0.28, 0)), (820, 620), 55), 'viso': ((0, 0.03, 1.66), (0.34, 0.98, 1.69), (700, 700), 70), 'profilo': ((0, 0.02, 1.66), (1.05, 0.20, 1.69), (700, 700), 70),
         'gambe': ((0.05, 0, 0.50), (0.9, 2.3, 0.75), (620, 900), 72), 'piede': ((0.12, 0.03, 0.10), (0.75, 0.62, 0.34), (640, 520), 62)}


def guarda(nome, base, out, viste):
    from kit import reset, studio, shoot
    from soldier import np_mesh
    sc = reset(); m, _ = materiale()
    solo = os.environ.get('CAPI', '').split(',') if os.environ.get('CAPI') else None
    for c in importlib.import_module('pg_' + nome).capi():
        if solo and c.name not in solo: continue
        z = np.load(f'{out}/{nome}-{c.name}.npz'); np_mesh(c.name, z['v'], z['f'], m, {'Col': z['col'], 'Prm': z['prm']})
    studio(sc, key=(2.4, 3.0, 3.6), strength=1.5)
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 2))
    for n in viste:
        t, f, size, lens = VISTE[n]; shoot(sc, f'{out}/{nome}_{n}.png', t, f, size=size, lens=lens, samples=12)


# ------------------------------------------------------------------ modello leggero
def fuori(v, q, P, Fc, su=0.055, giu=0.06):
    """Porta la griglia della tuta sulla superficie scolpita, lungo la normale; le gambe si scostano per non toccarsi."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    largo = lambda p, s=1: np.stack([p[:, 0] + s * np.sign(p[:, 0]) * 0.045 * step(p[:, 2], 0.900, 0.835) * (np.abs(p[:, 0]) < 0.32), p[:, 1], p[:, 2]], 1)
    w, P = largo(v), largo(P)
    tr = BVHTree.FromPolygons(P.tolist(), Fc.tolist())
    c = np.cross(w[q[:, 2]] - w[q[:, 0]], w[q[:, 3]] - w[q[:, 1]]); N = np.zeros_like(w)
    for k in range(4): np.add.at(N, q[:, k], c)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    d = np.full(len(w), np.nan)
    for i, (p, m) in enumerate(zip(w, N)):
        for up in (su, su * 0.5, 0.012):
            h, hn, _, t = tr.ray_cast(Vector(p + m * up), Vector(-m), up + giu)
            if h is not None and hn.dot(Vector(m)) > 0.2: d[i] = up - t; break
    a = [[] for _ in w]
    for f in q:
        for k in range(4): a[f[k]] += [f[k - 1], f[(k + 1) % 4]]
    for _ in range(14):   # dove il raggio non trova niente (ascelle, cavallo, pieghe) si parte dall'altezza dei vicini e si cerca il punto piu' vicino
        nuovi = {}
        for i in np.flatnonzero(np.isnan(d)):
            k = d[a[i]]; k = k[~np.isnan(k)]
            if len(k):
                p = w[i] + N[i] * k.mean(); h = tr.find_nearest(Vector(p))
                if abs(v[i, 0]) < 0.06 and 0.60 < v[i, 2] < 0.90: nuovi[i] = k.mean(); continue   # interno coscia: a riposo le gambe si toccano e la superficie non c'e'
                if h[0] is not None and h[3] < 0.022: nuovi[i] = k.mean() + float(np.clip((np.array(h[0]) - p) @ N[i], -0.010, 0.010))
        if not nuovi: break
        for i, u in nuovi.items(): d[i] = u
    ok = ~np.isnan(d)
    s = np.array([0.7 * d[i] + 0.3 * np.nanmean(np.r_[d[a[i]], d[i]]) if ok[i] else np.nan for i in range(len(w))])
    return v + N * np.nan_to_num(s)[:, None], ok


def raddrizza(o, v, f):
    """La riduzione a volte rovescia dei triangoli (schegge scure): fa collassare il loro lato piu' corto finche' spariscono."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    tr = BVHTree.FromPolygons(v.tolist(), f.tolist()); b = bmesh.new(); b.from_mesh(o.data); n = 0

    def storta(p, g):
        a = p.calc_area()
        if a < 1e-10: return True
        c = p.calc_center_median(); h = tr.find_nearest(c); k = h[1].dot(p.normal)
        if g < 4 and k < 0.5 and a < 1.5e-4 and min(v.normal.dot(p.normal) for v in p.verts) < -0.25: return True   # ripiegata su se stessa
        return k < 0.0 and all(q[1].dot(p.normal) < 0.25 for q in tr.find_nearest_range(c, h[3] + 0.0012))
    for g in range(14):
        b.normal_update(); k = [p for p in b.faces if storta(p, g)]
        if g == 0: n = len(k)
        if not k: break
        lati, usati = [], set()
        for p in k:
            e = sorted(p.edges, key=lambda e: e.calc_length())[min(g // 5, 2)]
            if not usati & set(e.verts): lati.append(e); usati |= {x for w in e.verts for q in w.link_edges for x in q.verts}
        bmesh.ops.collapse(b, edges=lati, uvs=False)
    print('  rovesciati', n, '->', len(k), flush=True); b.to_mesh(o.data); b.free(); o.data.update()


def leggero(nome, base, out, tipo):
    import bpy, rig
    from kit import reset, activate, apply_mods
    from soldier import np_mesh
    reset(); lm = bpy.data.materials.new('low'); lm.use_nodes = True
    lm.node_tree.nodes.new('ShaderNodeTexImage').name = 'BAKE'
    G = importlib.import_module('pg_' + nome); lo, C = {}, {}
    for c in G.capi():
        if tipo == 'braccia' and not c.braccia: continue
        z = np.load(f'{out}/{nome}-{c.name}.npz'); v, f = z['lv'], z['lf']
        n = c.tri if tipo == 'corpo' else int(c.tri * c.braccia)
        if c.leggera: v, f = c.leggera()
        if tipo == 'braccia': k = (np.abs(v[:, 0]) > 0.265) & (v[:, 2] > 0.95); f = f[k[f].all(1)]
        if not len(f): continue
        if n == 0:   # tuta: la griglia con gli anelli alle articolazioni, portata sulla superficie scolpita
            T = TU(); w, q = T.v, T.q
            if tipo == 'braccia':
                q = q[(np.abs(w[q][:, :, 0]) > 0.25).all(1) & (w[q][:, :, 2] > 0.95).all(1)]
                used = np.unique(q); r = np.full(len(w), -1); r[used] = np.arange(len(used))
                me = bpy.data.meshes.new('t'); me.from_pydata(w[used].tolist(), [], r[q].tolist()); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob)
                m = ob.modifiers.new('s', 'SUBSURF'); m.levels = 1; activate(ob); bpy.ops.object.modifier_apply(modifier='s'); me = ob.data
                w = np.array([p.co[:] for p in me.vertices]); q = np.array([list(p.vertices) for p in me.polygons]); bpy.data.objects.remove(ob)
            w, ok = fuori(w, q, v, f)
            if tipo == 'corpo': w = soldier.lato(w, T.lR, T.lL)
            q = q[ok[q].all(1)]
            if hasattr(G, 'nascosta'): q = q[~G.nascosta(w)[q].all(1)]
            f = rig.grandi(len(w), np.concatenate([q[:, :3], q[:, [0, 2, 3]]]), 40); v = w
            used = np.unique(f); r = np.full(len(v), -1); r[used] = np.arange(len(used))
            l = np_mesh(c.name, v[used].astype(F), r[f].astype(np.int32), lm)
        elif c.leggera: l = np_mesh(c.name, v, f, lm)
        else:
            f = rig.grandi(len(v), f, c.tieni)
            if hasattr(G, 'coperto'):   # facce che non si vedono mai, dentro altri pezzi
                h = G.coperto(c.name, *v.T.astype(F))
                if h is not None: f = f[~h[f].all(1)]
            used = np.unique(f); r = np.full(len(v), -1); r[used] = np.arange(len(used))
            l = np_mesh(c.name, v[used], r[f], lm); m = l.modifiers.new('w', 'WELD'); m.merge_threshold = 0.00025; apply_mods(l)   # i triangoli di area nulla della scultura bloccano la riduzione
            rig.decimate(l, n); raddrizza(l, v, f)
        l.data.shade_smooth(); lo[c.name] = l; C[c.name] = c
        print(c.name, len(f), '->', len(l.data.polygons), flush=True)
    lows = list(lo.values())
    for o in lows: rig.zone(o); o.data.uv_layers.new(name='UVMap')
    activate(lows); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0.001); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for n, o in lo.items():
        a = np.empty(len(o.data.loops) * 2, F); o.data.uv_layers[0].data.foreach_get('uv', a); o.data.uv_layers[0].data.foreach_set('uv', a * C[n].uv)
    activate(lows); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.0018 if tipo == 'corpo' else 0.003, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{nome}_{tipo}.blend')
    livelli(nome, out, tipo, lo, C)


def livelli(nome, out, tipo, lo, C):
    import rig
    meshes, base = [], {n: len(o.data.polygons) for n, o in lo.items()}
    for li, r in enumerate(LIVELLI if tipo == 'corpo' else (1.0,)):
        parts = []
        for n, o in lo.items():
            c = C[n]
            if r < 1: rig.decimate(o, max(10, int(base[n] * r * (c.lod if r < 0.2 else 1))))
            w0 = PESI_SOLDATO(); rig.weights = lambda _, v, c=c: pesi(c, v)
            try: parts.append(rig.arrays(o, n))
            finally: rig.weights = w0
        meshes.append({**rig.merge(parts), 'name': f'corpo_{li}' if tipo == 'corpo' else 'arms', 'mat': nome})
        print('livello', li, len(meshes[-1]['idx']), flush=True)
    write_glb(f'{out}/{nome}_{tipo}.glb', meshes, rig.BONES)


# ------------------------------------------------------------------ cottura
def cuoci(nome, base, out, tipo, cosa):
    import bpy, rig
    from kit import activate
    from soldier import np_mesh
    bpy.ops.wm.open_mainfile(filepath=f'{out}/{nome}_{tipo}.blend')
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 1))
    C = [c for c in importlib.import_module('pg_' + nome).capi() if c.name in bpy.data.objects]
    lo = {c.name: bpy.data.objects[c.name] for c in C}; lm = C and lo[C[0].name].data.materials[0]; S = LATO[tipo]
    if cosa == 'ao':
        sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = 0.30
        img = rig.tela_bianca('ao', S // 2, False); lm.node_tree.nodes['BAKE'].image = img; lm.node_tree.nodes.active = lm.node_tree.nodes['BAKE']; sc.cycles.samples = 32
        for o in lo.values(): rig.divarica(o, 0.06)
        for i, o in enumerate(lo.values()): activate(o); bpy.ops.object.bake(type='AO', margin=0, use_clear=i == 0)
    else:
        mat, show = materiale(); img = rig.tela_bianca(cosa, S, cosa == 'color'); show({'color': 'color', 'orm': 'orm', 'normal': 'bsdf'}[cosa])
        if cosa == 'normal':   # serve solo il rilievo: via i colori, che costano il grosso del tempo
            b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            for k in ('Base Color', 'Emission Color', 'Emission Strength', 'Roughness', 'Metallic'):
                for l in list(b.inputs[k].links): mat.node_tree.links.remove(l)
        for i, c in enumerate(C):
            z = np.load(f'{out}/{nome}-{c.name}.npz'); h = np_mesh('hi', z['v'], z['f'], mat, {'Col': z['col'], 'Prm': z['prm']}); lw = lo[c.name]
            if c.tri == 0 and tipo == 'corpo':
                for o in (h, lw): rig.divarica(o, 0.035)
            rig.bake_sel([h], lw, img, 'NORMAL' if cosa == 'normal' else 'EMIT', {'color': 8, 'orm': 4, 'normal': 8}[cosa], c.gabbia, i == 0); bpy.data.objects.remove(h)
    np.save(f'{out}/{nome}_{tipo}_{cosa}.npy', rig.px(img).astype(np.float16)); print('ok', cosa, flush=True)


def unisci(nome, out, tipo):
    from scipy.ndimage import distance_transform_edt
    import rig
    d = {k: np.load(f'{out}/{nome}_{tipo}_{k}.npy').astype(F) for k in ('color', 'orm', 'normal', 'ao')}
    vera = d['color'][:, :, 3] > 0.5; ok = vera & (d['normal'][:, :, 2] > 0.56)   # sui bordi sottili il raggio prende la faccia sbagliata: quei texel si riempiono con i vicini
    def pieno(q, m):
        i = distance_transform_edt(~m, return_distances=False, return_indices=True); return q[i[0], i[1], :3]
    c, o, n = pieno(d['color'], ok & (d['color'][:, :, :3].sum(2) > 1e-4)), pieno(d['orm'], ok & (d['orm'][:, :, :3].sum(2) > 1e-4)), pieno(d['normal'], ok)
    a = pieno(d['ao'], (d['ao'][:, :, 3] > 0.5) & (d['ao'][:, :, 0] > 0.12))[:, :, 0]   # ombra quasi piena = parte coperta a riposo da un altro capo: muovendosi si scopre, quindi prende l'ombra dei vicini
    A = np.repeat(np.repeat(a, 2, 0), 2, 1)
    A[1:-1, 1:-1] = (A[1:-1, 1:-1] * 2 + A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 6
    A = A + 0.20 * (1 - A) ** 2   # mai nero pieno
    acceso = np.clip((o[:, :, 2] - 0.85) / 0.1, 0, 1); A = np.maximum(A, acceso); o[:, :, 0] = A
    c *= (0.62 + 0.38 * np.clip(A * 1.15, 0, 1))[..., None] ** 0.5
    for q, k in ((c, 'color'), (o, 'orm'), (n, 'normal')): rig.save(q, f'{out}/{nome}_{tipo}_{k}.png', False)
    print(nome, tipo, 'coperto', round(float(vera.mean()), 3), 'scartati', round(float((vera & ~ok).sum() / vera.sum()), 4))


def donna(root):
    """Corpo femminile atletico, portato sullo stesso scheletro."""
    import corpo
    vero = corpo.target
    def t(r, n): return vero(r, n.replace('-male-', '-female-'))
    corpo.target = t
    try: h = corpo.human; corpo.human = lambda r: h(r, 0.45, (0.35, 0.60, 0.05), (('macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions', 0.8),)); return corpo.fitted(root)
    finally: corpo.target, corpo.human = vero, h


def _volume(a):
    from campi import volume, normals, tri
    n, v, f = a; N = normals(v, f); P = np.concatenate([v[np.unique(f)], v[f].mean(1)]); M = N[f].mean(1); M /= np.linalg.norm(M, axis=1, keepdims=True); M = np.concatenate([N[np.unique(f)], M])
    lo, h = np.array([-0.62, -0.24, 0.0]), 0.006
    return {n: volume(P, M, lo, [0.62, 0.26, 1.80], h, 8, 0.005), n + '_lo': lo, n + '_h': h}


def prepara(base, root):
    from campi import tri
    from multiprocessing import Pool
    z = dict(np.load(f'{base}/corpo.npz')); d = donna(root); np.savez(f'{base}/donna.npz', v=d['v']); f = tri(z['body_q'])
    with Pool(2) as p: r = p.map(_volume, [('nudo', z['v'].astype(float), f), ('donna', d['v'], f)])
    np.savez(f'{base}/campi2.npz', **r[0], **r[1])


def main():
    c = sys.argv[1]
    if c == 'base': prepara(sys.argv[2], sys.argv[3]); sys.exit()
    nome, base, out = sys.argv[2:5]; B['dir'] = base; soldier.SRC = base; os.makedirs(out, exist_ok=True); r = sys.argv[5:]
    if c == 'scolpi':
        from concurrent.futures import ProcessPoolExecutor   # se un processo muore lo dice, invece di aspettare per sempre
        G = importlib.import_module('pg_' + nome); nn = r[1].split(',') if len(r) > 1 else [q.name for q in G.capi()]
        with ProcessPoolExecutor(int(os.environ.get('PROC', 4))) as p: list(p.map(scolpisci, [(nome, base, out, float(r[0]) if r else 1.0, n) for n in nn]))
    elif c == 'guarda': guarda(nome, base, out, r[0].split(','))
    elif c == 'leggero': leggero(nome, base, out, r[0])
    elif c == 'cuoci': cuoci(nome, base, out, r[0], r[1])
    elif c == 'unisci': unisci(nome, out, r[0])


if __name__ == '__main__':
    import personaggi   # la stessa copia che importano le schede pg_<nome>, altrimenti le cartelle resterebbero sconosciute a loro
    personaggi.main()
