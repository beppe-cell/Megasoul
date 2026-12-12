"""Rig, texture and animate the Meshy player model (Blender as a Python module: /opt/bpyenv/bin/python).

    /opt/bpyenv/bin/python tools/meshy3d.py prep IN.glb OUT.glb [--tris 60000]   # normalise + turn the head, for measuring
    /opt/bpyenv/bin/python tools/meshy3d.py build IN.glb OUT.glb [--tris 16000]  # pixel-art bake: ID texture, rig, walk
    /opt/bpyenv/bin/python tools/meshy3d.py paint IN.glb OUT.glb [--tris 300000 --tex 4096]  # painted colour (PBR)

Input: Meshy GLB, untextured, one watertight mesh, y-up, front +z, 1.9 units tall, cutter fused in the right hand.
Meshy built it from the 3/4 sprite: the head is turned ~17 deg to the character's left and sits 0.066 to that side.
prep: height 1 with feet on z = -0.5 (Blender coordinates: z up, front -y, character's right x < 0), head turned
back to face front on a blended neck, then straightened onto the face's own symmetry plane and made mirror-symmetric
(symmetrize: the far cheek came out fuller), decimated. build: authored material-ID texture (tools/texmeshy.py), armature
with automatic (bone heat) weights, the slouched walk of tools/rig3d.py, glTF export for tools/bake3d.py.
"""
import argparse, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig3d  # noqa: E402  (load, decimate, smooth, armature, walk, smooth_normals)

RAW_H, RAW_FEET = 1.903, -0.952          # raw height and feet (glTF y)
HEAD_YAW, HEAD_DX, HEAD_C = -17.0, -0.066, (0.066, 0.022)   # raw units: turn about the head centre, then recentre


def normalise(ob):
    me = ob.data
    V = np.array([v.co for v in me.vertices])
    # raw head fix first (raw blender coords: z up)
    k = rig3d.smooth(V[:, 2], 0.22, 0.33)[:, None]
    a = math.radians(HEAD_YAW); c, s = math.cos(a), math.sin(a)
    q = V[:, :2] - np.array(HEAD_C)
    r = np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1]], -1) + np.array(HEAD_C) + np.array([HEAD_DX, 0])
    V[:, :2] = V[:, :2] * (1 - k) + r * k
    V = V / RAW_H; V[:, 2] += -0.5 - RAW_FEET / RAW_H
    for v, p in zip(me.vertices, V): v.co = Vector(p)
    me.update()


FACE_PLANE = (3.20, -0.66, -0.0028)      # face symmetry plane on the normalised model: yaw, roll (deg), offset
                                         # (mirror fit of the face surface, tools: least nearest-point distance)


def straighten(ob):
    """Turn the head (blended over the neck) so its face symmetry plane becomes x = 0."""
    me = ob.data; V = np.array([v.co for v in me.vertices])
    th, ph, d = math.radians(FACE_PLANE[0]), math.radians(FACE_PLANE[1]), FACE_PLANE[2]
    n = np.array([math.cos(th) * math.cos(ph), math.sin(th) * math.cos(ph), math.sin(ph)])
    Rz = np.array([[math.cos(-th), -math.sin(-th), 0], [math.sin(-th), math.cos(-th), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(ph), 0, math.sin(ph)], [0, 1, 0], [-math.sin(ph), 0, math.cos(ph)]])
    R = Ry @ Rz; P0 = np.array([0.0, 0.02, 0.16])
    H = (V - P0) @ R.T + P0; H[:, 0] -= d - n @ P0 + P0[0]
    k = rig3d.smooth(V[:, 2], 0.116, 0.174)[:, None]
    V = V * (1 - k) + H * k
    for v, p in zip(me.vertices, V): v.co = Vector(p)
    me.update()


