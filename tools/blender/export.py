"""Prepara i dati del mondo per il web: mappe di luce, sonde, geometria a blocchi, terreno, grafo.

uso: python export.py <dir> <uscita> [geo]   ->  <dir>/raw/*.bin + manifest.json (li impacchetta pack-world.mjs), immagini WebP in <uscita>
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image
from build import LAYERS

D, OUT = sys.argv[1:3]
GEO = sys.argv[3:] == ['geo']        # solo la geometria: le immagini di luce restano quelle che ci sono
os.makedirs(f'{D}/raw', exist_ok=True); os.makedirs(OUT, exist_ok=True)
W = np.load(f'{D}/world.npz'); L = np.load(f'{D}/lmuv.npz'); NAV = np.load(f'{D}/nav.npz'); T = np.load(f'{D}/trees.npz')
import hashlib
firma = hashlib.sha1(); [firma.update(np.ascontiguousarray(W[k]).tobytes()) for k in ('LUV', 'CH', 'CHARTS')]
assert 'firma' in L.files and str(L['firma']) == firma.hexdigest(), 'lmuv.npz non e\' di questo mondo: rifare le passate static di bakeworld.py'
LW, LH = 4096, 2048
HN, CELL = 241, 1.75
HALF = (HN - 1) * CELL / 2
IMAX = 1.6                    # tetto della luce indiretta, codificata come radice
DMAX = 3.7 / math.pi              # SUN_POW di bakeworld.py
PN, PL = 168, 5                 # sonde
SHADE = 1.35                  # luce del cielo alzata: chi gioca deve vedere anche in ombra


def save(a, name, q):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]
    Image.fromarray(a).save(f'{OUT}/{name}.webp', quality=q, method=6)
    print(name, a.shape, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'KB')


def fill(a, m, n):
    """Allarga i texel validi in quelli vuoti."""
    a = a * m[..., None]; m = m.astype(np.float32)
    for _ in range(n):
        s = np.zeros_like(a); w = np.zeros_like(m)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s += np.roll(a, (dy, dx), (0, 1)); w += np.roll(m, (dy, dx), (0, 1))
        e = (m == 0) & (w > 0)
        a[e] = s[e] / w[e][:, None]; m[e] = 1
    return a


def smooth(a, ids, n):
    """Media 3x3 che non esce dal riquadro."""
    ok = (ids > 0).astype(np.float32)
    for _ in range(n):
        s = a * 4; w = np.full(ids.shape, 4, np.float32)
        for dy, dx, k in ((0, 1, 2), (0, -1, 2), (1, 0, 2), (-1, 0, 2), (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)):
            same = (np.roll(ids, (dy, dx), (0, 1)) == ids) * ok * k
            s += np.roll(a, (dy, dx), (0, 1)) * same[..., None]; w += same
        a = np.where(ids[..., None] > 0, s / w[..., None], a)
    return a


def clean(l, ids, sig=.45):
    """Toglie le macchie del rumore: medie sempre piu' larghe, solo fra texel dello stesso riquadro e di luce simile. Gli angoli bui restano."""
    ok = ids > 0; g = np.log(l + .01)
    for st, sg in ((1, sig), (2, sig), (4, sig * .7)):
        s = g * 4; w = np.full(ids.shape, 4, np.float32)
        for dy, dx, k in ((0, 1, 2), (0, -1, 2), (1, 0, 2), (-1, 0, 2), (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)):
            q = np.roll(g, (dy * st, dx * st), (0, 1)); f = np.exp(-((q - g) / sg) ** 2) * (np.roll(ids, (dy * st, dx * st), (0, 1)) == ids) * k
            s += q * f; w += f
        g = np.where(ok, s / w, g)
    return np.exp(g) - .01


def load(t, k):
    a = np.load(f'{D}/bake_{t}_{k}.npy').astype(np.float32)
    if k == 'I2':                      # il cielo limpido e' molto blu: l'occhio in ombra lo corregge in parte
        l = a[..., :3] @ np.array((.3, .59, .11), np.float32); a[..., :3] = (l[..., None] + (a[..., :3] - l[..., None]) * .5) * SHADE
    return a[..., :3], a[..., 3] > 0


