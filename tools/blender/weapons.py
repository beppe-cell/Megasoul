"""Le cinque armi del gioco: disegni originali, canna sull'asse Y a z = 0, misure in mm.

uso: python weapons.py <arma> <cartella_uscita> [preview|build] [lato_atlante]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from kit import *


def materials():
    Mat.reg.clear()
    Mat('steel', (0.030, 0.031, 0.034), metal=0.85, rough=0.40, wear=0.55, scratch=0.25, grain=0.05)
    Mat('bolt', (0.33, 0.33, 0.34), metal=1.0, rough=0.28, wear=0.3, wear_color=(0.6, 0.6, 0.6), grain=0.04)
    Mat('graphite', (0.055, 0.058, 0.064), metal=0.55, rough=0.46, wear=0.5, wear_color=(0.36, 0.36, 0.37), grain=0.10)
    Mat('grey', (0.155, 0.160, 0.168), metal=0.75, rough=0.38, wear=0.45, wear_color=(0.5, 0.5, 0.5), grain=0.06)
    Mat('poly', (0.022, 0.023, 0.025), rough=0.62, wear=0.25, wear_color=(0.10, 0.10, 0.10), grain=0.28)
    Mat('grip', (0.020, 0.021, 0.022), rough=0.74, wear=0.12, wear_color=(0.09, 0.09, 0.09), stipple=1.0, stipple_scale=560, grain=0.1)
    Mat('sand', (0.330, 0.245, 0.150), rough=0.60, wear=0.35, wear_color=(0.50, 0.42, 0.31), grain=0.28)
    Mat('sandgrip', (0.300, 0.222, 0.136), rough=0.72, wear=0.15, wear_color=(0.45, 0.38, 0.28), stipple=1.0, stipple_scale=560, grain=0.1)
    Mat('olive', (0.096, 0.112, 0.060), rough=0.58, wear=0.4, wear_color=(0.24, 0.25, 0.19), grain=0.22)
    Mat('rubber', (0.014, 0.014, 0.015), rough=0.85, grain=0.3, wear=0.0)
    Mat('brass', (0.62, 0.40, 0.13), metal=1.0, rough=0.26, wear=0.0, mottling=0.2)
    Mat('shell', (0.42, 0.030, 0.022), rough=0.42, wear=0.0)
    Mat('white', (0.80, 0.80, 0.76), rough=0.5, wear=0.0, dirt=0.1, mottling=0)
    Mat('orange', (0.78, 0.17, 0.02), rough=0.5, wear=0.2, wear_color=(0.2, 0.2, 0.2), mottling=0.05)
    Mat('glass', (0.05, 0.10, 0.12), rough=0.05, wear=0.0, dirt=0.0, mottling=0)
    # noce oliata: venature lungo la canna
    w = Mat('wood', (0.205, 0.088, 0.036), rough=0.42, wear=0.25, wear_color=(0.36, 0.20, 0.10), dirt=0.45, mottling=0.35)
    nt = w.nt
    t = nt.nodes.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = 95
    t.inputs['Detail'].default_value = 6
    t.inputs['Distortion'].default_value = 0.6
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 0.07, 1.0)
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs[0], t.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 0.36, 0.62
    nt.links.new(t.outputs[0], r.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 1.0
    nt.links.new(w.s_color, mx.inputs[6])
    cr = nt.nodes.new('ShaderNodeMix')
    cr.data_type = 'RGBA'
    cr.inputs[6].default_value = (0.36, 0.30, 0.26, 1)
    cr.inputs[7].default_value = (1.25, 1.15, 1.0, 1)
    nt.links.new(r.outputs[0], cr.inputs[0])
    nt.links.new(cr.outputs[2], mx.inputs[7])
    w.s_color = mx.outputs[2]
    nt.links.new(w.s_color, w.bsdf.inputs['Base Color'])


OCT = lambda w, z0, z1, c: [(-w / 2 + c, z0), (w / 2 - c, z0), (w / 2, z0 + c), (w / 2, z1 - c), (w / 2 - c, z1), (-w / 2 + c, z1), (-w / 2, z1 - c), (-w / 2, z0 + c)]


def curved_mag(k, y, z0, length, depth, bend, w, mat, ribs=5, base='poly', tilt=0.0):
    """Caricatore curvo in avanti: y = centro in alto, bend = avanzamento in basso."""
    k.part = 'mag'
    n = 7 if not k.lod else 3
    c = lambda t: (y + tilt * t + bend * t * t, z0 - length * t)
    front, back = [], []
    for i in range(n + 1):
        t = i / n
        cy, cz = c(t)
        a = math.atan2(tilt + 2 * bend * t, length)
        front.append((cy + depth / 2 * math.cos(a), cz + depth / 2 * math.sin(a)))
        back.append((cy - depth / 2 * math.cos(a), cz - depth / 2 * math.sin(a)))
    k.prism(front + back[::-1], w, mat, bevel=2.2, seg=2)
    if not k.lod:
        for i in range(ribs):
            t = 0.42 + i * 0.5 / ribs
            cy, cz = c(t)
            a = math.atan2(tilt + 2 * bend * t, length)
            ca, sa = math.cos(a), math.sin(a)
            h, d = 2.6, depth * 0.36
            q = [(-d, -h), (d, -h), (d, h), (-d, h)]
            k.prism([(cy + u * ca - v * sa, cz + u * sa + v * ca) for u, v in q], w + 2.0, mat, bevel=0.8)
    cy, cz = c(1.0)
    a = math.atan2(tilt + 2 * bend, length)
    ca, sa = math.cos(a), math.sin(a)
    d = depth / 2 + 3
    q = [(-d, -9), (d + 1, -9), (d + 1, 1), (d - 2, 4), (-d, 4)]
    k.prism([(cy + u * ca - v * sa, cz + u * sa + v * ca) for u, v in q], w + 4, base, bevel=1.4, seg=2)
    k.part = 'body'


def trigger(k, y, z, drop=26):
    k.part = 'trigger'
    k.prism([(y, z), (y + 7, z), (y + 4.6, z - drop * 0.45), (y + 7.5, z - drop), (y + 3.6, z - drop - 1), (y - 0.5, z - drop * 0.45)], 7, 'bolt', bevel=1.2)
    k.part = 'body'


def guard(k, y0, y1, z, drop, mat, w=11, t=4.6):
    """Ponticello del grilletto."""
    o = [(y1, z), (y1 - 5, z - drop + 7), (y1 - 12, z - drop), (y0 + 12, z - drop), (y0 + 3, z - drop + 7), (y0, z)]
    i = [(y0 + t, z), (y0 + t + 2.5, z - drop + 8), (y0 + 14, z - drop + t), (y1 - 14, z - drop + t), (y1 - t - 5, z - drop + 9), (y1 - t, z)]
    k.prism(o + i, w, mat, bevel=1.0)


def pistol_grip(k, y, z, mat, lean=0.42, h=112, w=30, depth=46):
    """Impugnatura: y, z = attacco in alto davanti."""
    f = lambda t: -lean * h * t
    front = [(y, z), (y - 5 + f(.18), z - h * .18), (y - 3 + f(.34), z - h * .34), (y - 5 + f(.52), z - h * .52), (y - 3 + f(.68), z - h * .68), (y - 5 + f(.84), z - h * .84), (y - 2 + f(1), z - h)]
    back = [(y - depth - 6 + f(1), z - h + 4), (y - depth - 2 + f(.7), z - h * .7), (y - depth - 1 + f(.4), z - h * .4), (y - depth + 1 + f(.16), z - h * .16), (y - depth - 10, z + 2)]
    k.prism(front + back, w, mat, bevel=7.5, seg=3, angle=50)
    a = f(1)
    k.prism([(y - 1 + a, z - h - 5), (y - 1 + a, z - h + 2), (y - depth - 7 + a, z - h + 6), (y - depth - 7 + a, z - h - 1)], w - 3, 'poly', bevel=1.6)


def red_dot(k, y, z, mat='graphite'):
    """Mirino a riflesso, base a z (sopra la slitta). Asse ottico a z + 33."""
    k.box(-13, 13, y - 6, y + 52, z, z + 11, mat, bevel=1.2)
    k.box(13, 19, y + 6, y + 40, z + 1, z + 8, 'steel', bevel=1.0)
    k.cyl(5, 18, 22, 'steel', 'x', (0, y + 23, z + 4.5), 14)
    hood = k.section(OCT(42, z + 9, z + 53, 7), y + 14, y + 46, mat, bevel=1.4, seg=2)
    w = k.section(OCT(33, z + 17, z + 48.5, 5), y - 10, y + 70, mat, bevel=0)
    k.cut(hood, w)
    k.box(-9, 9, y - 2, y + 13, z + 10, z + 17.5, mat, bevel=2.0)
    k.cyl(4, -23.5, -20, 'poly', 'x', (0, y + 24, z + 26), 12)
    k.cyl(4, -23.5, -20, 'poly', 'x', (0, y + 36, z + 26), 12)
    k.part = 'lens'
    k.section(OCT(33.5, z + 16.8, z + 48.8, 5), y + 37, y + 38, 'glass', bevel=0)
    k.part = 'body'
    k.socket('sight', (0, y + 30, z + 33))


# ------------------------------------------------------------------ armi

def falco(k):
    """Fucile d'assalto compatto con calciolo scheletrato e guardamano forato."""
    up = k.section([(-19, -15), (19, -15), (19, 14), (13, 26), (-13, 26), (-19, 14)], -62, 152, 'graphite', bevel=1.4, seg=2)
    k.cut(up, [k.box(14.5, 30, 58, 122, -6, 11, 'steel', bevel=0), k.box(-30, -14.5, 24, 126, 2, 9, 'steel', bevel=0)])
    k.part = 'bolt'
    k.box(8, 16.6, 54, 126, -5.4, 10.4, 'bolt', bevel=0.6)
    k.cyl(4.4, -39, -10, 'steel', 'x', (0, 117, 5.5), 14)
    k.cyl(6.2, -40, -27, 'steel', 'x', (0, 117, 5.5), 14)
    k.part = 'body'
    k.box(18.4, 22.5, 58, 122, -12.5, -8.6, 'steel', bevel=0.8)  # sportellino aperto
    k.prism([(20, 14), (30, 18.5), (52, 18.5), (52, -4), (44, -6)], 43, 'graphite', bevel=1.2)  # deflettore
    k.prism([(-62, -15), (140, -15), (140, -58), (134, -79), (62, -71), (59, -60), (-8, -60), (-34, -54), (-62, -34)], 33, 'graphite', bevel=1.6, seg=2)
    k.prism([(66, -40), (132, -40), (130, -72), (68, -65)], 36, 'graphite', bevel=1.6)
    k.prism([(-52, -20), (52, -20), (40, -46), (-28, -46)], 35.4, 'graphite', bevel=1.0)
    k.rail(-58, 404, 25.4, 'graphite')
    # guardamano
    hg = k.section(OCT(45, -27, 27, 11), 153, 404, 'sand', bevel=1.2, seg=2)
    cuts = [k.cyl(17.5, 140, 420, 'poly', c=(0, 0, 0), segs=20, ch=0)]
    for i in range(6):
        y = 176 + i * 37
        cuts.append(k.prism([(y, -7), (y + 22, -7), (y + 27, 7), (y + 5, 7)], 70, 'poly', bevel=0))
    for i in range(4):
        y = 186 + i * 52
        cuts.append(k.box(-5, 5, y, y + 30, -50, -10, 'poly', bevel=0))
    k.cut(hg, cuts)
    k.section(OCT(48, -29, 27, 12), 149, 160, 'graphite', bevel=1.2)
    k.section(OCT(47, -28.5, 28, 12), 396, 408, 'graphite', bevel=1.2)
    k.lathe([(120, 11), (300, 11), (304, 8.6), (440, 8.6)], 'steel', segs=18)
    k.box(-10, 10, 316, 346, -11, 16, 'steel')
    mz = k.tube(12, 4.6, 436, 500, 'steel', segs=20)
    k.cut(mz, [k.box(-20, 20, 452 + i * 14, 459 + i * 14, -3.6, 3.6, 'steel', bevel=0) for i in range(3)])
    k.lathe([(434, 10.5), (436, 13), (441, 13), (443, 10.5)], 'steel', segs=18)
    # impugnature
    pistol_grip(k, -8, -56, 'sandgrip')
    guard(k, -14, 66, -60, 37, 'graphite')
    trigger(k, 18, -56)
    k.prism([(236, -27), (300, -27), (292, -44), (262, -52), (240, -40)], 27, 'sandgrip', bevel=4, seg=2)  # fermamano
    curved_mag(k, 99, -34, 192, 60, 30, 25, 'sand', base='poly', tilt=8)
    # calciolo
    k.cyl(15, -225, -60, 'steel', c=(0, 0, 2), segs=20)
    k.lathe([(-72, 19), (-62, 19)], 'steel', c=(0, 0, 2), segs=20)
    st = k.prism([(-118, 23), (-262, 25), (-274, 20), (-279, -100), (-270, -106), (-252, -104), (-178, -38), (-122, -22)], 32, 'sand', bevel=3.2, seg=2)
    if not k.lod or True:
        h = k.prism([(-258, -26), (-196, -26), (-256, -80)], 60, 'poly', bevel=0)
        k.cut(st, h)
    k.section(OCT(39, -20, 26, 10), -240, -128, 'sand', bevel=1.6, seg=2)
    k.prism([(-276, 24), (-291, 20), (-295, -98), (-279, -107)], 34, 'rubber', bevel=3.2, seg=2)
    k.box(-6, 6, -164, -140, -34, -20, 'poly', bevel=1.5)
    # comandi e viti
    for s in (1, -1):
        k.cyl(6.2, s * 16, s * 19.6, 'steel', 'x', (0, -18, -32), 16)
        k.box(s * 18.5 - 1.6, s * 18.5 + 1.6, -20, 2, -35, -29.5, 'steel', bevel=0.8, rot=None)
        k.screw(s * 16.4, 58, -22, 3.6, 'steel', s, 1.6)
        k.screw(s * 16.4, -44, -22, 3.6, 'steel', s, 1.6)
        k.screw(s * 16.4, 30, -52, 2.6, 'steel', s, 1.4)
        k.screw(s * 23.2, 155, 0, 2.6, 'steel', s, 1.2)
    k.cyl(4.6, 16, 20.5, 'steel', 'x', (0, 50, -48), 14)
    k.prism([(44, -20), (52, -20), (54, -36), (46, -42), (42, -36)], 39, 'steel', bevel=0.8)
    k.box(-16.9, 16.9, 84, 116, -61, -55, 'orange', bevel=0.4)
    red_dot(k, 22, 33.8)
    k.box(-9, 9, 368, 392, 33.5, 41, 'poly', bevel=1.2)
    k.socket('muzzle', (0, 502, 0))
    k.socket('eject', (20, 90, 3))
    k.socket('grip', (0, -30, -100))
    k.socket('support', (0, 268, -30))
    return {'bolt': (0, 90, 3), 'mag': (0, 99, -40), 'trigger': (0, 21, -56)}


