"""Ripari sparsi per la mappa: sacchi, blocchi, cataste, balle, tubi, bancali, muretti, gabbioni.

Accovacciati (1,22 m) si sta nascosti dietro la parte bassa, alta 1,20-1,30 m, e in piedi si spara da sopra; molti pezzi hanno a un capo
una parte alta quanto una persona, dietro cui sporgersi di lato. disponi() misura quanto e' lontano il riparo piu' vicino da ogni punto
all'aperto e ne mette uno dove la distanza e' maggiore, finche' nessun punto resta troppo scoperto. Generatore di numeri a parte.
"""
import math
import numpy as np
from build import *
import houses as K

rng = np.random.default_rng(1808)
U = lambda a, b: float(rng.uniform(a, b))
GIU = .45          # quanto i pezzi affondano nel terreno, per seguire il pendio


def grigio(): k = U(.86, 1.02); return (k, k * .985, k * .95)


def sacchi(b, L=3.0, righe=6, x0=0.0):
    """Parapetto di sacchi con la scarpa: ogni fila rientra un poco."""
    n = round(L / .52)
    for j in range(righe):
        o = (j % 2) * .26
        for i in range(n - (j % 2)):
            x, z = x0 + i * .52 + o, j * .2; k = U(.90, 1.06); c = (.72 * k, .63 * k, .46 * k); w = .29 - j * .013 + U(-.012, .012); g = U(0, .012)
            # rigonfio: tre facce per lato, quella di mezzo sporge ed e' piu' lunga
            P = [(z + g * .5, w - .075, .075), (z + .055, w, .012), (z + .15, w, .012), (z + .207, w - .075, .075)]
            for (za, wa, ea), (zb, wb, eb), t in zip(P, P[1:], (.86, 1, 1.05)):
                for s in (-1, 1):
                    p = [(x + ea, s * wa, za), (x + .52 - ea, s * wa, za), (x + .52 - eb, s * wb, zb), (x + eb, s * wb, zb)]; b.quad(*(p if s < 0 else p[::-1]), 'fabric', tuple(v * t for v in c), solid=False, dens=.7)
                if i in (0, n - (j % 2) - 1):      # testa del sacco
                    e = -1 if i == 0 else 1; X = lambda q: x + (q if i == 0 else .52 - q); p = [(X(ea), -wa, za), (X(ea), wa, za), (X(eb), wb, zb), (X(eb), -wb, zb)]; b.quad(*(p if e > 0 else p[::-1]), 'fabric', tuple(v * t * .95 for v in c), solid=False, dens=.7)
            if j == righe - 1: b.panel((x + .015, -w + .07, z + .206), (1, 0, 0), (0, 1, 0), [[(.05, 0), (.44, 0), (.44, 2 * w - .14), (.05, 2 * w - .14)]], 'fabric', tuple(v * 1.05 for v in c), solid=False, dens=.8)
    b.box(x0 + .29, x0 + n * .52 - .29, -.145, .145, -GIU, righe * .2, 'fabric', (.50, .43, .31), solid=False)
    b.box(x0, x0 + n * .52, -.21, .21, -GIU, righe * .2, 'fabric', visible=False)


def nido(b):
    """Postazione ad angolo."""
    sacchi(b, 3.12, 6)
    with b.push(.02, .16, 0, rz=90): sacchi(b, 2.08, 6)


def blocco(b, x, y, z, l=1.2, d=.6, h=.6, bozze=True):
    g = .006; c = grigio(); b.box(x + g, x + l - g, y + g, y + d - g, z + g, z + h, 'concrete', c)
    if bozze:
        for i in range(round(l / .6)): X = x + .3 + i * .6; b.cyl(X, y + d / 2, z + h, z + h + .07, .17, 'concrete', c, n=8, r1=.13, dens=.6, solid=False)


def blocchi(b, alto=True):
    """Blocchi di cemento a incastro: due file, e a un capo la terza e la quarta."""
    for x in (0, 1.2, 2.4 - .6): blocco(b, x, -.3, -.02 if x < 1.8 else -.02, 1.2 if x < 1.8 else .6, bozze=False)
    b.box(.02, 2.38, -.28, .28, -GIU, 0, 'concrete', grigio())
    sotto = alto; blocco(b, 0, -.3, .58, .6, bozze=not sotto); blocco(b, .6, -.3, .58, 1.2); blocco(b, 1.8, -.3, .58, .6)
    if alto: blocco(b, 0, -.3, 1.18, .6, bozze=False); blocco(b, 0, -.3, 1.78, .6, h=.30)


