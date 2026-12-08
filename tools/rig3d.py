"""Decimate, rig and animate the 3D player (Blender as a Python module: /opt/bpyenv/bin/python, `pip install bpy`).

    /opt/bpyenv/bin/python tools/rig3d.py IN.glb OUT.glb [--tris 2000]

Input: glTF y-up, 1 unit tall, feet at y=-0.5, front +z (TRELLIS output).
Texture: new UVs, smoothed normals and an authored material-ID map (tools/texdesign.py), written as
OUT-id.png, OUT-albedo.png (preview) and OUT-ramps.json (id -> 3-tone colour ramp, read by prototipo/player3d.html).
Blender works z-up with front -y: blender (x, y, z) = gltf (x, -z, y). The character's right side is x < 0.

The fused TRELLIS arms are cut off and rebuilt from a distance field (cut_arms, build_arms); the head is
made symmetric (TRELLIS built it from a 3/4 sprite). Weights are computed here, not by bone heat: the TRELLIS mesh is not manifold and its arms are fused to the
torso, so each vertex is first assigned a region (head, torso, arm, leg) from its position, then blended
between the bones of that region by inverse distance to the bone segments.

Actions (12 fps, loop): walk (12 frames, one stride per leg), idle (12 frames breathing).
Rules from the 2D pipeline: arms oppose legs, one leg drives each step, the head never jumps.
"""
import argparse, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix

# joints in glTF coordinates (x, y), depth z taken from the mesh; see art/3d/player/sil.png
J = dict(
    hips=(0, -0.17), spine=(0, 0.02), chest=(0, 0.17), neck=(0, 0.21), head_top=(0, 0.50),
    hip_R=(-0.07, -0.19), knee_R=(-0.075, -0.35), ankle_R=(-0.075, -0.47),
    hip_L=(0.07, -0.19), knee_L=(0.075, -0.35), ankle_L=(0.075, -0.47),
    shoulder_R=(-0.148, 0.155), elbow_R=(-0.16, -0.03), wrist_R=(-0.16, -0.17), hand_R=(-0.16, -0.22),
    shoulder_L=(0.148, 0.155), elbow_L=(0.16, -0.03), wrist_L=(0.16, -0.17), hand_L=(0.16, -0.22),
)
# bone: (head joint, tail joint, parent)
BONES = {
    'hips': ('hips', 'spine', None), 'spine': ('spine', 'chest', 'hips'), 'chest': ('chest', 'neck', 'spine'),
    'head': ('neck', 'head_top', 'chest'),
}
for s in 'RL':
    BONES.update({
        f'thigh.{s}': (f'hip_{s}', f'knee_{s}', 'hips'), f'shin.{s}': (f'knee_{s}', f'ankle_{s}', f'thigh.{s}'),
        f'foot.{s}': (f'ankle_{s}', f'toe_{s}', f'shin.{s}'),
        f'upper_arm.{s}': (f'shoulder_{s}', f'elbow_{s}', 'chest'), f'forearm.{s}': (f'elbow_{s}', f'wrist_{s}', f'upper_arm.{s}'),
        f'hand.{s}': (f'wrist_{s}', f'hand_{s}', f'forearm.{s}'),
    })


def b(x, y, z):                       # glTF -> Blender
    return Vector((x, -z, y))


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True)
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    for o in list(bpy.context.scene.objects):
        if o.type == 'EMPTY': bpy.data.objects.remove(o)
    ob.parent = None
    return ob


def flatten_fringe(ob):
    """TRELLIS pushed the fringe 6 cm in front of the forehead (y -0.18 vs -0.12); seen from above it hides the
    eyes. Pull the overhang back to 35% of its depth."""
    n = 0
    for v in ob.data.vertices:
        if v.co.z > 0.345 and v.co.y < -0.128:
            v.co.y = -0.128 + (v.co.y + 0.128) * 0.35; n += 1
    ob.data.update(); return n


def decimate(ob, tris):
    n = len(ob.data.polygons)
    m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = min(1, tris / n); m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='dec')
    return n, len(ob.data.polygons)


