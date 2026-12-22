"""Attrezzi comuni per modellare in Blender senza interfaccia (pip install bpy).

Assi: +Y avanti, +Z alto, +X destra. In glTF diventano -Z avanti, +Y alto, +X destra,
cioe' gli assi della camera di three.js. Le misure delle forme sono in millimetri.
"""
import math, os
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

MM = 0.001


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get('THREADS', '4'))
    sc.view_settings.view_transform = 'Standard'
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def activate(obs):
    obs = obs if isinstance(obs, (list, tuple)) else [obs]
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


# ------------------------------------------------------------------ materiali

class Mat:
    """Materiale procedurale: conserva i socket da cuocere uno per uno."""
    reg = {}

    def __init__(self, name, color, metal=0.0, rough=0.5, wear=0.0, wear_color=(0.42, 0.42, 0.43), wear_r=1.6,
                 grain=0.0, grain_scale=900, stipple=0.0, stipple_scale=520, mottling=0.12, dirt=0.35, scratch=0.0,
                 color2=None, pattern=None, unit=MM):
        self.name = name
        m = self.m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = self.nt = m.node_tree
        nt.nodes.clear()
        N = nt.nodes.new
        L = nt.links.new
        self.out = N('ShaderNodeOutputMaterial')
        self.bsdf = N('ShaderNodeBsdfPrincipled')
        self.emit = N('ShaderNodeEmission')
        co = N('ShaderNodeTexCoord').outputs['Object']

        def noise(scale, detail=3.0, rough_=0.55, stretch=None):
            t = N('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value = scale
            t.inputs['Detail'].default_value = detail
            t.inputs['Roughness'].default_value = rough_
            src = co
            if stretch:
                mp = N('ShaderNodeMapping')
                mp.inputs['Scale'].default_value = stretch
                L(co, mp.inputs['Vector'])
                src = mp.outputs['Vector']
            L(src, t.inputs['Vector'])
            return t.outputs['Fac'] if 'Fac' in t.outputs else t.outputs[0]

        def math_(op, a, b=None, clamp=False):
            n = N('ShaderNodeMath')
            n.operation = op
            n.use_clamp = clamp
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L(v, n.inputs[i])
            return n.outputs[0]

        def ramp(v, lo, hi):
            n = N('ShaderNodeMapRange')
            n.interpolation_type = 'SMOOTHSTEP'
            n.inputs['From Min'].default_value = lo
            n.inputs['From Max'].default_value = hi
            L(v, n.inputs['Value'])
            return n.outputs[0]

        def mix(f, a, b):
            n = N('ShaderNodeMix')
            n.data_type = 'RGBA'
            fi, ai, bi = n.inputs[0], n.inputs[6], n.inputs[7]
            for s, v in ((fi, f), (ai, a), (bi, b)):
                if isinstance(v, (int, float)):
                    s.default_value = v
                elif isinstance(v, tuple):
                    s.default_value = (*v, 1.0)
                else:
                    L(v, s)
            return n.outputs[2]

        col = N('ShaderNodeRGB')
        col.outputs[0].default_value = (*color, 1)
        c = col.outputs[0]
        if color2 is not None:  # secondo colore a chiazze o motivo
            f = ramp(noise(pattern or 28, 2.0, 0.5), 0.47, 0.53)
            c = mix(f, c, color2)
        # variazione larga di tono e ruvidita'
        big = noise(38 * (MM / unit), 4.0)
        fine = noise(grain_scale * (MM / unit), 2.0)
        if mottling:
            dark = mix(0.5, c, (0, 0, 0))
            c = mix(math_('MULTIPLY', ramp(big, 0.42, 0.72), mottling), c, dark)
        r = math_('ADD', rough, math_('MULTIPLY', math_('SUBTRACT', big, 0.5), 0.35))
        r = math_('ADD', r, math_('MULTIPLY', math_('SUBTRACT', fine, 0.5), 0.12))
        met = metal
        bev = N('ShaderNodeBevel')
        bev.samples = 8
        bev.inputs['Radius'].default_value = wear_r * unit
        geo = N('ShaderNodeNewGeometry')
        if wear:
            d = N('ShaderNodeVectorMath')
            d.operation = 'DOT_PRODUCT'
            L(bev.outputs['Normal'], d.inputs[0])
            L(geo.outputs['Normal'], d.inputs[1])
            edge = math_('SUBTRACT', 1.0, d.outputs['Value'])
            n2 = noise(150 * (MM / unit), 6.0, 0.7)
            e = math_('MULTIPLY', ramp(edge, 0.015, 0.20), ramp(n2, 0.62 - wear * 0.35, 0.80 - wear * 0.25))
            if scratch:
                s = ramp(noise(60 * (MM / unit), 8.0, 0.75, (1, 0.05, 1)), 0.70, 0.74)
                e = math_('MAXIMUM', e, math_('MULTIPLY', s, scratch))
            e = math_('MULTIPLY', e, 1.0, True)
            c = mix(e, c, wear_color)
            r = math_('ADD', r, math_('MULTIPLY', e, -0.12))
            if metal > 0.4:
                met = math_('MAXIMUM', metal, e)
        if dirt:
            ao = N('ShaderNodeAmbientOcclusion')
            ao.samples = 8
            ao.inputs['Distance'].default_value = 14 * unit
            k = math_('MULTIPLY', math_('SUBTRACT', 1.0, ao.outputs['AO']), dirt, True)
            c = mix(k, c, (0.012, 0.011, 0.010))
            r = math_('ADD', r, math_('MULTIPLY', k, 0.25))
        self.s_color = c
        self.s_rough = math_('MINIMUM', math_('MAXIMUM', r, 0.08), 1.0)
        self.s_metal = met
        # rilievo fine
        h = None
        if grain:
            h = math_('MULTIPLY', fine, grain)
        if stipple:
            v = N('ShaderNodeTexVoronoi')
            v.inputs['Scale'].default_value = stipple_scale * (MM / unit)
            L(co, v.inputs['Vector'])
            sv = math_('MULTIPLY', ramp(v.outputs['Distance'], 0.55, 0.15), stipple)
            h = sv if h is None else math_('ADD', h, sv)
        nrm = None
        if h is not None:
            b = N('ShaderNodeBump')
            b.inputs['Strength'].default_value = 1.0
            b.inputs['Distance'].default_value = 0.35 * unit
            L(h, b.inputs['Height'])
            nrm = b.outputs['Normal']
            L(nrm, self.bsdf.inputs['Normal'])
        L(c, self.bsdf.inputs['Base Color'])
        L(self.s_rough, self.bsdf.inputs['Roughness'])
        if isinstance(met, (int, float)):
            self.bsdf.inputs['Metallic'].default_value = met
        else:
            L(met, self.bsdf.inputs['Metallic'])
        L(self.bsdf.outputs[0], self.out.inputs['Surface'])
        m['key'] = name
        Mat.reg[name] = self

    def show(self, what):
        """Collega all'uscita il socket da cuocere come emissione, o il bsdf completo."""
        L = self.nt.links.new
        if what == 'bsdf':
            L(self.bsdf.outputs[0], self.out.inputs['Surface'])
            return
        s = {'color': self.s_color, 'rough': self.s_rough, 'metal': self.s_metal}[what]
        for l in list(self.emit.inputs['Color'].links):
            self.nt.links.remove(l)
        if isinstance(s, (int, float)):
            self.emit.inputs['Color'].default_value = (s, s, s, 1)
        else:
            L(s, self.emit.inputs['Color'])
        L(self.emit.outputs[0], self.out.inputs['Surface'])


# ------------------------------------------------------------------ forme

class Kit:
    """Raccoglie i pezzi di un modello, divisi per parte mobile."""

    def __init__(self, lod=0):
        self.lod = lod
        self.parts = {}
        self.sockets = {}
        self.part = 'body'

    def _add(self, ob, mat, bevel=0.0, seg=1, angle=32, smooth=40):
        ob.data.materials.clear()
        ob.data.materials.append(Mat.reg[mat].m)
        if bevel and self.lod == 0:
            b = ob.modifiers.new('b', 'BEVEL')
            b.width = bevel * MM
            b.segments = seg
            b.limit_method = 'ANGLE'
            b.angle_limit = math.radians(angle)
            b.harden_normals = False
            b.use_clamp_overlap = True
        ob['smooth'] = smooth
        self.parts.setdefault(self.part, []).append(ob)
        return ob

    def _mesh(self, bm, name='p'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return link(bpy.data.objects.new(name, me))

    def prism(self, pts, w, mat, x=0.0, bevel=0.8, seg=1, taper=None, **k):
        """Profilo laterale (y, z) estruso in larghezza w, centrato su x."""
        bm = bmesh.new()
        n = len(pts)
        a = [bm.verts.new(((x - w / 2) * MM, p[0] * MM, p[1] * MM)) for p in pts]
        b = [bm.verts.new(((x + w / 2) * MM, p[0] * MM, p[1] * MM)) for p in pts]
        if taper:  # restringe i vertici indicati: {indice: larghezza}
            for i, ww in taper.items():
                a[i].co.x = (x - ww / 2) * MM
                b[i].co.x = (x + ww / 2) * MM
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        return self._add(self._mesh(bm), mat, bevel, seg, **k)

    def plan(self, pts, z0, z1, mat, bevel=0.8, seg=1, **k):
        """Pianta (x, y) estrusa in altezza."""
        bm = bmesh.new()
        n = len(pts)
        a = [bm.verts.new((p[0] * MM, p[1] * MM, z0 * MM)) for p in pts]
        b = [bm.verts.new((p[0] * MM, p[1] * MM, z1 * MM)) for p in pts]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        return self._add(self._mesh(bm), mat, bevel, seg, **k)

    def section(self, pts, y0, y1, mat, bevel=0.8, seg=1, scale1=1.0, c=(0, 0), **k):
        """Sezione frontale (x, z) estrusa lungo la canna."""
        bm = bmesh.new()
        n = len(pts)
        a = [bm.verts.new((p[0] * MM, y0 * MM, p[1] * MM)) for p in pts]
        b = [bm.verts.new(((c[0] + (p[0] - c[0]) * scale1) * MM, y1 * MM, (c[1] + (p[1] - c[1]) * scale1) * MM)) for p in pts]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        return self._add(self._mesh(bm), mat, bevel, seg, **k)

    def box(self, x0, x1, y0, y1, z0, z1, mat, bevel=0.8, seg=1, rot=None, **k):
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) * MM
        s = Vector((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))) * MM
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        M = Matrix.Translation(c) @ (Euler([math.radians(v) for v in rot]).to_matrix().to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*s, 1))
        bm.transform(M)
        return self._add(self._mesh(bm), mat, bevel, seg, **k)

    def lathe(self, prof, mat, axis='y', c=(0, 0, 0), segs=20, bevel=0.0, cap=True, **k):
        """Solido di rotazione: prof = [(posizione, raggio), ...] lungo l'asse."""
        if self.lod:
            segs = max(6, segs // 3)
        bm = bmesh.new()
        rings = []
        for t, r in prof:
            ring = []
            for i in range(segs):
                a = 2 * math.pi * (i + 0.5) / segs
                u, v = math.cos(a) * r, math.sin(a) * r
                p = {'y': (c[0] + u, c[1] + t, c[2] + v), 'x': (c[0] + t, c[1] + u, c[2] + v), 'z': (c[0] + u, c[1] + v, c[2] + t)}[axis]
                ring.append(bm.verts.new(Vector(p) * MM))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                bm.faces.new((a[i], a[j], b[j], b[i]))
        if cap:
            bm.faces.new(rings[0])
            bm.faces.new(list(reversed(rings[-1])))
        return self._add(self._mesh(bm), mat, bevel, 1, **k)

    def cyl(self, r, a, b, mat, axis='y', c=(0, 0, 0), segs=20, ch=0.6, **k):
        ch = min(ch, r * 0.4) if self.lod == 0 else 0
        prof = [(a, r - ch), (a + ch, r), (b - ch, r), (b, r - ch)] if ch else [(a, r), (b, r)]
        return self.lathe(prof, mat, axis, c, segs, **k)

    def tube(self, r, ri, a, b, mat, axis='y', c=(0, 0, 0), segs=20, depth=None, **k):
        """Tubo con foro in punta (lato b), profondo depth."""
        d = depth or (b - a) * 0.6
        ch = min(0.8, (r - ri) * 0.4)
        prof = [(a, r), (b - ch, r), (b, r - ch), (b, ri), (b - d, ri * 0.96)]
        return self.lathe(prof, mat, axis, c, segs, **k)

    def cut(self, target, cutters, solver='EXACT'):
        """Sottrae forme dal pezzo (le forme di taglio vengono tolte dal modello)."""
        cutters = cutters if isinstance(cutters, (list, tuple)) else [cutters]
        bev = [(m.width, m.segments, m.angle_limit) for m in target.modifiers if m.type == 'BEVEL']
        target.modifiers.clear()
        for c in cutters:
            c.modifiers.clear()
            for v in self.parts.values():
                if c in v:
                    v.remove(c)
            m = target.modifiers.new('x', 'BOOLEAN')
            m.operation = 'DIFFERENCE'
            m.solver = solver
            m.object = c
            apply_mods(target)
            bpy.data.objects.remove(c, do_unlink=True)
        for w, s, a in bev:
            b = target.modifiers.new('b', 'BEVEL')
            b.width, b.segments, b.limit_method, b.angle_limit, b.use_clamp_overlap = w, s, 'ANGLE', a, True
        return target

    def rail(self, y0, y1, z, mat, w=21, side=0):
        """Slitta con denti (side: 0 sopra, 1 destra, -1 sinistra, 2 sotto)."""
        def place(ob):
            a = {0: 0, 1: 90, -1: -90, 2: 180}[side]
            if a:
                ob.data.transform(Matrix.Rotation(math.radians(a), 4, 'Y'))
            return ob
        k = w / 21
        place(self.section([(-7.8 * k, z - 1), (7.8 * k, z - 1), (7.8 * k, z + 3.6), (-7.8 * k, z + 3.6)], y0, y1, mat, bevel=0))
        prof = [(-7.8 * k, z + 3.0), (-10.5 * k, z + 5.6), (-8.4 * k, z + 8.4), (8.4 * k, z + 8.4), (10.5 * k, z + 5.6), (7.8 * k, z + 3.0)]
        if self.lod:
            place(self.section(prof, y0, y1, mat, bevel=0))
            return
        p, t = 10.0, 5.2
        n = int((y1 - y0) // p)
        off = (y1 - y0 - n * p + (p - t)) / 2
        for i in range(n):
            y = y0 + off + i * p
            place(self.section(prof, y, y + t, mat, bevel=0.35))

    def screw(self, x, y, z, r, mat, side=1, h=1.0):
        """Vite a brugola sul fianco."""
        if self.lod:
            return
        s = 1 if side > 0 else -1
        a, b = x, x + s * h
        self.lathe([(a, r), (b - s * 0.3, r), (b, r - 0.4), (b, r * 0.52), (b - s * min(h * 0.9, 1.2), r * 0.48)], mat, 'x', (0, y, z), 12)

    def socket(self, name, loc, rot=(0, 0, 0)):
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = 0.02
        e.location = Vector(loc) * MM
        e.rotation_euler = [math.radians(v) for v in rot]
        self.sockets[name] = link(e)

    def finish(self, pivots=None):
        """Unisce i pezzi di ogni parte; pivots = {parte: (x, y, z)} per le parti mobili."""
        res = {}
        for name, obs in self.parts.items():
            if not obs:
                continue
            for o in obs:
                apply_mods(o)
                o.data.shade_smooth()
                o.data.set_sharp_from_angle(angle=math.radians(o['smooth']))
            activate(obs)
            if len(obs) > 1:
                bpy.ops.object.join()
            ob = bpy.context.object
            ob.name = ob.data.name = name
            if pivots and name in pivots:
                p = Vector(pivots[name]) * MM
                ob.data.transform(Matrix.Translation(-p))
                ob.location = p
            res[name] = ob
        self.objs = res
        return res


def tris(obs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)


# ------------------------------------------------------------------ uv, bake, export

def unwrap(obs, angle=62, margin=0.0035):
    activate(obs)
    for o in obs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=margin, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')


def new_image(name, size, color=True):
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    return img


def bake(obs, img, kind, samples, margin=8, clear=True):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    mats = {s.material for o in obs for s in o.material_slots}
    for m in mats:
        k = Mat.reg[m['key']]
        k.show({'NORMAL': 'bsdf', 'AO': 'bsdf'}.get(kind, kind))
        t = k.nt.nodes.get('BAKE') or k.nt.nodes.new('ShaderNodeTexImage')
        t.name = 'BAKE'
        t.image = img
        for n in k.nt.nodes:
            n.select = False
        t.select = True
        k.nt.nodes.active = t
    for i, o in enumerate(obs):
        activate(o)
        bpy.ops.object.bake(type=kind if kind in ('NORMAL', 'AO') else 'EMIT', margin=margin, use_clear=clear and i == 0)


def bake_set(obs, name, size, out, ao_dist=0.05, samples=12, ao_samples=48):
    """Cuoce colore, normali e ORM. Ritorna le immagini pronte per il materiale finale."""
    import numpy as np
    w = bpy.context.scene.world or bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.light_settings.distance = ao_dist
    ims = {}
    for k, col in (('color', True), ('rough', False), ('metal', False)):
        ims[k] = new_image(f'{name}_{k}', size, col)
        bake(obs, ims[k], k, samples)
    ims['normal'] = new_image(f'{name}_normal', size, False)
    bake(obs, ims['normal'], 'NORMAL', samples)
    ims['ao'] = new_image(f'{name}_ao', size, False)
    bake(obs, ims['ao'], 'AO', ao_samples)
    px = {}
    for k in ('rough', 'metal', 'ao'):
        a = np.empty(size * size * 4, dtype=np.float32)
        ims[k].pixels.foreach_get(a)
        px[k] = a.reshape(-1, 4)
    orm = np.ones((size * size, 4), dtype=np.float32)
    orm[:, 0] = px['ao'][:, 0]
    orm[:, 1] = px['rough'][:, 0]
    orm[:, 2] = px['metal'][:, 0]
    im = new_image(f'{name}_orm', size, False)
    im.pixels.foreach_set(orm.ravel())
    im.update()
    ims['orm'] = im
    for k in ('color', 'normal', 'orm'):
        ims[k].filepath_raw = os.path.join(out, f'{name}_{k}.png')
        ims[k].file_format = 'PNG'
        ims[k].save()
    for m in Mat.reg.values():
        m.show('bsdf')
    return ims


def final_material(name, ims):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    def tex(im):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = im
        return t
    nt.links.new(tex(ims['color']).outputs[0], b.inputs['Base Color'])
    s = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(tex(ims['orm']).outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs['Roughness'])
    nt.links.new(s.outputs[2], b.inputs['Metallic'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(tex(ims['normal']).outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def vertex_colors(obs, samples=24, ao=True):
    """Versione leggera: colore del materiale per AO, cotto sui vertici."""
    sc = bpy.context.scene
    sc.cycles.samples = samples
    for o in obs:
        for a in list(o.data.color_attributes):
            o.data.color_attributes.remove(a)
        o.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        o.data.color_attributes.active_color = o.data.color_attributes['Col']
    for m in Mat.reg.values():
        m.show('color')
    for o in obs:
        activate(o)
        bpy.ops.object.bake(type='EMIT', target='VERTEX_COLORS')


def strip_uv_and_mats(obs, mat):
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))


def export(path, obs, colors=False, **k):
    activate(obs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=False, export_image_format='AUTO', export_tangents=False,
                              export_vertex_color='ACTIVE' if colors else 'NONE', **k)


# ------------------------------------------------------------------ render di controllo

def studio(sc, key=(3, -2, 4), strength=1.0):
    w = bpy.data.worlds.new('studio')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.32, 0.36, 0.42, 1)
    bg.inputs[1].default_value = 0.55 * strength
    for loc, e, size, col in ((key, 90, 1.2, (1, .95, .88)), ((-3, -1, 1.5), 40, 2.0, (.75, .85, 1)), ((0.5, 3, 2.5), 70, 1.0, (1, 1, 1))):
        l = bpy.data.lights.new('l', 'AREA')
        l.energy = e * strength
        l.size = size
        l.color = col
        o = link(bpy.data.objects.new('l', l))
        o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def shoot(sc, path, target, frm, size=(900, 500), lens=70, samples=24, ortho=None):
    cam = bpy.data.cameras.new('c')
    cam.lens = lens
    cam.clip_start = 0.01
    if ortho:
        cam.type = 'ORTHO'
        cam.ortho_scale = ortho
    o = link(bpy.data.objects.new('c', cam))
    o.location = Vector(frm)
    o.rotation_euler = (Vector(target) - Vector(frm)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)
