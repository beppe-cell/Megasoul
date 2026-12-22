"""Corpo umano di base (MakeHuman / MPFB2, CC0) portato sullo scheletro del gioco.

La cartella dei dati di MPFB2 (src/mpfb/data) si passa come argomento; nel repo restano solo i risultati.
"""
import sys, os, gzip, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np


def load_obj(path):
    v, vt, faces, uvs, groups, g = [], [], [], [], {}, None
    for l in open(path):
        p = l.split()
        if not p: continue
        if p[0] == 'v': v.append([float(q) for q in p[1:4]])
        elif p[0] == 'vt': vt.append([float(q) for q in p[1:3]])
        elif p[0] == 'g': g = groups.setdefault(p[1], [])
        elif p[0] == 'f':
            t = [q.split('/') for q in p[1:]]
            g.append(len(faces))
            faces.append([int(q[0]) - 1 for q in t]); uvs.append([int(q[1]) - 1 for q in t] if len(t[0]) > 1 and t[0][1] else [0] * len(t))
    return np.array(v), np.array(vt), faces, uvs, groups


def target(root, name):
    out = []
    with gzip.open(f'{root}/targets/{name}.target.gz', 'rt') as f:
        for l in f:
            p = l.split()
            if len(p) == 4 and p[0][0] != '#': out.append((int(p[0]), float(p[1]), float(p[2]), float(p[3])))
    a = np.array(out).reshape(-1, 4)
    return a[:, 0].astype(int), a[:, 1:]


def human(root, muscle=0.7, races=(0.45, 0.25, 0.30), extra=(('macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions', 0.5),)):
    """Vertici in metri, assi del gioco: guarda verso +Y, destra = +X, alto = +Z."""
    v, vt, faces, uvs, groups = load_obj(f'{root}/3dobjs/base.obj')
    T = [(f'macrodetails/{r}-male-young', w) for r, w in zip(('caucasian', 'asian', 'african'), races)]
    T += [('macrodetails/universal-male-young-maxmuscle-averageweight', muscle), ('macrodetails/universal-male-young-averagemuscle-averageweight', 1 - muscle), *extra]
    for n, w in T:
        i, d = target(root, n)
        v[i] += d * w
    v = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1) / 10
    joints = {}
    for g, fi in groups.items():
        if g.startswith('joint-'):
            joints[g[6:]] = v[sorted({q for i in fi for q in faces[i]})].mean(0)
    return v, vt, faces, uvs, groups, joints


MHB = {'hips': ('pelvis',), 'spine': ('spine_01', 'spine_02'), 'chest': ('spine_03',), 'neck': ('neck_01',), 'head': ('head',)}
for _s, _l in (('R', 'r'), ('L', 'l')):
    MHB.update({'clav' + _s: ('clavicle_' + _l,), 'arm' + _s: ('upperarm_' + _l,), 'fore' + _s: ('lowerarm_' + _l,), 'thigh' + _s: ('thigh_' + _l,), 'shin' + _s: ('calf_' + _l,), 'foot' + _s: ('foot_' + _l,), 'toe' + _s: ('ball_' + _l,),
                'hand' + _s: ('hand_' + _l, *(f'{f}_0{i}_{_l}' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for i in (1, 2, 3)))})
SEG = {'arm': ('shoulder', 'elbow', 'fore'), 'fore': ('elbow', 'hand', 'hand'), 'thigh': ('upper-leg', 'knee', 'shin'), 'shin': ('knee', 'ankle', 'foot')}


def rig_weights(root, n):
    """Pesi del corpo sulle ossa del gioco; le parti d'appoggio li prendono dal punto del corpo piu' vicino."""
    d = json.load(open(f'{root}/rigs/standard/weights.game_engine.json'))['weights']
    B = list(MHB)
    W = np.zeros((n, len(B)))
    for j, b in enumerate(B):
        for m in MHB[b]:
            for i, w in d.get(m, []):
                if i < n: W[i, j] += w
    return B, W


