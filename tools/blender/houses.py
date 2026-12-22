"""Edifici, arredi e oggetti della mappa. Ogni funzione lavora in coordinate locali: fronte su y = 0, angolo in (0, 0)."""
import math
import numpy as np
from build import *

T = 0.25
H = 3.0
DW, DH = 1.25, 2.2          # porte
WHITE, CREAM, OCHRE, PINK, SAGE, SKY = (.97, .95, .90), (.98, .89, .73), (.95, .77, .50), (.92, .68, .55), (.78, .82, .68), (.76, .84, .88)
DARK, STEEL, GREEN, BLUE, RED, YEL = (.16, .17, .18), (.42, .44, .46), (.24, .36, .27), (.22, .38, .50), (.60, .16, .12), (.85, .62, .15)


class Room:
    def __init__(self, x0, y0, x1, y1, z, doors=()):
        self.r, self.z, self.doors, self.used = (x0, y0, x1, y1), z, list(doors), []


def rect_hit(a, b, m=0.0):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def against(b, rng, room, w, d, fn, gap=0.03, tries=24):
    """Appoggia un mobile largo w e profondo d a una parete libera della stanza."""
    x0, y0, x1, y1 = room.r
    for _ in range(tries):
        s = int(rng.integers(4))
        L = (x1 - x0) if s % 2 == 0 else (y1 - y0)
        if L < w + .1: continue
        o = rng.uniform(.05, L - w - .05)
        if s == 0: r, p = (x0 + o, y0 + gap, x0 + o + w, y0 + gap + d), (x0 + o, y0 + gap, 0)
        elif s == 2: r, p = (x1 - o - w, y1 - gap - d, x1 - o, y1 - gap), (x1 - o, y1 - gap, 180)
        elif s == 1: r, p = (x1 - gap - d, y0 + o, x1 - gap, y0 + o + w), (x1 - gap, y0 + o, 90)
        else: r, p = (x0 + gap, y1 - o - w, x0 + gap + d, y1 - o), (x0 + gap, y1 - o, -90)
        if any(rect_hit(r, u, .12) for u in room.used): continue
        if any(rect_hit(r, (dx - .85, dy - .85, dx + .85, dy + .85)) for dx, dy in room.doors): continue
        room.used.append(r)
        with b.push(p[0], p[1], room.z, rz=p[2]):
            fn(b, w, d, rng)
        return True
    return False


def free_spot(b, rng, room, rare=0, tries=30):
    x0, y0, x1, y1 = room.r
    for _ in range(tries):
        x, y = rng.uniform(x0 + .45, x1 - .45), rng.uniform(y0 + .45, y1 - .45)
        r = (x - .28, y - .28, x + .28, y + .28)
        if not any(rect_hit(r, u, .1) for u in room.used):
            room.used.append(r)
            b.spot(x, y, room.z, rare)
            return True


# ------------------------------------------------------------------ arredi
def table(b, w, d, rng, h=.76, t='wood', c=(.52, .36, .22)):
    b.box(0, w, 0, d, h - .05, h, 'planks', c, skip='', dens=.8)
    for x in (.06, w - .12):
        for y in (.06, d - .12):
            b.box(x, x + .06, y, y + .06, 0, h - .05, 'wood', c, skip='bt', dens=.4)


def chair(b, w=.44, d=.46, rng=None, c=(.45, .30, .18)):
    b.box(0, w, 0, d, .42, .46, 'wood', c, dens=.5, skip='')
    b.box(0, w, 0, .04, .46, .94, 'wood', c, dens=.5)
    for x in (0, w - .04):
        for y in (0, d - .04):
            b.box(x, x + .04, y, y + .04, 0, .42, 'wood', c, skip='bt', dens=.3, solid=False)


def dining(b, w, d, rng):
    with b.push(.0, .5): table(b, w, d - 1.0, rng)
    b.spot(w / 2, d / 2, .78)
    for x in (w * .25, w * .75):
        with b.push(x - .22, .0): chair(b)
        with b.push(x + .22, d, rz=180): chair(b)


def sofa(b, w, d, rng, c=None):
    c = c or [(.35, .42, .46), (.55, .30, .22), (.46, .42, .34), (.30, .36, .27)][int(rng.integers(4))]
    b.box(0, w, 0, d, .08, .42, 'fabric', c)
    b.box(0, w, 0, .24, .42, .86, 'fabric', c)
    for x in (0, w - .2): b.box(x, x + .2, .24, d, .42, .62, 'fabric', c)
    n = 2 if w < 2 else 3
    k = (w - .4) / n
    for i in range(n): b.box(.2 + i * k + .015, .2 + (i + 1) * k - .015, .26, d + .02, .42, .54, 'fabric', tuple(v * 1.15 for v in c), solid=False)


def bed(b, w, d, rng):
    c = [(.75, .72, .66), (.42, .50, .58), (.62, .40, .32)][int(rng.integers(3))]
    b.box(0, w, 0, .07, 0, 1.0, 'wood', (.40, .27, .17))
    b.box(0, w, .07, d, .12, .34, 'wood', (.44, .30, .19))
    b.box(.03, w - .03, .08, d - .03, .34, .54, 'fabric', (.93, .91, .86))
    b.box(.0, w, .75, d, .36, .575, 'fabric', c, solid=False)
    k = 1 if w < 1.2 else 2
    for i in range(k):
        q = w / k
        b.box(i * q + .1, (i + 1) * q - .1, .12, .55, .54, .66, 'fabric', (.97, .96, .93), solid=False)


def wardrobe(b, w, d, rng):
    c = [(.55, .38, .24), (.80, .76, .68), (.36, .24, .16)][int(rng.integers(3))]
    b.box(0, w, 0, d, 0, 2.05, 'wood', c)
    n = max(2, round(w / .6))
    for i in range(n): b.box(i * w / n + .02, (i + 1) * w / n - .02, d, d + .02, .1, 1.98, 'wood', tuple(v * 1.08 for v in c), solid=False, skip='bn')


def shelf(b, w, d, rng, h=1.9, c=(.50, .36, .23), goods=True):
    for x in (0, w - .04): b.box(x, x + .04, 0, d, 0, h, 'wood', c)
    b.quad((0, .01, 0), (w, .01, 0), (w, .01, h), (0, .01, h), 'planks', c, visible=False, solid=True)
    b.quad((w, .015, 0), (0, .015, 0), (0, .015, h), (w, .015, h), 'planks', c, solid=False)
    n = 4
    for i in range(n + 1):
        z = .08 + i * (h - .12) / n
        b.box(.04, w - .04, 0, d, z, z + .035, 'planks', c, skip='ew', dens=.7)
        if goods and i < n:
            x = .08
            while x < w - .25:
                k = rng.uniform(.10, .30)
                if rng.random() < .72:
                    hh = rng.uniform(.10, (h - .12) / n - .10)
                    tint = [(.62, .22, .16), (.24, .38, .46), (.78, .70, .52), (.32, .42, .26), (.50, .38, .26), (.82, .80, .74)][int(rng.integers(6))]
                    b.box(x, x + k, .05, d - rng.uniform(.04, .12), z + .035, z + .035 + hh, 'fabric' if rng.random() < .4 else 'wood', tint, solid=False, dens=.6)
                x += k + rng.uniform(.02, .10)


def kitchen(b, w, d, rng):
    c = [(.85, .82, .74), (.40, .50, .46), (.62, .44, .30)][int(rng.integers(3))]
    b.box(0, w, 0, d - .04, .08, .88, 'wood', c)
    b.box(-.0, w, 0, d, .88, .93, 'stone', (.95, .93, .90))
    n = max(2, round(w / .6))
    for i in range(n): b.box(i * w / n + .02, (i + 1) * w / n - .02, d - .04, d - .02, .14, .84, 'wood', tuple(v * .93 for v in c), solid=False, skip='bn', dens=.6)
    b.box(0, w, 0, .34, 1.5, 2.15, 'wood', c, skip='')
    b.box(w * .62, w * .62 + .55, .1, .52, .93, .945, 'metal', DARK, solid=False, dens=.5)
    b.spot(w * .3, .35, .95)


def desk(b, w, d, rng):
    table(b, w, d, rng, c=(.62, .60, .56))
    b.box(w - .45, w - .05, .08, d - .08, .05, .70, 'metal', STEEL)
    b.box(w * .3, w * .3 + .5, .12, .16, .88, 1.2, 'metal', DARK, solid=False)
    b.box(w * .3 + .2, w * .3 + .3, .10, .20, .76, .88, 'metal', DARK, solid=False, dens=.3)
    b.spot(w * .7, d * .6, .78)
    with b.push(w * .55, d + .62, rz=180): chair(b, c=(.25, .26, .28))


def crate(b, s=1.0, tint=(1, 1, 1), z=0):
    L = LAYERS['crate'][1]
    f = [[(0, 0), (s, 0), (s, s), (0, s)]]
    # la cornice della texture deve cadere sui bordi: coordinate scalate al lato
    li = LAYERS['crate']
    LAYERS['crate'] = (li[0], s)
    b.box(0, s, 0, s, z, z + s, 'crate', tint)
    LAYERS['crate'] = li


def crates(b, w, d, rng):
    s = min(w, d)
    crate(b, s * .98, (rng.uniform(.85, 1.05),) * 3)
    if rng.random() < .45:
        with b.push(s * .12, s * .1, 0, rz=rng.uniform(-6, 10)): crate(b, s * .7, z=s * .98)
    else:
        b.spot(s / 2, s / 2, s)


def barrel(b, x, y, tint=BLUE, z=0):
    b.cyl(x, y, z, z + .88, .29, 'metal', tint, n=14)
    for k in (.28, .58): b.cyl(x, y, z + k, z + k + .035, .302, 'metal', tuple(v * .8 for v in tint), n=14, cap=False, solid=False, dens=.4)