def contatto(t, sig=0):
    """Quanto un punto e' stretto da quel che ha a mezzo metro: scurisce angoli, soglie, piedi dei muri e degli oggetti."""
    a, _ = load(t, 'AO'); a = a[..., 0]
    if sig: a = gaussian_filter(a, sig)
    return (.12 + .88 * np.clip(a, 0, 1)) ** .75


def immagini():
    # --- mappa di luce delle strutture
    ids = np.zeros((LH, LW), np.int32)
    for i, (x, y, w, h) in enumerate(L['rects']): ids[y:y + h, x:x + w] = i + 1
    d, m = load('static', 'D')
    i1, _ = load('static', 'I1'); i2, _ = load('static', 'I2')
    ids = ids * m
    # i texel sepolti in un altro muro sono neri: non si vedono, ma sporcherebbero i vicini. Si riempiono dal resto del riquadro.
    ind = i1 + i2; lit = (ind @ np.array((.3, .59, .11), np.float32) > .012) | (d[..., 0] > .01); v = np.concatenate([ind, d[..., :1]], -1) * lit[..., None]; ok = lit & (ids > 0)
    for _ in range(24):
        s = np.zeros_like(v); w = np.zeros(ids.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(ok, (dy, dx), (0, 1)) & (np.roll(ids, (dy, dx), (0, 1)) == ids); s += np.roll(v, (dy, dx), (0, 1)) * k[..., None]; w += k
        e = ~ok & (ids > 0) & (w > 0)
        if not e.any(): break
        v[e] = s[e] / w[e][:, None]; ok |= e
    print('texel sepolti', round(float((~lit & (ids > 0)).sum() / (ids > 0).sum()), 3), 'rimasti', int((~ok & (ids > 0)).sum()))
    v[~ok] = (.11, .10, .085, 0)      # riquadri tutti sepolti: penombra, mai nero pieno
    ind = np.where(lit[..., None], ind, v[..., :3])
    ind = smooth(ind, ids, 3)
    # il rumore di colore si vede piu' di quello di luce: la tinta si media su un raggio piu' largo
    LUM = np.array((.3, .59, .11), np.float32)
    l = np.maximum(clean(ind @ LUM, ids), 1e-4)[..., None]; wide = smooth(ind, ids, 14); ind = wide / np.maximum(wide @ LUM, 1e-4)[..., None] * l
    ao = smooth(np.where(lit, contatto('static'), .55)[..., None], ids, 1)
    ind = ind * ao
    # il soffitto sopra una lampada non deve bruciarsi in una macchia bianca: oltre .5 la luce sale sempre piu' piano, fino a 1
    l = np.maximum(ind @ LUM, 1e-4)[..., None]; ind = ind * np.where(l > .5, .5 + .5 * (1 - np.exp(-(l - .5) / .5)), l) / l
    ind = fill(ind, m, 3); d = fill(d[..., :1], m, 3)
    save(np.sqrt(np.clip(ind / IMAX, 0, 1)), 'lm_i', 84)
    save((d / DMAX)[..., 0], 'lm_d', 82)
    print('indiretta: percentili', np.percentile(ind[m], [5, 50, 95, 99.5]).round(3))
    # --- terreno
    d, _ = load('terrain', 'D')
    i1, _ = load('terrain', 'I1'); i2, _ = load('terrain', 'I2')
    # il rimbalzo del sole e' cotto a meta' misura, il contatto al doppio
    i1 = np.asarray(zoom(gaussian_filter(i1, (.8, .8, 0)), (i2.shape[0] / i1.shape[0],) * 2 + (1,), order=1, grid_mode=True, mode='nearest'), np.float32)
    ao = contatto('terrain', .6); k = ao.shape[0] // i2.shape[0]; ao = ao.reshape(i2.shape[0], k, i2.shape[1], k).mean((1, 3))
    ind = gaussian_filter(i1 + i2, (1.6, 1.6, 0)) * ao[..., None]
    save(np.sqrt(np.clip(ind / IMAX, 0, 1)), 'tr_i', 86)
    save((d[..., 0] / DMAX), 'tr_d', 84)
    save(W['SPLAT'], 'tr_s', 88)
    # --- sonde: due immagini affiancate, luce da sopra e da sotto
    i1, _ = load('probes', 'I1'); i2, _ = load('probes', 'I2')

    f = (i1 + i2).reshape(-1, 3)[:PN * PN * PL * 6].reshape(PL, PN, PN, 6, 3)      # +x -x +y -y +z -z
    side = f[..., :4, :].mean(-2)
    up, dn = side * .5 + f[..., 4, :] * .5, side * .5 + f[..., 5, :] * .5
    pr = np.concatenate([np.concatenate([up[k], dn[k]], 1) for k in range(PL)], 0)
    save(np.sqrt(np.clip(pr / IMAX, 0, 1)), 'probes', 90)


if not GEO: immagini()
# --- geometria
man = dict(half=HALF, hn=HN, cell=CELL, imax=IMAX, probes=dict(n=PN, z=[1.5, 4.5, 7.5, 10.5, 14.5]), layers={k: v[0] for k, v in LAYERS.items()}, chunks=[], bufs={})
P, UV, LAY, TIN, CH, I = W['P'], W['UV'], W['LAY'], W['TIN'], W['CH'], W['IDX']
vis = (W['FLAG'] & 1) > 0
I = I[vis]
e1, e2 = P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]
n = np.cross(e1, e2); ln = np.linalg.norm(n, axis=1); good = ln > 1e-9
I, e1, e2, n = I[good], e1[good], e2[good], n[good] / ln[good][:, None]
q1, q2 = UV[I[:, 1]] - UV[I[:, 0]], UV[I[:, 2]] - UV[I[:, 0]]
det = q1[:, 0] * q2[:, 1] - q1[:, 1] * q2[:, 0]
tg = (e1 * q2[:, 1:2] - e2 * q1[:, 1:2]) * np.sign(det)[:, None]
tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12
VN, VT = np.zeros_like(P), np.zeros((len(P), 4), np.float32)
for k in range(3): VN[I[:, k]] = n; VT[I[:, k], :3] = tg; VT[I[:, k], 3] = np.sign(det)
area = W['CHARTS'][:, 0] * W['CHARTS'][:, 1]
det_ = area[CH[I[:, 0]]] < .45
C = 60.0
c = P[I].mean(1)
key = np.floor((c[:, 0] + HALF) / C).astype(int) * 100 + np.floor((c[:, 1] + HALF + 60) / C).astype(int)
yup = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)       # da z in alto a y in alto
nb = 0


