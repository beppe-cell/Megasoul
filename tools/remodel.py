"""Remodel the painted Meshy player into a clean, symmetric A-pose mesh for rigging.

    /opt/bpyenv/bin/python tools/remodel.py pose art/3d/player/player-paint.glb OUT.blend [--angle 45]

Stage `pose` (works on the painted sculpt, before any rig):
1. cut the parts Meshy fused where they only touch (arms on the flank, fist and cutter on the thigh) and close
   each side (rigpro.separate);
2. bring the left clavicle forward to mirror the right one (the left arm hung behind the back);
3. turn each arm about its shoulder into an A-pose (upper arm `--angle` degrees from the body, the sculpt's
   elbow bend kept, forearm forward);
4. turn the left thigh, shin and foot to mirror the right leg (it stood back and turned out).

Each part moves rigidly; vertices blend only near the moving joint (shoulder, hip, knee, ankle), with weights
smoothed over the surface, so no seam opens. The cutter stays in the right fist and moves with it.
Coordinates: Blender, z up, front -y, the character's right x < 0, 1 unit tall, feet at z -0.5.
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigpro
from rigpro import J, smoothstep

MIRROR = np.array([-1.0, 1.0, 1.0])


def _n(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def frame(d, ref):
    """Orthonormal frame (columns): x along d, z toward ref (made orthogonal)."""
    x = _n(d); z = np.asarray(ref, float) - (np.dot(ref, x)) * x; z = _n(z); y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def align(d0, r0, d1, r1):
    """Rotation taking direction d0 to d1, and the plane (d0, r0) to the plane (d1, r1)."""
    return frame(d1, r1) @ frame(d0, r0).T


def min_rot(a, b):
    """Smallest rotation taking direction a to b."""
    a, b = _n(a), _n(b); v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def rigid(R, pivot):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = pivot - R @ pivot; return M


def apply(M, p):
    return p @ M[:3, :3].T + M[:3, 3]


def seg_t(P, a, b):
    """Distance to segment ab and the unclamped parameter along it."""
    ab = b - a; t = ((P - a) @ ab) / (ab @ ab)
    q = a + np.clip(t, 0, 1)[:, None] * ab
    return np.linalg.norm(P - q, axis=1), t


def smooth_field(w, A, deg, free, it):
    """Smooth a per-vertex scalar over the mesh, only where `free` (the rest is held)."""
    for _ in range(it):
        w = np.where(free, (A @ w) / deg, w)
    return w


def pose_targets(angle):
    """Joint frames of the A-pose: per side, rotations and pivots for clavicle, arm, thigh, shin, foot."""
    a = math.radians(angle); T = {}
    sh_R, el_R, wr_R = J['sh_R'], J['el_R'], J['wr_R']
    up_R = _n((-math.sin(a), -0.06, -math.cos(a)))                    # upper arm, slightly forward
    fwd = np.array([0, -1.0, 0]); fwd = _n(fwd - (fwd @ up_R) * up_R)
    for s, sx in (('R', -1), ('L', 1)):
        clav, sh, el, wr = J[f'clav_{s}'], J[f'sh_{s}'], J[f'el_{s}'], J[f'wr_{s}']
        if s == 'L':                                                   # clavicle: shoulder to the mirror of the right
            Rc = min_rot(sh - clav, (J['sh_R'] - J['clav_R']) * MIRROR)
        else:
            Rc = np.eye(3)
        Mc = rigid(Rc, clav)
        sh1, el1, wr1 = apply(Mc, sh), apply(Mc, el), apply(Mc, wr)
        up = up_R * (MIRROR if s == 'L' else 1); fw = fwd * (MIRROR if s == 'L' else 1)
        Ru = align(el1 - sh1, wr1 - el1, up, fw)                       # bend plane: forearm forward
        Mu = rigid(Ru, sh1) @ Mc
        T[s] = dict(Mc=Mc, Mu=Mu, sh=sh, el=el, wr=wr, clav=clav)
    # left leg mirrors the right one, segment by segment (frames: segment + the next one, foot with up)
    hipR, knR, anR, toeR = J['hip_R'], J['kn_R'], J['an_R'], J['toe_R']
    hip, kn, an, toe = J['hip_L'], J['kn_L'], J['an_L'], J['toe_L']
    m = MIRROR
    Rt = align(kn - hip, an - kn, (knR - hipR) * m, (anR - knR) * m)
    Mt = rigid(Rt, hip)
    kn1, an1, toe1 = apply(Mt, kn), apply(Mt, an), apply(Mt, toe)
    Rs = align(an1 - kn1, toe1 - an1, (anR - knR) * m, (toeR - anR) * m)
    Ms = rigid(Rs, kn1) @ Mt
    an2, toe2 = apply(Ms, an), apply(Ms, toe)
    Rf = align(toe2 - an2, (0, 0, 1), (toeR - anR) * m, (0, 0, 1))
    Mf = rigid(Rf, an2) @ Ms
    T['leg'] = dict(Mt=Mt, Ms=Ms, Mf=Mf, hip=hip, kn=kn, an=an, toe=toe, ball=J['ball_L'])
    return T


def pose_weights(V, reg, A, deg, T):
    """Per-vertex blend weights for each moving part (lists of (matrix, weight))."""
    parts = []
    for s, side_reg, sx in (('R', ('armR', 'cutter'), -1), ('L', ('armL',), 1)):
        t = T[s]; sh = t['sh']; du = _n(t['el'] - sh)
        arm = np.isin(reg, side_reg)
        side = (V[:, 0] * sx > 0.02)
        d_sh = np.linalg.norm(V - sh, axis=1)
        ax = (V - sh) @ du
        # upper arm weight: 1 on the arm past the shoulder cap, fading over the shoulder onto the body
        wu = np.zeros(len(V))
        wu[arm] = smoothstep(-0.04, 0.03, ax[arm])
        held = (arm & (ax > 0.03)) | ~side | (d_sh > 0.13) | (~arm & (d_sh > 0.10))
        wu = smooth_field(wu, A, deg, ~held, 120)
        wu = np.clip(wu, 0, 1)
        parts.append((t['Mu'], wu))
        if s == 'L':                                                   # clavicle: the shoulder block, fading out
            wc = np.where(side, 1 - smoothstep(0.06, 0.17, d_sh), 0.0)
            wc = smooth_field(wc, A, deg, side & (d_sh > 0.04) & (d_sh < 0.2), 60)
            wc = np.clip(wc - wu, 0, 1)
            parts.append((t['Mc'], wc))
    # left leg: thigh, shin, foot along the chain; the buttock blends onto the thigh
    L = T['leg']; leg = reg == 'legL'
    hip, kn, an = L['hip'], L['kn'], L['an']
    w_shin = np.where(leg, smoothstep(-0.015, 0.015, (V - kn) @ _n(an - kn)), 0.0)
    w_foot = np.where(leg, smoothstep(-0.012, 0.012, an[2] - 0.012 - V[:, 2]) *
                      (np.linalg.norm(V[:, :2] - an[:2], axis=1) < 0.09), 0.0)
    w_leg = np.zeros(len(V)); w_leg[leg] = 1
    d_hip = np.linalg.norm(V - hip, axis=1)
    held = leg & ((V - hip) @ _n(kn - hip) > 0.04) | (V[:, 0] < 0.0) | (V[:, 2] > -0.08) | (~leg & (d_hip > 0.12))
    w_leg = np.clip(smooth_field(w_leg, A, deg, ~held, 120), 0, 1)
    w_foot = np.minimum(w_foot, w_leg); w_shin = np.clip(np.minimum(w_shin, w_leg) - w_foot, 0, 1)
    w_thigh = np.clip(w_leg - w_shin - w_foot, 0, 1)
    parts += [(L['Mt'], w_thigh), (L['Ms'], w_shin), (L['Mf'], w_foot)]
    return parts


def pose(inp, out, angle):
    import bpy
    ob = rigpro.load(inp); B = rigpro.bones()
    print('cut fused contacts', rigpro.separate(ob, B, both_arms=True))
    me = ob.data
    V = np.array([v.co for v in me.vertices])
    ri = np.zeros(len(V), int); me.attributes['region'].data.foreach_get('value', ri)
    reg = np.array(list(rigpro.LIMB) + ['cutter'])[ri]
    A, deg = rigpro.mesh_adjacency(ob)
    T = pose_targets(angle)
    parts = pose_weights(V, reg, A, deg, T)
    wsum = sum(w for _, w in parts)
    over = wsum > 1
    P = V * np.clip(1 - wsum, 0, 1)[:, None]
    for M, w in parts:
        ww = np.where(over, w / np.maximum(wsum, 1e-9), w)
        P += apply(M, V) * ww[:, None]
    if over.any(): P[over] = sum(apply(M, V[over]) * (w[over] / wsum[over])[:, None] for M, w in parts)
    me.vertices.foreach_set('co', P.ravel()); me.update()
    # joints after posing, for the next stages
    Jp = {k: v.tolist() for k, v in J.items()}
    for s in ('R', 'L'):
        t = T[s]
        Jp[f'sh_{s}'] = apply(t['Mc'], t['sh']).tolist()
        for k in ('el', 'wr'): Jp[f'{k}_{s}'] = apply(t['Mu'], t[k]).tolist()
    L = T['leg']
    Jp['kn_L'] = apply(L['Mt'], L['kn']).tolist(); Jp['an_L'] = apply(L['Ms'], L['an']).tolist()
    for k in ('ball', 'toe', 'heel'): Jp[f'{k}_L'] = apply(L['Mf'], J[f'{k}_L']).tolist()
    json.dump(Jp, open(os.path.splitext(out)[0] + '_joints.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print('posed', len(V))


# ---------------------------------------------------------------- stage build: cutter apart, new hands, remesh
HAND_K = 1.3          # hand scale: chibi hands, as big as the sculpt's fists


def hand_frame(Jp, s):
    """Hand frame at the wrist: u along the forearm, t toward the thumb (forward), n out of the palm (toward
    the body: the relaxed A-pose palm faces the thigh)."""
    el, wr = np.array(Jp[f'el_{s}']), np.array(Jp[f'wr_{s}'])
    u = _n(wr - el); t = np.array([0, -1.0, 0]); t = _n(t - (t @ u) * u)
    n = np.cross(u, t); sx = -1 if s == 'R' else 1
    if n[0] * sx > 0: n = -n
    return wr, u, t, n


def _rot(d, axis, deg):
    a = math.radians(deg); axis = _n(axis)
    return d * math.cos(a) + np.cross(axis, d) * math.sin(a) + axis * (axis @ d) * (1 - math.cos(a))


def hand_skeleton(wr, u, t, n, k=1.0):
    """Joint chains of an open, relaxed chibi hand (metres in model units, k scales it)."""
    H = {}
    knuckle = wr + u * 0.037 * k
    # index, middle, ring, little: across the palm, fanned out, a relaxed curl toward the palm
    for f, off, spread, L in (('Index', 0.0170, 11, (0.0135, 0.0095, 0.0085)),
                              ('Middle', 0.0057, 3, (0.0145, 0.0105, 0.009)),
                              ('Ring', -0.0057, -6, (0.0135, 0.0095, 0.0085)),
                              ('Little', -0.0168, -16, (0.011, 0.0080, 0.0075))):
        p = knuckle + t * off * k - u * abs(off) * 0.12 * k
        d = _rot(u, np.cross(u, t), spread)                              # fan: + toward the thumb
        pts = [p]
        for i, (l, c) in enumerate(zip(L, (10, 16, 12))):
            d = _rot(d, np.cross(d, n), c)                              # curl toward the palm side (n)
            pts.append(pts[-1] + d * l * k)
        H[f] = pts
    # thumb: from the base of the palm, out to the front and across the palm
    p = wr + u * 0.010 * k + t * 0.013 * k + n * 0.002 * k
    d = _n(u * 0.55 + t * 0.75 + n * 0.30)
    pts = [p]
    for l, c in zip((0.017, 0.0125, 0.0105), (0, 12, 14)):
        d = _rot(d, np.cross(d, n), c)
        pts.append(pts[-1] + d * l * k)
    H['Thumb'] = pts
    H['palm'] = [wr, knuckle]
    return H


def _tube(bm, pts, radii, flat, n, seg=16):
    """Closed tube along a polyline (rounded caps), cross-section an ellipse: radius r across, r*flat along n."""
    pts = [np.asarray(p, float) for p in pts]; rings = []
    def ring(c, d, r, scale=1.0):
        a = n - (n @ d) * d; a = _n(a); b = np.cross(d, a)
        return [bm.verts.new((c + (b * math.cos(t) * r + a * math.sin(t) * r * flat) * scale).tolist())
                for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
    dirs = [_n(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]) for i in range(len(pts))]
    d0, d1 = dirs[0], dirs[-1]
    for k in (3, 2, 1):                                                # start cap
        a = k / 4 * math.pi / 2
        rings.append(ring(pts[0] - d0 * radii[0] * math.sin(a), d0, radii[0], math.cos(a)))
    for p, d, r in zip(pts, dirs, radii): rings.append(ring(p, d, r))
    for k in (1, 2, 3):                                                # end cap
        a = k / 4 * math.pi / 2
        rings.append(ring(pts[-1] + d1 * radii[-1] * math.sin(a), d1, radii[-1], math.cos(a)))
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((r0[i], r0[(i + 1) % seg], r1[(i + 1) % seg], r1[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])


def _resample(pts, radii, step):
    """Densify a chain so the tube bends smoothly."""
    P, R = [np.asarray(pts[0], float)], [radii[0]]
    for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float); m = max(1, int(np.linalg.norm(b - a) / step))
        for i in range(1, m + 1): P.append(a + (b - a) * i / m); R.append(ra + (rb - ra) * i / m)
    return P, R


def hand_mesh(name, wr, u, t, n, k=1.0):
    """Open relaxed hand from overlapping closed tubes (palm, wrist, thumb pad, five fingers): the voxel
    remesh fuses them with the forearm."""
    import bpy, bmesh
    H = hand_skeleton(wr, u, t, n, k)
    bm = bmesh.new()
    # palm: a wide flat tube from the wrist to the knuckles; wrist: a round one into the forearm
    _tube(bm, *_resample([wr + u * 0.008 * k, wr + u * 0.034 * k], [0.0205 * k, 0.0215 * k], 0.003), flat=0.42, n=n)
    _tube(bm, *_resample([wr - u * 0.016 * k, wr + u * 0.010 * k], [0.0165 * k, 0.0175 * k], 0.003), flat=0.72, n=n)
    _tube(bm, *_resample([wr + u * 0.006 * k + t * 0.010 * k + n * 0.003 * k,
                          wr + u * 0.020 * k + t * 0.015 * k + n * 0.004 * k], [0.0085 * k, 0.0070 * k], 0.003),
          flat=0.8, n=n)                                                # thenar pad, under the thumb
    for f, pts in H.items():
        if f == 'palm': continue
        r0 = {'Thumb': 0.0070, 'Little': 0.0050}.get(f, 0.0058) * k
        radii = [r0, r0 * 0.95, r0 * 0.88, r0 * 0.80]
        base = pts[0] - _n(pts[1] - pts[0]) * 0.008 * k                 # start inside the palm
        P, R = _resample([base] + list(pts), [r0] + radii, 0.0025)
        _tube(bm, P, R, flat=0.88, n=n)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o, H


def mirror_limbs(src):
    """Bake source: drop the left arm and leg, put in the right ones mirrored (with their UVs)."""
    import bmesh
    me = src.data; ri = np.zeros(len(me.vertices), int); me.attributes['region'].data.foreach_get('value', ri)
    keys = list(rigpro.LIMB) + ['cutter']
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    right = [f for f in bm.faces if all(keys[ri[v.index]] in ('armR', 'legR') for v in f.verts)]
    gone = [bm.verts[i] for i in range(len(ri)) if keys[ri[i]] in ('armL', 'legL')]
    dup = bmesh.ops.duplicate(bm, geom=right)['geom']
    for v in [x for x in dup if isinstance(x, bmesh.types.BMVert)]: v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=[x for x in dup if isinstance(x, bmesh.types.BMFace)])
    bmesh.ops.delete(bm, geom=gone, context='VERTS')
    bm.to_mesh(me); bm.free()


def build(posed, out, voxel):
    import bpy, bmesh
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(posed))
    Jp = json.load(open(os.path.splitext(posed)[0] + '_joints.json'))
    ob = bpy.data.objects['Player']; me = ob.data
    V = np.array([v.co for v in me.vertices])
    ri = np.zeros(len(V), int); me.attributes['region'].data.foreach_get('value', ri)
    keys = list(rigpro.LIMB) + ['cutter']; reg = np.array(keys)[ri]
    # 1. the cutter: its own object (rigid prop, original UVs)
    cut = bpy.data.objects.new('Cutter', me.copy()); bpy.context.scene.collection.objects.link(cut)
    bm = bmesh.new(); bm.from_mesh(cut.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if reg[v.index] != 'cutter'], context='VERTS')
    bm.to_mesh(cut.data); bm.free()
    # 2. body without cutter and fists; the wrists closed
    frames = {s: hand_frame(Jp, s) for s in ('R', 'L')}
    dead = reg == 'cutter'
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if dead[v.index]], context='VERTS')
    for s in ('R', 'L'):                                # planar cut at the wrist, only near the hand
        wr, u, t, n = frames[s]; c = wr - u * 0.008
        near = [f for f in bm.faces if np.linalg.norm(np.array(f.calc_center_median()) - wr) < 0.16]
        geom = list({x for f in near for x in (list(f.verts) + list(f.edges))}) + near
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=c.tolist(), plane_no=u.tolist(), clear_outer=True)
        cut_e = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        rim = [e for e in bm.edges if e.is_boundary and
               abs((np.array(e.verts[0].co) - c) @ u) < 1e-4 and abs((np.array(e.verts[1].co) - c) @ u) < 1e-4]
        f = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=rim, normal=u.tolist())['geom']
        print(f'  wrist {s}: rim {len(rim)} edges, fill {sum(isinstance(x, bmesh.types.BMFace) for x in f)} faces')
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    rim = [e for e in bm.edges if e.is_boundary]
    filled = bmesh.ops.holes_fill(bm, edges=rim, sides=0)['faces']
    bmesh.ops.triangulate(bm, faces=filled)
    for e in [e for e in bm.edges if e.is_valid and e.is_boundary]:          # leftovers (a 3-edge slot end
        if e.is_valid and e.is_boundary:                                     # whose face exists): collapse
            vs = list({v for x in e.verts for y in x.link_edges if y.is_boundary for v in y.verts})
            if len(vs) <= 4: bmesh.ops.pointmerge(bm, verts=vs, merge_co=sum((v.co for v in vs), vs[0].co * 0) / len(vs))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    left = [e for e in bm.edges if e.is_boundary]
    print('cut hands; small holes filled', len(filled), 'boundary left', len(left),
          'non-manifold', sum(len(e.link_faces) > 2 for e in bm.edges))
    for e in left[:10]: print('   ', [round(c, 3) for c in e.verts[0].co])
    bm.to_mesh(me); bm.free()
    src = bpy.data.objects.new('Source', bpy.data.meshes.new_from_object(ob))      # posed, textured: bake source
    bpy.context.scene.collection.objects.link(src)
    mirror_limbs(src)                                   # its left limbs: the right ones mirrored (same texture)
    # 3. the right hand, fused by a voxel remesh; then the right half is mirrored: limbs equal and opposite
    o, H = hand_mesh('HandR', *frames['R'], k=HAND_K)
    bm = bmesh.new(); bm.from_mesh(me); bm.from_mesh(o.data); bm.to_mesh(me); bm.free(); bpy.data.objects.remove(o)
    mod = ob.modifiers.new('remesh', 'REMESH'); mod.mode = 'VOXEL'; mod.voxel_size = voxel; mod.adaptivity = 0
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=mod.name)
    print('remeshed', len(me.vertices), 'verts', len(me.polygons), 'faces')
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                           clear_outer=True)
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis='X', merge_dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    print('mirrored: boundary', sum(e.is_boundary for e in bm.edges), 'non-manifold',
          sum(len(e.link_faces) > 2 for e in bm.edges))
    bm.to_mesh(me); bm.free()
    wr, u, t, n = frames['R']; frames['L'] = (wr * MIRROR, u * MIRROR, t * MIRROR, n * MIRROR)
    hands = {'R': H, 'L': {f: [np.asarray(p) * MIRROR for p in pts] for f, pts in H.items()}}
    for k_ in list(Jp):                                 # joints: the left ones mirror the right ones
        if k_.endswith('_R'): Jp[k_[:-2] + '_L'] = (np.array(Jp[k_]) * MIRROR).tolist()
    for k_ in ('root', 'hips', 'spine', 'chest', 'uchest', 'neck', 'head', 'top'): Jp[k_][0] = 0.0
    # round the tube junctions of the hands (Taubin smoothing, no shrink), only there
    V = np.array([v.co for v in me.vertices]); A, deg = rigpro.mesh_adjacency(ob)
    sel = np.zeros(len(V), bool)
    for s_ in ('R', 'L'):
        wr, u, t, n = frames[s_]
        sel |= np.linalg.norm(V - (wr + u * 0.03 * HAND_K), axis=1) < 0.075 * HAND_K
    for _ in range(6):
        for lam in (0.5, -0.53):
            L = (A @ V) / deg[:, None] - V; V[sel] += lam * L[sel]
    me.vertices.foreach_set('co', V.ravel()); me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
    for s, H in hands.items():
        for f, pts in H.items(): Jp[f'hand_{s}_{f}'] = [list(map(float, p)) for p in pts]
    json.dump(Jp, open(os.path.splitext(out)[0] + '_joints.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))


# ---------------------------------------------------------------- stage bake: game mesh, UVs, textures
def _bake(obj, src, img, kind, extrusion=0.012, ray=0.05):
    import bpy
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
    mat = obj.data.materials[0]; nodes = mat.node_tree.nodes
    tn = nodes.new('ShaderNodeTexImage'); tn.image = img; nodes.active = tn
    for o in sc.objects: o.select_set(False)
    src.select_set(True); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = extrusion; b.max_ray_distance = ray
    b.margin = 8; b.use_clear = False
    if kind == 'DIFFUSE':
        b.margin = 0                                     # misses stay exact MISS for _mirror_fill
        b.use_pass_direct = b.use_pass_indirect = False; b.use_pass_color = True
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    else:
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
    nodes.remove(tn)


def _face_texels(tuv, W, H, i, pad=3):
    """Texels covered by triangle i (a little past its edges) and their barycentric weights."""
    q = tuv[i] * [W, H]; lo = np.floor(q.min(0)).astype(int) - pad; hi = np.ceil(q.max(0)).astype(int) + pad
    xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1); a, b, c = q
    M = np.array([b - a, c - a]).T
    if abs(np.linalg.det(M)) < 1e-9: return np.zeros((0, 2), int), np.zeros((0, 3))
    l = np.linalg.solve(M, (P - a).T).T
    tol = 2.5 / max(1.0, math.sqrt(abs(np.linalg.det(M)) / 2))
    ok = (l >= -tol).all(1) & (l.sum(1) <= 1 + tol)
    l = np.clip(l[ok], 0, 1); bw = np.stack([1 - l.sum(1), l[:, 0], l[:, 1]], 1); bw = np.clip(bw, 0, 1)
    bw /= bw.sum(1, keepdims=True)
    return np.clip(P[ok].astype(int), 0, [W - 1, H - 1]), bw


MISS = np.array([1.0, 0.0, 1.0])                         # texels the bake rays did not reach


def _mirror_fill(obj, img):
    """Fill texels the bake missed from the mirror point on the other side (the mesh is symmetric in x)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    me = obj.data; W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    miss = np.linalg.norm(px[..., :3] - MISS, axis=2) < 0.02
    lum = px[..., :3] @ [0.3, 0.59, 0.11]
    dark = (lum < 0.05) & ~miss                          # rays that hit the inside of a fold or collar
    cand = miss | dark
    V = np.array([v.co for v in me.vertices])
    UV = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UV); UV = UV.reshape(-1, 3, 2)
    L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); tri = L.reshape(-1, 3)
    pts, txl = [], []
    for i in range(len(tri)):
        q = UV[i] * [W, H]; lo = np.maximum(np.floor(q.min(0)).astype(int) - 3, 0); hi = np.ceil(q.max(0)).astype(int) + 3
        if not cand[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1].any(): continue
        T, bw = _face_texels(UV, W, H, i)
        m = cand[T[:, 1], T[:, 0]]
        if m.any(): pts.append(bw[m] @ V[tri[i]]); txl.append(T[m])
    if not pts: return 0
    P = np.concatenate(pts) * MIRROR; T = np.concatenate(txl)
    bvh = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in tri])
    F = np.full(len(P), -1); Q = np.zeros_like(P)
    for k, p in enumerate(P):
        loc, nrm, f, d = bvh.find_nearest(Vector(p))
        if f is not None: F[k] = f; Q[k] = loc
    ok = F >= 0; F, Q, T = F[ok], Q[ok], T[ok]
    a, b, c = V[tri[F, 0]], V[tri[F, 1]], V[tri[F, 2]]
    e0, e1, e2 = b - a, c - a, Q - a
    d00, d01, d11 = (e0 * e0).sum(1), (e0 * e1).sum(1), (e1 * e1).sum(1)
    d20, d21 = (e2 * e0).sum(1), (e2 * e1).sum(1); den = np.maximum(d00 * d11 - d01 ** 2, 1e-20)
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    bw = np.clip(np.stack([1 - v - w, v, w], 1), 0, 1); bw /= bw.sum(1, keepdims=True)
    uv = (UV[F] * bw[:, :, None]).sum(1) * [W, H]
    cx = np.clip(uv[:, 0].astype(int), 0, W - 1); cy = np.clip(uv[:, 1].astype(int), 0, H - 1)
    good = ~miss[cy, cx] & (miss[T[:, 1], T[:, 0]] | (lum[cy, cx] > 0.15))
    src = px[cy[good], cx[good], :3].copy(); px[T[good, 1], T[good, 0], :3] = src
    left = miss.copy(); left[T[good, 1], T[good, 0]] = False             # still missed or outside islands
    from scipy.ndimage import distance_transform_edt
    iy, ix = distance_transform_edt(left, return_distances=False, return_indices=True)
    px[..., :3] = px[iy, ix, :3]
    img.pixels.foreach_set(px.ravel()); return int(good.sum())