def bunk(b, w, d, rng):
    for x in (0, w - .05):
        for y in (0, d - .05): b.box(x, x + .05, y, y + .05, 0, 1.75, 'metal', (.30, .34, .30), skip='b', dens=.4)
    for z in (.42, 1.38):
        b.box(0, w, 0, d, z - .06, z, 'metal', (.30, .34, .30), skip='', dens=.6)
        b.box(.03, w - .03, .03, d - .03, z, z + .13, 'fabric', (.42, .46, .34))
        b.box(.1, w - .1, .06, .42, z + .13, z + .22, 'fabric', (.85, .84, .78), solid=False)


def locker(b, w, d, rng):
    n = max(1, round(w / .4))
    b.box(0, w, 0, d, .05, 1.85, 'metal', (.38, .44, .42))
    for i in range(n): b.box(i * w / n + .015, (i + 1) * w / n - .015, d, d + .015, .1, 1.8, 'metal', (.44, .50, .48), solid=False, skip='bn', dens=.6)


def rack(b, w, d, rng):
    """Scaffale industriale con pallet e casse."""
    for x in (0, w - .08):
        for y in (0, d - .08): b.box(x, x + .08, y, y + .08, 0, 4.2, 'metal', (.20, .32, .52), skip='b', dens=.4)
    for z in (1.45, 2.95):
        for y in (.0, d - .06): b.box(.08, w - .08, y, y + .06, z - .12, z, 'metal', (.85, .42, .10), skip='ew', dens=.4)
        b.box(.05, w - .05, .05, d - .05, z, z + .03, 'planks', WHITE, skip='')
    for z in (.02, 1.48, 2.98):
        x = .15
        while x < w - 1.0:
            s = rng.uniform(.7, 1.0)
            if rng.random() < .75:
                with b.push(x, .1, z): crate(b, min(s, d - .2), (rng.uniform(.8, 1.05),) * 3)
            x += s + rng.uniform(.08, .3)


def furnish(b, rng, room, kind):
    x0, y0, x1, y1 = room.r
    A = (x1 - x0) * (y1 - y0)
    def rug(c):
        w, d = min(2.6, (x1 - x0) * .5), min(1.8, (y1 - y0) * .5)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        b.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, room.z, room.z + .012, 'fabric', c, solid=False)
    if kind == 'living':
        rug([(.52, .20, .15), (.24, .32, .40), (.55, .46, .30)][int(rng.integers(3))])
        against(b, rng, room, 2.0, .85, sofa)
        against(b, rng, room, 1.4, .36, shelf)
        if A > 18: against(b, rng, room, 1.6, 1.75, dining)
    elif kind == 'kitchen':
        against(b, rng, room, 2.4, .62, kitchen)
        against(b, rng, room, 1.3, 1.7, dining)
    elif kind == 'bed':
        against(b, rng, room, 1.6 if A > 9 else .95, 2.0, bed)
        against(b, rng, room, 1.2, .58, wardrobe)
        if A > 12: rug((.60, .52, .40))
    elif kind == 'store':
        against(b, rng, room, 1.0, 1.0, crates)
        against(b, rng, room, 1.6, .42, shelf)
        against(b, rng, room, .8, .8, crates)
    elif kind == 'office':
        against(b, rng, room, 1.6, .75, desk)
        against(b, rng, room, 1.2, .42, locker)
        if A > 14: against(b, rng, room, 1.6, .75, desk)
        against(b, rng, room, 1.4, .36, shelf)
    elif kind == 'shop':
        for _ in range(4): against(b, rng, room, 1.8, .42, shelf)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = (cx - 1.1, cy - .35, cx + 1.1, cy + .35)
        room.used.append(r)
        b.box(r[0], r[2], r[1], r[3], room.z, room.z + .95, 'planks', (.9, .8, .7), top='wood')
        b.spot(cx, cy, room.z + .97)


def lampada(b, x, y, z, h=2.72, p=None, A=14):
    """Plafoniera: scatola visibile e luce per la cottura."""
    b.box(x - .16, x + .16, y - .16, y + .16, z + h - .04, z + h + .06, 'paint', (1, .96, .86), skip='', solid=False)
    b.lamps.append((*b.at((x, y, z + h - .22)), p or min(260, 24 + 3.4 * A)))


def grid_nodes(b, room, step=1.7, lamp=2.72):
    x0, y0, x1, y1 = room.r
    if lamp:
        k = max(1, round((x1 - x0) / 8))
        for i in range(k): lampada(b, x0 + (i + .5) * (x1 - x0) / k, (y0 + y1) / 2, room.z, lamp, None, (x1 - x0) * (y1 - y0) / k)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            b.node(x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny, room.z)