def symmetrize(ob, it=4, reach=0.006):
    """Make the face mirror-symmetric about x = 0 (after straighten): Meshy sculpted it from a 3/4 view and the far
    cheek came out ~7 mm fuller. Skin and brows: each pass moves every vertex halfway to the mirror image of the
    surface (nearest point of the mirrored skin), so both halves meet in the middle; the displacement field is
    smoothed (3.5 mm) so the fine sculpt stays as it was. Left out: ears, temples' locks, the mouth and the jaw
    below z 0.16-0.195 (already symmetric within 1-2 mm; mirror points slide on its underside and leave creases). Hair and collar follow the skin's displacement (Gaussian interpolation,
    near-rigid away from it), so the locks keep resting on the skin. Cheek widths now match within 0.5 mm."""
    import texpaint, texmeshy
    from mathutils.bvhtree import BVHTree
    from scipy.spatial import cKDTree
    me = ob.data; nV = len(me.vertices)
    V0 = np.empty(nV * 3); me.vertices.foreach_get('co', V0); V0 = V0.reshape(-1, 3)
    Cf = np.array([p.center for p in me.polygons]); Nf = np.array([p.normal for p in me.polygons])
    polys = [list(p.vertices) for p in me.polygons]
    cls = texpaint.classes(Cf, Nf, face_flood(ob))
    x, y, z = Cf.T
    brow = np.zeros(len(Cf), bool)
    for a, b in texmeshy.BROWS:                                             # whole brows (anchors predate straighten)
        d = texmeshy._seg(x + 0.005, z, a, b)
        brow |= (d < 0.018) & (y < -0.05) & (z < 0.318)
    sel = ((cls == texpaint.K_SKIN) | brow) & (z > 0.125) & ((np.abs(x) < 0.085) | (z < 0.262))   # not the temples' locks
    vs = np.zeros(nV, bool)
    for i in np.flatnonzero(sel): vs[polys[i]] = True
    idx = np.flatnonzero(vs)
    spolys = [polys[i] for i in np.flatnonzero(sel)]
    NV = np.empty(nV * 3); me.vertices.foreach_get('normal', NV)
    trust = 1 - rig3d.smooth(-NV.reshape(-1, 3)[idx, 2], 0.25, 0.5)        # under the jaw nearest mirror points slide
    P = V0[idx]; ax = np.abs(P[:, 0])
    wr = (1 - rig3d.smooth(ax, 0.135, 0.160)) * rig3d.smooth(P[:, 2], 0.160, 0.195)   # cheeks; not ears, not the jaw
    mouth = np.hypot(P[:, 0] / 0.055, (P[:, 2] - 0.184) / 0.020)            # the mouth is near-symmetric already:
    wr *= rig3d.smooth(mouth, 0.8, 1.5)                                     # averaging its groove would double it
    wr *= 1 - rig3d.smooth(P[:, 1], -0.035, -0.005) * (1 - rig3d.smooth(P[:, 2], 0.19, 0.22))   # not the neck behind the jaw
    for ex, ez in texmeshy.EARS: wr *= 1 - (1 - rig3d.smooth(np.hypot(ax - abs(ex), P[:, 2] - ez), 0.026, 0.040)) * (ax > 0.09)
    _, nb = cKDTree(P).query(P, k=24)
    V = V0.copy(); M = np.array([-1.0, 1, 1])
    for _ in range(it):
        bvh = BVHTree.FromPolygons([tuple(v) for v in V], spolys)
        T = np.array([bvh.find_nearest(Vector(p))[0] for p in V[idx] * M]) * M
        dd = np.linalg.norm(T - V[idx], axis=1); cc = np.clip(2 - dd / reach, 0, 1) * trust      # confidence
        Dp = 0.5 * (T - V[idx])
        dn = np.linalg.norm(V[idx][nb] - V[idx][:, None], axis=2); g0 = np.exp(-(dn / 0.0035) ** 2)
        g = g0 * cc[nb]                                                     # smooth (3.5 mm): no lumps
        Dp = (Dp[nb] * g[..., None]).sum(1) / (g0.sum(1) + 1e-9)[:, None]
        V[idx] += Dp * wr[:, None]
    D = V[idx] - V0[idx]                                                    # under the jaw: the neighbours' total
    fixed = trust > 0.5; cc = fixed.astype(float)                           # displacement, filled in once
    dn = np.linalg.norm(V0[idx][nb] - V0[idx][:, None], axis=2); g0 = np.exp(-(dn / 0.0035) ** 2)
    for _ in range(40):
        g = g0 * cc[nb]; sup = g.sum(1)
        Df = (D[nb] * g[..., None]).sum(1) / (sup + 1e-9)[:, None]
        D = np.where(fixed[:, None], D, Df); cc = np.where(fixed, 1.0, np.clip(sup / 3, 0, 1))
    D[~fixed] *= (wr * cc)[~fixed, None]
    low = 1 - rig3d.smooth(V0[idx, 2], 0.200, 0.225)                     # lower face has no fine detail: a broad
    d5, n5 = cKDTree(V0[idx]).query(V0[idx], k=48)                         # (5 mm) smoothing of the total field
    g5 = np.exp(-(d5 / 0.005) ** 2)                                        # irons out lumps under the jaw
    for _ in range(3):
        Ds = (D[n5] * g5[..., None]).sum(1) / g5.sum(1)[:, None]
        D = D + (Ds * wr[:, None] - D) * low[:, None]
    V[idx] = V0[idx] + D
    rest = np.flatnonzero(~vs & (V0[:, 2] > 0.10))
    d, nn = cKDTree(V0[idx]).query(V0[rest], k=64)
    sg = 0.0015 + 0.6 * d[:, :1]                                           # next to the skin: its own displacement;
    g = np.exp(-(d / sg) ** 2) + 1e-12; fall = np.exp(-(d[:, 0] / 0.020) ** 2)       # further: a broad, near-rigid average
    V[rest] = V0[rest] + ((D[nn] * g[..., None]).sum(1) / g.sum(1)[:, None]) * fall[:, None]
    me.vertices.foreach_set('co', V.ravel()); me.update()
    return len(idx), float(np.abs(D).max())


