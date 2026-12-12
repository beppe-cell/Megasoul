"""Game rig of the remodelled player (symmetric A-pose mesh from tools/remodel.py). Blender as a Python module:

    /opt/bpyenv/bin/python tools/rigapose.py art/3d/player/player-apose.blend art/3d/player/player-apose-rig

Writes PREFIX.blend (deform skeleton + control rig: IK/FK limbs, poles, reverse foot, human rotation limits)
and PREFIX.glb (deform skeleton, skin, the cutter on its weapon socket, the range-of-motion action).

Anatomy first: the mesh keeps its proportions; the skeleton is fitted inside it.
- Joint centres are measured on the mesh: shoulder on the axis of the upper arm, elbow, wrist and knee at the
  middle of the limb cross-section (the elbow a little behind it, the knee a little in front, as in the
  bones, which also gives the IK chains their bend direction). Hip, ankle, spine, neck from the remodel.
- Right side measured, left side mirrored: bone lengths and weights are identical and opposite.
- Fingers follow the modelled finger tubes (three phalanges each, thumb metacarpal from the wrist).
- Rotation limits in human ranges (spine, neck, elbows and knees one-way hinges, fingers, thumb); IK never
  stretches a bone.
- Twist bones split the forearm, upper arm and thigh twist along the limb, and elbow/knee helpers take half
  the bend, so the skin keeps its volume under linear blend skinning (what Godot uses).

Skeleton names follow Godot 4 SkeletonProfileHumanoid (Root, Hips, Spine, Chest, UpperChest, Neck, Head,
Left/Right Shoulder, UpperArm, LowerArm, Hand, finger phalanges, UpperLeg, LowerLeg, Foot, Toes), plus the
twist/helper bones and RightWeapon (prop socket; the cutter is parented to it in a power grip).
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigpro                                            # noqa: E402  (shared Blender helpers)
from rigpro import _n, seg, proj, smoothstep             # noqa: E402

MIRROR = np.array([-1.0, 1.0, 1.0])
FINGERS = ('Index', 'Middle', 'Ring', 'Little')
PHAL = ('Proximal', 'Intermediate', 'Distal')
TPHAL = ('Metacarpal', 'Proximal', 'Distal')
GRIP_CURL = (45.0, 50.0, 30.0)                           # power grip shape (scaled to fit the handle)
FIST_CURL = (85.0, 100.0, 65.0)


# ---------------------------------------------------------------- joints
def _frame_of(d):
    d = _n(d); a = np.cross(d, (0, 0, 1.0)) if abs(d[2]) < 0.9 else np.cross(d, (1.0, 0, 0))
    e1 = _n(a); return d, e1, np.cross(d, e1)


def section(V, p, d, r, slab=0.004):
    """Middle of the mesh cross-section through p normal to d (bounding box in the section plane), and its
    half extents along the section axes."""
    d, e1, e2 = _frame_of(d)
    q = V - p; s = q @ d; rad = np.linalg.norm(q - np.outer(s, d), axis=1)
    sel = (np.abs(s) < slab) & (rad < r)
    if sel.sum() < 8: return p, None
    a, b = q[sel] @ e1, q[sel] @ e2
    c = p + e1 * (a.min() + a.max()) / 2 + e2 * (b.min() + b.max()) / 2
    return c, (e1, e2, (a.max() - a.min()) / 2, (b.max() - b.min()) / 2)


def fit_joints(Jr, V):
    """Joint centres on the mesh (right side measured, left mirrored, centre line on x = 0)."""
    J = {k: np.array(v, float) for k, v in Jr.items() if not k.startswith('hand_')}
    sh, el, wr = J['sh_R'], J['el_R'], J['wr_R']
    L = np.linalg.norm(el - sh)
    c20, _ = section(V, sh + (el - sh) * 0.25, el - sh, 0.06)
    c60, _ = section(V, sh + (el - sh) * 0.65, el - sh, 0.06)
    ax = _n(c60 - c20); J['sh_R'] = c20 - ax * 0.25 * L        # humeral head on the upper arm's axis
    bis = _n(_n(el - J['sh_R']) + _n(wr - el))
    el2, ext = section(V, el, bis, 0.05)
    if ext is not None:                                        # elbow a little behind the middle (olecranon side)
        back = np.array([0, 1.0, 0]); back -= bis * (back @ bis); back = _n(back)
        el2 = el2 + back * 0.15 * 0.5 * (ext[2] + ext[3])
    J['el_R'] = el2
    J['wr_R'], _ = section(V, wr, wr - el2, 0.035)
    hip, kn, an = J['hip_R'], J['kn_R'], J['an_R']
    bis = _n(_n(kn - hip) + _n(an - kn))
    kn2, ext = section(V, kn, bis, 0.07)
    if ext is not None:                                        # knee a little in front of the middle (patella side)
        fwd = np.array([0, -1.0, 0]); fwd -= bis * (fwd @ bis); fwd = _n(fwd)
        kn2 = kn2 + fwd * 0.15 * 0.5 * (ext[2] + ext[3])
    J['kn_R'] = kn2
    for k in list(J):
        if k.endswith('_R'): J[k[:-2] + '_L'] = J[k] * MIRROR
        elif not k.endswith('_L'): J[k][0] = 0.0
    return J


def hand_chains(Jr, s):
    return {f: [np.array(p, float) for p in Jr[f'hand_{s}_{f}']] for f in FINGERS + ('Thumb', 'palm')}


def hand_normal(J, s):
    """Palm normal (out of the palm, toward the thigh in the A-pose), thumb direction, forearm direction."""
    u = _n(J[f'wr_{s}'] - J[f'el_{s}']); t = np.array([0, -1.0, 0]); t = _n(t - (t @ u) * u)
    n = np.cross(u, t); sx = -1 if s == 'R' else 1
    if n[0] * sx > 0: n = -n
    return u, t, n


def _rotp(p, c, axis, deg):
    a = math.radians(deg); k = _n(axis); v = p - c
    return c + v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * (k @ v) * (1 - math.cos(a))


def curl_chain(pts, n, curls):
    pts = [p.copy() for p in pts]
    for i, c in enumerate(curls):
        axis = np.cross(pts[i + 1] - pts[i], n)
        for j in range(i + 1, len(pts)): pts[j] = _rotp(pts[j], pts[i], axis, c)
    return pts


def _circle(P, e1, e2):
    """Least-squares circle through points (in the plane e1, e2): centre (3D) and radius."""
    o = P.mean(0); x, y = (P - o) @ e1, (P - o) @ e2
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; b = x * x + y * y
    cx, cy, k = np.linalg.lstsq(A, b, rcond=None)[0]
    return o + e1 * cx + e2 * cy, math.sqrt(max(k + cx * cx + cy * cy, 1e-12))


def grip(H, n, handle_r, finger_r):
    """Power grip around a handle of radius handle_r: finger curl scale, the handle axis (index -> little) and
    the ring centres of the curled fingers."""
    best = None
    for sc in np.linspace(0.3, 1.8, 61):
        C, R = [], []
        for f in FINGERS:
            p = curl_chain(H[f], n, [c * sc for c in GRIP_CURL])
            d0 = _n(H[f][1] - H[f][0]); e2 = _n(n - d0 * (n @ d0)); c, r = _circle(np.array(p), d0, e2)
            C.append(c); R.append(r)
        err = abs(np.mean(R) - (handle_r + finger_r))
        if best is None or err < best[0]: best = (err, sc, np.array(C), np.mean(R))
    _, sc, C, R = best
    axis = _n(C[3] - C[0])                                      # index ring -> little ring
    return sc, axis, C


# ---------------------------------------------------------------- skeleton
def bones(J, Jr, grip_info):
    B = {}
    def add(nm, h, t, p): B[nm] = (np.asarray(h, float), np.asarray(t, float), p)
    add('Root', J['root'], J['root'] + (0, -0.12, 0), None)
    add('Hips', J['hips'], J['spine'], 'Root')
    add('Spine', J['spine'], J['chest'], 'Hips')
    add('Chest', J['chest'], J['uchest'], 'Spine')
    add('UpperChest', J['uchest'], J['neck'], 'Chest')
    add('Neck', J['neck'], J['head'], 'UpperChest')
    add('Head', J['head'], J['top'], 'Neck')
    for s, side in (('R', 'Right'), ('L', 'Left')):
        sh, el, wr = J[f'sh_{s}'], J[f'el_{s}'], J[f'wr_{s}']
        H = hand_chains(Jr, s)
        add(f'{side}Shoulder', J[f'clav_{s}'], sh, 'UpperChest')
        add(f'{side}UpperArm', sh, el, f'{side}Shoulder')
        add(f'{side}UpperArmTwist', sh, sh + (el - sh) * 0.5, f'{side}Shoulder')
        add(f'{side}LowerArm', el, wr, f'{side}UpperArm')
        add(f'{side}LowerArmTwist', el + (wr - el) * 0.5, wr, f'{side}LowerArm')
        add(f'{side}ElbowHelper', el, el + _n(wr - el) * 0.03, f'{side}UpperArm')
        add(f'{side}Hand', wr, H['Middle'][0], f'{side}LowerArm')
        for f in FINGERS + ('Thumb',):
            par = f'{side}Hand'; pts = H[f]
            for i, c in enumerate(TPHAL if f == 'Thumb' else PHAL):
                nm = f'{side}{f}{c}'; add(nm, pts[i], pts[i + 1], par); par = nm
        hip, kn, an = J[f'hip_{s}'], J[f'kn_{s}'], J[f'an_{s}']
        add(f'{side}UpperLeg', hip, kn, 'Hips')
        add(f'{side}UpperLegTwist', hip, hip + (kn - hip) * 0.5, 'Hips')
        add(f'{side}LowerLeg', kn, an, f'{side}UpperLeg')
        add(f'{side}KneeHelper', kn, kn + _n(an - kn) * 0.03, f'{side}UpperLeg')
        add(f'{side}Foot', an, J[f'ball_{s}'], f'{side}LowerLeg')
        add(f'{side}Toes', J[f'ball_{s}'], J[f'toe_{s}'], f'{side}Foot')
    c, axis = grip_info['centre'], grip_info['blade']
    add('RightWeapon', c, c + axis * 0.10, 'RightHand')
    return B


def roll_ref(name, h, t, J):
    """Where the bone's local Z points: every hinge bends about local X."""
    side = 'R' if name.startswith('Right') else 'L'
    if any(f in name for f in FINGERS):
        return -hand_normal(J, side)[2]                            # Z to the back of the hand: X curls
    if 'Thumb' in name:
        u, tt, n = hand_normal(J, side); return _n(tt - n)
    if 'Weapon' in name: return -hand_normal(J, 'R')[2]
    if any(k in name for k in ('UpperArm', 'LowerArm', 'Elbow', 'Hand')): return np.array((0, 1.0, 0))
    if any(k in name for k in ('Foot', 'Toes', 'Shoulder')): return np.array((0, 0, 1.0))
    return np.array((0, -1.0, 0))


