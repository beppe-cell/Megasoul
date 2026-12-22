"""Seconda serie di armi: raffica, mitragliatrice, semiautomatico, silenziata, revolver, doppietta, lanciagranate.
Disegni originali, canna sull'asse Y a z = 0, misure in mm. Si costruiscono con weapons.py."""
import math
from kit import *
from weapon_parts import *


def vipera(k):
    """Fucile a raffica corto: caricatore e otturatore dietro l'impugnatura."""
    sh = k.prism([(-326, 30), (-326, -78), (-312, -92), (-232, -82), (-218, -58), (-114, -58), (-100, -78), (-74, -66), (-56, -36), (70, -36), (80, -26), (80, 12), (60, 30)], 42, 'sage', bevel=4.0, seg=2)
    cuts = [k.box(14, 40, -204, -136, -6, 13, 'steel', bevel=0)]
    if not k.lod:
        cuts += [k.prism([(-296 + i * 15, 6), (-289 + i * 15, 6), (-294 + i * 15, -46), (-301 + i * 15, -46)], 5, 'sage', x=s * 21, bevel=0) for i in range(4) for s in (1, -1)]
        cuts += [k.prism([(-40, 2), (52, 2), (44, -14), (-32, -14)], 4, 'sage', x=s * 21, bevel=0) for s in (1, -1)]
    k.cut(sh, cuts)
    k.part = 'bolt'
    k.box(8, 19.4, -208, -132, -5.4, 12.4, 'bolt', bevel=0.6)
    k.part = 'body'
    k.box(20.4, 24.0, -206, -134, -12.6, -7.4, 'steel', bevel=0.8)
    k.prism([(-134, 14), (-126, 14), (-112, 2), (-112, -6), (-134, -6)], 47, 'graphite', bevel=1.4)
    # bocchettone e caricatore
    k.prism([(-216, -40), (-116, -40), (-112, -74), (-116, -82), (-214, -76)], 36, 'graphite', bevel=2.0, seg=2)
    curved_mag(k, -166, -46, 168, 60, 26, 25, 'graphite', ribs=5, base='poly', tilt=6)
    # guardamano
    fg = k.section([(-12, -40), (12, -40), (21, -28), (22, 10), (15, 24), (-15, 24), (-22, 10), (-21, -28)], 80, 256, 'sagegrip', bevel=2.6, seg=2)
    cu = [k.cyl(13.5, 60, 280, 'poly', ch=0)]
    for i in range(5):
        y = 102 + i * 29
        cu.append(k.prism([(y, 0), (y + 15, 0), (y + 20, 9), (y + 5, 9)], 60, 'poly', bevel=0))
    k.cut(fg, cu)
    k.section([(-13, -41), (13, -41), (22, -28), (23, 10), (16, 25), (-16, 25), (-23, 10), (-22, -28)], 76, 86, 'graphite', bevel=1.2)
    k.section([(-13, -41), (13, -41), (22, -28), (23, 10), (16, 25), (-16, 25), (-23, 10), (-22, -28)], 248, 258, 'graphite', bevel=1.2)
    k.prism([(226, -38), (256, -34), (258, -58), (246, -66), (232, -58)], 26, 'graphite', bevel=3.4, seg=2)
    k.lathe([(60, 10.5), (290, 10.5), (292, 8.6), (330, 8.6)], 'steel', segs=18)
    mz = k.tube(12.5, 4.6, 322, 378, 'steel', segs=20)
    k.cut(mz, [k.prism([(332 + i * 12, -4), (338 + i * 12, -4), (341 + i * 12, 4), (335 + i * 12, 4)], 40, 'steel', bevel=0) for i in range(3)])
    # ponte superiore con slitta e mire di riserva
    k.box(-11, 11, -214, 74, 28, 34, 'graphite', bevel=1.0)
    k.rail(-210, 246, 32.4, 'graphite')
    k.box(-9, 9, 214, 236, 40, 47, 'poly', bevel=1.2)
    k.box(-9, 9, -204, -182, 40, 47, 'poly', bevel=1.2)
    tube_dot(k, -14, 40.8)
    # poggiaguancia e calciolo
    k.prism([(-312, 29), (-222, 29), (-228, 38), (-304, 39)], 34, 'rubber', bevel=3.6, seg=3)
    k.prism([(-323, 32), (-338, 28), (-341, -74), (-325, -84)], 40, 'rubber', bevel=3.4, seg=2)
    # impugnatura e comandi
    pistol_grip(k, -8, -34, 'sagegrip', lean=0.36, h=108)
    guard(k, -14, 66, -36, 38, 'sage', w=13)
    trigger(k, 18, -32)
    k.lathe([(-34, 5), (-32, 6.6), (-24, 6.6), (-22, 4.4)], 'orange', 'x', (0, 58, 15), 14)
    k.box(-23.4, -19, 40, 200, 12, 18, 'steel', bevel=0.8)
    for s in (1, -1):
        k.cyl(6.4, s * 20, s * 24, 'steel', 'x', (0, -36, -20), 16)
        k.box(s * 22.6 - 1.6, s * 22.6 + 1.6, -38, -16, -23, -17.4, 'steel', bevel=0.8)
        k.screw(s * 21, -96, -48, 3.6, 'steel', s, 1.6)
        k.screw(s * 21, 66, -10, 3.6, 'steel', s, 1.6)
        k.screw(s * 21, -240, -56, 3.2, 'steel', s, 1.6)
        k.screw(s * 22.4, 92, -16, 2.6, 'steel', s, 1.2)
    k.box(-8, 8, -112, -102, -84, -70, 'steel', bevel=1.4)
    k.box(-18.4, 18.4, -204, -128, -83, -77.6, 'orange', bevel=0.4)
    k.socket('muzzle', (0, 380, 0))
    k.socket('eject', (22, -168, 4))
    k.socket('grip', (0, -30, -80))
    k.socket('support', (0, 168, -40))
    return {'bolt': (0, -170, 3), 'mag': (0, -166, -50), 'trigger': (0, 21, -32)}


