"""Scultura con campi di distanza: ogni capo e' una lista di forme fuse con raccordo morbido.

Una forma e' (lo, hi, fn, stile): fn(x, y, z) -> distanza in metri, valutata solo nel suo riquadro.
"""
import numpy as np

F = np.float32


def V(*a):
    return np.array(a, dtype=F)


def ln(x, y, z):
    return np.sqrt(x * x + y * y + z * z)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_rng = np.random.default_rng(7)
_LAT = _rng.random((64, 64, 64)).astype(F)


def noise(x, y, z, f, seed=0):
    """Rumore di valore 0..1, continuo."""
    x, y, z = np.broadcast_arrays(x * f + seed * 7.13, y * f + seed * 3.71, z * f + seed * 5.37)
    xi, yi, zi = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    u, v, w = (x - xi).astype(F), (y - yi).astype(F), (z - zi).astype(F)
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    a, b = xi & 63, (xi + 1) & 63
    c, d = yi & 63, (yi + 1) & 63
    e, g = zi & 63, (zi + 1) & 63
    L = _LAT
    x00 = L[a, c, e] * (1 - u) + L[b, c, e] * u
    x10 = L[a, d, e] * (1 - u) + L[b, d, e] * u
    x01 = L[a, c, g] * (1 - u) + L[b, c, g] * u
    x11 = L[a, d, g] * (1 - u) + L[b, d, g] * u
    return (x00 * (1 - v) + x10 * v) * (1 - w) + (x01 * (1 - v) + x11 * v) * w


# --- forme: ognuna ritorna (lo, hi, fn)

def cone(a, b, r1, r2=None, flat=None):
    """Capsula a raggio variabile. flat=(asse, k) la schiaccia lungo un asse del mondo."""
    a, b = V(*a), V(*b)
    r2 = r1 if r2 is None else r2
    ba = b - a
    L2 = float(ba @ ba)
    R = max(r1, r2)

    def fn(x, y, z):
        px, py, pz = x - a[0], y - a[1], z - a[2]
        t = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / L2, 0, 1)
        qx, qy, qz = px - ba[0] * t, py - ba[1] * t, pz - ba[2] * t
        if flat:
            if flat[0] == 0: qx = qx / flat[1]
            elif flat[0] == 1: qy = qy / flat[1]
            else: qz = qz / flat[1]
            return (ln(qx, qy, qz) - (r1 + (r2 - r1) * t)) * (0.5 + flat[1] / 2 if flat[1] < 1 else 1)
        return ln(qx, qy, qz) - (r1 + (r2 - r1) * t)
    return np.minimum(a, b) - R, np.maximum(a, b) + R, fn


def ell(c, r):
    c, r = V(*c), V(*r)

    def fn(x, y, z):
        px, py, pz = (x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]
        k0 = ln(px, py, pz) + 1e-9
        k1 = ln(px / r[0], py / r[1], pz / r[2]) + 1e-9
        return k0 * (k0 - 1) / k1
    return c - r, c + r, fn


def rot(ax=0, ay=0, az=0):
    ax, ay, az = np.radians([ax, ay, az])
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


def box(c, h, r=0.006, R=None):
    """Scatola smussata; R = matrice locale->mondo."""
    c, h = V(*c), V(*h)
    r = min(r, float(h.min()) * 0.98)
    e = h if R is None else np.abs(R) @ h

    def fn(x, y, z):
        px, py, pz = x - c[0], y - c[1], z - c[2]
        if R is not None:
            px, py, pz = (R[0, 0] * px + R[1, 0] * py + R[2, 0] * pz, R[0, 1] * px + R[1, 1] * py + R[2, 1] * pz,
                          R[0, 2] * px + R[1, 2] * py + R[2, 2] * pz)
        qx, qy, qz = np.abs(px) - h[0] + r, np.abs(py) - h[1] + r, np.abs(pz) - h[2] + r
        return ln(np.maximum(qx, 0), np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
    return c - e, c + e, fn


def disc(c, r, h, axis=0, e=0.004):
    c = V(*c)
    hh = [r, r, r]
    hh[axis] = h

    def fn(x, y, z):
        p = [x - c[0], y - c[1], z - c[2]]
        a = np.abs(p.pop(axis)) - h + e
        q = np.sqrt(p[0] ** 2 + p[1] ** 2) - r + e
        return np.minimum(np.maximum(q, a), 0) + np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(a, 0) ** 2) - e
    return c - V(*hh), c + V(*hh), fn


