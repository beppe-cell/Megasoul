"""Full game rig of the painted 3D player (Blender as a Python module: /opt/bpyenv/bin/python).

    /opt/bpyenv/bin/python tools/rigpro.py art/3d/player/player-paint.glb art/3d/player/player-rigpro [--proxy 50000]
    /opt/bpyenv/bin/python tools/rigpro.py --bones OUT.json        # skeleton in the sculpt pose, for overlays

Writes PREFIX.blend (deform skeleton + control rig: IK/FK limbs, pole targets, reverse foot, limits) and
PREFIX.glb (deform skeleton, skin, the range-of-motion test action) for tools/bake3d.py and Godot.

Skeleton (deform bones, Godot 4 SkeletonProfileHumanoid names, so the importer maps it with no BoneMap edits):
Root, Hips, Spine, Chest, UpperChest, Neck, Head; Left/Right Shoulder (clavicle), UpperArm, LowerArm, Hand,
Thumb Metacarpal/Proximal/Distal, Index/Middle/Ring/Little Proximal/Intermediate/Distal; UpperLeg, LowerLeg,
Foot, Toes. Extra deform bones: UpperArmTwist, LowerArmTwist, UpperLegTwist (twist split along the limb, so the
skin does not candy-wrap), Knee/Elbow helpers (half the joint angle: they hold the volume of the bend), and
RightWeapon (the cutter, rigid; a prop socket other weapons can use).

Joints are measured on the painted sculpt (z up, front -y, the character's right x < 0; 1 unit tall, feet at
z -0.5) in its Meshy pose: left arm hanging behind the back, left leg back and turned out. The skin is bound in
that pose, then the left limbs are turned to mirror the right ones and that symmetric stance becomes the rest
pose (so poses and animations can be mirrored).

Fused contacts: Meshy welded parts that only touch (forearm and upper arm on the flank below the armpit, fist
and cutter on the thigh). separate() labels body regions, deletes the faces that join parts that must move
apart, and closes each side with a relaxed membrane bulged onto its bone (textured with the surrounding cloth).

Weights: bone heat on a decimated proxy, transferred to the full mesh, then fixed: twist and helper splits by
position along the bone, fingers by distance to their phalanx segments inside the fist, the cutter rigid,
hands smoothed, membranes blended from their rim, at most 4 influences per vertex (Godot and glTF skinning).

Known limits: the fused fist fingers open about 25 degrees before the sheet between them shows; raising the
right arm past horizontal leaves a soft crease on the flank where it was glued.
"""
import argparse, json, math, os, sys
import numpy as np

# ---------------------------------------------------------------- joints in the sculpt pose (Blender coords)
J = dict(
    root=(0, 0.035, -0.5),
    hips=(0, 0.045, -0.17), spine=(0, 0.052, -0.10), chest=(0, 0.055, -0.02), uchest=(0, 0.052, 0.06),
    neck=(0, 0.028, 0.15), head=(0, 0.012, 0.205), top=(0, 0.015, 0.50),
    clav_R=(-0.02, 0.012, 0.135), sh_R=(-0.128, -0.012, 0.112), el_R=(-0.138, -0.028, -0.045),
    wr_R=(-0.133, -0.066, -0.168),
    clav_L=(0.02, 0.03, 0.135), sh_L=(0.13, 0.095, 0.112), el_L=(0.133, 0.126, -0.045),
    wr_L=(0.151, 0.104, -0.165),
    hip_R=(-0.055, 0.025, -0.19), kn_R=(-0.062, -0.015, -0.33), an_R=(-0.085, 0.002, -0.447),
    ball_R=(-0.09, -0.07, -0.482), toe_R=(-0.09, -0.114, -0.485), heel_R=(-0.085, 0.052, -0.5),
    hip_L=(0.055, 0.045, -0.19), kn_L=(0.094, 0.05, -0.33), an_L=(0.091, 0.078, -0.447),
    ball_L=(0.105, 0.015, -0.482), toe_L=(0.11, -0.015, -0.485), heel_L=(0.09, 0.13, -0.5),
)
J = {k: np.array(v, float) for k, v in J.items()}

# fists: each finger wraps a grip axis (the cutter handle on the right; an empty fist on the left).
# axis start (little-finger end), direction towards the index, outward (back of the hand) hint, finger
# stations along the axis (little, ring, middle, index), ring radius of the finger centre line.
GRIP = {
    'R': dict(a=(-0.160, -0.008, -0.195), d=(0.547, -0.726, -0.410), out=(-1, 0, 0),
              s=(0.035, 0.057, 0.080, 0.102), r=0.034),
    'L': dict(a=(0.150, 0.140, -0.232), d=(0.0, -0.96, -0.28), out=(1, 0, 0),
              s=(0.000, 0.020, 0.040, 0.058), r=0.026),
}
FINGERS = ('Little', 'Ring', 'Middle', 'Index')


def _n(v): v = np.asarray(v, float); return v / np.linalg.norm(v)


def fist(s):
    """Finger joints of one fist: {bone: (head, tail)}. Angle 0 = towards the wrist, + = round the back of the hand
    (knuckles), then under the grip and up the palm side to the tip."""
    g = GRIP[s]; a = np.array(g['a']); d = _n(g['d']); W = J[f'wr_{s}']
    out = {}
    side = 'Right' if s == 'R' else 'Left'

    def frame(t):
        c = a + d * t
        up = W - c; up = _n(up - d * (up @ d))
        o = np.array(g['out'], float); o = o - d * (o @ d) - up * (o @ up); o = _n(o)
        return c, up, o

    def at(t, deg, r):
        c, up, o = frame(t); th = math.radians(deg)
        return c + r * (math.cos(th) * up + math.sin(th) * o)

    r = g['r']
    for f, t in zip(FINGERS, g['s']):
        mcp, pip, dip, tip = at(t, 62, r * 1.18), at(t, 140, r * 1.02), at(t, 215, r * 0.92), at(t, 275, r * 0.85)
        out[f'{side}{f}Proximal'] = (mcp, pip)
        out[f'{side}{f}Intermediate'] = (pip, dip)
        out[f'{side}{f}Distal'] = (dip, tip)
    # thumb: from the wrist on the palm side, over the grip towards the index side
    t0, t1 = g['s'][2], g['s'][3]
    cmc = at(t0, -25, r * 0.9) * 0.5 + W * 0.5
    mcp = at(t1 - 0.004, -35, r * 1.05)
    ip = at(t1 + 0.008, -60, r * 0.95)
    tip = at(t1 + 0.018, -80, r * 0.85)
    out[f'{side}ThumbMetacarpal'] = (cmc, mcp)
    out[f'{side}ThumbProximal'] = (mcp, ip)
    out[f'{side}ThumbDistal'] = (ip, tip)
    return out