def joints3d(V):
    """Add depth to each joint: mean blender -y (= gltf z) of the vertices near it."""
    out = {}
    for k, (x, y) in J.items():
        if k.split('_')[0] in ARM and k[-1] in 'RL':                  # arm joints sit on the built arms
            ax, ay, az = ARM[k.split('_')[0]]; out[k] = Vector((ax if k[-1] == 'R' else -ax, ay, az)); continue
        near = V[(np.abs(V[:, 0] - x) < 0.05) & (np.abs(V[:, 2] - y) < 0.03)]
        gz = -near[:, 1].mean() if len(near) else 0.0
        out[k] = b(x, y, gz)
    for s in 'RL':                                     # toes forward of the ankle, on the ground
        a = out[f'ankle_{s}']; out[f'toe_{s}'] = Vector((a.x, a.y - 0.07, -0.495))
    out['head_top'] = Vector((0, out['neck'].y, 0.50))
    return out


def armature(P):
    arm = bpy.data.armatures.new('rig'); ao = bpy.data.objects.new('rig', arm); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, par) in BONES.items():
        e = arm.edit_bones.new(name); e.head = P[h]; e.tail = P[t]
        e.align_roll(Vector((0, -1, 0)) if abs((P[t] - P[h]).normalized().z) < .7 else Vector((1, 0, 0)))
        if par: e.parent = arm.edit_bones[par]; e.use_connect = (arm.edit_bones[par].tail - e.head).length < 1e-4
    bpy.ops.object.mode_set(mode='OBJECT')
    return ao


def seg_dist(p, a, c):
    ab = c - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def smooth(x, e0, e1):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


ARMPIT, ARM_X, HAND_Z = 0.11, 0.105, -0.235      # blender z (height) and |x| limits of the arm; |x| = 0.10 is the
                                                # groove between arm and flank in the front/back depth profile


def symmetrize_head(ob, c=0.009):
    """TRELLIS built the head from a 3/4 sprite: the far side bulges (x +0.168 vs -0.133 at eye height) and the
    face sits at x = c. Per height band, scale each side of the face centre line to the mean half-width and move
    the line to x = 0; blended in over the neck so nothing tears."""
    V = np.array([v.co for v in ob.data.vertices])
    zs = np.arange(0.20, 0.50, 0.02); wl, wr = [], []
    for z0 in zs:
        s = V[np.abs(V[:, 2] - z0) < 0.012, 0]
        wl.append(np.percentile(s, 99.5) - c if len(s) > 8 else 0.1); wr.append(c - np.percentile(s, 0.5) if len(s) > 8 else 0.1)
    wl, wr = np.array(wl), np.array(wr); w = (wl + wr) / 2
    for v in ob.data.vertices:
        x, z = v.co.x, v.co.z
        k = smooth(z, 0.17, 0.215)
        if k == 0: continue
        sl, sr = np.interp(z, zs, w / wl), np.interp(z, zs, w / wr)
        m = (x - c) * (sl if x > c else sr)
        v.co.x = x + k * (m - x)
    ob.data.update()
    return float(np.max(np.abs(wl - wr)))


def round_face(ob, k=5.0):
    """The TRELLIS face is a flat plate (y -0.10..-0.12 for |x| < 0.12) with a hard corner to the sides, so the eyes
    vanish edge-on in profile. Push the front of the head back by k * x^2: a rounder face, eyes that turn with it."""
    n = 0
    for v in ob.data.vertices:
        x, y, z = v.co
        w = smooth(z, 0.19, 0.23) * smooth(-y, 0.03, 0.08)
        if w > 0: v.co.y = y + w * k * x * x; n += 1
    ob.data.update(); return n


def cut_arms(ob):
    """The TRELLIS arms are fused to the flanks and their hands are blobs. Cut them off (boolean with a box
    |x| > ARM_X, HAND_Z < z < ARMPIT): the flank and the underside of the shoulder close as flat walls."""
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.active_object
        x0, x1 = ARM_X, 0.40
        c.location = (sgn * (x0 + x1) / 2, 0, (HAND_Z + ARMPIT) / 2); c.scale = (x1 - x0, 1, ARMPIT - HAND_Z)
        m = ob.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'; m.use_hole_tolerant = True
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(c)


