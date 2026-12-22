"""Dai capi scolpiti al modello di gioco: low poly, UV, bake, pesi, livelli di dettaglio.

uso: python rig.py low  <capi> <lavoro> body|arms            modello leggero, UV, pesi, GLB
     python rig.py bake <capi> <lavoro> body|arms <passata>  color, orm, normal oppure ao (si lanciano insieme)
     python rig.py fine <lavoro> body|arms                   mette insieme le passate

Oltre alle ossa vere ci sono ossa di aiuto: meta' angolo su spalla, gomito, anca e ginocchio (la piega non
schiaccia l'arto) e torsione spalmata lungo braccio e avambraccio (niente strozzature al polso o alla spalla).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from scipy.spatial import cKDTree
from sdf import *
import soldier
from soldier import *
from kit import reset, activate, apply_mods, new_image, studio, shoot

HELP = [(n + s, p, (k * q[0], q[1], q[2])) for s, k in (('R', 1), ('L', -1)) for n, p, q in
        (('shl', 'chest', SH), ('armT', 'chest', SH), ('armM', 'chest', SH), ('elb', 'chest', EL), ('foreM', 'chest', EL), ('foreT', 'chest', EL), ('gro', 'hips', HIP), ('kne', 'hips', KN))]
BONES = JOINTS + FJ + HELP
BI = {b[0]: i for i, b in enumerate(BONES)}
BP = {b[0]: np.array(b[2], float) for b in BONES}
CORPO = ('cloth', 'colletto', 'vest', 'belt', 'holster', 'pads', 'boots', 'gloves')
TESTE = ('zaino', 'head', 'goggles', 'lens', 'helmet', 'viso', 'barba', 'glasses', 'cap', 'cuffie', 'scarf', 'gaiter', 'beanie')
STRATI = {'cloth': ('cloth', 'tasche', 'cinghie')}  # capi alti cotti tutti sulla stessa stoffa leggera: niente strati che si bucano
BUDGET = {'colletto': 200, 'vest': 1900, 'belt': 420, 'holster': 260, 'pads': 300, 'boots': 900, 'gloves': 1500, 'zaino': 560,
          'head': 420, 'goggles': 340, 'lens': 150, 'helmet': 1250, 'viso': 1500, 'barba': 1300, 'glasses': 240, 'cap': 440, 'cuffie': 360, 'scarf': 440, 'gaiter': 380, 'beanie': 380}
CAGE = {'cloth': 0.022, 'gloves': 0.005, 'goggles': 0.005, 'lens': 0.004, 'glasses': 0.004, 'helmet': 0.008, 'viso': 0.006, 'barba': 0.008, 'head': 0.006, 'gaiter': 0.006, 'cap': 0.006, 'cuffie': 0.006}
LEVELS = (1.0, 0.36, 0.105)
FACE_Z = 1.745  # sopra c'e' sempre un copricapo


class Tuta:
    """La tuta leggera: griglia di quadrilateri con gli anelli giusti alle articolazioni, posata sulla stoffa simulata."""

    def __init__(self, src, r=0.011):
        z = np.load(f'{src}/panno.npz')
        self.src, self.q = src, z['base_q']
        n = len(z['base_v'])
        # una piega non deve decidere da sola dove sta un vertice rado: si fa la media attorno
        self.rest, self.dis = z['rest'], z['v'] - z['rest']
        self.v = self.media(z['rest'][:n], r)
        W = z['base_W'].astype(float)
        a = np.zeros((n, n), bool)
        for e in ((0, 1), (1, 2), (2, 3), (3, 0)):
            a[self.q[:, e[0]], self.q[:, e[1]]] = a[self.q[:, e[1]], self.q[:, e[0]]] = True
        deg = a.sum(1)[:, None]
        for _ in range(3):
            W = 0.5 * W + 0.5 * (a @ W) / np.maximum(deg, 1)
        B = [str(b) for b in np.load(f'{src}/corpo.npz')['B']]
        full = np.zeros((n, len(BONES)))
        for i, b in enumerate(B):
            full[:, BI[b]] = W[:, i]
        for s in 'RL':   # la tuta non entra nei guanti e negli stivali
            full[:, BI['fore' + s]] += full[:, BI['hand' + s]] * 0.8; full[:, BI['hand' + s]] *= 0.2
            full[:, BI['shin' + s]] += full[:, BI['foot' + s]] + full[:, BI['toe' + s]]; full[:, BI['foot' + s]] = full[:, BI['toe' + s]] = 0
        self.lR, self.lL = full[:, BI['thighR']], full[:, BI['thighL']]
        self.v = soldier.lato(self.v, self.lR, self.lL)
        self.W = expand(z['rest'][:n], full)
        self.t = cKDTree(self.v)

    def media(self, p, r):
        if not hasattr(self, 'tr'):
            self.tr = cKDTree(self.rest)
        dist, near = self.tr.query(p, k=48, workers=4)
        w = np.exp(-(dist / r) ** 2)
        return p + (self.dis[near] * w[..., None]).sum(1) / w.sum(1)[:, None]

    def fuori(self, v, q, names):
        """Sposta ogni vertice sullo strato piu' esterno (tasche, cinghie, polsini) lungo la normale."""
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        P, F, o = [], [], 0
        for n in names:
            z = np.load(f'{self.src}/{n}.npz'); P.append(z['v']); F.append(z['f'] + o); o += len(z['v'])
        P, F = np.concatenate(P), np.concatenate(F)
        largo = lambda p: np.stack([p[:, 0] + np.sign(p[:, 0]) * 0.045 * step(p[:, 2], 0.900, 0.835) * (np.abs(p[:, 0]) < 0.32), p[:, 1], p[:, 2]], 1)
        dritto, v, P = v, largo(v), largo(P)
        tr = BVHTree.FromPolygons(P.tolist(), F.tolist())
        c = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
        N = np.zeros_like(v)
        for k in range(4): np.add.at(N, q[:, k], c)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        d = np.zeros(len(v))
        for i, (p, m) in enumerate(zip(v, N)):
            for up in (0.026, 0.012):
                h, hn, _, t = tr.ray_cast(Vector(p + m * up), Vector(-m), up + 0.012)
                if h is not None and hn.dot(Vector(m)) > 0.25:
                    d[i] = up - t; break
        a = [[] for _ in v]
        for f in q:
            for k in range(4): a[f[k]] += [f[k - 1], f[(k + 1) % 4]]
        s = np.array([0.6 * d[i] + 0.4 * np.mean(d[a[i]]) if a[i] else d[i] for i in range(len(v))])
        return dritto + N * s[:, None]

    def weights(self, v, k=6, r=0.012):
        d, i = self.t.query(v, k=k, workers=4)
        w = np.exp(-((d - d[:, :1]) / r) ** 2)
        other = (v[:, None, 2] < 0.86) & (self.v[i][:, :, 0] * v[:, None, 0] < 0)   # mai i pesi dell'altra gamba
        other &= ~other.all(1)[:, None]   # sul cavallo i vicini possono essere tutti dell'altra gamba: meglio quelli che niente
        w = np.where(other, 0, w) + 1e-9 * (~other)
        return (self.W[i] * w[..., None]).sum(1) / w.sum(1)[:, None]


