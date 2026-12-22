"""Pezzi comuni a tutte le armi: materiali, caricatori, grilletto, impugnatura, mirini. Misure in mm, canna sull'asse Y."""
import math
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
    Mat('sage', (0.108, 0.122, 0.108), rough=0.58, wear=0.35, wear_color=(0.27, 0.28, 0.26), grain=0.24)
    Mat('sagegrip', (0.094, 0.106, 0.094), rough=0.72, wear=0.15, wear_color=(0.22, 0.23, 0.21), stipple=1.0, stipple_scale=560, grain=0.1)
    Mat('blued', (0.034, 0.038, 0.050), metal=0.95, rough=0.24, wear=0.45, wear_color=(0.42, 0.42, 0.43), scratch=0.15, grain=0.03)
    Mat('nickel', (0.37, 0.36, 0.34), metal=1.0, rough=0.42, wear=0.2, wear_color=(0.56, 0.56, 0.56), scratch=0.2, grain=0.03)
    Mat('gold', (0.70, 0.46, 0.12), metal=0.9, rough=0.32, wear=0.1, mottling=0.1)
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


def tube_dot(k, y, z, mat='graphite'):
    """Punto rosso a tubo, base a z (sopra la slitta). Asse ottico a z + 30."""
    Z = z + 30
    k.box(-12, 12, y, y + 44, z, z + 10, mat, bevel=1.2)
    k.box(-8, 8, y + 6, y + 38, z + 9, Z - 14, mat, bevel=1.6)
    k.cyl(5, 14, 19, 'steel', 'x', (0, y + 22, z + 4.5), 14)
    t = k.lathe([(y - 26, 19.4), (y - 24, 20.6), (y - 8, 20.6), (y - 5, 18.2), (y + 50, 18.2), (y + 53, 20.6), (y + 70, 20.6), (y + 72, 19.4)], mat, c=(0, 0, Z), segs=30)
    k.cut(t, k.cyl(16.4, y - 60, y + 100, mat, c=(0, 0, Z), segs=28, ch=0))
    k.lathe([(17, 8.5), (19, 9.5), (29, 9.5), (30.5, 8.5)], mat, 'x', (0, y + 24, Z), 20)
    k.lathe([(17, 7.5), (18, 8.5), (26, 8.5), (27.5, 7.5)], mat, 'z', (0, y + 24, Z), 20)
    k.part = 'lens'
    k.lathe([(y + 60, 16.8), (y + 61, 16.8)], 'glass', c=(0, 0, Z), segs=24)
    k.part = 'body'
    k.socket('sight', (0, y + 24, Z))


def small_scope(k, y, z, mat='graphite'):
    """Cannocchiale medio: y = centro, z = asse. Oculare a y - 118."""
    k.lathe([(y - 118, 18.5), (y - 114, 20.5), (y - 82, 20.5), (y - 74, 18.5), (y - 60, 14.6), (y + 52, 14.6), (y + 78, 21), (y + 84, 22.5), (y + 122, 22.5), (y + 125, 21.4), (y + 125, 19), (y + 118, 18.6)], mat, c=(0, 0, z), segs=30)
    k.lathe([(y - 108, 21.6), (y - 88, 21.6)], 'rubber', c=(0, 0, z), segs=30)
    k.lathe([(y - 118, 18.5), (y - 122, 18.2), (y - 122, 15.6), (y - 116, 15)], 'rubber', c=(0, 0, z), segs=24)
    k.box(-15, 15, y - 18, y + 14, z - 15, z + 15, mat, bevel=4, seg=2)
    k.lathe([(12, 9.5), (15, 11), (26, 11), (28, 9.5)], mat, 'z', (0, y - 2, z), 22)
    k.lathe([(12, 9.5), (15, 11), (25, 11), (27, 9.5)], mat, 'x', (0, y - 2, z), 22)
    k.lathe([(-25, 9.5), (-23, 11), (-14, 11), (-12, 9.5)], mat, 'x', (0, y - 2, z), 22)
    k.part = 'lens'
    k.lathe([(y + 119, 19), (y + 120, 19)], 'glass', c=(0, 0, z), segs=24)
    k.lathe([(y - 119, 15.6), (y - 118, 15.6)], 'glass', c=(0, 0, z), segs=24)
    k.part = 'body'
    k.socket('sight', (0, y - 122, z))