# new arm, right side (x < 0) in Blender coordinates; the left arm mirrors x. Proportions from the sprites:
# short sleeve flaring a little to its hem at SLEEVE_Z, forearm 6 px, fist 8 px with the thumb in front.
ARM = dict(shoulder=(-0.143, 0.032, 0.150), elbow=(-0.150, 0.028, -0.025), wrist=(-0.155, 0.014, -0.150),
           hand=(-0.156, 0.004, -0.215))
SLEEVE_Z = -0.010


def _cone(p, a, b, ra, rb):
    a, b = np.array(a), np.array(b); ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1) - (ra + (rb - ra) * t)


def _ell(p, c, r):
    q = (p - np.array(c)) / np.array(r); return (np.linalg.norm(q, axis=1) - 1) * min(r)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def arm_sdf(p):
    S, E, W = ARM['shoulder'], ARM['elbow'], ARM['wrist']
    upper = _cone(p, (S[0], S[1], 0.13), E, 0.040, 0.034)
    fore = _cone(p, E, W, 0.033, 0.028)
    fist = _ell(p, (-0.158, 0.002, -0.195), (0.036, 0.040, 0.044))                  # big fists, as the sprite
    thumb = _cone(p, (-0.133, -0.027, -0.166), (-0.131, -0.035, -0.198), 0.013, 0.011)
    d = _smin(_smin(upper, fore, 0.012), fist, 0.012); d = _smin(d, thumb, 0.004)
    sleeve = np.maximum(_cone(p, (-0.142, 0.032, 0.100), (-0.150, 0.030, 0.0), 0.048, 0.049), SLEEVE_Z - p[:, 2])
    return np.minimum(d, sleeve)


def build_arms(tris=500):
    """Clean arms from a signed distance field (sleeve, upper arm, forearm, fist, thumb) by marching cubes,
    decimated to `tris` triangles each. Returns the new objects (right, left)."""
    from skimage import measure
    h = 0.003; lo = np.array([-0.22, -0.07, -0.25]); n = np.ceil((np.array([-0.08, 0.10, 0.16]) - lo) / h).astype(int)
    g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    vol = arm_sdf(g).reshape(n)
    verts, faces, _, _ = measure.marching_cubes(vol, 0.0, spacing=(h, h, h)); verts += lo
    obs = []
    for sgn in (-1, 1):
        vv = verts * np.array([-sgn, 1, 1]) if sgn > 0 else verts
        me = bpy.data.meshes.new('arm'); me.from_pydata([tuple(v) for v in vv], [], [tuple(f) for f in faces])
        o = bpy.data.objects.new('arm', me); bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        decimate(o, tris); obs.append(o)
    return obs


EAR_Y, EAR_Z = -0.012, 0.272


def build_ears(ob):
    """Ears as small flattened ellipsoids half sunk into the head sides (TRELLIS smoothed them away); they
    give the front view the same notch as the sprite."""
    from skimage import measure
    V = np.array([v.co for v in ob.data.vertices])
    near = V[(np.abs(V[:, 1] - EAR_Y) < 0.015) & (np.abs(V[:, 2] - EAR_Z) < 0.015)]
    obs = []
    for sgn in (-1, 1):
        sx = (near[:, 0] * sgn).max()
        c = np.array([sgn * (sx + 0.002), EAR_Y + 0.004, EAR_Z]); r = np.array([0.013, 0.019, 0.026])
        h = 0.002; lo = c - r - 2 * h; n = np.ceil((2 * r + 4 * h) / h).astype(int)
        g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
        vol = _ell(g, c, r).reshape(n)
        verts, faces, _, _ = measure.marching_cubes(vol, 0.0, spacing=(h, h, h)); verts += lo
        me = bpy.data.meshes.new('ear'); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
        o = bpy.data.objects.new('ear', me); bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        decimate(o, 90); obs.append(o)
    return obs