def armature(B, J):
    import bpy
    from mathutils import Vector
    arm = bpy.data.armatures.new('MegaRig'); ao = bpy.data.objects.new('MegaRig', arm)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, par) in B.items():
        e = arm.edit_bones.new(name); e.head = Vector(h); e.tail = Vector(t)
        e.align_roll(Vector(roll_ref(name, h, t, J)))
        if par:
            e.parent = arm.edit_bones[par]
            e.use_connect = (arm.edit_bones[par].tail - e.head).length < 1e-5 and 'Twist' not in name
        e.use_deform = name != 'Root'
    bpy.ops.object.mode_set(mode='OBJECT'); arm.display_type = 'OCTAHEDRAL'
    return ao


# ---------------------------------------------------------------- weights
HEAT_CORE = rigpro.HEAT


def heat(ob, ao, names):
    """Bone heat (core bones; the hand share is split over the phalanges later), on a welded copy scaled x10
    (heat's solver gives up on tiny models), as a dense array over `names`."""
    import bpy, bmesh
    px = ob.copy(); px.data = ob.data.copy(); bpy.context.scene.collection.objects.link(px)
    bm = bmesh.new(); bm.from_mesh(px.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges); bm.to_mesh(px.data); bm.free()
    keep = {b.name: b.use_deform for b in ao.data.bones}
    for b in ao.data.bones: b.use_deform = b.name in HEAT_CORE
    for o in (px, ao): o.scale = (10, 10, 10)
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects: o.select_set(False)
    px.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for b in ao.data.bones: b.use_deform = keep[b.name]
    px.parent = None
    for o in (px, ao): o.scale = (1, 1, 1)
    Wp = rigpro.vgroups(px, names)
    print('heat: no weights for', [n for j, n in enumerate(names) if n in HEAT_CORE and Wp[:, j].max() < 1e-3])
    from scipy.spatial import cKDTree
    Vp = np.array([v.co for v in px.data.vertices]); V = np.array([v.co for v in ob.data.vertices])
    d, k = cKDTree(Vp).query(V)
    bpy.data.objects.remove(px)
    return Wp[k]


