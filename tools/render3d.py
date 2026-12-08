"""Beauty renders of a 3D model (Cycles, 3 area lights): 4 full views + face close-up.

    /opt/bpyenv/bin/python tools/render3d.py -- MODEL.glb OUT_PREFIX   # writes OUT_PREFIX-0..4.png
"""
import bpy, sys, math
inp, out = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.film_transparent=False
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.16,0.16,0.18,1); bg.inputs[1].default_value=0.6
def light(name,kind,energy,rot,color=(1,1,1),size=1.0):
    L=bpy.data.lights.new(name,kind); L.energy=energy; L.color=color
    if kind=='AREA': L.size=size
    o=bpy.data.objects.new(name,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]
    d=o.rotation_euler.to_matrix()@__import__('mathutils').Vector((0,0,1)); o.location=d*3
light('key','AREA',220,(55,0,-35),(1.0,0.96,0.9),2.0)
light('fill','AREA',70,(70,0,60),(0.85,0.9,1.0),3.0)
light('rim','AREA',160,(60,0,170),(1,1,1),1.5)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=85
views=[('full',0,0.0,1.15,4.2),('full',35,0.0,1.15,4.2),('full',90,0.0,1.15,4.2),('full',180,0.0,1.15,4.2),('face',15,0.26,0.36,1.4)]
sc.render.resolution_x=640; sc.render.resolution_y=900
for i,(k,yaw,zc,h,dist) in enumerate(views):
    if k=='face': sc.render.resolution_x=800; sc.render.resolution_y=800
    cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36
    r=math.radians(yaw); p=math.radians(8)
    cam.location=(dist*math.sin(r)*math.cos(p),-dist*math.cos(r)*math.cos(p),zc+dist*math.sin(p))
    cam.rotation_euler=(math.radians(90)-p,0,r)
    cam.data.lens=36*dist/h
    sc.render.filepath=f'{out}-{i}.png'; bpy.ops.render.render(write_still=True)