def build_nose(ob):
    """A small nose on the flat TRELLIS face: the profile gets the bump the side sprite has."""
    from skimage import measure
    V = np.array([v.co for v in ob.data.vertices])
    z0 = 0.285; near = V[(np.abs(V[:, 0]) < 0.02) & (np.abs(V[:, 2] - z0) < 0.012)]
    c = np.array([0.0, near[:, 1].min() + 0.003, z0]); r = np.array([0.011, 0.012, 0.017])
    h = 0.002; lo = c - r - 2 * h; n = np.ceil((2 * r + 4 * h) / h).astype(int)
    g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    verts, faces, _, _ = measure.marching_cubes(_ell(g, c, r).reshape(n), 0.0, spacing=(h, h, h)); verts += lo
    me = bpy.data.meshes.new('nose'); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    o = bpy.data.objects.new('nose', me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    decimate(o, 60)
    return o


def join_parts(ob, parts):
    """Join (object, part id) pieces into the body; returns per-face part (0 body, 1 right arm, 2 left arm,
    3 ears) and per-vertex arm share (R, L). The id rides on a face attribute, so join order does not matter."""
    for o, k in [(ob, 0)] + parts:
        at = o.data.attributes.new('part', 'INT', 'FACE'); at.data.foreach_set('value', [k] * len(o.data.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    for o, _ in parts: o.select_set(True)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
    me = ob.data; face_side = np.zeros(len(me.polygons), int); me.attributes['part'].data.foreach_get('value', face_side)
    share = np.zeros((len(me.vertices), 2))
    for p in me.polygons:
        if face_side[p.index] in (1, 2): share[list(p.vertices), face_side[p.index] - 1] = 1
    return face_side, share


def weights(ob, ao, P, share):
    V = np.array([v.co for v in ob.data.vertices])
    x, z = V[:, 0], V[:, 2]
    seg = {n: seg_dist(V, np.array(P[h]), np.array(P[t])) for n, (h, t, _) in BONES.items()}
    W = {n: np.zeros(len(V)) for n in BONES}
    # region masks (soft)
    head = smooth(z, 0.17, 0.215)
    armR, armL = share[:, 0] * (1 - head), share[:, 1] * (1 - head)   # from the face tags set by rip_arms
    leg = smooth(-z, 0.15, 0.20) * (1 - head) * (1 - armR - armL)    # below the crotch
    torso = np.clip(1 - head - leg - armR - armL, 0, 1)

    def blend(names, mask, p=4):
        d = np.stack([seg[n] for n in names]) + 1e-3; w = d ** -p; w /= w.sum(0)
        for n, wi in zip(names, w): W[n] += wi * mask

    W['head'] += head
    blend(['hips', 'spine', 'chest'], torso)
    blend(['upper_arm.R', 'forearm.R', 'hand.R'], armR); blend(['upper_arm.L', 'forearm.L', 'hand.L'], armL)
    side = smooth(x, -0.01, 0.01)                                    # left leg x > 0
    blend(['thigh.R', 'shin.R', 'foot.R'], leg * (1 - side)); blend(['thigh.L', 'shin.L', 'foot.L'], leg * side)
    tot = sum(W.values()); tot[tot == 0] = 1
    for n in BONES:
        g = ob.vertex_groups.new(name=n); w = W[n] / tot
        for i in np.nonzero(w > 0.01)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    ob.parent = ao; mod = ob.modifiers.new('arm', 'ARMATURE'); mod.object = ao
    return {n: int((W[n] / tot > 0.5).sum()) for n in BONES}


def rot(pb, axis_world, deg):
    """Rotation of a pose bone about a world-space axis (as in rest pose), composed in local space."""
    ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis_world)
    return Quaternion(ax.normalized(), math.radians(deg))


def key(ao, frame, pose, loc=None):
    for pb in ao.pose.bones:
        q = Quaternion()
        for axis, deg in pose.get(pb.name, []): q = rot(pb, axis, deg) @ q
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=frame)
    hb = ao.pose.bones['hips']; hb.location = loc or (0, 0, 0); hb.keyframe_insert('location', frame=frame)


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)   # blender world axes; forward is -Y


