"""Mondo in Blender: anteprime e cottura della luce.

uso: python bakeworld.py <dir> view <uscita.png> <x y z  tx ty tz  fov> [larghezza altezza campioni]
     python bakeworld.py <dir> bake D|I1|I2|AO <static|terrain|probes|cose> <campioni>
"""
import sys, os, math, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from build import LAYERS

D = sys.argv[1]
MODE = sys.argv[2]
PRIMA = os.environ.get('PRIMA') if MODE == 'bake' else None      # cartella della cottura precedente: si ricuoce solo entro RAG metri dalla geometria cambiata
HN, CELL = 241, 1.75
HALF = (HN - 1) * CELL / 2
SUN_EL, SUN_AZ = math.radians(32), math.radians(222)      # verso da cui viene il sole, dal nord in senso orario: sud-ovest
SUN_DIR = np.array((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
SUN_COL, SUN_POW = (1.0, .81, .58), 3.7
NL = len(LAYERS)

W = np.load(f'{D}/world.npz')
T = np.load(f'{D}/trees.npz')


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.render.threads_mode = 'FIXED'
    s.render.threads = int(os.environ.get('THREADS', '4'))
    s.view_settings.view_transform = 'Standard'
    return s


def mesh(name, P, I, uvs=(), attrs=(), col=None):
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(P)); m.vertices.foreach_set('co', np.asarray(P, np.float32).ravel())
    m.loops.add(len(I) * 3); m.loops.foreach_set('vertex_index', np.asarray(I, np.int32).ravel())
    m.polygons.add(len(I)); m.polygons.foreach_set('loop_start', np.arange(len(I), dtype=np.int32) * 3)
    m.update(calc_edges=True)
    idx = np.asarray(I).ravel()
    for n, uv in uvs:
        m.uv_layers.new(name=n).data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    for n, a in attrs:
        at = m.attributes.new(n, 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', np.asarray(a, np.float32).ravel())
    o = bpy.data.objects.new(name, m)
    (col or bpy.context.scene.collection).objects.link(o)
    return o


def nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    return m, n


def static_mat(tex):
    m, n = nodes('static')
    out = n.nodes.new('ShaderNodeOutputMaterial'); bs = n.nodes.new('ShaderNodeBsdfDiffuse')
    n.links.new(bs.outputs[0], out.inputs[0])
    at = n.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tint'
    if not tex:
        n.links.new(at.outputs['Color'], bs.inputs[0]); return m
    uv = n.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'uv'
    sep = n.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(uv.outputs[0], sep.inputs[0])
    fr = n.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; n.links.new(sep.outputs[1], fr.inputs[0])
    ad = n.nodes.new('ShaderNodeMath'); ad.operation = 'SUBTRACT'; n.links.new(at.outputs['Alpha'], ad.inputs[0]); n.links.new(fr.outputs[0], ad.inputs[1])
    dv = n.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; n.links.new(ad.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = NL
    cb = n.nodes.new('ShaderNodeCombineXYZ'); n.links.new(sep.outputs[0], cb.inputs[0]); sb = n.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1; n.links.new(dv.outputs[0], sb.inputs[1]); n.links.new(sb.outputs[0], cb.inputs[1])
    im = n.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{D}/world_c.webp'); im.interpolation = 'Closest'
    n.links.new(cb.outputs[0], im.inputs[0])
    mx = n.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'
    n.links.new(im.outputs[0], mx.inputs[0]); n.links.new(at.outputs['Color'], mx.inputs[1]); n.links.new(mx.outputs[0], bs.inputs[0])
    return m


def leaf_mat():
    m, n = nodes('leaf')
    out = n.nodes.new('ShaderNodeOutputMaterial')
    uv = n.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'uv'
    at = n.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tint'
    im = n.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{D}/leaves.webp', check_existing=True); n.links.new(uv.outputs[0], im.inputs[0])
    mx = n.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'
    mix = n.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    n.links.new(at.outputs['Alpha'], mix.inputs['Factor'])
    mix.inputs[6].default_value = (1, 1, 1, 1)
    n.links.new(im.outputs[0], mix.inputs[7])
    n.links.new(mix.outputs[2], mx.inputs[0]); n.links.new(at.outputs['Color'], mx.inputs[1])
    df = n.nodes.new('ShaderNodeBsdfDiffuse'); n.links.new(mx.outputs[0], df.inputs[0])
    tr = n.nodes.new('ShaderNodeBsdfTranslucent'); n.links.new(mx.outputs[0], tr.inputs[0])
    a = n.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value = .3; n.links.new(df.outputs[0], a.inputs[1]); n.links.new(tr.outputs[0], a.inputs[2])
    tp = n.nodes.new('ShaderNodeBsdfTransparent')
    # opaco dove l'alfa supera la soglia, sempre opaco sul tronco
    gt = n.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .4; n.links.new(im.outputs[1], gt.inputs[0])
    inv = n.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; n.links.new(at.outputs['Alpha'], inv.inputs[1])
    mxa = n.nodes.new('ShaderNodeMath'); mxa.operation = 'MAXIMUM'; n.links.new(gt.outputs[0], mxa.inputs[0]); n.links.new(inv.outputs[0], mxa.inputs[1])
    b = n.nodes.new('ShaderNodeMixShader'); n.links.new(mxa.outputs[0], b.inputs[0]); n.links.new(tp.outputs[0], b.inputs[1]); n.links.new(a.outputs[0], b.inputs[2])
    n.links.new(b.outputs[0], out.inputs[0])
    return m


def means():
    """Colori medi degli strati, in spazio lineare."""
    m = np.load(f'{D}/means.npz')
    return {k: ((m[k].ravel()[:3] + .055) / 1.055) ** 2.4 for k in m.files}


def ground_colors(n=1024):
    """Colore medio del terreno: erba con sabbia sulla costa e roccia sui pendii, sotto le strade."""
    from scipy.ndimage import zoom
    M = means()
    sp = W['SPLAT']
    H = zoom(W['HM'], n / HN, order=1)
    gy, gx = np.gradient(H, 2 * HALF / n)
    slope = np.hypot(gx, gy)
    st = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)[..., None]
    k = lambda name: M[name].reshape(1, 1, 3)
    c = np.broadcast_to(k('grass'), (n, n, 3)).copy()
    c = c + (k('sand') - c) * (1 - st(H, 1.0, 2.4))
    c = c + (k('rock') - c) * st(slope, .55, .85)
    for i, name in enumerate(('dirt', 'asphalt', 'cobble')): c = c + (k(name) - c) * sp[..., i:i + 1]
    return c


def terrain():
    H = W['HM']
    g = np.linspace(-HALF, HALF, HN)
    X, Y = np.meshgrid(g, g)
    P = np.stack([X.ravel(), Y.ravel(), H.ravel()], 1)
    j, i = np.mgrid[0:HN - 1, 0:HN - 1]
    a = (j * HN + i).ravel()
    I = np.concatenate([np.stack([a, a + 1, a + HN], 1), np.stack([a + 1, a + HN + 1, a + HN], 1)])
    uv = np.stack([(X.ravel() + HALF) / (2 * HALF), (Y.ravel() + HALF) / (2 * HALF)], 1)
    x = None
    if PRIMA and sys.argv[4] == 'terrain': v = dividi(P, I); x = mesh('resto', P, I[~v], [('lm', uv)]); x.data.shade_smooth(); I = I[v]
    o = mesh('terrain', P, I, [('lm', uv)])
    o.data.shade_smooth()
    c = ground_colors()
    im = bpy.data.images.new('ground', c.shape[1], c.shape[0], float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.concatenate([c, np.ones_like(c[..., :1])], 2).astype(np.float32).ravel())
    m, n = nodes('terrain')
    out = n.nodes.new('ShaderNodeOutputMaterial'); bs = n.nodes.new('ShaderNodeBsdfDiffuse'); t = n.nodes.new('ShaderNodeTexImage'); t.image = im
    u = n.nodes.new('ShaderNodeUVMap'); u.uv_map = 'lm'
    n.links.new(u.outputs[0], t.inputs[0]); n.links.new(t.outputs[0], bs.inputs[0]); n.links.new(bs.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    if x: x.data.materials.append(m.copy())
    return o


def plants():
    mat = leaf_mat()
    base = []
    for t in range(4):
        o = mesh(f'tree{t}', T[f'P{t}0'], T[f'I{t}0'], [('uv', T[f'UV{t}0'])], [('tint', T[f'C{t}0'])])
        o.data.materials.append(mat)
        o.hide_render = True
        base.append(o)
    for x, y, z, s, r, t in W['TREES']:
        o = bpy.data.objects.new('p', base[int(t)].data)
        o.location = (x, y, z); o.scale = (s, s, s); o.rotation_euler = (0, 0, r)
        bpy.context.scene.collection.objects.link(o)


def dividi(P, I):
    """Facce vicine (in pianta) a quello che e' cambiato rispetto a PRIMA. Vale se i riquadri della mappa di luce sono gli stessi."""
    from scipy.spatial import cKDTree
    V = np.load(f'{PRIMA}/world.npz'); a, c = np.load(f'{PRIMA}/lmuv.npz')['rects'], np.load(f'{D}/lmuv.npz')['rects']; R = float(os.environ.get('RAG', 5))
    if a.shape != c.shape or (a != c).any(): sys.exit('riquadri diversi: serve la cottura completa')
    m = (np.abs(V['P'] - W['P']).max(1) > 1e-4) | (V['LAY'] != W['LAY']); v = cKDTree(W['P'][m][:, :2]).query(np.asarray(P)[I].mean(1)[:, :2], distance_upper_bound=R)[0] <= R
    print('facce', len(I), 'da cuocere', int(v.sum()), flush=True); return v


def static(tex, lm=None):
    vis = (W['FLAG'] & 1) > 0
    I = W['IDX'][vis]
    M = means()
    if tex: tint = np.concatenate([W['TIN'], W['LAY'][:, None].astype(np.float32) + 1], 1)
    else:
        mean = np.stack([M[k] for k in LAYERS])
        tint = np.concatenate([W['TIN'] * mean[W['LAY']], np.ones((len(W['P']), 1), np.float32)], 1)
    uvs = [('uv', W['UV'])] + ([('lm', lm)] if lm is not None else [])
    if PRIMA and sys.argv[4] == 'static': v = dividi(W['P'], I); mesh('resto', W['P'], I[~v], uvs, [('tint', tint)]).data.materials.append(static_mat(tex)); I = I[v]
    o = mesh('static', W['P'], I, uvs, [('tint', tint)])
    o.data.materials.append(static_mat(tex))
    return o


def tinte(C):
    """Colore di ogni vertice dei modelli, letto dall'atlante rimpicciolito."""
    from PIL import Image
    import glob
    A = [((np.asarray(Image.open(f).convert('RGB').resize((64, 64), Image.BOX), np.float32) / 255 + .055) / 1.055) ** 2.4 for f in sorted(glob.glob(f'{D}/cose/c*.png'))]; r = {}
    for n, (v, _, _) in C.V.items(): j = np.clip((v[:, 6:8] * 64).astype(int), 0, 63); r[n] = np.stack(A)[v[:, 8].astype(int), j[:, 1], j[:, 0]]
    return r


def cose(lv, sole=False, tutte=False):
    """Mobili e auto in una maglia sola. lv = livello di dettaglio; sole: normali tutte verso il sole, per cuocere la sola visibilita'."""
    import arredo as C
    C.carica(D); N, K, Mx, Ti, co = W['COSE_N'], W['COSE_K'], W['COSE_M'], W['COSE_T'], tinte(C); P, I, NN, T_, UV, m = [], [], [], [], [], 0
    for (n, _, o), M, t in zip(K, Mx, Ti):
        if not o and not tutte: continue
        v, i0, i1 = C.V[N[n]]; I.append((i1 if lv else i0).astype(np.int64) + m); P.append(v[:, :3] @ M[:, :3].T + M[:, 3]); q = v[:, 3:6] @ np.linalg.inv(M[:, :3]); NN.append(q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9)); m += len(v)
        T_.append(np.c_[np.clip(co[N[n]] * t, 0, .9), np.ones(len(v))]); UV.append(v[:, 6:9])
    P, I, NN, T_, UV = (np.concatenate(x) for x in (P, I, NN, T_, UV)); o = mesh('cose', P, I, [], [('tint', T_), ('uvl', np.c_[UV, np.ones(len(UV))])]); o.data.materials.append(static_mat(False))
    if sole: NN = np.broadcast_to(SUN_DIR, NN.shape)
    o.data.polygons.foreach_set('use_smooth', np.ones(len(I), bool)); o.data.normals_split_custom_set_from_vertices(NN.astype(np.float32)); return o


def ferme():
    """Ogni modello da solo su un piano, per l'ombra propria (una volta per tutte le copie)."""
    import arredo as C
    C.carica(D); P, I, NN, m = [], [], [], 0
    for k, (n, (v, i0, _)) in enumerate(C.V.items()): I.append(i0.astype(np.int64) + m); P.append(v[:, :3] + (k % 9 * 9, k // 9 * 9, 0)); NN.append(v[:, 3:6]); m += len(v)
    P, I, NN = (np.concatenate(x) for x in (P, I, NN)); o = mesh('ferme', P, I, [], []); o.data.polygons.foreach_set('use_smooth', np.ones(len(I), bool)); o.data.normals_split_custom_set_from_vertices(NN); m, n = nodes('ferme'); a = n.nodes.new('ShaderNodeOutputMaterial'); b = n.nodes.new('ShaderNodeBsdfDiffuse'); n.links.new(b.outputs[0], a.inputs[0]); o.data.materials.append(m)
    g = mesh('piano', [(-9, -9, -.004), (90, -9, -.004), (90, 90, -.004), (-9, 90, -.004)], [(0, 1, 2), (0, 2, 3)]); g.data.materials.append(m); w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.light_settings.distance = 1.2; return o


ASSI = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], np.float32)


def sonde_cose():
    """Per ogni copia 8 punti (angoli dell'ingombro, un po' in dentro) e 6 direzioni: triangolini di 2 mm che raccolgono la luce."""
    L = json.load(open(f'{D}/mod/modelli.json')); N, K, Mx = W['COSE_N'], W['COSE_K'], W['COSE_M']; lo, hi = (np.array([L[N[k]][q] for k in K[:, 0]], np.float32) for q in ('lo', 'hi'))
    u = np.array([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], np.float32) * .76 + .12; c = lo[:, None] + (hi - lo)[:, None] * u; c = np.einsum('nij,nkj->nki', Mx[:, :, :3], c) + Mx[:, None, :, 3]
    t = np.roll(ASSI, 1, 1); s = np.cross(ASSI, t); q = np.stack([t * .002, (-t + s * 1.7) * .001, (-t - s * 1.7) * .001], 1)            # verso antiorario attorno alla direzione
    P = (c[:, :, None, None] + q[None, None]).reshape(-1, 3); I = np.arange(len(P)).reshape(-1, 3); o = mesh('sonde_cose', P, I, [], []); m, n = nodes('sonde_cose'); a = n.nodes.new('ShaderNodeOutputMaterial'); b = n.nodes.new('ShaderNodeBsdfDiffuse'); n.links.new(b.outputs[0], a.inputs[0]); o.data.materials.append(m)
    for x in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'): setattr(o, x, False)
    return o


def cose_mat():
    """Per le anteprime: colore dall'atlante."""
    m, n = nodes('cose'); L = n.links.new; out = n.nodes.new('ShaderNodeOutputMaterial'); bs = n.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = .5; at = n.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'uvl'; sp = n.nodes.new('ShaderNodeSeparateXYZ'); L(at.outputs['Vector'], sp.inputs[0])
    from PIL import Image
    import glob
    fs = sorted(glob.glob(f'{D}/cose/c*.png')); k = len(fs); Image.fromarray(np.concatenate([np.asarray(Image.open(f).convert('RGB')) for f in fs])).save(f'{D}/_cose{os.getpid()}.png'); os.replace(f'{D}/_cose{os.getpid()}.png', f'{D}/_cose.png')      # due viste insieme non si rubano il file a meta'
    im = n.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{D}/_cose.png'); a = n.nodes.new('ShaderNodeMath'); a.operation = 'ADD'; L(sp.outputs[2], a.inputs[0]); L(sp.outputs[1], a.inputs[1]); d = n.nodes.new('ShaderNodeMath'); d.operation = 'DIVIDE'; L(a.outputs[0], d.inputs[0]); d.inputs[1].default_value = k
    v = n.nodes.new('ShaderNodeMath'); v.operation = 'SUBTRACT'; v.inputs[0].default_value = 1; L(d.outputs[0], v.inputs[1]); c = n.nodes.new('ShaderNodeCombineXYZ'); L(sp.outputs[0], c.inputs[0]); L(v.outputs[0], c.inputs[1]); L(c.outputs[0], im.inputs[0]); L(im.outputs[0], bs.inputs['Base Color']); L(bs.outputs[0], out.inputs[0]); return m


def light(sun=True, sky=True):
    s = bpy.context.scene
    if sun:
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = SUN_POW; l.color = SUN_COL; l.angle = math.radians(.8)
        o = bpy.data.objects.new('sun', l)
        from mathutils import Vector
        o.rotation_euler = Vector(-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()
        s.collection.objects.link(o)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    n = w.node_tree
    bg = n.nodes['Background']
    if not sky:
        bg.inputs[1].default_value = 0; return
    # lo stesso cielo disegnato in js/gfx.js (skyBase), senza nuvole
    im = bpy.data.images.new('sky', 512, 256, float_buffer=True, is_data=True)
    ph, th = np.meshgrid((.5 - (np.arange(512) + .5) / 512) * 2 * math.pi, ((np.arange(256) + .5) / 256 - .5) * math.pi)
    c = sky_base(np.stack([np.cos(ph) * np.cos(th), np.sin(ph) * np.cos(th), np.sin(th)], -1))
    im.pixels.foreach_set(np.concatenate([c, np.ones_like(c[..., :1])], 2).astype(np.float32).ravel())
    e = n.nodes.new('ShaderNodeTexEnvironment'); e.image = im
    n.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0


def sky_base(d):
    """Colore del cielo (z in alto): caldo verso il sole, azzurro dalla parte opposta."""
    st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))[..., None]
    v = lambda *a: np.array(a, np.float64)
    z = np.maximum(d[..., 2], 0)
    h = np.hypot(d[..., 0], d[..., 1]) + 1e-6
    k = (.5 + .5 * (d[..., 0] * SUN_DIR[0] + d[..., 1] * SUN_DIR[1]) / h / math.cos(SUN_EL)) ** 3
    hor = v(.60, .71, .86) + (v(1.08, .86, .62) - v(.60, .71, .86)) * k[..., None]
    c = hor + (v(.27, .49, .86) - hor) * (1 - np.exp(-z * 5.5))[..., None]
    c = c + (v(.11, .26, .62) - c) * st(z, .22, 1.0)
    s = np.maximum(d @ SUN_DIR, 0)
    c = c + v(1.0, .72, .42) * (s ** 8 * .22 + s ** 64 * .5)[..., None]
    return np.where((d[..., 2] < 0)[..., None], v(.31, .29, .25), c)


def lamps():
    for i, (x, y, z, p) in enumerate(W['LAMPS']):
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = float(p); l.color = (1.0, .78, .52); l.shadow_soft_size = .12
        o = bpy.data.objects.new('lamp', l); o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)