def bones():
    """Deform skeleton in the sculpt pose: {name: (head, tail, parent)} in parent-first order."""
    B = {}
    def add(n, h, t, p): B[n] = (np.asarray(h, float), np.asarray(t, float), p)
    add('Root', J['root'], J['root'] + (0, -0.12, 0), None)
    add('Hips', J['hips'], J['spine'], 'Root')
    add('Spine', J['spine'], J['chest'], 'Hips')
    add('Chest', J['chest'], J['uchest'], 'Spine')
    add('UpperChest', J['uchest'], J['neck'], 'Chest')
    add('Neck', J['neck'], J['head'], 'UpperChest')
    add('Head', J['head'], J['top'], 'Neck')
    for s, side in (('R', 'Right'), ('L', 'Left')):
        sh, el, wr = J[f'sh_{s}'], J[f'el_{s}'], J[f'wr_{s}']
        g = GRIP[s]; hand_tip = np.array(g['a']) + _n(g['d']) * g['s'][2]          # middle-finger station
        add(f'{side}Shoulder', J[f'clav_{s}'], sh, 'UpperChest')
        add(f'{side}UpperArm', sh, el, f'{side}Shoulder')
        add(f'{side}UpperArmTwist', sh, sh + (el - sh) * 0.5, f'{side}Shoulder')
        add(f'{side}LowerArm', el, wr, f'{side}UpperArm')
        add(f'{side}LowerArmTwist', el + (wr - el) * 0.5, wr, f'{side}LowerArm')
        add(f'{side}ElbowHelper', el, el + _n(wr - el) * 0.03, f'{side}UpperArm')
        add(f'{side}Hand', wr, hand_tip, f'{side}LowerArm')
        F = fist(s)
        for f in FINGERS + ('Thumb',):
            chain = ('Metacarpal', 'Proximal', 'Distal') if f == 'Thumb' else ('Proximal', 'Intermediate', 'Distal')
            par = f'{side}Hand'
            for c in chain:
                n = f'{side}{f}{c}'; add(n, *F[n], par); par = n
        hip, kn, an = J[f'hip_{s}'], J[f'kn_{s}'], J[f'an_{s}']
        add(f'{side}UpperLeg', hip, kn, 'Hips')
        add(f'{side}UpperLegTwist', hip, hip + (kn - hip) * 0.5, 'Hips')
        add(f'{side}LowerLeg', kn, an, f'{side}UpperLeg')
        add(f'{side}KneeHelper', kn, kn + _n(an - kn) * 0.03, f'{side}UpperLeg')
        add(f'{side}Foot', an, J[f'ball_{s}'], f'{side}LowerLeg')
        add(f'{side}Toes', J[f'ball_{s}'], J[f'toe_{s}'], f'{side}Foot')
    # the cutter: a prop socket on the right hand, along the handle, from the fist to the blade tip
    add('RightWeapon', np.array(GRIP['R']['a']) + _n(GRIP['R']['d']) * 0.05, (-0.038, -0.175, -0.301), 'RightHand')
    return B



# ---------------------------------------------------------------- Blender part
HEAT = ('Hips', 'Spine', 'Chest', 'UpperChest', 'Neck', 'Head') + tuple(
    f'{side}{b}' for side in ('Left', 'Right')
    for b in ('Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes'))


def roll_ref(name, h, t):
    """Vector the bone's local Z should point to: limbs bend about their local X (knees and elbows: rotate on X)."""
    y = _n(t - h)
    side = 'R' if name.startswith('Right') else 'L'
    if 'Finger' in name or any(f in name for f in FINGERS + ('Thumb',)):
        return np.cross(_n(GRIP[side]['d']), y) * (1 if side == 'R' else -1)
    if any(k in name for k in ('UpperArm', 'LowerArm', 'Elbow', 'Hand', 'Weapon')):
        return np.array((0, 1.0, 0))                       # elbow points back
    if any(k in name for k in ('Foot', 'Toes')):
        return np.array((0, 0, 1.0))
    if 'Shoulder' in name:
        return np.array((0, 0, 1.0))
    return np.array((0, -1.0, 0))                          # spine, neck, head, legs: Z to the front


def load(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    for o in list(bpy.context.scene.objects):
        if o is not ob: bpy.data.objects.remove(o)
    ob.parent = None; ob.name = 'Player'; ob.data.name = 'Player'
    import bmesh                                            # glTF splits vertices on UV seams: weld them (UVs
    bm = bmesh.new(); bm.from_mesh(ob.data)                 # live on the face corners and survive)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(ob.data); bm.free()
    return ob


def armature(B):
    import bpy
    from mathutils import Vector
    arm = bpy.data.armatures.new('MegaRig'); ao = bpy.data.objects.new('MegaRig', arm)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, par) in B.items():
        e = arm.edit_bones.new(name); e.head = Vector(h); e.tail = Vector(t)
        e.align_roll(Vector(roll_ref(name, h, t)))
        if par:
            e.parent = arm.edit_bones[par]
            e.use_connect = (arm.edit_bones[par].tail - e.head).length < 1e-5 and 'Twist' not in name
        e.use_deform = name != 'Root'
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'OCTAHEDRAL'
    return ao