def windows(lo, hi, w=1.15, h0=.95, h1=2.25, pitch=2.5, avoid=()):
    n = int((hi - lo - .5) // pitch) or (1 if hi - lo > 1.9 else 0)
    r = []
    for i in range(n):
        c = lo + (hi - lo) * (i + .5) / n
        if any(abs(c - a) < (w + DW) / 2 + .25 for a in avoid): continue
        r.append((c - w / 2, c + w / 2, h0, h1))
    return r


def shutters(b, side, W, D, ops, z, tint):
    """Persiane aperte accanto alle finestre; side = s e n w."""
    p = {'s': (0, 0, 0), 'e': (W, 0, 90), 'n': (W, D, 180), 'w': (0, D, -90)}[side]
    with b.push(p[0], p[1], z, rz=p[2]):
        for s0, s1, h0, h1 in ops:
            if h0 < .3: continue
            k = (s1 - s0) / 2
            for x in (s0 - k - .10, s1 + .10):
                b.box(x, x + k, -.085, -.045, h0 - .02, h1 + .02, 'wood', tint, skip='', solid=False, dens=.7)
                for i in range(5):
                    q = h0 + .1 + i * (h1 - h0 - .15) / 5
                    b.box(x + .06, x + k - .06, -.10, -.085, q, q + .13, 'wood', tuple(v * .82 for v in tint), skip='bn', solid=False, dens=.4)


def gable(b, W, D, z, rise, layer='rooftile', tint=WHITE, over=.40, wl='plaster', wt=WHITE, th=.16, under='planks'):
    """Tetto a due falde con colmo lungo x."""
    k = rise / (D / 2)
    for a, c in ((0, 0), (W, 1)):
        p = [(0, z), (D, z), (D / 2, z + rise)]
        if c: b.tri((a, 0, z), (a, D, z), (a, D / 2, z + rise), wl, wt)
        else: b.tri((a, D, z), (a, 0, z), (a, D / 2, z + rise), wl, wt)
        s = -1 if c else 1
        if c: b.tri((a - T, D, z), (a - T, 0, z), (a - T, D / 2, z + rise), wl, wt, solid=False)
        else: b.tri((a + T, 0, z), (a + T, D, z), (a + T, D / 2, z + rise), wl, wt, solid=False)
    x0, x1 = -over, W + over
    e = over
    zl = z - e * k
    y = D / 2
    zt = z + rise
    b.quad((x0, -e, zl + th), (x1, -e, zl + th), (x1, y, zt + th), (x0, y, zt + th), layer, tint)
    b.quad((x1, D + e, zl + th), (x0, D + e, zl + th), (x0, y, zt + th), (x1, y, zt + th), layer, tint)
    b.quad((x0, y, zt), (x1, y, zt), (x1, -e, zl), (x0, -e, zl), under, (.8, .7, .6))
    b.quad((x1, y, zt), (x0, y, zt), (x0, D + e, zl), (x1, D + e, zl), under, (.8, .7, .6))
    f = (.62, .48, .36)
    b.quad((x0, -e, zl), (x1, -e, zl), (x1, -e, zl + th), (x0, -e, zl + th), 'wood', f)
    b.quad((x1, D + e, zl), (x0, D + e, zl), (x0, D + e, zl + th), (x1, D + e, zl + th), 'wood', f)
    for x, s in ((x0, -1), (x1, 1)):
        q = [((x, -e, zl), (x, y, zt), (x, y, zt + th), (x, -e, zl + th)), ((x, y, zt), (x, D + e, zl), (x, D + e, zl + th), (x, y, zt + th))]
        for a in q: b.quad(*(a if s > 0 else (a[1], a[0], a[3], a[2])), 'wood', f)
    b.box(x0, x1, y - .14, y + .14, zt + th - .03, zt + th + .09, layer, tuple(v * .92 for v in tint), dens=.5)


def parapet(b, W, D, z, h=.95, t=.22, lay='plaster', tint=WHITE, cope=True):
    for a, c in (((0, t / 2), (W, t / 2)), ((W - t / 2, t), (W - t / 2, D - t)), ((W, D - t / 2), (0, D - t / 2)), ((t / 2, D - t), (t / 2, t))):
        b.wall(a, c, z, z + h, t, (), lay, lay, tint, tint, caps='ab', trim=False)
    if cope:
        k = dict(dens=.7)
        g = .05
        for r in ((-g, W + g, -g, t + g), (-g, W + g, D - t - g, D + g), (-g, t + g, t + g, D - t - g), (W - t - g, W + g, t + g, D - t - g)):
            b.box(*r, z + h, z + h + .07, 'concrete', (.95, .92, .86), skip='', **k)


def stairwell(b, x, y, z, rise, last=False, closed=False, w=1.1, run=4.1, layer='concrete', tint=WHITE):
    return b.stairs(x, y, z, 0, w, run, rise, None, layer, tint, 'plaster' if closed else 'concrete', WHITE, closed)


# ------------------------------------------------------------------ case
def house(b, rng, W=11, D=9, floors=2, tint=CREAM, lay='plaster', roof='gable', shut=GREEN, kinds=None, shopfront=False, xs=None, base=True):
    """Casa: soggiorno con scala a sinistra, due stanze a destra, porta davanti e dietro."""
    xs = xs or 6.45 + max(0, (W - 11) * .3)
    sw = 1.12
    sy = D - T - sw                    # scala lungo la parete di fondo
    s0, run = 1.40, 4.0
    ys = T + (D - 2 * T) * .52
    access = roof == 'terrace'
    tops = floors + (1 if access else 0)
    inn = [WHITE, (.93, .90, .82), (.86, .88, .84), (.94, .86, .76)]
    for f in range(floors):
        z = f * H
        fd = 1.4 + rng.uniform(0, 1.0)  # porta d'ingresso
        south = []
        if f == 0:
            if shopfront: south += [(1.0, 3.0, .75, 2.5), (3.35, 3.35 + DW, 0, DH + .1), (W - 3.6, W - 1.2, .75, 2.5)]
            else: south += [(fd, fd + DW, 0, DH)] + windows(fd + DW + .2, xs, pitch=2.2) + windows(xs + .1, W - T)
        else: south += windows(T, xs) + windows(xs + .1, W - T)
        east = windows(0, ys - T - .1) + windows(ys - T + .1, D - 2 * T)
        bd = W - xs - 1.9
        north = [(.55, .55 + DW, 0, DH)] if f == 0 else windows(T, W - xs - .1)
        if f == 0 and W - xs > 4.2: north += windows(2.1, W - xs - .1)
        west = windows(sw + .3, D - 2 * T, pitch=2.6)
        ti = inn[int(rng.integers(len(inn)))]
        to = tint
        lo = lay
        b.wall((0, T / 2), (W, T / 2), z, z + H, T, south, lo, 'plaster', to, ti, caps='ab')
        b.wall((W - T / 2, T), (W - T / 2, D - T), z, z + H, T, east, lo, 'plaster', to, ti)
        b.wall((W, D - T / 2), (0, D - T / 2), z, z + H, T, north, lo, 'plaster', to, ti, caps='ab')
        b.wall((T / 2, D - T), (T / 2, T), z, z + H, T, west, lo, 'plaster', to, ti)
        if shut and not (shopfront and f == 0): shutters(b, 's', W, D, south, z, shut)
        if shut:
            with b.push(0, T): shutters(b, 'e', W, D, east, z, shut)
            shutters(b, 'n', W, D, north, z, shut)
            with b.push(0, -T): shutters(b, 'w', W, D, west, z, shut)
        # tramezzi
        t = .14
        p1 = 1.1 + rng.uniform(0, .8)
        p2 = ys + 1.0
        b.wall((xs, T), (xs, D - T), z, z + H - .22, t, [(p1 - .5, p1 + .5, 0, 2.1), (p2 - T, p2 - T + 1.0, 0, 2.1)], 'plaster', 'plaster', ti, ti, ttrim=(.55, .40, .27))
        b.wall((xs + t / 2, ys), (W - T, ys), z, z + H - .22, t, [], 'plaster', 'plaster', ti, ti)
        hole = (s0 + .55, s0 + run, sy, D - T)
        floor = ('tile', WHITE) if f == 0 else ('parquet', WHITE)
        if f == 0:
            b.slab(T, W - T, T, D - T, z + .05, .05, floor[0], 'concrete')
        if f + 1 < floors or access or True:
            ho = hole if (f + 1 < floors or access) else None
            top = 'parquet' if f + 1 < floors else ('tar' if roof != 'gable' else 'planks')
            b.slab(T, W - T, T, D - T, z + H, .22, top, 'plaster', WHITE, WHITE, hole=ho)
        zf = z + .05 if f == 0 else z
        # scala
        if f + 1 < floors or access:
            b.stairs(s0, sy, zf, 0, sw, run, z + H - zf, None, 'planks' if lay != 'concrete' else 'concrete', (.95, .85, .75), 'plaster', WHITE, closed=f == 0)
            b.rail([(hole[0], sy), (hole[1], sy)], z + H, .95, 'wood', (.40, .27, .17))
            b.rail([(hole[0], D - T), (hole[0], sy)], z + H, .95, 'wood', (.40, .27, .17))
        # stanze
        dS = [(fd + DW / 2 if not shopfront else 3.35 + DW / 2, T)] if f == 0 else []
        dP = [(xs, T + p1), (xs, T + p2 - T + .5)]
        R1 = Room(T, T, xs - t / 2, sy - .02, zf, dS + dP)
        R1.used += [(T, sy - .75, xs - t / 2, sy)]  # corridoio ai piedi della scala
        R2 = Room(xs + t / 2, T, W - T, ys - t / 2, zf, [dP[0]])
        R3 = Room(xs + t / 2, ys + t / 2, W - T, D - T, zf, [dP[1]] + ([(W - .55 - DW / 2, D - T)] if f == 0 else []))
        ks = (kinds or (['living', 'kitchen', 'store'], ['living', 'bed', 'bed'], ['store', 'bed', 'store']))[min(f, 2)]
        for R, k in zip((R1, R2, R3), ks):
            furnish(b, rng, R, k)
            free_spot(b, rng, R, 1 if f + 1 == floors else 0)
            if k in ('living', 'shop'): free_spot(b, rng, R)
            grid_nodes(b, R)
        for dx, dy in dP: b.node(dx, dy, zf, 'door')
        if f == 0:
            x = dS[0][0]
            for y in (-.8, T / 2, T + .7): b.node(x, y, 0 if y < 0 else zf, 'door')
            x = W - .55 - DW / 2
            for y in (D + .8, D - T / 2, D - T - .7): b.node(x, y, 0 if y > D else zf, 'door')
            b.box(dS[0][0] - DW / 2 - .2, dS[0][0] + DW / 2 + .2, -.45, 0, -.3, .03, 'stone', (.95, .92, .88), skip='bn')
            b.box(x - DW / 2 - .2, x + DW / 2 + .2, D, D + .45, -.3, .03, 'stone', (.95, .92, .88), skip='bs')
    Z = floors * H
    if base:
        pass
    if roof == 'gable':
        gable(b, W, D, Z, D * .24, tint=(1, rng.uniform(.92, 1.02), rng.uniform(.88, 1.0)), wl=lay, wt=tint)
        with b.push(W * .72, D * .28, Z + D * .10):
            b.box(0, .7, 0, .6, 0, 1.7, 'brick' if lay != 'stone' else 'stone')
            b.box(-.08, .78, -.08, .68, 1.7, 1.8, 'concrete')
    else:
        parapet(b, W, D, Z, .95 if access else .5, lay=lay, tint=tint)
        for _ in range(2):
            x, y = rng.uniform(xs, W - 1.6), rng.uniform(1, ys)
            b.box(x, x + 1.0, y, y + .6, Z, Z + .65, 'metal', (.85, .86, .86))
        if access:
            grid_nodes(b, Room(.6, .6, W - .6, sy - .4, Z), 2.4, None)
            b.spot(W * .8, D * .75, Z, 1)
    # zoccolo fino al terreno
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'stone', (.9, .87, .82))


