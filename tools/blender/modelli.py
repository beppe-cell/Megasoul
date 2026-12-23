"""Auto, mobili e oggetti di casa: importa i modelli liberi, li porta tutti alla stessa convenzione e li veste con un solo atlante.

uso: python modelli.py <sorgenti> <dir>   ->  <dir>/mod/<nome>.{v,i}.bin, <dir>/mod/lista.json, <dir>/cose/cNN.png
poi: node ../node/semplifica.mjs <dir>/mod   (due livelli di dettaglio sugli stessi vertici)

Sorgenti: <sorgenti>/ph/<nome> (Poly Haven, glTF 1k), <sorgenti>/giu/<nome>/x (Gazebo Fuel, OpenGameArt).
Mobili: x da 0 a larghezza, y da 0 (muro) alla profondita', z in alto. Auto: x da 0 alla lunghezza col muso verso +x, y da 0 alla larghezza.
Vertici: posizione, normale, uv nell'atlante (8 float). Alfa dell'atlante: mobili = lucidita'; auto = 1 vernice, .5 resto, 0 vetro.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

LATO = 1024
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'


class Atlante:
    """Strati da 1024 px divisi in celle quadrate da 1024, 512, 256 o 128."""
    def __init__(self): self.S, self.libere = [], {512: [], 256: [], 128: []}

    def cella(self, n):
        if n == LATO:
            self.S.append(np.zeros((LATO, LATO, 4), np.float32)); return len(self.S) - 1, 0, 0
        if not self.libere[n]:
            s, x, y = self.cella(n * 2); self.libere[n] = [(s, x + a * n, y + b * n) for b in (0, 1) for a in (0, 1)]
        return self.libere[n].pop(0)

    def metti(self, im, n):
        """im: colore + alfa in 0..1. Ritorna la funzione che porta le uv (v dall'alto) nell'atlante e lo strato."""
        s, x, y = self.cella(n)
        k = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
        if k.size != (n, n): k = Image.merge('RGBA', [c.resize((n, n), Image.LANCZOS) for c in k.split()])
        self.S[s][y:y + n, x:x + n] = np.asarray(k, np.float32) / 255
        m = 1.0 if n < LATO else 0.0
        return s, lambda uv: np.stack([(x + m + np.clip(uv[:, 0], 0, 1) * (n - 2 * m)) / LATO, (y + m + np.clip(uv[:, 1], 0, 1) * (n - 2 * m)) / LATO], 1)

    def salva(self, d):
        os.makedirs(d, exist_ok=True)
        for i, s in enumerate(self.S): Image.fromarray((s * 255 + .5).astype(np.uint8), 'RGBA').save(f'{d}/c{i:02d}.png')
        print('strati', len(self.S))


A = Atlante()
M = {}


def apri(f, n=None):
    im = Image.open(f).convert('RGB')
    if n: im = im.resize((n, n), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def salva(nome, P, N, UV, I, S, **k):
    """S = strato di ogni vertice."""
    P, N, UV = (np.asarray(a, np.float32) for a in (P, N, UV)); I = np.asarray(I, np.uint32).reshape(-1, 3)
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    S = np.broadcast_to(np.asarray(S, np.float32), (len(P),))
    v = np.concatenate([P, N, UV, S[:, None]], 1).astype(np.float32)
    v, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True); I = inv.reshape(-1)[I]
    I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])].astype(np.uint32)
    v.tofile(f'{OUT}/mod/{nome}.v.bin'); I.tofile(f'{OUT}/mod/{nome}.i.bin')
    lo, hi = v[:, :3].min(0), v[:, :3].max(0)
    M[nome] = dict(n=len(v), t=len(I), lo=[round(float(x), 4) for x in lo], hi=[round(float(x), 4) for x in hi], **k)
    print(f'{nome:12s} v {len(v):6d} t {len(I):6d} dim {np.round(hi - lo, 2)} strati {sorted(set(S.astype(int)))}')


# ------------------------------------------------------------------ modelli importati
def dae(f):
    """Lettore minimo di COLLADA: triangoli con posizione, normale e uv, un gruppo per materiale."""
    import xml.etree.ElementTree as ET
    r = ET.parse(f).getroot(); X = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}; R = []
    for m in r.iterfind('.//c:mesh', X):
        A_ = {x.get('id'): np.array(x.find('c:float_array', X).text.split(), float).reshape(-1, int(x.find('.//c:accessor', X).get('stride'))) for x in m.iterfind('c:source', X)}
        ve = m.find('c:vertices', X); A_[ve.get('id')] = A_[ve.find('c:input', X).get('source')[1:]]
        for t in m.iterfind('c:triangles', X):
            q = {i.get('semantic'): (i.get('source')[1:], int(i.get('offset'))) for i in t.iterfind('c:input', X)}; w = max(o for _, o in q.values()) + 1
            p = np.concatenate([np.array(x.text.split(), int) for x in t.iterfind('c:p', X)]).reshape(-1, w); g = lambda k: A_[q[k][0]][p[:, q[k][1]]]
            R.append((t.get('material') or '', g('VERTEX')[:, :3], g('NORMAL')[:, :3], g('TEXCOORD')[:, :2]))
    return R


def maglie(f):
    """Geometria di un file: per ogni materiale (nome, P, N, UV) a tre vertici per triangolo, con gli assi di Blender."""
    if f.endswith('.dae'): return dae(f)
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    e = f.rsplit('.', 1)[-1].lower()
    {'fbx': bpy.ops.import_scene.fbx, 'gltf': bpy.ops.import_scene.gltf, 'glb': bpy.ops.import_scene.gltf, 'obj': lambda filepath: bpy.ops.wm.obj_import(filepath=filepath, forward_axis='Y', up_axis='Z')}[e](filepath=f)
    bpy.context.view_layer.update(); R = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.uv_layers: continue
        m = o.data; m.calc_loop_triangles(); W = np.array(o.matrix_world); W3 = np.linalg.inv(W[:3, :3]).T
        nl = len(m.loops); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        vi = np.empty(nl, np.int32); m.loops.foreach_get('vertex_index', vi); no = np.empty(nl * 3, np.float32); m.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3) @ W3.T
        uv = np.empty(nl * 2, np.float32); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        k = len(m.loop_triangles); lt = np.empty(k * 3, np.int32); m.loop_triangles.foreach_get('loops', lt); lt = lt.reshape(-1, 3); mi = np.empty(k, np.int32); m.loop_triangles.foreach_get('material_index', mi)
        if np.linalg.det(W[:3, :3]) < 0: lt = lt[:, ::-1]
        for j in np.unique(mi):
            nm = (m.materials[j].name if j < len(m.materials) and m.materials[j] else '') + '@' + o.name; q = lt[mi == j]
            R.setdefault(nm, []).append((co[vi[q]].reshape(-1, 3), no[q].reshape(-1, 3), uv[q].reshape(-1, 2)))
    return [(n, *(np.concatenate([x[i] for x in v]) for i in range(3))) for n, v in R.items()]


def ph_tex(d, nome, uso='diff'):
    import glob
    r = sorted(glob.glob(f'{d}/textures/*.jpg') + glob.glob(f'{d}/textures/*.png')); c = [f for f in r if f'{nome}_{uso}_1k' in os.path.basename(f)]
    return c[0] if c else None


def lucido(d, nome):
    """Colore con i contatti gia' dentro e lucidita' nell'alfa, dalle mappe del modello."""
    c = apri(ph_tex(d, nome)); f = ph_tex(d, nome, 'arm') or ph_tex(d, nome, 'nor_gl'); a = apri(f) if f and 'arm' in f else np.full_like(c, .6)
    if 'arm' not in (f or ''): a[..., 0] = 1; a[..., 2] = 0
    if a.shape != c.shape: a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize(c.shape[1::-1], Image.LANCZOS), np.float32) / 255
    k = c * (.35 + .65 * a[..., :1])
    return np.concatenate([k, np.clip(1 - a[..., 1:2], 0, 1) * (1 + .5 * a[..., 2:3])], 2)


