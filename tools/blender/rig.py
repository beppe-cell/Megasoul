"""Dai capi scolpiti al modello di gioco: low poly, UV, bake, pesi, livelli di dettaglio.

uso: python rig.py body <cartella_capi> <uscita>     soldato completo (3 LOD)
     python rig.py arms <cartella_capi> <uscita>     braccia in prima persona
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from sdf import *
from soldier import *
from kit import reset, activate, apply_mods, new_image, studio, shoot

BONES = JOINTS + FJ
BI = {b[0]: i for i, b in enumerate(BONES)}
BP = {b[0]: np.array(b[2], float) for b in BONES}
BUDGET = {'cloth': 3300, 'vest': 2000, 'belt': 460, 'holster': 330, 'pads': 380, 'boots': 900, 'gloves': 1500, 'head': 420, 'goggles': 360, 'lens': 70, 'helmet': 1250}
CAGE = {'gloves': 0.005, 'goggles': 0.005, 'lens': 0.004, 'helmet': 0.008}


def weights(name, v):
    x, y, z = v.T.astype(np.float32)
    X = np.abs(x)
    W = np.zeros((len(v), len(BONES)), np.float32)
    R = x >= 0

    def put(b, w):
        """b senza lato: va sulla destra o sulla sinistra secondo x."""
        W[R, BI[b + 'R']] += w[R]
        W[~R, BI[b + 'L']] += w[~R]

    def column(w):
        """Colonna: bacino, addome, torace, collo."""
        a = step(z, 1.02, 1.13)
        b = step(z, 1.14, 1.28)
        c = step(z, 1.452, 1.495) * step(X, 0.12, 0.08)
        W[:, BI['hips']] += w * (1 - a)
        W[:, BI['spine']] += w * a * (1 - b)
        W[:, BI['chest']] += w * b * (1 - c)
        W[:, BI['neck']] += w * c
    if name == 'cloth':
        t, L, _ = limb(X, y, z, SH, EL)
        t2, L2, _ = limb(X, y, z, EL, WR)
        d = V(*EL) - V(*SH); d /= np.linalg.norm(d)
        P = np.stack([X - SH[0], y - SH[1], z - SH[2]], 1)
        perp = np.linalg.norm(P - np.outer(P @ d, d), axis=1)
        arm = step(t, -0.045, 0.060) * np.maximum(step(perp, 0.118, 0.088), step(t, 0.12, 0.16) * (X > 0.21)) * (z > 0.95) * (X > 0.12)
        fo = step(t, L - 0.045, L + 0.045)
        ha = step(t2, L2 - 0.022, L2 + 0.012)
        put('arm', arm * (1 - fo)); put('fore', arm * fo * (1 - ha)); put('hand', arm * fo * ha)
        cl = step(X, 0.05, 0.14) * step(z, 1.33, 1.42) * 0.75 * (1 - arm)
        put('clav', cl)
        rest = 1 - arm - cl
        leg = step(z, 0.985, 0.860) * rest
        t, L, _ = limb(X, y, z, HIP, KN)
        sh = step(t, L - 0.060, L + 0.060)
        ft = step(z, 0.16, 0.11)
        side = step(x, -0.028, 0.028) * step(z, 0.80, 0.86) + (x > 0) * (1 - step(z, 0.80, 0.86))
        for s, q in (('R', side), ('L', 1 - side)):
            W[:, BI['thigh' + s]] += leg * q * (1 - sh)
            W[:, BI['shin' + s]] += leg * q * sh * (1 - ft)
            W[:, BI['foot' + s]] += leg * q * sh * ft
        column(rest - leg)
    elif name == 'vest':
        b = step(z, 1.06, 1.24)
        W[:, BI['spine']] = 1 - b
        W[:, BI['chest']] = b
    elif name == 'belt':
        W[:, BI['hips']] = 1
    elif name == 'holster':
        a = step(z, 0.98, 0.88)
        W[:, BI['thighR']], W[:, BI['hips']] = a, 1 - a
    elif name == 'pads':
        a = step(z, 0.62, 0.50)
        put('shin', a); put('thigh', 1 - a)
    elif name == 'boots':
        s = step(z, 0.095, 0.165)
        t = step(y, 0.080, 0.125) * (1 - s)
        put('shin', s); put('toe', t); put('foot', 1 - s - t)
    elif name in ('head', 'goggles', 'lens', 'helmet'):
        if name != 'head':
            W[:, BI['head']] = 1
        else:
            h = step(z, 1.505, 1.560)
            c = step(z, 1.470, 1.445)
            W[:, BI['head']], W[:, BI['chest']], W[:, BI['neck']] = h, c, 1 - h - c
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
        put('hand', rest * (1 - fw)); put('fore', rest * fw)
    W = np.maximum(W, 0)
    idx = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, idx, 1)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
    idx[w < 1e-4] = 0
    w[w < 1e-4] = 0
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
    activate([low, high])
    m = low.data.materials[0]
    m.node_tree.nodes['BAKE'].image = img
    m.node_tree.nodes.active = m.node_tree.nodes['BAKE']
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 2.6, margin=10, use_clear=clear)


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


def run(kind, src, out):
    sc = reset()
    mat, show = high_material()
    # l'occlusione si calcola a parte sul modello leggero
    ao = next(n for n in mat.node_tree.nodes if n.type == 'AMBIENT_OCCLUSION')
    for l in list(ao.outputs['AO'].links):
        s = l.to_socket
        mat.node_tree.links.remove(l)
        s.default_value = 1.0
    names = list(GARMENTS) if kind == 'body' else ['cloth', 'gloves']
    if kind == 'arms':
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_WAVE':
                n.inputs['Scale'].default_value = 420
    hi, lo = {}, {}
    vest_ = vest()
    lm = bpy.data.materials.new('low')
    lm.use_nodes = True
    t = lm.node_tree.nodes.new('ShaderNodeTexImage')
    t.name = 'BAKE'
    for n in names:
        z = np.load(f'{src}/{n}.npz')
        v, f = z['v'], z['f']
        col, prm = z['col'], z['prm'].copy()
        prm[:, 1] = prm[:, 3] / 3  # canale blu: classe di tinta (0 niente, 1/3 tuta, 2/3 giubbotto, 1 lente)
        if kind == 'arms':  # solo le braccia
            keep = np.abs(v[:, 0]) > (0.30 if n == 'cloth' else 0)
            f = f[keep[f].all(1)]
        hi[n] = np_mesh('hi_' + n, v, f, mat, {'Col': col, 'Prm': prm})
        g_ = f
        if n == 'cloth' and kind == 'body':  # toglie la stoffa nascosta sotto giubbotto, stivali e guanti
            dv = vest_.dist(*v.T)
            bad = dv < -0.010
            bad |= (v[:, 2] < 0.215) & (np.hypot(np.abs(v[:, 0]) - 0.12, v[:, 1] + 0.024) < 0.044)
            g_ = f[~bad[f].any(1)]
        used = np.unique(g_)
        remap = np.full(len(v), -1); remap[used] = np.arange(len(used))
        l = lo[n] = np_mesh(n, v[used], remap[g_], lm)
        decimate(l, {'cloth': 2600, 'gloves': 5200}[n] if kind == 'arms' else BUDGET[n])
        l.data.shade_smooth()
        print(n, len(f), '->', len(l.data.polygons), flush=True)
    lows = list(lo.values())
    activate(lows)
    for o in lows:
        o.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(78), island_margin=0.0)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    big = {'head': 1.15, 'helmet': 1.25, 'goggles': 1.3, 'lens': 0.8, 'boots': 0.9, 'gloves': 1.15} if kind == 'body' else {'cloth': 0.72}
    for n, o in lo.items():
        k = big.get(n, 1.0)
        a = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[0].data.foreach_get('uv', a)
        o.data.uv_layers[0].data.foreach_set('uv', a * k)
    activate(lows)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.002, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    S = 2048
    im = {k: new_image(k, S, k == 'color') for k in ('color', 'orm', 'normal')}
    for o in hi.values():
        o.hide_render = True
    for i, n in enumerate(names):
        hi[n].hide_render = False
        c = CAGE.get(n, 0.012)
        show('color'); bake_sel(hi[n], lo[n], im['color'], 'EMIT', 3, c, i == 0)
        show('orm'); bake_sel(hi[n], lo[n], im['orm'], 'EMIT', 2, c, i == 0)
        show('bsdf'); bake_sel(hi[n], lo[n], im['normal'], 'NORMAL', 4, c, i == 0)
        hi[n].hide_render = True
    # occlusione d'insieme sul modello leggero
    for o in hi.values():
        bpy.data.objects.remove(o)
    w = bpy.data.worlds.new('w'); sc.world = w
    w.light_settings.distance = 0.35
    aoi = new_image('ao', 1024, False)
    lm.node_tree.nodes['BAKE'].image = aoi
    lm.node_tree.nodes.active = lm.node_tree.nodes['BAKE']
    sc.cycles.samples = 40
    if 'lens' in lo: lo['lens'].hide_render = True
    for i, o in enumerate(lows):
        activate(o)
        if o.name == 'lens': continue
        bpy.ops.object.bake(type='AO', margin=8, use_clear=i == 0)
    A = px(aoi)[:, :, 0]
    A = np.repeat(np.repeat(A, 2, 0), 2, 1)
    if 'lens' in lo:  # la lente non e' stata cotta: niente occlusione
        cls = px(im['orm'])[:, :, 2]
        A = np.where(cls > 0.9, 1.0, A)
    os.makedirs(out, exist_ok=True)
    pre = 'soldier' if kind == 'body' else 'arms'
    o_ = px(im['orm']).copy()
    o_[:, :, 0] = A
    c_ = px(im['color']).copy()
    c_[:, :, :3] *= (0.62 + 0.38 * np.clip(A * 1.15, 0, 1))[..., None] ** 0.5
    save(c_, f'{out}/{pre}_color.png'); save(o_, f'{out}/{pre}_orm.png'); save(px(im['normal']), f'{out}/{pre}_normal.png')
    # livelli di dettaglio
    meshes = []
    levels = ((1.0, 'lod0'), (0.36, 'lod1'), (0.105, 'lod2')) if kind == 'body' else ((1.0, 'arms'),)
    for r, ln_ in levels:
        parts = []
        for n, o in lo.items():
            if r < 1:
                if r < 0.2 and n in ('goggles', 'pads', 'holster'):
                    k = r * 1.4
                else:
                    k = r
                decimate(o, max(12, int((BUDGET[n]) * k)))
            parts.append(arrays(o, n))
        m = merge(parts)
        m['name'] = ln_
        m['mat'] = pre
        meshes.append(m)
        print(ln_, 'vertici', len(m['pos']), 'tri', len(m['idx']), flush=True)
    write_glb(f'{out}/{pre}.glb', meshes, BONES)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3])