def walk(ao, n=12):
    """One full cycle: right heel contact at frame 0, left at n/2. Leg angles in degrees, + = forward swing.
    All leg and arm swings turn about world X, so the chain angles add: foot = -(thigh - knee) keeps it flat."""
    act = bpy.data.actions.new('walk'); ao.animation_data_create(); ao.animation_data.action = act
    F = -1                     # +deg about X swings a hanging bone backwards (+Y); forward is -Y
    for f in range(n + 1):
        p = 2 * math.pi * f / n
        pose = {}
        for s, ph in (('R', 0), ('L', math.pi)):
            q = p + ph
            th = 24 * math.cos(q)                                  # thigh: forward at contact
            swing = max(0, -math.sin(q))                           # leg travelling forward
            knee = 5 + 42 * swing ** 1.3 + 6 * max(0, math.sin(q)) * max(0, math.cos(q))   # flex in swing, give after contact
            toe = -8 * max(0, math.cos(q)) ** 6 + 16 * max(0, -math.cos(q)) ** 6 * (1 if math.sin(q) < 0.3 else 0)
            pose[f'thigh.{s}'] = [(X, F * th)]
            pose[f'shin.{s}'] = [(X, -F * knee)]
            pose[f'foot.{s}'] = [(X, F * (knee - th) + toe)]
            arm = -0.7 * th                                        # arms oppose legs
            late = -0.7 * 24 * math.cos(q - 0.5)                   # forearm follows the upper arm
            pose[f'upper_arm.{s}'] = [(X, F * arm + 9), (Y, 4 if s == 'L' else -4)]   # +9: hang plumb under the slouch
            pose[f'forearm.{s}'] = [(X, F * (8 + 0.5 * max(0, late)))]
        bob = -0.010 * math.cos(2 * p)                             # low just after contact, high at passing
        pose['hips'] = [(Z, 5 * math.cos(p)), (Y, 2.5 * math.sin(p))]
        # slouch, as the sprite: back rounded, head pushed forward and a little down, arms left hanging
        pose['spine'] = [(Z, -3 * math.cos(p)), (X, 4)]
        pose['chest'] = [(Z, -2.5 * math.cos(p)), (Y, -2 * math.sin(p)), (X, 6)]
        pose['head'] = [(Y, -0.5 * math.sin(p)), (Z, 0.5 * math.cos(p)), (X, -10)]   # head level again: the slouch is in the back, the face stays readable
        key(ao, f, pose, (0, bob, 0))                              # hips bone local y = world up
    return act


def smooth_normals(ob, it=6):
    """TRELLIS surfaces are bumpy; toon bands on raw normals break into blotches. Average each vertex normal
    with its neighbours a few times and store them as custom normals (exported to glTF)."""
    me = ob.data; n = len(me.vertices)
    N = np.array([v.normal for v in me.vertices]); E = np.array([e.vertices for e in me.edges])
    co = np.array([v.co for v in me.vertices]); key = {tuple(np.round(c, 5)): i for i, c in enumerate(co)}
    same = np.array([key[tuple(np.round(c, 5))] for c in co])            # split vertices (UV seams, arm cut) share a normal
    for _ in range(it):
        acc = N.copy(); np.add.at(acc, E[:, 0], N[E[:, 1]]); np.add.at(acc, E[:, 1], N[E[:, 0]])
        g = np.zeros_like(acc); np.add.at(g, same, acc); acc = g[same]
        N = acc / (np.linalg.norm(acc, axis=1, keepdims=True) + 1e-9)
    me.normals_split_custom_set_from_vertices([tuple(v) for v in N])
    return N


HEAD_S, NECK_Z, NECK_SINK = 1.15, 0.19, 0.018          # chibi head, as the sprite (head ~40% of the height)


def body_g(s):
    """Scale that brings the model back to 1 unit tall after the head grows by s about NECK_Z."""
    return 1 / (1 + (0.5 - NECK_Z) * (s - 1) - NECK_SINK)