def mir(p):
    lo, hi, fn = p
    m = max(abs(lo[0]), abs(hi[0]))
    return V(-m, lo[1], lo[2]), V(m, hi[1], hi[2]), lambda x, y, z: fn(np.abs(x), y, z)


def flip(p):
    lo, hi, fn = p
    return V(-hi[0], lo[1], lo[2]), V(-lo[0], hi[1], hi[2]), lambda x, y, z: fn(-x, y, z)


def custom(lo, hi, fn):
    return V(*lo), V(*hi), fn


class Style:
    def __init__(self, color, rough=0.8, metal=0.0, camo=0.0, weave=1.0, tint=0):
        self.color, self.rough, self.metal, self.camo, self.weave, self.tint = color, rough, metal, camo, weave, tint


class Garment:
    """Capo: parts = [(forma, stile, raccordo)], disp(x, y, z) = rilievo in metri."""

    def __init__(self, name, disp=None):
        self.name, self.parts, self.disp, self.cuts = name, [], disp, []

    def add(self, shape, style, k=0.0):
        self.parts.append((shape, style, k))
        return self

    def cut(self, shape, k=0.003):
        self.cuts.append((shape, k))
        return self

    def dist(self, x, y, z):
        """Distanza su punti sparsi (vettori)."""
        d = np.full(x.shape, 1.0, F)
        for (lo, hi, fn), _, k in self.parts:
            d = smin(d, fn(x, y, z), k)
        for (lo, hi, fn), k in self.cuts:
            d = smax(d, -fn(x, y, z), k)
        return d

    def mesh(self, h):
        from skimage.measure import marching_cubes
        m = 0.02
        lo = np.min([p[0][0] for p in self.parts], axis=0) - m
        hi = np.max([p[0][1] for p in self.parts], axis=0) + m
        n = np.ceil((hi - lo) / h).astype(int) + 1
        ax = [(lo[i] + np.arange(n[i]) * h).astype(F) for i in range(3)]
        vol = np.full(n, 0.05, F)

        def sub(shape, k):
            a = np.clip(np.floor((shape[0] - m - k - lo) / h).astype(int), 0, n)
            b = np.clip(np.ceil((shape[1] + m + k - lo) / h).astype(int) + 1, 0, n)
            s = tuple(slice(a[i], b[i]) for i in range(3))
            return s, ax[0][s[0]][:, None, None], ax[1][s[1]][None, :, None], ax[2][s[2]][None, None, :]
        for shape, _, k in self.parts:
            s, x, y, z = sub(shape, k)
            q = vol[s]; passo = max(1, int(4e6 // max(1, q.shape[1] * q.shape[2])))   # a fette: un corpo intero in una volta non sta in memoria
            for i in range(0, q.shape[0], passo):
                t = q[i:i + passo]; t[...] = smin(t, np.broadcast_to(shape[2](x[i:i + passo], y, z), t.shape), k)
        for shape, k in self.cuts:
            s, x, y, z = sub(shape, k)
            vol[s] = smax(vol[s], -shape[2](x, y, z), k)
        if self.disp:
            i = np.nonzero(np.abs(vol) < 0.022)
            vol[i] -= self.disp(ax[0][i[0]], ax[1][i[1]], ax[2][i[2]])
        v, f, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h), gradient_direction='descent')
        v = (v + lo).astype(F)
        # stile dal pezzo piu' vicino
        best = np.full(len(v), 1e9, F)
        idx = np.zeros(len(v), int)
        x, y, z = v.T
        for i, (shape, _, _) in enumerate(self.parts):
            q = np.all((v > shape[0] - m) & (v < shape[1] + m), axis=1)
            d = shape[2](x[q], y[q], z[q])
            better = d < best[q]
            j = np.nonzero(q)[0][better]
            best[j] = d[better]
            idx[j] = i
        st = [p[1] for p in self.parts]
        col = np.array([[*s.color, s.camo] for s in st], F)[idx]
        prm = np.array([[s.rough, s.metal, s.weave, s.tint] for s in st], F)[idx]
        return v, f, col, prm