def vgroups(ob, names):
    """Vertex-group weights as a dense array (verts x names)."""
    idx = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
    W = np.zeros((len(ob.data.vertices), len(names)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            j = idx.get(g.group)
            if j is not None: W[v.index, j] = g.weight
    return W


def heat_weights(ob, ao, proxy_tris, src=None):
    """Bone heat on a decimated copy (heat fails on 300k triangles), interpolated back to every vertex from the
    nearest proxy vertices whose normals agree (so the arm never takes the torso's weights where they touch)."""
    import bpy
    from scipy.spatial import cKDTree
    import bmesh
    src = src or ob
    px = src.copy(); px.data = src.data.copy(); bpy.context.scene.collection.objects.link(px)
    bm = bmesh.new(); bm.from_mesh(px.data)                 # glTF splits vertices on UV seams: weld them
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(px.data); bm.free()
    m = px.modifiers.new('dec', 'DECIMATE'); m.ratio = min(1.0, proxy_tris / len(ob.data.polygons))
    bpy.context.view_layer.objects.active = px; bpy.ops.object.modifier_apply(modifier='dec')
    arm = ao.data
    keep = {b.name: b.use_deform for b in arm.bones}
    for b in arm.bones: b.use_deform = b.name in HEAT
    bpy.ops.object.select_all(action='DESELECT'); px.select_set(True); ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for b in arm.bones: b.use_deform = keep[b.name]
    Wp = vgroups(px, list(HEAT))
    Vp = np.array([v.co for v in px.data.vertices]); Np = np.array([v.normal for v in px.data.vertices])
    V = np.array([v.co for v in ob.data.vertices]); N = np.array([v.normal for v in ob.data.vertices])
    d, k = cKDTree(Vp).query(V, 8)
    agree = np.einsum('ijk,ik->ij', Np[k], N) > 0.2
    w = np.where(agree, 1.0 / (d + 1e-4) ** 2, 0.0); w[~agree.any(1), 0] = 1.0
    w /= w.sum(1, keepdims=True)
    W = np.einsum('ij,ijk->ik', w, Wp[k])
    empty = int((Wp.sum(1) == 0).sum())
    bpy.data.objects.remove(px)
    return W, empty


def mesh_adjacency(ob):
    from scipy.sparse import coo_matrix
    me = ob.data; e = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    n = len(me.vertices)
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    return A, deg


def seg(p, a, b):
    """Distance from points p to segment a-b, and the parameter t (0 at a, 1 at b)."""
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1), t


def proj(p, a, b):
    ab = b - a; return ((p - a) @ ab) / (ab @ ab)


APZ = 0.035                                             # armpit apex height (the right arm is glued below it)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)



CAP = {'UpperArm': 0.075, 'LowerArm': 0.05, 'Hand': 0.06, 'UpperLeg': 0.09, 'LowerLeg': 0.08, 'Foot': 0.07,
       'Toes': 0.06}   # how far from its bone a limb surface can be (the body takes everything else)
LIMB = {   # region: bones whose segments define it
    'body': ('Hips', 'Spine', 'Chest', 'UpperChest', 'Neck', 'Head'),
    'armL': ('LeftUpperArm', 'LeftLowerArm', 'LeftHand'), 'armR': ('RightUpperArm', 'RightLowerArm', 'RightHand'),
    'legL': ('LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'LeftToes'),
    'legR': ('RightUpperLeg', 'RightLowerLeg', 'RightFoot', 'RightToes'),
}


def regions(V, N, B, A=None, deg=None, it=12):
    """Body part of every vertex, where the sculpt fused parts that touch (fist on the thigh, forearm on the hip):
    the nearest bone segment counted only if the surface faces away from it (radial direction . normal), so a
    vertex on the trouser front never goes to the fist in front of it."""
    keys = list(LIMB); best = np.full(len(V), np.inf); lab = np.zeros(len(V), int)
    for k, key in enumerate(keys):
        for b in LIMB[key]:
            h, t = B[b][0], B[b][1]
            if b == 'Head': t = h + (t - h) * 0.6
            ab = t - h; tt = np.clip(((V - h) @ ab) / (ab @ ab), 0, 1); q = h + tt[:, None] * ab
            r = V - q; d = np.linalg.norm(r, axis=1); rn = np.einsum('ij,ij->i', r, N) / (d + 1e-9)
            e = d / np.clip(rn, 0.08, 1) ** 1.5
            cap = next((c for k_, c in CAP.items() if b.endswith(k_)), None)
            if cap: e[d > cap] = np.inf
            m = e < best; best[m] = e[m]; lab[m] = k
    if A is not None:                                       # majority over the neighbourhood: no stray vertices
        H = np.eye(len(keys), dtype=np.float32)[lab]
        for _ in range(it): H = (A @ H) / deg[:, None]
        lab = H.argmax(1)
        # islands: a patch of one region inside another (a crease of the trousers taken by the fist) joins the
        # region round it; every region keeps only its largest piece
        from scipy.sparse.csgraph import connected_components
        Ac = A.tocoo()
        for _ in range(3):
            same = lab[Ac.row] == lab[Ac.col]
            from scipy.sparse import coo_matrix
            G = coo_matrix((np.ones(same.sum()), (Ac.row[same], Ac.col[same])), shape=A.shape)
            nc, cc = connected_components(G, directed=False)
            size = np.bincount(cc)
            big = np.zeros(nc, bool)
            for k in range(len(keys)):
                comps = np.unique(cc[lab == k])
                if len(comps): big[comps[np.argmax(size[comps])]] = True
            stray = ~big[cc]
            if not stray.any(): break
            H = np.eye(len(keys), dtype=np.float32)[lab]; H[stray] = 0
            for _ in range(40):
                H2 = (A @ H) / deg[:, None]; H = np.where(stray[:, None], H2, H)
            lab = np.where(stray, H.argmax(1), lab)
    return np.array(keys)[lab]



def _compatible(a, b, near_sh):
    if a == b: return True
    if 'cutter' in (a, b): return {a, b} == {'cutter', 'armR'}
    pair = {a[:3], b[:3]}
    if pair == {'arm', 'bod'}: return near_sh
    if pair == {'leg', 'bod'}: return True
    return False


def separate(ob, B, both_arms=False):
    """Cut the sculpt where Meshy fused parts that only touch (forearm on the hip, fist and cutter on the thigh):
    delete the faces that join two regions that must move apart. The cut runs in the contact crease, hidden in
    the rest pose."""
    import bmesh, texmeshy
    A, deg = mesh_adjacency(ob)
    V = np.array([v.co for v in ob.data.vertices]); N = np.array([v.normal for v in ob.data.vertices])
    for _ in range(4): N = (A @ N) / deg[:, None]
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    reg = regions(V, N, B, A, deg).astype('<U6'); cut, _ = texmeshy.cutter_mask(V); reg[cut] = 'cutter'
    sh = np.minimum(np.linalg.norm(V - B['LeftUpperArm'][0], axis=1), np.linalg.norm(V - B['RightUpperArm'][0], axis=1))
    # the sleeve pressed on the back: stretch, never tear; the right arm glued to the flank below the armpit: cut
    near = (sh < 0.15) & ((V[:, 2] > APZ) | ((V[:, 0] > 0) & (not both_arms)))   # both_arms: the left too (remodel)
    me = ob.data; n = len(me.polygons)
    loops = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', loops)
    start = np.zeros(n, int); me.polygons.foreach_get('loop_start', start)
    tri = loops.reshape(-1, 3) if len(loops) == 3 * n else None
    dead = []
    for f in range(n):
        vs = tri[f] if tri is not None else [loops[start[f] + k] for k in range(me.polygons[f].loop_total)]
        r = {reg[v] for v in vs}
        if len(r) > 1:
            rl = list(r); nr = all(near[v] for v in vs)
            if not all(_compatible(x, y, nr) for x in rl for y in rl): dead.append(f)
    keys = list(LIMB) + ['cutter']
    at = me.attributes.new('region', 'INT', 'POINT'); at.data.foreach_set('value', [keys.index(r) for r in reg])
    me.attributes.new('patch', 'INT', 'POINT')               # 1 on the fill membranes
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[f] for f in dead], context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    # close each side of the cut (an arm moved off the back would show the inside): fill, refine, relax into a
    # smooth membrane, then UVs and region from the nearest rim vertex
    from scipy.spatial import cKDTree
    uv = bm.loops.layers.uv.active; rl = bm.verts.layers.int.get('region')
    for v in [v for v in bm.verts if sum(e.is_boundary for e in v.link_edges) > 2]:
        bmesh.utils.vert_separate(v, [e for e in v.link_edges if e.is_boundary])   # two rims pinched at one vertex: split them
    rimv = {e.verts[i] for e in bm.edges if e.is_boundary for i in (0, 1)}
    rim_uv = {}
    for v in rimv:
        for l in v.link_loops: rim_uv[v] = l[uv].uv.copy(); break
    img = next((n.image for m in me.materials if m and m.node_tree for n in m.node_tree.nodes
                if n.type == 'TEX_IMAGE' and n.image), None)
    if img is not None:
        tw, th = img.size; px = np.empty(tw * th * 4, np.float32); img.pixels.foreach_get(px)
        px = px.reshape(th, tw, 4)[..., :3]

    def flat_uv(ring, depth=4):
        """One UV for a whole patch: the colour nearest the median of the cloth a few edges outside the rim
        (the rim itself often carries the baked colour of the part that touched it)."""
        if img is None: return rim_uv[ring[0]]
        seen = set(ring); front = set(ring)
        for _ in range(depth):
            front = {e.other_vert(v) for v in front for e in v.link_edges} - seen; seen |= front
        U = np.array([l[uv].uv[:] for v in front for l in v.link_loops] or [rim_uv[ring[0]][:]])
        C = px[np.clip((U[:, 1] % 1) * th, 0, th - 1).astype(int), np.clip((U[:, 0] % 1) * tw, 0, tw - 1).astype(int)]
        sub = np.linspace(0, len(C) - 1, min(len(C), 600)).astype(int)        # the dominant colour (mode), not a
        dens = (np.linalg.norm(C[sub, None] - C[None, sub], axis=2) < 0.1).sum(1)   # blend of cloth, skin, stripe
        med = C[sub[dens.argmax()]]; k = np.argmin(np.linalg.norm(C - med, axis=1)); best = U[k].copy()
        if np.mean(np.linalg.norm(C - med, axis=1) < 0.12) < 0.75: return best   # mixed cloth/skin: no repaint
        near_rim = set(ring); f2 = set(ring)
        for _ in range(2):
            f2 = {e.other_vert(v) for v in f2 for e in v.link_edges} - near_rim; near_rim |= f2
        for v in near_rim:                                  # the contact's baked colour on the rim faces: repaint
            for l in v.link_loops:
                u = l[uv].uv
                c = px[min(th - 1, int((u[1] % 1) * th)), min(tw - 1, int((u[0] % 1) * tw))]
                if np.linalg.norm(c - med) > 0.12: l[uv].uv = best
        return best

    side_of = {i: {'armL': 1, 'armR': 2, 'cutter': 2}.get(k, 0) for i, k in enumerate(keys)}
    new = []
    left = {e for e in bm.edges if e.is_boundary}
    while left:                                             # walk each rim in the winding of its faces
        e0 = left.pop(); l0 = e0.link_loops[0]
        ring = [l0.vert]; v = l0.link_loop_next.vert; e = e0
        while v is not ring[0]:
            ring.append(v)
            nxt = [x for x in v.link_edges if x in left]
            if not nxt: break
            e = nxt[0]; left.discard(e); v = e.other_vert(v)
        if len(ring) >= 3 and v is ring[0]:
            # a slot open at one end (the cut runs out where arm and body may blend) walks both sides in one
            # rim: close each side on its own, never bridge the arm to the body
            side = [side_of[x[rl]] for x in ring]
            k = next((i for i in range(len(ring)) if side[i] != side[i - 1]), None)
            runs = [ring]
            if k is not None:
                ring = ring[k:] + ring[:k]; side = side[k:] + side[:k]; runs = [[ring[0]]]
                for x, a, b in zip(ring[1:], side[1:], side[:-1]):
                    if a != b: runs.append([])
                    runs[-1].append(x)
            for run in runs:
                if len(run) < 3: continue
                ring_uv = flat_uv(run)
                for x in run: rim_uv[x] = ring_uv
                try: new.append(bm.faces.new(list(reversed(run))))
                except ValueError as err: print('  rim fill failed', len(run), err)
        elif len(ring) > 2: print('  open rim', len(ring), tuple(round(c, 3) for c in ring[0].co))
    # bmesh ops may reallocate the elements (python refs die): track rim / new vertices with an int layer
    rim_l = list(rimv)
    RC = np.array([v.co[:] for v in rim_l]); RR = np.array([v[rl] for v in rim_l])
    RU = np.array([rim_uv.get(v, (0.0, 0.0))[:] for v in rim_l]); tree = cKDTree(RC)
    bm.verts.index_update(); rim_i = [v.index for v in rim_l]; new_i = []
    bm.faces.index_update(); new_i = [f.index for f in new]
    st = bm.verts.layers.int.new('fill_state'); rl = bm.verts.layers.int.get('region')
    pl = bm.verts.layers.int.get('patch')
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    for v in bm.verts: v[st] = 1
    for i in rim_i: bm.verts[i][st] = 2
    new = [bm.faces[i] for i in new_i]
    pk = bmesh.ops.poke(bm, faces=new)['verts']
    for v in pk: v[st] = 0                                   # a centre fan: no chord pinned between rim verts
    def patch_faces():
        return list({f for v in bm.verts if v[st] == 0 for f in v.link_faces})
    for _ in range(3):                                       # refine the spokes, keep the rim
        inner_e = list({e for f in patch_faces() for e in f.edges if not (e.verts[0][st] == 2 and e.verts[1][st] == 2)})
        g = bmesh.ops.subdivide_edges(bm, edges=inner_e, cuts=1, use_grid_fill=False)
        for v in g['geom_inner'] + g['geom_split']:
            if isinstance(v, bmesh.types.BMVert): v[st] = 0
        bmesh.ops.triangulate(bm, faces=[f for f in patch_faces() if len(f.verts) > 3])
    patch = patch_faces()
    vs = list({v for f in patch for v in f.verts}); ix = {v: i for i, v in enumerate(vs)}
    X = np.array([v.co[:] for v in vs]); free = np.array([v[st] == 0 for v in vs])
    E = np.array([(ix[e.verts[0]], ix[e.verts[1]]) for e in {e for f in patch for e in f.edges}])
    import scipy.sparse as sp
    Ad = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])),
                       shape=(len(vs), len(vs))).tocsr()
    dg = np.asarray(Ad.sum(1)).ravel()
    for _ in range(400):                                     # umbrella relax of the membrane, rim fixed
        X[free] = ((Ad @ X) / dg[:, None])[free]
    # each membrane vertex inherits region and UV from the nearest rim vertex of its own patch (graph distance:
    # the other side of the cut is millimetres away in space)
    from scipy.sparse.csgraph import dijkstra
    W_ = sp.coo_matrix((np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) + 1e-9, (E[:, 0], E[:, 1])),
                       shape=(len(vs), len(vs))).tocsr()
    srcs = np.flatnonzero(~free)
    _, _, src = dijkstra(W_, directed=False, indices=srcs, min_only=True, return_predecessors=True)
    src[~free] = np.flatnonzero(~free); src[src < 0] = srcs[0]
    rk = tree.query(X)[1]                                    # rim entries (exact for the rim vertices)
    R = RR[rk[src]]; VU = RU[rk[src]]
    # bulge the membrane onto the limb: radius from the region's nearest bone, harmonic from the rim
    keys = list(LIMB) + ['cutter']
    Q = X.copy(); rad = np.zeros(len(vs)); has = np.zeros(len(vs), bool)
    for r in set(R.tolist()):
        names = LIMB.get(keys[r]) or ()
        if not names: continue
        m = R == r; best = np.full(m.sum(), np.inf); bq = X[m].copy()
        for n in names:
            h, t = B[n][0], B[n][1]; ab = t - h
            tt = np.clip(((X[m] - h) @ ab) / (ab @ ab), 0, 1); q = h + tt[:, None] * ab
            d = np.linalg.norm(X[m] - q, axis=1); k = d < best; best[k] = d[k]; bq[k] = q[k]
        rad[m] = best; Q[m] = bq; has[m] = True
    for _ in range(200):
        rad[free] = ((Ad @ rad) / dg)[free]
    dv = X - Q; L = np.linalg.norm(dv, axis=1); ok = free & has & (L > 1e-6)
    X[ok] = Q[ok] + dv[ok] / L[ok, None] * rad[ok, None]
    for v, x, r in zip(vs, X, R):
        if v[st] == 0: v.co = x.tolist(); v[rl] = int(r); v[pl] = 1
    # soften the seam: the rim was a jagged line of deleted faces; relax it and two rings either side
    band = {v for v in bm.verts if v[st] == 2}
    for _ in range(2):
        band |= {e.other_vert(v) for v in list(band) for e in v.link_edges}
    band = list(band)
    for _ in range(8):
        P = [sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / max(1, len(v.link_edges)) for v in band]
        for v, q in zip(band, P): v.co = v.co * 0.5 + q * 0.5
    uv = bm.loops.layers.uv.active
    for f in patch:
        u = VU[next(ix[v] for v in f.verts if v[st] == 0)]
        for l in f.loops: l[uv].uv = u
        f.smooth = True
    bm.verts.layers.int.remove(st)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free(); me.update()
    return len(dead), len(new)