def tubo(b):
    """Tubo di cemento coricato, con le zeppe."""
    r, q, L, n = .62, .49, 2.4, 16; c = grigio()
    with b.push(-L / 2, 0, r - .02):
        b.cyl(0, 0, 0, L, r, 'concrete', c, n=n, axis='x', cap=False)
        for X, s in ((0, -1), (L, 1)):
            for i in range(n):
                a, e = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; f = lambda t, k: (X, math.cos(t) * k, math.sin(t) * k)
                p = (f(a, r), f(e, r), f(e, q), f(a, q)); b.quad(*(p if s > 0 else p[::-1]), 'concrete', tuple(v * .95 for v in c), solid=False, dens=.6)
        for i in range(n):
            a, e = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; b.quad((L, math.cos(a) * q, math.sin(a) * q), (0, math.cos(a) * q, math.sin(a) * q), (0, math.cos(e) * q, math.sin(e) * q), (L, math.cos(e) * q, math.sin(e) * q), 'concrete', tuple(v * .8 for v in c), solid=False, dens=.4)
    for x in (-.8, .8):
        for s in (-1, 1): b.box(x - .1, x + .1, *sorted((s * .42, s * .66)), -GIU, .13, 'planks', (.80, .66, .48), dens=.5)
    b.box(-L / 2, L / 2, -.42, .42, -.02, 1.14, 'concrete', visible=False)


def bancali(b, n=8, x=0.0):
    """Pila di bancali: assi e traversi."""
    for i in range(n):
        z = i * .144; j, k = U(-.03, .03), U(-.03, .03); c = tuple(v * U(.86, 1.08) for v in (1.12, .94, .70))
        with b.push(x + j, k, z, rz=U(-1.6, 1.6)):
            for y in (-.52, .42): b.box(-.6, .6, y, y + .10, 0, .115, 'planks', tuple(v * .82 for v in c), dens=.5, solid=False, skip='bt')
            b.box(-.05, .05, -.515, .515, 0, .115, 'planks', tuple(v * .7 for v in c), dens=.5, solid=False, skip='btew')
            b.box(-.6, .6, -.52, .52, .115, .142, 'planks', c, dens=.5, solid=False, skip='b' if i == n - 1 else 'bt', turn=True)
    b.box(x - .56, x + .56, -.48, .48, -GIU, n * .144 - .01, 'planks', (.46, .37, .26), turn=True)


def pile(b):
    bancali(b, 13 if rng.random() < .6 else 9, -.64); bancali(b, 8, .64)


def catasta(b, L=2.6, h=1.24, p=.95):
    """Legna accatastata fra quattro pali: si vedono le teste dei tronchi."""
    r = .152; righe = int(h / (r * 1.76)); m = int(L / (r * 2.04))
    b.box(0, L, -p / 2 + .05, p / 2 - .05, -GIU, h - .06, 'planks', (.50, .38, .26), solid=False, turn=True)
    for j in range(righe):
        for i in range(m - j % 2):
            x = r + .02 + i * r * 2.04 + (j % 2) * r; z = r + j * r * 1.76; k = U(.80, 1.12); R = r * U(.86, 1.06); e = U(0, .05); c = (.86 * k, .62 * k, .37 * k)
            for s in (-1, 1): b.panel((x, s * (p / 2 + e), z), (-s, 0, 0), (0, 0, 1), [[(math.cos(t) * R, math.sin(t) * R) for t in (np.arange(8) + U(0, 1)) / 8 * 2 * math.pi]], 'plaster', c, solid=False, dens=.7, off=(U(0, 1), U(0, 1)))
            if j == righe - 1: b.box(x - R * .8, x + R * .8, -p / 2, p / 2, z, z + R * .92, 'planks', (.52 * k, .39 * k, .27 * k), skip='bns', solid=False, dens=.6, turn=True)
    for x in (-.05, L + .05):
        for y in (-p / 2 + .1, p / 2 - .1): b.box(x - .045, x + .045, y - .045, y + .045, -GIU, h + .22, 'planks', (.80, .66, .48), dens=.5, solid=False, turn=True)
    b.box(-.06, L + .06, -p / 2, p / 2, -GIU, h, 'planks', visible=False)