def mirror_map(V):
    from scipy.spatial import cKDTree
    d, k = cKDTree(V).query(V * MIRROR)
    return k, d


def swap(n):
    return 'Left' + n[5:] if n.startswith('Right') else ('Right' + n[4:] if n.startswith('Left') else n)


def weights(ob, B, W, names):
    V = np.array([v.co for v in ob.data.vertices]); col = {n: i for i, n in enumerate(names)}
    A, deg = rigpro.mesh_adjacency(ob)

    def smooth(M, it, mask=None):
        for _ in range(it):
            S = (A @ M) / deg[:, None]
            M = S if mask is None else np.where(mask[:, None], S, M)
        return M
    # heat leaks across touching parts: no bone weighs skin far from its segment
    RAD = {'Neck': 0.13, 'UpperChest': 0.17, 'Chest': 0.18, 'Spine': 0.18, 'Hips': 0.2, 'Head': 0.4,
           'Shoulder': 0.11, 'UpperArm': 0.08, 'LowerArm': 0.07, 'Hand': 0.06, 'UpperLeg': 0.12,
           'LowerLeg': 0.10, 'Foot': 0.10, 'Toes': 0.08}
    for n in names:
        r = RAD.get(n) or next((v for k, v in RAD.items() if n.endswith(k) and k != 'Chest'), None)
        if r: W[seg(V, B[n][0], B[n][1])[0] > r, col[n]] = 0
    W = smooth(W, 2)
    dsh = np.minimum(*[np.linalg.norm(V - B[f'{sd}UpperArm'][0], axis=1) for sd in ('Left', 'Right')])
    # deltoid, pectoral and lat: a wide, soft blend round the shoulder joint, falling off with distance
    # (smoothing only inside the zone, more iterations near the joint)
    for r_, it in ((0.12, 40), (0.08, 60)):
        W = smooth(W, it, dsh < r_)
    for side in ('Left', 'Right'):
        # fingers: inside the hand's share, by distance to each phalanx (the tubes are apart)
        hb = [col[f'{side}Hand']] + [col[n] for n in names if n.startswith(side) and any(f in n for f in FINGERS + ('Thumb',))]
        share = W[:, hb].sum(1); hr = share > 1e-3; P = V[hr]
        fn = [n for n in names if n.startswith(side) and any(f in n for f in FINGERS + ('Thumb',))]
        D = np.stack([seg(P, B[n][0], B[n][1])[0] for n in fn], 1)
        K = np.exp(-(D / 0.0065) ** 2)
        for j, n in enumerate(fn):                              # proximal phalanges fade into the palm
            if n.endswith(('Proximal', 'Metacarpal')): K[:, j] *= smoothstep(-0.25, 0.30, proj(P, B[n][0], B[n][1]))
        dh, _ = seg(P, B[f'{side}Hand'][0], B[f'{side}Hand'][1])
        Kh = np.exp(-(dh / 0.012) ** 2) * 0.6 + 1e-6; tot = K.sum(1) + Kh; ii = np.nonzero(hr)[0]
        for j, n in enumerate(fn): W[ii, col[n]] = share[hr] * K[:, j] / tot
        W[ii, col[f'{side}Hand']] = share[hr] * Kh / tot
        for par, tw, lo, hi, prox in ((f'{side}UpperArm', f'{side}UpperArmTwist', 0.15, 0.65, True),
                                      (f'{side}LowerArm', f'{side}LowerArmTwist', 0.25, 0.95, False),
                                      (f'{side}UpperLeg', f'{side}UpperLegTwist', 0.15, 0.65, True)):
            f = smoothstep(lo, hi, proj(V, B[par][0], B[par][1])); f = 1 - f if prox else f
            w = W[:, col[par]].copy(); W[:, col[tw]] = w * f; W[:, col[par]] = w * (1 - f)
        for hl, up, lo_ in ((f'{side}KneeHelper', f'{side}UpperLeg', f'{side}LowerLeg'),
                            (f'{side}ElbowHelper', f'{side}UpperArm', f'{side}LowerArm')):
            c = B[hl][0]; ax = _n(B[lo_][1] - B[lo_][0])
            band = np.exp(-(((V - c) @ ax) / 0.016) ** 2) * 0.55 * (np.linalg.norm(V - c, axis=1) < 0.075)
            for src in (up, lo_):
                take = W[:, col[src]] * band; W[:, col[src]] -= take; W[:, col[hl]] += take
    hands = W[:, [col[n] for n in names if 'Hand' in n or any(f in n for f in FINGERS + ('Thumb',))]].sum(1) > 0.01
    W = smooth(W, 2, hands)
    lost = W.sum(1) < 1e-4
    if lost.any():
        Dn = np.stack([seg(V[lost], B[n][0], B[n][1])[0] for n in names], 1); W[np.nonzero(lost)[0], Dn.argmin(1)] = 1
    # identical and opposite: the left half takes the right half's weights, names swapped
    k, d = mirror_map(V); perm = [col.get(swap(n), col[n]) for n in names]
    Wm = W[k][:, perm]
    W = np.where((V[:, 0] > 1e-4)[:, None], Wm, np.where((np.abs(V[:, 0]) <= 1e-4)[:, None], 0.5 * (W + Wm), W))
    o = np.argsort(-W, 1); W[np.arange(len(W))[:, None], o[:, 4:]] = 0      # 4 influences (glTF, Godot)
    W[W < 0.01] = 0; s_ = W.sum(1, keepdims=True)
    return W / np.where(s_ == 0, 1, s_), int((s_[:, 0] == 0).sum()), float(d.max())