def allowed(V, reg, B, names):
    """Mask (verts x names): bones a vertex may take, from its region; blends kept round the shoulder and hip."""
    M = np.zeros((len(V), len(names)), bool); col = {n: i for i, n in enumerate(names)}
    body = [n for n in names if n in LIMB['body'] or n.endswith('Shoulder')]
    for side, s in (('Left', 'L'), ('Right', 'R')):
        armb = [n for n in names if n.startswith(side) and (any(k in n for k in ('Arm', 'Hand', 'Elbow', 'Weapon'))
                or any(f in n for f in FINGERS + ('Thumb',)))]
        legb = [n for n in names if n.startswith(side) and any(k in n for k in ('Leg', 'Knee', 'Foot', 'Toes'))]
        ra, rl = reg == f'arm{s}', reg == f'leg{s}'
        for n in armb + ['UpperChest', 'Chest', f'{side}Shoulder']: M[ra, col[n]] = True
        for n in legb + ['Hips', 'Spine']: M[rl, col[n]] = True
        rb = reg == 'body'
        near_sh = np.linalg.norm(V - B[f'{side}UpperArm'][0], axis=1) < 0.15
        for n in (f'{side}UpperArm', f'{side}UpperArmTwist'): M[rb & near_sh, col[n]] = True
        pelvis = V[:, 2] < -0.11
        for n in (f'{side}UpperLeg', f'{side}UpperLegTwist'): M[rb & pelvis, col[n]] = True
    for n in body: M[reg == 'body', col[n]] = True
    return M