# joints (Blender coordinates), measured on the normalised model (slices and grid views)
JOINTS = dict(
    hips=(0, 0.037, -0.15), spine=(0, 0.04, 0.0), chest=(0, 0.04, 0.10), neck=(0, 0.03, 0.16), head_top=(0, 0.03, 0.50),
    hip_R=(-0.055, 0.037, -0.17), knee_R=(-0.060, -0.017, -0.33), ankle_R=(-0.085, 0.0, -0.44),
    hip_L=(0.055, 0.037, -0.17), knee_L=(0.095, 0.046, -0.33), ankle_L=(0.092, 0.077, -0.44),
)


def joints():
    import texmeshy
    P = {k: Vector(v) for k, v in JOINTS.items()}
    for s in 'RL':
        for k, v in zip(('shoulder', 'elbow', 'wrist', 'hand'), texmeshy.ARMS[s]): P[f'{k}_{s}'] = Vector(v)
        a = P[f'ankle_{s}']; P[f'toe_{s}'] = Vector((a.x, a.y - 0.07, -0.495))
    return P


def retexture(ob, tex, base):
    """Smart-project UVs and the authored material-ID texture (tools/texmeshy.py)."""
    import matpaint, texmeshy
    from scipy import ndimage
    me = ob.data
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.005)
    bpy.ops.object.mode_set(mode='OBJECT')
    N = rig3d.smooth_normals(ob, it=1)                       # the sculpt is clean: keep its forms
    uvl = me.uv_layers.active.data
    cpos = np.array([[me.vertices[v].co for v in p.vertices] for p in me.polygons])
    cnor = np.array([[N[v] for v in p.vertices] for p in me.polygons])
    cuv = np.array([[uvl[li].uv for li in p.loop_indices] for p in me.polygons])
    r, c, pos, nor, fi = matpaint.texels(cpos, cnor, cuv, tex)
    lab = texmeshy.design(pos, nor)
    mot, dit = texmeshy.mottle(pos, lab)
    ids = np.zeros((tex, tex), np.uint8); ids[r, c] = lab
    mm = np.full((tex, tex), 0.5); mm[r, c] = mot; dd = np.ones((tex, tex)); dd[r, c] = dit
    idx = ndimage.distance_transform_edt(ids == 0, return_distances=False, return_indices=True)
    ids, mm, dd = ids[idx[0], idx[1]], mm[idx[0], idx[1]], dd[idx[0], idx[1]]
    texmeshy.id_png(ids, mm, dd).save(base + '-id.png'); texmeshy.albedo_png(ids).save(base + '-albedo.png')
    texmeshy.ramps_json(base + '-ramps.json')
    img = bpy.data.images.load(os.path.abspath(base + '-id.png')); img.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new('player-id')
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    t.interpolation = 'Closest'; nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.clear(); me.materials.append(mat)
    return {texmeshy.td.RAMPS[k][0]: int((lab == k).sum()) for k in texmeshy.td.RAMPS}


