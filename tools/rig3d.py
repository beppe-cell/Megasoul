"""Decimate, rig and animate the 3D player (Blender as a Python module: /opt/bpyenv/bin/python, `pip install bpy`).

    /opt/bpyenv/bin/python tools/rig3d.py IN.glb OUT.glb [--tris 2000]

Input: glTF y-up, 1 unit tall, feet at y=-0.5, front +z (TRELLIS output).
Texture: new UVs and a material-ID map from the sprites (tools/matpaint.py), written as OUT-id.png,
OUT-albedo.png (preview) and OUT-ramps.json (id -> 3-tone colour ramp, read by prototipo/player3d.html).
Blender works z-up with front -y: blender (x, y, z) = gltf (x, -z, y). The character's right side is x < 0.

Arms are split from the torso below the armpit (rip_arms). Weights are computed here, not by bone heat: the TRELLIS mesh is not manifold and its arms are fused to the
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


def decimate(ob, tris):
    n = len(ob.data.polygons)
    m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = min(1, tris / n); m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='dec')
    return n, len(ob.data.polygons)


def joints3d(V):
    """Add depth to each joint: mean blender -y (= gltf z) of the vertices near it."""
    out = {}
    for k, (x, y) in J.items():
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


ARMPIT, ARM_X, HAND_Z = 0.11, 0.13, -0.27      # blender z (height) and |x| limits of the arm, see art/3d/player/sil.png


def rip_arms(ob):
    """The TRELLIS arms are fused to the torso. Split the mesh along the arm/torso seam below the armpit,
    so an arm swings without dragging the flank; the shoulder stays welded. Returns per-vertex arm share
    (R, L): 1 for vertices only on arm faces, a fraction on the welded shoulder seam."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    tag = bm.faces.layers.int.new('arm')
    for f in bm.faces:
        c = f.calc_center_median()
        f[tag] = (1 if c.x < 0 else 2) if abs(c.x) > ARM_X and HAND_Z < c.z < ARMPIT else 0
    cut = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0][tag] > 0) != (e.link_faces[1][tag] > 0)
           and min(f.calc_center_median().z for f in e.link_faces) < ARMPIT - 0.01
           and all(f.calc_center_median().z < ARMPIT for f in e.link_faces if not f[tag])]
    bmesh.ops.split_edges(bm, edges=cut)
    bm.faces.ensure_lookup_table(); face_arm = np.array([f[tag] > 0 for f in bm.faces])
    share = np.zeros((len(bm.verts), 2))
    for v in bm.verts:
        t = [f[tag] for f in v.link_faces]
        if t: share[v.index] = [t.count(1) / len(t), t.count(2) / len(t)]
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return share, face_arm, len(cut)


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
            pose[f'upper_arm.{s}'] = [(X, F * arm), (Y, 4 if s == 'L' else -4)]
            pose[f'forearm.{s}'] = [(X, F * (8 + 0.5 * max(0, late)))]
        bob = -0.010 * math.cos(2 * p)                             # low just after contact, high at passing
        pose['hips'] = [(Z, 5 * math.cos(p)), (Y, 2.5 * math.sin(p))]
        pose['spine'] = [(Z, -3 * math.cos(p)), (X, F * 3)]
        pose['chest'] = [(Z, -2.5 * math.cos(p)), (Y, -2 * math.sin(p))]
        pose['head'] = [(Y, -0.5 * math.sin(p)), (Z, 0.5 * math.cos(p))]   # head stays steady
        key(ao, f, pose, (0, bob, 0))                              # hips bone local y = world up
    return act


def retexture(ob, face_arm, a):
    """New UVs (smart project, big islands) and a material-ID texture from the sprites (tools/matpaint.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import matpaint
    from PIL import Image
    me = ob.data
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name='UVMap')
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')
    uvl = me.uv_layers.active.data
    cpos = np.array([[me.vertices[v].co for v in p.vertices] for p in me.polygons])
    cnor = np.array([[me.vertices[v].normal for v in p.vertices] for p in me.polygons])
    cuv = np.array([[uvl[li].uv for li in p.loop_indices] for p in me.polygons])
    V = np.array([v.co for v in me.vertices]); bounds = (V.min(0), V.max(0)); hp = V[V[:, 2] > matpaint.HEAD_Z]
    views = [matpaint.View(a.front, (1, 0, 0), (0, -1, 0), False, V, hp), matpaint.View(a.back, (-1, 0, 0), (0, 1, 0), False, V, hp),
             matpaint.View(a.side, (0, -1, 0), (-1, 0, 0), False, V, hp), matpaint.View(a.side, (0, 1, 0), (1, 0, 0), True, V, hp)]
    ids, detail, info = matpaint.paint(cpos, cnor, cuv, face_arm, views, T=a.tex)
    base = a.out.rsplit('.', 1)[0]
    matpaint.id_png(ids).save(base + '-id.png'); matpaint.albedo_png(ids, detail).save(base + '-albedo.png')
    Image.fromarray(detail).save(base + '-detail.png')
    matpaint.ramps_json(base + '-ramps.json')
    img = bpy.data.images.load(os.path.abspath(base + '-id.png')); img.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new('player-id'); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    tex.interpolation = 'Closest'; nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    dimg = bpy.data.images.load(os.path.abspath(base + '-detail.png')); dtex = nt.nodes.new('ShaderNodeTexImage'); dtex.image = dimg
    dtex.interpolation = 'Closest'; nt.links.new(dtex.outputs['Color'], bsdf.inputs['Emission Color'])   # face colours ride in the emissive slot
    bsdf.inputs['Emission Strength'].default_value = 1.0
    me.materials.clear(); me.materials.append(mat)
    return info


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--tris', type=int, default=2000)
    S = 'art/sprites/player/frames/src/bare/'
    ap.add_argument('--front', default=S + 'idle-front-1.png'); ap.add_argument('--back', default=S + 'idle-back-a-1.png')
    ap.add_argument('--side', default=S + 'idle-right-1.png'); ap.add_argument('--tex', type=int, default=512)
    a = ap.parse_args(a)
    ob = load(a.inp)
    n0, n1 = decimate(ob, a.tris)
    V = np.array([v.co for v in ob.data.vertices])
    P = joints3d(V)
    share, face_arm, ncut = rip_arms(ob); print('arm seam edges split', ncut)
    print('materials', retexture(ob, face_arm, a))
    ao = armature(P)
    counts = weights(ob, ao, P, share)
    walk(ao)
    scene = bpy.context.scene; scene.render.fps = 12; scene.frame_start, scene.frame_end = 0, 11
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_animations=True, export_skins=True,
                              export_force_sampling=True, export_frame_range=False, export_yup=True)
    print('tris', n0, '->', n1, 'verts', len(ob.data.vertices)); print('weights>0.5', counts)


if __name__ == '__main__':
    main()