# ---------------------------------------------------------------- cutter in the right hand
def place_cutter(cut, J, Jr):
    """Rigid move of the cutter into a power grip: handle across the curled fingers, blade out of the thumb
    side. Returns the grip info (handle centre, blade direction, finger curl scale)."""
    V = np.array([v.co for v in cut.data.vertices]); m = V.mean(0)
    _, S, Wt = np.linalg.svd(V - m, full_matrices=False); a = Wt[0]
    t = (V - m) @ a
    w = lambda q: np.ptp((V[np.abs(t - q) < 0.01] - m) @ Wt[1])
    if w(t.min()) > w(t.max()): a = -a; t = -t                        # +a: towards the handle (the wide end)
    end = m + a * t.max()
    sec = V[t > t.max() - 0.06]; handle_r = 0.5 * 0.5 * (np.ptp((sec - m) @ Wt[1]) + np.ptp((sec - m) @ Wt[2]))
    u, tt, n = hand_normal(J, 'R'); H = hand_chains(Jr, 'R')
    sc, axis, C = grip(H, n, handle_r, 0.0058 * 1.3)
    # target: handle axis along index -> little ring centres, the handle end a little past the little finger
    a1 = axis
    from mathutils import Vector
    q = Vector(a.tolist()).rotation_difference(Vector(a1.tolist()))
    R = np.array(q.to_matrix())
    tgt_end = C[3] + a1 * 0.012
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = tgt_end - R @ end
    V2 = V @ R.T + M[:3, 3]
    cut.data.vertices.foreach_set('co', V2.ravel()); cut.data.update()
    return dict(centre=C.mean(0), blade=-a1, scale=sc, handle_r=handle_r, ring=C)