def orso(k):
    """Mitragliatrice a nastro: scatola da 75 colpi, coperchio che si apre, bipiede chiuso."""
    rc = k.section([(-24, -40), (24, -40), (26, -34), (26, 14), (22, 20), (-22, 20), (-26, 14), (-26, -34)], -190, 132, 'graphite', bevel=1.6, seg=2)
    k.cut(rc, [k.box(20, 40, -40, 34, -24, -4, 'steel', bevel=0), k.box(-40, 0, 12, 92, 2, 30, 'steel', bevel=0)])
    k.part = 'bolt'
    k.box(14, 24, -44, 38, -23, -5, 'bolt', bevel=0.6)
    k.cyl(4.6, 22, 50, 'steel', 'x', (0, 96, -12), 14)
    k.lathe([(38, 4), (39, 6.6), (52, 6.6), (54, 4.6)], 'poly', 'x', (0, 96, -12), 16)
    k.part = 'body'
    k.box(25, 28.4, -10, 108, -15.6, -8.4, 'steel', bevel=0.6)
    # coperchio di alimentazione (si apre verso l'alto, cerniera davanti)
    k.part = 'cover'
    cv = k.section([(-25, 18), (25, 18), (25, 27), (17, 37), (-17, 37), (-25, 27)], -86, 124, 'graphite', bevel=1.8, seg=2)
    if not k.lod:
        k.cut(cv, [k.box(-12, 12, -70 + i * 26, -56 + i * 26, 35, 50, 'steel', bevel=0) for i in range(4)])
    k.rail(20, 110, 35.4, 'graphite')
    k.box(-9, 9, -98, -84, 20, 33, 'steel', bevel=2.0)
    k.part = 'body'
    k.cyl(5, -27, 27, 'steel', 'x', (0, 126, 24), 16)
    # vassoio e nastro
    k.box(-46, -24, 14, 90, -2, 4, 'steel', bevel=1.0)
    k.part = 'mag'
    k.prism([(-6, -46), (112, -46), (114, -134), (104, -146), (2, -146), (-8, -134)], 78, 'olive', x=-10, bevel=4.2, seg=2)
    if not k.lod:
        for i in range(4):
            k.box(-51.5, 31.5, 14 + i * 24, 20 + i * 24, -132, -62, 'olive', bevel=1.2)
    k.box(-50, 30, -10, 116, -52, -45, 'poly', bevel=1.6)
    k.box(-38, -20, 40, 66, -152, -144, 'steel', bevel=1.6)
    n = 9 if not k.lod else 4
    for i in range(n):  # cartucce del nastro, dalla scatola al vassoio
        t = i / (n - 1)
        a = t * 1.9
        x, z = -54 + 26 * math.sin(max(0, a - .55)) * t, -42 + 52 * t
        k.lathe([(20, 5.0), (62, 4.7), (70, 3.3), (78, 3.3)], 'brass', 'y', (x, 0, z), 12)
        if not k.lod:
            k.lathe([(77, 3.0), (84, 2.4), (92, .7)], 'gold', 'y', (x, 0, z), 10)
            k.lathe([(38, 5.9), (50, 5.9)], 'steel', 'y', (x, 0, z), 12)
    k.part = 'body'
    k.box(-30, 22, 0, 108, -47, -38, 'graphite', bevel=1.6)
    # canna, manicotto forato, presa gas
    k.lathe([(130, 15), (150, 15), (156, 12), (560, 10.8)], 'steel', segs=22)
    hs = k.tube(21.5, 18, 134, 404, 'graphite', segs=24, depth=268)
    if not k.lod:
        cs = []
        for i in range(8):
            for j in range(3):
                a = math.radians(60 * j)
                c = k.cyl(6.2, -40, 40, 'steel', 'x', (0, 0, 0), 12, ch=0)
                c.data.transform(Matrix.Translation(Vector((0, 160 + i * 31 + (j % 2) * 15.5, 0)) * MM) @ Matrix.Rotation(a, 4, 'Y'))
                cs.append(c)
        k.cut(hs, cs)
    k.lathe([(400, 18), (404, 22.6), (414, 22.6), (418, 18)], 'steel', segs=24)
    k.lathe([(132, 9), (446, 9), (450, 7)], 'steel', c=(0, 0, -30), segs=16)
    k.box(-9, 9, 430, 452, -38, 13, 'steel', bevel=2.0)
    mz = k.tube(14, 5, 548, 618, 'steel', segs=20)
    k.cut(mz, [k.box(-30, 30, 564 + i * 15, 571 + i * 15, -3.4, 3.4, 'steel', bevel=0) for i in range(3)] + [k.box(-3.4, 3.4, 564 + i * 15, 571 + i * 15, -30, 30, 'steel', bevel=0) for i in range(3)])
    # astina
    fg = k.section([(-14, -58), (14, -58), (24, -46), (25, -22), (-25, -22), (-24, -46)], 150, 344, 'poly', bevel=3.4, seg=3)
    if not k.lod:
        k.cut(fg, [k.box(s * 22.4, s * 40, 168 + i * 18, 174 + i * 18, -50, -28, 'poly', bevel=0) for i in range(9) for s in (1, -1)])
    # maniglia di trasporto
    k.box(-7, 7, 146, 166, 18, 34, 'steel', bevel=1.6)
    k.lathe([(140, 5), (142, 8.8), (228, 8.8), (232, 5)], 'poly', c=(27, 0, 40), segs=18)
    k.prism([(148, 22), (164, 22), (160, 44), (152, 44)], 30, 'steel', x=14, bevel=2.0)
    # bipiede chiuso sotto la canna
    k.box(-17, 17, 456, 476, -30, -10, 'steel', bevel=1.8)
    for s in (1, -1):
        k.cyl(5.2, 300, 460, 'steel', c=(s * 25, 0, -18), segs=12)
        k.lathe([(284, 5), (288, 8.5), (300, 8.5), (304, 5)], 'rubber', c=(s * 25, 0, -18), segs=14)
    # scatto e calcio
    k.prism([(-186, -38), (-6, -38), (-14, -60), (-150, -62), (-186, -56)], 32, 'graphite', bevel=1.8, seg=2)
    pistol_grip(k, -98, -56, 'grip', lean=0.32, h=108, w=31)
    guard(k, -104, -22, -58, 38, 'graphite', w=13)
    trigger(k, -72, -54)
    k.prism([(-186, 16), (-240, 14), (-400, 8), (-404, -106), (-392, -114), (-330, -86), (-230, -48), (-186, -44)], 34, 'poly', bevel=5.0, seg=3)
    k.cut(k.parts['body'][-1], k.prism([(-262, -8), (-374, -10), (-378, -80), (-340, -66)], 70, 'poly', bevel=0))
    k.prism([(-401, 10), (-416, 6), (-421, -104), (-404, -116)], 36, 'rubber', bevel=3.6, seg=2)
    # mire: diottra e mirino alto
    rs = k.section(OCT(26, 40, 66, 7), -128, -118, 'steel', bevel=0.9, seg=2)
    k.cut(rs, k.cyl(6.6, -160, -90, 'steel', c=(0, 0, 54), segs=20, ch=0))
    k.box(-13, 13, -140, -106, 18, 42, 'steel', bevel=1.8)
    k.prism([(424, 12), (446, 12), (442, 55), (434, 55)], 3.6, 'steel', bevel=0.5)
    k.box(-8, 8, 420, 450, 10, 20, 'steel', bevel=1.6)
    for s in (1, -1):
        k.prism([(428, 18), (442, 18), (440, 52), (434, 52)], 2.4, 'steel', x=s * 8.4, bevel=0.5)
        k.screw(s * 25.6, -160, -14, 4.0, 'steel', s, 1.8)
        k.screw(s * 25.6, -80, -30, 3.4, 'steel', s, 1.6)
        k.screw(s * 25.6, 118, -28, 4.0, 'steel', s, 1.8)
    k.cyl(1.9, 432.4, 435, 'orange', c=(0, 0, 53), segs=12, ch=0.2)
    k.socket('muzzle', (0, 620, 0))
    k.socket('eject', (26, -4, -14))
    k.socket('grip', (0, -120, -102))
    k.socket('support', (0, 246, -58))
    k.socket('sight', (0, -122, 54))
    return {'bolt': (0, -4, -14), 'cover': (0, 126, 24), 'mag': (-10, 54, -60), 'trigger': (0, -69, -54)}