def fix_weights(ob, B, Wh, names):
    """Heat weights (Wh over HEAT) -> full deform weights over `names`."""
    import texmeshy
    V = np.array([v.co for v in ob.data.vertices])
    W = np.zeros((len(V), len(names)), np.float32); col = {n: i for i, n in enumerate(names)}
    for j, n in enumerate(HEAT): W[:, col[n]] = Wh[:, j]
    A, deg = mesh_adjacency(ob)

    def smooth(M, it, mask=None):
        for _ in range(it):
            S = (A @ M) / deg[:, None]
            M = S if mask is None else np.where(mask[:, None], S, M)
        return M

    ri = np.zeros(len(V), int); ob.data.attributes['region'].data.foreach_get('value', ri)   # from separate()
    keys = np.array(list(LIMB) + ['armR'])                 # the cutter belongs to the right arm
    reg = keys[ri]; M = allowed(V, reg, B, names)
    W = W * M
    RAD = {'Neck': 0.13, 'UpperChest': 0.17, 'Chest': 0.18, 'Spine': 0.18, 'Hips': 0.2, 'Shoulder': 0.11,
           'UpperArm': 0.09, 'LowerArm': 0.08, 'Hand': 0.08, 'UpperLeg': 0.12, 'LowerLeg': 0.10, 'Foot': 0.09,
           'Toes': 0.08}                                    # heat leaks (a shoulder weight on the face): cut it
    for n in HEAT:
        r = RAD.get(n) or next((v for k, v in RAD.items() if n.endswith(k) and k not in ('Chest',)), None)
        if r: W[seg(V, B[n][0], B[n][1])[0] > r, col[n]] = 0
    W = smooth(W, 2) * M                                    # heat + interpolation noise, never across regions
    # shoulders: the sleeve folds over the shirt; a wide blend moves both sides of the fold together
    dsh = np.minimum(*[np.linalg.norm(V - B[f'{sd}UpperArm'][0], axis=1) for sd in ('Left', 'Right')])
    W = smooth(W, 50, dsh < 0.13) * M
    # the fill membranes were inside the sculpt (heat there came from the part that touched): weights are the
    # harmonic blend of their rim
    pa = np.zeros(len(V), int); ob.data.attributes['patch'].data.foreach_get('value', pa); pa = pa > 0
    if pa.any():
        W[pa] = 0; W = smooth(W, 400, pa) * M
    lost = W.sum(1) < 1e-4                                  # heat gave this region nothing: nearest allowed bone
    if lost.any():
        Dn = np.stack([seg(V[lost], B[n][0], B[n][1])[0] for n in names], 1)
        Dn[~M[lost]] = np.inf; W[np.nonzero(lost)[0], Dn.argmin(1)] = 1.0
    for side in ('Left', 'Right'):
        s = side[0]
        # fingers: inside the hand's share, by distance to each phalanx (narrow kernels: the grooves separate them)
        hand = W[:, col[f'{side}Hand']].copy()
        hr = hand > 1e-3
        P = V[hr]
        fn = [n for n in names if n.startswith(side) and any(f in n for f in FINGERS + ('Thumb',))]
        D = np.stack([seg(P, B[n][0], B[n][1])[0] for n in fn], 1)
        dh, th = seg(P, B[f'{side}Hand'][0], B[f'{side}Hand'][1])
        sig = 0.0065
        K = np.exp(-(D / sig) ** 2)
        # proximal phalanges fade into the palm towards their knuckle (the hand bone keeps the back of the hand)
        for j, n in enumerate(fn):
            if n.endswith(('Proximal', 'Metacarpal')):
                t = proj(P, B[n][0], B[n][1]); K[:, j] *= smoothstep(-0.25, 0.35, t)
        Kh = np.exp(-(dh / 0.012) ** 2) * 0.6 + 1e-6
        tot = K.sum(1) + Kh
        share = hand[hr]
        for j, n in enumerate(fn): W[np.nonzero(hr)[0], col[n]] = share * K[:, j] / tot
        W[np.nonzero(hr)[0], col[f'{side}Hand']] = share * Kh / tot
        # twist splits
        for par, tw, lo, hi, prox in ((f'{side}UpperArm', f'{side}UpperArmTwist', 0.15, 0.65, True),
                                      (f'{side}LowerArm', f'{side}LowerArmTwist', 0.25, 0.95, False),
                                      (f'{side}UpperLeg', f'{side}UpperLegTwist', 0.15, 0.65, True)):
            t = proj(V, B[par][0], B[par][1]); f = smoothstep(lo, hi, t)
            f = 1 - f if prox else f
            w = W[:, col[par]].copy(); W[:, col[tw]] = w * f; W[:, col[par]] = w * (1 - f)
        # joint helpers: a band round the knee and the elbow takes a share from both sides of the joint
        for hl, up, lo_, upt in ((f'{side}KneeHelper', f'{side}UpperLeg', f'{side}LowerLeg', f'{side}UpperLegTwist'),
                                 (f'{side}ElbowHelper', f'{side}UpperArm', f'{side}LowerArm', f'{side}LowerArmTwist')):
            c = B[hl][0]; ax = _n(B[lo_][1] - B[lo_][0])
            band = np.exp(-(((V - c) @ ax) / 0.016) ** 2) * 0.55
            near = np.linalg.norm(V - c, axis=1) < 0.075
            for src in (up, lo_):
                take = W[:, col[src]] * band * near; W[:, col[src]] -= take; W[:, col[hl]] += take
    # below the armpit the flank follows the chest, not the raised arm (the right arm was cut off it in separate)
    fade = np.where((reg == 'body') & (V[:, 0] < 0), smoothstep(APZ - 0.045, APZ + 0.01, V[:, 2]), 1.0)
    for n in ('RightUpperArm', 'RightUpperArmTwist'): W[:, col[n]] *= fade
    # the cutter: rigid on the weapon socket
    # (by region 'cutter', not by geometry: the fill patches on the thigh lie inside its box)
    cut = ri == len(LIMB)
    W[cut] = 0; W[cut, col['RightWeapon']] = 1
    # hands smoothed once more (finger seams), the cutter kept rigid
    hands = (W[:, [col[n] for n in names if 'Hand' in n or any(f in n for f in FINGERS + ('Thumb',))]].sum(1) > 0.01) & ~cut
    W = smooth(W, 2, hands); W[~cut] *= M[~cut]
    lost = W.sum(1) < 1e-4
    if lost.any():
        Dn = np.stack([seg(V[lost], B[n][0], B[n][1])[0] for n in names], 1)
        Dn[~M[lost]] = np.inf; W[np.nonzero(lost)[0], Dn.argmin(1)] = 1.0
    # at most 4 influences, normalised
    o = np.argsort(-W, 1); W[np.arange(len(W))[:, None], o[:, 4:]] = 0
    W[W < 0.01] = 0
    s_ = W.sum(1, keepdims=True); bad = s_[:, 0] == 0
    W = W / np.where(s_ == 0, 1, s_)
    return W, int(bad.sum()), int(cut.sum()), {k: int((reg == k).sum()) for k in LIMB}