def nibbio(k):
    """Mitraglietta: caricatore davanti al grilletto, calcio a stelo."""
    up = k.section([(-17.5, -22), (17.5, -22), (19, -16), (19, 10), (11, 24), (-11, 24), (-19, 10), (-19, -16)], -112, 122, 'poly', bevel=1.6, seg=2)
    k.cut(up, [k.box(14, 30, 6, 56, -8, 9, 'steel', bevel=0), k.box(-30, -13.5, 20, 108, 8.5, 14.5, 'steel', bevel=0)])
    k.part = 'bolt'
    k.box(7, 16, 0, 62, -7.4, 8.4, 'bolt', bevel=0.6)
    k.cyl(4.0, -34, -8, 'steel', 'x', (0, 98, 11.5), 14)
    k.lathe([(-35, 4.5), (-34, 6), (-25, 6), (-24, 4.5)], 'orange', 'x', (0, 98, 11.5), 14)
    k.part = 'body'
    k.prism([(-108, -20), (96, -20), (98, -74), (92, -86), (46, -80), (43, -64), (-20, -62), (-44, -56), (-108, -34)], 30, 'poly', bevel=1.8, seg=2)
    k.prism([(48, -30), (95, -30), (95, -80), (50, -74)], 34, 'poly', bevel=2.0, seg=2)
    for i in range(4):
        if not k.lod:
            k.prism([(54, -46 - i * 8), (89, -46 - i * 8), (89, -49.5 - i * 8), (54, -49.5 - i * 8)], 35.6, 'poly', bevel=0.7)
    k.rail(-104, 118, 23.4, 'graphite')
    # guscio anteriore con fermamano
    fg = k.section([(-13, -34), (13, -34), (20, -24), (20.5, 12), (13, 24), (-13, 24), (-20.5, 12), (-20, -24)], 122, 236, 'grip', bevel=2.4, seg=2)
    k.cut(fg, [k.prism([(136 + i * 24, -4), (148 + i * 24, -4), (152 + i * 24, 7), (140 + i * 24, 7)], 60, 'poly', bevel=0) for i in range(4)] + [k.cyl(13.5, 110, 250, 'poly', ch=0)])
    k.prism([(204, -32), (238, -28), (240, -48), (230, -58), (216, -50)], 26, 'poly', bevel=3.4, seg=2)
    k.section([(-14, -35), (14, -35), (21, -24), (21.5, 12), (14, 25), (-14, 25), (-21.5, 12), (-21, -24)], 118, 127, 'graphite', bevel=1.2)
    k.lathe([(110, 11), (250, 11), (252, 9)], 'steel', segs=18)
    mz = k.tube(11.5, 5, 250, 296, 'steel', segs=20)
    k.cut(mz, [k.cyl(3.2, -20, 20, 'steel', 'x', (0, 262 + i * 11, 0), 10, ch=0) for i in range(3)] + [k.cyl(3.2, -20, 20, 'steel', 'z', (0, 262 + i * 11, 0), 10, ch=0) for i in range(3)])
    pistol_grip(k, -28, -58, 'grip', lean=0.34, h=100, w=29, depth=42)
    guard(k, -34, 46, -61, 36, 'poly')
    trigger(k, -2, -57)
    curved_mag(k, 71, -36, 178, 36, 13, 23, 'graphite', ribs=0, base='poly', tilt=5)
    if not k.lod:  # feritoie con i colpi in vista
        k.part = 'mag'
        for i in range(4):
            t = 0.36 + i * 0.13
            y, z = 71 + 5 * t + 13 * t * t, -36 - 178 * t
            for s in (1, -1):
                k.cyl(2.6, s * 11, s * 12.1, 'brass', 'x', (0, y + 6, z), 10, ch=0.3)
        k.part = 'body'
    # calcio a stelo
    k.box(-16, 16, -122, -108, -30, 22, 'graphite', bevel=1.6)
    for s in (1, -1):
        k.cyl(4.2, -296, -96, 'steel', c=(s * 12, 0, 12), segs=12)
    k.prism([(-288, 26), (-302, 24), (-306, -86), (-300, -90), (-288, -86), (-285, -10)], 34, 'poly', bevel=2.6, seg=2)
    k.prism([(-301.5, 23), (-311, 20), (-315, -80), (-305.5, -84)], 31, 'rubber', bevel=2.2, seg=2)
    k.box(-17, 17, -236, -150, 8, 24, 'poly', bevel=5, seg=2)
    for s in (1, -1):
        k.cyl(6, s * 14, s * 18, 'steel', 'x', (0, -36, -36), 16)
        k.box(s * 17 - 1.5, s * 17 + 1.5, -38, -18, -39, -33.5, 'steel', bevel=0.8)
        k.screw(s * 14.8, 32, -28, 3.4, 'steel', s, 1.6)
        k.screw(s * 14.8, -88, -27, 3.4, 'steel', s, 1.6)
        k.screw(s * 20, 130, -14, 2.6, 'steel', s, 1.6)
    k.box(-15.4, 15.4, 30, 42, -52, -40, 'steel', bevel=1.4)
    red_dot(k, -58, 31.8)
    k.socket('muzzle', (0, 298, 0))
    k.socket('eject', (20, 32, 2))
    k.socket('grip', (0, -48, -100))
    k.socket('support', (0, 176, -36))
    return {'bolt': (0, 32, 3), 'mag': (0, 71, -40), 'trigger': (0, 1, -57)}