def raw(name, a):
    a = np.ascontiguousarray(a)
    a.tofile(f'{D}/raw/{name}.bin')
    man['bufs'][name] = [int(a.shape[0]), int(a[0].nbytes) if a.ndim > 1 or a.dtype.names else int(a.itemsize)]


vt = np.dtype([('p', '<u2', 3), ('pad', '<u2'), ('n', 'i1', 4), ('t', 'i1', 4), ('uv', '<i2', 2), ('lm', '<u2', 2), ('c', 'u1', 4)])
YP, YN, YT = yup(P), yup(VN), yup(VT[:, :3])
tot = 0
for kk in np.unique(key):
    for dt in (0, 1):
        t = I[(key == kk) & (det_ == bool(dt))]
        if len(t) == 0: continue
        u, inv = np.unique(t, return_inverse=True)
        p = YP[u]
        lo, hi = p.min(0), p.max(0)
        s = float((hi - lo).max()) or 1
        v = np.zeros(len(u), vt)
        v['p'] = np.round((p - lo) / s * 65535)
        v['n'][:, :3] = np.round(YN[u] * 127)
        v['t'][:, :3] = np.round(YT[u] * 127); v['t'][:, 3] = VT[u, 3] * 127
        # la v delle texture va al contrario: gli strati sono salvati dall'alto; si riporta vicino a zero
        q = UV[u].copy(); q[:, 1] *= -1
        ch = CH[u]
        o = np.argsort(ch, kind='stable')
        first = np.r_[True, ch[o][1:] != ch[o][:-1]]
        base = np.minimum.reduceat(q[o], np.flatnonzero(first))
        q[o] -= np.floor(base)[np.cumsum(first) - 1]
        assert np.abs(q).max() < 64, q.max()
        v['uv'] = np.round(q * 512).clip(-32768, 32767)
        v['lm'] = np.round(np.stack([L['uv'][u, 0], 1 - L['uv'][u, 1]], 1).clip(0, 1) * 65535)
        v['c'][:, :3] = np.round((TIN[u] / 1.25).clip(0, 1) * 255); v['c'][:, 3] = LAY[u]
        raw(f'v{nb}', v.view(np.uint8).reshape(len(v), -1)); raw(f'i{nb}', inv.reshape(-1).astype(np.uint32))
        man['chunks'].append(dict(v=f'v{nb}', i=f'i{nb}', lo=[round(float(x), 5) for x in lo], s=round(s, 5), hi=[round(float(x), 3) for x in hi], d=dt))
        nb += 1; tot += len(u)