def mobile(nome, src, dim, px=512, ruota=0, togli=(), celle=None, prepara=None, pieno=None, **k):
    """Modello di Poly Haven portato alla misura dim = (larghezza, profondita', altezza); None = scala uguale alle altre."""
    d = f'{SRC}/ph/{src}'; P, N, UV, S = [], [], [], []; fatte = {}
    for n, p, no, uv in maglie(f'{d}/{src}_1k.gltf'):
        mat = n.split('@')[0]
        if any(t in n for t in togli): continue
        b = mat.split('.')[0]
        if pieno and pieno[0] in n: fatte[b] = fatte.get(b) or A.metti(np.broadcast_to(np.array(pieno[1], np.float32), (128, 128, 4)), 128)
        elif ph_tex(d, b) is None: b = src
        if b not in fatte:
            im = lucido(d, b)
            if prepara: im = prepara(b, im)
            if nome != 'specchio': im[..., 3] = np.minimum(im[..., 3], .80)      # sopra .9 il gioco disegna uno specchio
            fatte[b] = A.metti(im, (celle or {}).get(b, px))
        s, f = fatte[b]
        if uv.min() < -.02 or uv.max() > 1.02: uv = uv - np.floor(uv.reshape(-1, 3, 2).mean(1)).repeat(3, 0); print('  uv fuori', src, b, uv.min().round(2), uv.max().round(2))
        P.append(p); N.append(no); UV.append(f(np.stack([uv[:, 0], 1 - uv[:, 1]], 1))); S.append(np.full(len(p), s))
    P, N, UV, S = (np.concatenate(a) for a in (P, N, UV, S))
    a = math.radians(180 + ruota); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); P, N = P @ R.T, N @ R.T
    lo, hi = P.min(0), P.max(0); D = hi - lo; q = [w / e for w, e in zip(dim, D) if w]; u = sum(q) / len(q)
    sc = np.array([w / e if w else u for w, e in zip(dim, D)]); P = (P - lo) * sc; N = N / sc
    salva(nome, P, N, UV, np.arange(len(P)), S, **k)


# ------------------------------------------------------------------ auto
def hsv(c):
    mx, mn = c.max(-1), c.min(-1); return mx, np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-4), 0)


def sfuma(m, r=.8): return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def riq(sh, *R):
    m = np.zeros(sh[:2], bool)
    for x0, y0, x1, y1 in R: m[int(y0 * sh[0]):int(y1 * sh[0]), int(x0 * sh[1]):int(x1 * sh[1])] = True
    return m


def poli(sh, *R):
    im = Image.new('L', (sh[1], sh[0])); d = ImageDraw.Draw(im)
    for r in R: d.polygon([(x * sh[1], y * sh[0]) for x, y in r], fill=255)
    return np.asarray(im) > 128


def veste(c, vern, vetro, bianco=.86):
    """Unisce colore e maschera. La vernice diventa grigio chiaro neutro: la tinta la da' l'istanza; il vetro diventa scuro."""
    vern = sfuma(vern); vetro = sfuma(vetro, .7) * (1 - vern)
    g = c.mean(-1); hi = np.percentile(g[vern > .9], 80) if (vern > .9).any() else 1
    k = np.clip(g / hi, 0, 1.12) * bianco
    c = c + (k[..., None] - c) * vern[..., None]; c = c + (np.array((.035, .045, .05)) + .10 * c - c) * vetro[..., None]
    return np.concatenate([c, (.5 + .5 * vern - .5 * vetro)[..., None]], 2)