def warehouse(b, rng, W=26, D=16, h=6.4, tint=(.55, .62, .66), sign=RED):
    """Capannone in lamiera con portoni, soppalco e scaffali."""
    t = .22
    dW = [(W / 2 - 2.4, W / 2 + 2.4, 0, 4.2)]
    side = [(1.5 + i * 4.6, 3.3 + i * 4.6, 3.6, 5.0) for i in range(int((D - 2) // 4.6))]
    S = [(3, 3 + DW, 0, DH)] + dW + [(W - 5.6, W - 3.2, 3.6, 5.0)]
    Nn = [(4, 4 + DW, 0, DH)] + dW + [(W - 5.6, W - 3.2, 3.6, 5.0), (W - 9.6, W - 7.6, 3.6, 5.0)]
    Nn = [o for o in Nn if o[1] < W - .3 and not any(o is not p and o[0] < p[1] + .3 and p[0] < o[1] + .3 for p in Nn[:2] if o not in Nn[:2])]
    for a, c, ops in (((0, t / 2), (W, t / 2), S), ((W - t / 2, t), (W - t / 2, D - t), side), ((W, D - t / 2), (0, D - t / 2), Nn), ((t / 2, D - t), (t / 2, t), [(D / 2 - .7, D / 2 + .6, 0, DH)])):
        lo = [(o[0], o[1], o[2], min(o[3], 1.1)) for o in ops if o[2] < 1.1]
        b.wall(a, c, 0, 1.1, t + .08, lo, 'concrete', 'concrete', caps='ab', trim=False)
        hi = [(o[0], o[1], max(0, o[2] - 1.1), o[3] - 1.1) for o in ops]
        b.wall(a, c, 1.1, h, t, hi, 'corrug', 'corrug', tint, (.72, .74, .74), caps='ab', ttrim=(.30, .32, .34), sill=False)
    b.slab(t, W - t, t, D - t, .03, .03, 'concrete', 'concrete')
    rise = D * .11
    gable(b, W, D, h, rise, 'corrug', tuple(v * .92 for v in tint), .35, 'corrug', tint, .10, 'corrug')
    # capriate e colonne
    for i in range(1, 5):
        x = W * i / 5
        for y in (t, D - t - .22): b.box(x - .11, x + .11, y, y + .22, 0, h, 'metal', (.45, .30, .20), dens=.5, skip='bt')
        b.box(x - .08, x + .08, t, D - t, h - .28, h - .05, 'metal', (.45, .30, .20), dens=.4, skip='ns', solid=False)
        b.box(x - .06, x + .06, D / 2 - .06, D / 2 + .06, h - .05, h + rise - .05, 'metal', (.45, .30, .20), dens=.3, skip='bt', solid=False)
    # soppalco sul lato est
    mx = W - 7.0
    z = 3.1
    b.slab(mx, W - t, t, D - t, z, .18, 'planks', 'corrug', (.9, .85, .8), (.6, .6, .6), sides=True, side='metal')
    for y in (D * .33, D * .66): b.box(mx + .05, mx + .25, y - .1, y + .1, 0, z - .18, 'metal', YEL, dens=.5, skip='bt')
    b.stairs(mx - 4.1, D - t - 1.5, .03, 0, 1.2, 4.1, z - .03, None, 'metal', (.55, .56, .58), 'metal', YEL, closed=False)
    b.rail([(mx, t), (mx, D - t - 1.55)], z, 1.0, 'metal', YEL)
    R = Room(t, t, mx - .2, D - t, .03, [(3.6, t), (W / 2, t), (W / 2, D - t), (W - 4.6, D - t), (t, D / 2)])
    R.used += [(W / 2 - 2.6, t, W / 2 + 2.6, D - t), (mx - 5, D - 2.4, mx, D - t)]
    for _ in range(3): against(b, rng, R, 4.0, 1.15, rack)
    for _ in range(4): against(b, rng, R, 1.2, 1.2, crates)
    for _ in range(4): free_spot(b, rng, R)
    grid_nodes(b, R, 2.4, 5.6)
    R2 = Room(mx + .2, t, W - t, D - t, z, [(mx + .3, D - 1.2)])
    furnish(b, rng, R2, 'office')
    against(b, rng, R2, 1.0, 1.0, crates)
    for _ in range(3): free_spot(b, rng, R2, 1)
    grid_nodes(b, R2, 2.0, 2.9)
    R3 = Room(mx + .3, t, W - t, D - t, .03, [(W - 4.6, D - t)])
    furnish(b, rng, R3, 'store')
    free_spot(b, rng, R3); free_spot(b, rng, R3)
    grid_nodes(b, R3, 2.2)
    for x, y0, s in ((3 + DW / 2, 0, 1), (W / 2, 0, 1), (W / 2, D, -1), (W - 4 - DW / 2, D, -1)):
        for q in (-1.0, .15, 1.2): b.node(x, y0 + s * q, .03, 'door')
    for q in (-1.0, .15, 1.2): b.node(q, D / 2 + .05, .03, 'door')
    with b.push(W / 2 - 3.2, -.10, 4.7): b.box(0, 6.4, -.06, 0, 0, 1.0, 'paint', sign, skip='bn', solid=False)
    # portone arrotolato
    for y, rz in ((0, 0), (D, 180)):
        with b.push(W / 2 if rz == 0 else W / 2, y, 0, rz=rz): b.box(-2.5, 2.5, .22, .62, 4.2, 4.7, 'corrug', (.8, .8, .8), skip='', solid=False)
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'concrete')


def church(b, rng):
    """Chiesa di pietra con campanile praticabile."""
    W, D, h = 9.4, 18.0, 7.2
    with b.push(W, 0, 0, rz=90):  # navata: colmo lungo y -> lavoro ruotato, larghezza 18 su x locale
        w, d = D, W
        side = [(2.4 + i * 3.4, 3.4 + i * 3.4, 2.6, 5.2) for i in range(4)]
        b.wall((0, T / 2), (w, T / 2), 0, h, .4, side, 'stone', 'plaster', WHITE, (.96, .92, .84), caps='ab')
        b.wall((w, d - T / 2), (0, d - T / 2), 0, h, .4, side + [(15.9, 15.9 + DW, 0, DH)], 'stone', 'plaster', WHITE, (.96, .92, .84), caps='ab')
        b.wall((w - T / 2, T), (w - T / 2, d - T), 0, h, .4, [], 'stone', 'plaster', WHITE, (.96, .92, .84))
        b.wall((T / 2, d - T), (T / 2, T), 0, h, .4, [(d / 2 - T - 1.1, d / 2 - T + 1.1, 0, 3.2), (d / 2 - T - .8, d / 2 - T + .8, 4.6, 6.2)][:1], 'stone', 'plaster', WHITE, (.96, .92, .84))
        b.slab(T, w - T, T, d - T, .03, .03, 'tile', 'tile', (.95, .95, 1.0))
        gable(b, w, d, h, d * .36, wl='stone', tint=(.98, .93, .88), over=.35)
        b.box(w - 4.2, w - T, T, d - T, .03, .33, 'stone', (.95, .92, .86))
        b.box(w - 2.6, w - 1.7, d / 2 - 1.2, d / 2 + 1.2, .33, 1.35, 'stone', WHITE)
        b.box(w - .55, w - .45, d / 2 - .07, d / 2 + .07, 2.0, 4.4, 'wood', (.35, .23, .14), solid=False, skip='')
        b.box(w - .55, w - .45, d / 2 - .7, d / 2 + .7, 3.4, 3.55, 'wood', (.35, .23, .14), solid=False, skip='')
        b.spot(w - 2.1, d / 2, 1.37, 2)
        for i in range(6):
            x = 3.2 + i * 1.65
            for y0, y1 in ((.9, d / 2 - .85), (d / 2 + .85, d - .9)):
                b.box(x, x + .42, y0, y1, .42, .47, 'planks', (.62, .45, .32), skip='')
                b.box(x, x + .06, y0, y1, .47, .98, 'planks', (.62, .45, .32))
                for y in (y0, y1 - .06): b.box(x, x + .42, y, y + .06, 0, .42, 'wood', (.45, .30, .20), skip='bt')
        for i in range(8): b.node(1.2 + i * 2.0, d / 2, .03)
        for i in range(8): b.node(1.2 + i * 1.65 + .6, .62 if i % 2 else d - .62, .03)
        for y in (2.0, d - 2.0): b.node(1.6, y, .03); b.node(w - 4.9, y, .03); b.node(w - 3.4, y, .33)
        for x in (-1.0, .15, 1.1): b.node(x, d / 2, 0, 'door')
        x = w - 15.9 - DW / 2
        for y in (d + .9, d - .15, d - 1.0): b.node(x, y, 0, 'door')
        for x in (3.5, 9.0, 14.5): lampada(b, x, d / 2, 0, 5.6, 190)
        for x, y in ((1.2, 1.2), (w - 1.4, d - 1.4), (12.6, d / 2)): b.spot(x, y, .33 if x > w - 4 else .03, 1)
    with b.push(W + .6, .6): campanile(b)
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0)), ((W + .6, .6), (W + 5.6, .6)), ((W + 5.6, .6), (W + 5.6, 5.6)), ((W + 5.6, 5.6), (W + .6, 5.6))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'stone', (.9, .87, .82))


def campanile(b, lv=13.0, lay='stone', bands=None, light=False):
    """Torre quadrata con scala a rampe e cella aperta in cima."""
    S, t = 5.0, .35
    tn = lambda i: bands[i % 2] if bands else WHITE
    door = [(.38, 1.40, 0, DH)]
    slit = lambda z: [(S / 2 - .25, S / 2 + .25, z, z + 1.1)]
    for i, (a, c) in enumerate((((0, t / 2), (S, t / 2)), ((S - t / 2, t), (S - t / 2, S - t)), ((S, S - t / 2), (0, S - t / 2)), ((t / 2, S - t), (t / 2, t)))):
        o = 0 if i % 2 == 0 else -t
        sh = lambda q: [(x0 + o, x1 + o, h0, h1) for x0, x1, h0, h1 in q]
        b.wall(a, c, 0, 4.4, t, sh(door) if i == 0 else [], lay, 'stone', tn(0), WHITE, caps='ab')
        b.wall(a, c, 4.4, 8.8, t, sh(slit(2.0)), lay, 'stone', tn(1), WHITE, caps='ab', trim=False)
        b.wall(a, c, 8.8, lv, t, sh(slit(1.4)), lay, 'stone', tn(0), WHITE, caps='ab', trim=False)
        b.wall(a, c, lv, lv + 1.05, t, [], lay, 'stone', tn(1), WHITE, caps='abt')
    for x in (0, S - .7):
        for y in (0, S - .7): b.box(x, x + .7, y, y + .7, lv + 1.05, lv + 3.4, lay, tn(1), skip='bt')
    b.box(-.15, S + .15, -.15, S + .15, lv - .25, lv - .05, 'concrete', (.95, .92, .86), skip='', solid=False)
    zt = lv + 3.4
    b.slab(-.2, S + .2, -.2, S + .2, zt + .3, .3, 'concrete', 'plaster', sides=True)
    c = (S / 2, S / 2, zt + 3.0)
    q = [(-.3, -.3, zt + .3), (S + .3, -.3, zt + .3), (S + .3, S + .3, zt + .3), (-.3, S + .3, zt + .3)]
    for i in range(4): b.tri(q[i], q[(i + 1) % 4], c, 'rooftile', (.98, .93, .88))
    if light: b.cyl(S / 2, S / 2, lv + 1.6, lv + 2.75, .5, 'metal', (1.0, .95, .70), n=12, solid=False, bottom=True)
    else: b.cyl(S / 2, S / 2, lv + 2.0, lv + 2.75, .42, 'metal', (.62, .48, .22), n=12, r1=.26, solid=False, bottom=True)
    b.box(S / 2 - 2.2, S / 2 + 2.2, S / 2 - .08, S / 2 + .08, lv + 2.75, lv + 2.92, 'wood', (.35, .23, .14), solid=False, skip='')
    # scala a chiocciola quadrata: rampe da 1.625 m
    g, w = t, 1.0
    L = S - 2 * t
    fl = L - 2 * w
    b.slab(t, S - t, t, S - t, .03, .03, 'stone', 'stone')
    rise = lv / 8
    cor = [(g, g), (S - g - w, g), (S - g - w, S - g - w), (g, S - g - w)]
    z = .03
    ids = []
    for i in range(8):
        k = i % 4
        cx, cy = cor[k]
        if i > 0:
            b.box(cx, cx + w, cy, cy + w, z - .16, z, 'concrete', skip='')
        st = {0: (g + w, g, 0), 1: (S - g, g + w, 90), 2: (S - g - w, S - g, 180), 3: (g, S - g - w, 270)}[k]
        r = rise - (.03 / 8)
        ids.append(b.stairs(st[0], st[1], z, st[2], w, fl, lv / 8 - (.03 if i == 0 else 0), None, 'concrete', WHITE, 'concrete', WHITE, closed=i == 0))
        z = lv / 8 * (i + 1)
    # pavimento della cella con foro sopra l'ultima rampa
    b.slab(t, S - t, t, S - t, lv, .16, 'planks', 'planks', hole=(t, t + w, t + w + .0, S - t - w * .4))
    b.rail([(t + w, t + w), (t + w, S - t - w * .4)], lv, .9, 'metal')
    b.node(S * .62, S * .5, lv); b.node(S * .7, S * .25, lv); b.node(S * .7, S * .75, lv); b.node(S * .3, t + .5, lv)
    b.spot(S * .7, S * .7, lv, 2)
    b.spot(S * .5, S * .5, .03, 1)
    lampada(b, S / 2, S / 2, 0, 5.2, 90); lampada(b, S / 2, S / 2, 0, 10.4, 90)
    b.node(S / 2, S / 2, .03); b.node(1.2, 1.6, .03)
    for y in (-.9, .15, .95): b.node(.89, y, .03, 'door')