def vespa(k):
    """Pistola a percussore con carrello alleggerito."""
    k.part = 'slide'
    S = [(-12.8, -11), (12.8, -11), (12.8, 7), (8.6, 14), (-8.6, 14), (-12.8, 7)]
    sl = k.section(S, -76, 116, 'grey', bevel=1.0, seg=2)
    cuts = [k.box(2, 30, 14, 52, -1, 30, 'steel', bevel=0)]
    cuts += [k.cyl(8.2, 40, 130, 'steel', c=(0, 0, -1), ch=0, segs=18)]
    if not k.lod:
        for s in (1, -1):
            for i in range(6):
                y = -68 + i * 5.2
                cuts.append(k.prism([(y, -9.5), (y + 2.4, -9.5), (y + 4.9, 8), (y + 2.5, 8)], 3, 'steel', x=s * 13.4, bevel=0))
            for i in range(4):
                y = 84 + i * 5.2
                cuts.append(k.prism([(y, -9.5), (y + 2.4, -9.5), (y + 4.9, 8), (y + 2.5, 8)], 3, 'steel', x=s * 13.4, bevel=0))
        cuts.append(k.section([(-4.6, 9), (4.6, 9), (4.6, 20), (-4.6, 20)], 60, 104, 'steel', bevel=0))
    k.cut(sl, cuts)
    # mire: tacca e mirino con punti
    r = k.prism([(-72, 13), (-54, 13), (-56, 19.5), (-68, 20.5)], 21, 'steel', bevel=0.6)
    k.cut(r, k.box(-2.0, 2.0, -80, -50, 15.2, 30, 'steel', bevel=0))
    for s in (1, -1):
        k.cyl(1.35, -72.6, -70, 'white', c=(s * 5.4, 0, 17.3), segs=12, ch=0.2)
    k.prism([(100, 13), (110, 13), (108, 20.2), (102, 20.2)], 3.6, 'steel', bevel=0.4)
    k.cyl(1.35, 100.4, 102.6, 'orange', c=(0, 0, 17.4), segs=12, ch=0.2)
    k.part = 'body'
    k.tube(7.6, 4.6, 40, 119, 'bolt', c=(0, 0, -1), segs=20, depth=40)
    k.box(-9, 9.5, 8, 56, -9, 6.8, 'bolt', bevel=0.8)
    # fusto
    fr = [(108, -11), (-70, -11), (-86, -6), (-84, -15), (-66, -28), (-62, -44), (-78, -106), (-76, -116), (-27, -121), (-24, -112), (-10, -58), (-4, -44), (34, -40), (52, -30), (106, -28)]
    k.prism(fr, 25, 'poly', bevel=2.2, seg=2)
    k.prism([(-60, -40), (-9, -52), (-26, -110), (-74, -107)], 30, 'grip', bevel=5.0, seg=3, angle=50)
    if not k.lod:
        g = k.parts['body'][-2]
        k.cut(g, [k.box(-20, 20, 62 + i * 11, 67 + i * 11, -34, -26.2, 'poly', bevel=0) for i in range(4)])
    guard(k, -8, 52, -34, 33, 'poly', w=10, t=4.2)
    trigger(k, 16, -34, 24)
    k.part = 'mag'
    k.prism([(-16, -44), (-54, -36), (-73, -112), (-30, -116)], 20, 'steel', bevel=1.2)
    k.prism([(-24, -119), (-78, -114), (-81, -121), (-79, -127), (-26, -131), (-22, -126)], 27, 'poly', bevel=2.0, seg=2)
    k.part = 'body'
    k.prism([(-8, -14), (38, -14), (38, -18), (10, -20.5), (-8, -20)], 28.4, 'steel', bevel=0.8)
    k.cyl(3.8, -15.6, 15.6, 'steel', 'x', (0, 46, -19), 14)
    k.box(-15.2, 15.2, -8, 2, -45, -36, 'steel', bevel=1.6)
    for s in (1, -1):
        k.screw(s * 12.4, -46, -24, 2.4, 'steel', s, 1.2)
        k.screw(s * 14.8, -58, -96, 2.6, 'steel', s, 1.0)
    k.box(-3.2, 3.2, -79, -76, -8, 4, 'orange', bevel=0.4)
    k.socket('muzzle', (0, 121, -1))
    k.socket('eject', (13, 32, 8))
    k.socket('grip', (0, -46, -70))
    k.socket('support', (0, -40, -74))
    k.socket('sight', (0, 20, 18.6))
    return {'slide': (0, 0, 0), 'mag': (0, -40, -60), 'trigger': (0, 19, -34)}