def _tri_data(me):
    V = np.array([v.co for v in me.vertices])
    UV = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UV)
    L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L)
    return V, UV.reshape(-1, 3, 2), L.reshape(-1, 3)


def _flat_bad_normals(img, min_z=0.4):
    """Rays that hit the underside of a fold give tangent normals bent past ~65 degrees: they render
    as black blotches. Reset those texels to flat."""
    W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    bad = px[..., 2] * 2 - 1 < min_z
    px[bad, :3] = (0.5, 0.5, 1.0); img.pixels.foreach_set(px.ravel()); return int(bad.sum())


def _collar_front(obj, src, img, Jp, push=0.05):
    """The remesh fills the gap under the collar flaps, so baked rays hit their dark undersides and
    the pocket badge smears. Around the collar, front-facing texels take the colour the source shows
    seen from the front: a second bake through a cage pushed forward (rays along +y)."""
    import bpy
    W, H = img.size; me = obj.data
    V, UV, tri = _tri_data(me)
    nk = np.array(Jp['neck']); lo3 = nk + [-0.11, -1, -0.16]; hi3 = nk + [0.11, 0.02, 0.025]
    a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    N = np.cross(b - a, c - a); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    C = (a + b + c) / 3
    sel = np.where(((C > lo3) & (C < hi3)).all(1) & (N[:, 1] < -0.05))[0]
    if not len(sel): return 0
    VN = np.empty(len(V) * 3); me.vertices.foreach_get('normal', VN); VN = VN.reshape(-1, 3)
    front = np.zeros(len(V), bool); front[tri[sel].ravel()] = True
    cage = bpy.data.objects.new('CollarCage', me.copy()); bpy.context.scene.collection.objects.link(cage)
    CV = np.where(front[:, None], V + [0, -push, 0], V + VN * 0.012)
    cage.data.vertices.foreach_set('co', CV.ravel()); cage.data.update()
    wide = bpy.data.images.new('collar-wide', W, H); wide.generated_color = (*MISS, 1.0)
    b_ = bpy.context.scene.render.bake; b_.use_cage = True; b_.cage_object = cage
    _bake(obj, src, wide, 'DIFFUSE', 0.0, push + 0.03)
    b_.use_cage = False; b_.cage_object = None
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    q = np.empty(W * H * 4, np.float32); wide.pixels.foreach_get(q); q = q.reshape(H, W, 4)
    T = np.concatenate([_face_texels(UV, W, H, i, pad=1)[0] for i in sel]); x, y = T[:, 0], T[:, 1]
    ok = np.linalg.norm(q[y, x, :3] - MISS, axis=1) > 0.02
    px[y[ok], x[ok], :3] = q[y[ok], x[ok], :3]
    img.pixels.foreach_set(px.ravel())
    bpy.data.images.remove(wide); bpy.data.objects.remove(cage); return int(ok.sum())


