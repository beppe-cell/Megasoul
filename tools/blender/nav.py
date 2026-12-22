"""Grafo di navigazione per i bot e controllo dei punti bottino.

uso: python nav.py <dir>   ->  nav.npz (N nodi x y z tipo, A archi in formato compresso, LOOT)
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy  # porta con se' mathutils
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

D = sys.argv[1]
W = np.load(f'{D}/world.npz')
HM = W['HM']
HN, CELL = 241, 1.75
HALF = (HN - 1) * CELL / 2
STEP = 4.0
t0 = time.time()

sol = (W['FLAG'] & 2) > 0
I = W['IDX'][sol]
u, inv = np.unique(I, return_inverse=True)
P = W['P'][u]
I = inv.reshape(-1, 3)
g = np.linspace(-HALF, HALF, HN)
X, Y = np.meshgrid(g, g)
TP = np.stack([X.ravel(), Y.ravel(), HM.ravel()], 1)
j, i = np.mgrid[0:HN - 1, 0:HN - 1]
a = (j * HN + i).ravel()
TI = np.concatenate([np.stack([a, a + 1, a + HN], 1), np.stack([a + 1, a + HN + 1, a + HN], 1)])
B = BVHTree.FromPolygons([Vector(p) for p in P.tolist()], I.tolist())
A = BVHTree.FromPolygons([Vector(p) for p in np.concatenate([P, TP]).tolist()], np.concatenate([I, TI + len(P)]).tolist())
print('bvh', round(time.time() - t0, 1))
UP, DN = Vector((0, 0, 1)), Vector((0, 0, -1))


def ground(x, y):
    U, V = np.clip((x + HALF) / CELL, 0, HN - 1.001), np.clip((y + HALF) / CELL, 0, HN - 1.001)
    i, j = int(U), int(V)
    a, b = U - i, V - j
    if a + b < 1: return HM[j, i] + (HM[j, i + 1] - HM[j, i]) * a + (HM[j + 1, i] - HM[j, i]) * b
    return HM[j + 1, i + 1] + (HM[j + 1, i] - HM[j + 1, i + 1]) * (1 - a) + (HM[j, i + 1] - HM[j + 1, i + 1]) * (1 - b)


def floor_z(x, y, z, up=.6, dn=1.0):
    h = A.ray_cast(Vector((x, y, z + up)), DN, up + dn)
    return h[0].z if h[0] else None


def free(x, y, z, r=.30):
    """Una persona ci sta in piedi?"""
    if B.ray_cast(Vector((x, y, z + .03)), UP, 1.75)[0]: return False
    for h in (.65, 1.35):
        n = B.find_nearest(Vector((x, y, z + h)), r)
        if n[0] is not None: return False
    return True


N = []
for x, y, z, k in W['NODES'].tolist():
    f = floor_z(x, y, z)
    if k == 2: N.append((x, y, z if f is None else f, k)); continue
    if f is None or not free(x, y, f, .27):
        # prova a spostarlo di poco
        for dx, dy in ((.35, 0), (-.35, 0), (0, .35), (0, -.35), (.5, .5), (-.5, .5), (.5, -.5), (-.5, -.5)):
            q = floor_z(x + dx, y + dy, z)
            if q is not None and free(x + dx, y + dy, q, .27): N.append((x + dx, y + dy, q, k)); break
        else: N.append((x, y, z, -1))
    else: N.append((x, y, f, k))
ni = len(N)
bad = sum(1 for n in N if n[3] < 0)
out = {}
m = int(2 * (HALF - 6) / STEP)
for j in range(m + 1):
    for i in range(m + 1):
        x, y = -HALF + 6 + i * STEP, -HALF + 6 + j * STEP
        for dx, dy in ((0, 0), (1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1)):
            z = ground(x + dx, y + dy)
            if z < .25: continue
            if free(x + dx, y + dy, z, .36):
                out[i, j] = len(N); N.append((x + dx, y + dy, z, 3)); break
N = np.array(N)
print('nodi interni', ni, 'inutilizzabili', bad, 'esterni', len(N) - ni, round(time.time() - t0, 1))


def link(a, b, wide=.24):
    """Il tratto e' percorribile a piedi?"""
    a, b = N[a], N[b]
    d = b[:3] - a[:3]
    L = np.hypot(d[0], d[1])
    if L < .05: return abs(d[2]) < .4
    if abs(d[2]) > L * .95 + .25: return False
    sx, sy = -d[1] / L * wide, d[0] / L * wide
    v = Vector(d / np.linalg.norm(d))
    R = float(np.linalg.norm(d))
    for s in (-1, 1):
        for h in (.45, 1.0, 1.6):
            if B.ray_cast(Vector((a[0] + sx * s, a[1] + sy * s, a[2] + h)), v, R)[0]: return False
    n = max(1, int(L / .8))
    pz = a[2]
    for k in range(1, n + 1):
        t = k / n
        f = floor_z(a[0] + d[0] * t, a[1] + d[1] * t, a[2] + d[2] * t, .55, .9)
        if f is None or abs(f - pz) > .62: return False
        pz = f
    return True


E = []
ok = N[:, 3] >= 0
for (i, j), n in out.items():
    for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
        q = out.get((i + di, j + dj))
        if q is not None and link(n, q, .30): E.append((n, q))
no = len(E)
T3 = cKDTree(N[:, :3] * (1, 1, 1.6))
for n in range(ni):
    if not ok[n]: continue
    r = 3.4 if N[n, 3] != 1 else 4.6
    for q in T3.query_ball_point(N[n, :3] * (1, 1, 1.6), r):
        if q == n or not ok[q] or (q < ni and q < n): continue
        if q >= ni and N[n, 3] == 0 and False: continue
        if link(n, q): E.append((n, q))
for a_, b_ in W['LINKS'].tolist(): E.append((a_, b_))
E = np.array(E)
cc, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(N), len(N))), directed=False)
main = np.bincount(lab).argmax()
keep = lab == main
lost = (~keep[:ni]) & ok[:ni]
print('archi', len(E), 'esterni', no, 'staccati interni', int(lost.sum()), 'staccati esterni', int((~keep[ni:]).sum()), round(time.time() - t0, 1))
for q in N[:ni][lost][:40]: print('   isolato', q.round(1))
new = np.cumsum(keep) - 1
E = E[keep[E[:, 0]] & keep[E[:, 1]]]
E = new[E]; N = N[keep]
E = np.concatenate([E, E[:, ::-1]])
E = np.unique(E, axis=0)
start = np.searchsorted(E[:, 0], np.arange(len(N) + 1))

# bottino: appoggiato alla superficie, raggiungibile da un nodo vicino
T2 = cKDTree(N[:, :3])
L = []
drop = 0
for x, y, z, r in W['LOOT'].tolist():
    f = floor_z(x, y, z, .35, .8)
    if f is None or B.ray_cast(Vector((x, y, f + .03)), UP, .35)[0]: drop += 1; continue
    good = False
    for q in T2.query_ball_point((x, y, f), 2.6):
        p = Vector(N[q, :3]) + Vector((0, 0, 1.3)); e = Vector((x, y, f + .12))
        h = B.ray_cast(p, (e - p).normalized(), (e - p).length - .05)
        if not h[0]: good = True; break
    if good: L.append((x, y, f, r))
    else: drop += 1
print('nodi', len(N), 'archi', len(E), 'bottino', len(L), 'scartati', drop, round(time.time() - t0, 1))
np.savez(f'{D}/nav.npz', N=N.astype(np.float32), START=start.astype(np.uint32), TO=E[:, 1].astype(np.uint16), LOOT=np.array(L, np.float32))
