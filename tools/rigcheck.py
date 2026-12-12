"""Pose sheet of a rigged .blend (Cycles): one tile per frame and view, labelled, for deformation checks.

    /opt/bpyenv/bin/python tools/rigcheck.py -- RIG.blend OUT.png [--frames 0,1,2] [--views 25,-35] [--size 360]
        [--zoom ZC,H] [--track BONE] [--clay] [--samples 24] [--bones]

--zoom frames a part: centre height ZC and framed height H (default the whole body). --track BONE centres
each tile on that pose bone's head (H still sets the framed height). --clay: matte grey, to
judge the folds without the paint. --bones: draw the deform skeleton over each tile.
"""
import bpy, sys, math, os
import numpy as np
from PIL import Image, ImageDraw
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:]
inp, out = argv[0], argv[1]
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
size = int(opt('--size', 360)); samples = int(opt('--samples', 24))
views = [float(v) for v in opt('--views', '25,-35').split(',')]
pitch = float(opt('--pitch', 6))
zc, H = map(float, opt('--zoom', '0.0,1.12').split(','))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(inp))
sc = bpy.context.scene
frames = [int(f) for f in opt('--frames', ','.join(map(str, range(sc.frame_start, sc.frame_end + 1)))).split(',')]
sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.16, 0.16, 0.18, 1); bg.inputs[1].default_value = 0.6
if '--clay' in argv:
    m = bpy.data.materials.new('clay'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.35, 0.35, 1)
    for o in sc.objects:
        if o.type == 'MESH' and not o.name.startswith('WGT_'): o.data.materials.clear(); o.data.materials.append(m)


def light(name, energy, rot, color, sz):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.color = color; L.size = sz
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    o.location = (o.rotation_euler.to_matrix() @ Vector((0, 0, 1))) * 3


light('key', 220, (55, 0, -35), (1.0, 0.96, 0.9), 2.0)
light('fill', 70, (70, 0, 60), (0.85, 0.9, 1.0), 3.0)
light('rim', 160, (60, 0, 170), (1, 1, 1), 1.5)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
sc.render.resolution_x = int(size * (0.72 if H > 0.8 else 1.0)); sc.render.resolution_y = size
DIST = 4.0 if H > 0.8 else 1.8
track = opt('--track', None)
ao = next((o for o in sc.objects if o.type == 'ARMATURE'), None)
labels = {}
if 'rom_labels' in sc:                                   # written by the rig script
    labels = dict(enumerate(str(sc['rom_labels']).split('|')))
else:
    try:
        import rigpro
        labels = {i: n for i, (n, _) in enumerate(rigpro.ROM)}
    except Exception:
        pass
tiles = []
for f in frames:
    sc.frame_set(f)
    row = []
    for yaw in views:
        r, p = math.radians(yaw), math.radians(pitch)
        cx = cy = 0.0; cz = zc
        if track and ao:                                  # follow a bone (its head) instead of the body axis
            bpy.context.view_layer.update(); hp = ao.matrix_world @ ao.pose.bones[track].head
            cx, cy, cz = hp.x, hp.y, hp.z
        cam.location = (cx + DIST * math.sin(r) * math.cos(p), cy - DIST * math.cos(r) * math.cos(p), cz + DIST * math.sin(p))
        cam.rotation_euler = (math.radians(90) - p, 0, r); cam.data.lens = 36 * DIST / H
        sc.render.filepath = os.path.abspath(out + f'.tmp.png'); bpy.ops.render.render(write_still=True)
        im = Image.open(sc.render.filepath).convert('RGB'); D = ImageDraw.Draw(im)
        if '--bones' in argv and ao:
            bpy.context.view_layer.update()
            W, Hh = im.size
            for pb in ao.pose.bones:
                if not pb.bone.use_deform: continue
                a = world_to_camera_view(sc, cam, ao.matrix_world @ pb.head); b = world_to_camera_view(sc, cam, ao.matrix_world @ pb.tail)
                D.line([(a.x * W, (1 - a.y) * Hh), (b.x * W, (1 - b.y) * Hh)], fill=(255, 220, 0), width=1)
        D.text((6, 4), f'{f} {labels.get(f, "")}', fill=(255, 255, 255))
        row.append(np.array(im))
    tiles.append(np.concatenate(row, 1))
os.remove(out + '.tmp.png')
cols = min(int(opt('--cols', 4)), len(tiles))          # a tile is one frame (its views side by side)
rows = [np.concatenate(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols])), 1)
        for i in range(0, len(tiles), cols)]
Image.fromarray(np.concatenate(rows, 0)).save(out)