# ---------------------------------------------------------------- range of motion
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# world-axis turns from the A-pose rest (+Y turns the right arm up, -Y the left), ('flex', deg) = hinge bend
# about the bone's own X toward the anatomical side, 'fingers': (curl per phalanx) or 'grip'
ROM = [
    ('riposo (A-pose)', {}),
    ('braccia lungo i fianchi', {'RightUpperArm': [(Y, -38)], 'LeftUpperArm': [(Y, 38)]}),
    ('braccia orizzontali', {'RightUpperArm': [(Y, 40)], 'LeftUpperArm': [(Y, -40)],
                             'RightShoulder': [(Y, 5)], 'LeftShoulder': [(Y, -5)]}),
    ('braccia in alto', {'RightUpperArm': [(Y, 78)], 'LeftUpperArm': [(Y, -78)],
                         'RightShoulder': [(Y, 25)], 'LeftShoulder': [(Y, -25)]}),
    ('braccia avanti', {'RightUpperArm': [(Y, -38), (X, -85)], 'LeftUpperArm': [(Y, 38), (X, -85)],
                        'RightShoulder': [(X, -8)], 'LeftShoulder': [(X, -8)]}),
    ('gomiti piegati', {'RightUpperArm': [(Y, -38), (X, -20)], 'LeftUpperArm': [(Y, 38), (X, -20)],
                        'RightLowerArm': [('flex', 120)], 'LeftLowerArm': [('flex', 120)]}),
    ('polsi e pronazione', {'RightUpperArm': [(Y, -38)], 'LeftUpperArm': [(Y, 38)],
                            'RightLowerArm': [('flex', 85)], 'LeftLowerArm': [('flex', 85)],
                            'RightHand': [('twist', -75), ('flex', 40)], 'LeftHand': [('twist', -75), ('flex', 40)]}),
    ('accovacciato', {'ik': 1, 'hips_loc': (0, 0.012, -0.075), 'Hips': [(X, -12)], 'Spine': [(X, -14)],
                      'Chest': [(X, -10)], 'Head': [(X, 18)],
                      'RightUpperArm': [(Y, -38), (X, -45)], 'LeftUpperArm': [(Y, 38), (X, -45)],
                      'RightLowerArm': [('flex', 40)], 'LeftLowerArm': [('flex', 40)]}),
    ('busto ruotato', {'Spine': [(Z, 18), (Y, 6)], 'Chest': [(Z, 15), (Y, 5)], 'UpperChest': [(Z, 8)],
                       'Neck': [(Z, -10)], 'RightUpperArm': [(Y, -38), (X, -35)], 'LeftUpperArm': [(Y, 38), (X, 25)]}),
    ('testa', {'Neck': [(Z, 25), (X, 10)], 'Head': [(Z, 20), (Y, -15), (X, 10)]}),
    ('affondo', {'RightUpperLeg': [(X, -55)], 'RightLowerLeg': [('flex', 70)], 'RightFoot': [(X, -15)],
                 'LeftUpperLeg': [(X, 25)], 'LeftLowerLeg': [('flex', 25)], 'LeftFoot': [(X, 20)],
                 'LeftToes': [(X, -30)], 'hips_loc': (0, 0.02, -0.04),
                 'RightUpperArm': [(Y, -38), (X, 35)], 'LeftUpperArm': [(Y, 38), (X, -40)]}),
    ('fendente (carica)', {'RightShoulder': [(Y, 20)], 'RightUpperArm': [(Y, 70), (X, 25)],
                           'RightLowerArm': [('flex', 100)], 'RightHand': [('flex', -25)], 'Chest': [(Z, 14)],
                           'Spine': [(Z, 8), (X, 4)], 'Neck': [(Z, -10)], 'LeftUpperArm': [(Y, 38), (X, -40)],
                           'LeftLowerArm': [('flex', 60)], 'fingers': 'grip'}),
    ('ginocchio alto', {'RightUpperLeg': [(X, -90)], 'RightLowerLeg': [('flex', 95)], 'RightFoot': [(X, 10)],
                        'Spine': [(X, 4)], 'RightUpperArm': [(Y, -38), (X, 30)], 'LeftUpperArm': [(Y, 38), (X, -45)],
                        'RightLowerArm': [('flex', 40)], 'LeftLowerArm': [('flex', 50)]}),
    ('pugni', {'RightLowerArm': [('flex', 70)], 'LeftLowerArm': [('flex', 70)], 'fingers': FIST_CURL}),
    ('impugnatura cutter', {'RightUpperArm': [(Y, -30), (X, -25)], 'RightLowerArm': [('flex', 65)],
                            'fingers': 'grip'}),
]