def write_groups(ob, W, names):
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    for j, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        nz = np.nonzero(W[:, j])[0]
        if not len(nz): continue
        q = np.round(W[nz, j] * 1000).astype(int)           # group the adds by weight (1/1000 steps)
        o = np.argsort(q); q, nz = q[o], nz[o]
        cuts = np.nonzero(np.diff(q))[0] + 1
        for qq, ii in zip(np.split(q, cuts), np.split(nz, cuts)):
            g.add(ii.tolist(), float(qq[0]) / 1000, 'REPLACE')


def bind(ob, ao):
    ob.parent = ao
    m = ob.modifiers.new('MegaRig', 'ARMATURE'); m.object = ao; m.use_deform_preserve_volume = False
    return m


def aim(ao, name, target):
    """Turn a pose bone (head fixed) so it points along `target` (armature space), with the smallest rotation."""
    import bpy
    from mathutils import Vector, Matrix
    bpy.context.view_layer.update()
    pb = ao.pose.bones[name]
    q = (pb.tail - pb.head).normalized().rotation_difference(Vector(target).normalized())
    M = pb.matrix.copy(); T = Matrix.Translation(M.translation)
    pb.matrix = T @ q.to_matrix().to_4x4() @ T.inverted() @ M


def symmetric_rest(ob, ao):
    """Turn the left clavicle, arm, leg and foot to mirror the right ones, bake that into the mesh, make it rest."""
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='POSE')
    for b in ('Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes'):
        r = ao.data.bones['Right' + b]; d = (r.tail_local - r.head_local)
        aim(ao, 'Left' + b, (-d.x, d.y, d.z))
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[0].name)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bind(ob, ao)