def expand(v, W):
    """Pesi classici -> pesi con le ossa di aiuto."""
    W = W.copy()
    X = np.abs(v[:, 0]).astype(np.float32); y = v[:, 1].astype(np.float32); z = v[:, 2].astype(np.float32)

    def half(A, b, h):
        a = W[:, A].sum(1); c = W[:, b].copy(); S = a + c
        t = c / np.maximum(S, 1e-9)
        W[:, A] *= (np.maximum(0, 1 - 2 * t) * S / np.maximum(a, 1e-9))[:, None]
        W[:, b] = np.maximum(0, 2 * t - 1) * S
        W[:, h] += (1 - np.abs(2 * t - 1)) * S

    def ramp(b, m, e, u):
        """b fino a u = 0, m a meta', e da u = 1."""
        w = W[:, b].copy(); u = np.clip(u, 0, 1)
        W[:, b] = 0
        W[:, BI[m]] += w * (1 - np.abs(2 * u - 1))
        W[:, BI[e[0]]] += w * np.maximum(0, 1 - 2 * u)
        W[:, BI[e[1]]] += w * np.maximum(0, 2 * u - 1)
    # anche: le due cosce si dividono il bacino in parti uguali al loro peso, cosi' il cavallo resta simmetrico
    a = W[:, [BI['hips'], BI['spine']]].copy(); at = a.sum(1); cR, cL = W[:, BI['thighR']].copy(), W[:, BI['thighL']].copy()
    left = np.zeros(len(W))
    for s, c in (('R', cR), ('L', cL)):
        q = at * c / np.maximum(cR + cL, 1e-9)
        S = q + c; t = c / np.maximum(S, 1e-9)
        W[:, BI['thigh' + s]] = np.maximum(0, 2 * t - 1) * S
        W[:, BI['gro' + s]] = (1 - np.abs(2 * t - 1)) * S
        left += np.maximum(0, 1 - 2 * t) * S
    left = np.where(cR + cL < 1e-9, at, left)
    W[:, [BI['hips'], BI['spine']]] = a * (left / np.maximum(at, 1e-9))[:, None]
    for s in 'RL':
        B = lambda n: BI[n + s]
        half([BI['chest'], BI['spine'], B('clav')], B('arm'), B('shl'))
        half([B('arm')], B('fore'), B('elb'))
        half([B('thigh')], B('shin'), B('kne'))
        t, L, _ = limb(X, y, z, SH, EL)
        ramp(B('arm'), 'armM' + s, ('armT' + s, 'arm' + s), (t / L - 0.12) / 0.68)
        t, L, _ = limb(X, y, z, EL, WR)
        ramp(B('fore'), 'foreM' + s, ('fore' + s, 'foreT' + s), (t / L - 0.14) / 0.76)
    return W