def balle(b):
    """Balle di fieno squadrate: due sotto, e una terza sopra a un capo."""
    for x, z, a in ((0, 0, U(-3, 3)), (1.62, 0, U(-3, 3))) + (((U(-.1, .15), 1.2, U(-7, 7)),) if rng.random() < .75 else ()):
        with b.push(x, 0, z, rz=a):
            k = U(.92, 1.05); g = .06; lo = -GIU if z == 0 else 0
            b.box(-.8, .8, -.55 + g, .55 - g, lo, 1.2, 'hay', (k, k, k)); b.box(-.8 + g, .8 - g, -.55, .55, lo, 1.2 - g, 'hay', (k * .97, k * .97, k * .95), solid=False)
            for y in (-.28, .28): b.box(-.806, .806, y - .012, y + .012, lo, 1.206, 'fabric', (.30, .34, .22), solid=False, dens=.3)


def muretto(b):
    """Avanzo di muro in pietra: un'ala bassa, uno spigolo ancora in piedi."""
    c = (.96, .93, .88); t = .23
    prof = [(0, 2.0), (.55, 1.92), (.80, 1.55), (1.15, 1.42), (1.35, 1.24), (3.0, 1.20)]
    for (x0, h0), (x1, h1) in zip(prof, prof[1:]):
        b.panel((0, -t, 0), (1, 0, 0), (0, 0, 1), [[(x0, -GIU), (x1, -GIU), (x1, h1), (x0, h0)]], 'stone', c); b.panel((0, t, 0), (-1, 0, 0), (0, 0, 1), [[(-x1, -GIU), (-x0, -GIU), (-x0, h0), (-x1, h1)]], 'stone', c)
        b.quad((x0, -t, h0), (x1, -t, h1), (x1, t, h1), (x0, t, h0), 'stone', (.90, .86, .78))
    b.box(3.0, 3.001, -t, t, -GIU, 1.20, 'stone', c, skip='nswtb'); b.quad((3.0, -t, -GIU), (3.0, t, -GIU), (3.0, t, 1.20), (3.0, -t, 1.20), 'stone', c)
    b.quad((0, t, -GIU), (0, -t, -GIU), (0, -t, 2.0), (0, t, 2.0), 'stone', c)
    with b.push(t, t, 0, rz=90):
        for (x0, h0), (x1, h1) in (((0, 1.9), (.5, 1.5)), ((.5, 1.5), (1.5, 1.22))):
            b.panel((0, -t, 0), (1, 0, 0), (0, 0, 1), [[(x0, -GIU), (x1, -GIU), (x1, h1), (x0, h0)]], 'stone', c); b.panel((0, t, 0), (-1, 0, 0), (0, 0, 1), [[(-x1, -GIU), (-x0, -GIU), (-x0, h0), (-x1, h1)]], 'stone', c)
            b.quad((x0, -t, h0), (x1, -t, h1), (x1, t, h1), (x0, t, h0), 'stone', (.90, .86, .78))
        b.quad((1.5, -t, -GIU), (1.5, t, -GIU), (1.5, t, 1.22), (1.5, -t, 1.22), 'stone', c)
    for i in range(5):
        x, y = U(.2, 3.2), U(.42, .85) * (1 if rng.random() < .5 else -1); s = U(.10, .20)
        with b.push(x, y, 0, rz=U(0, 90)): b.box(-s, s, -s * .7, s * .7, -.1, s * 1.1, 'stone', (.92, .88, .82), dens=.5, solid=False)


def gabbioni(b):
    """Cassoni di rete e tela pieni di terra, in uso nei campi militari."""
    def uno(x, z, h=1.24):
        k = U(.92, 1.05); c = (.66 * k, .60 * k, .44 * k); lo = -GIU if z == 0 else 0
        b.box(x - .54, x + .54, -.52, .52, z + lo, z + h, 'fabric', c, top='dirt', ttint=(.9, .85, .76))
        for q in (.02, h * .5, h - .03): b.box(x - .555, x + .555, -.535, .535, z + q, z + q + .022, 'metal', (.42, .42, .40), skip='tb', solid=False, dens=.3)
        for a in (-.52, 0, .52):
            b.box(x + a - .011, x + a + .011, -.535, .535, z + max(lo, 0), z + h, 'metal', (.42, .42, .40), skip='ewtb', solid=False, dens=.3)
            b.box(x - .555, x + .555, a * .96 - .011, a * .96 + .011, z + max(lo, 0), z + h, 'metal', (.42, .42, .40), skip='nstb', solid=False, dens=.3)
    for i in range(3): uno(i * 1.09, 0)
    if rng.random() < .7: uno(0, 1.24, .72)