def airone(k):
    """Semiautomatico di precisione: noce, acciaio brunito, ottica media."""
    up = k.section([(-17, -26), (17, -26), (18, -18), (18, 8), (11, 19), (-11, 19), (-18, 8), (-18, -18)], -112, 146, 'blued', bevel=1.8, seg=2)
    k.cut(up, [k.box(10, 40, 20, 98, -8, 12, 'steel', bevel=0)])
    k.part = 'bolt'
    k.box(5, 15.6, 16, 102, -7.4, 11.4, 'bolt', bevel=0.6)
    k.lathe([(12, 4.2), (34, 4.2), (36, 6), (44, 6), (46, 4)], 'steel', 'x', (0, 88, 2), 14)
    k.part = 'body'
    # canna con presa gas e compensatore
    k.lathe([(140, 14), (166, 14), (172, 11.4), (560, 9.4)], 'blued', segs=22)
    k.lathe([(150, 8), (430, 8), (434, 6)], 'blued', c=(0, 0, 21), segs=16)
    k.box(-8, 8, 416, 442, -8, 30, 'blued', bevel=2.0)
    br = k.tube(12.6, 4.8, 548, 606, 'steel', segs=20)
    k.cut(br, [k.cyl(3.4, -30, 30, 'steel', 'x', (0, 562 + i * 12, 0), 10, ch=0) for i in range(3)])
    k.prism([(520, 8), (538, 8), (534, 28), (528, 28)], 3.2, 'steel', bevel=0.5)
    # legno: astina sotto e copricanna sopra
    fe = k.section([(-12, -36), (12, -36), (21, -26), (22, -4), (18, 3), (-18, 3), (-22, -4), (-21, -26)], 140, 400, 'wood', bevel=3.6, seg=3, scale1=.90, c=(0, -4))
    cu = [k.cyl(15, 120, 420, 'wood', ch=0)]
    if not k.lod:
        cu += [k.prism([(236 + i * 34, -18), (256 + i * 34, -18), (260 + i * 34, -9), (240 + i * 34, -9)], 70, 'wood', bevel=0) for i in range(4)]
    k.cut(fe, cu)
    hg = k.section([(-17, 4), (17, 4), (16, 22), (9, 32), (-9, 32), (-16, 22)], 166, 330, 'wood', bevel=3.6, seg=3)
    k.cut(hg, k.cyl(14, 120, 420, 'wood', ch=0, c=(0, 0, 4)))
    k.section([(-13, -38), (13, -38), (22, -27), (23, -4), (17, 24), (9, 33), (-9, 33), (-17, 24), (-23, -4), (-22, -27)], 158, 168, 'blued', bevel=1.4, seg=2)
    k.section([(-12, -34), (12, -34), (20, -24), (21, -4), (16, 6), (-16, 6), (-21, -4), (-20, -24)], 394, 404, 'blued', bevel=1.4, seg=2)
    # scatto, caricatore, calcio in legno con foro per il pollice
    k.prism([(128, -24), (-108, -24), (-108, -44), (-60, -56), (30, -56), (40, -62), (122, -58)], 28, 'blued', bevel=1.8, seg=2)
    k.part = 'mag'
    k.prism([(48, -46), (118, -46), (122, -122), (54, -128)], 25, 'steel', bevel=1.8, seg=2)
    if not k.lod:
        for i in range(3):
            k.prism([(60 + i * 18, -70), (66 + i * 18, -70), (68 + i * 18, -118), (62 + i * 18, -118)], 27, 'steel', bevel=1.0)
    k.prism([(50, -124), (126, -118), (127, -128), (51, -134)], 29, 'poly', bevel=2.0, seg=2)
    k.part = 'body'
    guard(k, -62, 36, -55, 36, 'blued')
    trigger(k, -34, -52)
    pistol_grip(k, -62, -50, 'wood', lean=0.30, h=108, w=31, depth=44)
    k.prism([(-104, 10), (-130, 8), (-206, 12), (-372, 2), (-378, -106), (-364, -112), (-250, -76), (-196, -58), (-104, -46)], 33, 'wood', bevel=6.4, seg=3, angle=24)
    k.cut(k.parts['body'][-1], k.prism([(-150, -20), (-206, -18), (-226, -34), (-206, -48), (-152, -40)], 70, 'wood', bevel=0))
    k.section([(-13, 0), (13, 0), (15, 14), (8, 24), (-8, 24), (-15, 14)], -340, -214, 'poly', bevel=4, seg=3)
    k.prism([(-374, 4), (-390, 0), (-396, -104), (-378, -114)], 33, 'rubber', bevel=3.4, seg=2)
    k.box(-16.4, 16.4, -114, -102, -46, 14, 'blued', bevel=1.6)
    # ottica
    k.rail(-100, 130, 17.4, 'steel')
    for y in (-40, 42):
        k.lathe([(y - 9, 17.6), (y + 9, 17.6)], 'steel', c=(0, 0, 54), segs=24)
        k.box(-12, 12, y - 9, y + 9, 25, 42, 'steel', bevel=1.4)
    small_scope(k, 4, 54)
    for s in (1, -1):
        k.screw(s * 17.6, 126, -14, 3.6, 'bolt', s, 1.6)
        k.screw(s * 13.8, 26, -40, 3.4, 'bolt', s, 1.6)
        k.screw(s * 13.8, -88, -36, 3.4, 'bolt', s, 1.6)
        k.cyl(5, s * 17, s * 20, 'steel', 'x', (0, -92, -12), 14)
        k.cyl(3.4, s * 14, s * 17.4, 'brass', 'x', (0, -352, -60), 14)
    k.box(-15.4, 15.4, 36, 46, -72, -58, 'steel', bevel=1.4)
    k.socket('muzzle', (0, 608, 0))
    k.socket('eject', (18, 58, 4))
    k.socket('grip', (0, -84, -94))
    k.socket('support', (0, 262, -38))
    return {'bolt': (0, 58, 2), 'mag': (0, 84, -50), 'trigger': (0, -31, -52)}