TU = None


def weights(name, v):
    x, y, z = v.T.astype(np.float32)
    X = np.abs(x)
    W = np.zeros((len(v), len(BONES)), np.float32)
    R = x >= 0

    def put(b, w):
        """b senza lato: va sulla destra o sulla sinistra secondo x."""
        W[R, BI[b + 'R']] += w[R]
        W[~R, BI[b + 'L']] += w[~R]
    if name == 'cloth':
        W = TU.weights(v)
    elif name == 'colletto':   # si muove con il collo, come quello che ci passa dentro
        a = step(z, 1.476, 1.498)[:, None]
        W = TU.weights(v, 16, 0.020) * (1 - a); W[:, BI['neck']] += a[:, 0]
    elif name == 'belt':
        W = TU.weights(v, 40, 0.040)
    elif name == 'holster':
        W = TU.weights(v, 60, 0.050)
        a = step(z, 0.98, 0.90)[:, None]
        W = W * a; W[:, BI['hips']] += 1 - a[:, 0]
    elif name == 'pads':   # la coppa segue la rotula, le cinghie la stoffa
        W = TU.weights(v, 16, 0.020)
        a = step(y, 0.050, 0.075)
        W *= (1 - a)[:, None]
        put('kne', a)
    elif name == 'vest':
        b = step(z, 1.06, 1.24)
        W[:, BI['spine']] = 1 - b
        W[:, BI['chest']] = b
        c = step(z, 1.40, 1.46) * step(X, 0.05, 0.12) * 0.40
        W *= (1 - c)[:, None]
        put('clav', c)
    elif name == 'zaino':
        W[:, BI['chest']] = 1
    elif name == 'boots':
        s = step(z, 0.095, 0.165)
        t = step(y, 0.080, 0.125) * (1 - s)
        put('shin', s); put('toe', t); put('foot', 1 - s - t)
    elif name in ('head', 'gaiter', 'viso', 'barba'):
        h = step(z + 0.60 * (y - 0.02), 1.535, 1.600)
        W[:, BI['head']], W[:, BI['neck']] = h, 1 - h
    elif name == 'scarf':
        h = step(z + 0.3 * y, 1.500, 1.560) * 0.75
        W[:, BI['neck']], W[:, BI['chest']] = h, 1 - h
    elif name in TESTE:
        W[:, BI['head']] = 1
    elif name == 'gloves':
        P = np.stack([X, y, z], 1)
        fs = ['thb', 'idx', 'mid', 'rng', 'pin']
        D = []
        for f in fs:
            pts = [np.array(p) for p in FING[f]]
            dd = np.full(len(v), 1e9)
            for i in range(3):
                a, b = pts[i], pts[i + 1]
                ba = b - a
                t = np.clip((P - a) @ ba / (ba @ ba), 0, 1)
                dd = np.minimum(dd, np.linalg.norm(P - a - np.outer(t, ba), axis=1) - FR[f][i])
            D.append(dd)
        D = np.array(D)
        k = D.argmin(0)
        rest = np.ones(len(v))
        for fi, f in enumerate(fs):
            q = k == fi
            pts = [np.array(p) for p in FING[f]]
            dirs = [(pts[i + 1] - pts[i]) / np.linalg.norm(pts[i + 1] - pts[i]) for i in range(3)]
            if f == 'thb':
                w1 = step((P - pts[0]) @ dirs[0], -0.004, 0.022) * step(D[fi], 0.012, 0.001)
            else:
                w1 = step((P - pts[0]) @ dirs[0], -0.011, 0.007) * step(D[fi], 0.012, 0.004)
            j2 = dirs[0] + dirs[1]; j3 = dirs[1] + dirs[2]
            s2 = step((P - pts[1]) @ (j2 / np.linalg.norm(j2)), -0.0065, 0.0065)
            s3 = step((P - pts[2]) @ (j3 / np.linalg.norm(j3)), -0.0055, 0.0055)
            w1 = np.where(q, w1, 0)
            put(f + '1', w1 * (1 - s2)); put(f + '2', w1 * s2 * (1 - s3)); put(f + '3', w1 * s2 * s3)
            rest -= w1
        a = hand_local(X, y, z)[0]
        fw = step(a, -0.004, -0.030)
        put('hand', rest * (1 - fw)); put('foreT', rest * fw)
    W = np.maximum(W, 0)
    idx = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, idx, 1)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    idx[w < 1e-3] = 0
    w[w < 1e-3] = 0
    return idx, w / w.sum(1, keepdims=True)