print('blocchi', nb, 'vertici', tot, 'tri', len(I))

# --- collisioni: posizioni in millimetri saldate, strato per triangolo
sol = (W['FLAG'] & 2) > 0
S = W['IDX'][sol]
mm = np.round(yup(P) * 1000).astype(np.int32)
u, inv = np.unique(mm[S].reshape(-1, 3), axis=0, return_inverse=True)
t = inv.reshape(-1, 3)
ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
raw('cp', u); raw('ci', t[ok].reshape(-1).astype(np.uint32)); raw('cl', (LAY[S[:, 0]][ok] + np.where(W['FLAG'][sol][ok] & 1, 0, 64)).astype(np.uint8))      # +64: ingombro invisibile, si vede un modello al suo posto
print('collisione', len(u), ok.sum())
# --- terreno: quote in centimetri, righe da nord a sud
raw('hm', np.round(W['HM'][::-1] * 100).astype('<i2').reshape(-1))
# --- piante
tr = W['TREES'].copy()
raw('tr', np.stack([tr[:, 0], tr[:, 2], -tr[:, 1], tr[:, 3], tr[:, 4], tr[:, 5]], 1).astype('<f4'))
man['plants'] = []
for ty in range(4):
    for l in (0, 1):
        k = f'{ty}{l}'
        p = yup(T['P' + k]); nn = yup(T['N' + k])
        v = np.concatenate([p, nn, T['UV' + k] * (1, 1), T['C' + k]], 1).astype('<f4')
        raw(f'pv{k}', v); raw(f'pi{k}', T['I' + k].reshape(-1).astype(np.uint32))
        man['plants'].append(k)
# --- navigazione e bottino
N = NAV['N']
raw('nn', np.stack([N[:, 0], N[:, 2], -N[:, 1], N[:, 3]], 1).astype('<f4')); raw('ns', NAV['START'])
TO = NAV['TO'].copy(); da = np.repeat(np.arange(len(N)), np.diff(NAV['START'].astype(np.int64)))
if os.path.exists(f'{D}/tratti.json'):      # tratti che il corpo vero non riesce a fare (cammina.mjs): puntano a se stessi
    j = json.load(open(f'{D}/tratti.json')); assert j['archi'] == len(TO), 'tratti.json non e\' di questo grafo: rifare cammina.mjs'
    k = np.isin(da * 65536 + TO, [a * 65536 + b for a, b in j['togli']]); TO[k] = da[k]; print('tratti tolti', int(k.sum()))