def toro(k):
    """Fucile a pompa: legno, acciaio, portacartucce laterale."""
    rc = k.section([(-15, -42), (15, -42), (18, -36), (18, 6), (11, 20), (-11, 20), (-18, 6), (-18, -36)], -98, 116, 'steel', bevel=1.8, seg=2)
    k.cut(rc, [k.box(12, 30, 6, 80, -13, 9, 'steel', bevel=0)])
    k.part = 'bolt'
    k.box(5, 15.4, 0, 86, -12.4, 8.4, 'bolt', bevel=0.6)
    k.part = 'body'
    k.lathe([(100, 14), (128, 14), (134, 11.8), (506, 11.2)], 'steel', segs=22)
    k.tube(11.8, 9.2, 470, 520, 'steel', segs=22, depth=60)
    k.lathe([(100, 13), (428, 13), (430, 15), (448, 15), (452, 10), (458, 9)], 'steel', c=(0, 0, -27), segs=20)
    k.prism([(404, 14), (424, 14), (424, -42), (404, -42)], 12, 'steel', bevel=2.0)
    k.lathe([(404, 15), (424, 15)], 'steel', segs=20)
    k.lathe([(404, 16.5), (424, 16.5)], 'steel', c=(0, 0, -27), segs=20)
    # astina della pompa
    k.part = 'pump'
    p = k.section([(-12, -52), (12, -52), (22, -42), (23, -22), (17, -10), (-17, -10), (-23, -22), (-22, -42)], 186, 340, 'wood', bevel=3.0, seg=2)
    cuts = [k.cyl(13.6, 170, 360, 'wood', c=(0, 0, -27), ch=0)]
    if not k.lod:
        for i in range(9):
            y = 204 + i * 14
            cuts += [k.box(s * 20.4 - 0.0, s * 40, y, y + 5, -44, -18, 'wood', bevel=0) for s in (1, -1)]
    k.cut(p, cuts)
    for s in (1, -1):
        k.box(s * 13.6 - 1.4, s * 13.6 + 1.4, 96, 190, -31, -24, 'steel', bevel=0.5)
    k.lathe([(182, 16), (187, 16.5)], 'steel', c=(0, 0, -27), segs=18)
    k.lathe([(339, 16.5), (344, 16)], 'steel', c=(0, 0, -27), segs=18)
    k.part = 'body'
    # scatola di scatto e calcio
    k.prism([(70, -40), (-92, -40), (-92, -50), (-30, -58), (58, -54)], 26, 'graphite', bevel=1.6)
    guard(k, -86, -8, -54, 38, 'graphite', w=12)
    trigger(k, -52, -51)
    k.prism([(-94, 14), (-132, 6), (-338, 0), (-346, -8), (-352, -122), (-338, -128), (-196, -60), (-160, -62), (-150, -76), (-172, -140), (-168, -150), (-132, -156), (-124, -148), (-98, -72), (-86, -52), (-90, -40)], 34, 'wood', bevel=7.0, seg=3, angle=24)
    k.prism([(-349, -6), (-364, -8), (-370, -122), (-355, -130)], 33, 'rubber', bevel=3.0, seg=2)
    k.prism([(-344.5, -4), (-349.5, -4), (-355.5, -127), (-350.5, -127)], 33.6, 'white', bevel=0.4)
    k.box(-16.5, 16.5, -100, -92, -46, 16, 'steel', bevel=1.4)
    # portacartucce a sinistra
    k.box(-22.5, -17, -30, 104, -30, 2, 'poly', bevel=1.2)
    for i in range(5):
        y = -17 + i * 26.5
        k.cyl(9.6, -28, 26, 'shell', 'z', (-28.5, y, -10), 16)
        k.lathe([(-36, 9.4), (-35, 10.6), (-33, 10.6), (-32, 9.7), (-26, 9.7)], 'brass', 'z', (-28.5, y, -10), 16)
        k.lathe([(-20, 10.9), (-6, 10.9)], 'poly', 'z', (-28.5, y, -10), 16)
    # mire
    k.rail(-88, 60, 18.6, 'graphite')
    rs = k.section(OCT(24, 28, 50, 6), -66, -58, 'steel', bevel=0.9, seg=2)
    k.cut(rs, k.cyl(6.2, -90, -40, 'steel', c=(0, 0, 39.5), segs=20, ch=0))
    k.box(-10, 10, -76, -48, 26, 31, 'steel', bevel=1.0)
    k.prism([(470, 10), (498, 10), (496, 40.5), (488, 40.5)], 3.4, 'steel', bevel=0.5)
    k.box(-6.5, 6.5, 468, 500, 9, 15, 'steel', bevel=1.4)
    k.cyl(1.7, 484, 487.6, 'orange', c=(0, 0, 38.6), segs=12, ch=0.2)
    for s in (1, -1):
        k.screw(s * 12.8, 40, -47, 3.4, 'bolt', s, 1.6)
        k.screw(s * 12.8, -66, -47, 3.4, 'bolt', s, 1.6)
        k.screw(s * 17.6, 98, -22, 3.0, 'bolt', s, 1.4)
    k.cyl(3.6, -16, 16, 'orange', 'x', (0, 6, -48), 12)
    k.socket('muzzle', (0, 522, 0))
    k.socket('eject', (20, 44, 0))
    k.socket('grip', (0, -128, -100))
    k.socket('support', (0, 262, -54))
    k.socket('sight', (0, -60, 39.5))
    return {'bolt': (0, 44, 0), 'pump': (0, 262, -30), 'trigger': (0, -49, -51)}