def auto(nome, f, tex, L, larg, asse, ruote=None, **k):
    """tex: funzione nome-materiale -> (strato, porta uv) oppure None per non disegnarlo. asse: direzione del muso nel file."""
    P, N, UV, S = [], [], [], []
    for n, p, no, uv in maglie(f):
        t = tex(n)
        if t is None: continue
        s, g = t; uv = uv - np.floor(uv.reshape(-1, 3, 2).mean(1)).repeat(3, 0)
        P.append(p); N.append(no); UV.append(g(np.stack([uv[:, 0], 1 - uv[:, 1]], 1))); S.append(np.full(len(p), s))
    P, N, UV, S = (np.concatenate(a) for a in (P, N, UV, S))
    a = -math.atan2(asse[1], asse[0]); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); P, N = P @ R.T, N @ R.T
    lo, hi = P.min(0), P.max(0); D = hi - lo; sx = L / D[0]; sc = np.array([sx, larg / D[1] if larg else sx, sx * k.pop('alto', 1)])
    P = (P - lo) * sc; N = N / sc
    salva(nome, P, N, UV, np.arange(len(P)), S, auto=1, **k)


def tutte_auto():
    g = f'{SRC}/giu'
    # utilitaria: rossa e blu dello stesso modello danno la maschera esatta della vernice
    b, r, u = (apri(f'{g}/{k}/x/materials/textures/hatchback.png') for k in ('hatch', 'hatchr', 'hatchb'))
    vern = np.clip((np.abs(r - u).max(-1) - .02) / (.10 * np.maximum(b.mean(-1), .25)), 0, 1)
    v = poli(b.shape, [(.235, .20), (.27, .115), (.33, .17), (.35, .43), (.30, .73), (.265, .72), (.235, .56)], [(.33, .525), (.51, .54), (.51, .795), (.32, .735)], [(.745, .69), (.90, .69), (.905, .805), (.745, .805)]) & (vern < .5) & (b.mean(-1) > .22) & (hsv(b)[1] < .25)
    t = A.metti(veste(b, vern, v), 1024)
    w3 = apri(f'{g}/hatch/x/materials/textures/wheels3.png'); w = A.metti(np.concatenate([w3, np.full_like(w3[..., :1], .5)], 2), 512)
    auto('utilitaria', f'{g}/hatch/x/meshes/hatchback.obj', lambda n: w if 'Wheel' in n.split('@')[0] else t, 4.05, 1.98, ASSE['utilitaria'], lod=(1700, 520))
    # pickup
    c = apri(f'{g}/pickup/x/materials/textures/pickup_diffuse.jpg'); V, s = hsv(c); g_ = c.mean(-1); sh = c.shape
    c[riq(sh, (.265, .855, .30, .895))] = np.median(c[riq(sh, (.20, .855, .25, .895))], 0)      # via lo stemma
    c[int(.835 * 1024):int(.90 * 1024), int(.255 * 1024):int(.284 * 1024)] = np.median(c[int(.85 * 1024):int(.88 * 1024), int(.18 * 1024):int(.24 * 1024)], (0, 1))
    c[riq(sh, (.36, .74, .51, .80))] *= .45      # passaruota dentro il cassone
    carr = riq(sh, (.03, .0, 1, .285), (.13, .50, 1, .70), (.10, .80, .285, .94), (0, .0, .21, .09), (.86, .46, 1, .50), (.62, .0, .97, .09)); fuori = riq(sh, (.03, .30, 1, .50))
    vern = np.clip((g_ - .30) / .16, 0, 1) * (s < .16) * carr * ~riq(sh, (.90, .70, 1, .82))
    v = poli(sh, [(.27, .12), (.33, .02), (.475, .015), (.475, .11)], [(.50, .015), (.59, .015), (.585, .108), (.505, .108)], [(.385, .51), (.55, .51), (.555, .64), (.43, .685), (.39, .60)], [(.82, .51), (.905, .51), (.905, .645), (.83, .64)]) & (g_ < .42)
    t2 = A.metti(veste(c, vern, v), 1024); w2 = apri(f'{g}/pickup/x/materials/textures/wheels2.jpg'); w_ = A.metti(np.concatenate([w2, np.full_like(w2[..., :1], .5)], 2), 512)
    auto('pickup', f'{g}/pickup/x/meshes/pickup.dae', lambda n: w_ if 'heel' in n.split('@')[0] else t2, 5.05, 1.98, ASSE['pickup'], lod=(2300, 700))
    # fuoristrada
    c = apri(f'{g}/suv/x/materials/textures/suv.png'); V, s = hsv(c); g_ = c.mean(-1); sh = c.shape
    y0, y1, a, e = 810, 848, 570, 632; c[y0:y1, a:e] = c[y0:y1, a - 8:a - 2].mean(1, keepdims=True) + (c[y0:y1, e + 2:e + 8].mean(1, keepdims=True) - c[y0:y1, a - 8:a - 2].mean(1, keepdims=True)) * np.linspace(0, 1, e - a)[None, :, None]      # via lo stemma
    carr = riq(sh, (0, .69, .90, 1), (.27, .0, .54, .24), (.62, .02, .84, .24), (0, .24, .68, .46)) ; g_ = c.mean(-1)
    vern = np.clip((g_ - .34) / .16, 0, 1) * (s < .14) * carr
    v = (poli(sh, [(.02, .905), (.205, .905), (.225, .975), (.02, .975)], [(.24, .90), (.385, .90), (.385, .975), (.255, .975)], [(.43, .89), (.59, .89), (.575, .975), (.43, .975)], [(.565, .25), (.665, .25), (.66, .46), (.57, .43)], [(.63, .11), (.80, .11), (.80, .215), (.63, .215)], [(.425, .25), (.55, .25), (.55, .36), (.43, .36)])) & (g_ < .30)
    t3 = A.metti(veste(c, vern, v), 1024); w4 = apri(f'{g}/suv/x/materials/textures/wheels_01.png'); w5 = A.metti(np.concatenate([w4, np.full_like(w4[..., :1], .5)], 2), 512)
    auto('fuoristrada', f'{g}/suv/x/meshes/suv.obj', lambda n: w5 if 'Wheel' in n.split('@')[0] else t3, 4.70, 1.95, ASSE['fuoristrada'], lod=(2600, 800))
    # camion
    c = apri(f'{g}/tbox/x/meshes/TruckBox_Diffuse.png'); V, s = hsv(c); g_ = c.mean(-1); sh = c.shape
    vetro = riq(sh, (.50, 0, 1, .20), (.60, .19, 1, .41)) & (c[..., 2] - c[..., 0] > .02) & ~riq(sh, (.59, .29, .83, .40))
    vern = np.clip((g_ - .5) / .15, 0, 1) * (s < .08) * riq(sh, (0, 0, .40, .50))
    t4 = A.metti(veste(c, vern, vetro), 1024)
    auto('camion', f'{g}/tbox/x/meshes/truck.obj', lambda n: t4, 6.3, 2.25, ASSE['camion'], lod=(3200, 900))
    # furgone
    c = apri(f'{g}/uaz452/x/UazTex.png', 512); o = apri(f'{g}/uaz452/x/UazTexOrange.png', 512); V, s = hsv(c); g_ = c.mean(-1)
    vern = np.clip((np.abs(c - o).max(-1) - .10) / .12, 0, 1); vetro = (c[..., 2] > c[..., 0] * 1.6 + .05) & (vern < .5) & (c[..., 2] > .12)
    t5 = A.metti(veste(c, vern, vetro), 512)
    wh = apri(f'{g}/uaz452/x/Wheel.png', 256); w6 = A.metti(np.concatenate([wh, np.full_like(wh[..., :1], .5)], 2), 256)
    auto('furgone', f'{g}/uaz452/x/uaz_452.fbx', lambda n: None if 'Plate' in n else w6 if 'Wheel' in n else t5, 4.30, 1.86, ASSE['furgone'], lod=(1100, 420))
    # sotto il telo
    d = f'{SRC}/ph/covered_car'; im = lucido(d, 'covered_car'); im[..., 3] = .5; t6 = A.metti(im, 512)
    auto('coperta', f'{d}/covered_car_1k.gltf', lambda n: t6, 4.30, 1.74, ASSE['coperta'], lod=(2600, 700))