def view():
    s = scene()
    a = sys.argv[3:]
    out = a[0]; x, y, z, tx, ty, tz, fov = map(float, a[1:8])
    w, h, spp = (list(map(int, a[8:11])) + [960, 540, 24][len(a[8:11]):])[:3]
    static(True); terrain(); plants(); light(); lamps(); o = cose(0, tutte=True); o.data.materials[0] = cose_mat()
    sea = mesh('sea', [(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [(0, 1, 2), (0, 2, 3)])
    m, n = nodes('sea'); o = n.nodes.new('ShaderNodeOutputMaterial'); p = n.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.02, .12, .16, 1); p.inputs['Roughness'].default_value = .12
    n.links.new(p.outputs[0], o.inputs[0]); sea.data.materials.append(m)
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o
    from mathutils import Vector
    if z < 100:   # quota relativa al terreno
        i, j = int((x + HALF) / CELL), int((y + HALF) / CELL)
        if 0 <= i < HN and 0 <= j < HN: z += float(W['HM'][j, i])
        i, j = int((tx + HALF) / CELL), int((ty + HALF) / CELL)
        if 0 <= i < HN and 0 <= j < HN: tz += float(W['HM'][j, i])
    o.location = (x, y, z); o.rotation_euler = (Vector((tx, ty, tz)) - Vector((x, y, z))).to_track_quat('-Z', 'Y').to_euler()
    c.angle = math.radians(fov); c.clip_end = 3000; c.clip_start = .05
    s.render.resolution_x, s.render.resolution_y = w, h
    s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 4; s.cycles.transparent_max_bounces = 12
    s.view_settings.exposure = -.35
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)