def gufo(k):
    """Carabina silenziata: ricevitore a tubo, silenziatore grosso, calcio a filo."""
    rc = k.lathe([(-176, 16), (-172, 18.6), (124, 18.6), (128, 17)], 'graphite', segs=28)
    k.cut(rc, [k.box(8, 40, 6, 62, -6, 11, 'steel', bevel=0), k.box(-40, -8, 10, 112, 4, 10, 'steel', bevel=0)])
    k.part = 'bolt'
    k.cyl(14.4, 0, 66, 'bolt', segs=22)
    k.lathe([(-38, 4), (-37, 6), (-26, 6), (-24, 4), (-10, 4)], 'steel', 'x', (0, 100, 7), 14)
    k.part = 'body'
    k.lathe([(-184, 10), (-180, 17), (-172, 20), (-166, 20), (-164, 18)], 'steel', segs=26)
    if not k.lod:
        for i in range(3):
            k.lathe([(-150 + i * 9, 18.4), (-149 + i * 9, 19.8), (-146 + i * 9, 19.8), (-145 + i * 9, 18.4)], 'graphite', segs=28)
    # scatola di scatto
    k.prism([(-128, -10), (116, -10), (116, -52), (108, -70), (48, -66), (44, -52), (-30, -52), (-56, -46), (-128, -30)], 29, 'olive', bevel=2.0, seg=2)
    k.prism([(46, -34), (110, -34), (108, -76), (50, -72)], 33, 'olive', bevel=2.0, seg=2)
    curved_mag(k, 79, -40, 168, 35, 2, 23, 'steel', ribs=0, base='poly', tilt=3)
    if not k.lod:
        k.part = 'mag'
        for i in range(4):
            for s in (1, -1):
                k.cyl(2.8, s * 11, s * 12.1, 'brass', 'x', (0, 84, -100 - i * 20), 10, ch=0.3)
        k.part = 'body'
    pistol_grip(k, -24, -50, 'grip', lean=0.34, h=104, w=29, depth=43)
    guard(k, -30, 48, -51, 37, 'olive', w=12)
    trigger(k, 2, -48)
    # paramano a nido d'ape attorno al silenziatore
    fg = k.section(OCT(50, -27, 25, 13), 128, 268, 'olive', bevel=2.0, seg=2)
    cu = [k.cyl(20.4, 100, 300, 'poly', ch=0)]
    if not k.lod:
        for i in range(4):
            cu.append(k.box(-60, 60, 146 + i * 28, 162 + i * 28, -7, 7, 'olive', bevel=0))
    k.cut(fg, cu)
    k.lathe([(112, 20), (116, 23), (130, 23), (134, 20)], 'steel', segs=28)
    # silenziatore
    k.lathe([(124, 17), (130, 19.4), (426, 19.4), (430, 17.6)], 'steel', segs=30)
    k.tube(17.8, 5.4, 420, 437, 'steel', segs=30, depth=30)
    if not k.lod:
        for y in (282, 300, 318, 398, 408):
            k.lathe([(y, 19.2), (y + 1, 20.4), (y + 5, 20.4), (y + 6, 19.2)], 'graphite', segs=30)
    k.lathe([(336, 20.2), (378, 20.2)], 'rubber', segs=28)
    # slitta e punto rosso aperto
    k.box(-10, 10, -128, 116, 14, 22, 'graphite', bevel=1.4)
    k.rail(-124, 116, 20.4, 'graphite')
    red_dot(k, -48, 28.8)
    # calcio a filo ripiegabile
    k.box(-14, 14, -192, -176, -20, 15, 'steel', bevel=2.0)
    for s in (1, -1):
        k.cyl(4.2, -352, -186, 'steel', c=(s * 10, 0, 6), segs=12)
        k.lathe([(0, 4.2), (150, 4.2)], 'steel', 'y', (0, 0, 0), 12)
        o = k.parts['body'][-1]
        o.data.transform(Matrix.Translation(Vector((s * 10, -190, -14)) * MM) @ Matrix.Rotation(math.radians(180 + 24), 4, 'X'))
        k.screw(s * 14, 34, -28, 3.4, 'steel', s, 1.6)
        k.screw(s * 14, -112, -20, 3.4, 'steel', s, 1.6)
        k.cyl(6, s * 13.6, s * 17.6, 'steel', 'x', (0, -30, -30), 16)
        k.box(s * 16.4 - 1.5, s * 16.4 + 1.5, -32, -12, -33, -27.4, 'steel', bevel=0.8)
    k.prism([(-344, 14), (-356, 12), (-361, -92), (-348, -98), (-338, -90), (-336, 4)], 34, 'poly', bevel=3.0, seg=2)
    k.prism([(-355.5, 11), (-366, 7), (-371, -88), (-360.5, -92)], 31, 'rubber', bevel=2.6, seg=2)
    k.box(-16, 16, -300, -214, 2, 16, 'poly', bevel=4.6, seg=2)
    k.box(-15.6, 15.6, 38, 48, -62, -50, 'steel', bevel=1.4)
    k.socket('muzzle', (0, 438, 0))
    k.socket('eject', (19, 34, 3))
    k.socket('grip', (0, -46, -94))
    k.socket('support', (0, 200, -30))
    return {'bolt': (0, 33, 0), 'mag': (0, 79, -44), 'trigger': (0, 5, -48)}