ASSE = dict(utilitaria=(0, -1), pickup=(0, 1), fuoristrada=(0, 1), camion=(1, 0), furgone=(0, 1), coperta=(0, -1))


# ------------------------------------------------------------------ modelli costruiti qui
class Pezzo:
    """Piccolo costruttore: scatole smussate, tubi, solidi di rotazione. Ogni pezzo legge una cella dell'atlante a scala fissa."""
    def __init__(self): self.P, self.N, self.U, self.S, self.I, self.n = [], [], [], [], [], 0

    def add(self, P, N, U, I, cel):
        s, f = cel; P, N = np.asarray(P, float), np.asarray(N, float)
        self.P.append(P); self.N.append(N); self.U.append(f(np.asarray(U, float))); self.S.append(np.full(len(P), s)); self.I.append(np.asarray(I).reshape(-1, 3) + self.n); self.n += len(P)

    def scatola(self, x0, x1, y0, y1, z0, z1, cel, r=.012, scala=1.5, uv=None, seg=1):
        """Scatola con gli spigoli smussati: superficie di una sfera a cubo stirata. uv = (u0, v0, u1, v1) nella cella per ogni faccia, oppure scala in metri per cella."""
        r = min(r, (x1 - x0) / 2.01, (y1 - y0) / 2.01, (z1 - z0) / 2.01); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); h = np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
        for ax in range(3):
            for sg in (1, -1):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                if ax == 1: u, v = 0, 2
                if ax == 0: u, v = 1, 2
                a = lambda e: np.r_[-e, -e + r, e - r, e]; gu, gv = a(h[u]), a(h[v]); P, N, U = [], [], []
                for j, q in enumerate(gv):
                    for i, p in enumerate(gu):
                        o = np.zeros(3); o[u], o[v], o[ax] = p, q, sg * h[ax]; k = np.clip(o, -(h - r), h - r); d = o - k; l = np.linalg.norm(d); d = d / l; P.append(c + k + d * r); N.append(d)
                        fu, fv = (p + h[u]) / (2 * h[u]), (q + h[v]) / (2 * h[v]); fu = fu if (sg > 0) == (ax != 1) else 1 - fu
                        U.append((uv[0] + (uv[2] - uv[0]) * fu, uv[1] + (uv[3] - uv[1]) * (1 - fv)) if uv else (((p + c[u]) / scala) % 1 if False else (fu * 2 * h[u] / scala + (c[u] * .37) % .3) % 1.0001, ((1 - fv) * 2 * h[v] / scala + (c[v] * .53) % .3) % 1.0001))
                I = []
                for j in range(3):
                    for i in range(3):
                        t = j * 4 + i; q = [(t, t + 1, t + 5), (t, t + 5, t + 4)]
                        I += q if (np.cross(np.eye(3)[u], np.eye(3)[v])[ax] * sg > 0) else [x[::-1] for x in q]
                self.add(P, N, U, I, cel)

    def giro(self, x, y, prof, cel, n=14, uv=(0, 0, 1, 1), asse='z'):
        """Solido di rotazione: prof = [(raggio, quota)] dal basso; normali morbide lungo il profilo dove l'angolo e' piccolo."""
        q = np.array(prof, float); P, N, U, I = [], [], [], []
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; L = L / L[-1]
        for k in range(len(q) - 1):
            d = q[k + 1] - q[k]; nr = np.array([d[1], -d[0]]) / (np.linalg.norm(d) + 1e-9)
            def nn(j, m):
                if 0 <= m < len(q) - 1:
                    e = q[m + 1] - q[m]; f = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-9)
                    if f @ nr > .75: return (f + nr) / np.linalg.norm(f + nr)
                return nr
            n0, n1 = nn(k, k - 1), nn(k + 1, k + 1); b = len(P)
            for i in range(n + 1):
                a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
                for (r, z), m, l in ((q[k], n0, L[k]), (q[k + 1], n1, L[k + 1])):
                    P.append((x + r * c, y + r * s, z)); N.append((m[0] * c, m[0] * s, m[1])); U.append((uv[0] + (uv[2] - uv[0]) * i / n, uv[3] - (uv[3] - uv[1]) * l))
            for i in range(n):
                t = b + i * 2; I += [(t, t + 2, t + 3), (t, t + 3, t + 1)]
        P, N = np.array(P), np.array(N)
        if asse != 'z':
            O = P - (x, y, 0); G = {'x': lambda a: a[:, (2, 0, 1)], 'y': lambda a: a[:, (0, 2, 1)] * (1, 1, -1)}[asse]; P = G(O) + (x, y, 0); N = G(N)
        self.add(P, N, U, I, cel)

    def foglio(self, F, nu, nv, cel, uv=(0, 0, 1, 1)):
        """Superficie parametrica F(s, t) -> punto, s e t da 0 a 1."""
        s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); s, t = s.ravel(), t.ravel(); e = 1e-3; P = F(s, t)
        N = np.cross(F(s + e, t) - F(s - e, t), F(s, t + e) - F(s, t - e)); a = (np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)).ravel()
        I = np.concatenate([np.stack([a, a + 1, a + nu + 2], 1), np.stack([a, a + nu + 2, a + nu + 1], 1)]); self.add(P, N, np.stack([uv[0] + (uv[2] - uv[0]) * s, uv[3] - (uv[3] - uv[1]) * t], 1), I, cel)

    def fine(self, nome, **k): salva(nome, *(np.concatenate(a) for a in (self.P, self.N, self.U, self.I, self.S)), **k)