def hinge_signs(ao, J):
    """Sign of a local X turn that bends each hinge the anatomical way (and of the hand's palm flexion)."""
    out = {}
    for side, s in (('Left', 'L'), ('Right', 'R')):
        u, t, n = hand_normal(J, s)
        out[f'{side}LowerArm'] = rigpro._bend_sign(ao, f'{side}LowerArm', (0, -1, 0))
        out[f'{side}LowerLeg'] = rigpro._bend_sign(ao, f'{side}LowerLeg', (0, 1, 0))
        out[f'{side}Hand'] = rigpro._bend_sign(ao, f'{side}Hand', tuple(n))
        out[f'{side}Foot'] = rigpro._bend_sign(ao, f'{side}Foot', (0, 0, 1))
        for f in FINGERS + ('Thumb',):
            for c in (TPHAL if f == 'Thumb' else PHAL):
                out[f'{side}{f}{c}'] = rigpro._bend_sign(ao, f'{side}{f}{c}', tuple(n))
    return out


def finger_limits(ao, sign):
    """Phalanges bend toward the palm only, within human ranges; side swing only at the knuckles."""
    import bpy
    rng = {'Proximal': (-20, 90), 'Intermediate': (0, 110), 'Distal': (-5, 80), 'Metacarpal': (-15, 50)}
    for pb in ao.pose.bones:
        n = pb.name; ph = next((p for p in rng if n.endswith(p)), None)
        if ph is None or not any(f in n for f in FINGERS + ('Thumb',)): continue
        lo, hi = rng[ph]
        if 'Thumb' in n and ph == 'Proximal': lo, hi = -10, 60
        if 'Thumb' in n and ph == 'Distal': lo, hi = -15, 80
        L = pb.constraints.new('LIMIT_ROTATION'); L.owner_space = 'LOCAL'
        L.use_limit_x = L.use_limit_y = L.use_limit_z = True
        a, b = (lo, hi) if sign[n] > 0 else (-hi, -lo)
        L.min_x, L.max_x = math.radians(a), math.radians(b)
        L.min_y = L.max_y = 0.0
        side = 30 if ph == 'Metacarpal' else (15 if ph == 'Proximal' and 'Thumb' not in n else 0)
        L.min_z, L.max_z = math.radians(-side), math.radians(side)
    for side in ('Left', 'Right'):                               # wrist: flexion 70, extension 60, deviation 25
        pb = ao.pose.bones[f'{side}Hand']; L = pb.constraints.new('LIMIT_ROTATION'); L.owner_space = 'LOCAL'
        L.use_limit_x = L.use_limit_z = True
        a, b = (-60, 70) if sign[f'{side}Hand'] > 0 else (-70, 60)
        L.min_x, L.max_x = math.radians(a), math.radians(b); L.min_z, L.max_z = math.radians(-25), math.radians(25)