def ariete(k):
    """Revolver pesante: canna con bindella, tamburo che esce a sinistra."""
    # canna, contrappeso e bindella ventilata
    k.lathe([(38, 12.5), (44, 11.6), (196, 10.8), (199, 9.4)], 'nickel', segs=26)
    k.tube(10.9, 5.6, 170, 200, 'nickel', segs=26, depth=60)
    k.prism([(38, -2), (192, -2), (199, -8), (196, -22), (186, -26), (38, -26)], 17, 'nickel', bevel=3.4, seg=3)
    rb = k.prism([(34, 8), (194, 8), (194, 16.5), (34, 16.5)], 7.4, 'nickel', bevel=0.8)
    if not k.lod:
        k.cut(rb, [k.box(-20, 20, 56 + i * 27, 74 + i * 27, 10.4, 13.6, 'nickel', bevel=0) for i in range(5)])
        k.box(-3.0, 3.0, 36, 178, 16, 17.4, 'steel', bevel=0.3)
    k.prism([(170, 15), (194, 15), (190, 24.6), (184, 24.6)], 3.4, 'steel', bevel=0.5)
    k.box(-1.75, 1.75, 182.4, 185, 19, 24.2, 'orange', bevel=0.2)
    # telaio: ponte sopra, base sotto, scudo dietro
    fr = [(44, 16.5), (-34, 16.5), (-47, 12), (-52, 2), (-60, -8), (-56, -20), (-62, -44), (-10, -50), (34, -47), (47, -44), (47, -28), (44, -22)]
    f = k.prism(fr, 21, 'nickel', bevel=2.6, seg=2)
    k.cut(f, k.box(-30, 30, -23.4, 23.4, -37.5, 10.8, 'nickel', bevel=0))
    k.box(-12.6, 12.6, -34, -22.6, -36, 12, 'nickel', bevel=3.0, seg=2)
    # tacca di mira
    r = k.prism([(-46, 15), (-24, 15), (-26, 21), (-42, 24.6)], 17, 'steel', bevel=0.6)
    k.cut(r, k.box(-1.9, 1.9, -60, -10, 19.8, 40, 'steel', bevel=0))
    for s in (1, -1):
        k.cyl(1.2, -45.2, -43, 'white', c=(s * 4.8, 0, 21.6), segs=12, ch=0.2)
    # tamburo a sei camere: l'asse sta 13,4 sotto la canna
    k.part = 'cyl'
    Z = -13.4
    cy = k.lathe([(-22.6, 20), (-21.4, 21.4), (20.6, 21.4), (22.6, 18.6)], 'nickel', c=(0, 0, Z), segs=36 if not k.lod else 36)
    cs = []
    for i in range(6):
        a = math.radians(60 * i)
        if not k.lod:
            cs.append(k.cyl(5.9, -40, 40, 'steel', c=(math.sin(a) * 13.4, 0, Z + math.cos(a) * 13.4), segs=14, ch=0))
            b = math.radians(60 * i + 30)
            cs.append(k.lathe([(-6, 0.4), (0, 4.4), (40, 4.4)], 'nickel', c=(math.sin(b) * 24.4, 0, Z + math.cos(b) * 24.4), segs=12))
    if cs:
        k.cut(cy, cs)
    k.cyl(4.2, 20, 27, 'steel', c=(0, 0, Z), segs=14)
    k.part = 'shells'
    for i in range(6):
        a = math.radians(60 * i)
        c = (math.sin(a) * 13.4, 0, Z + math.cos(a) * 13.4)
        k.lathe([(-24.4, 6.0), (-23.8, 6.8), (-22.7, 6.8), (-22.6, 5.6), (10, 5.5)], 'brass', c=c, segs=14)
        if not k.lod:
            k.lathe([(-24.9, 2.2), (-24.3, 2.4)], 'nickel', c=c, segs=10)
            k.lathe([(8, 5.4), (16, 4.6), (21, 2.4)], 'gold', c=c, segs=12)
    k.part = 'crane'
    k.prism([(22.8, -28), (40, -28), (40, -38), (22.8, -38)], 11, 'nickel', x=-5.6, bevel=1.4)
    k.box(-4.4, 4.4, 24, 34, -34, Z, 'nickel', bevel=1.4)
    k.lathe([(27, 3.6), (150, 3.6), (152, 2.4)], 'bolt', c=(0, 0, Z), segs=14)
    k.part = 'body'
    # cane e grilletto
    k.part = 'hammer'
    k.prism([(-34, 8), (-40, 14), (-52, 23), (-66, 26), (-68, 21), (-58, 14), (-54, 2), (-50, -10), (-40, -8)], 7, 'steel', bevel=1.2)
    k.part = 'body'
    guard(k, -14, 44, -42, 33, 'nickel', w=10, t=4.4)
    trigger(k, 14, -40, 24)
    # impugnatura in noce con medaglione
    k.prism([(-46, 0), (-58, -4), (-72, -10), (-66, -34), (-72, -66), (-92, -112), (-88, -124), (-42, -132), (-36, -122), (-36, -92), (-24, -58), (-12, -47), (-28, -20)], 22, 'nickel', bevel=3.0, seg=2)
    k.prism([(-55, -20), (-26, -46), (-28, -60), (-39, -92), (-39, -121), (-46, -129), (-86, -121), (-89, -111), (-69, -66), (-63, -36)], 33, 'wood', bevel=7.0, seg=4, angle=50)
    for s in (1, -1):
        k.cyl(4.4, s * 15, s * 17, 'gold', 'x', (0, -52, -48), 16)
        k.screw(s * 16.4, -62, -92, 3.0, 'steel', s, 0.8)
        k.screw(s * 10.4, -2, -43.6, 2.4, 'steel', s, 0.8)
    k.box(-14.6, -10, -38, -26, -10, 2, 'steel', bevel=1.4)
    k.socket('muzzle', (0, 202, 0))
    k.socket('eject', (-16, -20, -10))
    k.socket('grip', (0, -56, -78))
    k.socket('support', (0, -50, -82))
    k.socket('sight', (0, 20, 22.6))
    return {'cyl': (0, 0, Z), 'shells': (0, 0, Z), 'crane': (-9, 0, -34), 'hammer': (0, -46, -8), 'trigger': (0, 17, -40)}