def barn(b, rng, W=15, D=10, h=4.6):
    t = .18
    tint = (.80, .36, .26)
    big = [(W / 2 - 1.9, W / 2 + 1.9, 0, 3.5)]
    for a, c, ops in (((0, t / 2), (W, t / 2), big + [(1.6, 2.7, 1.2, 2.2), (W - 2.7, W - 1.6, 1.2, 2.2)]), ((W - t / 2, t), (W - t / 2, D - t), [(D / 2 - .6, D / 2 + .7, 0, DH)]),
                      ((W, D - t / 2), (0, D - t / 2), big + [(1.6, 2.7, 1.2, 2.2)]), ((t / 2, D - t), (t / 2, t), [(1.4, 2.5, 1.2, 2.2), (D - 3, D - 1.9, 1.2, 2.2)])):
        b.wall(a, c, 0, h, t, ops, 'planks', 'planks', tint, (.85, .78, .70), caps='ab', ttrim=(.92, .90, .85), sill=False)
    b.slab(t, W - t, t, D - t, .03, .03, 'dirt', 'dirt')
    gable(b, W, D, h, D * .40, 'corrug', (.62, .60, .58), .5, 'planks', tint, .10)
    z = 2.75
    b.slab(t, 5.2, t, D - t, z, .15, 'planks', 'planks', sides=True, side='planks')
    b.stairs(5.2 + 3.6, D - t - 1.1, .03, 180, 1.1, 3.6, z - .03, None, 'planks', WHITE, 'planks', WHITE, closed=False)
    b.rail([(5.2, t), (5.2, D - t - 2.3)], z, .9, 'wood', (.45, .32, .20))
    for y in (D * .35, D * .7): b.box(5.0, 5.18, y - .09, y + .09, 0, z - .15, 'planks', skip='bt')
    for i, (x, y, zz) in enumerate(((1.2, 1.4, z), (1.2, 2.9, z), (1.2, 2.1, z + 1.15), (1.4, 7.2, z), (W - 1.6, 1.6, 0), (W - 1.6, 3.1, 0), (W - 1.5, 2.3, 1.2), (3.6, 1.4, 0), (W - 1.6, D - 2.0, 0))):
        hay(b, x, y, zz, rng.uniform(-8, 8))
    for x, y, zz, r in ((3.4, D - 1.4, z, 1), (3.6, 3.2, z, 1), (2.0, D - 2.4, .03, 0), (W - 3.4, D - 3.4, .03, 0), (6.4, 1.2, .03, 0), (W - 4, 1.4, .03, 0)): b.spot(x, y, zz, r)
    grid_nodes(b, Room(5.4, .5, W - .5, D - .5, .03), 2.0, 4.0)
    grid_nodes(b, Room(.6, .5, 5.0, D - .5, .03), 2.0, 2.4)
    grid_nodes(b, Room(2.2, .5, 5.0, D - .5, z), 1.8, None)
    for q in (-1.0, .1, 1.2): b.node(W / 2, q, 0, 'door'); b.node(W / 2, D - q, 0, 'door'); b.node(W - q, D / 2 + .05 + t, 0, 'door')
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'stone')


def barracks(b, rng, W=15, D=6.6, kind='bunk', tint=(.52, .56, .42)):
    t = .2
    h = 2.9
    S = [(1.6, 1.6 + DW, 0, DH)] + windows(3.4, W - .4, pitch=2.6)
    N_ = [(1.4, 1.4 + DW, 0, DH)] + windows(3.2, W - .4, pitch=2.6)
    for a, c, o in (((0, t / 2), (W, t / 2), S), ((W - t / 2, t), (W - t / 2, D - t), windows(0, D - 2 * t, pitch=3)), ((W, D - t / 2), (0, D - t / 2), N_), ((t / 2, D - t), (t / 2, t), [])):
        b.wall(a, c, 0, h, t, o, 'corrug', 'planks', tint, (.92, .88, .80), caps='ab', ttrim=(.32, .35, .28))
    b.slab(t, W - t, t, D - t, .03, .03, 'planks', 'planks', (.85, .80, .75))
    gable(b, W, D, h, D * .20, 'corrug', tuple(v * .85 for v in tint), .4, 'corrug', tint, .08)
    b.slab(t, W - t, t, D - t, h + .02, .02, 'planks', 'plaster')
    R = Room(t, t, W - t, D - t, .03, [(1.6 + DW / 2, t), (W - 1.4 - DW / 2, D - t)])
    if kind == 'bunk':
        for _ in range(6): against(b, rng, R, .95, 2.0, bunk)
        for _ in range(3): against(b, rng, R, 1.2, .45, locker)
    elif kind == 'mess':
        for _ in range(4): against(b, rng, R, 1.8, 1.8, dining)
        against(b, rng, R, 2.6, .62, kitchen)
    else:
        for _ in range(4): against(b, rng, R, 1.6, .75, desk)
        for _ in range(3): against(b, rng, R, 1.2, .45, locker)
        against(b, rng, R, 1.0, 1.0, crates)
    for _ in range(4): free_spot(b, rng, R, 1)
    grid_nodes(b, R, 1.7)
    for q in (-.9, .1, 1.0): b.node(1.6 + DW / 2, q, 0, 'door'); b.node(W - 1.4 - DW / 2, D - q, 0, 'door')
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'concrete')


def motel(b, rng, n=6, tint=(.93, .80, .62)):
    """Due piani di camere con ballatoio esterno e scala."""
    rw, D, g = 4.2, 5.6, 1.5
    W = n * rw
    for f in range(2):
        z = f * H
        S = []
        for i in range(n): S += [(i * rw + .5, i * rw + .5 + 1.05, 0, DH), (i * rw + 2.0, i * rw + 3.6, .9, 2.2)]
        b.wall((0, T / 2), (W, T / 2), z, z + H, T, S, 'plaster', 'plaster', tint, WHITE, caps='ab', ttrim=(.25, .45, .48))
        b.wall((W - T / 2, T), (W - T / 2, D - T), z, z + H, T, [], 'plaster', 'plaster', tint, WHITE)
        Nn = [(i * rw + 1.5, i * rw + 2.7, 1.0, 2.0) for i in range(n)]
        b.wall((W, D - T / 2), (0, D - T / 2), z, z + H, T, Nn, 'plaster', 'plaster', tint, WHITE, caps='ab')
        b.wall((T / 2, D - T), (T / 2, T), z, z + H, T, [], 'plaster', 'plaster', tint, WHITE)
        for i in range(1, n):
            o = [(2.2, 3.1, 0, 2.1)] if i % 2 else []
            b.wall((i * rw, T), (i * rw, D - T), z, z + H - .22, .14, o, 'plaster', 'plaster', WHITE, WHITE, ttrim=(.55, .40, .27))
            if o: b.node(i * rw, T + 2.65, z + .05, 'door')
        b.slab(T, W - T, T, D - T, z + .05, .05, 'tile' if f == 0 else 'parquet', 'concrete')
        b.slab(T, W - T, T, D - T, z + H, .22, 'tar', 'plaster')
        for i in range(n):
            R = Room(i * rw + (T if i == 0 else .07), T, (i + 1) * rw - (T if i == n - 1 else .07), D - T, z + .05, [(i * rw + 1.02, T), (i * rw, T + 2.65), ((i + 1) * rw, T + 2.65)])
            furnish(b, rng, R, 'bed' if rng.random() < .8 else 'store')
            free_spot(b, rng, R, f)
            grid_nodes(b, R, 1.8)
            for q in (-.75, .12, .85): b.node(i * rw + 1.02, q, z, 'door')
    b.slab(-.0, W, -g, 0, H, .2, 'concrete', 'plaster', sides=True)
    b.rail([(0, -g + .05), (W, -g + .05)], H, 1.0, 'metal', (.25, .45, .48))
    b.rail([(W, -g + .05), (W, 0)], H, 1.0, 'metal', (.25, .45, .48))
    for i in range(n + 1):
        x = min(max(i * rw, .1), W - .1)
        b.box(x - .08, x + .08, -g + .02, -g + .18, 0, H - .2, 'metal', (.25, .45, .48), skip='bt', dens=.5)
        b.box(x - .06, x + .06, -g + .02, -g + .14, H, 2 * H, 'metal', (.25, .45, .48), skip='bt', dens=.5)
    b.box(-.3, W + .3, -g - .2, D + .3, 2 * H, 2 * H + .25, 'tar', WHITE, skip='')
    b.stairs(-5.4 + .0, -g, 0, 0, g - .1, 5.4, H, None, 'concrete', WHITE, 'metal', (.25, .45, .48), closed=False)
    b.rail([(-3.9, -g), (0, -g)], H * .72, .3, 'metal', (.25, .45, .48), solid=False)
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))):
        b.quad((*a, -1.2), (*c, -1.2), (*c, 0), (*a, 0), 'concrete')
    with b.push(W - 3.4, -g - .25, 2 * H + .25): b.box(0, 3.0, 0, .15, .1, 1.1, 'metal', (.20, .42, .46), skip='b')


def gas(b, rng):
    """Pensilina, pompe e bottega."""
    for x in (1.2, 10.8):
        b.box(x - .2, x + .2, -4.2, -3.8, 0, 4.6, 'metal', (.9, .9, .88), skip='bt')
    b.box(-.8, 12.8, -7.4, -.7, 4.6, 5.3, 'paint', RED, skip='', ttint=(.75, .75, .74))
    b.box(-.82, 12.82, -7.42, -.68, 4.85, 5.05, 'paint', (.95, .94, .90), skip='tb', solid=False)
    for x in (3.6, 8.4):
        b.box(x - 1.3, x + 1.3, -4.5, -3.5, 0, .18, 'concrete')
        for k in (-.6, .6):
            b.box(x + k - .3, x + k + .3, -4.25, -3.75, .18, 1.75, 'paint', RED)
            b.box(x + k - .24, x + k + .24, -4.27, -3.73, 1.1, 1.55, 'metal', DARK, skip='tbew', solid=False)
    house(b, rng, 12, 7.6, 1, (.93, .91, .85), 'plaster', 'flat', None, kinds=(['shop', 'store', 'office'],), shopfront=True)