def _widget(name, kind, size=1.0):
    """Control shapes (hidden helper meshes): circle, box, diamond."""
    import bpy, bmesh
    me = bpy.data.meshes.new('WGT_' + name); bm = bmesh.new()
    if kind == 'circle':
        vs = [bm.verts.new((size * math.cos(a), 0, size * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
        for i in range(len(vs)): bm.edges.new((vs[i], vs[(i + 1) % len(vs)]))
    elif kind == 'box':
        bmesh.ops.create_cube(bm, size=size)
        for f in list(bm.faces): bm.faces.remove(f)
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)
        for f in list(bm.faces): bm.faces.remove(f)
    bm.to_mesh(me); ob = bpy.data.objects.new('WGT_' + name, me)
    col = bpy.data.collections.get('Widgets') or bpy.data.collections.new('Widgets')
    if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    col.objects.link(ob); col.hide_render = True; col.hide_viewport = True
    return ob


def _driver(owner, path, ao, prop, expr='v'):
    fc = owner.driver_add(path); d = fc.driver; d.type = 'SCRIPTED'; d.expression = expr
    v = d.variables.new(); v.name = 'v'; v.type = 'SINGLE_PROP'
    v.targets[0].id = ao; v.targets[0].data_path = f'pose.bones["Root"]["{prop}"]'
    return fc


def _best_pole(ao, bone, con, ctrl):
    """Pole angle that makes the joint bend straight at its pole: pull the IK control towards the chain root so
    the chain folds, and keep the angle whose knee (elbow) lands in the plane of the pole, on its side."""
    import bpy
    from mathutils import Vector
    pc = ao.pose.bones[ctrl]; low = ao.pose.bones[bone]; up = low.parent
    root = up.bone.head_local; tgt = low.bone.tail_local
    pc.location = pc.bone.matrix_local.to_3x3().inverted() @ ((root - tgt) * 0.25)
    pole = ao.data.bones[con.pole_subtarget].head_local
    best = None
    for a in list(range(-180, 180, 4)):
        con.pole_angle = math.radians(a); bpy.context.view_layer.update()
        j = low.head; d = (j - root); line = (low.tail - root).normalized()
        off = d - line * d.dot(line); want = (pole - root); want = want - line * want.dot(line)
        err = 1 - off.normalized().dot(want.normalized())
        if best is None or err < best[0]: best = (err, a)
    for a in np.arange(best[1] - 4, best[1] + 4, 0.25):
        con.pole_angle = math.radians(a); bpy.context.view_layer.update()
        j = low.head; d = (j - root); line = (low.tail - root).normalized()
        off = d - line * d.dot(line); want = (pole - root); want = want - line * want.dot(line)
        err = 1 - off.normalized().dot(want.normalized())
        if err < best[0]: best = (err, a)
    con.pole_angle = math.radians(best[1]); pc.location = (0, 0, 0); bpy.context.view_layer.update()
    return best


def _bend_sign(ao, bone, want):
    """Sign of a local X rotation of `bone` that moves its tail along `want` (armature space)."""
    import bpy
    from mathutils import Vector, Quaternion
    pb = ao.pose.bones[bone]; pb.rotation_mode = 'QUATERNION'
    t0 = pb.tail.copy(); pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(20)); bpy.context.view_layer.update()
    s = 1 if (pb.tail - t0).dot(Vector(want)) > 0 else -1
    pb.rotation_quaternion = Quaternion(); bpy.context.view_layer.update()
    return s


LIMITS = {   # bone: (x range, y range, z range) in degrees, local axes (X = bend), signs fixed below for hinges
    'Spine': ((-35, 45), (-30, 30), (-25, 25)), 'Chest': ((-30, 35), (-30, 30), (-25, 25)),
    'UpperChest': ((-20, 25), (-25, 25), (-20, 20)), 'Neck': ((-40, 45), (-50, 50), (-30, 30)),
    'Head': ((-35, 35), (-45, 45), (-30, 30)), 'Hips': ((-60, 60), (-60, 60), (-45, 45)),
}


def controls(ao):
    """Control rig on the rest pose: IK legs with reverse foot, IK/FK arms, poles, twist and helper drivers,
    rotation limits, bone collections, widgets. Root custom properties ik_leg_L/R, ik_arm_L/R switch IK/FK."""
    import bpy
    from mathutils import Vector
    arm = ao.data
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    E = arm.edit_bones
    new = []

    def bone(name, h, t, par, roll_from=None):
        e = E.new(name); e.head = Vector(h); e.tail = Vector(t); e.use_deform = False
        if par: e.parent = E[par]
        if roll_from: e.roll = E[roll_from].roll
        new.append(name); return e
    for side in ('Left', 'Right'):
        an = E[f'{side}Foot'].head.copy(); ball = E[f'{side}Foot'].tail.copy(); toe = E[f'{side}Toes'].tail.copy()
        fwd = (ball - an); fwd.z = 0; fwd.normalize()
        heel = an - fwd * 0.05; heel.z = -0.5; toe_f = toe.copy(); toe_f.z = -0.5
        ball_f = ball.copy()
        floor = an.copy(); floor.z = -0.5
        bone(f'IK_Foot{side}', floor, floor + fwd * 0.10, 'Root')
        bone(f'RevHeel{side}', heel, heel + fwd * 0.03, f'IK_Foot{side}')
        bone(f'RevToe{side}', toe_f, toe_f - fwd * 0.03, f'RevHeel{side}')
        bone(f'RevBall{side}', ball_f, an, f'RevToe{side}')
        bone(f'MCH_LegTarget{side}', an, an + fwd * 0.03, f'RevBall{side}')
        bone(f'MCH_Foot{side}', an, ball, f'RevBall{side}', f'{side}Foot')
        bone(f'MCH_Toes{side}', ball, toe, f'RevToe{side}', f'{side}Toes')
        kn = E[f'{side}LowerLeg'].head.copy()               # knee pole over the toes (the feet turn out a little)
        bone(f'PoleKnee{side}', kn + fwd * 0.25, kn + fwd * 0.28, f'IK_Foot{side}')
        wr = E[f'{side}Hand'].head.copy(); el = E[f'{side}LowerArm'].head.copy()
        e = bone(f'IK_Hand{side}', wr, E[f'{side}Hand'].tail.copy(), 'Root', f'{side}Hand')
        bone(f'PoleElbow{side}', el + Vector((0, 0.25, 0)), el + Vector((0, 0.28, 0)), 'Root')
    bpy.ops.object.mode_set(mode='POSE')
    P = ao.pose.bones
    sign = {(sd, b): _bend_sign(ao, f'{sd}{b}', w) for sd in ('Left', 'Right')
            for b, w in (('LowerLeg', (0, 1, 0)), ('LowerArm', (0, -1, 0)))}
    root = P['Root']
    for side, s in (('Left', 'L'), ('Right', 'R')):
        root[f'ik_leg_{s}'] = 1.0; root[f'ik_arm_{s}'] = 0.0
        for k in (f'ik_leg_{s}', f'ik_arm_{s}'):
            ui = root.id_properties_ui(k); ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)
    for side, s in (('Left', 'L'), ('Right', 'R')):
        # legs
        c = P[f'{side}LowerLeg'].constraints.new('IK'); c.target = ao; c.subtarget = f'MCH_LegTarget{side}'
        c.pole_target = ao; c.pole_subtarget = f'PoleKnee{side}'; c.chain_count = 2; c.use_stretch = False
        _best_pole(ao, f'{side}LowerLeg', c, f'IK_Foot{side}'); _driver(c, 'influence', ao, f'ik_leg_{s}')
        for b, src in ((f'{side}Foot', f'MCH_Foot{side}'), (f'{side}Toes', f'MCH_Toes{side}')):
            c2 = P[b].constraints.new('COPY_ROTATION'); c2.target = ao; c2.subtarget = src
            _driver(c2, 'influence', ao, f'ik_leg_{s}')
        # arms
        c = P[f'{side}LowerArm'].constraints.new('IK'); c.target = ao; c.subtarget = f'IK_Hand{side}'
        c.pole_target = ao; c.pole_subtarget = f'PoleElbow{side}'; c.chain_count = 2; c.use_stretch = False
        _best_pole(ao, f'{side}LowerArm', c, f'IK_Hand{side}'); _driver(c, 'influence', ao, f'ik_arm_{s}')
        c2 = P[f'{side}Hand'].constraints.new('COPY_ROTATION'); c2.target = ao; c2.subtarget = f'IK_Hand{side}'
        _driver(c2, 'influence', ao, f'ik_arm_{s}')
        # hinges: knee and elbow bend only on X, within human range
        for b, rng in ((f'{side}LowerLeg', 150), (f'{side}LowerArm', 145)):
            sg = sign[(side, b[len(side):])]; pb = P[b]
            pb.lock_ik_y = pb.lock_ik_z = True; pb.use_ik_limit_x = True
            pb.ik_min_x, pb.ik_max_x = (math.radians(0), math.radians(rng)) if sg > 0 else (math.radians(-rng), 0)
            L = pb.constraints.new('LIMIT_ROTATION'); L.owner_space = 'LOCAL'
            L.use_limit_x = L.use_limit_y = L.use_limit_z = True
            L.min_x, L.max_x = pb.ik_min_x, pb.ik_max_x
            L.min_y, L.max_y = (math.radians(-10), math.radians(10)) if 'Leg' in b else (math.radians(-90), math.radians(90))
            L.min_z = L.max_z = 0.0
            pb.constraints.move(len(pb.constraints) - 1, 0)        # limit FK first, IK on top
        # twist bones: swing-only (track the joint below, keep the parent's roll), so the twist fades along the limb
        for tw, tgt in ((f'{side}UpperArmTwist', f'{side}UpperArm'), (f'{side}UpperLegTwist', f'{side}UpperLeg')):
            c = P[tw].constraints.new('COPY_LOCATION'); c.target = ao; c.subtarget = tgt
            c = P[tw].constraints.new('DAMPED_TRACK'); c.target = ao; c.subtarget = tgt; c.head_tail = 1.0
        # forearm twist: the hand's twist about the forearm (swing-twist decomposition), at the wrist
        pb = P[f'{side}LowerArmTwist']; pb.rotation_mode = 'YXZ'
        fc = pb.driver_add('rotation_euler', 1); d = fc.driver; d.type = 'AVERAGE'
        v = d.variables.new(); v.type = 'TRANSFORMS'; v.targets[0].id = ao; v.targets[0].bone_target = f'{side}Hand'
        v.targets[0].transform_type = 'ROT_Y'; v.targets[0].rotation_mode = 'SWING_TWIST_Y'
        v.targets[0].transform_space = 'LOCAL_SPACE'
        # joint helpers: half the bend
        for hl, src in ((f'{side}KneeHelper', f'{side}LowerLeg'), (f'{side}ElbowHelper', f'{side}LowerArm')):
            c = P[hl].constraints.new('COPY_ROTATION'); c.target = ao; c.subtarget = src
            c.owner_space = c.target_space = 'LOCAL'; c.influence = 0.5
    for b, (rx, ry, rz) in LIMITS.items():
        L = P[b].constraints.new('LIMIT_ROTATION'); L.owner_space = 'LOCAL'
        L.use_limit_x = L.use_limit_y = L.use_limit_z = True
        L.min_x, L.max_x = map(math.radians, rx); L.min_y, L.max_y = map(math.radians, ry); L.min_z, L.max_z = map(math.radians, rz)
    # collections, colours, shapes
    cols = {k: arm.collections.new(k) for k in ('Deform', 'Fingers', 'Controls', 'IK', 'MCH')}
    for b in arm.bones:
        n = b.name
        if n.startswith('MCH_'): cols['MCH'].assign(b)
        elif n.startswith(('IK_', 'Pole', 'Rev')): cols['IK'].assign(b)
        elif any(f in n for f in FINGERS + ('Thumb',)): cols['Fingers'].assign(b)
        elif b.use_deform: cols['Deform'].assign(b)
        else: cols['Controls'].assign(b)
    cols['MCH'].is_visible = False
    wc, wb, wd = _widget('circle', 'circle', 1.0), _widget('box', 'box', 1.0), _widget('diamond', 'diamond', 1.0)
    for pb in P:
        n = pb.name
        if n.startswith('IK_Foot'): pb.custom_shape = wb; pb.custom_shape_scale_xyz = (0.6, 1.4, 0.15)
        elif n.startswith('IK_Hand'): pb.custom_shape = wb; pb.custom_shape_scale_xyz = (0.8, 1.0, 0.8)
        elif n.startswith('Pole'): pb.custom_shape = wd; pb.custom_shape_scale_xyz = (0.5, 0.5, 0.5)
        elif n.startswith('Rev'): pb.custom_shape = wd; pb.custom_shape_scale_xyz = (0.4, 0.4, 0.4)
        elif n in ('Root',): pb.custom_shape = wc; pb.custom_shape_scale_xyz = (2.0, 2.0, 2.0)
        if n.startswith(('IK_', 'Pole', 'Rev')): pb.color.palette = 'THEME01' if 'Right' in n else 'THEME04'
    bpy.ops.object.mode_set(mode='OBJECT')
    return new