raw('nt', TO)
B = NAV['LOOT']
raw('lo', np.stack([B[:, 0], B[:, 2], -B[:, 1], B[:, 3]], 1).astype('<f4'))
# --- vetri rotti: tre vertici per triangolo, in centimetri
raw('gl', np.round(yup(W['VETRI']).reshape(-1, 3) * 100).astype('<i2').reshape(-1))
# --- mobili e auto: modelli una volta sola, copie con matrice, luce ai vertici dell'ingombro in sei direzioni, sole punto per punto
ML = json.load(open(f'{D}/mod/modelli.json')); N_, K, Mx, Ti = [str(n) for n in W['COSE_N']], W['COSE_K'], W['COSE_M'], W['COSE_T']
AOM = np.load(f'{D}/bake_cose_AO.npy').astype(np.float32); SOL = np.load(f'{D}/bake_cose_D.npy').astype(np.float32); CC = np.array([(1, 0, 0), (0, 0, 1), (0, -1, 0)], np.float32)     # z in alto -> y in alto
mt = np.dtype([('p', '<u2', 3), ('l', 'u1'), ('o', 'u1'), ('n', 'i1', 4), ('uv', '<u2', 2)]); man['cose'] = dict(mod=[], gr=[], strati=len([f for f in os.listdir(f'{D}/cose') if f.endswith('.png')])); o = 0; cnt = []
for k, n in enumerate(N_):
    r = lambda q, t: np.fromfile(f'{D}/mod/{n}.{q}.bin', t); v = r('p', np.float32).reshape(-1, 9); p = yup(v[:, :3]); lo, hi = p.min(0), p.max(0); s_ = float((hi - lo).max()); a = np.zeros(len(v), mt); a['p'] = np.round((p - lo) / s_ * 65535); a['l'] = v[:, 8]; a['o'] = np.round(np.clip(np.maximum(AOM[o:o + len(v)], .85 * (n == 'lume')), 0, 1) * 255); a['n'][:, :3] = np.round(yup(v[:, 3:6]) * 127); a['uv'] = np.round(np.clip(v[:, 6:8], 0, 1) * 65535); o += len(v); cnt.append(len(v))
    raw(f'mv{k}', a.view(np.uint8).reshape(len(a), -1)); raw(f'ma{k}', r('i0', np.uint32)); raw(f'mb{k}', r('i1', np.uint32)); man['cose']['mod'].append([n, [round(float(x), 5) for x in lo], [round(float(x), 5) for x in hi], round(s_, 5)])
cnt = np.array(cnt); at = np.r_[0, np.cumsum(cnt[K[:, 0]])]; od = np.argsort(K[:, 1], kind='stable'); K, Mx, Ti = K[od], Mx[od], Ti[od]
ct = np.dtype([('p', '<f4', 3), ('m', '<i2', 9), ('t', 'u1', 3), ('k', 'u1'), ('z', '<u2')]); a = np.zeros(len(K), ct); R3 = np.einsum('ij,njk,lk->nil', CC, Mx[:, :, :3], CC); assert np.abs(R3).max() < 4
a['p'] = Mx[:, :, 3] @ CC.T; a['m'] = np.round(R3.reshape(-1, 9) * 8191); a['t'] = np.round(np.clip(Ti / 2.5, 0, 1) * 255); a['k'] = K[:, 0]; raw('ci_', a.view(np.uint8).reshape(len(a), -1))
i1, i2 = (np.load(f'{D}/bake_cose_{k}.npy').astype(np.float32) for k in ('I1', 'I2')); l = i2 @ np.array((.3, .59, .11), np.float32); i2 = (l[..., None] + (i2 - l[..., None]) * .5) * SHADE; q = (i1 + i2)[od]
q = q.reshape(-1, 2, 2, 2, 6, 3)[:, :, ::-1].reshape(-1, 8, 6, 3)[:, :, [0, 1, 4, 5, 3, 2]]            # y del modello -> -z; direzioni +x -x +y(alto) -y +z -z
# il lampadario ha la lampadina dentro: il vetro si accende tutto, l'asta resta piu' scura
if 'lume' in N_: j = K[:, 0] == N_.index('lume'); q[j, :4] = (1.25, 1.02, .74); q[j, 4:] = (.42, .33, .23)
raw('cl_', np.round(np.sqrt(np.clip(q / IMAX, 0, 1)) * 255).astype(np.uint8).reshape(len(q), -1))
raw('cs_', np.concatenate([np.round(np.clip(SOL[at[i]:at[i + 1]] / DMAX, 0, 1) * 5) * 51 for i in od]).astype(np.uint8)); print('cose: luce', q.mean().round(3), 'percentili', np.percentile(q, [5, 50, 95]).round(3))
for g in np.unique(K[:, 1]): j = np.flatnonzero(K[:, 1] == g); man['cose']['gr'].append([int(j[0]), int(j[-1]) + 1, int(str(W['COSE_G'][g]).startswith('auto')) * (2 if N_[K[j[0], 0]] == 'coperta' else 1)])      # 1 auto verniciata, 2 auto sotto un telo
man['pads'] = {str(k): [round(float(x), 2) for x in (v[0], -v[1], v[2], v[3], v[4])] for k, v in zip(W['PADN'], W['PADS'])}
F = W['FOOT']
man['foot'] = [[round(float(x), 2) for x in (f[0], -f[1], f[2], f[3], f[4])] for f in F]
json.dump(man, open(f'{D}/raw/manifest.json', 'w'))