LW, LH = 4096, 3072
PN, PL = 168, (1.5, 4.5, 7.5, 10.5, 14.5)     # sonde: griglia da 2.5 m, quote sopra il terreno


def impronta(W):
    """Riassunto di quello da cui dipendono le coordinate della mappa di luce."""
    import hashlib
    h = hashlib.sha1(); [h.update(np.ascontiguousarray(W[k]).tobytes()) for k in ('LUV', 'CH', 'CHARTS')]; return h.hexdigest()


def lm_uv():
    """Coordinate della mappa di luce (0..1), densita' massima che entra nell'atlante."""
    from build import pack
    C = W['CHARTS']
    d = 7.0
    while True:
        r = pack(C, LW, d, 2, LH)
        if r: break
        d -= .1
    pos, wh, rot, fill = r
    ci = np.maximum(W['CH'], 0)
    q = W['LUV'] * d * C[ci][:, 2:3] + .5
    q = np.where(rot[ci][:, None], q[:, ::-1], q) + pos[ci]
    q[W['CH'] < 0] = 0
    s = np.where(rot[:, None], wh[:, ::-1], wh)
    print('densita', round(d, 1), 'riempimento', round(fill, 3), flush=True)
    return (q / (LW, LH)).astype(np.float32), np.concatenate([pos, s], 1).astype(np.int32)