def skin(ob, ao):
    """Bone-heat weights, then the cutter (and the fist round it) bound rigidly to the right hand."""
    import texmeshy
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    V = np.array([v.co for v in ob.data.vertices])
    d, t = texmeshy._seg3(V, texmeshy.CUT_A, texmeshy.CUT_B)
    rigid = (d < 0.045) & (V[:, 2] < -0.13)
    rigid |= texmeshy._seg3(V, texmeshy.ARMS['R'][2], texmeshy.ARMS['R'][3])[0] < 0.035
    for g in ob.vertex_groups:
        idx = [int(i) for i in np.nonzero(rigid)[0]]
        if g.name == 'hand.R': g.add(idx, 1.0, 'REPLACE')
        else: g.remove(idx)
    empty = [v.index for v in ob.data.vertices if not v.groups]
    return int(rigid.sum()), len(empty)


def bone_dir(ao, name):
    pb = ao.pose.bones[name]; return (pb.tail - pb.head).normalized()


def neutral(ob, ao):
    """Stand him up for the walk cycle: Meshy posed the left leg back and the left arm behind the back. Turn each
    leg bone plumb (a little splay), bring the left arm forward like the right one, then make that the rest pose."""
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='POSE')
    def fix(name, splay=0.0, lean=0.0):
        bpy.context.view_layer.update()
        d = bone_dir(ao, name)
        phi = math.degrees(math.atan2(d.y, -d.z)); psi = math.degrees(math.atan2(d.x, -d.z))
        pb = ao.pose.bones[name]; pb.rotation_mode = 'QUATERNION'
        q = rig3d.rot(pb, (1, 0, 0), lean - phi) @ rig3d.rot(pb, (0, 1, 0), psi - splay)
        pb.rotation_quaternion = q @ pb.rotation_quaternion
    for s, sg in (('R', -1), ('L', 1)):
        fix(f'thigh.{s}', sg * 3); fix(f'shin.{s}', sg * 3)
    fix('upper_arm.L', 7, -7); fix('forearm.L', 4, -12)
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[0].name)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    m = ob.modifiers.new('arm', 'ARMATURE'); m.object = ao


def face_flood(ob, crease=15.0):
    """Polygons of the face skin: flood from the nose over edges flatter than `crease` degrees. The fringe locks
    lie on the forehead with a sharp crease all round, so their tips stay out; the flood is kept inside the
    front face outline (texmeshy face mask, grown by 1 cm) so it cannot run round the head."""
    import texmeshy
    from scipy import ndimage
    from collections import deque
    me = ob.data
    nP = len(me.polygons)
    Nf = np.array([p.normal for p in me.polygons]); C = np.array([p.center for p in me.polygons])
    ek = {}
    for p in me.polygons:
        for k in p.edge_keys: ek.setdefault(k, []).append(p.index)
    nb = [[] for _ in range(nP)]
    cosc = math.cos(math.radians(crease))
    for fs in ek.values():
        if len(fs) == 2 and Nf[fs[0]] @ Nf[fs[1]] > cosc:
            nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
    m = texmeshy._face_mask(); grown = ndimage.binary_dilation(m, iterations=10)
    c = np.floor((C[:, 0] + 0.2) / 0.001).astype(int).clip(0, m.shape[1] - 1)
    r = np.floor((0.5 - C[:, 2]) / 0.001).astype(int).clip(0, m.shape[0] - 1)
    ok = grown[r, c] & (C[:, 1] < -0.02) & (C[:, 2] > 0.13)
    seed = int(np.argmin(np.linalg.norm(C - np.array([texmeshy.NOSE_X, -0.14, 0.235]), axis=1)))
    out = np.zeros(nP, bool); out[seed] = True; q = deque([seed])
    while q:
        i = q.popleft()
        for j in nb[i]:
            if not out[j] and ok[j]: out[j] = True; q.append(j)
    return out