def write_glb(path, meshes, bones=None, extras=None):
    """GLB minimale: meshes = [dict(name, pos, nrm, uv, idx, joints, weights, color)], bones = [(nome, padre, pos_mondo)].
    Le posizioni arrivano in assi Blender e vengono girate in assi glTF. Le ossa hanno rotazione nulla a riposo."""
    import json, struct
    g = lambda p: np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1).astype('<f4')
    buf = bytearray()
    views, accs = [], []

    def acc(a, ctype, typ, target=None, minmax=False, norm=False):
        while len(buf) % 4:
            buf.append(0)
        views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, **({'target': target} if target else {})})
        buf.extend(a.tobytes())
        d = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a), 'type': typ}
        if minmax:
            d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        if norm:
            d['normalized'] = True
        accs.append(d)
        return len(accs) - 1
    nodes, gm, skins = [], [], []
    roots = []
    if bones:
        names = [b[0] for b in bones]
        wp = g(np.array([b[2] for b in bones], F))
        for i, (n, par, _) in enumerate(bones):
            j = names.index(par) if par else -1
            t = wp[i] - (wp[j] if j >= 0 else 0)
            nodes.append({'name': n, 'translation': [float(v) for v in t]})
            if j >= 0:
                nodes[j].setdefault('children', []).append(i)
            else:
                roots.append(i)
        ibm = np.tile(np.eye(4, dtype='<f4'), (len(bones), 1, 1))
        ibm[:, 3, :3] = -wp
        skins.append({'joints': list(range(len(bones))), 'inverseBindMatrices': acc(ibm.reshape(-1, 16), 5126, 'MAT4')})
    mats = []
    for m in meshes:
        at = {'POSITION': acc(g(m['pos']), 5126, 'VEC3', 34962, True), 'NORMAL': acc(g(m['nrm']), 5126, 'VEC3', 34962)}
        if m.get('uv') is not None:
            uv = m['uv'].astype('<f4').copy()
            uv[:, 1] = 1 - uv[:, 1]
            at['TEXCOORD_0'] = acc(uv, 5126, 'VEC2', 34962)
        if m.get('uv2') is not None:
            uv = m['uv2'].astype('<f4').copy()
            uv[:, 1] = 1 - uv[:, 1]
            at['TEXCOORD_1'] = acc(uv, 5126, 'VEC2', 34962)
        if m.get('color') is not None:
            at['COLOR_0'] = acc(np.clip(m['color'] * 255 + 0.5, 0, 255).astype(np.uint8), 5121, 'VEC4', 34962, norm=True)
        if m.get('joints') is not None:
            at['JOINTS_0'] = acc(m['joints'].astype(np.uint8), 5121, 'VEC4', 34962)
            at['WEIGHTS_0'] = acc(m['weights'].astype('<f4'), 5126, 'VEC4', 34962)
        mn = m.get('mat', 'mat')
        if mn not in mats:
            mats.append(mn)
        ii = m['idx'].astype('<u4').ravel()
        prim = {'attributes': at, 'indices': acc(ii, 5125, 'SCALAR', 34963), 'material': mats.index(mn)}
        gm.append({'name': m['name'], 'primitives': [prim]})
        nd = {'name': m['name'], 'mesh': len(gm) - 1}
        if m.get('joints') is not None:
            nd['skin'] = 0
        nodes.append(nd)
        roots.append(len(nodes) - 1)
    while len(buf) % 4:
        buf.append(0)
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': roots}], 'nodes': nodes, 'meshes': gm,
         'materials': [{'name': n} for n in mats], 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    if skins:
        j['skins'] = skins
    if extras:
        j['scenes'][0]['extras'] = extras
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(buf)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        f.write(struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