def casse(b):
    k = U(.85, 1.05); c = (k, k, k)
    with b.push(0, -.6, -.03): K.crate(b, 1.24, c)
    with b.push(1.34, -.55, -.03, rz=U(-4, 6)): K.crate(b, 1.2, c)
    with b.push(.12, -.46, 1.21, rz=U(-5, 9)): K.crate(b, .86, c)


def lamiere(b):
    """Barricata alta di lamiere e pali, con un'ala bassa."""
    for i, (x, h) in enumerate(((0, 1.95), (.95, 1.88), (1.9, 1.24))):
        k = U(.8, 1.05); c = [(.56 * k, .60 * k, .62 * k), (.62 * k, .44 * k, .34 * k), (.44 * k, .52 * k, .50 * k)][int(rng.integers(3))]
        b.box(x, x + .99, -.035 + i * .012, .035 + i * .012, -GIU, h, 'corrug', c)
    for x, h in ((.10, 1.9), (1.0, 1.9), (1.92, 1.85), (2.78, 1.2)):
        b.box(x - .05, x + .05, .06, .16, -GIU, h, 'planks', (.84, .70, .52), dens=.5, solid=False, turn=True)
        with b.push(x, .14, h * .62, rx=-38): b.box(-.035, .035, -.03, .03, -h * .95, 0, 'planks', (.80, .66, .48), dens=.4, solid=False, turn=True)
    for z in (.5, 1.1): b.box(0, 2.88, .06, .10, z, z + .09, 'planks', (.80, .64, .46), dens=.5, solid=False)


# nome: funzione, ingombro in pianta (x0, x1, y0, y1)
PEZZI = {'sacchi': (sacchi, (0, 3.12, -.3, .3)), 'nido': (nido, (-.3, 3.12, -.3, 2.3)), 'blocchi': (blocchi, (0, 2.4, -.3, .3)), 'tubo': (tubo, (-1.2, 1.2, -.66, .66)), 'pile': (pile, (-1.26, 1.26, -.55, .55)),
         'catasta': (catasta, (-.1, 2.7, -.55, .55)), 'balle': (balle, (-.85, 2.45, -.6, .6)), 'muretto': (muretto, (-.02, 3.0, -.3, 1.75)), 'gabbioni': (gabbioni, (-.56, 2.74, -.55, .55)), 'casse': (casse, (0, 2.6, -.65, .72)), 'lamiere': (lamiere, (0, 2.9, -.05, .9))}
# per zona: distanza tollerata dal riparo piu' vicino, pezzi con i loro pesi
ZONE = {'borgo': (8.0, dict(sacchi=3, nido=2, blocchi=3, casse=2, pile=2)), 'porto': (8.5, dict(casse=3, pile=3, tubo=2, blocchi=2)), 'industria': (9.0, dict(blocchi=3, tubo=3, pile=3, lamiere=2)),
        'avamposto': (8.5, dict(gabbioni=4, sacchi=2, nido=2)), 'fattoria': (9.5, dict(balle=4, catasta=3, muretto=1)), 'motel': (9.0, dict(blocchi=3, sacchi=2, pile=2, lamiere=1)), 'villa': (9.5, dict(muretto=3, catasta=2, sacchi=1)),
        'strada': (11.5, dict(blocchi=3, sacchi=3, nido=1, lamiere=1)), 'campo': (15.5, dict(muretto=4, catasta=3, balle=3, tubo=.4))}