def cinghiale(k):
    """Doppietta corta: canne affiancate che si aprono, noce e acciaio brunito."""
    # bascula
    rc = k.prism([(20, 15), (-54, 17), (-78, 8), (-96, -4), (-96, -40), (-60, -46), (-10, -44), (24, -36), (24, -20)], 41, 'nickel', bevel=3.4, seg=3)
    k.cut(rc, k.box(-30, 30, -6, 40, -22, 40, 'steel', bevel=0))
    k.box(-20.5, 20.5, -14, -4.6, -24, 15.4, 'steel', bevel=0.8)
    if not k.lod:  # fregi incisi sui fianchi
        for s in (1, -1):
            for r in (9, 13):
                k.lathe([(s * 20.0, r), (s * 20.9, r), (s * 20.9, r - 1.2), (s * 20.0, r - 1.2)], 'blued', 'x', (0, -42, -16), 26, cap=False)
            k.screw(s * 20.4, -42, -16, 4.6, 'blued', s, 0.8)
            k.screw(s * 20.4, -82, -22, 3.2, 'blued', s, 0.8)
            k.screw(s * 20.4, -12, -34, 3.2, 'blued', s, 0.8)
    k.prism([(-50, 14), (-26, 14), (-30, 18.5), (-58, 20.5), (-66, 18.5)], 8, 'steel', bevel=1.4, seg=2)  # chiavistello
    # canne, bindella, astina: un pezzo solo che ruota sulla cerniera
    k.part = 'barrel'
    for s in (1, -1):
        k.lathe([(-4, 13.2), (56, 13.2), (110, 11.6), (450, 10.8)], 'blued', c=(s * 11.6, 0, 0), segs=26)
        k.tube(11.0, 9.0, 430, 470, 'blued', c=(s * 11.6, 0, 0), segs=26, depth=70)
        if not k.lod:
            k.cut(k.parts['barrel'][-2], k.cyl(9.6, -30, 60, 'steel', c=(s * 11.6, 0, 0), segs=20, ch=0))
    k.box(-4.6, 4.6, 0, 466, 6, 13.6, 'blued', bevel=1.0)
    k.box(-5, 5, 20, 466, -11, -5, 'blued', bevel=1.0)
    k.box(-9, 9, -3, 50, -26, -6, 'steel', bevel=1.6)
    k.lathe([(462, 2.6), (464, 2.6)], 'gold', 'y', (0, 0, 16), 14)
    k.lathe([(13, 1.6), (15.6, 2.3), (17.4, 1.4)], 'gold', 'z', (0, 458, 0), 14)
    fe = k.section([(-13, -38), (13, -38), (24, -27), (27, -10), (25, -1), (-25, -1), (-27, -10), (-24, -27)], 28, 236, 'wood', bevel=5.0, seg=3, scale1=.80, c=(0, -6))
    cu = [k.cyl(12.8, 20, 260, 'wood', c=(s * 11.6, 0, 0), ch=0) for s in (1, -1)]
    if not k.lod:
        cu += [k.prism([(78 + i * 12, -34), (81 + i * 12, -34), (90 + i * 12, -12), (87 + i * 12, -12)], 2.2, 'wood', x=s * 24.6, bevel=0) for i in range(9) for s in (1, -1)]
    k.cut(fe, cu)
    k.prism([(232, -6), (246, -8), (243, -24), (230, -30)], 30, 'steel', bevel=3.0, seg=2)
    k.part = 'shells'
    for s in (1, -1):
        k.lathe([(-5.8, 9.4), (-5.2, 11.2), (-3.4, 11.2), (-3.2, 9.4), (8, 9.3)], 'brass', c=(s * 11.6, 0, 0), segs=18)
        k.lathe([(8, 9.2), (52, 9.2), (54, 8)], 'shell', c=(s * 11.6, 0, 0), segs=18)
        if not k.lod:
            k.lathe([(-6.3, 2.6), (-5.7, 2.8)], 'nickel', c=(s * 11.6, 0, 0), segs=10)
    k.part = 'body'
    k.cyl(5.4, -22, 22, 'steel', 'x', (0, 14, -29), 18)
    # cani esterni
    k.part = 'hammer'
    for s in (1, -1):
        k.prism([(-34, -10), (-28, 6), (-24, 22), (-34, 30), (-46, 34), (-46, 29), (-36, 22), (-40, 8), (-46, -8)], 5, 'steel', x=s * 14, bevel=1.2)
    k.part = 'body'
    # scatto
    guard(k, -102, -20, -42, 37, 'steel', w=12)
    trigger(k, -58, -42)
    k.prism([(-84, -42), (-77, -42), (-79, -52), (-76, -64), (-80, -65), (-84, -52)], 7, 'bolt', bevel=1.2)
    # calcio
    k.prism([(-92, 6), (-132, -2), (-318, -10), (-326, -18), (-332, -126), (-318, -132), (-196, -70), (-160, -72), (-150, -84), (-168, -138), (-164, -148), (-130, -154), (-122, -146), (-100, -84), (-88, -58), (-90, -40)], 35, 'wood', bevel=7.4, seg=3, angle=24)
    k.prism([(-321, -12), (-340, -14), (-346, -128), (-327, -134)], 34, 'rubber', bevel=3.0, seg=2)
    k.box(-17, 17, -99, -91, -50, 7, 'steel', bevel=1.6)
    k.socket('muzzle', (0, 472, 0))
    k.socket('eject', (0, -20, 14))
    k.socket('grip', (0, -128, -104))
    k.socket('support', (0, 150, -38))
    k.socket('sight', (0, -40, 23.0))
    return {'barrel': (0, 14, -29), 'shells': (0, 14, -29), 'hammer': (0, -40, -8), 'trigger': (0, -55, -42)}


