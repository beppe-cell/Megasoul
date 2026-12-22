"""Tuta simulata: la stoffa parte larga e lunga sul corpo e si affloscia, le pieghe nascono da sole.

uso: python stoffa.py <corpo.npz> <uscita.npz> [fotogrammi]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from kit import reset, activate, link
from sdf import step, noise
from soldier import JOINTS, V, SH, EL, WR, HIP, KN, AN


KNEE = float(os.environ.get('KNEE', 0.24))  # cinghie delle ginocchiere: la stoffa si raccoglie sopra e sotto


def quads(name, v, q):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], [[i for i in f if i >= 0] for f in q.tolist()])
    me.update()
    return link(bpy.data.objects.new(name, me))


def co(ob, dg=None):
    me = ob.evaluated_get(dg).data if dg else ob.data
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(float)


def seg_t(p, a, b):
    d = b - a
    return (p - a) @ d / (d @ d)


def ease(v):
    """Agio della stoffa rispetto al corpo, in metri, zona per zona."""
    X = np.abs(v[:, 0]); z = v[:, 2]
    p = np.stack([X, v[:, 1], z], 1)
    ta, tf = seg_t(p, V(*SH), V(*EL)), seg_t(p, V(*EL), V(*WR))
    arm = step(X, 0.17, 0.23) * step(z, 0.98, 1.03)
    e = 0.007 + 0 * z
    e_arm = 0.012 + 0.008 * np.exp(-((ta - 0.55) / 0.35) ** 2)
    e_arm = np.where(ta > 1, 0.018 - 0.010 * np.clip(tf, 0, 1), e_arm)
    e = e * (1 - arm) + e_arm * arm
    leg = step(z, 0.95, 0.84) * (1 - arm)
    e_leg = 0.014 + 0.010 * step(z, 0.78, 0.60) + 0.008 * step(z, 0.42, 0.26) - 0.024 * step(z, 0.225, 0.165) - 0.012 * (np.exp(-((z - 0.560) / 0.020) ** 2) + np.exp(-((z - 0.452) / 0.020) ** 2))
    return e * (1 - leg) + e_leg * leg


def longer(v, W, B, lon, rad):
    """Forma a riposo della stoffa: maniche e gambe piu' lunghe e piu' larghe del vero."""
    P = {b[0]: np.array(b[2], float) for b in JOINTS}
    par = {b[0]: b[1] for b in JOINTS}
    N = {}
    ch = {'arm': 'fore', 'fore': 'hand', 'thigh': 'shin', 'shin': 'foot'}
    A = {}
    for b in par:
        q = par[b]
        N[b] = P[b] if q is None else N[q] + A[q] @ (P[b] - P[q])
        if b[:-1] in ch:
            d = P[ch[b[:-1]] + b[-1]] - P[b]; d /= np.linalg.norm(d)
            k = lon * {'arm': 0.75, 'fore': 1.0, 'thigh': 0.7, 'shin': 1.1}[b[:-1]]
            A[b] = rad * np.eye(3) + (1 + k - rad) * np.outer(d, d)
        elif b in ('hips', 'spine', 'chest'):
            A[b] = np.diag([1.03, 1.03, 1.06])
        else:
            A[b] = np.eye(3)
    o = np.zeros_like(v)
    for j, b in enumerate(B):
        o += ((v - P[b]) @ A[b].T + N[b]) * W[:, j:j + 1]
    return o


def shrink(ob, a, b, frames):
    """Forma di base a, chiave b che entra piano nei primi due terzi della simulazione."""
    ob.data.vertices.foreach_set('co', a.astype(np.float32).ravel())
    ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name='vero')
    k.data.foreach_set('co', b.astype(np.float32).ravel())
    k.value = 0
    k.keyframe_insert('value', frame=1)
    k.value = 1
    k.keyframe_insert('value', frame=int(frames * 0.66))


def main(src, out, frames=46):
    z = np.load(src)
    sc = reset()
    B = [str(b) for b in z['B']]
    v, W = z['v'].astype(float), z['W']
    body = quads('body', v, z['body_q'])
    q = z['tights_q']
    vz = v[q].mean(1)
    q = q[(vz[:, 2] > 0.150) & (vz[:, 2] < 1.60)]
    u, inv = np.unique(q, return_inverse=True)
    q = inv.reshape(q.shape)
    # suddivisione delle posizioni e dei pesi insieme
    ob = quads('panno', v[u], q)
    vg = [ob.vertex_groups.new(name=b) for b in B]
    for j, b in enumerate(B):
        for i in np.nonzero(W[u, j] > 1e-4)[0]:
            vg[j].add([int(i)], float(W[u[i], j]), 'REPLACE')
    m = ob.modifiers.new('s', 'SUBSURF'); m.levels = 2; m.boundary_smooth = 'PRESERVE_CORNERS'
    activate(ob)
    bpy.ops.object.modifier_apply(modifier='s')
    me = ob.data
    n = len(me.vertices)
    p = co(ob)
    WW = np.zeros((n, len(B)))
    for x in me.vertices:
        for g in x.groups:
            if g.group < len(B): WW[x.index, g.group] = g.weight
    WW /= np.maximum(WW.sum(1, keepdims=True), 1e-6)
    nr = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3).astype(float)
    x0, y0, z0 = p.T.astype(np.float32)
    jit = (noise(x0, y0, z0, 24, 3) - 0.5) * 0.004
    start = p + nr * (ease(p) + jit)[:, None]
    start[np.sign(start[:, 0]) != np.sign(p[:, 0]), 0] = 0
    me.vertices.foreach_set('co', start.astype(np.float32).ravel())
    # la stoffa nasce sul corpo allungato (maniche e gambe piu' lunghe) e il corpo si accorcia: il tessuto in piu' si raccoglie in pieghe
    lon, rad = float(os.environ.get('LON', 0.18)), float(os.environ.get('RAD', 1.0))
    r = longer(p, WW, B, lon, rad) + (start - p) * 1.1
    shrink(ob, r, start, frames)
    rb = longer(v, W, B, lon, 1.0)
    shrink(body, rb, v, frames)
    # punti fermi: vita, polsini, orlo sotto lo stivale, collo
    X = np.abs(p[:, 0]); zz = p[:, 2]
    arm = (X > 0.2) & (zz > 0.98)
    tf = seg_t(np.stack([X, p[:, 1], zz], 1), V(*EL), V(*WR))
    pin = np.maximum.reduce([np.exp(-((zz - 1.012) / 0.020) ** 2) * ~arm, step(tf, 0.90, 0.96) * arm, step(zz, 0.215, 0.190) * ~arm, step(zz, 1.485, 1.505) * ~arm,
                             0.55 * step(zz, 1.38, 1.46) * ~arm,
                             KNEE * (np.exp(-((zz - 0.560) / 0.014) ** 2) + np.exp(-((zz - 0.452) / 0.014) ** 2)) * ~arm, KNEE * 0.4 * np.exp(-(tf / 0.07) ** 2) * arm])
    gp = ob.vertex_groups.new(name='pin')
    for i in np.nonzero(pin > 0.01)[0]:
        gp.add([int(i)], float(min(1, pin[i])), 'REPLACE')
    c = body.modifiers.new('c', 'COLLISION')
    body.collision.thickness_outer = 0.003
    body.collision.cloth_friction = 12
    m = ob.modifiers.new('cloth', 'CLOTH')
    s = m.settings
    s.quality = 6
    s.mass = 0.18
    s.tension_stiffness = s.compression_stiffness = 22
    s.shear_stiffness = 9
    s.bending_model = 'ANGULAR'
    s.bending_stiffness = float(os.environ.get('BEND', 0.10))
    s.tension_damping = s.compression_damping = 8
    s.bending_damping = 0.6
    s.air_damping = 3
    s.vertex_group_mass = 'pin'
    s.pin_stiffness = 1.6
    m.collision_settings.use_collision = True
    m.collision_settings.distance_min = 0.003
    m.collision_settings.use_self_collision = True
    m.collision_settings.self_distance_min = 0.002
    m.collision_settings.collision_quality = 2
    sc.gravity = (0, 0, -9.81)
    sc.frame_start, sc.frame_end = 1, frames
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    import time
    t = time.time()
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f % 10 == 0:
            dg = bpy.context.evaluated_depsgraph_get()
            a = co(ob, dg)
            print(f, round(time.time() - t, 1), 's', 'spostamento medio mm', round(float(np.linalg.norm(a - start, axis=1).mean() * 1000), 2), 'max', round(float(np.linalg.norm(a - start, axis=1).max() * 1000), 1), flush=True)
    a = co(ob, bpy.context.evaluated_depsgraph_get())
    f = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', f)
    np.savez(out, v=a, q=f.reshape(-1, 4), W=WW, rest=p, base_q=q, base_v=v[u], base_W=W[u])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 46)