def rom(ao, sign, grip_scale):
    import bpy
    from mathutils import Quaternion, Vector
    act = bpy.data.actions.new('ROM'); ao.animation_data_create(); ao.animation_data.action = act
    fk = [pb for pb in ao.pose.bones if ao.data.bones[pb.name].use_deform and not pb.name.endswith(('Twist', 'Helper'))
          and pb.name != 'RightWeapon']
    root = ao.pose.bones['Root']
    for f, (label, pose) in enumerate(ROM):
        for pb in fk:
            q = Quaternion()
            for axis, deg in pose.get(pb.name, []):
                if axis == 'flex': r = Quaternion((1, 0, 0), math.radians(deg * sign[pb.name]))
                elif axis == 'twist': r = Quaternion((0, 1, 0), math.radians(deg * (1 if 'Right' in pb.name else -1)))
                else: r = rigpro.wrot(ao, pb.name, axis, deg)
                q = r @ q
            fg = pose.get('fingers')
            if fg and any(k in pb.name for k in FINGERS + ('Thumb',)):
                if fg == 'grip':
                    curls = [c * grip_scale for c in GRIP_CURL]
                    if 'Left' in pb.name: curls = list(FIST_CURL)
                else: curls = list(fg)
                order = TPHAL if 'Thumb' in pb.name else PHAL
                i = next(k for k, c in enumerate(order) if pb.name.endswith(c))
                c = curls[i] * (0.55 if 'Thumb' in pb.name else 1.0)
                q = Quaternion((1, 0, 0), math.radians(c * sign[pb.name])) @ q
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f)
        h = ao.pose.bones['Hips']; h.location = (0, 0, 0)
        if 'hips_loc' in pose: h.location = h.bone.matrix_local.to_3x3().inverted() @ Vector(pose['hips_loc'])
        h.keyframe_insert('location', frame=f)
        ik = float(pose.get('ik', 0))
        for s in 'LR':
            root[f'ik_leg_{s}'] = ik; root.keyframe_insert(f'["ik_leg_{s}"]', frame=f)
    try:
        for fc in act.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    except AttributeError:
        pass
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, len(ROM) - 1
    bpy.context.scene.render.fps = 12
    bpy.context.scene['rom_labels'] = '|'.join(label for label, _ in ROM)
    return act