def decimate(ob, n):
    t = len(ob.data.polygons)
    if t <= n:
        return
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = n / t
    m.use_collapse_triangulate = True
    apply_mods(ob)


def arrays(ob, name):
    """Vertici unici per (vertice, uv) con normali e pesi."""
    me = ob.data
    n = len(me.vertices)
    v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    nr = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
    me.calc_loop_triangles()
    tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    key = np.concatenate([li[:, None], np.round(uv * 16384).astype(np.int64)], 1)
    u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    vi = li[first]
    j, w = weights(name, v[vi])
    return dict(pos=v[vi], nrm=nr[vi], uv=uv[first], idx=inv[tl].reshape(-1, 3), joints=j, weights=w)


def merge(parts):
    o = {k: np.concatenate([p[k] for p in parts]) for k in ('pos', 'nrm', 'uv', 'joints', 'weights')}
    off, ii = 0, []
    for p in parts:
        ii.append(p['idx'] + off)
        off += len(p['pos'])
    o['idx'] = np.concatenate(ii)
    return o


def bake_sel(high, low, img, kind, samples, cage, clear):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    activate([low, *high])
    m = low.data.materials[0]
    m.node_tree.nodes['BAKE'].image = img
    m.node_tree.nodes.active = m.node_tree.nodes['BAKE']
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 3, margin=0, use_clear=clear)


def tela_bianca(name, size, color=True):
    """Immagine trasparente: dopo la cottura l'alfa dice quali punti sono stati cotti davvero."""
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    img.generated_color = (0, 0, 0, 0)
    return img


def divarica(ob, d):
    """Allarga le gambe solo per la cottura: a riposo le cosce si toccano e si ruberebbero luce e colore."""
    v = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    v[:, 0] += np.sign(v[:, 0]) * d * step(v[:, 2], 0.900, 0.835) * (np.abs(v[:, 0]) < 0.32)
    ob.data.vertices.foreach_set('co', v.ravel()); ob.data.update()