def mesh_graph(ob):
    """Polygon adjacency (i, j) with a weight that drops across the sculpt's creases and grooves: the reliefs
    (hems, collar, belt, lock edges, fingers on the handle) become the borders of the colour regions."""
    me = ob.data
    Nf = np.array([p.normal for p in me.polygons]); C = np.array([p.center for p in me.polygons])
    ek = {}
    for p in me.polygons:
        for k in p.edge_keys: ek.setdefault(k, []).append(p.index)
    E = np.array([fs for fs in ek.values() if len(fs) == 2])
    i, j = E[:, 0], E[:, 1]
    ang = np.degrees(np.arccos(np.clip((Nf[i] * Nf[j]).sum(1), -1, 1)))
    concave = ((C[j] - C[i]) * Nf[i]).sum(1) > 0
    w = np.exp(-(ang / np.where(concave, 9.0, 22.0)) ** 2)
    return i, j, w


def refine(ob, k, n_cls, rings=10, K=40.0, fixed=(), unsure=None, cav=None):
    """Snap the rule-based regions to the sculpt. Each region is eroded by `rings` polygons: what survives is
    certain (seeds). Every polygon in the uncertain band between regions takes the label of the seed it reaches
    most cheaply over the polygon graph, where stepping across a crease or groove costs (1 + K) times a flat step
    (and, with `cav` per polygon, up to 4K more down a sculpted groove):
    the borders settle on the hems, the collar, the belt, the arm/flank contact groove. Classes in `fixed` (the
    cutter) keep the rule labels exactly and are never taken by others. `unsure` polygons are never seeds."""
    from scipy import sparse
    from scipy.sparse.csgraph import dijkstra
    i, j, w = mesh_graph(ob); n = len(k)
    C = np.array([p.center for p in ob.data.polygons])
    A = sparse.coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), shape=(n, n)).tocsr()
    bad = np.zeros(n, bool); diff = k[i] != k[j]; bad[i[diff]] = True; bad[j[diff]] = True
    for _ in range(rings): bad |= (A @ bad.astype(float)) > 0
    seed = ~bad | np.isin(k, fixed)
    if unsure is not None: seed &= ~unsure
    for c in range(n_cls):                                                   # thin regions keep their own seeds
        if (k == c).any() and not (seed & (k == c)).any(): seed |= k == c
    free = ~np.isin(k, fixed)
    e = free[i] & free[j]                                                   # fixed polygons are walls
    L = np.linalg.norm(C[i] - C[j], axis=1) * (1 + K * (1 - w))
    if cav is not None: L = L + np.linalg.norm(C[i] - C[j], axis=1) * 4 * K * np.clip((cav[i] + cav[j]) / 2, 0, 1) ** 2
    G = sparse.coo_matrix((np.r_[L[e], L[e]], (np.r_[i[e], j[e]], np.r_[j[e], i[e]])), shape=(n, n)).tocsr()
    src = np.flatnonzero(seed & free)
    _, _, s = dijkstra(G, indices=src, min_only=True, return_predecessors=True)
    out = k.copy(); ok = free & (s >= 0); out[ok] = k[s[ok]]
    return out


EAR = (0.137, -0.008, 0.245)          # inside the ear's concha (|x|, y, z), both sides