def _skin_fill(obj, img, frames, k):
    """The new hands had nothing to project from: paint their texels with the forearm's skin colour."""
    me = obj.data; W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    V = np.array([v.co for v in me.vertices])
    uvl = me.uv_layers.active.data; UV = np.empty(len(me.loops) * 2, np.float32); uvl.foreach_get('uv', UV)
    UV = UV.reshape(-1, 2); L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L)
    tri = L.reshape(-1, 3); tuv = UV.reshape(-1, 3, 2); C = V[tri].mean(1)
    hand = np.zeros(len(tri), bool); fore = np.zeros(len(tri), bool)
    for s in ('R', 'L'):
        wr, u, t, n = frames[s]; a = (C - wr) @ u; d = np.linalg.norm(C - wr, axis=1)
        hand |= (a > -0.035) & (d < 0.13 * k)                           # the wrist band too (cut cap)
        fore |= (a < -0.045) & (a > -0.07) & (d < 0.09)
    def texels(i):
        q = tuv[i] * [W, H]; lo = np.floor(q.min(0)).astype(int) - 3; hi = np.ceil(q.max(0)).astype(int) + 3
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1); a, b, c = q
        M = np.array([b - a, c - a]).T
        if abs(np.linalg.det(M)) < 1e-9: return P[:0].astype(int)
        l = np.linalg.solve(M, (P - a).T).T
        tol = 2.5 / max(1.0, math.sqrt(abs(np.linalg.det(M)) / 2))           # ~2.5 texels past each edge
        ok = (l >= -tol).all(1) & (l.sum(1) <= 1 + tol)
        return np.clip(P[ok].astype(int), 0, [W - 1, H - 1])
    samp = np.concatenate([px[t_[:, 1], t_[:, 0], :3] for t_ in (texels(i) for i in np.flatnonzero(fore)) if len(t_)])
    sub = samp[np.linspace(0, len(samp) - 1, min(len(samp), 800)).astype(int)]
    dens = (np.linalg.norm(sub[:, None] - sub[None], axis=2) < 0.06).sum(1); skin = sub[dens.argmax()]
    for i in np.flatnonzero(hand):
        t_ = texels(i)
        if len(t_): px[t_[:, 1], t_[:, 0], :3] = skin
    img.pixels.foreach_set(px.ravel()); print('hands painted', int(hand.sum()), 'faces, skin', skin.round(3))