def probes():
    """Cubetti di 6 facce, un texel per faccia, in ogni punto della griglia."""
    g = -HALF + (np.arange(PN) + .5) * 2 * HALF / PN
    from scipy.ndimage import map_coordinates
    X, Y = np.meshgrid(g, g)
    H = map_coordinates(W['HM'], [(Y + HALF) / CELL, (X + HALF) / CELL], order=1)
    H = np.maximum(H, 0)
    c = np.stack([np.stack([X, Y, H + z], -1) for z in PL]).reshape(-1, 3)
    n = len(c)
    e = .012
    F = []
    for ax in range(3):
        for sg in (1, -1):
            u, v = np.eye(3)[(ax + 1) % 3], np.eye(3)[(ax + 2) % 3]
            if sg < 0: u, v = v, u
            o = np.eye(3)[ax] * sg
            F.append(np.stack([(o - u - v), (o + u - v), (o + u + v), (o - u + v)]) * e)
    P = (c[:, None, None] + np.array(F)[None]).reshape(-1, 3)
    m = n * 6
    w = 1024; h = int(math.ceil(m / w))
    k = np.arange(m)
    x, y = k % w, k // w
    uv = np.stack([np.stack([x + a, y + b], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1).reshape(-1, 2) / (w, h)
    b = np.arange(m)[:, None] * 4
    I = np.concatenate([b + (0, 1, 2), b + (0, 2, 3)])
    o = mesh('probes', P, I, [('lm', uv)])
    mt, nn = nodes('pr'); ou = nn.nodes.new('ShaderNodeOutputMaterial'); bs = nn.nodes.new('ShaderNodeBsdfDiffuse'); bs.inputs[0].default_value = (1, 1, 1, 1); nn.links.new(bs.outputs[0], ou.inputs[0])
    o.data.materials.append(mt)
    o.visible_diffuse = o.visible_shadow = o.visible_glossy = o.visible_transmission = False
    return o, w, h


def vertici(o, kind, spp, t0):
    """Cottura sui vertici di mobili e auto."""
    s = bpy.context.scene; a = o.data.attributes.new('luce', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = a; o.data.color_attributes.render_color_index = [x.name for x in o.data.color_attributes].index('luce')
    for x in bpy.context.view_layer.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True); c = s.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 5; c.diffuse_bounces = 4; c.transparent_max_bounces = 10; c.sample_clamp_indirect = 6; c.use_denoising = False
    if kind == 'AO': bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    else: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'D': {'DIRECT'}, 'I1': {'INDIRECT'}, 'I2': {'DIRECT', 'INDIRECT'}}[kind], target='VERTEX_COLORS')
    n = len(o.data.vertices); q = np.empty(n * 4, np.float32); o.data.attributes['luce'].data.foreach_get('color', q); q = q.reshape(-1, 4)[:, :3]
    if kind in ('I1', 'I2'): q = q.reshape(-1, 8, 6, 3, 3).mean(3)
    np.save(f'{D}/bake_cose_{kind}.npy', (q if kind in ('I1', 'I2') else q[:, 0]).astype(np.float16)); q = q.reshape(len(q), -1)
    print('cose', kind, 'spp', spp, 'vertici', n, 'media', q.mean().round(3), 'accesi', round(float((q[:, 0] > .02).mean()), 3), 'sec', round(time.time() - t0, 1), flush=True)