def ear_flood(ob, crease=25.0):
    """Polygons of both ears: flood from the concha over edges flatter than `crease` degrees, inside an ellipsoid
    round the ear. The helix curls smoothly round the concha; the locks lying on the ear meet it at a crease."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    i, j, _ = mesh_graph(ob)
    Nf = np.array([p.normal for p in ob.data.polygons]); C = np.array([p.center for p in ob.data.polygons])
    ax = np.abs(C[:, 0])
    zone = (ax > 0.105) & (np.hypot((C[:, 1] - EAR[1]) / 0.034, (C[:, 2] - EAR[2]) / 0.045) < 1)
    ok = zone[i] & zone[j] & ((Nf[i] * Nf[j]).sum(1) > math.cos(math.radians(crease)))
    n = len(C)
    _, comp = connected_components(sparse.coo_matrix((np.ones(ok.sum()), (i[ok], j[ok])), shape=(n, n)), directed=False)
    out = np.zeros(n, bool)
    for s in (1, -1):
        c = np.flatnonzero(zone & (s * C[:, 0] > 0) & (s * Nf[:, 0] > 0.3))
        if not len(c): continue
        seed = c[np.argmin(np.linalg.norm(C[c] - np.array([s * EAR[0], EAR[1], EAR[2]]), axis=1))]
        out |= comp == comp[seed]
    return out


def islands(ob, k, min_area=4e-5, region=None, rounds=3):
    """Specks: connected same-class patches smaller than min_area (model units^2; 4e-5 = 40 mm^2) take the class
    their border touches most. Only polygons in `region` (bool mask) are touched."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    i, j, _ = mesh_graph(ob); n = len(k)
    area = np.array([p.area for p in ob.data.polygons])
    if region is None: region = np.ones(n, bool)
    k = k.copy()
    for _ in range(rounds):
        same = k[i] == k[j]
        A = sparse.coo_matrix((np.ones(same.sum()), (i[same], j[same])), shape=(n, n))
        nc, comp = connected_components(A, directed=False)
        ca = np.bincount(comp, area, nc)
        small = (ca[comp] < min_area) & region
        if not small.any(): break
        diff = ~same & (small[i] | small[j])
        votes = {}
        for a, b in zip(i[diff], j[diff]):
            for p, q in ((a, b), (b, a)):
                if small[p] and comp[q] != comp[p]: votes.setdefault(comp[p], []).append(k[q])
        for c, v in votes.items():
            k[comp == c] = np.bincount(v).argmax()
    return k


def cavity(ob, smooth_it=10):
    """Per-vertex cavity from mean curvature (+ = groove, - = ridge), in -1..1."""
    me = ob.data
    V = np.array([v.co for v in me.vertices]); N = np.array([v.normal for v in me.vertices])
    E = np.array([e.vertices for e in me.edges])
    acc = np.zeros_like(V); cnt = np.zeros(len(V))
    np.add.at(acc, E[:, 0], V[E[:, 1]]); np.add.at(acc, E[:, 1], V[E[:, 0]])
    np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1)
    L = acc / np.maximum(cnt, 1)[:, None] - V
    el = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1).mean()
    h = (L * N).sum(1) / el                                                  # ~ edge length * curvature
    for _ in range(smooth_it):
        a2 = np.zeros(len(V)); np.add.at(a2, E[:, 0], h[E[:, 1]]); np.add.at(a2, E[:, 1], h[E[:, 0]])
        h = 0.5 * h + 0.5 * a2 / np.maximum(cnt, 1)
    return np.clip(h / (np.percentile(np.abs(h), 97) + 1e-9), -1, 1), V