def px(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def save(a, path, half=True):
    from PIL import Image
    if half:
        a = (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
    im = np.clip(a[::-1, :, :3] * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(im).save(path)


def pezzi(kind):
    return CORPO + TESTE if kind == 'body' else ('cloth', 'gloves')


def high(src, n, kind, mat):
    z = np.load(f'{src}/{n}.npz')
    v, f = z['v'], z['f']
    col, prm = z['col'], z['prm'].copy()
    prm[:, 1] = prm[:, 3] / 4  # canale blu: classe (0 niente, 1/4 tuta, 1/2 giubbotto, 3/4 lente, 1 pelle)
    if kind == 'arms' and n != 'gloves':  # solo le braccia
        f = f[(np.abs(v[:, 0]) > 0.27)[f].all(1) & (v[:, 2] > 0.98)[f].all(1)]
    return v, f, np_mesh('hi_' + n, v, f, mat, {'Col': col, 'Prm': prm}) if mat else None


def zone(ob, spread=62, small=10):
    """Segna le cuciture UV: zone che crescono finche' la faccia guarda come il resto della zona, poi le briciole si fondono."""
    import heapq
    me = ob.data
    nf = len(me.polygons)
    n = np.array([p.normal[:] for p in me.polygons]); a = np.array([p.area for p in me.polygons])
    ed = {}
    for p in me.polygons:
        for k in p.edge_keys: ed.setdefault(k, []).append(p.index)
    adj = [[] for _ in range(nf)]
    ln = {}
    co = np.array([v.co[:] for v in me.vertices])
    for (i, j), l in ed.items():
        if len(l) == 2:
            adj[l[0]].append(l[1]); adj[l[1]].append(l[0])
            ln[tuple(sorted(l))] = float(np.linalg.norm(co[i] - co[j]))
    lab = np.full(nf, -1); lim = math.cos(math.radians(spread)); N = []
    for seed in np.argsort(-a):
        if lab[seed] >= 0: continue
        c = len(N); s_ = n[seed] * a[seed]; N.append(s_); h = [(0.0, int(seed))]
        while h:
            _, f = heapq.heappop(h)
            if lab[f] >= 0: continue
            m = N[c] / max(np.linalg.norm(N[c]), 1e-12)
            if n[f] @ m < lim and f != seed: continue
            lab[f] = c; N[c] = N[c] + n[f] * a[f]
            for g in adj[f]:
                if lab[g] < 0: heapq.heappush(h, (1 - float(n[g] @ m), g))
    for _ in range(12):   # le zone piccole passano al vicino con cui dividono piu' bordo
        cnt = np.bincount(lab, minlength=len(N)); done = True
        for c in np.argsort(cnt):
            if cnt[c] == 0 or cnt[c] >= small: continue
            b = {}
            for f in np.where(lab == c)[0]:
                for g in adj[f]:
                    if lab[g] != c: b[lab[g]] = b.get(lab[g], 0) + ln.get(tuple(sorted((f, g))), 0.002) * (0.35 + max(0, float(n[f] @ n[g])))
            if b:
                lab[lab == c] = max(b, key=b.get); done = False; cnt = np.bincount(lab, minlength=len(N))
        if done: break
    for e in me.edges:
        l = ed.get(tuple(sorted(e.vertices)), ())
        e.use_seam = bool(len(l) == 2 and lab[l[0]] != lab[l[1]])
    return len(set(lab.tolist()))


def grandi(n, f, least=600):
    """Via le schegge staccate: impediscono la riduzione."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n))
    c = connected_components(g, False)[1][f[:, 0]]
    return f[np.bincount(c)[c] >= least]


def low(src, out, kind):
    reset()
    soldier.SRC = src
    lm = bpy.data.materials.new('low')
    lm.use_nodes = True
    t = lm.node_tree.nodes.new('ShaderNodeTexImage')
    t.name = 'BAKE'
    lo = {}
    for n in pezzi(kind):
        if n == 'cloth':
            v, q = TU.v, TU.q
            if kind == 'body':
                v = soldier.lato(TU.fuori(v, q, STRATI['cloth']), TU.lR, TU.lL)
                dv = vest().dist(*v.T.astype(np.float32))
                bad = (dv < -0.005) & (np.abs(v[:, 0]) < 0.19) & (v[:, 2] > 1.08)   # stoffa nascosta sotto giubbotto, colletto e stivali
                bad |= (v[:, 2] > 1.486) & (soldier.collo(*v.T, 0.0825) < 0.002)
                bad |= (v[:, 2] < 0.200) & (np.hypot(np.abs(v[:, 0]) - 0.122, v[:, 1] + 0.024) < 0.048)
                q = q[~bad[q].all(1) & (v[q][:, :, 2].mean(1) < 1.512)]
            else:   # braccia: stessa griglia, piu' fitta
                q = q[(np.abs(v[q][:, :, 0]) > 0.285).all(1) & (v[q][:, :, 2] > 0.98).all(1)]
                used = np.unique(q); re_ = np.full(len(v), -1); re_[used] = np.arange(len(used))
                ob = np_mesh('t', TU.rest[:len(v)][used].astype(np.float32), np.concatenate([re_[q][:, :3], re_[q][:, [0, 2, 3]]]).astype(np.int32), lm)
                me = bpy.data.meshes.new('t2'); me.from_pydata(TU.rest[:len(v)][used].tolist(), [], re_[q].tolist()); bpy.data.objects.remove(ob)
                ob = bpy.data.objects.new('t2', me); bpy.context.scene.collection.objects.link(ob)
                m = ob.modifiers.new('s', 'SUBSURF'); m.levels = 1; activate(ob); bpy.ops.object.modifier_apply(modifier='s'); me = ob.data
                v = np.array([p.co[:] for p in me.vertices]); q = np.array([list(p.vertices) for p in me.polygons]); bpy.data.objects.remove(ob)
                v = TU.fuori(TU.media(v, 0.006), q, STRATI['cloth'][:2])
            f = grandi(len(v), np.concatenate([q[:, :3], q[:, [0, 2, 3]]]), 60)   # via i ritagli isolati
            used = np.unique(f); re_ = np.full(len(v), -1); re_[used] = np.arange(len(used))
            f = re_[f]
            l = lo[n] = np_mesh(n, v[used].astype(np.float32), f.astype(np.int32), lm)
        else:
            if n == 'pads':   # coppa liscia: le nervature restano solo nel rilievo
                v, f, _, _ = soldier.pads(False).mesh(0.0026)
            else:
                v, f, _ = high(src, n, kind, None)
            if n in ('viso', 'barba', 'head'):
                f = f[v[f][:, :, 2].max(1) < FACE_Z]
                f = f[~((v[:, 2] < 1.535) & (soldier.collo(*v.T, 0.0770) > 0))[f].any(1)]   # il collo finisce dentro il colletto
            f = grandi(len(v), f, 6000 if n == 'vest' else 300)
            if n in ('pads', 'holster', 'belt'):   # via le facce affondate nella stoffa
                f = f[~(soldier.tela(*v.T.astype(np.float32)) < -0.010)[f].all(1)]
            used = np.unique(f); re_ = np.full(len(v), -1); re_[used] = np.arange(len(used))
            l = lo[n] = np_mesh(n, v[used], re_[f], lm)
            decimate(l, 5200 if kind == 'arms' else BUDGET[n])
        l.data.shade_smooth()
        print(n, len(f), '->', len(l.data.polygons), flush=True)
    lows = list(lo.values())
    for o in lows:
        print('zone', o.name, zone(o), end='  ')
        o.data.uv_layers.new(name='UVMap')
    print(flush=True)
    activate(lows)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=0.001)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    big = {'cloth': 1.0, 'viso': 1.6, 'barba': 1.5, 'head': 1.1, 'helmet': 1.2, 'goggles': 1.2, 'lens': 0.7, 'glasses': 1.1, 'gaiter': 1.1, 'cap': 1.1, 'beanie': 1.0, 'boots': 0.9, 'gloves': 1.15, 'zaino': 0.85} if kind == 'body' else {'cloth': 0.72}
    for n, o in lo.items():
        k = big.get(n, 1.0)
        a = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[0].data.foreach_get('uv', a)
        o.data.uv_layers[0].data.foreach_set('uv', a * k)
    activate(lows)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.0016, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    os.makedirs(out, exist_ok=True)
    pre = 'soldier' if kind == 'body' else 'arms'
    u = np.concatenate([np.array([d.uv[:] for d in o.data.uv_layers[0].data]) for o in lows])
    print('uv', u.min(0), u.max(0), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{pre}.blend')
    livelli(out, kind, lo)


def livelli(out, kind, lo):
    """Livelli di dettaglio: corpo unito, pezzi della testa separati (il gioco compone l'aspetto)."""
    pre = 'soldier' if kind == 'body' else 'arms'
    meshes = []
    for li, r in enumerate(LEVELS if kind == 'body' else (1.0,)):
        parts = {}
        for n, o in lo.items():
            if r < 1:
                base = BUDGET.get(n) or n0
                k = r * {'goggles': 1.6, 'glasses': 1.6, 'helmet': 2.2, 'boots': 2.2, 'cap': 2, 'beanie': 1.8}.get(n, 1.4) if r < 0.2 else r   # da lontano contano le sagome: elmo e stivali tengono piu' forma
                decimate(o, max(12, int(base * k)))
            elif n == 'cloth':
                n0 = len(o.data.polygons)
            parts[n] = arrays(o, n)
        if kind == 'arms':
            meshes.append({**merge(list(parts.values())), 'name': 'arms', 'mat': pre}); break
        meshes.append({**merge([parts[n] for n in CORPO]), 'name': f'corpo_{li}', 'mat': pre})
        for n in TESTE:
            meshes.append({**parts[n], 'name': f'{n}_{li}', 'mat': pre})
        p = parts['viso']; c = p['pos'][p['idx']].mean(1)   # solo la fascia degli occhi, sotto berretto e scaldacollo
        k = (c[:, 2] > 1.628) & (c[:, 2] < 1.722)
        used, inv = np.unique(p['idx'][k], return_inverse=True)
        meshes.append({**{q: p[q][used] for q in ('pos', 'nrm', 'uv', 'joints', 'weights')}, 'idx': inv.reshape(-1, 3), 'name': f'occhi_{li}', 'mat': pre})
        print('lod', li, {m['name']: len(m['idx']) for m in meshes if m['name'].endswith(f'_{li}')}, flush=True)
    write_glb(f'{out}/{pre}.glb', meshes, BONES)


def bake(src, out, kind, what):
    pre = 'soldier' if kind == 'body' else 'arms'
    bpy.ops.wm.open_mainfile(filepath=f'{out}/{pre}.blend')
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 2))
    names = pezzi(kind)
    lo = {n: bpy.data.objects[n] for n in names}
    lm = lo['gloves'].data.materials[0]
    S = 2048 if kind == 'body' else 1024
    if what == 'ao':   # occlusione d'insieme sul modello leggero: prima il corpo (senza zaino, che farebbe nera la schiena di chi non ce l'ha), poi ogni pezzo con il suo aspetto
        w = bpy.data.worlds.new('w'); sc.world = w
        w.light_settings.distance = 0.35
        img = tela_bianca('ao', S // 2, False)
        lm.node_tree.nodes['BAKE'].image = img
        lm.node_tree.nodes.active = lm.node_tree.nodes['BAKE']
        sc.cycles.samples = 32
        groups = [('visiera', CORPO + ('viso', 'glasses')), ('casco', ('zaino', 'head', 'goggles', 'helmet')), ('berretto', ('barba', 'cap', 'cuffie', 'scarf')), ('lana', ('gaiter', 'beanie'))] if kind == 'body' else [(None, names)]
        first = True
        for n in CORPO if kind == 'body' else ():
            divarica(lo[n], 0.06)
        for look, todo in groups:
            for n, o in lo.items():
                o.hide_render = n == 'lens' or (look is not None and n not in CORPO and n not in LOOKS[look])
            for n in todo:
                if 'glasses' in lo: lo['glasses'].hide_render = n in ('viso', 'barba') or look not in ('visiera', 'berretto')   # niente occhiaie nere dove gli occhiali non ci sono
                activate(lo[n]); bpy.ops.object.bake(type='AO', margin=0, use_clear=first); first = False
    else:
        mat, show = high_material()
        ao = next(n for n in mat.node_tree.nodes if n.type == 'AMBIENT_OCCLUSION')
        for l in list(ao.outputs['AO'].links):
            s = l.to_socket
            mat.node_tree.links.remove(l)
            s.default_value = 1.0
        if kind == 'arms':
            for n in mat.node_tree.nodes:
                if n.type == 'TEX_WAVE':
                    n.inputs['Scale'].default_value = 420
        img = tela_bianca(what, S, what == 'color')
        show({'color': 'color', 'orm': 'orm', 'normal': 'bsdf'}[what])
        for i, n in enumerate(names):
            hs = [high(src, m, kind, mat)[2] for m in STRATI.get(n, (n,)) if not (kind == 'arms' and m == 'cinghie')]
            if n == 'cloth' and kind == 'body':
                for h in [*hs, lo[n]]: divarica(h, 0.035)
            bake_sel(hs, lo[n], img, 'NORMAL' if what == 'normal' else 'EMIT', {'color': 6, 'orm': 4, 'normal': 8}[what], CAGE.get(n, 0.012), i == 0)
            for h in hs: bpy.data.objects.remove(h)
    np.save(f'{out}/{pre}_{what}.npy', px(img).astype(np.float16))
    print('ok', what, flush=True)


def fine(out, kind):
    pre = 'soldier' if kind == 'body' else 'arms'
    from scipy.ndimage import distance_transform_edt

    cotti = []

    def pieno(k):   # ogni punto non cotto prende il colore del punto cotto piu' vicino: niente fessure sulle cuciture
        q = np.load(f'{out}/{pre}_{k}.npy').astype(np.float32)
        if k == 'normal':   # il rilievo riempie tutto da se': vale la maschera del colore
            ok = cotti[0]
        else:
            ok = q[:, :, 3] > 0.5
            if k != 'ao':
                ok &= q[:, :, :3].sum(2) > 1e-4
            cotti.append(ok)
        i = distance_transform_edt(~ok, return_distances=False, return_indices=True)
        print(k, 'cotti', round(float(ok.mean()), 3))
        return q[i[0], i[1], :3]
    c, o, n, a = (pieno(k) for k in ('color', 'orm', 'normal', 'ao'))
    a = a[:, :, 0]
    A = np.repeat(np.repeat(a, 2, 0), 2, 1)
    A[1:-1, 1:-1] = (A[1:-1, 1:-1] * 2 + A[:-2, 1:-1] + A[2:, 1:-1] + A[1:-1, :-2] + A[1:-1, 2:]) / 6
    A = np.where(np.abs(o[:, :, 2] - 0.75) < 0.05, 1.0, A)  # la lente non e' stata cotta: niente occlusione
    o[:, :, 0] = A
    c *= (0.62 + 0.38 * np.clip(A * 1.15, 0, 1))[..., None] ** 0.5
    for q, k in ((c, 'color'), (o, 'orm'), (n, 'normal')):
        save(q, f'{out}/{pre}_{k}.png', False)


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'fine':
        fine(sys.argv[2], sys.argv[3])
    else:
        soldier.SRC = sys.argv[2]
        if c == 'low':
            TU = Tuta(sys.argv[2])
            low(sys.argv[2], sys.argv[3], sys.argv[4])
        elif c == 'livelli':   # solo il GLB, dal modello leggero gia' salvato: le texture cotte restano valide
            TU = Tuta(sys.argv[2])
            bpy.ops.wm.open_mainfile(filepath=f"{sys.argv[3]}/{'soldier' if sys.argv[4] == 'body' else 'arms'}.blend")
            livelli(sys.argv[3], sys.argv[4], {n: bpy.data.objects[n] for n in CORPO + TESTE if n in bpy.data.objects} if sys.argv[4] == 'body' else {o.name: o for o in bpy.data.objects if o.type == 'MESH'})
        else:
            bake(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
