"""Campi di distanza della tuta simulata e del corpo nudo: su questi si appoggiano giubbotto, cinture, elmetti.

uso: python campi.py <corpo.npz> <panno.npz> <uscita.npz>
"""
import sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates


def normals(v, f):
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def volume(v, n, lo, hi, h, k=10, soft=0.006):
    """Distanza con segno: media dei piani tangenti ai punti vicini (liscia dove la mesh e' fitta)."""
    m = np.ceil((np.array(hi) - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(m[i]) * h for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    t = cKDTree(v)
    d, i = t.query(g, k=k, workers=4)
    w = np.exp(-((d - d[:, :1]) / soft) ** 2)
    s = ((g[:, None] - v[i]) * n[i]).sum(-1)
    s = (s * w).sum(1) / w.sum(1)
    far = d[:, 0] > 0.03
    s[far] = np.sign(s[far]) * d[far, 0]
    return s.reshape(m).astype(np.float32)


class Field:
    def __init__(self, z, name):
        self.lo, self.h, self.vol = z[name + '_lo'], float(z[name + '_h']), z[name]

    def __call__(self, x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        c = np.stack([(x - self.lo[0]) / self.h, (y - self.lo[1]) / self.h, (z - self.lo[2]) / self.h]).reshape(3, -1)
        top = np.array(self.vol.shape)[:, None] - 1
        q = np.clip(c, 0, top)
        out = np.linalg.norm(c - q, axis=0) * self.h   # fuori dal volume la distanza continua a crescere
        return (map_coordinates(self.vol, q, order=1, mode='nearest') + out).reshape(x.shape).astype(np.float32)


def tri(q):
    q = np.asarray(q); a = q[:, :3]; b = q[q[:, 3] >= 0][:, [0, 2, 3]]
    return np.concatenate([a, b])


if __name__ == '__main__':
    c, p = np.load(sys.argv[1]), np.load(sys.argv[2])
    out = {}
    v = p['v'].astype(float); n = normals(v, tri(p['q']))
    lo = np.array([-0.62, -0.24, 0.16]); h = 0.006
    out['tela'], out['tela_lo'], out['tela_h'] = volume(v, n, lo, [0.62, 0.24, 1.56], h), lo, h
    from scipy.spatial import cKDTree as K
    f = tri(c['body_q']); v = c['v'].astype(float); n = normals(v, f)
    # punti in piu' al centro dei triangoli: la mesh del corpo e' piu' rada della stoffa
    P = np.concatenate([v[np.unique(f)], v[f].mean(1)]); M = n[f].mean(1); M /= np.linalg.norm(M, axis=1, keepdims=True)
    M = np.concatenate([n[np.unique(f)], M])
    q = P[:, 2] > 1.38
    lo = np.array([-0.14, -0.16, 1.42]); h = 0.0025
    out['testa'], out['testa_lo'], out['testa_h'] = volume(P[q], M[q], lo, [0.14, 0.16, 1.82], h, 8, 0.004), lo, h
    np.savez(sys.argv[3], **out)
    t = Field(out, 'tela'); y = np.linspace(-0.23, 0.23, 461)
    for z in np.arange(1.0, 1.49, 0.05):
        r = []
        for x in (0, 0.08, 0.13):
            d = t(np.float32(x), y, np.float32(z)); s = y[d < 0]
            r.append((round(s.min(), 3), round(s.max(), 3)) if len(s) else None)
        xs = np.linspace(0, 0.3, 301); d = t(xs, np.float32(0), np.float32(z)); print(round(z, 2), 'dietro/davanti a x=0,.08,.13', r, 'fianco', round(xs[d < 0].max(), 3))