def silo(b, x, y, r=2.1, h=8.5):
    b.cyl(x, y, -.6, h, r, 'corrug', (.82, .83, .84), n=18, cap=False)
    b.cyl(x, y, h, h + 1.3, r * 1.04, 'corrug', (.70, .71, .72), n=18, r1=.3)


def hay(b, x, y, z, rz=0):
    with b.push(x, y, z, rz=rz):
        b.box(-.75, .75, -.5, .5, 0, 1.0 if z > 0 else 1.1, 'hay')


def bale(b, x, y, rz):
    with b.push(x, y, .72, rz=rz): b.cyl(-.6, 0, 0, 1.2, .74, 'hay', n=16, axis='x', bottom=True)


# ------------------------------------------------------------------ oggetti esterni
CT = [(.62, .22, .16), (.18, .34, .48), (.26, .42, .32), (.80, .58, .20), (.55, .56, .56), (.36, .24, .40)]


def container(b, tint, open_=False, z=0):
    L, w, h = 6.06, 2.44, 2.6
    with b.push(0, 0, z):
        if not open_:
            b.box(0, L, 0, w, .1, h, 'corrug', tint, turn=False, ttint=tuple(v * .9 for v in tint))
        else:
            b.wall((0, .04), (L, .04), .1, h, .08, (), 'corrug', 'corrug', tint, tint, trim=False)
            b.wall((L, w - .04), (0, w - .04), .1, h, .08, (), 'corrug', 'corrug', tint, tint, trim=False)
            b.box(0, L, 0, w, h - .08, h, 'corrug', tint, skip='')
            b.slab(0, L, .08, w - .08, .1, .1, 'planks', 'planks', sides=True)
            b.spot(L * .5, w * .5, .1, 1)
            for x in (-1.0, .4, L / 2, L - .4, L + 1.0): b.node(x, w / 2, .1 if 0 < x < L else 0, 'door')
        k = tuple(v * .7 for v in tint)
        for x in (0, L - .12):
            for y in (-.015, w - .105): b.box(x, x + .12, y, y + .12, 0, h, 'metal', k, skip='bt', solid=False, dens=.4)
        for y in (-.015, w - .105):
            for zz in (0, h - .12): b.box(.12, L - .12, y, y + .12, zz, zz + .12, 'metal', k, skip='ew', solid=False, dens=.3)


def jersey(b, n=3):
    for i in range(n):
        with b.push(i * 2.05, 0): b.extrude([(-.30, 0), (.30, 0), (.30, .10), (.11, .34), (.08, .86), (-.08, .86), (-.11, .34), (-.30, .10)], 0, 2.0, 'concrete', (.95, .94, .90))


def sandbags(b, L=3.0, rows=4):
    n = round(L / .52)
    for j in range(rows):
        o = (j % 2) * .26
        for i in range(n - (j % 2)):
            x, z = i * .52 + o, j * .2
            c = (.70 + .06 * ((i * 7 + j * 3) % 3), .62, .46)
            w = .20 - j * .012
            q = [(x + .02, z + .02), (x + .08, z), (x + .44, z), (x + .50, z + .02), (x + .50, z + .16), (x + .43, z + .205), (x + .09, z + .205), (x + .02, z + .16)]
            b.panel((0, -w, 0), (1, 0, 0), (0, 0, 1), [q], 'fabric', c, solid=False, dens=.8)
            b.panel((0, w, 0), (-1, 0, 0), (0, 0, 1), [[(-a, k) for a, k in reversed(q)]], 'fabric', c, solid=False, dens=.8)
    h = rows * .2
    b.panel((0, -.17, h), (1, 0, 0), (0, 1, 0), [[(0, 0), (n * .52, 0), (n * .52, .34), (0, .34)]], 'fabric', (.72, .64, .48))
    for x, s in ((0.0, -1), (n * .52, 1)):
        a, c = (x, .19, 0), (x, -.19, 0)
        if s > 0: a, c = c, a
        b.quad(a, c, (c[0], c[1] * .85, h), (a[0], a[1] * .85, h), 'fabric', (.70, .62, .46))
    b.box(0, n * .52, -.18, .18, 0, h, 'fabric', skip='bt', visible=False)


def stonewall(b, L, h=1.1, t=.4, tint=(.96, .93, .88)):
    b.box(0, L, -t / 2, t / 2, -.8, h, 'stone', tint)
    b.box(-.04, L + .04, -t / 2 - .04, t / 2 + .04, h, h + .08, 'concrete', (.90, .86, .78), skip='', solid=False)


def fence(b, L, h=1.15):
    n = max(1, round(L / 2.0))
    c = (.80, .72, .62)
    for i in range(n + 1): b.box(L * i / n - .06, L * i / n + .06, -.06, .06, -.6, h, 'planks', c, dens=.4)
    for z in (.38, .82): b.box(0, L, -.10, -.06, z, z + .13, 'planks', c, dens=.5, solid=False, skip='ew')
    b.box(0, L, -.08, .02, 0, h - .1, 'planks', visible=False, skip='bt')


def metalfence(b, L, h=2.3, tint=(.60, .64, .62)):
    b.box(0, L, -.03, .03, -.6, h, 'corrug', tint)
    n = max(1, round(L / 3))
    for i in range(n + 1): b.box(L * i / n - .05, L * i / n + .05, .03, .13, -.6, h + .05, 'metal', DARK, dens=.35, solid=False)


def lamp(b, h=4.4):
    b.cyl(0, 0, 0, .5, .11, 'metal', DARK, n=8, cap=False)
    b.cyl(0, 0, .5, h, .055, 'metal', DARK, n=8, cap=False, dens=.5)
    b.box(-.04, .04, -.7, .05, h - .05, h + .03, 'metal', DARK, skip='', dens=.4, solid=False)
    b.box(-.14, .14, -1.0, -.6, h - .10, h + .06, 'metal', DARK, skip='', dens=.4, solid=False)


def bench(b):
    for x in (.1, 1.5): b.box(x, x + .1, 0, .45, 0, .42, 'metal', DARK, skip='b', dens=.5)
    for i in range(3): b.box(0, 1.7, .02 + i * .15, .14 + i * .15, .42, .46, 'planks', WHITE, skip='', dens=.5, solid=i == 1)
    for i in range(2): b.box(0, 1.7, -.02, .02, .60 + i * .16, .72 + i * .16, 'planks', WHITE, skip='', dens=.5)


def fountain(b):
    n = 12
    for i in range(n):
        a, c = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = lambda t, r: (math.cos(t) * r, math.sin(t) * r)
        R, r = 2.9, 2.5
        A, B_, C, D = p(a, R), p(c, R), p(c, r), p(a, r)
        b.quad((*A, -.4), (*B_, -.4), (*B_, .55), (*A, .55), 'stone')
        b.quad((*C, .1), (*D, .1), (*D, .55), (*C, .55), 'stone')
        b.quad((*A, .55), (*B_, .55), (*C, .55), (*D, .55), 'concrete', (.95, .92, .86))
    b.cyl(0, 0, .2, .32, 2.5, 'tile', (.45, .72, .78), n=12)
    b.cyl(0, 0, .3, 1.5, .42, 'stone', n=10, r1=.24)
    b.cyl(0, 0, 1.5, 1.72, .5, 'concrete', (.95, .92, .86), n=12, r1=1.05)
    b.cyl(0, 0, 1.72, 2.4, .2, 'stone', n=8, r1=.13)
    b.cyl(0, 0, 2.4, 2.75, .26, 'concrete', (.95, .92, .86), n=10, r1=.06)


def stall(b, rng, tint=RED):
    for x in (0, 2.52):
        for y, h in ((0, 2.1), (1.7, 2.5)): b.box(x, x + .08, y, y + .08, 0, h, 'planks', skip='b', dens=.5)
    b.box(0, 2.6, .1, 1.0, .72, .80, 'planks', WHITE, skip='')
    b.quad((2.5, .12, .0), (.1, .12, .0), (.1, .12, .72), (2.5, .12, .72), 'planks', solid=False)
    b.quad((.1, .10, .0), (2.5, .10, .0), (2.5, .10, .72), (.1, .10, .72), 'planks')
    for i in range(6):
        x0, x1 = -.15 + i * .484, -.15 + (i + 1) * .484
        c = tint if i % 2 == 0 else (.95, .93, .88)
        b.quad((x0, -.35, 2.02), (x1, -.35, 2.02), (x1, 1.85, 2.58), (x0, 1.85, 2.58), 'fabric', c)
        b.quad((x1, -.35, 2.0), (x0, -.35, 2.0), (x0, 1.85, 2.56), (x1, 1.85, 2.56), 'fabric', c, solid=False)
        b.quad((x0, -.35, 1.80), (x1, -.35, 1.80), (x1, -.35, 2.02), (x0, -.35, 2.02), 'fabric', c, solid=False)
    for i in range(4):
        c = [(.80, .32, .12), (.75, .62, .15), (.45, .58, .20), (.60, .15, .14)][i]
        b.box(.15 + i * .6, .65 + i * .6, .2, .9, .80, .95, 'crate', c, solid=False)
    b.spot(1.3, 1.4, 0)


def pole(b, h=7.5):
    b.cyl(0, 0, -.6, h, .14, 'planks', (.7, .62, .55), n=8, r1=.10)
    b.box(-.9, .9, -.06, .06, h - .7, h - .58, 'planks', (.7, .62, .55), skip='', solid=False)
    for x in (-.8, 0, .8): b.cyl(x, 0, h - .58, h - .42, .05, 'metal', (.75, .82, .80), n=6, solid=False)


