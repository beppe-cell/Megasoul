"""Rig, texture and animate the Meshy player model (Blender as a Python module: /opt/bpyenv/bin/python).

    /opt/bpyenv/bin/python tools/meshy3d.py prep IN.glb OUT.glb [--tris 60000]   # normalise + turn the head, for measuring
    /opt/bpyenv/bin/python tools/meshy3d.py build IN.glb OUT.glb [--tris 12000]  # full: + texture, rig, walk

Input: Meshy GLB, untextured, one watertight mesh, y-up, front +z, 1.9 units tall, cutter fused in the right hand.
Meshy built it from the 3/4 sprite: the head is turned ~17 deg to the character's left and sits 0.066 to that side.
prep: height 1 with feet on z = -0.5 (Blender coordinates: z up, front -y, character's right x < 0), head turned
back to face front on a blended neck, decimated. build: authored material-ID texture (tools/texmeshy.py), armature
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode'); ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--tris', type=int, default=None); ap.add_argument('--tex', type=int, default=1024)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    ob = rig3d.load(a.inp)
    normalise(ob)
    if a.mode == 'prep':
        rig3d.decimate(ob, a.tris or 60000)
        bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', export_yup=True)
        return
    n0, n1 = rig3d.decimate(ob, a.tris or 16000)
    print('materials', retexture(ob, a.tex, a.out.rsplit('.', 1)[0]))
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