TN = dict(D=4096, I1=1024, I2=2048, AO=4096)      # lato della mappa del terreno per ogni passata
RAGGIO = .55                                        # metri: distanza massima dei contatti


def bake():
    """D = sole diretto, I1 = rimbalzi del sole, I2 = cielo e lampade, AO = contatti a corto raggio. Bersagli: static, terrain, probes."""
    kind, target, spp = sys.argv[3], sys.argv[4], int(sys.argv[5])
    t0 = time.time()
    s = scene()
    f = f'{D}/lmuv.npz'
    q = np.load(f) if os.path.exists(f) else {}; firma = impronta(W)      # il mondo rigenerato dopo vuole coordinate nuove
    if 'firma' in q and str(q['firma']) == firma: lm = q['uv']
    else:
        lm, rects = lm_uv(); np.savez(f, uv=lm, rects=rects, firma=firma)
    if kind == 'uv': return
    if target == 'cose' and kind == 'AO': return vertici(ferme(), kind, spp, t0)
    st = static(False, lm); tr = terrain(); plants(); ob = cose(1) if target != 'cose' else cose(0, True, True) if kind == 'D' else sonde_cose()
    light(sun=kind[0] == 'D' or kind == 'I1', sky=kind == 'I2')
    s.world.light_settings.distance = RAGGIO
    if kind == 'I2': lamps()
    if target == 'cose': return vertici(ob, kind, spp, t0)
    w, h, o = {'static': (LW, LH, st), 'terrain': (TN[kind], TN[kind], tr), 'probes': (0, 0, None)}[target]
    if target == 'probes': o, w, h = probes()
    im = bpy.data.images.new('bake', w, h, alpha=True, float_buffer=True, is_data=True)
    m = o.data.materials[0]
    n = m.node_tree
    t = n.nodes.new('ShaderNodeTexImage'); t.image = im
    if target == 'static':
        pass
    n.nodes.active = t; t.select = True
    o.data.uv_layers.active = o.data.uv_layers['lm']
    for x in bpy.context.view_layer.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    c = s.cycles
    c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 5; c.diffuse_bounces = 4; c.transparent_max_bounces = 10
    c.sample_clamp_indirect = 6; c.use_denoising = False; c.caustics_reflective = c.caustics_refractive = False
    pf = {'D': {'DIRECT'}, 'I1': {'INDIRECT'}, 'I2': {'DIRECT', 'INDIRECT'}, 'AO': set()}[kind]
    print('scena', round(time.time() - t0, 1), flush=True)
    if kind == 'AO': bpy.ops.object.bake(type='AO', margin=0, use_clear=True)
    else: bpy.ops.object.bake(type='DIFFUSE', pass_filter=pf, margin=0, use_clear=True)
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    if PRIMA and target != 'probes': v = np.load(f'{PRIMA}/bake_{target}_{kind}.npy'); g = a[..., 3] > 0; v[g] = a[g]; a = v
    np.save(f'{D}/bake_{target}_{kind}.npy', a.astype(np.float16))
    print(target, kind, 'spp', spp, 'coperti', round(float((a[..., 3] > 0).mean()), 3), 'media', a[a[..., 3] > 0][:, :3].mean(0).round(3), 'sec', round(time.time() - t0, 1), flush=True)


if __name__ == '__main__':
    if MODE == 'view': view()
    if MODE == 'bake': bake()
