"""Head close-ups of a 3D model (Cycles): 8 views round the head, plus the 55 deg game camera, in one sheet.

    /opt/bpyenv/bin/python tools/renderhead.py -- MODEL.glb OUT.png [--clay] [--size 520] [--samples 48] [--views 0,6] [--zoom 1.6]

--clay replaces every material with matte grey, to judge the sculpt (symmetry, volumes) without the paint.
Views: front, 3/4 left/right, sides, back, front from above (game camera pitch 55 deg), low front (under the jaw).
"""
import bpy, sys, math
import numpy as np, os
from PIL import Image

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
clay = '--clay' in argv
size = int(argv[argv.index('--size') + 1]) if '--size' in argv else 520
samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 48
inp, out = [a for a in argv if a.endswith(('.glb', '.png'))][:2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.16, 0.16, 0.18, 1); bg.inputs[1].default_value = 0.6
if clay:
    m = bpy.data.materials.new('clay'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.32, 0.32, 0.32, 1)
    b.inputs['Roughness'].default_value = 0.6
    for o in sc.objects:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(m)


def light(name, energy, rot, color, sz):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.color = color; L.size = sz
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    o.location = (o.rotation_euler.to_matrix() @ __import__('mathutils').Vector((0, 0, 1))) * 3


light('key', 220, (55, 0, -35), (1.0, 0.96, 0.9), 2.0)
light('fill', 70, (70, 0, 60), (0.85, 0.9, 1.0), 3.0)
light('rim', 160, (60, 0, 170), (1, 1, 1), 1.5)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
sc.render.resolution_x = sc.render.resolution_y = size
ZC, H, DIST = 0.29, 0.30, 1.6                            # head centre, framed height, camera distance
views = [(0, 4), (35, 4), (-35, 4), (90, 4), (-90, 4), (180, 4), (0, 55), (0, -25)]   # (yaw, pitch)
if '--views' in argv: views = [views[int(i)] for i in argv[argv.index('--views') + 1].split(',')]
if '--zoom' in argv: H /= float(argv[argv.index('--zoom') + 1]); ZC = 0.25
tiles = []
for i, (yaw, pitch) in enumerate(views):
    r, p = math.radians(yaw), math.radians(pitch)
    cam.location = (DIST * math.sin(r) * math.cos(p), -DIST * math.cos(r) * math.cos(p), ZC + DIST * math.sin(p))
    cam.rotation_euler = (math.radians(90) - p, 0, r); cam.data.lens = 36 * DIST / H
    sc.render.filepath = out + f'.{i}.png'; bpy.ops.render.render(write_still=True)
    tiles.append(np.array(Image.open(sc.render.filepath).convert('RGB')))
rows = [np.concatenate(tiles[i:i + 4], 1) for i in range(0, len(tiles), 4)]
if len(rows) > 1 and rows[-1].shape != rows[0].shape:
    pad = np.zeros_like(rows[0]); pad[:, :rows[-1].shape[1]] = rows[-1]; rows[-1] = pad
sheet = np.concatenate(rows, 0)
Image.fromarray(sheet).save(out)
for i in range(len(views)): os.remove(out + f'.{i}.png')