def paint(ob, tex, base):
    """Painted colour texture (tools/texpaint.py) times baked ambient occlusion; roughness/metal map; PBR material."""
    import matpaint, texpaint
    from scipy import ndimage
    from PIL import Image
    me = ob.data
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons: p.use_smooth = True
    N = np.array([v.normal for v in me.vertices])
    uvl = me.uv_layers.active.data
    cpos = np.array([[me.vertices[v].co for v in p.vertices] for p in me.polygons])
    cnor = np.array([[N[v] for v in p.vertices] for p in me.polygons])
    cuv = np.array([[uvl[li].uv for li in p.loop_indices] for p in me.polygons])
    r, c, pos, nor, fi = matpaint.texels(cpos, cnor, cuv, tex)
    from scipy.spatial import cKDTree
    Cf = np.array([p.center for p in me.polygons]); Nf = np.array([p.normal for p in me.polygons])
    rule = texpaint.classes(Cf, Nf, face_flood(ob))
    h, V = cavity(ob)
    hp = h[np.array([list(p.vertices) for p in me.polygons])].mean(1)       # polygon cavity (+ = groove)
    cls = refine(ob, rule, texpaint.KN, rings=8, cav=hp)
    band, kb = texpaint.fringe(Cf, Nf); cls[band] = kb[band]                # locks vs forehead: exact, by depth
    ear = ear_flood(ob); cls[ear] = texpaint.K_SKIN                       # ears: the whole helix
    # the hair is not symmetric: on the right ear two locks lie over its back top half, fused with the helix
    rl = ear & (Cf[:, 0] < 0) & (((Cf[:, 1] > EAR[1] + 0.012) & (Cf[:, 2] > EAR[2] - 0.005)) |
                                 ((Cf[:, 1] > EAR[1] - 0.004) & (Cf[:, 2] > EAR[2] + 0.010) & (Nf[:, 2] < -0.25)))
    cls[rl] = texpaint.K_HAIR                        # (the lock faces down where it crosses the helix, which faces up)
    cls = islands(ob, cls, min_area=1.2e-4, region=ear & (Cf[:, 0] < 0) & (cls == texpaint.K_SKIN))   # holes in it
    cls[texpaint.collar(Cf, Nf) & (cls == texpaint.K_SKIN)] = texpaint.K_SHIRT
    cls = islands(ob, cls, region=(Cf[:, 2] > 0.14) & ~np.isin(cls, (texpaint.K_CUTTER, texpaint.K_BLADE)))
    collar = (Cf[:, 2] > 0.10) & (Cf[:, 2] < 0.215) & (np.hypot(Cf[:, 0], Cf[:, 1] - 0.02) > 0.064)
    cls = islands(ob, cls, min_area=1.5e-4, region=collar & np.isin(cls, (texpaint.K_SKIN, texpaint.K_SHIRT)))
    print('polygons moved to the sculpt borders', int((cls != rule).sum()), 'of', len(cls))
    # per texel: vote of the nearby polygons (Gaussian in 3D), so borders run as smooth curves, not triangle teeth;
    # wider on the head, where the rule's 3.5 mm grid still shows on the hairline
    k = 32; d, nn = cKDTree(Cf).query(pos, k=k)
    sg = np.where(pos[:, 2] > 0.14, 0.0030, 0.0018)[:, None]
    wv = np.exp(-(d / sg) ** 2) * ((Nf[nn] * nor[:, None]).sum(2) > 0.3) + 1e-12
    vote = np.zeros((len(pos), texpaint.KN)); np.add.at(vote, (np.repeat(np.arange(len(pos)), k), cls[nn].ravel()), wv.ravel())
    vote[np.arange(len(pos)), cls[fi]] += 0.3                              # and its own polygon (other side of contacts)
    tcls = np.argmax(vote, 1)
    tcls[texpaint.collar(pos, nor) & (tcls == texpaint.K_SKIN)] = texpaint.K_SHIRT   # smooth cut per texel
    # hair specks: tiny hair islands in the texture (sliver polygons voted across a crease) inside skin
    cim = np.full((tex, tex), -1); cim[r, c] = tcls
    lab, n = ndimage.label(cim == texpaint.K_HAIR)
    if n:
        size = np.bincount(lab.ravel()); small = size < 60; small[0] = False
        ring = ndimage.binary_dilation(small[lab], iterations=2) & ~small[lab]
        lab2, _ = ndimage.label(ndimage.binary_dilation(small[lab], iterations=2))
        skin_r = np.bincount(lab2[ring].ravel(), weights=(cim[ring] == texpaint.K_SKIN), minlength=lab2.max() + 1)
        all_r = np.bincount(lab2[ring].ravel(), weights=(cim[ring] >= 0), minlength=lab2.max() + 1)
        flip = (skin_r > 0.8 * all_r) & (all_r > 0); flip[0] = False
        f = flip[lab2[r, c]] & small[lab[r, c]]
        tcls[f] = texpaint.K_SKIN; print('hair specks to skin', int(f.sum()))
    d, nn = cKDTree(V).query(pos, k=4); wv = 1 / (d + 1e-6); cav = (h[nn] * wv).sum(1) / wv.sum(1)
    col, rough, metal = texpaint.paint(pos, nor, tcls, cav)
    img = np.zeros((tex, tex, 3)); img[r, c] = col; rm = np.zeros((tex, tex, 3)); rm[r, c, 1] = rough; rm[r, c, 2] = metal
    have = np.zeros((tex, tex), bool); have[r, c] = True
    idx = ndimage.distance_transform_edt(~have, return_distances=False, return_indices=True)
    img, rm = img[idx[0], idx[1]], rm[idx[0], idx[1]]
    # ambient occlusion baked on the same UVs, multiplied into the paint (soft, so the lights still model the forms)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48
    ao = bpy.data.images.new('ao', tex, tex, float_buffer=True)
    mat = bpy.data.materials.new('player-paint'); me.materials.clear(); me.materials.append(mat)
    nt = mat.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = ao; nt.nodes.active = t
    sc.render.bake.margin = 4
    w = bpy.data.worlds.new('ao'); sc.world = w; w.light_settings.distance = 0.06   # contact shadow only
    bpy.ops.object.bake(type='AO')
    A = np.array(ao.pixels[:]).reshape(tex, tex, 4)[::-1, :, 0]
    A = ndimage.gaussian_filter(ndimage.grey_closing(A, size=3), 1.0)   # closing: no single dark texels (slivers)
    img = img * (0.45 + 0.55 * A[..., None]) ** 0.9
    Image.fromarray(img.round().clip(0, 255).astype(np.uint8)).save(base + '-color.png')
    rmi = (rm * 255).round().clip(0, 255).astype(np.uint8); Image.fromarray(rmi).save(base + '-rm.png')
    nt.nodes.remove(t)
    bsdf = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.path.abspath(base + '-color.png'))
    tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = bpy.data.images.load(os.path.abspath(base + '-rm.png'))
    tr.image.colorspace_settings.name = 'Non-Color'
    sp = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tr.outputs['Color'], sp.inputs['Color'])
    nt.links.new(sp.outputs['Green'], bsdf.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bsdf.inputs['Metallic'])
    return float(A.mean())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode'); ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--tris', type=int, default=None); ap.add_argument('--tex', type=int, default=None)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    ob = rig3d.load(a.inp)
    normalise(ob); straighten(ob); symmetrize(ob)
    if a.mode == 'prep':
        rig3d.decimate(ob, a.tris or 60000)
        bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_yup=True)
        return
    if a.mode == 'paint':
        n0, n1 = rig3d.decimate(ob, a.tris or 300000)   # 300k: the head borders follow the sculpt
        print('mean AO', paint(ob, a.tex or 4096, a.out.rsplit('.', 1)[0]))
        bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_yup=True)
        print('tris', n0, '->', n1); return
    n0, n1 = rig3d.decimate(ob, a.tris or 16000)
    print('materials', retexture(ob, a.tex or 1024, a.out.rsplit('.', 1)[0]))
    ao = rig3d.armature(joints())
    print('rigid hand verts, unweighted verts', skin(ob, ao))
    neutral(ob, ao)
    rig3d.walk(ao)
    scene = bpy.context.scene; scene.render.fps = 12; scene.frame_start, scene.frame_end = 0, 11
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_animations=True, export_skins=True,
                              export_force_sampling=True, export_frame_range=False, export_yup=True)
    print('tris', n0, '->', n1, 'verts', len(ob.data.vertices))


if __name__ == '__main__':
    main()