def car(b, tint=(.70, .72, .72), wreck=False):
    """Berlina squadrata lunga 4.3 m, muso verso +x."""
    w = 1.74
    c2 = tuple(v * .82 for v in tint)
    m = 'metal'
    lo = [(.06, .30), (4.22, .30), (4.30, .46), (4.27, .70), (4.18, .80), (3.02, .93), (.62, .95), (.10, .90), (.0, .62)]
    # fianchi con passaruota
    for y, s in ((0, -1), (w, 1)):
        arch = []
        for cx in (.86, 3.42):
            arch.append([(cx + math.cos(a) * .40, .30 + math.sin(a) * .40 * .98) for a in np.linspace(math.pi, 0, 7)])
        prof = [(.06, .30)] + [p for p in arch[0]] + [p for p in arch[1]] + lo[1:]
        # triangolazione in strisce verticali
        xs = sorted({round(p[0], 4) for p in prof} | {2.1})
        top = lambda x: np.interp(x, [0, .10, .62, 3.02, 4.18, 4.27, 4.30], [.62, .90, .95, .93, .80, .70, .46])
        def bot(x):
            for cx in (.86, 3.42):
                if abs(x - cx) < .40: return .30 + math.sqrt(max(0, .16 - (x - cx) ** 2))
            return .30 if .06 <= x <= 4.22 else .45
        st = [[(a, bot(a + 1e-5)), (c, bot(c - 1e-5)), (c, top(c)), (a, top(a))] for a, c in zip(xs, xs[1:])]
        if s < 0: b.panel((0, y, 0), (1, 0, 0), (0, 0, 1), st, m, tint, solid=False)
        else: b.panel((0, y, 0), (-1, 0, 0), (0, 0, 1), [[(-p[0], p[1]) for p in reversed(q)] for q in st], m, tint, solid=False)
    up = [(4.22, .30), (4.30, .46), (4.27, .70), (4.18, .80), (3.02, .93), (.62, .95), (.10, .90), (.0, .62), (.06, .30)]
    for i, (p, q) in enumerate(zip(up, up[1:])):
        b.quad((p[0], 0, p[1]), (p[0], w, p[1]), (q[0], w, q[1]), (q[0], 0, q[1]), m, DARK if i in (0, 7) else tint, solid=False)
    # abitacolo rastremato
    base = [(3.10, .92), (2.42, 1.40), (1.02, 1.42), (.42, .94)]
    i1, i2 = .06, .20
    ins = [i1, i2, i2, i1]
    gl = (.10, .13, .15)
    for k, (p, q) in enumerate(zip(base, base[1:])):
        a, c = ins[k], ins[k + 1]
        b.quad((p[0], a, p[1]), (p[0], w - a, p[1]), (q[0], w - c, q[1]), (q[0], c, q[1]), m if k == 1 else 'paint', tint if k == 1 else gl, solid=False)
    for s in (0, 1):
        f = (lambda x, i, z: (x, i, z)) if s == 0 else (lambda x, i, z: (x, w - i, z))
        q = [f(.42, i1, .94), f(3.10, i1, .92), f(2.42, i2, 1.40), f(1.02, i2, 1.42)]
        g_ = [f(.72, i1 + .025, 1.0), f(2.86, i1 + .025, .99), f(2.36, i2 - .018, 1.355), f(1.10, i2 - .018, 1.37)]
        if s: q, g_ = [q[1], q[0], q[3], q[2]], [g_[1], g_[0], g_[3], g_[2]]
        b.quad(*q, m, tint, solid=False)
        e = -.012 if s == 0 else .012
        b.quad(*[(x, y + e, z) for x, y, z in g_], 'paint', gl, solid=False)
        y = -.012 if s == 0 else w + .012
        b.box(1.70, 1.76, *((y, y + .02) if s == 0 else (y - .02, y)), .97, 1.40, m, tint, solid=False, dens=.3) if False else None
    for cx in (.86, 3.42):
        for y in (-.0, w - .20):
            b.cyl(cx, y, 0, .20, .325, 'tar', (.35, .35, .35), n=14, axis='y', bottom=True, solid=False) if False else wheel(b, cx, y)
    for y in (.14, w - .44):
        b.box(4.22, 4.31, y, y + .30, .56, .70, 'paint', (.95, .94, .86), solid=False, skip='', dens=.5)
        b.box(-.02, .05, y, y + .30, .66, .80, 'paint', (.62, .08, .06), solid=False, skip='', dens=.5)
    b.box(4.18, 4.36, .02, w - .02, .34, .48, m, DARK, solid=False, skip='', dens=.5)
    b.box(-.07, .08, .02, w - .02, .36, .50, m, DARK, solid=False, skip='', dens=.5)
    # collisione
    k = dict(visible=False, solid=True)
    b.box(0, 4.3, 0, w, 0, .90, m, **k)
    b.extrude([(-.0, 0)] and [(i1, .9), (w - i1, .9), (w - i2, 1.42), (i2, 1.42)], .75, 2.75, m, **k)


def wheel(b, x, y, r=.325, w=.20):
    with b.push(x, y, r, rx=-90):
        n = 14
        a = [2 * math.pi * i / n for i in range(n)]
        for i in range(n):
            p, q = a[i], a[(i + 1) % n]
            b.quad((math.cos(p) * r, math.sin(p) * r, 0), (math.cos(q) * r, math.sin(q) * r, 0), (math.cos(q) * r, math.sin(q) * r, w), (math.cos(p) * r, math.sin(p) * r, w), 'tar', (.40, .40, .40), solid=False, dens=.5)
        for z, s in ((0, -1), (w, 1)):
            f = lambda R, zz: [(math.cos(t) * R, math.sin(t) * R, zz) for t in a]
            for R, zz, lay, c in ((r, z, 'tar', (.40, .40, .40)), (r * .62, z + s * .008, 'paint', (.62, .63, .64)), (r * .22, z + s * .02, 'paint', (.30, .30, .31))):
                pts = [(math.cos(t) * R, math.sin(t) * R) for t in a]
                if s > 0: b.panel((0, 0, zz), (1, 0, 0), (0, 1, 0), [pts], lay, c, solid=False, dens=.5)
                else: b.panel((0, 0, zz), (1, 0, 0), (0, -1, 0), [pts], lay, c, solid=False, dens=.5)


def truck(b, tint=(.40, .44, .33)):
    """Camion militare con cassone telonato."""
    b.box(4.3, 6.2, .1, 2.2, .75, 1.55, 'metal', tint, skip='')
    b.box(4.3, 5.5, .15, 2.15, 1.55, 2.45, 'metal', tint)
    b.box(5.5, 5.52, .30, 2.0, 1.65, 2.30, 'paint', (.10, .13, .15), solid=False)
    for y in (.135, 2.15): b.box(4.6, 5.3, y, y + .015, 1.65, 2.30, 'paint', (.10, .13, .15), solid=False, skip='')
    b.box(6.2, 6.32, .1, 2.2, .55, .85, 'metal', DARK, skip='')
    for y in (.3, 1.7): b.box(6.2, 6.23, y, y + .3, 1.0, 1.25, 'paint', (.95, .94, .86), solid=False)
    b.box(0, 4.2, .05, 2.25, .85, 1.0, 'planks', WHITE, skip='')
    b.box(0, 6.0, .7, 1.6, .55, .85, 'metal', DARK, skip='', dens=.5)
    for y in (.05, 2.19): b.box(0, 4.2, y, y + .06, 1.0, 1.55, 'planks', (.55, .60, .45), skip='')
    b.box(4.14, 4.2, .05, 2.25, 1.0, 2.7, 'metal', tint, skip='')
    n = 6
    a = [math.pi * i / n for i in range(n + 1)]
    pr = [(1.15 + math.cos(t) * 1.1, 1.95 + math.sin(t) * .75) for t in a]
    pr = [(2.25, 1.55)] + pr + [(.05, 1.55)]
    for p, q in zip(pr, pr[1:]):
        b.quad((4.2, p[0], p[1]), (4.2, q[0], q[1]), (0, q[0], q[1]), (0, p[0], p[1]), 'fabric', (.46, .50, .36)) if False else None
        b.quad((0, p[0], p[1]), (4.2, p[0], p[1]), (4.2, q[0], q[1]), (0, q[0], q[1]), 'fabric', (.46, .50, .36))
        b.quad((4.2, p[0], p[1] - .02), (0, p[0], p[1] - .02), (0, q[0], q[1] - .02), (4.2, q[0], q[1] - .02), 'fabric', (.40, .44, .32), solid=False)
    for x in (.9, 2.0, 5.1):
        for y in (.05, 1.95):
            with b.push(x, y, 0): wheel(b, 0, 0, .48, .30)
    b.box(.4, 5.6, .1, 2.2, 0, .85, 'metal', visible=False)
    b.spot(2.0, 1.15, 1.0, 1)


def boat(b, tint=(.25, .45, .62), L=5.6):
    """Barca di legno in secca o ormeggiata."""
    st = [(0, .85, .75, .30), (1.2, 1.0, .72, .12), (2.8, 1.05, .74, .06), (4.2, .85, .82, .10), (5.1, .42, .95, .28), (5.6, .03, 1.08, .62)]
    for (x0, w0, t0, k0), (x1, w1, t1, k1) in zip(st, st[1:]):
        for s in (1, -1):
            f = lambda x, w, z: (x, s * w, z)
            a, c, d, e = f(x0, w0 * .55, k0), f(x1, w1 * .55, k1), f(x1, w1, t1), f(x0, w0, t0)
            if s > 0: a, c, d, e = c, a, e, d
            b.quad(a, c, d, e, 'planks', tint)
            i = lambda p: (p[0], p[1] * .90, p[2])
            b.quad(i(c), i(a), i(e), i(d), 'planks', (.85, .78, .66), solid=False)
            A, C = f(x0, w0, t0), f(x1, w1, t1)
            q = [A, C, i(C), i(A)] if s < 0 else [C, A, i(A), i(C)]
            b.quad(*q, 'wood', (.95, .93, .88), solid=False)
        b.quad((x0, w0 * .55, k0), (x0, -w0 * .55, k0), (x1, -w1 * .55, k1), (x1, w1 * .55, k1), 'planks', tint, solid=False)
        b.quad((x0, -w0 * .5, k0 + .1), (x1, -w1 * .5, k1 + .1), (x1, w1 * .5, k1 + .1), (x0, w0 * .5, k0 + .1), 'planks', (.85, .78, .66))
    b.quad((0, .85, .75), (0, -.85, .75), (0, -.47, .30), (0, .47, .30), 'planks', tint) if False else b.quad((0, .47, .30), (0, -.47, .30), (0, -.85, .75), (0, .85, .75), 'planks', tint)
    b.quad((.02, -.47, .30), (.02, .47, .30), (.02, .80, .75), (.02, -.80, .75), 'planks', (.85, .78, .66), solid=False)
    for x in (1.0, 2.6, 4.0): b.box(x, x + .28, -.86, .86, .52, .57, 'planks', skip='', solid=False)