def wrot(ao, name, axis, deg):
    """Quaternion for a pose bone turning `deg` about a world axis (rest frame)."""
    from mathutils import Vector, Quaternion
    pb = ao.pose.bones[name]
    ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
    return Quaternion(ax.normalized(), math.radians(deg))


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)            # world axes: forward is -Y, the character's left is +X
# range-of-motion test, one pose per frame (degrees about world axes, rest frame; legs FK unless 'ik')
# signs: + about X tips a hanging limb backwards (+Y), so a forward swing is negative
ROM = [
    ('riposo', {}),
    ('braccia avanti', {'LeftUpperArm': [(X, -85)], 'RightUpperArm': [(X, -85)],
                        'LeftShoulder': [(X, -8)], 'RightShoulder': [(X, -8)]}),
    ('braccia aperte', {'LeftUpperArm': [(Y, -75)], 'RightUpperArm': [(Y, 75)],
                        'LeftShoulder': [(Y, -10)], 'RightShoulder': [(Y, 10)]}),
    ('gomiti piegati', {'LeftUpperArm': [(X, -20)], 'RightUpperArm': [(X, -20)],
                        'LeftLowerArm': [(X, -115)], 'RightLowerArm': [(X, -115)]}),
    ('polsi e torsione', {'LeftLowerArm': [(X, -80)], 'RightLowerArm': [(X, -80)],
                          'LeftHand': [(Z, 70), (X, -25)], 'RightHand': [(Z, -70), (X, -25)]}),
    ('accovacciato', {'ik': 1, 'hips_loc': (0, 0.012, -0.075), 'Hips': [(X, -12)], 'Spine': [(X, -14)], 'Chest': [(X, -10)],
                      'Head': [(X, 18)], 'LeftUpperArm': [(X, -45)], 'RightUpperArm': [(X, -45)],
                      'LeftLowerArm': [(X, -40)], 'RightLowerArm': [(X, -40)]}),
    ('busto ruotato', {'Spine': [(Z, 18), (Y, 6)], 'Chest': [(Z, 15), (Y, 5)], 'UpperChest': [(Z, 8)],
                       'Neck': [(Z, -10)], 'LeftUpperArm': [(X, 25)], 'RightUpperArm': [(X, -35)]}),
    ('testa', {'Neck': [(Z, 25), (X, 10)], 'Head': [(Z, 20), (Y, -15), (X, 10)]}),
    ('affondo', {'RightUpperLeg': [(X, -55)], 'RightLowerLeg': [(X, 70)], 'RightFoot': [(X, -15)],
                 'LeftUpperLeg': [(X, 25)], 'LeftLowerLeg': [(X, 25)], 'LeftFoot': [(X, 20)], 'LeftToes': [(X, -30)],
                 'hips_loc': (0, 0.02, -0.04), 'LeftUpperArm': [(X, -40)], 'RightUpperArm': [(X, 35)]}),
    ('fendente', {'RightShoulder': [(Y, 12)], 'RightUpperArm': [(X, -150)], 'RightLowerArm': [(X, -70)],
                  'RightHand': [(X, -30)], 'Chest': [(Z, -12)], 'Spine': [(Z, -8), (X, 6)],
                  'LeftUpperArm': [(X, -30), (Y, -20)], 'LeftLowerArm': [(X, -60)]}),
    ('ginocchio alto', {'RightUpperLeg': [(X, -90)], 'RightLowerLeg': [(X, 95)], 'RightFoot': [(X, 10)],
                        'Spine': [(X, 4)], 'LeftUpperArm': [(X, -45)], 'RightUpperArm': [(X, 30)],
                        'LeftLowerArm': [(X, -50)], 'RightLowerArm': [(X, -40)]}),
    ('mani aperte', {'fingers': -25, 'LeftLowerArm': [(X, -70)], 'RightLowerArm': [(X, -70)]}),
]


def rom(ao):
    """Keys each ROM pose on its own frame (action 'ROM')."""
    import bpy
    from mathutils import Quaternion
    act = bpy.data.actions.new('ROM'); ao.animation_data_create(); ao.animation_data.action = act
    fk = [pb for pb in ao.pose.bones if ao.data.bones[pb.name].use_deform and not pb.name.endswith(('Twist', 'Helper'))]
    root = ao.pose.bones['Root']
    for f, (label, pose) in enumerate(ROM):
        for pb in fk:
            q = Quaternion()
            for axis, deg in pose.get(pb.name, []): q = wrot(ao, pb.name, axis, deg) @ q
            if pose.get('fingers') and any(k in pb.name for k in FINGERS + ('Thumb',)):
                q = Quaternion((1, 0, 0), math.radians(pose['fingers'] * (1.0 if 'Proximal' in pb.name else 0.6))) @ q
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f)
        h = ao.pose.bones['Hips']; h.location = (0, 0, 0)
        if 'hips_loc' in pose:      # world offset -> Hips local
            from mathutils import Vector
            h.location = h.bone.matrix_local.to_3x3().inverted() @ Vector(pose['hips_loc'])
        h.keyframe_insert('location', frame=f)
        ik = float(pose.get('ik', 0))
        for s in 'LR':
            root[f'ik_leg_{s}'] = ik; root.keyframe_insert(f'["ik_leg_{s}"]', frame=f)
    for fc in act.fcurves if hasattr(act, 'fcurves') else []:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, len(ROM) - 1
    bpy.context.scene.render.fps = 12
    return act


def build(inp, prefix, proxy):
    import bpy
    t0 = __import__('time').time()
    ob = load(inp)
    B = bones()
    whole = ob.copy(); whole.data = ob.data.copy()          # heat needs the closed sculpt
    print('fused faces cut', separate(ob, B))
    ao = armature(B)
    Wh, empty = heat_weights(ob, ao, proxy, whole)
    bpy.data.objects.remove(whole)
    print(f'heat done ({empty} proxy verts unweighted) {__import__("time").time() - t0:.0f}s')
    names = [n for n in B if n != 'Root']
    W, bad, ncut, rc = fix_weights(ob, B, Wh, names)
    print(f'weights: {bad} verts empty, {ncut} cutter verts rigid, regions {rc}')
    write_groups(ob, W, names)
    bind(ob, ao)
    symmetric_rest(ob, ao)
    controls(ao)
    rom(ao)
    bpy.context.scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(prefix + '.blend'))
    for o in bpy.context.scene.objects: o.select_set(False)   # widgets are hidden: the operator would skip them
    ob.select_set(True); ao.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(prefix + '.glb'), export_format='GLB', export_yup=True,
                              export_skins=True, export_def_bones=True, export_animations=True,
                              export_force_sampling=True, export_frame_range=False, use_selection=True)
    print(f'done {__import__("time").time() - t0:.0f}s')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp', nargs='?'); ap.add_argument('out', nargs='?')
    ap.add_argument('--bones'); ap.add_argument('--proxy', type=int, default=50000)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    if a.bones:
        json.dump({k: [h.tolist(), t.tolist()] for k, (h, t, p) in bones().items()}, open(a.bones, 'w'), indent=0)
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    build(a.inp, a.out, a.proxy)


if __name__ == '__main__':
    main()