def lince(k):
    """Fucile di precisione a otturatore su telaio."""
    k.lathe([(-146, 15), (-142, 17.5), (118, 17.5), (122, 15)], 'steel', segs=24)
    k.cut(k.parts['body'][-1], [k.box(6, 40, -14, 82, -9, 12, 'steel', bevel=0)])
    k.part = 'bolt'
    k.cyl(10.5, -166, 88, 'bolt', segs=20)
    k.lathe([(-196, 8), (-192, 12.5), (-168, 12.5), (-164, 10.5)], 'steel', segs=20)
    k.prism([(-150, -5), (-134, -5), (-134, 7), (-150, 7)], 20, 'steel', x=15, bevel=1.6)
    k.lathe([(0, 5.2), (34, 4.6)], 'steel', 'x', (0, 0, 0), 14)
    h = k.parts['bolt'][-1]
    h.data.transform(Matrix.Translation(Vector((18, -142, 0)) * MM) @ Matrix.Rotation(math.radians(38), 4, 'Y'))
    k.lathe([(-10, 4), (-8, 8), (-2, 10.4), (6, 10.4), (12, 7), (14, 3)], 'poly', 'x', (0, 0, 0), 18)
    h = k.parts['bolt'][-1]
    h.data.transform(Matrix.Translation(Vector((18 + 38 * math.cos(math.radians(38)), -142, -38 * math.sin(math.radians(38)))) * MM) @ Matrix.Rotation(math.radians(38), 4, 'Y'))
    k.part = 'body'
    # canna scanalata e freno di bocca
    bl = k.lathe([(110, 15), (150, 14.6), (240, 12.4), (640, 10.6)], 'steel', segs=24)
    if not k.lod:
        cs = []
        for i in range(6):
            a = 2 * math.pi * i / 6
            cs.append(k.lathe([(276, 0.4), (290, 3.2), (596, 3.2), (610, 0.4)], 'steel', c=(math.cos(a) * 13.2, 0, math.sin(a) * 13.2), segs=8))
        k.cut(bl, cs)
    br = k.section(OCT(34, -14, 14, 7), 636, 706, 'steel', bevel=1.2, seg=2)
    k.cut(br, [k.box(-30, 30, 648 + i * 18, 658 + i * 18, -8.5, 8.5, 'steel', bevel=0) for i in range(3)] + [k.cyl(5, 600, 730, 'steel', ch=0, segs=16)])
    k.lathe([(628, 12), (630, 14.5), (637, 14.5)], 'steel', segs=20)
    # telaio
    k.prism([(120, -8), (-148, -8), (-150, -40), (-120, -56), (-34, -60), (34, -60), (38, -76), (126, -72), (130, -40)], 38, 'olive', bevel=2.4, seg=2)
    fe = k.section([(-13, -44), (13, -44), (23, -32), (23, -6), (18, 2), (-18, 2), (-23, -6), (-23, -32)], 118, 380, 'olive', bevel=2.0, seg=2)
    cuts = [k.cyl(17.2, 90, 400, 'olive', ch=0, c=(0, 0, 3))]
    for i in range(5):
        y = 146 + i * 44
        cuts.append(k.prism([(y, -30), (y + 26, -30), (y + 32, -17), (y + 6, -17)], 70, 'olive', bevel=0))
    k.cut(fe, cuts)
    k.box(-11, 11, 120, 376, -40, -34, 'graphite', bevel=0)
    pistol_grip(k, -70, -56, 'grip', lean=0.22, h=112, w=31, depth=46)
    guard(k, -76, 36, -59, 36, 'graphite')
    trigger(k, -28, -56)
    k.part = 'mag'
    k.prism([(44, -44), (120, -44), (118, -138), (42, -132)], 27, 'graphite', bevel=1.8, seg=2)
    if not k.lod:
        for i in range(3):
            k.prism([(56 + i * 20, -78), (64 + i * 20, -78), (63 + i * 20, -124), (55 + i * 20, -122)], 29, 'graphite', bevel=1.0)
    k.prism([(38, -130), (122, -136), (122, -146), (38, -140)], 31, 'poly', bevel=2.0, seg=2)
    k.part = 'body'
    # calcio regolabile
    k.prism([(-146, -10), (-216, -10), (-232, -24), (-400, -30), (-404, -108), (-392, -120), (-300, -104), (-206, -52), (-148, -44)], 32, 'olive', bevel=3.4, seg=2)
    k.cut(k.parts['body'][-1], k.prism([(-256, -46), (-372, -48), (-376, -90), (-310, -84)], 60, 'olive', bevel=0))
    k.section([(-15, -22), (15, -22), (17, 4), (10, 16), (-10, 16), (-17, 4)], -384, -232, 'poly', bevel=4, seg=3)
    for y in (-352, -268):
        k.cyl(5, -34, -14, 'steel', 'z', (0, y, 0), 12)
    k.cyl(4.5, -426, -396, 'steel', c=(9, 0, -52), segs=12)
    k.cyl(4.5, -426, -396, 'steel', c=(-9, 0, -86), segs=12)
    k.prism([(-412, -14), (-430, -16), (-436, -122), (-418, -130)], 36, 'rubber', bevel=4, seg=2)
    # cannocchiale
    Z = 62
    k.rail(-128, 112, 16.4, 'steel')
    k.lathe([(-152, 19.5), (-148, 21.5), (-108, 21.5), (-100, 20), (-82, 15.4), (64, 15.4), (102, 27), (108, 29), (176, 29), (180, 27.5), (180, 24.5), (172, 24)], 'graphite', c=(0, 0, Z), segs=30)
    k.lathe([(-146, 22.6), (-120, 22.6)], 'rubber', c=(0, 0, Z), segs=30)
    k.lathe([(-152, 19.5), (-156, 19.2), (-156, 16.5), (-150, 16)], 'rubber', c=(0, 0, Z), segs=24)
    for y in (-56, 40):
        k.lathe([(y - 9, 18.6), (y + 9, 18.6)], 'steel', c=(0, 0, Z), segs=24, )
        k.box(-13, 13, y - 9, y + 9, 24, Z - 12, 'steel', bevel=1.4)
        for s in (1, -1):
            k.box(s * 20 - 3.4, s * 20 + 3.4, y - 8, y + 8, Z - 5, Z + 5, 'steel', bevel=1.0)
    k.box(-17, 17, -24, 12, Z - 17, Z + 17, 'graphite', bevel=4, seg=2)
    k.lathe([(14, 11), (18, 12.5), (31, 12.5), (33, 11)], 'graphite', 'z', (0, -6, Z), 24)
    k.lathe([(14, 11), (18, 12.5), (29, 12.5), (31, 11)], 'graphite', 'x', (0, -6, Z), 24)
    k.lathe([(-29, 11), (-27, 12.5), (-16, 12.5), (-14, 11)], 'graphite', 'x', (0, -6, Z), 24)
    k.lathe([(33, 5), (33.8, 5)], 'white', 'z', (0, -6, Z), 16)
    k.part = 'lens'
    k.lathe([(173, 24.4), (174, 24.4)], 'glass', c=(0, 0, Z), segs=24)
    k.lathe([(-153, 16.6), (-152, 16.6)], 'glass', c=(0, 0, Z), segs=24)
    k.part = 'body'
    # bipiede chiuso
    k.box(-16, 16, 344, 372, -58, -42, 'steel', bevel=1.6)
    for s in (1, -1):
        k.cyl(5.4, 190, 356, 'steel', c=(s * 12, 0, -55), segs=12)
        k.cyl(3.6, 160, 192, 'bolt', c=(s * 12, 0, -55), segs=12)
        k.lathe([(150, 6), (154, 7.5), (164, 7.5), (168, 5)], 'rubber', c=(s * 12, 0, -55), segs=14)
        k.screw(s * 18.6, 104, -26, 3.8, 'steel', s, 1.8)
        k.screw(s * 18.6, -20, -34, 3.8, 'steel', s, 1.8)
        k.screw(s * 18.6, -128, -28, 3.8, 'steel', s, 1.8)
        k.cyl(5, s * 17, s * 21.5, 'steel', 'x', (0, -104, -20), 14)
    k.socket('muzzle', (0, 708, 0))
    k.socket('eject', (18, 34, 4))
    k.socket('grip', (0, -94, -106))
    k.socket('support', (0, 236, -48))
    k.socket('sight', (0, -156, Z))
    return {'bolt': (0, 0, 0), 'mag': (0, 80, -60), 'trigger': (0, -25, -56)}