def bake(built, out, faces, tex):
    import bpy, bmesh
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(built))
    Jp = json.load(open(os.path.splitext(built)[0] + '_joints.json'))
    frames = {s: hand_frame(Jp, s) for s in ('R', 'L')}
    ob, src, cut = (bpy.data.objects[n] for n in ('Player', 'Source', 'Cutter'))
    # game mesh: decimate, triangles, smooth shading
    mod = ob.modifiers.new('dec', 'DECIMATE'); mod.ratio = faces / (2 * len(ob.data.polygons))          # quads: 2 triangles each
    mod.use_symmetry = True; mod.symmetry_axis = 'X'                   # mirrored topology: weights mirror exactly
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    seam = [v for v in bm.verts if abs(v.co.x) < 2e-5]           # the symmetric decimate leaves the centre line split
    for v in seam: v.co.x = 0.0
    bmesh.ops.remove_doubles(bm, verts=seam, dist=2e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    print('game mesh: boundary edges', sum(e.is_boundary for e in bm.edges))
    bm.to_mesh(ob.data); bm.free()
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons)); ob.data.update()
    print('game mesh', len(ob.data.polygons), 'triangles')
    def unwrap(o):
        for x in bpy.context.scene.objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')
    # the cutter keeps its shape: a copy is its own bake source
    csrc = bpy.data.objects.new('CutterSource', cut.data.copy()); bpy.context.scene.collection.objects.link(csrc)
    base = os.path.splitext(os.path.abspath(out))[0]
    for o, s_, size in ((ob, src, tex), (cut, csrc, tex // 4)):
        for uvn in list(o.data.uv_layers): o.data.uv_layers.remove(uvn)
        unwrap(o)
        mat = bpy.data.materials.new(o.name); mat.use_nodes = True; o.data.materials.clear(); o.data.materials.append(mat)
        col = bpy.data.images.new(o.name + '-color', size, size); nrm = bpy.data.images.new(o.name + '-normal', size, size)
        nrm.colorspace_settings.name = 'Non-Color'
        col.generated_color = (*MISS, 1.0); nrm.generated_color = (0.5, 0.5, 1.0, 1.0)
        _bake(o, s_, col, 'DIFFUSE'); _bake(o, s_, nrm, 'NORMAL')
        print('flattened normals', _flat_bad_normals(nrm))
        if o is ob: print('collar texels', _collar_front(o, s_, col, Jp))
        if o is ob: print('mirror-filled texels', _mirror_fill(o, col))
        if o is ob: _skin_fill(o, col, frames, HAND_K)
        for img, tag in ((col, 'color'), (nrm, 'normal')):
            img.filepath_raw = f'{base}-{o.name.lower()}-{tag}.png'; img.file_format = 'PNG'; img.save()
        nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = col; nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nrm
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal']); bsdf.inputs['Roughness'].default_value = 0.8
    for o in (src, csrc): bpy.data.objects.remove(o)
    json.dump(Jp, open(base + '_joints.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), relative_remap=True)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', choices=['pose', 'build', 'bake'])
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--angle', type=float, default=45)
    ap.add_argument('--voxel', type=float, default=0.0015)
    ap.add_argument('--faces', type=int, default=60000)
    ap.add_argument('--tex', type=int, default=4096)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    if a.stage == 'pose': pose(a.inp, a.out, a.angle)
    if a.stage == 'build': build(a.inp, a.out, a.voxel)
    if a.stage == 'bake': bake(a.inp, a.out, a.faces, a.tex)


if __name__ == '__main__':
    main()