def reshape(ob, P, s=HEAD_S):
    """Grow the head about the neck and sink it onto the collar (the sprite has no neck showing), blended over the
    neck, then scale everything to 1 unit tall, feet on -0.5."""
    g = body_g(s); c = np.array([0.0, P['neck'].y, NECK_Z])
    def f(p):
        p = np.asarray(p, float); k = smooth(p[..., 2], 0.17, 0.215)[..., None]
        p = p + k * (c + (p - c) * s - p) - k * np.array([0, 0, NECK_SINK])
        return np.stack([p[..., 0] * g, p[..., 1] * g, -0.5 + (p[..., 2] + 0.5) * g], -1)
    V = f(np.array([v.co for v in ob.data.vertices]))
    for v, q in zip(ob.data.vertices, V): v.co = Vector(q)
    ob.data.update()
    return {k: Vector(f(np.array(v))) for k, v in P.items()}


def retexture(ob, face_arm, a):
    """New UVs (smart project) and the authored material-ID texture (tools/texdesign.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import matpaint, texdesign
    me = ob.data
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    N = smooth_normals(ob)
    uvl = me.uv_layers.active.data
    cpos = np.array([[me.vertices[v].co for v in p.vertices] for p in me.polygons])
    cnor = np.array([[N[v] for v in p.vertices] for p in me.polygons])
    cuv = np.array([[uvl[li].uv for li in p.loop_indices] for p in me.polygons])
    r, c, pos, nor, fi = matpaint.texels(cpos, cnor, cuv, a.tex)
    texdesign.set_reshape(body_g(HEAD_S), HEAD_S)
    lab = texdesign.design(pos, nor, face_arm[fi])
    mot, dit = texdesign.mottle(pos, lab)
    from scipy import ndimage
    ids = np.zeros((a.tex, a.tex), np.uint8); ids[r, c] = lab
    mm = np.full((a.tex, a.tex), 0.5); mm[r, c] = mot; dd = np.ones((a.tex, a.tex)); dd[r, c] = dit
    idx = ndimage.distance_transform_edt(ids == 0, return_distances=False, return_indices=True); ids = ids[idx[0], idx[1]]; mm = mm[idx[0], idx[1]]; dd = dd[idx[0], idx[1]]
    base = a.out.rsplit('.', 1)[0]
    texdesign.id_png(ids, mm, dd).save(base + '-id.png'); texdesign.albedo_png(ids).save(base + '-albedo.png'); texdesign.ramps_json(base + '-ramps.json')
    img = bpy.data.images.load(os.path.abspath(base + '-id.png')); img.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new('player-id')
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    tex.interpolation = 'Closest'; nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    me.materials.clear(); me.materials.append(mat)
    return {texdesign.RAMPS[k][0]: int((lab == k).sum()) for k in texdesign.RAMPS}


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--tris', type=int, default=5000)
    S = 'art/sprites/player/frames/src/bare/'
    ap.add_argument('--front', default=S + 'idle-front-1.png'); ap.add_argument('--back', default=S + 'idle-back-a-1.png')
    ap.add_argument('--side', default=S + 'idle-right-1.png'); ap.add_argument('--tex', type=int, default=1024)
    a = ap.parse_args(a)
    ob = load(a.inp)
    print('fringe vertices pulled back', flatten_fringe(ob))
    print('head asymmetry fixed (m)', round(symmetrize_head(ob), 3))
    print('face vertices rounded', round_face(ob))
    cut_arms(ob)
    n0, n1 = decimate(ob, a.tris)
    V = np.array([v.co for v in ob.data.vertices])
    P = joints3d(V)
    (ra, la), ears, nose = build_arms(), build_ears(ob), build_nose(ob)
    face_arm, share = join_parts(ob, [(ra, 1), (la, 2), (nose, 4)] + [(e, 3) for e in ears])
    print('materials', retexture(ob, face_arm, a))
    P = reshape(ob, P)
    ao = armature(P)
    counts = weights(ob, ao, P, share)
    walk(ao)
    scene = bpy.context.scene; scene.render.fps = 12; scene.frame_start, scene.frame_end = 0, 11
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_animations=True, export_skins=True,
                              export_force_sampling=True, export_frame_range=False, export_yup=True)
    print('tris', n0, '->', n1, 'verts', len(ob.data.vertices)); print('weights>0.5', counts)


if __name__ == '__main__':
    main()