def etichette():
    """Foglio 512x512 per la roba sugli scaffali: dorsi di libri, etichette di barattoli, scatole, tinte piene."""
    im = Image.new('RGB', (512, 512), (120, 110, 95)); d = ImageDraw.Draw(im); r = np.random.default_rng(5); hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    TIT = ['MARE', 'STORIA', 'ORTO', 'VIAGGI', 'FIABE', 'CUCINA', 'ATLANTE', 'POESIE', 'NODI', 'PESCI', 'MOTORI', 'STELLE', 'ERBE', 'GEOMETRIA', 'RACCONTI', 'VENTO']
    C = ['7a2a22', '2c4a5e', 'b08a3c', '3d5a3a', '5a3b52', '8a5a34', '24313d', 'a8482e', '4f6d72', 'c9b98d', '5d2430', '37505c', '6e7a3f', '8d2f2a', '2f3a5a', '9a7a55']
    for i, (t, c) in enumerate(zip(TIT, C)):       # 16 dorsi da 32x208
        x = i * 32; k = hx(c); d.rectangle((x, 0, x + 31, 207), fill=k); d.rectangle((x, 0, x + 2, 207), fill=tuple(int(v * .7) for v in k)); d.rectangle((x + 29, 0, x + 31, 207), fill=tuple(int(v * .75) for v in k)); o = hx('d9c48a') if i % 3 else hx('e9e2d0')
        for y in (14, 20, 186): d.line((x + 3, y, x + 28, y), fill=o, width=2)
        f = Image.new('L', (150, 26)); g = ImageDraw.Draw(f); F = ImageFont.truetype(FONT, 17); g.text((75, 12), t, font=F, fill=255, anchor='mm'); im.paste(o, (x + 3, 30), f.rotate(90, expand=True))
    L = [('PELATI', 'b3271d', 'f4e6c4'), ('TONNO', '1f4e79', 'f2efe2'), ('CECI', 'c98f2a', '3a2312'), ('FAGIOLI', '3f6b3a', 'f6ecc8')]
    for i, (t, a, b) in enumerate(L):               # 4 etichette da 128x96
        x = i * 128; d.rectangle((x, 208, x + 127, 303), fill=hx(a)); d.rectangle((x, 208, x + 127, 215), fill=(190, 190, 186)); d.rectangle((x, 296, x + 127, 303), fill=(190, 190, 186)); d.rectangle((x, 236, x + 127, 272), fill=hx(b)); d.text((x + 64, 254), t, font=ImageFont.truetype(FONT, 24), fill=hx(a), anchor='mm'); d.ellipse((x + 54, 276, x + 74, 292), fill=hx(b))
    B = [('RISO', 'e8dfc8', '2d5a8a'), ('SALE', '2f6d8c', 'f3efe2'), ('PASTA', '23407a', 'f0c84a'), ('SAPONE', 'e6e2d6', '3b7a55')]
    for i, (t, a, b) in enumerate(B):               # 4 fronti di scatola da 128x144
        x = i * 128; d.rectangle((x, 304, x + 127, 447), fill=hx(a)); d.rectangle((x + 8, 330, x + 119, 372), fill=hx(b)); d.text((x + 64, 351), t, font=ImageFont.truetype(FONT, 28), fill=hx(a), anchor='mm'); d.ellipse((x + 34, 384, x + 94, 434), outline=hx(b), width=5)
    for i, c in enumerate(['b89468', 'e9e4d4', '2f4a36', '6d4a2a', 'd8d5cc', '3a3a3c', 'c9b98d', 'f1ead6']): d.rectangle((i * 64, 448, i * 64 + 63, 511), fill=hx(c))      # cartone, carta, vetro verde, vetro bruno, ceramica, nero, paglia, paralume
    a = np.asarray(im, np.float32) / 255; a = a * (1 + r.normal(0, .025, a.shape[:2]))[..., None]; g = np.full((512, 512, 1), .35, np.float32); g[448:, 128:256] = .85; g[448:, 256:320] = .7; g[208:304] = .6
    return np.concatenate([a, g], 2)