def fitted(root):
    """Corpo e tuta aderente in posa di riposo dello scheletro del gioco. Ritorna dict."""
    from scipy.spatial import cKDTree
    from soldier import JOINTS
    v, vt, faces, uvs, groups, J = human(root)
    P = {b[0]: np.array(b[2], float) for b in JOINTS}
    vb = lambda g: np.array(sorted({q for i in groups[g] for q in faces[i]}))
    body = vb('body')
    z0, top = J['ground'][2], v[body, 2].max()
    k = 1.765 / (top - z0)
    v = (v - [0, 0, z0]) * k
    J = {a: (p - [0, 0, z0]) * k for a, p in J.items()}
    dy = -0.014
    B, W = rig_weights(root, len(v))
    has = W.sum(1) > 1e-4
    t = cKDTree(v[body][has[body]])
    miss = np.nonzero(~has)[0]
    W[miss] = W[body[has[body]][t.query(v[miss])[1]]]
    W /= W.sum(1, keepdims=True)
    out = np.zeros_like(v)
    for j, b in enumerate(B):
        side, base = b[-1], b[:-1]
        q = v + [0, dy, 0]
        if base in SEG:
            s = 'r-' if side == 'R' else 'l-'
            a0, a1 = J[s + SEG[base][0]], J[s + SEG[base][1]]
            b0, b1 = P[b], P[SEG[base][2] + side]
            q = seg(v, a0, a1, b0, b1)
        elif base in ('foot', 'toe'):
            s = 'r-' if side == 'R' else 'l-'
            a0, a1 = J[s + 'ankle'] * [1, 1, 1], J[s + 'foot-2'] * [1, 1, 1]
            an = np.arctan2(a1[0] - a0[0], a1[1] - a0[1]); bn = np.arctan2(P['toe' + side][0] - P['foot' + side][0], P['toe' + side][1] - P['foot' + side][1])
            r = an - bn; c, sn = np.cos(r), np.sin(r)
            d = v - a0
            q = np.stack([d[:, 0] * c - d[:, 1] * sn, d[:, 0] * sn + d[:, 1] * c, d[:, 2]], 1) + [P['foot' + side][0], P['foot' + side][1], a0[2]]
        elif base == 'hand':
            s = 'r-' if side == 'R' else 'l-'
            q = seg(v, J[s + 'elbow'], J[s + 'hand'], P['fore' + side], P['hand' + side])
        elif base == 'clav':
            s = 'r-' if side == 'R' else 'l-'
            q = v + [0, dy, 0] + (P['arm' + side] - J[s + 'shoulder'] - [0, dy, 0]) * 0.7
        out += q * W[:, j:j + 1]
    return dict(v=out, vt=vt, faces=faces, uvs=uvs, groups=groups, W=W, B=B)


def seg(v, a0, a1, b0, b1):
    """Segmento a su segmento b: rotazione minima, lunghezza adattata."""
    da, db = a1 - a0, b1 - b0
    la, lb = np.linalg.norm(da), np.linalg.norm(db)
    da, db = da / la, db / lb
    c = np.cross(da, db); w = da @ db
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    R = np.eye(3) + K + K @ K / (1 + w)
    d = v - a0
    t = d @ da
    d = d + np.outer(t * (lb / la - 1), da)
    return d @ R.T + b0


def tris(faces, idx):
    o = []
    for i in idx:
        f = faces[i]
        o += [(f[0], f[j], f[j + 1]) for j in range(1, len(f) - 1)]
    return np.array(o, np.int32)


def sub(v, f):
    u, inv = np.unique(f, return_inverse=True)
    return v[u], inv.reshape(f.shape), u


if __name__ == '__main__':
    r = fitted(sys.argv[1])
    out = sys.argv[2]
    d = {}
    for n, g in (('body', 'body'), ('tights', 'helper-tights'), ('eyeL', 'helper-l-eye'), ('eyeR', 'helper-r-eye'), ('lashL1', 'helper-l-eyelashes-1'), ('lashL2', 'helper-l-eyelashes-2'), ('lashR1', 'helper-r-eyelashes-1'), ('lashR2', 'helper-r-eyelashes-2')):
        idx = r['groups'][g]
        f = tris(r['faces'], idx); fu = tris(r['uvs'], idx)
        q = np.array([r['faces'][i] if len(r['faces'][i]) == 4 else r['faces'][i] + [-1] for i in idx])
        d[n + '_f'], d[n + '_uv'], d[n + '_q'] = f, fu, q
    np.savez(out, v=r['v'], vt=r['vt'], W=r['W'], B=np.array(r['B']), **d)
    print({k_: a.shape for k_, a in d.items()})