# ---------------------------------------------------------------- build
def build(inp, prefix):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(inp))
    Jr = json.load(open(os.path.splitext(inp)[0] + '_joints.json'))
    ob, cut = bpy.data.objects['Player'], bpy.data.objects['Cutter']
    cut.data.name = 'Cutter'
    for img in bpy.data.images:                                 # keep the baked maps findable from the new file
        if img.filepath: img.filepath = bpy.path.abspath(img.filepath)
    V = np.array([v.co for v in ob.data.vertices])
    J = fit_joints(Jr, V)
    gi = place_cutter(cut, J, Jr)
    print('grip: curl scale %.2f, handle radius %.4f' % (gi['scale'], gi['handle_r']))
    B = bones(J, Jr, gi)
    for s in ('UpperArm', 'LowerArm', 'UpperLeg', 'LowerLeg', 'Hand', 'Foot'):
        lr = [np.linalg.norm(B[sd + s][1] - B[sd + s][0]) for sd in ('Right', 'Left')]
        print(f'{s}: {lr[0]:.4f} / {lr[1]:.4f}')
    ao = armature(B, J)
    names = [n for n in B if n != 'Root']
    Wh = heat(ob, ao, names)
    W, bad, md = weights(ob, B, Wh, names)
    print(f'weights: {bad} empty verts, mirror match max {md:.5f}')
    rigpro.write_groups(ob, W, names)
    rigpro.bind(ob, ao)
    mw = cut.matrix_world.copy()
    cut.parent = ao; cut.parent_type = 'BONE'; cut.parent_bone = 'RightWeapon'
    bpy.context.view_layer.update(); cut.matrix_world = mw
    rigpro.controls(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='POSE')
    sign = hinge_signs(ao, J)
    finger_limits(ao, sign)
    rom(ao, sign, gi['scale'])
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.frame_set(0)
    json.dump({k: [h.tolist(), t.tolist()] for k, (h, t, p) in B.items()}, open(prefix + '_bones.json', 'w'), indent=0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(prefix + '.blend'), relative_remap=True)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
    for o in bpy.context.scene.objects: o.select_set(False)
    ob.select_set(True); cut.select_set(True); ao.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(prefix + '.glb'), export_format='GLB', export_yup=True,
                              export_skins=True, export_def_bones=True, export_animations=True,
                              export_force_sampling=True, export_frame_range=False, use_selection=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    build(a.inp, a.out)


if __name__ == '__main__':
    main()