def tappeti():
    """Due tappeti orientali di disegno proprio, uno sopra l'altro: 512x256 ciascuno."""
    O = []
    for s, (a, b, c, e) in enumerate(((('6e1f1a'), 'c9a869', '24344a', 'd9c9a3'), ('2a3d4f', 'b98f55', '7a2b22', 'd6c7a4'))):
        hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
        W, H = 512, 256; x, y = np.meshgrid(np.arange(W), np.arange(H)); X, Y = np.abs(x - W / 2 + .5), np.abs(y - H / 2 + .5); m = np.minimum(W / 2 - X, H / 2 - Y); k = np.broadcast_to(hx(a), (H, W, 3)).copy()
        def su(z, col): k[z] = hx(col)
        su((m > 34) & (((X * .5 + Y) % 26 < 3) | ((X * .5 - Y) % 26 < 3)), c); q = X / 190 + Y / 84; su(q < 1, c); su((q < .92) & (q > .86), b); su(q < .8, a); su((q < .8) & (((X // 7 + Y // 7) % 4) == 0), e); su(q < .42, b); su(q < .34, c); su(q < .16, e)
        su(m < 34, c); su((m < 34) & (np.hypot((x % 24) - 11.5, (m - 20)) < 7), b); su((m < 34) & (np.hypot((x % 24) - 11.5, (m - 20)) < 3.4), a); su((m < 8) | ((m > 31) & (m < 35)), b); su(m < 4, e)
        n = np.random.default_rng(s).normal(0, 1, (H, W)); k = k * (1 + .05 * n + .05 * ((y % 3) == 0))[..., None]; w = np.asarray(Image.fromarray((np.random.default_rng(s + 9).random((9, 17)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        O.append(k * (.78 + .30 * w)[..., None] * .92)
    return np.concatenate([np.concatenate(O), np.full((512, 512, 1), .04, np.float32)], 2)


def costruiti():
    T = f'{SRC}/tex'; c = {}
    for k, f, l in (('legno', 'c08', .35), ('metallo', 'c10', .55), ('stoffa', 'c11', .05), ('assi', 'c06', .35)): im = apri(f'{T}/{f}.png', 512); c[k] = A.metti(np.concatenate([im, np.full_like(im[..., :1], l)], 2), 512)
    r = A.metti(etichette(), 512); tp = A.metti(tappeti(), 512); q = lambda x0, y0, x1, y1: (x0 / 512, y0 / 512, x1 / 512, y1 / 512); tinta = lambda i: q(i * 64 + 6, 456, i * 64 + 58, 504)
    rng = np.random.default_rng(3)
    # --- letto a castello
    p = Pezzo(); m = c['metallo']
    for x in (.025, .925):
        for y in (.03, 1.97): p.giro(x, y, [(.0, .0), (.026, .0), (.026, 1.72), (.022, 1.745), (0, 1.75)], m, 10, (.1, .1, .25, .9))
    for z in (.40, 1.36):
        for y in (.03, 1.97): p.scatola(.03, .92, y - .015, y + .015, z - .05, z, m, .006)
        for x in (.025, .925): p.scatola(x - .015, x + .015, .04, 1.96, z - .05, z, m, .006)
    for y in (.03, 1.97):
        for z in (.75, 1.64): p.scatola(.03, .92, y - .01, y + .01, z - .02, z + .02, m, .006)
    for k in range(4): p.scatola(.915, .955, .62, .64, .55 + k * .26, .57 + k * .26, m, .004)
    p.fine('castello', lod=(900, 300), tinta=1)
    p = Pezzo(); s = c['stoffa']; e = .5
    f = lambda sm: (lambda S, T_: np.stack([.04 + S * .87, .05 + T_ * 1.9, .105 + .035 * np.sin(S * 3.1416) ** .5 * np.sin(np.clip(T_, 0, 1) * 3.1416) ** .3 + .006 * np.sin(S * 17 + T_ * 5) * np.sin(T_ * 23)], 1))
    p.scatola(.03, .92, .05, 1.95, 0, .11, s, .04, 2.0); p.foglio(lambda S, T_: np.stack([.02 + S * .91, .62 + T_ * 1.34, .118 + .012 * np.sin(S * 11 + T_ * 7) * np.sin(T_ * 9) + .006 * np.sin(S * 29)], 1), 12, 10, s, (.05, .05, .6, .95))
    for x in (.02, .93): p.foglio(lambda S, T_, x=x: np.stack([x + (.012 * np.sin(S * 24)) * (1 if x > .5 else -1), .62 + (S if x > .5 else 1 - S) * 1.34, .118 - (1 - T_) * .13], 1), 14, 1, s, (.05, .7, .6, .75))
    p.fine('materasso', lod=(700, 220), tinta=1)
    p = Pezzo(); p.foglio(lambda S, T_: np.stack([.16 + S * .62, .10 + T_ * .36, .115 + .11 * np.maximum(np.sin(S.clip(0, 1) * 3.1416) * np.sin(T_.clip(0, 1) * 3.1416), 0) ** .42], 1), 10, 7, s, (.6, .1, .95, .35)); p.fine('cuscino', lod=(140, 60), tinta=1)
    # --- armadietti
    p = Pezzo(); p.scatola(0, 1.2, 0, .43, .05, 1.85, m, .008)
    for x in (.06, 1.10):
        for y in (.05, .36): p.scatola(x, x + .05, y, y + .05, 0, .06, m, .004)
    for i in range(3):
        a = i * .4 + .012; b = a + .376; p.scatola(a, b, .42, .448, .09, 1.81, m, .006)
        for z in (1.60, 1.635, 1.67, 1.705, .22, .255, .29): p.scatola(a + .09, b - .09, .446, .453, z, z + .012, m, .002, uv=(.01, .01, .02, .02))
        p.scatola(b - .06, b - .035, .446, .468, .90, 1.02, m, .006); p.scatola(a + .13, b - .13, .446, .451, 1.46, 1.52, r, .001, uv=tinta(1))
    p.fine('armadietto', lod=(760, 240), tinta=1)
    # --- tende, tappeti, lampada da comodino
    for k, (n, w) in enumerate((('tenda', .42), ('tenda2', .30))):
        p = Pezzo(); fo = lambda S, T_, w=w, k=k: np.stack([S * w + .012 * np.sin(S * 9) * (1 - T_), .035 + .030 * np.sin(S * 6.2832 * (4 - k) + k) * (.55 + .45 * (1 - T_)) + .010 * np.sin(S * 11 + T_ * 3), T_ * 1.52], 1)
        p.foglio(fo, 22, 3, s, (.05, .05, .55, .95)); p.fine(n, lod=(132, 66), tinta=1)
    p = Pezzo(); p.giro(0, 0, [(.0, 0), (.012, 0), (.012, 1.75), (0, 1.75)], m, 8, (.1, .1, .2, .9), 'x'); p.giro(-.02, 0, [(0, -.04), (.028, -.025), (.030, 0), (.02, .02)], m, 8, (.1, .1, .2, .2), 'x'); p.giro(1.75, 0, [(.02, -.02), (.030, 0), (.028, .025), (0, .04)], m, 8, (.1, .1, .2, .2), 'x'); p.fine('asta', lod=(110, 60), tinta=1)
    for k in (0, 1):
        p = Pezzo(); p.foglio(lambda S, T_: np.stack([S * 2.4, T_ * 1.5, .010 + .003 * np.sin(S * 9 + k) * np.sin(T_ * 7)], 1), 12, 8, tp, (0, .5 * k + .002, 1, .5 * k + .498)); p.fine(f'tappeto{k}', lod=(192, 96), fermo=1)
    p = Pezzo(); p.giro(0, 0, [(0, 0), (.070, 0), (.075, .012), (.030, .030), (.022, .06), (.045, .12), (.048, .16), (.018, .21), (.010, .26), (.010, .30)], r, 14, tinta(4)); p.giro(0, 0, [(.125, .235), (.085, .41)], r, 16, tinta(7)); p.giro(0, 0, [(.083, .41), (.123, .235)], r, 16, tinta(7)); p.fine('abat', lod=(420, 160), tinta=1)
    # --- roba da scaffale: gruppi larghi fino a 30 cm, appoggiati a z = 0 e y = 0
    for k in range(4):
        p = Pezzo(); x = 0
        while x < .27:
            i = int(rng.integers(16)); w = rng.uniform(.022, .042); h = rng.uniform(.17, .235); g = rng.uniform(.12, .16); u = q(i * 32 + 1, 2, i * 32 + 31, 206)
            p.scatola(x, x + w, .02, .02 + g, 0, h, r, .002, uv=u); x += w + .0015
        p.fine(f'libri{k}', lod=(400, 130), fermo=1)
    for k in range(3):
        p = Pezzo()
        for i in range(3):
            for j in range(1 + (rng.random() < .6)):
                z = 0; x, y = .045 + i * .088, .05 + j * .085; e = int(rng.integers(4)); u = q(e * 128 + 1, 209, e * 128 + 127, 303)
                for l in range(1 + (rng.random() < .35)): p.giro(x, y, [(0, z), (.036, z), (.038, z + .004), (.038, z + .106), (.036, z + .11), (0, z + .11)], r, 12, u); z += .11
        p.fine(f'lattine{k}', lod=(420, 150), fermo=1)
    for k in range(3):
        p = Pezzo(); x = 0
        for i in range(2 + k % 2):
            e = int(rng.integers(4)); w = rng.uniform(.09, .13); h = rng.uniform(.17, .23); p.scatola(x, x + w, .03, .03 + rng.uniform(.06, .12), 0, h, r, .002, uv=q(e * 128 + 2, 306, e * 128 + 126, 446)); x += w + .006
        p.fine(f'scatole{k}', lod=(300, 90), fermo=1)
    p = Pezzo(); p.scatola(0, .30, .02, .22, 0, .17, r, .004, uv=tinta(0)); p.scatola(.02, .22, .04, .20, .171, .28, r, .004, uv=tinta(6)); p.fine('cartoni', lod=(200, 80), fermo=1)
    for k in range(2):
        p = Pezzo()
        for i in range(4 - k):
            x, y = .04 + i * .085, .07 + .03 * (i % 2); p.giro(x, y, [(0, 0), (.036, 0), (.037, .006), (.037, .16), (.030, .185), (.013, .215), (.013, .275), (.016, .277), (.016, .29), (0, .29)], r, 12, tinta(2 + (i + k) % 2))
        p.fine(f'bottiglie{k}', lod=(460, 170), fermo=1)
    p = Pezzo()
    for i in range(3): p.giro(.10, .11, [(0, i * .022), (.055, i * .022), (.10, i * .022 + .016), (.098, i * .022 + .019), (.05, i * .022 + .006), (0, i * .022 + .006)], r, 14, tinta(4))
    p.giro(.27, .10, [(0, 0), (.045, 0), (.05, .02), (.05, .10), (.046, .10), (.045, .02), (0, .02)], r, 14, tinta(4)); p.fine('piatti', lod=(420, 170), fermo=1)


def tela(f, im):
    """Una veduta trasformata in dipinto: ogni punto prende la media del riquadro vicino piu' uniforme, poi toni caldi."""
    from scipy.ndimage import uniform_filter
    c = apri(f); h, w = c.shape[:2]; k = min(w, int(h * 1.33)); c = c[:, (w - k) // 2:(w + k) // 2]; c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((512, 384), Image.LANCZOS), np.float32) / 255; r = 5
    m = np.stack([uniform_filter(c[..., i], 2 * r + 1) for i in range(3)], -1); q = (uniform_filter((c ** 2).sum(-1), 2 * r + 1) - (m ** 2).sum(-1)); B = np.full(q.shape, 1e9); O = m.copy()
    for dy in (-r, r):
        for dx in (-r, r): v = np.roll(q, (dy, dx), (0, 1)); z = v < B; B[z] = v[z]; O[z] = np.roll(m, (dy, dx), (0, 1))[z]
    O = np.clip((O - .5) * 1.12 + .47, 0, 1) * np.array((1.04, .97, .82)); O *= 1 + np.random.default_rng(1).normal(0, .035, O.shape[:2])[..., None]
    n = im.shape[:2]; O = np.stack([np.asarray(Image.fromarray(O[..., i].astype(np.float32)).resize(n[::-1], Image.BICUBIC)) for i in range(3)], -1); return np.concatenate([np.clip(O, 0, 1), im[..., 3:]], 2)


def mobili():
    mobile('divano0', 'Sofa_01', (2.0, .85, .88), lod=(1500, 420), tinta=1)
    mobile('divano1', 'sofa_02', (2.0, .84, .80), lod=(1500, 420), tinta=1)
    mobile('divano2', 'sofa_03', (2.0, .84, .88), celle={'sofa_03_fringe': 128}, lod=(2000, 520), tinta=1)
    mobile('letto', 'GothicBed_01', (1.6, 2.0, 1.12), lod=(2400, 600), tinta=1)
    mobile('lettino', 'vintage_day_bed', (2.0, .95, 1.0), lod=(1400, 420), ruota=0)
    mobile('armadio', 'GothicCabinet_01', (1.2, .60, 2.05), lod=(2000, 460), tinta=1)
    mobile('credenza', 'painted_wooden_cabinet_02', (.95, .46, 2.15), lod=(900, 300), tinta=1)
    mobile('base', 'painted_wooden_cabinet', (.92, .62, .925), lod=(900, 260), tinta=1)
    mobile('cucina', 'electric_stove', (.55, .62, .93), togli=('glass',), lod=(2000, 420))
    mobile('forno', 'vintage_microwave', (.52, .38, .30), px=256, togli=('glass',), lod=(500, 150))
    mobile('libreria', 'wooden_bookshelf_worn', (1.4, .36, 1.9), lod=(900, 300), tinta=1)
    mobile('scaffale', 'Shelf_01', (.90, .42, 1.9), lod=(182, 120), tinta=1)
    mobile('ferro', 'worn_metal_rack', (.90, .42, 1.9), lod=(900, 260))
    mobile('etagere', 'drawer_cabinet', (1.4, .36, 1.9), lod=(1500, 420), tinta=1)
    mobile('tavolo0', 'painted_wooden_table', (1.3, .72, .76), lod=(600, 240), tinta=1)
    mobile('tavolo1', 'dining_table', (1.3, .72, .765), lod=(900, 300))
    mobile('sedia0', 'painted_wooden_chair_01', (.44, .47, .94), lod=(560, 220), tinta=1)
    mobile('sedia1', 'painted_wooden_chair_02', (.44, .47, .92), lod=(700, 260), tinta=1)
    mobile('sedia2', 'dining_chair_02', (.44, .48, .95), lod=(800, 240), tinta=1)
    mobile('sediola', 'SchoolChair_01', (.50, .54, .86), px=256, lod=(800, 240), tinta=1)
    mobile('scrivania', 'metal_office_desk', (1.6, .75, .765), lod=(1300, 380), tinta=1)
    mobile('poltrona', 'modern_arm_chair_01', (.78, .88, .95), celle={'modern_arm_chair_01_legs': 256}, lod=(1200, 320))
    mobile('mobiletv', 'WoodenTable_03', (1.25, .46, .62), lod=(1000, 300))
    def tv(b, im):       # via la scritta del marchio, davanti e di fianco
        for x0, x1, y0, y1 in ((.372, .470, .690, .717), (.500, .534, .745, .832)): h, w = im.shape[:2]; r = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]; r[:] = np.median(r.reshape(-1, r.shape[2]), 0)
        return im
    mobile('tv', 'Television_01', (.56, .42, .43), px=256, prepara=tv, lod=(700, 160))
    mobile('radio', 'boombox', (.46, .12, None), px=256, celle={'boombox_speakers': 128}, lod=(600, 140))
    mobile('comodino', 'painted_wooden_nightstand', (.44, .42, .56), px=256, lod=(470, 200), tinta=1)
    mobile('como', 'vintage_wooden_drawer_01', (1.10, .50, .86), lod=(1200, 300), tinta=1)
    mobile('pendolo', 'vintage_grandfather_clock_01', (.55, .36, 1.95), togli=('glass',), lod=(1400, 340))
    # cinque quadri: la tela originale e quattro vedute della mappa rifatte a pennellate
    T = [None] + sorted(f'{SRC}/tele/{f}' for f in os.listdir(f'{SRC}/tele'))
    for i, t in enumerate(T[:5]): mobile(f'quadro{i}', 'fancy_picture_frame_01', (.72, .03, .54), px=256, celle={'fancy_picture_frame_01_canvas': 256}, prepara=lambda b, im, t=t: tela(t, im) if t and 'canvas' in b else im, lod=(420, 90))
    mobile('specchio', 'ornate_mirror_01', (.52, .035, .80), px=256, lod=(900, 160))
    mobile('orologio', 'wall_clock', (.34, .05, .34), px=256, togli=('glass',), lod=(500, 130))
    mobile('pianta', 'potted_plant_04', (.20, .21, .32), px=256, lod=(1100, 300))
    mobile('cassa', 'CashRegister_01', (.46, .46, .46), px=256, togli=('glass',), lod=(1300, 260))
    mobile('lume', 'modern_ceiling_lamp_01', (.36, .36, .80), px=256, togli=('globe',), pieno=('glass', (.93, .89, .80, .8)), lod=(600, 180))


if __name__ == '__main__':
    SRC, OUT = sys.argv[1:3]; os.makedirs(f'{OUT}/mod', exist_ok=True)
    tutte_auto(); costruiti(); mobili(); A.salva(f'{OUT}/cose'); json.dump(M, open(f'{OUT}/mod/lista.json', 'w'))
    print('modelli', len(M), 'triangoli', sum(m['t'] for m in M.values()))