ARMS = {'falco': falco, 'nibbio': nibbio, 'vespa': vespa, 'toro': toro, 'lince': lince}


def build(name, lod):
    sc = reset()
    materials()
    k = Kit(lod)
    pv = ARMS[name](k)
    obs = k.finish(pv)
    return sc, k, obs


def preview(sc, name, out, tag=''):
    L = {'falco': 110, 'nibbio': 0, 'vespa': 20, 'toro': 80, 'lince': 140}[name] * MM
    W = {'falco': .84, 'nibbio': .68, 'vespa': .27, 'toro': .96, 'lince': 1.22}[name]
    studio(sc, key=(2.2, 0.6, 2.4), strength=0.55)
    z = {'vespa': -.05, 'nibbio': -.06}.get(name, -.045)
    shoot(sc, f'{out}/{name}{tag}_dx.png', (0, L, z), (2, L, z + 0.25), size=(1000, 460), ortho=W, samples=20)
    shoot(sc, f'{out}/{name}{tag}_fp.png', (0, L + W * .1, z + .02), (-W * .55, L - W * .95, z + W * .5), size=(1000, 560), lens=60, samples=20)


if __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else 'preview'
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 1024
    os.makedirs(out, exist_ok=True)
    sc, k, obs = build(name, 0)
    print('TRIS', name, 'lod0', tris(obs.values()), {n: tris([o]) for n, o in obs.items()}, flush=True)
    if mode == 'preview':
        preview(sc, name, out)
        sys.exit()
    core = [o for n, o in obs.items() if n != 'lens']
    unwrap(core)
    ims = bake_set(core, name, size, out)
    strip_uv_and_mats(core, final_material(name, ims))
    export(f'{out}/{name}.glb', list(obs.values()) + list(k.sockets.values()))
    preview(sc, name, out, '_baked')
    sc, k, obs = build(name, 1)
    lo = [o for n, o in obs.items() if n != 'lens']
    activate(lo)
    for o in lo:  # una sola mesh, senza pezzi mobili
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix()
    bpy.ops.object.join()
    o = bpy.context.object
    d = o.modifiers.new('d', 'DECIMATE')
    d.decimate_type = 'DISSOLVE'
    d.angle_limit = math.radians(4)
    apply_mods(o)
    t = o.modifiers.new('t', 'TRIANGULATE')
    apply_mods(o)
    n = tris([o])
    if n > 1500:
        d = o.modifiers.new('d', 'DECIMATE')
        d.ratio = 1500 / n
        apply_mods(o)
    vertex_colors([o])
    m = bpy.data.materials.new(name + '_tp')
    m.use_nodes = True
    strip_uv_and_mats([o], m)
    o.name = o.data.name = name + '_tp'
    print('TRIS', name, 'lod1', n, '->', tris([o]), flush=True)
    export(f'{out}/{name}_tp.glb', [o] + [k.sockets[s] for s in ('muzzle', 'grip', 'support')], colors=True)