def disponi(b, T, PADS, ROADS, HM, ground, seg_dist, half):
    import bpy  # porta con se' mathutils
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    F = np.array(b.flag); I = np.array(b.IDX)[(F & 2) > 0]; B = BVHTree.FromPolygons(np.array(b.P).tolist(), I.tolist())
    alberi = T[:, :2]; raggio = np.where(T[:, 5] == 3, .9 * T[:, 3], np.where(T[:, 5] == 4, 1.0 * T[:, 3], .5)); pieno = np.isin(T[:, 5], (1, 4))
    DIR = [Vector((math.cos(a), math.sin(a), 0)) for a in np.arange(16) / 16 * 2 * math.pi]
    def aperto(x, y, z): return B.ray_cast(Vector((x, y, z + .05)), Vector((0, 0, 1)), 40)[0] is None
    def vicino(x, y, z, h=1.0, m=22.0):       # distanza dal solido piu' vicino alto almeno un metro
        r = m
        for d in DIR:
            q = B.ray_cast(Vector((x, y, z + h)), d, r)
            if q[0] is not None: r = min(r, q[3])
        return r
    def zona(x, y):
        for n, (cx, cy, hx, hy, z, bl) in PADS.items():
            if n in ZONE and abs(x - cx) < hx + 2 and abs(y - cy) < hy + 2: return n
        return 'strada' if min(float(seg_dist(x, y, p)) - w for p, w, k in ROADS if k > 0) < 5 else 'campo'
    P = []
    for x in np.arange(-half + 16, half - 15, 3.0):
        for y in np.arange(-half + 16, half - 15, 3.0):
            z = float(ground(x, y))
            if z < .8 or not aperto(x, y, z): continue
            n = zona(x, y); d = vicino(x, y, z); e = np.hypot(*(alberi[pieno] - (x, y)).T).min() if pieno.any() else 99; P.append((x, y, min(d, e), ZONE[n][0], n))
    XY = np.array([p[:2] for p in P]); D = np.array([p[2] for p in P]); S = np.array([p[3] for p in P]); N = [p[4] for p in P]; prima = D.copy(); messi, no = [], np.zeros(len(P), int)
    while True:
        k = np.where(no < 4, D / S, 0); i = int(k.argmax())
        if k[i] <= 1.0: break
        n = N[i]; ok = False
        for _ in range(24):
            W = ZONE[n][1]; nome = str(rng.choice(list(W), p=np.array(list(W.values())) / sum(W.values()))); f, (x0, x1, y0, y1) = PEZZI[nome]; x, y = XY[i] + rng.uniform(-3.2, 3.2, 2)
            vie = [(float(seg_dist(x, y, p)) - w, p) for p, w, _k in ROADS]; dv, via = min(vie, key=lambda v: v[0])
            if n in ('borgo', 'porto', 'industria', 'villa'): a = 90 * int(rng.integers(4)) + U(-9, 9)
            elif dv < 6: q = np.array(via); j = int(np.argmin(np.hypot(*(q - (x, y)).T))); d = q[min(j + 1, len(q) - 1)] - q[max(j - 1, 0)]; a = math.degrees(math.atan2(d[1], d[0])) + (90 if rng.random() < .6 else 0) + U(-14, 14)
            else: a = U(0, 360)
            if -1.9 < dv < -.2: continue                                    # niente muri in mezzo alla carreggiata
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); mx, my = (x0 + x1) / 2, (y0 + y1) / 2; ox, oy = x - (mx * ca - my * sa), y - (mx * sa + my * ca)
            C = [(ox + u * ca - v * sa, oy + u * sa + v * ca) for u in np.linspace(x0, x1, 4) for v in (y0, (y0 + y1) / 2, y1)]; Z = [float(ground(*c)) for c in C]
            if max(Z) - min(Z) > .42 or min(Z) < .7: continue
            if any(not aperto(*c, float(ground(*c))) for c in C): continue
            R = math.hypot(x1 - x0, y1 - y0) / 2; l = np.hypot(*(alberi - (x, y)).T)
            if (l < raggio + R * .8 + .5).any(): continue
            if any(math.hypot(x - m[1], y - m[2]) < 6.0 for m in messi): continue
            # intorno si deve poter girare: niente solidi a meno di 1,5 m dal bordo, a tre altezze
            if any(vicino(*c, float(ground(*c)), h, 3.0) < 1.5 for c in C for h in (.35, 1.0, 1.7)): continue
            with b.push(ox, oy, float(np.mean(Z)), rz=a): f(b)
            messi.append((nome, x, y, a, n)); D = np.minimum(D, np.maximum(0, np.hypot(*(XY - (x, y)).T) - R * .7)); ok = True; break
        if not ok: no[i] += 4 if n == 'campo' else 1
    cont = {}
    for m in messi: cont[m[0]] = cont.get(m[0], 0) + 1
    print('ripari', len(messi), cont, 'per zona', {z: sum(m[4] == z for m in messi) for z in ZONE})
    print('riparo piu\' vicino: prima media %.1f p90 %.1f max %.1f | dopo media %.1f p90 %.1f max %.1f; oltre la soglia %d di %d' % (prima.mean(), np.percentile(prima, 90), prima.max(), D.mean(), np.percentile(D, 90), D.max(), int((D > S).sum()), len(D)))
    return messi