def riccio(k):
    """Lanciagranate da 40 mm a un colpo: canna grossa che si apre in avanti."""
    # telaio
    k.prism([(22, 32), (-60, 32), (-92, 22), (-104, 4), (-104, -40), (-60, -56), (24, -54), (30, -40), (30, 20)], 46, 'graphite', bevel=3.4, seg=2)
    k.cut(k.parts['body'][-1], k.cyl(29.5, -4, 60, 'steel', segs=32, ch=0))
    k.prism([(-84, 20), (0, 20), (-8, -26), (-76, -26)], 49, 'graphite', bevel=1.4)
    k.cyl(8.5, -25, 25, 'steel', 'x', (0, 14, -42), 20)
    # canna girevole
    k.part = 'barrel'
    b = k.lathe([(-3, 28.6), (16, 28.6), (19, 27), (262, 27), (264, 29.6), (284, 29.6), (287, 28)], 'steel', segs=36)
    if not k.lod:
        k.cut(b, [k.cyl(20.8, -30, 330, 'steel', segs=32, ch=0)])
        for i in range(8):  # rigatura
            a = 2 * math.pi * i / 8
            k.lathe([(6, 1.0), (283, 1.0)], 'steel', c=(math.cos(a) * 20.6, 0, math.sin(a) * 20.6), segs=6)
    k.prism([(4, -24), (30, -24), (34, -50), (8, -54)], 20, 'steel', bevel=2.4, seg=2)
    fg = k.section([(-15, -40), (15, -40), (29, -27), (31, 0), (27, 17), (-27, 17), (-31, 0), (-29, -27)], 52, 226, 'olive', bevel=4.0, seg=3)
    cu = [k.cyl(27.2, 30, 250, 'olive', ch=0, segs=32)]
    if not k.lod:
        cu += [k.box(s * 29.2, s * 60, 74 + i * 22, 82 + i * 22, -20, 4, 'olive', bevel=0) for i in range(6) for s in (1, -1)]
    k.cut(fg, cu)
    k.lathe([(230, 28.8), (240, 28.8)], 'orange', segs=34)
    k.prism([(256, 26), (276, 26), (272, 58), (264, 58)], 3.6, 'steel', bevel=0.6)
    k.box(-8, 8, 252, 280, 25, 34, 'steel', bevel=1.6)
    k.cyl(2.0, 262.6, 265, 'orange', c=(0, 0, 56), segs=12, ch=0.2)
    k.part = 'shells'
    k.lathe([(-5, 19), (-4.4, 21.6), (-2, 21.6), (-1.8, 20.2), (44, 20.2)], 'bolt', segs=28)
    k.lathe([(44, 20), (50, 20), (62, 17.4), (72, 12), (77, 5)], 'gold', segs=28)
    k.lathe([(30, 20.4), (36, 20.4)], 'white', segs=28)
    if not k.lod:
        k.lathe([(-5.6, 4), (-5, 4.4)], 'brass', segs=14)
    k.part = 'body'
    # mira a foglia
    k.box(-13, 13, -46, -22, 31, 38, 'steel', bevel=1.4)
    rs = k.section(OCT(28, 37, 68, 5), -38, -32, 'steel', bevel=0.8, seg=2)
    k.cut(rs, k.section([(-7.6, 46), (7.6, 46), (7.6, 63), (-7.6, 63)], -60, -10, 'steel', bevel=0))
    k.box(-0.9, 0.9, -36.6, -33.4, 44, 54.6, 'steel', bevel=0)
    # impugnatura, scatto, calcio
    pistol_grip(k, -46, -50, 'grip', lean=0.34, h=108, w=31, depth=46)
    guard(k, -52, 26, -54, 38, 'graphite', w=13)
    trigger(k, -18, -52)
    k.cyl(13, -252, -92, 'steel', c=(0, 0, -8), segs=22)
    k.section(OCT(37, -30, 14, 10), -262, -168, 'olive', bevel=2.4, seg=2)
    k.prism([(-246, 13), (-290, 13), (-298, -98), (-284, -104), (-262, -62), (-246, -28)], 34, 'olive', bevel=3.4, seg=2)
    k.prism([(-287, 16), (-304, 12), (-311, -98), (-295, -108)], 37, 'rubber', bevel=3.6, seg=2)
    for s in (1, -1):
        k.cyl(6.4, s * 23, s * 28, 'steel', 'x', (0, -72, -34), 16)
        k.box(s * 26.4 - 1.6, s * 26.4 + 1.6, -74, -52, -37, -31, 'steel', bevel=0.8)
        k.screw(s * 24.2, -70, 8, 3.8, 'steel', s, 1.8)
        k.screw(s * 24.2, -14, 8, 3.8, 'steel', s, 1.8)
        k.screw(s * 22.6, -92, -14, 3.4, 'steel', s, 1.6)
    k.prism([(-30, 33), (-6, 33), (-10, 41), (-20, 43)], 10, 'orange', x=17, bevel=1.4)
    k.socket('muzzle', (0, 288, 0))
    k.socket('eject', (0, -20, 10))
    k.socket('grip', (0, -68, -96))
    k.socket('support', (0, 146, -42))
    k.socket('sight', (0, -35, 55.6))
    return {'barrel': (0, 14, -42), 'shells': (0, 14, -42), 'trigger': (0, -15, -52)}