def tower(b, h=10.5):
    """Torre di osservazione in acciaio: tre rampe esterne e piattaforma coperta."""
    S = 4.6
    c = (.42, .46, .36)
    for x in (0, S - .18):
        for y in (0, S - .18): b.box(x, x + .18, y, y + .18, -.6, h + 2.6, 'metal', c, skip='b', dens=.5)
    n = 6
    rise = h / n
    w = 1.05
    z = 0
    land = []
    for i in range(n):
        if i % 2 == 0: st = (.9, .18, 0)
        else: st = (S - .9, .18 + 2 * w + .10, 180)
        b.stairs(st[0], st[1], z, st[2], w, S - 1.8 - .1, rise, None, 'metal', (.60, .61, .62), 'metal', c, closed=False)
        z += rise
        if i < n - 1:
            x0 = S - 1.0 if i % 2 == 0 else -.1
            b.box(x0, x0 + 1.1, .10, .18 + 2 * w + .12, z - .1, z, 'metal', (.60, .61, .62), skip='')
            b.node(x0 + .5, .6, z); b.node(x0 + .5, .18 + 1.5 * w + .1, z)
            xe = S + .1 if i % 2 == 0 else -.1
            b.rail([(xe, .1), (xe, .18 + 2 * w + .1)], z, 1.0, 'metal', c)
        yb = .14 if i % 2 == 0 else .18 + 2 * w + .14
    # controventi
    for k in range(n):
        z0, z1 = k * rise, (k + 1) * rise
        for y in (.05, S - .05):
            b.quad((.1, y, z0), (.18, y, z0), (S - .1, y, z1), (S - .18, y, z1), 'metal', c, solid=False, dens=.3)
            b.quad((.18, y, z0), (.1, y, z0), (S - .18, y, z1), (S - .1, y, z1), 'metal', c, solid=False, dens=.3)
    # piattaforma: l'ultima rampa (indice 3) arriva verso -x a y ~ 1.3-2.4
    b.slab(-.6, S + .6, -.6, S + .6, h, .12, 'planks', 'metal', (.85, .80, .74), c, hole=(1.0, S - .9, .10, .18 + 2 * w + .12), sides=True, side='metal')
    b.rail([(1.0, .10), (S - .9, .10)], h, 1.0, 'metal', c)
    b.rail([(S - .9, .10), (S - .9, .18 + 2 * w + .12), (1.0, .18 + 2 * w + .12)], h, 1.0, 'metal', c)
    e = .6
    for a, d in (((-e, -e), (S + e, -e)), ((S + e, -e), (S + e, S + e)), ((S + e, S + e), (-e, S + e)), ((-e, S + e), (-e, -e))):
        b.wall(a, d, h, h + 1.0, .06, (), 'corrug', 'corrug', c, c, caps='t', trim=False)
    b.box(-.9, S + .9, -.9, S + .9, h + 2.6, h + 2.72, 'corrug', c, skip='')
    b.node(-.1, 1.8, h); b.node(-.1, 3.4, h); b.node(S * .5, 3.6, h); b.node(S - .1, 3.4, h); b.node(S + .1, 1.4, h); b.node(-.1, .1, h)
    b.spot(S * .5, 3.9, h, 2); b.spot(S + .1, .6, h, 1)


def antenna(b, h=26):
    """Traliccio radio con parabole, solo visivo oltre la base."""
    c1, c2 = (.75, .20, .14), (.92, .91, .88)
    n = 9
    for k in range(n):
        z0, z1 = h * k / n, h * (k + 1) / n
        r0, r1 = 1.5 * (1 - k / n) + .25, 1.5 * (1 - (k + 1) / n) + .25
        c = c1 if k % 2 == 0 else c2
        P = [(math.cos(a) * r0, math.sin(a) * r0, z0) for a in (0, 2.094, 4.189)]
        Q = [(math.cos(a) * r1, math.sin(a) * r1, z1) for a in (0, 2.094, 4.189)]
        for i in range(3):
            bar(b, P[i], Q[i], .055, c, k < 1)
            bar(b, P[i], Q[(i + 1) % 3], .028, c)
            bar(b, Q[i], Q[(i + 1) % 3], .028, c)
    for z, a in ((h * .55, 20), (h * .66, 200), (h * .8, 110)):
        with b.push(0, 0, z, rz=a):
            with b.push(.9, 0, 0, ry=90):
                b.cyl(0, 0, 0, .12, .62, 'metal', c2, n=14, r1=.75, solid=False, bottom=True)
    b.box(-2.2, 2.2, -2.2, 2.2, -.8, .25, 'concrete')


def bar(b, p, q, r, tint, solid=False, lay='metal'):
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    L = np.linalg.norm(d)
    d /= L
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    c = [u * r + v * r, -u * r + v * r, -u * r - v * r, u * r - v * r]
    for i in range(4):
        a, e = c[i], c[(i + 1) % 4]
        b.quad(p + a, p + e, q + e, q + a, lay, tint, solid=solid, dens=.3)


def pier(b, L=26, w=2.8):
    """Pontile di legno verso -y."""
    b.slab(0, w, -L, 0, 0, .14, 'planks', 'planks', (.88, .84, .78), sides=True, side='planks')
    n = round(L / 3.4)
    for i in range(n + 1):
        for x in (.0, w - .22): b.cyl(x + .11, -L * i / n + (.12 if i == n else 0) - (.12 if i == 0 else 0), -5, .55, .13, 'planks', (.62, .56, .50), n=8)
    for i in range(int(L // 2.5) + 1): b.node(w / 2, -min(L - .5, i * 2.5), 0)
    b.spot(w / 2, -L + 1.2, 0, 1)


def ruin(b, rng):
    """Casale in rovina: muri spezzati, senza tetto."""
    W, D = 11, 8
    def broken(a, c, hs, ops=()):
        a, c = np.array(a, float), np.array(c, float)
        L = np.linalg.norm(c - a)
        d = (c - a) / L
        n = len(hs)
        for i, h in enumerate(hs):
            s0, s1 = L * i / n, L * (i + 1) / n
            if h <= 0: continue
            b.wall(a + d * s0, a + d * s1, -.6, h, .5, (), 'stone', 'stone', (.92, .90, .84), (.92, .90, .84), caps='abt', trim=False)
    broken((0, .25), (W, .25), [3.2, 2.9, 2.1, 0, 0, .9, 1.6, 2.6])
    broken((W - .25, .5), (W - .25, D - .5), [2.4, 1.1, .8, 0, 1.4, 2.2])
    broken((W, D - .25), (0, D - .25), [2.6, 1.8, 0, 1.0, 1.0, 2.4, 3.1, 3.4])
    broken((.25, D - .5), (.25, .5), [3.0, 2.6, 1.2, 0, 2.2, 3.0])
    broken((6.2, .5), (6.2, D - .5), [1.5, .9, 0, 0, 1.2, 2.0])
    for _ in range(9):
        x, y, s = rng.uniform(.8, W - .8), rng.uniform(.8, D - .8), rng.uniform(.25, .55)
        with b.push(x, y, -.05, rz=rng.uniform(0, 90), rx=rng.uniform(-10, 10)): b.box(-s, s, -s * .6, s * .6, 0, s * .8, 'stone')
    b.spot(2.5, 3, 0, 1); b.spot(8.5, 5.5, 0, 1); b.spot(3, 6, 0)
    grid_nodes(b, Room(.6, .6, W - .6, D - .6, 0), 1.8, None)


def tent(b, c=(.46, .50, .36)):
    L, w, h, e = 6.0, 4.4, 2.7, 1.5
    P = lambda s: [(-w / 2, e), (0, h), (w / 2, e)]
    for a, d in (((0, -w / 2, e), (0, 0, h)), ((0, 0, h), (0, w / 2, e))):
        A, B_, C, D = a, (L, a[1], a[2]), (L, d[1], d[2]), d
        b.quad(A, B_, C, D, 'fabric', c)
        b.quad(B_, A, D, C, 'fabric', tuple(v * .8 for v in c), solid=False)
    for y, s in ((-w / 2, 1), (w / 2, -1)):
        q = [(0, y, 0), (L, y, 0), (L, y, e), (0, y, e)]
        if s < 0: q = [q[1], q[0], q[3], q[2]]
        b.quad(*q, 'fabric', c); b.quad(q[1], q[0], q[3], q[2], 'fabric', tuple(v * .8 for v in c), solid=False)
    q = [(L, -w / 2, 0), (L, w / 2, 0), (L, w / 2, e), (L, 0, h), (L, -w / 2, e)]
    b.panel((L, 0, 0), (0, 1, 0), (0, 0, 1), [[(p[1], p[2]) for p in q]], 'fabric', c)
    b.panel((L, 0, 0), (0, -1, 0), (0, 0, 1), [[(-p[1], p[2]) for p in reversed(q)]], 'fabric', tuple(v * .8 for v in c), solid=False)
    for x in (0, L): b.box(x - .04, x + .04, -.04, .04, 0, h, 'metal', DARK, skip='b', dens=.4, solid=False)
    b.box(3.9, 5.6, -1.9, -1.0, 0, .75, 'planks', skip='b')
    b.box(4.2, 5.4, 1.0, 1.9, 0, .6, 'crate')
    b.spot(4.7, -1.45, .77, 1); b.spot(2.0, .8, 0, 1)
    grid_nodes(b, Room(.3, -1.8, 5.4, 1.8, 0), 1.8, None)
    b.node(-1.0, 0, 0, 'door')
