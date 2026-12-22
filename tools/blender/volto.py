"""Viso scoperto: testa del corpo umano di base con pelle fotografica (CC0), occhi, sopracciglia, barba.

Servono corpo.npz e pelle.png (una pelle di MakeHuman) nella cartella dei capi.
"""
import os
import numpy as np


def _head(beard):
    import bpy
    import soldier as S
    from PIL import Image
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from kit import reset, link, activate
    from sdf import step, noise, V
    c = np.load(os.path.join(S.SRC, 'corpo.npz'))
    v0, vt = c['v'], c['vt']
    q, quv = c['body_q'], None
    # uv per angolo: i triangoli salvati seguono l'ordine dei quadrilateri
    fu = c['body_uv'].reshape(-1, 2, 3)
    quv = np.stack([fu[:, 0, 0], fu[:, 0, 1], fu[:, 0, 2], fu[:, 1, 2]], 1)
    m = v0[q].mean(1)
    keep = (m[:, 2] > 1.462) & ((m[:, 2] > 1.535) | (np.hypot(m[:, 0], m[:, 1] - 0.012) < 0.080))
    q, quv = q[keep], quv[keep]
    # via l'interno della bocca, del naso e delle orbite: facce che da fuori non si vedono
    u, inv = np.unique(q, return_inverse=True); qq = inv.reshape(q.shape); pv = v0[u]
    tr = BVHTree.FromPolygons([Vector(p) for p in pv], [tuple(int(i) for i in f) for f in qq])
    a = pv[qq]
    n = np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    rng = np.random.default_rng(3)
    D = rng.normal(size=(110, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    ok = np.zeros(len(qq), bool)
    for i, (p, k) in enumerate(zip(a.mean(1), n)):
        d = D * np.sign(D @ k)[:, None]
        free = 0
        for e in d:
            free += tr.ray_cast(Vector(p + k * 0.0006), Vector(e), 0.12)[0] is None
            if free >= 3: break
        ok[i] = free >= 3
    # un quadrilatero circondato da facce visibili e' visibile: niente buchi sotto l'orecchio o il mento
    edges = {}
    for i, f in enumerate(qq):
        for a_, b_ in zip(f, np.roll(f, -1)): edges.setdefault((min(a_, b_), max(a_, b_)), []).append(i)
    for _ in range(3):
        near = np.zeros(len(qq), int)
        for l in edges.values():
            if len(l) == 2:
                near[l[0]] += ok[l[1]]; near[l[1]] += ok[l[0]]
        ok |= near >= 3
    qq, quv = qq[ok], quv[ok]
    reset()
    me = bpy.data.meshes.new('viso'); me.from_pydata(pv.tolist(), [], qq.tolist()); me.update()
    l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', vt[quv].astype(np.float32).ravel())
    ob = link(bpy.data.objects.new('viso', me))
    s = ob.modifiers.new('s', 'SUBSURF'); s.levels = 3 if not beard else 3
    activate(ob); bpy.ops.object.modifier_apply(modifier='s')
    me = ob.data
    N = len(me.vertices)
    v = np.empty(N * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    nr = np.empty(N * 3, np.float32); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    im = np.asarray(Image.open(os.path.join(S.SRC, 'pelle.png')).convert('RGB')).astype(np.float32) / 255
    im = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
    h, w = im.shape[:2]
    vuv = np.zeros((N, 2), np.float32); vuv[li] = uv
    col = im[np.clip(((1 - vuv[:, 1]) * h).astype(int), 0, h - 1), np.clip((vuv[:, 0] * w).astype(int), 0, w - 1)]
    x, y, z = v.T
    X = np.abs(x)
    rough = np.full(N, 0.50, np.float32)
    # punti misurati sul viso: taglio della bocca 1.583, labbra 1.572-1.592, angoli a x 0.024, base del naso 1.604
    lip = np.sqrt((X / 0.0250) ** 2 + ((z - 1.5825) / 0.0108) ** 2)   # 1 = bordo delle labbra
    lips = step(lip, 1.05, 0.80) * (y > 0.12)
    # sopracciglia: arco sopra l'occhio, a ciuffi
    zb = 1.6755 + 0.0055 * np.sin(np.clip((X - 0.010) / 0.046, 0, 1) * np.pi * 0.72) - 0.10 * np.maximum(X - 0.040, 0)
    hair = noise(x * 1.0, y * 1.0, z * 0.25, 900, 4)
    br = np.exp(-((z - zb) / (0.0046 - 0.0020 * step(X, 0.030, 0.056))) ** 2) * step(X, 0.007, 0.014) * step(X, 0.060, 0.050) * (y > 0.07)
    br = np.clip(br * (0.85 + 0.70 * hair), 0, 1)
    dark = np.array([0.022, 0.014, 0.010], np.float32)
    col = col * (1 - 0.86 * br[:, None]) + dark * 0.86 * br[:, None]
    d = 0.0009 * br
    # capelli rasati: attaccatura che scende alle tempie, gira sopra l'orecchio e arriva alla nuca
    line = np.interp(y, [-0.075, -0.045, -0.018, -0.008, 0.034, 0.040, 0.050, 0.056, 0.075, 0.100, 0.125], [1.585, 1.592, 1.618, 1.674, 1.676, 1.644, 1.644, 1.684, 1.700, 1.714, 1.716])
    line = line + 0.006 * (hair - 0.5)
    hr = step(z, line - 0.003, line + 0.010) * (0.72 + 0.28 * hair)
    col = col * (1 - 0.82 * hr[:, None]) + dark * 0.9 * 0.82 * hr[:, None]
    rough = rough + 0.32 * hr
    # barba: guancia che scende dalla basetta all'angolo della bocca, baffi sotto il naso, mento, sottomento
    wob = 0.004 * (noise(x, y, z, 70, 21) - 0.5) + 0.004 * (hair - 0.5)
    top = np.interp(y, [0.028, 0.040, 0.052, 0.070, 0.088, 0.104, 0.118, 0.130, 0.150], [1.650, 1.650, 1.628, 1.609, 1.598, 1.5925, 1.594, 1.598, 1.6035]) + wob
    bot = np.interp(y, [0.028, 0.050, 0.080, 0.110, 0.140], [1.574, 1.556, 1.536, 1.528, 1.528]) + wob
    b = step(z, top + 0.0015, top - 0.0070) * step(z, bot - 0.002, bot + 0.010) * step(y, 0.037, 0.047)
    b *= step(lip, 0.98, 1.22) * np.where((z < 1.5745) & (z > 1.560), 1 - 0.55 * np.exp(-((X - 0.0150) / 0.0060) ** 2), 1)  # vuoti ai lati della mosca
    b *= 1 - 0.75 * np.exp(-(X / 0.0035) ** 2) * (z > 1.590) * (y > 0.12)                                     # solco sotto il naso
    if beard:
        k = np.clip(b * (0.62 + 0.75 * hair), 0, 1) ** 0.8
        col = col * (1 - 0.93 * k[:, None]) + dark * 1.25 * 0.93 * k[:, None]
        chin = step(y, 0.095, 0.130) * step(z, 1.580, 1.556)
        strand = noise(x * 1.0, y * 1.0, z * 0.22, 420, 9)
        d += b ** 1.5 * (0.0022 + 0.0034 * chin + 0.0016 * (strand - 0.5) + 0.0009 * (hair - 0.5))
        rough += 0.33 * k
    else:
        k = b * (0.20 + 0.26 * hair)
        col = col * (1 - k[:, None]) + dark * 2.0 * k[:, None]
    col = col * (1 - np.array([0.30, 0.18, 0.16], np.float32) * lips[:, None])
    v = v + nr * d[:, None].astype(np.float32)
    f = li.reshape(-1, 4)
    f = np.concatenate([f[:, :3], f[:, [0, 2, 3]]]).astype(np.int32)
    C = np.concatenate([col, np.zeros((N, 1), np.float32)], 1).astype(np.float32)
    P = np.stack([rough, np.zeros(N), np.zeros(N), np.full(N, 4.0)], 1).astype(np.float32)
    P[:, 3] = np.where(np.maximum(hr, np.maximum(br, b if beard else 0)) > 0.45, 0, 4.0)
    # occhi: iride, pupilla, bianco
    parts = [(v, f, C, P)]
    for e in ('eyeL', 'eyeR'):
        fe = c[e + '_f']; ue, ie = np.unique(fe, return_inverse=True); ve = v0[ue]; ie = ie.reshape(fe.shape)
        me = bpy.data.meshes.new(e); me.from_pydata(ve.tolist(), [], ie.tolist()); me.update(); o = link(bpy.data.objects.new(e, me))
        s = o.modifiers.new('s', 'SUBSURF'); s.levels = 3; activate(o); bpy.ops.object.modifier_apply(modifier='s'); me = o.data
        ve = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', ve); ve = ve.reshape(-1, 3)
        le = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', le); le = le.reshape(-1, 4)
        cen = (ve.min(0) + ve.max(0)) / 2
        dr = ve - cen; dr /= np.linalg.norm(dr, axis=1, keepdims=True)
        ang = np.degrees(np.arccos(np.clip(dr[:, 1], -1, 1)))
        w_ = lambda a, b: step(ang, a, b)[:, None]
        ce = np.array([0.50, 0.45, 0.42]) * (1 - w_(24, 60) * 0.35)
        ce = ce * w_(22.5, 25) + np.array([0.085, 0.050, 0.026]) * (0.75 + 0.5 * noise(ve[:, 0], ve[:, 1] * 0, ve[:, 2], 900, 2))[:, None] * (1 - w_(22.5, 25))
        ce = ce * w_(9, 11) + 0.004 * (1 - w_(9, 11))
        parts.append((ve, np.concatenate([le[:, :3], le[:, [0, 2, 3]]]).astype(np.int32), np.concatenate([ce, np.zeros((len(ve), 1))], 1).astype(np.float32),
                      np.tile(np.array([0.12, 0, 0, 0], np.float32), (len(ve), 1))))
    off, F_ = 0, []
    for p in parts:
        F_.append(p[1] + off); off += len(p[0])
    return np.concatenate([p[0] for p in parts]), np.concatenate(F_), np.concatenate([p[2] for p in parts]), np.concatenate([p[3] for p in parts])


def viso():
    return _head(False)


def barba():
    return _head(True)
