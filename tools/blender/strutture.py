"""Strutture di contrada: mulino, trulli, cantiere con gru, serre, officina, segheria, chiesetta, torre costiera,
casematte, capanni, acquedotto, cabina elettrica, serbatoio, chiosco, edicola votiva, cartelli stradali.

Come in houses.py ogni funzione lavora in coordinate locali: fronte su y = 0, angolo in (0, 0). Numeri a caso da un generatore a parte,
cosi' le case gia' costruite non cambiano.
"""
import math
import numpy as np
from build import *
import houses as K
import decor as X
import arredo as C
import ripari as Q
from houses import Room, against, free_spot, furnish, grid_nodes, lampada, H, DW, DH, WHITE, CREAM, OCHRE, PINK, SAGE, SKY, DARK, STEEL, GREEN, BLUE, RED, YEL

rng = np.random.default_rng(515)
U = lambda a, b: float(rng.uniform(a, b))
CEM = (.90, .89, .86)          # cemento a vista
TERRA = (.66, .36, .24)        # cotto
N = dict(solid=False)


def edificio(b, tipo='casa'):
    """Un edificio nuovo: i suoi mobili formano un gruppo per piano."""
    b.edificio = getattr(b, 'edificio', 0) + 1; b.gruppo = f'e{b.edificio}p0'; b.tipo = tipo; b.finestre = []


def piano(b, f): b.gruppo = f'e{b.edificio}p{f}'


def zoccolo(b, W, D, lay='stone', tint=(.9, .87, .82), giu=1.4):
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, D)), ((W, D), (0, D)), ((0, D), (0, 0))): b.quad((*a, -giu), (*c, -giu), (*c, 0), (*a, 0), lay, tint)


def varco(b, x, y0, y1, z=0.0, asse='y'):
    """Nodi prima, dentro e dopo una porta."""
    for q in (y0, (y0 + y1) / 2, y1): b.node(*((x, q) if asse == 'y' else (q, x)), z, 'door')


def anello(b, n, R, t, z0, z1, ops, lay, tint, inn='plaster', tin=WHITE, fase=0.0, tinte=None, trim=True, caps='ab'):
    """Muro ad n lati attorno all'origine: la faccia esterna tocca il cerchio di raggio R. Il lato 0 guarda a sud. ops = {lato: aperture}."""
    P = [(R * math.cos(a), R * math.sin(a)) for a in (math.radians(-90 - 180 / n + 360 * i / n + fase) for i in range(n + 1))]
    for i in range(n):
        a, c = np.array(P[i]), np.array(P[i + 1]); d = (c - a) / np.linalg.norm(c - a); m = np.array((-d[1], d[0])) * t / 2
        b.wall(a + m, c + m, z0, z1, t, ops.get(i, ()), lay, inn, tinte[i % len(tinte)] if tinte else tint, tin, caps=caps, trim=trim)
    return P


def lato_di(b, P, i):
    """Entra nella facciata i di un anello: x lungo il muro, y negativa verso fuori."""
    a, c = P[i], P[i + 1]; b.push(a[0], a[1], 0, rz=math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])))


def tondo(b, R, z, t, top, bot, ttop=W, tbot=W, buchi=(), n=12, fase=0.0):
    """Solaio a n lati centrato nell'origine, con fori rettangolari (x0, x1, y0, y1). Si taglia a strisce lungo x."""
    P = [(R * math.cos(a), R * math.sin(a)) for a in (math.radians(-90 - 180 / n + 360 * i / n + fase) for i in range(n))]
    xs = sorted({round(p[0], 4) for p in P} | {v for h in buchi for v in h[:2]})
    def lim(x):
        y = []
        for (ax, ay), (cx, cy) in zip(P, P[1:] + P[:1]):
            if abs(cx - ax) < 1e-6:
                if abs(x - ax) < 1e-4: y += [ay, cy]
            elif min(ax, cx) - 1e-4 <= x <= max(ax, cx) + 1e-4: y.append(ay + (cy - ay) * (x - ax) / (cx - ax))
        return min(y), max(y)
    Z = []
    for x0, x1 in zip(xs, xs[1:]):
        if x1 - x0 < 1e-3: continue
        (a0, c0), (a1, c1) = lim(x0), lim(x1); tagli = [(-99, -99)] + sorted((h[2], h[3]) for h in buchi if h[0] <= x0 + 1e-4 and h[1] >= x1 - 1e-4) + [(99, 99)]
        for (_, lo), (hi, _) in zip(tagli, tagli[1:]):
            q = [(x0, max(a0, lo)), (x1, max(a1, lo)), (x1, min(c1, hi)), (x0, min(c0, hi))]
            if q[2][1] - q[1][1] < 1e-3 and q[3][1] - q[0][1] < 1e-3: continue
            Z.append(q)
    b.panel((0, 0, z), (1, 0, 0), (0, 1, 0), Z, top, ttop); b.panel((0, 0, z - t), (1, 0, 0), (0, -1, 0), [[(x, -y) for x, y in reversed(q)] for q in Z], bot, tbot)
    for a, c, d, e in buchi:
        for p, q in (((a, d), (a, e)), ((a, e), (c, e)), ((c, e), (c, d)), ((c, d), (a, d))): b.quad((*p, z - t), (*q, z - t), (*q, z), (*p, z), 'concrete')


# ------------------------------------------------------------------ mulino a vento
def mulino(b, _=None):
    """Torre a dodici lati imbiancata a calce, tre piani, macine, cappa di legno e pale con la tela strappata. Pianta 9.2 x 9.2."""
    n, R, t, f = 12, 4.6, .45, 3.0; Ri = R * math.cos(math.pi / n) - t; edificio(b, 'deposito'); LEG = (.50, .38, .28)
    with b.push(R, R):
        L = 2 * R * math.sin(math.pi / n); m = L / 2; porta = [(m - DW / 2, m + DW / 2, 0, DH)]; fin = lambda w=.9: [(m - w / 2, m + w / 2, .95, 2.15)]
        for k in range(3):
            ops = {0: porta, 6: porta, 3: fin(), 9: fin()} if k == 0 else {i: fin() for i in ((1, 4, 7, 10) if k == 1 else (0, 2, 4, 6, 8, 10))}
            P = anello(b, n, R, t, k * f, (k + 1) * f, ops, 'plaster', WHITE, tin=(.95, .92, .85))
            for i, o in ops.items():
                if o[0][2] < .3: continue
                lato_di(b, P, i)
                with b.push(0, 0, k * f): X.telaio(b, *o[0], (.24, .40, .52)); X.persiane(b, *o[0], (.24, .40, .52), 4)
                b.pop()
        for i in range(n):      # zoccolo di pietra e cornice sotto la cappa
            lato_di(b, P, i)
            for x0, x1 in ([(-.02, L + .02)] if i % 6 else [(-.02, m - DW / 2 - .1), (m + DW / 2 + .1, L + .02)]): b.box(x0, x1, -.10, .02, -1.4, .85, 'stone', (.95, .92, .86), skip='bn', top='concrete')
            b.box(-.04, L + .04, -.14, .02, 3 * f - .28, 3 * f - .02, 'concrete', X.CAL, skip='n', dens=.7, **N); b.box(-.02, L + .02, -.06, .02, f - .06, f + .10, 'concrete', X.CAL, skip='n', dens=.6, **N); b.pop()
        # scale: una sul lato est che sale a nord, l'altra a ovest che scende a sud
        g = Ri - 1.14; h1, h2 = (g - .95, g, -1.65, 1.8), (-g, -g + .95, -1.8, 1.65)
        tondo(b, Ri + .02, .03, .05, 'tile', 'concrete', n=n); tondo(b, Ri + .02, f, .2, 'planks', 'planks', buchi=[h1], n=n); tondo(b, Ri + .02, 2 * f, .2, 'planks', 'planks', buchi=[h2], n=n); tondo(b, Ri + .3, 3 * f, .12, 'planks', 'planks', (.8, .75, .7), (.8, .7, .6), n=n)
        b.stairs(g, -2.2, .03, 90, .95, 4.0, f - .03, None, 'planks', (.95, .85, .75), 'plaster', WHITE, closed=True); b.stairs(-g, 2.2, f, 270, .95, 4.0, f, None, 'planks', (.95, .85, .75), 'planks', (.8, .7, .6), closed=False)
        for (x0, x1, y0, y1), z, s in ((h1, f, 1), (h2, 2 * f, -1)): xi, xe = (x0, x1) if s > 0 else (x1, x0); yp = y0 if s > 0 else y1; b.rail([(xi, y0), (xi, y1)], z, .95, 'wood', LEG); b.rail([(xe, y0), (xe, y1)], z, .95, 'wood', LEG); b.rail([(xi, yp), (xe, yp)], z, .95, 'wood', LEG)
        for k in range(1, 3): X.travi(b, -2.9, 2.9, -2.4, 2.4, k * f - .2, (), (.44, .32, .22)) if k == 2 else None
        # albero, ingranaggi, macine
        b.cyl(0, 0, f + 1.02, 3 * f, .17, 'planks', LEG, n=8, cap=False, turn=True)
        for z, r, h in ((3 * f - .75, 1.05, .16), (2 * f + .35, .55, .3)):
            b.cyl(0, 0, z, z + h, r, 'planks', (.60, .46, .33), n=16, bottom=True, solid=z < 2 * f + 1)
            for i in range(16):
                with b.push(0, 0, z, rz=i * 22.5): b.box(r - .02, r + .09, -.05, .05, .02, h - .02, 'wood', (.42, .30, .20), skip='w', dens=.4, **N)
        b.cyl(0, 0, f, f + .42, .98, 'planks', (.66, .50, .36), n=16); b.cyl(0, 0, f + .42, f + .70, .88, 'stone', (.96, .94, .90), n=16); b.cyl(0, 0, f + .74, f + 1.02, .88, 'stone', (.90, .88, .84), n=16, bottom=True)
        for x, y, a in ((.9, 2.35, 20), (.1, 2.6, -14), (-.9, -2.5, 8)):      # sacchi di farina
            with b.push(x, y, .03, rz=a): b.cyl(0, 0, 0, .62, .26, 'fabric', (.86, .80, .66), n=8, r1=.20); b.cyl(0, 0, .62, .76, .10, 'fabric', (.82, .76, .62), n=6, r1=.13, **N)
        RR = [Room(-1.6, -2.3, 1.6, 2.6, z) for z in (.03, f, 2 * f)]; RR[1].used += [(-1.1, -1.1, 1.1, 1.1)]; RR[0].used += [(-.8, -3, .8, -1.2), (-.8, 1.4, .8, 3)]; RR[2].used += [(-.7, -.7, .7, .7)]
        for k, r in enumerate(RR):
            piano(b, k); free_spot(b, rng, r, k // 2); free_spot(b, rng, r, 1 if k else 0)
            for x, y in ((-1.7, -1.7), (0, -2.6), (1.2, -2.4), (-1.2, 2.4), (0, 2.6), (1.3, 0), (-1.3, 0)): b.node(x, y, r.z)
            lampada(b, .9 if k else 0, -1.5 if k else 0, r.z, 2.62, 90)
        for s in (-1, 1): varco(b, 0, s * (R + .9), s * (Ri - .7))
        # cappa e pale
        z = 3 * f; k = 12
        for (r0, za), (r1, zb) in (((R + .34, z - .06), (R + .10, z + .16)), ((R + .10, z + .16), (R * .62, z + 1.75)), ((R * .62, z + 1.75), (.24, z + 3.1))): b.cyl(0, 0, za, zb, r0, 'planks', (.66, .56, .46), n=k, r1=r1, cap=zb > z + 3)
        tondo(b, R + .34, z - .05, .01, 'planks', 'planks', (.6, .5, .42), (.6, .5, .42), n=n); b.cyl(0, 0, z + 3.1, z + 3.9, .05, 'metal', DARK, n=6, r1=.02, **N)
        with b.push(0, -R * .62, z + 1.05, rx=-9):
            with b.push(0, 0, 0, rx=90): b.cyl(0, 0, -.9, 2.95, .20, 'planks', LEG, n=8, turn=True, **N); b.cyl(0, 0, 2.62, 3.12, .34, 'wood', (.40, .29, .20), n=10, bottom=True, **N)
            for i in range(8):
                with b.push(0, -(2.85 + .02 * (i % 2)), 0, ry=i * 45 + 13):
                    p = 5.9; b.box(-.05, .05, -.05, .05, .15, p, 'wood', (.48, .36, .26), skip='b', dens=.5, **N)
                    for q in np.arange(1.0, p, .62): b.box(-.05, 1.12, -.025, .025, q - .02, q + .02, 'wood', (.56, .44, .32), skip='w', dens=.4, **N)
                    b.box(1.07, 1.12, -.025, .025, .98, p - .28, 'wood', (.56, .44, .32), skip='', dens=.4, **N)
                    if i in (2, 5): continue
                    hi = (p - .3) if i % 3 else p * .66; c = (.92, .87, .75) if i % 2 else (.86, .79, .66); a = [(.06, 1.02), (1.06, 1.02), (1.06, hi * .55), (.80, hi * .64), (1.04, hi - .25), (.62, hi), (.06, hi - .1)]
                    b.panel((0, -.03, 0), (1, 0, 0), (0, 0, 1), [a[:3] + [a[-1]], [a[2], a[3], a[-1]], [a[3], a[4], a[5], a[-1]]], 'fabric', c, **N); b.panel((0, -.028, 0), (-1, 0, 0), (0, 0, 1), [[(-x, y) for x, y in reversed(q)] for q in (a[:3] + [a[-1]], [a[2], a[3], a[-1]], [a[3], a[4], a[5], a[-1]])], 'fabric', tuple(v * .86 for v in c), **N)


# ------------------------------------------------------------------ trulli
def trullo(b, celle=2, tipi=('living', 'bed', 'kitchen')):
    """Casa di pietra con un cono per stanza. Celle quadrate di 5.2 m con mezzo metro di muro in comune; pianta (celle * 4.7 + .5) x 5.2."""
    S, t, h = 5.2, .5, 2.55; W_ = celle * (S - t) + t; edificio(b); porta = [(S / 2 - DW / 2, S / 2 + DW / 2, 0, DH)]; w = .8
    fin = [(k * (S - t) + S / 2 - w / 2, k * (S - t) + S / 2 + w / 2, 1.0, 1.9) for k in range(1, celle)]; retro = [(k * (S - t) + S / 2 - w / 2, k * (S - t) + S / 2 + w / 2, 1.0, 1.9) for k in range(celle - 1)]
    est, ov = [((S - 2 * t - w) / 2, (S - 2 * t + w) / 2, 1.0, 1.9)], [((S - 2 * t - w) / 2, (S - 2 * t + w) / 2, 1.0, 1.9)]
    b.wall((0, t / 2), (W_, t / 2), 0, h, t, porta + fin, 'plaster', 'plaster', WHITE, WHITE, caps='ab'); b.wall((W_, S - t / 2), (0, S - t / 2), 0, h, t, porta + [(W_ - e, W_ - a, z0, z1) for a, e, z0, z1 in retro], 'plaster', 'plaster', WHITE, WHITE, caps='ab')
    b.wall((W_ - t / 2, t), (W_ - t / 2, S - t), 0, h, t, est, 'plaster', 'plaster', WHITE, WHITE); b.wall((t / 2, S - t), (t / 2, t), 0, h, t, ov, 'plaster', 'plaster', WHITE, WHITE)
    for k in range(1, celle): x = k * (S - t) + t / 2; b.wall((x, t), (x, S - t), 0, h, t, [(S / 2 - t - .5, S / 2 - t + .5, 0, 2.1)], 'plaster', 'plaster', WHITE, WHITE, trim=False); varco(b, S / 2, x - .8, x + .8, .04, 'x')
    for s, L, ops, off in (('s', W_, porta + fin, 0), ('n', W_, porta + [(W_ - e, W_ - a, z0, z1) for a, e, z0, z1 in retro], 0), ('e', S, est, t), ('w', S, ov, t)):
        X.lato(b, s, W_, S)
        with b.push(off):
            for o in ops:
                if o[2] > .3: X.telaio(b, *o, (.30, .46, .36))
                else:      # stipiti e architrave di pietra
                    for x0, x1 in ((o[0] - .26, o[0] - .02), (o[1] + .02, o[1] + .26)): b.box(x0, x1, -.07, .02, 0, o[3], 'stone', X.CAL, skip='nb', dens=.7, **N)
                    b.box(o[0] - .32, o[1] + .32, -.09, .02, o[3], o[3] + .30, 'stone', X.CAL, skip='n', dens=.7, **N); b.box(o[0] - .3, o[1] + .3, -.62, 0, -.4, .02, 'stone', (.95, .92, .88), skip='bn')
        for x0, x1 in X.spazi([o for o in ops if o[2] < .3], L, .30, 0): b.box(x0, x1, -.05, .02, 0, .62, 'stone', (.94, .91, .85), skip='nb', dens=.8, **N)
        X.fuori(b)
    b.slab(t, W_ - t, t, S - t, .04, .04, 'stone', 'concrete', (.95, .93, .90)); L_ = (.80, .79, .76); xk = [-.12] + [k * (S - t) + t / 2 for k in range(1, celle)] + [W_ + .12]
    for k, (x0, x1) in enumerate(zip(xk, xk[1:])): cx = k * (S - t) + S / 2; b.slab(x0, x1, -.12, S + .12, h + .10, .10, 'stone', 'stone', L_, L_, hole=(cx - 1.75, cx + 1.75, S / 2 - 1.75, S / 2 + 1.75))
    for p, q in (((-.12, -.12), (W_ + .12, -.12)), ((W_ + .12, -.12), (W_ + .12, S + .12)), ((W_ + .12, S + .12), (-.12, S + .12)), ((-.12, S + .12), (-.12, -.12))): b.quad((*p, h), (*q, h), (*q, h + .10), (*p, h + .10), 'stone', L_)
    A = [2 * math.pi * i / 16 for i in range(17)]; sq = lambda a, s: (math.cos(a) * s / max(abs(math.cos(a)), abs(math.sin(a))), math.sin(a) * s / max(abs(math.cos(a)), abs(math.sin(a))))
    for k in range(celle):
        cx = k * (S - t) + S / 2; alto = 3.3 if k == 0 else U(2.7, 3.1)
        with b.push(cx, S / 2):
            r, z, m = S / 2 - .10, h + .10, 9      # lastre a corsi che rientrano
            for i in range(m):
                q = r * (1 - ((i + 1) / m) ** 1.12) + .20; dz = alto / m; g = U(.94, 1.04); c = (.74 * g, .73 * g, .70 * g); b.cyl(0, 0, z, z + dz, r, 'stone', c, n=16, r1=r * .985 - .012, cap=False)
                P = [(r * .985 - .012, a) for a in A]; b.panel((0, 0, z + dz), (1, 0, 0), (0, 1, 0), [[(p * math.cos(a), p * math.sin(a)), (p * math.cos(e), p * math.sin(e)), (q * .97 * math.cos(e), q * .97 * math.sin(e)), (q * .97 * math.cos(a), q * .97 * math.sin(a))] for (p, a), (_, e) in zip(P, P[1:])], 'stone', tuple(v * .95 for v in c)); r, z = q, z + dz
            b.cyl(0, 0, z - .05, z + .34, .27, 'plaster', WHITE, n=10, r1=.13); b.cyl(0, 0, z + .34, z + .42, .22, 'plaster', WHITE, n=10, bottom=True, **N); b.cyl(0, 0, z + .42, z + .60, .15, 'plaster', WHITE, n=10, r1=.17, cap=False, **N); b.cyl(0, 0, z + .60, z + .74, .17, 'plaster', WHITE, n=10, r1=.04, **N)
            # dentro: il cono si vede da sotto
            ri, s, zi = 1.73, S / 2 - t, h - .004; b.panel((0, 0, zi), (1, 0, 0), (0, -1, 0), [[(ri * math.cos(e), -ri * math.sin(e)), (sq(e, s)[0], -sq(e, s)[1]), (sq(a, s)[0], -sq(a, s)[1]), (ri * math.cos(a), -ri * math.sin(a))] for a, e in zip(A, A[1:])], 'plaster', WHITE)
            for (r0, za), (r1, zb) in (((ri, zi), (1.05, zi + 1.35)), ((1.05, zi + 1.35), (.16, zi + 2.35))):
                for a, e in zip(A, A[1:]): f = lambda t_, r_, z_: (math.cos(t_) * r_, math.sin(t_) * r_, z_); b.quad(f(e, r0, za), f(a, r0, za), f(a, r1, zb), f(e, r1, zb), 'plaster', (.93, .91, .87), solid=False, dens=.8)
        lampada(b, cx, S / 2, .04, 2.72, 110); X.tubo(b, [(cx, S / 2, 2.72), (cx, S / 2, h + 2.3)], .008, tint=DARK, n=3, dens=.2)
        kind = tipi[k % len(tipi)]; R_ = Room(k * (S - t) + t, t, k * (S - t) + S - t, S - t, .04, ([(cx, t)] if k == 0 else []) + ([(cx, S - t)] if k == celle - 1 else []) + ([(k * (S - t) + t, S / 2)] if k else []) + ([(k * (S - t) + S - t, S / 2)] if k < celle - 1 else []))
        furnish(b, rng, R_, kind); free_spot(b, rng, R_, 0); free_spot(b, rng, R_, 1 if k == celle - 1 else 0); C.di_piu(b, R_, kind, against, K.rect_hit); grid_nodes(b, R_, 1.7, None)
    varco(b, S / 2, -.9, t + .7); varco(b, W_ - S / 2, S + .9, S - t - .7); zoccolo(b, W_, S)
    X.lato(b, 's', W_, S); X.lanterna(b, S / 2 + 1.15, 1.95); X.fuori(b)


# ------------------------------------------------------------------ palazzina in costruzione e gru
def cantiere(b, _=None):
    """Scheletro di cemento a due solai con tamponamenti a meta', ponteggio praticabile sul fronte e ferri di ripresa. Pianta 15.6 x 11."""
    W_, D, f, p, s = 15.6, 11.0, 3.1, .36, .24; edificio(b, 'deposito'); xs, ys = (0, 5.08, 10.16, W_ - p), (0, 5.32, D - p); corto = 10.16 + p
    s0, run, sw = 1.5, 4.0, 1.12; sy = D - p - sw - .12; foro = (s0 + .55, s0 + run, sy, sy + sw)
    b.slab(-.3, W_ + .3, -.3, D + .3, .06, .06, 'concrete', 'concrete', CEM, sides=True); zoccolo(b, W_, D, 'concrete', CEM)
    for k in range(3):
        z0, z1 = k * f + (.06 if k == 0 else 0), (k + 1) * f - s
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if k == 2:      # ferri e monconi
                    if x > corto: continue
                    hm = .0 if (i + j) % 3 else .55
                    if hm: b.box(x, x + p, y, y + p, z0, z0 + hm, 'concrete', CEM)
                    for a, c in ((.06, .06), (.30, .06), (.06, .30), (.30, .30)):
                        q = z0 + hm + U(.55, .95); b.box(x + a - .010, x + a + .010, y + c - .010, y + c + .010, z0 + hm, q, 'metal', (.48, .27, .17), skip='b', dens=.4, **N)
                    continue
                if k == 1 and x > corto + 1:
                    for a, c in ((.06, .06), (.30, .06), (.06, .30), (.30, .30)): b.box(x + a - .010, x + a + .010, y + c - .010, y + c + .010, z0, z0 + U(.7, 1.1), 'metal', (.48, .27, .17), skip='b', dens=.4, **N)
                    continue
                b.box(x, x + p, y, y + p, z0, z1, 'concrete', (.92 * U(.95, 1.04),) * 3, skip='tb')
        if k < 2:
            x1 = W_ if k == 0 else corto; b.slab(0, x1, 0, D, (k + 1) * f, s, 'concrete', 'concrete', CEM, (.86, .84, .80), hole=foro, sides=True)
            for y in ys: b.box(p, x1 - p, y + .04, y + p - .04, (k + 1) * f - s - .22, (k + 1) * f - s, 'concrete', (.88, .87, .84), skip='tew', dens=.6, solid=True)
            b.stairs(s0, sy, k * f + (.06 if k == 0 else 0), 0, sw, run, f - (.06 if k == 0 else 0), None, 'concrete', CEM, 'concrete', CEM, closed=False)
            for q in (([(foro[0], sy), (foro[1], sy)]), ([(foro[0], sy + sw), (foro[1], sy + sw)])): b.rail(q, (k + 1) * f, .95, 'planks', (.86, .72, .52))
            if k == 1: b.rail([(foro[0], sy + sw), (foro[0], sy)], 2 * f, .95, 'planks', (.86, .72, .52))
    # tamponamenti di mattoni forati, alcuni a meta'
    MAT = (1.02, .92, .86); muro = lambda a, c, z, h, ops=(): b.wall(a, c, z, z + h, .20, ops, 'brick', 'brick', MAT, MAT, caps='abt' if h < 2.6 else 'ab', trim=False)
    hz = f - s - .22
    muro((xs[1], D - .18), (p, D - .18), .06, hz - .06, [(.7, 1.95, 0, 2.2)]); muro((xs[2], D - .18), (xs[1] + p, D - .18), .06, hz - .06, [(1.5, 3.1, .9, 2.2)]); muro((.18, ys[2]), (.18, ys[1] + p), .06, hz - .06, [(1.6, 3.0, .9, 2.2)]); muro((.18, ys[1]), (.18, p), .06, 1.05)
    muro((W_ - .18, p), (W_ - .18, ys[1]), .06, hz - .06, [(1.5, 2.9, .9, 2.2)]); muro((xs[2] + p, .18), (xs[3], .18), .06, 1.0); muro((xs[1] + .18, p + .0), (xs[1] + .18, ys[1]), .06, hz - .06, [(1.8, 3.0, 0, 2.2)])
    muro((xs[2], D - .18), (xs[1] + p, D - .18), f, 1.05); muro((.18, ys[2]), (.18, ys[1] + p), f, hz, [(1.6, 3.0, .9, 2.2)]); muro((.18, ys[1]), (.18, p), f, 1.6)
    muro((xs[2] + .18, ys[1] + p), (xs[2] + .18, ys[2]), f, 1.7); muro((p, .18), (xs[1], .18), f, hz, [(1.5, 3.2, 0, 2.3)])
    par = lambda P_, z: b.rail(P_, z, 1.0, 'planks', (.88, .74, .54), post=2.2)
    par([(xs[1] + p, .10), (xs[2], .10)], f); par([(corto, .10), (W_ - .1, .10)], f); par([(W_ - .1, .10), (W_ - .1, D - .10)], f); par([(W_ - .1, D - .10), (corto, D - .10)], f); par([(corto - .1, D - .10), (corto - .1, 5.4)], 2 * f); par([(.1, D - .1), (corto - .1, D - .1)], 2 * f); par([(.1, .1), (.1, D - .1)], 2 * f)
    # ponteggio: tubi, impalcati ai due solai, tavola fermapiede
    G = (.76, .60, .16); y0, y1 = -1.25, -.32; A = np.linspace(.2, 10.6, 5); T_ = lambda P_, r=.026: X.tubo(b, P_, r, tint=G, n=5, dens=.3)
    for x in A:
        for y in (y0, y1): T_([(x, y, -.3), (x, y, 2 * f + 1.05)])
        for z in (f - .12, 2 * f - .12): T_([(x, y0, z), (x, y1 + .1, z)])
    for i, (x, e) in enumerate(zip(A, A[1:])):
        T_([(x, y0, .1), (e, y0, f - .1)] if i % 2 == 0 else [(e, y0, .1), (x, y0, f - .1)], .02); T_([(x, y0, f), (e, y0, 2 * f - .1)] if i % 2 else [(e, y0, f), (x, y0, 2 * f - .1)], .02)
    for z in (f, 2 * f):
        for i in range(4): b.box(A[0] - .1, A[-1] + .1, y0 + .02 + i * .235, y0 + .245 + i * .235, z - .07, z - .02, 'planks', tuple(v * U(.86, 1.08) for v in (.98, .80, .58)), skip='', dens=.8, solid=True)
        b.box(A[0] - .1, A[-1] + .1, y1, 0, z - .06, z - .02, 'planks', (.86, .70, .52), skip='b', solid=True)
        for q in (.55, 1.0): T_([(A[0], y0, z + q), (A[-1], y0, z + q)], .02)
        b.box(A[0] - .1, A[-1] + .1, y0 - .03, y0, z - .02, z + .16, 'planks', (.95, .78, .56), skip='', dens=.6, **N)
        for q in ([(A[0], y0), (A[-1], y0)], [(A[-1], y0), (A[-1], 0)], [(A[0], 0), (A[0], y0)]): (ax, ay), (cx, cy) = q; b.quad((ax, ay, z), (cx, cy, z), (cx, cy, z + 1.05), (ax, ay, z + 1.05), 'metal', visible=False, solid=True)
    # telo di protezione su una campata
    for i in (1,):
        P_ = [(A[i], f + .1), (A[i + 1], f + .1), (A[i + 1], 2 * f + .9), (A[i], 2 * f + .7)]; b.panel((0, y0 - .06, 0), (1, 0, 0), (0, 0, 1), [P_], 'fabric', (.30, .50, .40), dens=.8, **N); b.panel((0, y0 - .055, 0), (-1, 0, 0), (0, 0, 1), [[(-x, z) for x, z in reversed(P_)]], 'fabric', (.26, .42, .34), dens=.8, **N)
    X.foglio(b, 'cantiere', 11.0, 1.35, y=-.36, sc=1.25, sp=.02)
    # materiali
    for x, y, z, a in ((12.6, 2.2, .06, 4), (7.6, 8.6, f, -6), (12.4, 8.0, .06, 88)):
        with b.push(x, y, z, rz=a): b.box(-.55, .55, -.45, .45, 0, .12, 'planks', (.90, .72, .50)); b.box(-.5, .5, -.4, .4, .12, 1.12, 'brick', MAT)
    for x, y, z, a in ((8.4, 3.0, .06, 12), (3.6, 3.2, 2 * f, -10)):
        with b.push(x, y, z, rz=a):
            for i in range(4): b.box(0, 3.4 - .2 * i, -.45 + .02 * i, .45 - .02 * i, i * .07, i * .07 + .06, 'planks', tuple(v * U(.85, 1.1) for v in (1.0, .82, .6)), skip='b' if i == 0 else '', dens=.7)
    with b.push(6.3, 2.4, f, rz=15):      # betoniera
        for x in (-.4, .4): X.tubo(b, [(x, -.45, 0), (x, 0, .72), (x, .45, 0)], .03, tint=(.72, .36, .14), n=5, dens=.3)
        with b.push(0, .1, .78, rx=38): b.cyl(0, 0, -.42, .02, .20, 'metal', (.78, .44, .16), n=12, r1=.42, cap=False, bottom=True); b.cyl(0, 0, .02, .50, .42, 'metal', (.78, .44, .16), n=12, r1=.24, cap=False); b.cyl(0, 0, .30, .31, .30, 'concrete', (.6, .6, .58), n=12, **N)
        b.box(-.55, .55, -.5, .5, 0, 1.25, 'metal', visible=False)
    R0 = Room(.6, .7, W_ - .6, sy - .5, .06); R1 = Room(.6, .7, W_ - .6, sy - .5, f); R2 = Room(.6, .7, corto - .6, sy - .5, 2 * f)
    R0.used += [(11.6, 1.2, 13.6, 3.2), (11.6, 7, 13.2, 9), (8.2, 2.2, 12, 4), (5, 0, 5.8, 6)]; R1.used += [(6.6, 7.8, 8.6, 9.4), (5.4, 1.6, 7.2, 3.3), (10, 5.4, 10.8, 11)]; R2.used += [(3.4, 2, 7.2, 4)]
    for k, r in enumerate((R0, R1, R2)):
        piano(b, k)
        for _i in range(2): against(b, rng, r, 1.2, 1.2, K.crates)
        for _i in range(3): free_spot(b, rng, r, k // 1 if k < 2 else 2)
        grid_nodes(b, r, 2.2, 2.55 if k < 2 else None)
    for x in (2.4, 5.4, 8.0, 10.0): b.node(x, -.78, f); b.node(x, -.78, 2 * f)
    for z in (f, 2 * f): b.node(2.9, .2, z, 'door'); b.node(8.0, .2, z, 'door') if z > f else None
    for x, y0, y1 in ((3.0, -2.0, 1.0), (7.8, -2.0, 1.0)): varco(b, x, y0, y1, .06)
    b.node(xs[1] - .7 - DW / 2, D + .9, 0, 'door'); b.node(xs[1] - .7 - DW / 2, D - .2, .06, 'door'); b.node(W_ + .9, 8.0, 0, 'door'); b.node(W_ - .2, 8.0, .06, 'door')


def gru(b, h=25.0, braccio=25.0, tint=(.86, .60, .14), giro=0.0):
    """Gru a torre: base di cemento, traliccio, cabina, braccio e controbraccio coi blocchi. Centro nell'origine, braccio verso +x dopo giro."""
    s, r = .72, .045; B_ = lambda p, q, k=r, c=tint: K.bar(b, p, q, k, c)
    b.box(-1.9, 1.9, -1.9, 1.9, -.8, .35, 'concrete', CEM)
    for x in (-1.35, 1.35):
        for y in (-1.35, 1.35): b.box(x - .42, x + .42, y - .42, y + .42, .35, 1.15, 'concrete', (.84, .83, .80))
    n = 13; dz = (h - .35) / n; P = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for x, y in P: B_((x, y, .35), (x, y, h), .06)
    for i in range(n):
        z = .35 + i * dz
        for (ax, ay), (cx, cy) in zip(P, P[1:] + P[:1]): B_((ax, ay, z + dz), (cx, cy, z + dz), .032); B_((ax, ay, z) if i % 2 else (cx, cy, z), (cx, cy, z + dz) if i % 2 else (ax, ay, z + dz), .028)
    b.box(-s, s, -s, s, .35, h, 'metal', visible=False)
    with b.push(0, 0, h, rz=giro):
        b.cyl(0, 0, 0, .45, 1.0, 'metal', DARK, n=12, bottom=True); c2 = (.92, .91, .88)
        b.box(.95, 2.35, -1.75, -.55, -.9, 1.0, 'paint', c2, skip='', dens=.8, **N); b.box(2.35, 2.36, -1.62, -.68, -.1, .82, 'metal', (.12, .16, .18), skip='w', dens=.6, **N); b.box(1.15, 2.15, -1.76, -1.75, -.1, .82, 'metal', (.12, .16, .18), skip='n', dens=.6, **N)
        top = 5.0; Z = 1.0
        for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): B_((x, y, .45), (0, 0, top), .05)
        m = 13; dx = (braccio - .8) / m; A = [.8 + i * dx for i in range(m + 1)]
        for y in (-.55, .55): B_((.6, y, Z), (braccio, y, Z), .05)
        B_((.6, 0, Z + 1.05), (braccio - .6, 0, Z + 1.05), .05)
        for i, (x, e) in enumerate(zip(A, A[1:])):
            B_((x, -.55, Z), (x, .55, Z), .03)
            for y in (-.55, .55): B_((x, y, Z), ((x + e) / 2, 0, Z + 1.05), .028); B_(((x + e) / 2, 0, Z + 1.05), (e, y, Z), .028)
        for y in (-.5, .5): B_((-.6, y, Z), (-8.6, y, Z), .06)
        for x in (-2.6, -4.6, -6.6, -8.5): B_((x, -.5, Z), (x, .5, Z), .035)
        b.box(-8.7, -.6, -.45, .45, Z + .05, Z + .09, 'corrug', (.70, .70, .68), skip='', dens=.5, **N)
        for i in range(3): b.box(-8.4 + i * .78, -7.72 + i * .78, -.62, .62, Z - 1.7, Z + .5, 'concrete', (.80, .79, .76), skip='', dens=.6, **N)
        for x in (braccio * .45, braccio * .82): X.tubo(b, [(0, 0, top), (x, 0, Z + 1.05)], .022, tint=DARK, n=4, dens=.2)
        X.tubo(b, [(0, 0, top), (-7.6, 0, Z)], .022, tint=DARK, n=4, dens=.2)
        x = braccio * .62; b.box(x - .55, x + .55, -.6, .6, Z - .28, Z - .06, 'metal', DARK, skip='', dens=.5, **N); q = h * .44
        for y in (-.2, .2): X.tubo(b, [(x, y, Z - .28), (x, y * .4, -q)], .014, tint=DARK, n=3, dens=.15)
        b.box(x - .16, x + .16, -.12, .12, -q - .5, -q, 'metal', tint, skip='', dens=.5, **N); X.tubo(b, [(x, 0, -q - .5), (x, 0, -q - .72), (x + .13, 0, -q - .84), (x + .15, 0, -q - .68)], .03, tint=DARK, n=5, dens=.4)
        for y in (-1.1, 1.1):      # carico sospeso: un fascio di tavole
            X.tubo(b, [(x, 0, -q - .82), (x + y, 0, -q - 2.0)], .012, tint=DARK, n=3, dens=.2); b.box(x + y - .04, x + y + .04, -.38, .38, -q - 2.42, -q - 1.98, 'metal', DARK, skip='', dens=.3, **N)
        b.box(x - 1.9, x + 1.9, -.34, .34, -q - 2.38, -q - 2.02, 'planks', (.98, .80, .58), skip='', dens=.8, **N)


# ------------------------------------------------------------------ serra
def vetro(b, a, c, d, e, intero=.5):
    """Lastra fra quattro punti (antiorari da fuori): intera, rotta con il bordo a denti, o caduta."""
    a, c, d, e = (np.array(p, float) for p in (a, c, d, e)); k = rng.random(); f = lambda u, v: a + (c - a) * u + (e - a) * v + (a - c + d - e) * u * v
    if k < intero: b.vetri.append([b.at(f(u, v)) for u, v in ((.02, .02), (.98, .02), (.98, .98), (.02, .98))]); return
    if k > intero + .34:
        for (u, v, su, sv) in ((0, 0, 1, 1), (1, 0, -1, 1), (1, 1, -1, -1), (0, 1, 1, -1)):
            if rng.random() < .55: p, q = U(.12, .4), U(.12, .45); b.vetri.append([b.at(f(u + su * x, v + sv * y)) for x, y in ((.02, .02), (p, .02), (p * U(.3, .6), q * U(.3, .6)), (.02, q))])
        return
    n = 5; T_ = [U(.35, .85) for _ in range(n + 1)]      # la parte alta e' caduta
    for i in range(n): b.vetri.append([b.at(f(u, v)) for u, v in ((.02 + .96 * i / n, .02), (.02 + .96 * (i + 1) / n, .02), (.02 + .96 * (i + 1) / n, T_[i + 1]), (.02 + .96 * i / n, T_[i]))])


def serra(b, W_=15.0, D=6.6):
    """Serra di ferro e vetro su un muretto di mattoni: bancali di piante, vetri in parte rotti. Porte sulle due testate."""
    edificio(b, 'deposito'); t, z0, z1, zc = .22, .78, 2.45, 3.75; FE = (.88, .90, .86); m = round(W_ / 2.5); xs = [W_ * i / m for i in range(m + 1)]; pw = 1.5; pa, pb = D / 2 - pw / 2, D / 2 + pw / 2
    b.wall((0, t / 2), (W_, t / 2), 0, z0, t, (), 'brick', 'brick', caps='abt', trim=False); b.wall((W_, D - t / 2), (0, D - t / 2), 0, z0, t, (), 'brick', 'brick', caps='abt', trim=False)
    for x, s in ((t / 2, 0), (W_ - t / 2, 1)):
        for y0, y1 in ((t, pa), (pb, D - t)): p, q = ((x, y0), (x, y1)) if s else ((x, y1), (x, y0)); b.wall(p, q, 0, z0, t, (), 'brick', 'brick', caps='abt', trim=False)
    b.slab(t, W_ - t, t, D - t, .03, .03, 'dirt', 'dirt', (.92, .88, .84)); b.slab(0, W_, pa + .1, pb - .1, .05, .03, 'stone', 'stone', sides=True, side='stone'); zoccolo(b, W_, D, 'brick', W, 1.2)
    k = dict(dens=.4, solid=False); g = .035
    for x in xs:
        for y in (t / 2, D - t / 2): b.box(x - g if x else 0, x + g if x < W_ else W_, y - g, y + g, z0, z1, 'metal', FE, skip='tb', dens=.4, solid=True)
        for s in (-1, 1): K.bar(b, (min(max(x, g), W_ - g), D / 2 + s * (D / 2 - t / 2), z1), (min(max(x, g), W_ - g), D / 2, zc), g * .9, FE)
        if 0 < x < W_: b.box(x - .02, x + .02, t, D - t, z1 - .02, z1 + .02, 'metal', FE, skip='ns', **k)
    for y, z in ((t / 2, z1), (D - t / 2, z1), (D / 2, zc), (t / 2, z0 + .03), (D - t / 2, z0 + .03), (t / 2, (z0 + z1) / 2 + .2), (D - t / 2, (z0 + z1) / 2 + .2)): b.box(0, W_, y - g, y + g, z - g, z + g, 'metal', FE, skip='', **k)
    for s in (-1, 1): y, z = D / 2 + s * (D / 4 - t / 4), (z1 + zc) / 2; b.box(0, W_, y - .02, y + .02, z - .02, z + .02, 'metal', FE, skip='', **k)
    for x in (t / 2, W_ - t / 2):
        for y in (pa, pb): b.box(x - g, x + g, y - g, y + g, 0, 2.45, 'metal', FE, skip='b', dens=.4, solid=True)
        b.box(x - g, x + g, t, D - t, 2.24, 2.32, 'metal', FE, skip='', **k)
    # vetri: fianchi, falde, testate
    for i, (x, e) in enumerate(zip(xs, xs[1:])):
        for u0, u1 in ((x + g, (x + e) / 2 - .01), ((x + e) / 2 + .01, e - g)):
            zm = (z0 + z1) / 2 + .2
            for za, zb in ((z0 + .06, zm - .03), (zm + .03, z1 - .04)): vetro(b, (u0, t / 2, za), (u1, t / 2, za), (u1, t / 2, zb), (u0, t / 2, zb)); vetro(b, (u1, D - t / 2, za), (u0, D - t / 2, za), (u0, D - t / 2, zb), (u1, D - t / 2, zb))
            for s in (0, 1): ya, yc = (t / 2, D / 2) if s == 0 else (D - t / 2, D / 2); p = [(u0, ya, z1 + .05), (u1, ya, z1 + .05), (u1, yc, zc + .05), (u0, yc, zc + .05)]; vetro(b, *(p if s == 0 else (p[1], p[0], p[3], p[2])), .55)
        b.box((x + e) / 2 - .012, (x + e) / 2 + .012, t / 2 - .012, t / 2 + .012, z0, z1, 'metal', FE, skip='tb', **k); b.box((x + e) / 2 - .012, (x + e) / 2 + .012, D - t / 2 - .012, D - t / 2 + .012, z0, z1, 'metal', FE, skip='tb', **k)
    for x in (t / 2, W_ - t / 2):
        for y0, y1 in ((t + .05, pa - .05), (pb + .05, D - t - .05)): vetro(b, (x, y1, z0 + .05), (x, y0, z0 + .05), (x, y0, 2.2), (x, y1, 2.2))
    # bancali con vasi e piante, sotto si passa solo con lo sguardo
    for y0, y1 in ((t + .12, 1.55), (D - 1.55, D - t - .12)):
        for x0, x1 in ((1.1, W_ / 2 - .9), (W_ / 2 + .9, W_ - 1.1)):
            b.box(x0, x1, y0, y1, .78, .84, 'planks', (.80, .74, .66), skip=''); b.box(x0, x1, y0, y0 + .03, .84, .94, 'planks', (.74, .68, .60), skip='b', dens=.6, **N); b.box(x0, x1, y1 - .03, y1, .84, .94, 'planks', (.74, .68, .60), skip='b', dens=.6, **N); b.box(x0 + .03, x1 - .03, y0 + .03, y1 - .03, .84, .89, 'dirt', (.62, .56, .50), skip='bnsew', **N)
            for x in np.linspace(x0 + .1, x1 - .1, 4): b.box(x - .04, x + .04, y0 + .05, y0 + .13, 0, .78, 'planks', (.72, .64, .55), skip='tb', dens=.4, turn=True); b.box(x - .04, x + .04, y1 - .13, y1 - .05, 0, .78, 'planks', (.72, .64, .55), skip='tb', dens=.4, turn=True)
            for x in np.arange(x0 + .3, x1 - .2, .62):
                if rng.random() < .22: continue
                yy = U(y0 + .3, y1 - .3); b.verde.append((*b.at((x, yy, .86)), U(.20, .34), U(0, 6.28)))
                if rng.random() < .45: xx = x + .3; b.cyl(xx, y0 + .2, .89, 1.08, .085, 'concrete', TERRA, n=8, r1=.12, dens=.5, **N)
    for x in (W_ * .32, W_ * .68): lampada(b, x, D / 2, 0, 2.38, 60)
    for i in range(int(W_ / 1.8)): b.node(1.0 + i * (W_ - 2) / (int(W_ / 1.8) - 1), D / 2, .05)
    for y in (1.2, D - 1.2): b.node(W_ / 2, y, .03)
    for y in (.62, D - .62): b.spot(W_ / 2, y, .03, 0)
    b.spot(3.4, .9, .86, 0); b.spot(W_ - 3.4, D - .9, .86, 1); varco(b, D / 2, -1.0, .8, .05, 'x'); varco(b, D / 2, W_ + 1.0, W_ - .8, .05, 'x')


# ------------------------------------------------------------------ autofficina
def officina(b, _=None):
    """Officina col tetto piano praticabile: due campate con le serrande, ufficio, scala esterna di ferro. Pianta 15 x 9.4."""
    W_, D, h, t = 15.0, 9.4, 4.2, .25; edificio(b, 'deposito'); c, ci = (.93, .86, .70), (.90, .90, .86); xp = 9.7
    S = [(.9, 4.3, 0, 3.3), (5.2, 8.6, 0, 3.3), (10.3, 12.6, .85, 2.35), (13.1, 13.1 + DW, 0, DH)]; N_ = [(1.6, 3.4, .95, 2.2), (6.4, 6.4 + DW, 0, DH), (10.2, 11.6, 2.4, 3.3), (12.4, 13.8, 2.4, 3.3)]; E = [(1.4, 2.7, .95, 2.2), (5.4, 6.7, .95, 2.2)]
    b.wall((0, t / 2), (W_, t / 2), 0, h, t, S, 'plaster', 'plaster', c, ci, caps='ab'); b.wall((W_, D - t / 2), (0, D - t / 2), 0, h, t, N_, 'plaster', 'plaster', c, ci, caps='ab')
    b.wall((W_ - t / 2, t), (W_ - t / 2, D - t), 0, h, t, E, 'plaster', 'plaster', c, ci); b.wall((t / 2, D - t), (t / 2, t), 0, h, t, (), 'plaster', 'plaster', c, ci)
    b.wall((xp, t), (xp, D - t), 0, h - .25, .16, [(2.2, 3.3, .95, 2.1), (4.6, 5.7, 0, 2.1)], 'plaster', 'plaster', ci, WHITE, ttrim=(.40, .42, .44)); b.wall((xp + .08, 5.5), (W_ - t, 5.5), 0, h - .25, .14, [(3.4, 4.4, 0, 2.1)], 'plaster', 'plaster', WHITE, WHITE, ttrim=(.55, .40, .27))
    b.slab(t, xp, t, D - t, .03, .03, 'concrete', 'concrete', (.86, .85, .83)); b.slab(xp, W_ - t, t, D - t, .03, .03, 'tile', 'concrete'); b.slab(-.12, W_ + .12, -.12, D + .12, h, .25, 'tar', 'plaster', sides=True, side='concrete')
    # parapetto con il varco per la scala esterna
    pz, pt = .82, .20
    for a, e, ops in (((-.02, pt / 2), (W_, pt / 2), ()), ((W_ - pt / 2, pt), (W_ - pt / 2, D - pt), ()), ((W_, D - pt / 2), (0, D - pt / 2), ()), ((pt / 2, D - pt), (pt / 2, pt), [(D - pt - 3.45, D - pt - 2.25, 0, pz)])): b.wall(a, e, h, h + pz, pt, ops, 'plaster', 'plaster', c, c, caps='abt', trim=False)
    b.stairs(-1.35, D - .2, 0, 270, 1.1, 5.75, h, None, 'metal', (.55, .56, .58), 'metal', (.34, .42, .46), closed=False); y1 = D - 5.95; b.box(-1.4, -.02, y1 - 1.35, y1 + .02, h - .12, h, 'metal', (.55, .56, .58), skip=''); FE = (.34, .42, .46)
    b.rail([(-1.36, y1), (-1.36, y1 - 1.32), (-.05, y1 - 1.32)], h, 1.0, 'metal', FE)
    for x in (-1.34, -.14):
        for y in (y1 - 1.28, y1 - .06): b.box(x - .05, x + .05, y - .05, y + .05, -.5, h - .12, 'metal', FE, skip='tb', dens=.4)
    X.tubo(b, [(-1.36, D - .3, 1.0), (-1.36, y1, h + .98)], .022, tint=FE, n=5, dens=.3); b.node(-.7, y1 - .7, h, 'door'); b.node(.8, y1 - .65, h, 'door')
    # serrande: una su, una a mezza altezza
    for x0, x1, q in ((.9, 4.3, 3.0), (5.2, 8.6, 2.45)):
        b.box(x0 - .12, x1 + .12, .26, .72, 3.28, 3.74, 'corrug', (.80, .82, .82), skip='', dens=.7, **N); b.box(x0 + .02, x1 - .02, .10, .16, q, 3.3, 'corrug', (.40, .54, .60), skip='t'); b.box(x0 + .02, x1 - .02, .07, .19, q - .09, q, 'metal', DARK, skip='', dens=.5, **N)
        for x in (x0, x1 - .07): b.box(x, x + .07, .06, .20, 0, 3.3, 'metal', (.55, .56, .57), skip='tb', dens=.4, **N)
    for x in (4.42, .02, 8.72): b.box(x, x + .36, -.05, .02, 0, 1.1, 'paint', YEL, skip='nb', dens=.7, **N)
    X.lato(b, 's', W_, D); X.telaio(b, *S[2], (.34, .42, .46)); X.foglio(b, 'officina', 2.2, 3.52, y=-.02, sc=1.30, sp=.05); X.faro(b, 2.6, 4.05); X.faro(b, 6.9, 4.05); X.portoncino(b, S[3][0]); X.foglio(b, 'divieto', 9.0, 1.4, sp=.012, sc=.7); X.quadro(b, 9.72, .9, 3.6); X.crepa(b, 12.0, 3.9, .9, -80); X.macchia(b, 11.4, .5, .42, c); X.fuori(b)
    X.lato(b, 'n', W_, D)
    for o in (N_[0], N_[2], N_[3]): X.telaio(b, *o, (.34, .42, .46))
    X.portoncino(b, N_[1][0]); X.clima(b, 4.4, 2.5); X.clima(b, 8.6, 2.5); X.macchia(b, 13.9, .55, .5, c); X.fuori(b); X.lato(b, 'e', W_, D)
    with b.push(t):
        for o in E: X.telaio(b, *o, (.34, .42, .46)); X.cappello(b, *o[:2], o[3])
    X.pluviale(b, D - .4, -.10, h, 0.0, tint=X.ZINCO); X.foglio(b, 'concerto', 3.6, 1.0, storto=2); X.fuori(b); X.fascia(b, W_, D, 0, .38, .03, 'concrete', (.80, .79, .76))
    # campata 1: ponte con l'auto a terra; campata 2: banco, scaffali, gomme
    with b.push(3.45, 2.6, .03, rz=90): K.car(b, (.30, .42, .52), 'pickup')
    for x in (.62, 4.55):
        b.box(x - .14, x + .14, 4.5, 4.86, .03, 3.4, 'metal', (.20, .36, .56), dens=.6); b.box(x - .32, x + .32, 4.36, 5.0, .03, .10, 'metal', (.20, .36, .56), dens=.5)
    b.box(.62, 4.55, 4.60, 4.76, 3.4, 3.56, 'metal', (.20, .36, .56), skip='', dens=.5)
    for x, y, k in ((9.0, 8.55, 4), (8.3, 8.6, 3), (9.05, 7.8, 5)):      # gomme impilate
        for i in range(k): a = U(-.03, .03); b.cyl(x + a, y - a, .03 + i * .21, .03 + i * .21 + .20, .33, 'metal', (.13, .13, .14), n=12, dens=.6, solid=False)
        b.cyl(x, y, 0, .03 + k * .21, .31, 'metal', n=8, visible=False)
    R1 = Room(t, t, xp - .08, D - t, .03, [(2.6, t), (6.9, t), (xp, t + 5.15), (W_ - 6.4 - DW / 2, D - t)]); R1.used += [(.3, 2.2, 4.9, 7.4), (7.9, 7.4, xp, D), (5.2, 0, 8.6, 1.4)]; b.finestre = []
    against(b, rng, R1, 2.4, .7, lambda b_, w, d, r: (b_.box(0, w, 0, d, .80, .88, 'planks', (.72, .56, .40), skip=''), b_.box(.06, .5, .05, d - .05, 0, .80, 'metal', (.62, .18, .14)), b_.box(w - .5, w - .06, .05, d - .05, 0, .80, 'metal', (.62, .18, .14)), b_.box(.7, 1.05, .15, .5, .88, 1.1, 'metal', (.30, .32, .34)), b_.box(0, w, -.01, .02, 1.05, 1.9, 'planks', (.66, .52, .38), solid=False)))
    against(b, rng, R1, 2.4, .7, K.rack); against(b, rng, R1, 1.2, 1.2, K.crates)
    for _i in range(3): free_spot(b, rng, R1, 0)
    grid_nodes(b, R1, 2.1, 3.7); R2 = Room(xp + .08, t, W_ - t, 5.43, .03, [(13.1 + DW / 2, t), (xp, t + 5.15), (xp + .08 + 3.9, 5.43)]); R3 = Room(xp + .08, 5.57, W_ - t, D - t, .03, [(xp + .08 + 3.9, 5.57)])
    for R_, k in ((R2, 'office'), (R3, 'store')): furnish(b, rng, R_, k); free_spot(b, rng, R_, 1); C.di_piu(b, R_, k, against, K.rect_hit); grid_nodes(b, R_, 1.8, 3.0)
    b.node(xp, t + 5.15, .03, 'door'); b.node(xp + .08 + 3.9, 5.5, .03, 'door'); varco(b, 2.6, -1.2, 1.3); varco(b, 6.9, -1.2, 1.3); varco(b, 13.1 + DW / 2, -.9, .9); varco(b, W_ - 6.4 - DW / 2, D + .9, D - .9)
    grid_nodes(b, Room(.6, .6, W_ - .6, D - .6, h), 2.6, None); b.spot(11.0, 6.6, h, 1); b.spot(5.5, 2.2, h, 1)
    for x, y in ((8.2, 6.2), (11.8, 3.2)): b.box(x, x + 1.3, y, y + .9, h, h + .95, 'metal', (.84, .85, .85))
    zoccolo(b, W_, D, 'concrete', CEM)


# ------------------------------------------------------------------ tettoia, segheria
def tettoia(b, W_=12.0, D=6.0, h=3.1, tint=(.62, .60, .58), campate=3, legno=True):
    """Tettoia aperta su pali, tetto di lamiera a due falde e saette."""
    lay, c = ('planks', (.78, .64, .48)) if legno else ('metal', (.45, .30, .20)); r = .10; rise = D * .16
    for i in range(campate + 1):
        x = .15 + (W_ - .3) * i / campate
        for y, s in ((.15, 1), (D - .15, -1)):
            b.box(x - r, x + r, y - r, y + r, -.6, h, lay, c, skip='tb', dens=.6, turn=legno); b.box(x - .2, x + .2, y - .2, y + .2, -.6, .18, 'concrete', CEM, skip='b', dens=.6); K.bar(b, (x, y, h - .75), (x, y + s * .72, h - .12), .05, c, lay=lay)
            if i < campate: K.bar(b, (x, y, h - .75), (x + .72, y, h - .12), .05, c, lay=lay)
            if i > 0: K.bar(b, (x, y, h - .75), (x - .72, y, h - .12), .05, c, lay=lay)
        b.box(x - .08, x + .08, 0, D, h - .16, h + .02, lay, c, skip='', dens=.5, **N); b.box(x - .06, x + .06, D / 2 - .06, D / 2 + .06, h, h + rise, lay, c, skip='tb', dens=.4, **N)
    for y in (.15, D - .15): b.box(0, W_, y - .07, y + .07, h - .02, h + .14, lay, c, skip='', dens=.5, **N)
    k = rise / (D / 2); e = .5; th = .06; zl, zt = h + .14 - e * k, h + .14 + rise
    for s in (0, 1):
        ya, ym = (-e, D / 2) if s == 0 else (D + e, D / 2); p = [(-.4, ya, zl), (W_ + .4, ya, zl), (W_ + .4, ym, zt), (-.4, ym, zt)]; p = p if s == 0 else [p[1], p[0], p[3], p[2]]; su = [(x, y, z + th) for x, y, z in p]; b.quad(*su, 'corrug', tint); b.quad(p[1], p[0], p[3], p[2], 'corrug', tuple(v * .8 for v in tint)); b.quad(p[0], p[1], su[1], su[0], 'metal', tuple(v * .7 for v in tint), dens=.4, **N)
        for x, g in ((-.4, 0), (W_ + .4, 1)): q = [(x, ya, zl), (x, ym, zt), (x, ym, zt + th), (x, ya, zl + th)]; f = (s == 0) == (g == 1); b.quad(*(q if f else (q[1], q[0], q[3], q[2])), 'metal', tuple(v * .7 for v in tint), dens=.4, **N)
    X.lato(b, 's', W_, D); X.gronda(b, -.4, W_ + .4, -e - .004, zl + th - .01, X.ZINCO); X.fuori(b)
    for i in range(max(2, int(W_ / 3))): b.node((i + .5) * W_ / max(2, int(W_ / 3)), D / 2, 0)


def tronchi(b, L=5.2, righe=4, base=6):
    """Tronchi scortecciati, impilati fra due paletti: legno chiaro in testa, corteccia scura sui fianchi. Lungo x, centrati in y."""
    r = .235; larg = base * 2 * r
    for j in range(righe):
        for i in range(base - j):
            y = -larg / 2 + r + i * 2 * r + j * r; z = r - .05 + j * r * 1.74; R_ = r * U(.90, 1.02); o = U(-.18, .18); g = U(.85, 1.1); c = (.46 * g, .36 * g, .27 * g); fuori = i in (0, base - j - 1) or j == righe - 1
            if fuori: b.cyl(o, y, z, z + L, R_, 'planks', c, n=9, axis='x', cap=False, dens=.8, solid=False, turn=True)
            for x, s in ((o, -1), (o + L, 1)): b.panel((x, y, z), (0, s, 0), (0, 0, 1), [[(math.cos(t) * R_, math.sin(t) * R_) for t in (np.arange(9) + U(0, 1)) / 9 * 2 * math.pi]], 'plaster', (.88 * g, .66 * g, .42 * g), dens=.8, off=(U(0, 1), U(0, 1)), **N)
    H_ = righe * r * 1.74 + .1; P = [(-larg / 2, -.4), (larg / 2, -.4), (larg / 2, r * 1.2), (larg / 2 - righe * r + r * .4, H_), (-larg / 2 + righe * r - r * .4, H_), (-larg / 2, r * 1.2)]; b.extrude(P, 0, L, 'planks', visible=False)
    for x in (.7, L - .7):
        for s in (-1, 1): b.box(x - .07, x + .07, *sorted((s * (larg / 2 + .02), s * (larg / 2 + .16))), -.5, 1.5, 'planks', (.80, .66, .48), dens=.5, turn=True)


def segheria(b, _=None):
    """Capannone aperto con la sega a nastro, il binario del carrello, tavole a stagionare. Pianta 16 x 8; i tronchi li mette la mappa."""
    W_, D = 16.0, 8.0; tettoia(b, W_, D, 3.7, (.58, .42, .34), 4); L = (.98, .80, .58)
    b.slab(0, W_, 0, D, .05, .4, 'concrete', 'concrete', CEM, sides=True)
    for y in (2.55, 3.35): b.box(1.2, 14.8, y - .04, y + .04, .05, .17, 'metal', (.46, .34, .26), skip='b', dens=.4, **N)
    for x in np.arange(1.5, 14.8, 1.1): b.box(x - .09, x + .09, 2.3, 3.6, .05, .09, 'planks', (.62, .52, .42), skip='b', dens=.4, **N)
    with b.push(4.2, 2.95, .17):      # carrello col tronco da segare
        b.box(-1.9, 1.9, -.45, .45, .16, .30, 'planks', (.60, .46, .32), skip=''); b.box(-1.9, 1.9, -.45, .45, 0, .8, 'planks', visible=False)
        for x in (-1.4, 1.4):
            for y in (-.40, .40): b.cyl(x, y - .03, .13, .19, .13, 'metal', DARK, n=10, axis='y', bottom=True, dens=.4, **N)
        b.cyl(-1.8, 0, .56, 4.16, .27, 'planks', (.46, .36, .27), n=10, axis='x', cap=False, turn=True, **N)
        for x, s in ((-1.8, -1), (1.8, 1)): b.panel((x, 0, .56), (0, s, 0), (0, 0, 1), [[(math.cos(t) * .27, math.sin(t) * .27) for t in np.arange(10) / 10 * 2 * math.pi]], 'plaster', (.88, .66, .42), **N)
    with b.push(7.4, 3.95, .05):      # sega a nastro: due volani dentro il carter
        c = (.26, .40, .32); b.box(-.30, .30, 0, .9, 0, 2.75, 'metal', c, dens=.8)
        for z in (.62, 2.15): b.cyl(-.36, .2, z, z + .72, .56, 'metal', (.34, .50, .40), n=16, axis='x', bottom=True, dens=.7, **N); b.cyl(-.40, .2, z, z + .80, .14, 'metal', DARK, n=10, axis='x', bottom=True, dens=.5, **N)
        b.box(-.012, .012, -.62, -.58, .5, 2.3, 'metal', (.80, .81, .82), skip='', dens=.5, **N); b.box(.30, .75, .1, .8, .2, .9, 'metal', (.60, .30, .16), dens=.6)
        X.foglio(b, 'pericolo', -.30, 1.15, y=-.02, sc=.5, sp=.01)
    for x, y, n, w in ((10.2, 6.2, 9, 3.6), (1.0, 6.2, 7, 3.8), (11.0, 1.0, 6, 3.4)):      # tavole distanziate
        b.box(x - .02, x + w + .02, y - .5, y + .5, 0, n * .115 + .02, 'planks', visible=False)
        for i in range(n):
            z = .05 + i * .115
            for q in (.3, w / 2, w - .3): b.box(x + q - .04, x + q + .04, y - .5, y + .5, z, z + .05, 'planks', (.70, .56, .40), skip='tb', dens=.4, **N)
            g = U(.86, 1.08); b.box(x + U(-.05, .05), x + w + U(-.05, .05), y - .48, y + .48, z + .05, z + .112, 'planks', tuple(v * g for v in L), skip='' if i == n - 1 else 't', dens=.6, **N)
    with b.push(9.0, 5.2, .05): b.cyl(0, 0, 0, .8, 1.15, 'hay', (1.10, .92, .66), n=12, r1=.12)      # segatura
    for x, y in ((6.0, 5.6), (13.6, 4.2), (8.8, 1.4), (2.6, 4.9)): b.spot(x, y, .05, 1 if x > 13 else 0)
    for x, y in ((2.0, 1.2), (6.0, 1.2), (9.4, 3.4), (13.0, 3.6), (15.0, 5.0), (5.8, 5.2), (8.4, 7.2), (15.2, 1.2), (.6, 4.4)): b.node(x, y, .05)
    for x in (4.0, 12.0): lampada(b, x, 4.0, 0, 3.4, 130)


# ------------------------------------------------------------------ chiesetta di campagna
def chiesetta(b, _=None):
    """Cappella a una navata con il campanile a vela, sagrato e panche. Pianta 6.8 x 10.4, facciata su y = 0."""
    W_, D, h, t = 6.8, 10.4, 4.7, .40; edificio(b); c, ci = (.98, .93, .82), (.95, .91, .83); rise = W_ * .32
    b.wall((0, t / 2), (W_, t / 2), 0, h, t, [(W_ / 2 - .8, W_ / 2 + .8, 0, 2.7)], 'plaster', 'plaster', c, ci, caps='ab'); b.wall((W_, D - t / 2), (0, D - t / 2), 0, h, t, (), 'plaster', 'plaster', c, ci, caps='ab')
    fin = [(1.6, 2.4, 1.9, 3.5), (5.2, 6.0, 1.9, 3.5)]; b.wall((W_ - t / 2, t), (W_ - t / 2, D - t), 0, h, t, fin + [(7.7, 7.7 + 1.1, 0, 2.1)], 'plaster', 'plaster', c, ci); b.wall((t / 2, D - t), (t / 2, t), 0, h, t, fin, 'plaster', 'plaster', c, ci)
    b.slab(t, W_ - t, t, D - t, .03, .03, 'tile', 'tile', (.98, .94, .88))
    with b.push(W_, 0, 0, rz=90): K.gable(b, D, W_, h, rise, wl='plaster', wt=c, tint=(.98, .93, .88), over=.32, muro=t, dentro=('plaster', ci))
    # facciata: lesene, cornice, portale, oculo, vela con la campana
    k = dict(dens=.7, solid=False)
    for x in (-.04, W_ - .46): b.box(x, x + .5, -.12, .02, 0, h - .1, 'concrete', X.CAL, skip='nb', **k); b.box(x - .06, x + .56, -.18, .02, h - .1, h + .1, 'concrete', X.CAL, skip='n', **k)
    m = W_ / 2
    for x in (m - 1.16, m + .86): b.box(x, x + .30, -.16, .02, 0, 2.85, 'concrete', X.CAL, skip='nb', **k)
    b.box(m - 1.3, m + 1.3, -.26, .02, 2.85, 3.05, 'concrete', X.CAL, skip='n', **k); b.extrude([(.02, 3.05), (.02, 3.12), (-.24, 3.12), (-.24, 3.05)], m - 1.3, m + 1.3, 'concrete', X.CAL, **k)
    for s in (-1, 1): p = [(m + s * 1.3, -.22, 3.12), (m, -.22, 3.72), (m, -.22, 3.52), (m + s * 1.02, -.22, 3.12)]; b.quad(*(p if s > 0 else p[::-1]), 'concrete', X.CAL, **k); q = [(m + s * 1.3, -.22, 3.12), (m + s * 1.3, .02, 3.12), (m, .02, 3.72), (m, -.22, 3.72)]; b.quad(*(q if s > 0 else q[::-1]), 'concrete', X.CAL, **k); q = [(m + s * 1.02, -.22, 3.12), (m, -.22, 3.52), (m, .02, 3.52), (m + s * 1.02, .02, 3.12)]; b.quad(*(q if s > 0 else q[::-1]), 'concrete', X.CAL, **k)
    z = h + .55; n = 14
    for i in range(n):
        a, d = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; q = [(m + math.cos(t_) * v, z + math.sin(t_) * v) for t_, v in ((a, .46), (a, .62), (d, .62), (d, .46))]; b.panel((0, -.10, 0), (1, 0, 0), (0, 0, 1), [q], 'concrete', X.CAL, **k)
        b.quad((q[1][0], .02, q[1][1]), (q[2][0], .02, q[2][1]), (q[2][0], -.10, q[2][1]), (q[1][0], -.10, q[1][1]), 'concrete', X.CAL, **k); b.quad((q[0][0], -.10, q[0][1]), (q[3][0], -.10, q[3][1]), (q[3][0], .02, q[3][1]), (q[0][0], .02, q[0][1]), 'concrete', X.CAL, **k)
    b.panel((m, -.012, z), (1, 0, 0), (0, 0, 1), [[(math.cos(t_) * .47, math.sin(t_) * .47) for t_ in np.arange(14) / 14 * 2 * math.pi]], 'paint', (.10, .13, .20), dens=.8, **N)
    zv = h + rise - .15;
    for x in (m - 1.0, m + .55): b.box(x, x + .45, .015, .5, zv - .6, zv + 1.75, 'plaster', c, skip='b')      # un filo dietro la facciata: sullo stesso piano le due facce si annerivano
    b.box(m - 1.08, m + 1.08, -.05, .55, zv + 1.75, zv + 1.90, 'concrete', X.CAL, skip='')
    for y, s in ((0, -1), (.5, 1)): p = [(m - 1.0, y, zv + 1.9), (m + 1.0, y, zv + 1.9), (m, y, zv + 2.55)]; b.tri(*(p if s < 0 else (p[1], p[0], p[2])), 'plaster', c)
    for s in (-1, 1): p = [(m + s * 1.12, -.06, zv + 1.86), (m + s * 1.12, .56, zv + 1.86), (m, .56, zv + 2.62), (m, -.06, zv + 2.62)]; b.quad(*(p if s > 0 else p[::-1]), 'rooftile', (.98, .93, .88))
    b.cyl(m, .25, zv + .75, zv + 1.35, .34, 'metal', (.62, .48, .22), n=12, r1=.17, bottom=True, **N); b.cyl(m, .25, zv + 1.35, zv + 1.45, .17, 'metal', (.62, .48, .22), n=10, r1=.06, **N); b.box(m - .6, m + .6, .19, .31, zv + 1.45, zv + 1.57, 'wood', (.35, .23, .14), skip='', dens=.5, **N)
    b.box(m - .035, m + .035, .22, .28, zv + 2.55, zv + 3.35, 'metal', DARK, skip='b', dens=.5, **N); b.box(m - .24, m + .24, .22, .28, zv + 3.02, zv + 3.09, 'metal', DARK, skip='', dens=.5, **N)
    for s in 'ew':
        X.lato(b, s, W_, D)
        for x in (.1, 3.55, D - .55): b.box(x, x + .42, -.10, .02, 0, h - .4, 'plaster', c, skip='nb', **k)
        with b.push(t):
            for o in fin: X.telaio(b, *o, (.30, .24, .18)); X.cappello(b, o[0], o[1], o[3])
        X.gronda(b, -.2, D + .3, -.325, h - .32 * .64 + .145, X.RAME); X.fuori(b)
    X.lato(b, 's', W_, D); X.lanterna(b, m + 1.75, 2.35); X.foglio(b, 'sagra', .75, 1.0, sc=.8, storto=-1.5); X.fuori(b)
    # interno: presbiterio, altare, panche, catene del tetto
    b.box(t, W_ - t, D - 2.9, D - t, .03, .21, 'stone', X.CAL); b.box(m - 1.0, m + 1.0, D - 1.75, D - .95, .21, 1.20, 'stone', WHITE); b.box(m - 1.1, m + 1.1, D - 1.85, D - .85, 1.20, 1.28, 'stone', X.CAL, skip='')
    b.box(m - .05, m + .05, D - t - .07, D - t - .01, 1.9, 3.5, 'wood', (.35, .23, .14), skip='', **N); b.box(m - .45, m + .45, D - t - .07, D - t - .01, 2.9, 3.0, 'wood', (.35, .23, .14), skip='', **N)
    for i in range(4):
        y = 1.7 + i * 1.35
        for x0, x1 in ((.65, m - .75), (m + .75, W_ - .65)):
            b.box(x0, x1, y, y + .40, .42, .47, 'planks', (.62, .45, .32), skip=''); b.box(x0, x1, y, y + .06, .47, .98, 'planks', (.62, .45, .32))
            for x in (x0, x1 - .06): b.box(x, x + .06, y, y + .40, 0, .42, 'wood', (.45, .30, .20), skip='bt')
    for y in (2.6, 5.2, 7.8): b.box(t, W_ - t, y - .10, y + .10, h - .12, h + .10, 'planks', (.44, .32, .22), skip='ew', dens=.6, **N)
    for y in (3.9, 8.4): lampada(b, m, y, 0, 4.0, 130)
    for y in (1.0, 2.4, 3.9, 5.4, 6.8): b.node(m, y, .03)
    for y in (8.0, 9.4): b.node(1.1, y, .21); b.node(W_ - 1.1, y, .21)
    b.node(m, 8.0, .21); varco(b, m, -1.0, .9); varco(b, t + 8.25, W_ + 1.0, W_ - 1.0, .03, 'x')
    b.spot(m, D - 1.35, 1.29, 2); b.spot(1.0, D - .9, .21, 1); b.spot(W_ - 1.0, 1.0, .03, 0); b.spot(.95, 7.0, .03, 0)
    b.box(m - 1.7, m + 1.7, -1.5, 0, -.6, .02, 'stone', X.CAL, skip='bn'); zoccolo(b, W_, D)


# ------------------------------------------------------------------ torre costiera
def torre(b, _=None):
    """Torre d'avvistamento di pietra: base a scarpa, due piani, terrazza merlata con le caditoie. Pianta 8.4 x 8.4."""
    S, t, f = 8.4, .70, 3.1; edificio(b, 'deposito'); c = (.96, .92, .84); i0, i1 = t, S - t
    porta = [(S / 2 - DW / 2, S / 2 + DW / 2, 0, DH)]; fe = lambda w, h0, h1, o=0: [(S / 2 - w / 2 - o, S / 2 + w / 2 - o, h0, h1)]
    for k in range(2):
        ops = [porta, fe(.5, 1.1, 1.9, t), porta, fe(.5, 1.1, 1.9, t)] if k == 0 else [fe(.95, .95, 2.15), fe(.95, .95, 2.15, t), fe(.95, .95, 2.15)[:0], fe(.95, .95, 2.15, t)]
        for (a, e), o in zip((((0, t / 2), (S, t / 2)), ((S - t / 2, t), (S - t / 2, S - t)), ((S, S - t / 2), (0, S - t / 2)), ((t / 2, S - t), (t / 2, t))), ops): b.wall(a, e, k * f, (k + 1) * f, t, o, 'stone', 'stone', c, (.94, .91, .86), caps='ab', trim=False)
    # scarpa e cordolo
    for r in range(4):
        with b.push(S / 2, S / 2, 0, rz=r * 90):
            q = S / 2; e = .55; z = 1.9; v = DW / 2 + .28 if r in (0, 2) else 0
            for x0, x1, X0, X1 in ([(-q, -v, -q - e, -v), (v, q, v, q + e)] if v else [(-q, q, -q - e, q + e)]): b.quad((X0, -q - e, -.0), (X1, -q - e, 0), (x1, -q, z), (x0, -q, z), 'stone', (.92, .88, .80)); b.quad((X0, -q - e, -1.6), (X1, -q - e, -1.6), (X1, -q - e, 0), (X0, -q - e, 0), 'stone', (.90, .86, .78))
            if v:
                for s in (-1, 1): p = [(s * v, -q - e, 0), (s * v, -q, 0), (s * v, -q, z)]; b.tri(*(p if s < 0 else (p[1], p[0], p[2])), 'stone', (.92, .88, .80)); b.box(s * v - .14 if s < 0 else v - .14, s * v + .14 if s < 0 else v + .14, -q - .10, -q + .02, 0, 2.3, 'concrete', X.CAL, skip='nb', dens=.6, **N)
                b.box(-v - .2, v + .2, -q - .14, -q + .02, 2.3, 2.62, 'concrete', X.CAL, skip='n', dens=.6, **N); b.box(-v, v, -q - e - .3, -q, -.6, .02, 'stone', X.CAL, skip='bn')
            b.box(-q - .10, q - .02, -q - .10, -q + .02, f - .10, f + .10, 'concrete', X.CAL, skip='ne', dens=.6, **N)
            # beccatelli sotto la terrazza
    zt = 2 * f; o = .34
    b.slab(i0, i1, i0, i1, .03, .03, 'stone', 'stone'); sw, s0, run = 1.10, i0 + .55, 4.05; sy = i1 - sw; foro = (s0 + .55, s0 + run, sy, i1)
    b.slab(i0, i1, i0, i1, f, .24, 'planks', 'planks', (.9, .84, .78), hole=foro); b.slab(-o, S + o, -o, S + o, zt, .28, 'stone', 'plaster', X.CAL, hole=foro, sides=True, side='stone')
    for r in range(4):      # mensole, parapetto e merli
        with b.push(S / 2, S / 2, zt, rz=r * 90):
            q = S / 2
            for x in np.linspace(-q + .3, q - .3, 7): b.box(x - .12, x + .12, -q - o + .02, -q + .02, -.62, -.28, 'stone', X.CAL, skip='nt', dens=.6, **N); b.box(x - .12, x + .12, -q - o * .5, -q + .02, -.92, -.62, 'stone', X.CAL, skip='nt', dens=.6, **N)
            e = q + o; b.box(-e, e - .45, -e, -e + .45, 0, .72, 'stone', c)
            for i in range(5): x = -e + i * 1.78; b.box(x, x + 1.0, -e, -e + .45, .72, 1.42, 'stone', c, top='concrete', ttint=X.CAL)
    for k in range(2): b.stairs(s0, sy, k * f + (.03 if k == 0 else 0), 0, sw, run, f - (.03 if k == 0 else 0), None, 'stone', X.CAL, 'stone', X.CAL, closed=k == 0)
    b.rail([(foro[0], sy), (foro[1], sy)], f, .95, 'wood', (.40, .27, .17)); b.rail([(foro[0], sy), (foro[1], sy)], zt, .95, 'metal', DARK); b.rail([(foro[0], i1), (foro[0], sy)], zt, .95, 'metal', DARK); b.rail([(foro[1], i1), (foro[0], i1)], zt, .95, 'metal', DARK)
    X.travi(b, i0, i1, i0, sy - .1, f - .24, (), (.40, .28, .19))
    for k in range(2):
        piano(b, k); R_ = Room(i0, i0, i1, sy - .1, .03 if k == 0 else f, [(S / 2, i0)] if k == 0 else []); R_.used += [(i0, sy - .9, i0 + 1.4, sy), (S / 2 - .7, sy - 1.2, S / 2 + .7, sy)] if k == 0 else [(i0, sy - .9, i1, sy)]
        for _i in range(2): against(b, rng, R_, 1.2, 1.2, K.crates)
        against(b, rng, R_, 1.6, .75, K.desk) if k else against(b, rng, R_, 1.4, .5, K.shelf)
        for _i in range(2): free_spot(b, rng, R_, k)
        grid_nodes(b, R_, 1.8, 2.5)
    grid_nodes(b, Room(.5, .5, S - .5, sy - .5, zt), 2.2, None); b.spot(S * .3, S * .3, zt, 2); b.spot(S * .75, S * .45, zt, 1)
    b.cyl(S - .4, .4, zt, zt + 4.2, .045, 'metal', DARK, n=6, **N)      # bandiera stinta
    P_ = [(0, 0), (1.5, -.12), (1.42, .42), (1.5, .86), (0, .95)]; b.panel((S - .4, .4, zt + 3.15), (1, 0, 0), (0, 0, 1), [P_], 'fabric', (.66, .24, .18), **N); b.panel((S - .4, .404, zt + 3.15), (-1, 0, 0), (0, 0, 1), [[(-x, z) for x, z in reversed(P_)]], 'fabric', (.60, .22, .16), **N)
    varco(b, S / 2, -1.5, i0 + .8); varco(b, S / 2, S + 1.5, i1 + .1)


# ------------------------------------------------------------------ casamatta
def casamatta(b, _=None):
    """Postazione di cemento a otto lati con tre feritoie e muro paraschegge davanti all'ingresso. Pianta 7.2 x 7.2."""
    n, R, t, h = 8, 3.6, .55, 2.45; edificio(b, 'deposito'); L = 2 * R * math.sin(math.pi / n); m = L / 2; c = (.82, .82, .76)
    with b.push(R, R):
        fer = [(m - .75, m + .75, 1.18, 1.72)]; ops = {0: fer, 1: fer, 7: fer, 2: [(m - .5, m + .5, 1.18, 1.72)], 6: [(m - .5, m + .5, 1.18, 1.72)], 4: [(m - .6, m + .6, 0, 2.1)]}
        P = anello(b, n, R, t, 0, h, ops, 'concrete', c, 'concrete', (.80, .79, .75), trim=False)
        for i in (0, 1, 7, 2, 6):      # strombatura a gradini attorno alla feritoia
            lato_di(b, P, i); a, e = ops[i][0][:2]
            b.box(a - .16, e + .16, -.10, .02, 1.72, 1.86, 'concrete', (.86, .85, .80), skip='n', dens=.6, **N); b.box(a - .16, e + .16, -.10, .02, 1.04, 1.18, 'concrete', (.86, .85, .80), skip='n', dens=.6, **N); b.pop()
        for i in range(n): lato_di(b, P, i); b.quad((0, 0, -1.3), (L, 0, -1.3), (L, 0, 0), (0, 0, 0), 'concrete', c); b.pop()
        tondo(b, R - t + .1, .03, .03, 'concrete', 'concrete', CEM, n=n); tondo(b, R + .32, h + .55, .55, 'concrete', 'concrete', (.80, .80, .74), (.78, .77, .73), n=n)
        q = [((R + .32) * math.cos(a), (R + .32) * math.sin(a)) for a in (math.radians(-112.5 + 45 * i) for i in range(9))]
        for a, e in zip(q, q[1:]): b.quad((*a, h), (*e, h), (*e, h + .55), (*a, h + .55), 'concrete', c)
        b.cyl(.9, .6, h + .55, h + .95, .16, 'metal', (.40, .36, .30), n=8, cap=False); b.cyl(.9, .6, h + .95, h + 1.05, .24, 'metal', (.40, .36, .30), n=8, r1=.05, bottom=True)
        y = R * math.cos(math.pi / n); b.box(-1.5, 1.5, y + 1.35, y + 1.75, -1.0, 2.0, 'concrete', c); b.box(-1.5, -1.1, y - .1, y + 1.35, -1.0, 2.0, 'concrete', c, skip='n')
        with b.push(1.5, y + 1.75, 0, rz=180): X.foglio(b, 'militare', 1.1, 1.05, y=-.012, sc=1.0)
        for x, y_, a in ((-1.7, -.6, 70), (1.75, .2, 100)):
            with b.push(x, y_, .03, rz=a): b.box(-.45, .45, -.25, .25, 0, .42, 'crate', (.72, .80, .58)); b.box(-.40, .40, -.22, .22, .42, .70, 'crate', (.66, .74, .54)) if x < 0 else None
        lampada(b, 0, 0, 0, 2.38, 55); b.spot(-.2, -1.5, .03, 1); b.spot(1.2, 1.4, .03, 1)
        for x, y_ in ((0, 0), (0, -1.9), (-1.6, -1.6), (1.6, -1.5), (0, 1.6), (-1.6, .8)): b.node(x, y_, .03)
        b.node(0, y - t / 2, .03, 'door'); b.node(0, y + .7, 0, 'door'); b.node(1.9, y + .8, 0, 'door')


# ------------------------------------------------------------------ capanno di pescatori
def capanno(b, tint=(.42, .60, .66), kind='bed', veranda=True):
    """Capanno di assi colorate con la veranda sul davanti. Pianta 5.6 x 4.4, veranda da y = -1.6."""
    W_, D, h, t, z = 5.6, 4.4, 2.55, .16, .14; edificio(b); inn = (.92, .86, .76); LG = (.80, .70, .56)
    S = [(1.0, 1.0 + 1.1, 0, 2.1), (3.2, 4.5, .85, 1.95)]; N_ = [(2.2, 3.4, .95, 1.95)]; E = [(1.4, 2.5, .95, 1.95)]; O = [(1.5, 2.6, 0, 2.1)] if not veranda else [(1.4, 2.5, .95, 1.95)]
    lw = LAYERS['wood']; LAYERS['wood'] = (lw[0], 3.1)      # vernice scrostata a chiazze larghe
    with b.push(0, 0, z):
        for a, e, o in (((0, t / 2), (W_, t / 2), S), ((W_ - t / 2, t), (W_ - t / 2, D - t), E), ((W_, D - t / 2), (0, D - t / 2), N_), ((t / 2, D - t), (t / 2, t), O)): b.wall(a, e, 0, h, t, o, 'wood', 'planks', tint, inn, caps='ab', ttrim=(.95, .93, .88))
        b.slab(0, W_, 0, D, .02, .16, 'planks', 'planks', (.88, .80, .72)); K.gable(b, W_, D, h, D * .26, 'corrug', (.58, .50, .46), .30, 'wood', tint, .07, 'planks', t, ('planks', inn)); LAYERS['wood'] = lw
        for s, o, of in (('s', S[1:], 0), ('n', N_, 0), ('e', E, t), ('w', O if veranda else [], t)):
            X.lato(b, s, W_, D)
            with b.push(of):
                for q in o: X.telaio(b, *q, (.95, .93, .88)); X.persiane(b, *q, tuple(v * .72 for v in tint), 3) if s in 'se' and q[1] - q[0] < 1.2 else None
            L_ = W_ if s in 'sn' else D; ap = [(q[0] + of - .16, q[1] + of + .16, *q[2:]) for q in o + (S[:1] if s == 's' else []) + (O if s == 'w' and not veranda else [])]
            for x in (0, L_ - .12): b.box(x, x + .12, -.03, .01, 0, h, 'wood', (.95, .93, .88), skip='nb', dens=.5, **N)
            for i in range(1, round(L_ / .42)):
                x = L_ * i / round(L_ / .42); c = tuple(v * .93 for v in tint); su = [q for q in ap if q[0] < x < q[1]]
                for z0, z1 in ([(0, h)] if not su else [(0, su[0][2] - .08), (su[0][3] + .1, h)]):
                    if z1 - z0 > .12: b.box(x - .022, x + .022, -.022, .01, z0, z1, 'wood', c, skip='nbt', dens=.4, **N)
            X.fuori(b)
        if veranda:
            b.slab(0, W_, -1.6, 0, .02, .16, 'planks', 'planks', (.84, .76, .68), sides=True, side='planks')
            for x in (.08, 2.75, W_ - .08): b.box(x - .06, x + .06, -1.52, -1.40, 0, 2.25, 'planks', LG, skip='tb', dens=.5, turn=True)
            for s in (0, 1): p = [(-.25, -1.85, 2.22), (W_ + .25, -1.85, 2.22), (W_ + .25, .02, 2.62), (-.25, .02, 2.62)]; b.quad(*([(x, y, q + .05) for x, y, q in p] if s else (p[1], p[0], p[3], p[2])), 'corrug', (.58, .50, .46))
            b.box(0, W_, -1.51, -1.41, 2.16, 2.26, 'planks', LG, skip='', dens=.5, **N); b.rail([(2.75, -1.46), (W_ - .08, -1.46), (W_ - .08, -.02)], .02, .85, 'planks', LG)
            with b.push(3.3, -.55, .02): K.bench(b)
            b.box(.75, 2.35, -2.0, -1.6, -.5, -.04, 'planks', LG, skip='bn')
        X.lato(b, 's', W_, D); X.lanterna(b, 2.45, 1.85); X.fuori(b)
        R_ = Room(t, t, W_ - t, D - t, .02, [(1.55, t)]); K.finestre(b, t, W_, D, dict(s=S, e=E, n=N_, w=O)); furnish(b, rng, R_, kind); against(b, rng, R_, 1.0, 1.0, K.crates); free_spot(b, rng, R_, 0); free_spot(b, rng, R_, 1); C.di_piu(b, R_, kind, against, K.rect_hit); grid_nodes(b, R_, 1.7)
        varco(b, 1.55, -.9, .9, .02); b.node(1.55, -2.5, -z, 'door')
    for a, e in (((0, 0), (W_, 0)), ((W_, 0), (W_, D)), ((W_, D), (0, D)), ((0, D), (0, 0))): b.quad((*a, -1.0), (*e, -1.0), (*e, z), (*a, z), 'stone')


# ------------------------------------------------------------------ cabina elettrica, serbatoio, chiosco, edicola votiva, cartelli
def cabina(b, tint=(.94, .80, .62)):
    """Torre della corrente: intonaco, tetto di tegole, isolatori. Si entra al piano terra. Pianta 3.2 x 3.2, alta 8 m. Ritorna le uscite dei cavi."""
    S, t, h = 3.2, .25, 7.4; edificio(b, 'deposito'); porta = [(S / 2 - .55, S / 2 + .55, 0, 2.1)]; gr = lambda o=0: [(S / 2 - .4 - o, S / 2 + .4 - o, 1.5, 2.1)]
    for (a, e), o, al in zip((((0, t / 2), (S, t / 2)), ((S - t / 2, t), (S - t / 2, S - t)), ((S, S - t / 2), (0, S - t / 2)), ((t / 2, S - t), (t / 2, t))), (porta, gr(t), (), gr(t)), ((), (), (), ())): b.wall(a, e, 0, 3.2, t, o, 'plaster', 'plaster', tint, WHITE, caps='ab', ttrim=(.42, .44, .44)); b.wall(a, e, 3.2, h, t, al, 'plaster', 'plaster', tint, WHITE, caps='ab', trim=False)
    b.slab(t, S - t, t, S - t, .03, .03, 'concrete', 'concrete'); b.slab(t, S - t, t, S - t, 3.2, .2, 'concrete', 'concrete'); X.fascia(b, S, S, 3.1, 3.28, .06); X.fascia(b, S, S, h - .22, h, .10); X.cantonali(b, S, S, 0, 3.1)
    q = [(-.35, -.35, h - .02), (S + .35, -.35, h - .02), (S + .35, S + .35, h - .02), (-.35, S + .35, h - .02)]
    for i in range(4): b.tri(q[i], q[(i + 1) % 4], (S / 2, S / 2, h + 1.25), 'rooftile', (.98, .92, .86))
    b.quad(q[1], q[0], q[3], q[2], 'planks', (.7, .6, .5)); usc = []
    for s in 'ew':
        X.lato(b, s, S, S); b.box(.3, S - .3, -.42, 0, 6.1, 6.2, 'metal', DARK, skip='n', dens=.5, **N)
        for x in (.6, S / 2, S - .6): b.cyl(x, -.32, 6.2, 6.42, .06, 'paint', (.52, .30, .20), n=8, r1=.04, dens=.5, **N); usc.append(tuple(b.at((x, -.32, 6.44))))
        for i in range(5): b.box(S / 2 - .4, S / 2 + .4, .02, .08, 1.52 + i * .12, 1.60 + i * .12, 'metal', (.40, .42, .42), skip='', dens=.4, **N)
        X.fuori(b)
    X.lato(b, 's', S, S); X.foglio(b, 'pericolo', S / 2 + .72, 1.25, sc=.62, sp=.012); X.foglio(b, 'murale', S / 2 - 1.41, 4.15, y=-.006, sc=1.5); X.crepa(b, 2.7, 7.0, .8, -95); X.fuori(b)
    X.lato(b, 'n', S, S); X.macchia(b, .9, 4.8, .45, tint); X.crepa(b, 2.4, 6.4, 1.3, -95); X.foglio(b, 'mercato', S / 2 - .4, 1.0, sc=1.0, storto=1.5); X.fuori(b)
    with b.push(t + .06, S - t - 1.02, .03): b.box(0, 1.5, 0, .9, 0, 1.55, 'metal', (.42, .50, .44)); [b.box(.1 + i * .17, .18 + i * .17, -.05, 0, .2, 1.3, 'metal', (.36, .43, .38), skip='n', dens=.5, **N) for i in range(8)]; [b.cyl(x, .45, 1.55, 1.85, .07, 'paint', (.52, .30, .20), n=8, r1=.05, dens=.5, **N) for x in (.35, .75, 1.15)]
    b.spot(S - .75, .9, .03, 1); lampada(b, S / 2, S / 2, 0, 2.9, 40); b.node(S / 2, 1.0, .03); varco(b, S / 2, -.9, .7); zoccolo(b, S, S)
    return usc


def serbatoio(b, h=11.5, _=None):
    """Torre dell'acqua in cemento: otto pilastri, anelli, vasca a tronco di cono. Centro nell'origine."""
    n = 8; r = 2.7; A = [2 * math.pi * (i + .5) / n for i in range(n)]
    b.cyl(0, 0, -1.0, .30, 3.6, 'concrete', CEM, n=16)
    for a in A:
        with b.push(math.cos(a) * r, math.sin(a) * r, 0, rz=math.degrees(a)): b.box(-.24, .24, -.19, .19, .3, h, 'concrete', CEM, skip='tb')
    for z in (h * .36, h * .70):
        for a, e in zip(A, A[1:] + A[:1]):
            p, q = np.array((math.cos(a) * r, math.sin(a) * r)), np.array((math.cos(e) * r, math.sin(e) * r)); L = np.linalg.norm(q - p)
            with b.push(p[0], p[1], z, rz=math.degrees(math.atan2(*(q - p)[::-1]))): b.box(.15, L - .15, -.14, .14, 0, .34, 'concrete', (.84, .83, .80), skip='ew', dens=.6)
    b.cyl(0, 0, .3, h + .1, .42, 'concrete', (.86, .85, .82), n=10, cap=False)
    b.cyl(0, 0, h, h + 1.2, 2.9, 'concrete', CEM, n=20, r1=4.0, cap=False, bottom=True); b.cyl(0, 0, h + 1.2, h + 4.0, 4.0, 'concrete', (.92, .90, .85), n=20, cap=False); b.cyl(0, 0, h + 4.0, h + 4.25, 4.15, 'concrete', CEM, n=20, bottom=True, cap=False); b.cyl(0, 0, h + 4.25, h + 5.1, 4.15, 'concrete', (.80, .79, .75), n=20, r1=.5)
    b.cyl(0, 0, h + 2.4, h + 2.85, 4.02, 'paint', (.30, .46, .56), n=20, cap=False, **N)
    for x in (-.22, .22): X.tubo(b, [(x, -r - .32, .3), (x, -r - .32, h), (x, -4.2, h + 1.2), (x, -4.2, h + 4.3)], .02, tint=DARK, n=4, dens=.3)
    for z in np.arange(.7, h, .35): b.box(-.22, .22, -r - .34, -r - .30, z - .012, z + .012, 'metal', DARK, skip='', dens=.3, **N)
    X.tubo(b, [(.9, 0, .3), (.9, 0, h + .3)], .09, tint=(.44, .50, .52), n=7, dens=.5)


def chiosco(b, nome='gelati', tint=(.24, .52, .54)):
    """Chiosco di legno a banco aperto, con tenda a strisce e tettuccio a padiglione. Pianta 3.6 x 2.6."""
    W_, D, t, h = 3.6, 2.6, .10, 2.35; c = (.96, .94, .88); edificio(b, 'bottega')
    b.box(0, W_, 0, D, -.6, .10, 'concrete', CEM, skip='b')
    with b.push(0, 0, .10):
        b.wall((0, t / 2), (W_, t / 2), 0, h, t, [(.35, W_ - .35, 1.02, 2.02)], 'planks', 'planks', tint, c, caps='ab', ttrim=c, sill=False); b.wall((W_ - t / 2, t), (W_ - t / 2, D - t), 0, h, t, [(.5, 1.9, 1.02, 2.02)], 'planks', 'planks', tint, c, ttrim=c, sill=False); b.wall((W_, D - t / 2), (0, D - t / 2), 0, h, t, [(.4, 1.5, 0, 2.05)], 'planks', 'planks', tint, c, caps='ab', ttrim=c); b.wall((t / 2, D - t), (t / 2, t), 0, h, t, (), 'planks', 'planks', tint, c)
        b.box(.25, W_ - .25, -.22, .42, .96, 1.02, 'planks', (.92, .76, .54), skip='', dens=.8); b.box(.12, W_ - .12, -.03, 0, .30, .80, 'paint', c, skip='n', dens=.7, **N)
        e = .55; m = [(-e, -e, h), (W_ + e, -e, h), (W_ + e, D + e, h), (-e, D + e, h)]; x0, x1, y = 1.2, W_ - 1.2, D / 2; zc = h + .95
        for p in ((m[0], m[1], (x1, y, zc), (x0, y, zc)), (m[2], m[3], (x0, y, zc), (x1, y, zc))): b.quad(*p, 'metal', (.40, .56, .52))
        b.tri(m[1], m[2], (x1, y, zc), 'metal', (.40, .56, .52)); b.tri(m[3], m[0], (x0, y, zc), 'metal', (.40, .56, .52)); b.quad(m[1], m[0], m[3], m[2], 'planks', c)
        for a, k in zip(m, m[1:] + m[:1]): p, q = np.array(a), np.array(k); b.quad(p - (0, 0, .14), q - (0, 0, .14), q, p, 'wood', c, dens=.5, **N); b.quad(q - (0, 0, .14), p - (0, 0, .14), p, q, 'wood', c, dens=.5, **N)
        X.foglio(b, nome, W_ / 2 - 1.1, h - .22, y=-e - .03, sc=1.1, sp=.03)
        b.box(t + .02, .62, D - .75, D - t - .02, 0, 1.0, 'metal', (.90, .90, .87), dens=.7); b.box(W_ - 1.35, W_ - t - .02, D - .52, D - t - .02, 0, .86, 'planks', (.80, .68, .52)); b.spot(W_ - .7, D - .32, .87, 0); b.spot(W_ * .5, 1.15, 0, 0)
        b.node(W_ / 2, 1.3, 0); varco(b, W_ - .95, D + .9, D - .7, 0); lampada(b, W_ / 2, D / 2, 0, h - .05, 40)


def votiva(b):
    """Edicola votiva sul ciglio: pilastro intonacato, nicchia azzurra, tettuccio di tegole. Centro nell'origine, fronte verso -y."""
    c = (.97, .92, .80); b.box(-.55, .55, -.42, .42, -.6, .30, 'stone', X.CAL); b.box(-.45, .45, -.32, .32, .30, 1.15, 'plaster', c, skip='b'); b.box(-.50, .50, -.38, .38, 1.15, 1.23, 'concrete', X.CAL, skip='')
    b.box(-.45, -.28, -.32, .32, 1.23, 2.10, 'plaster', c, skip='tb'); b.box(.28, .45, -.32, .32, 1.23, 2.10, 'plaster', c, skip='tb'); b.box(-.28, .28, .10, .32, 1.23, 2.10, 'plaster', (.42, .60, .74), skip='tbew'); b.box(-.45, .45, -.32, .32, 2.10, 2.30, 'plaster', c, skip='')
    with b.push(0, -.02, 1.23): b.cyl(0, 0, 0, .10, .12, 'stone', WHITE, n=8, **N); b.cyl(0, 0, .10, .46, .10, 'plaster', (.90, .90, .92), n=8, r1=.06, **N); b.cyl(0, 0, .46, .60, .055, 'plaster', (.92, .84, .76), n=8, r1=.03, **N)
    for x in (-.17, .19): b.cyl(x, -.18, 1.23, 1.34, .035, 'paint', (.80, .20, .14), n=6, dens=.4, **N)
    for s in (-1, 1): p = [(s * .62, -.46, 2.26), (s * .62, .46, 2.26), (0, .46, 2.72), (0, -.46, 2.72)]; b.quad(*(p if s > 0 else p[::-1]), 'rooftile', (.98, .92, .86))
    for y, s in ((-.32, -1), (.32, 1)): p = [(-.45, y, 2.30), (.45, y, 2.30), (0, y, 2.62)]; b.tri(*(p if s < 0 else (p[1], p[0], p[2])), 'plaster', c)
    b.verde.append((*b.at((-.34, -.48, .30)), .20, 1.0)); b.verde.append((*b.at((.36, -.46, .30)), .17, 2.0))


def cartelli(b, voci):
    """Palo con i cartelli di direzione. voci = [(nome, angolo verso cui punta, in gradi di mappa)]; ogni cartello si legge da tutt'e due i lati."""
    b.cyl(0, 0, -.6, 2.95, .045, 'metal', (.62, .64, .64), n=8, dens=.5)
    for i, (n, a) in enumerate(voci):
        z = 2.50 - i * .40; L, h = 1.45, .32
        with b.push(0, 0, z, rz=a):      # punta verso +x: fronte a sud (y < 0) e retro a nord
            P_ = [(.06, 0), (.06 + L, 0), (.06 + L + .20, h / 2), (.06 + L, h), (.06, h)]; y = .055
            for s in (-1, 1):
                q = P_ if s < 0 else [(-x, z_) for x, z_ in reversed(P_)]; b.panel((0, s * y, 0), (-s, 0, 0), (0, 0, 1), [q], 'paint', (.93, .92, .88), dens=.8, **N)
                with b.push(0, s * y, 0, rz=0 if s < 0 else 180): X.foglio(b, 'v_' + n, .09 if s < 0 else -.06 - L + .02, .015, y=-.004, sc=1.10)
            for (x0, z0), (x1, z1) in zip(P_, P_[1:] + P_[:1]): b.quad((x0, -y, z0), (x0, y, z0), (x1, y, z1), (x1, -y, z1), 'metal', (.60, .61, .61), dens=.4, **N)


# ------------------------------------------------------------------ acquedotto
def acquedotto(b, p, q, n, cima, ground, rotte=()):
    """Arcate in fila da p a q in coordinate di mappa: n arcate, canale in cima a quota fissa, pile che scendono fino al terreno. rotte = arcate crollate."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); passo = L / n; a = math.degrees(math.atan2(*(q - p)[::-1])); pil, th = 1.9, 1.25; r = (passo - pil) / 2; zi = cima - .85 - r; c = lambda: tuple(v * U(.93, 1.05) for v in (.98, .92, .80))
    zt = lambda s, v=0: float(ground(*(p + (q - p) * s / L + np.array((-(q - p)[1], (q - p)[0])) / L * v)))
    with b.push(p[0], p[1], 0, rz=a):
        for i in range(n + 1):
            s = i * passo; giu = min(zt(s + dx, v) for dx in (-1, 1) for v in (-1.2, 1.2)) - .8; su = zt(s); rotto = (i - 1 in rotte or i == 0) and (i in rotte or i == n); alto = zi if not rotto else min(zi, su + U(1.6, 3.4)); k = c()
            b.box(s - pil / 2, s + pil / 2, -th, th, giu, alto, 'stone', k, skip='b' if rotto else 'bt'); b.box(s - pil / 2 - .16, s + pil / 2 + .16, -th - .16, th + .16, giu, su + .75, 'stone', tuple(v * .94 for v in k), skip='b')
            if not rotto: b.box(s - pil / 2 - .12, s + pil / 2 + .12, -th - .12, th + .12, zi - .30, zi, 'concrete', X.CAL, skip='', dens=.7)
            else:
                for _i in range(6):
                    x, y, w = s + U(-2.8, 2.8), U(-2.6, 2.6), U(.28, .62)
                    if abs(x - s) < pil / 2 + .5 and abs(y) < th + .5: continue
                    with b.push(x, y, zt(x, y) - .08, rz=U(0, 90), rx=U(-14, 14)): b.box(-w, w, -w * .7, w * .7, -.1, w * .95, 'stone', c())
        m = 10
        for i in range(n):
            s0, s1 = i * passo, (i + 1) * passo; xc = (s0 + s1) / 2; k = c(); A = [math.pi * j / m for j in range(m + 1)]; F = [(xc - math.cos(t) * r, zi + math.sin(t) * r) for t in A]
            if i in rotte:      # resta l'imposta dell'arco, spezzata
                for lato_, vicino in ((0, i - 1), (1, i + 1)):
                    if vicino in rotte or vicino < 0 or vicino >= n: continue
                    G = F[:4] if lato_ == 0 else F[-4:][::-1]; xb = s0 if lato_ == 0 else s1
                    for j, ((xa, za), (xe, ze)) in enumerate(zip(G, G[1:])):
                        top = [cima, cima - .2, cima - .9, cima - 1.3][j]; tp = [cima, cima - .2, cima - .9, cima - 1.3][j + 1]; u0, u1 = sorted(((xa, za, top), (xe, ze, tp)))
                        b.panel((0, -th, 0), (1, 0, 0), (0, 0, 1), [[(u0[0], u0[1]), (u1[0], u1[1]), (u1[0], max(u1[2], u1[1] + .15)), (u0[0], max(u0[2], u0[1] + .15))]], 'stone', k); b.panel((0, th, 0), (-1, 0, 0), (0, 0, 1), [[(-u1[0], u1[1]), (-u0[0], u0[1]), (-u0[0], max(u0[2], u0[1] + .15)), (-u1[0], max(u1[2], u1[1] + .15))]], 'stone', k)
                        b.quad((u1[0], -th, u1[1]), (u0[0], -th, u0[1]), (u0[0], th, u0[1]), (u1[0], th, u1[1]), 'stone', k); b.quad((u0[0], -th, max(u0[2], u0[1] + .15)), (u1[0], -th, max(u1[2], u1[1] + .15)), (u1[0], th, max(u1[2], u1[1] + .15)), (u0[0], th, max(u0[2], u0[1] + .15)), 'stone', tuple(v * .9 for v in k))
                    e = G[-1]; tz = max(cima - 1.3, e[1] + .15); f = [(e[0], -th, e[1]), (e[0], th, e[1]), (e[0], th, tz), (e[0], -th, tz)]; b.quad(*(f if lato_ == 0 else f[::-1]), 'stone', tuple(v * .85 for v in k))
                    x0, x1 = (s0, s0 + pil / 2) if lato_ == 0 else (s1 - pil / 2, s1); b.box(x0, x1, -th, th, zi, cima, 'stone', k, skip='b' + ('ew' if False else ''))
                continue
            strisce = [[(s0, zi), (F[0][0], zi), (F[0][0], cima), (s0, cima)]] + [[f0, f1, (f1[0], cima), (f0[0], cima)] for f0, f1 in zip(F, F[1:])] + [[(F[-1][0], zi), (s1, zi), (s1, cima), (F[-1][0], cima)]]
            b.panel((0, -th, 0), (1, 0, 0), (0, 0, 1), strisce, 'stone', k); b.panel((0, th, 0), (-1, 0, 0), (0, 0, 1), [[(-x, z) for x, z in reversed(q_)] for q_ in strisce], 'stone', k)
            for f0, f1 in zip(F, F[1:]): b.quad((f1[0], -th, f1[1]), (f0[0], -th, f0[1]), (f0[0], th, f0[1]), (f1[0], th, f1[1]), 'stone', tuple(v * .92 for v in k))
            # ghiera a conci sporgenti sui due fronti
            for j in range(m + 3):
                a0, a1 = math.pi * j / (m + 3) + .012, math.pi * (j + 1) / (m + 3) - .012; g = tuple(v * U(.92, 1.06) for v in X.CAL); P_ = [(xc - math.cos(t) * v, zi + math.sin(t) * v) for t, v in ((a0, r - .01), (a1, r - .01), (a1, r + .55), (a0, r + .55))]
                b.panel((0, -th - .07, 0), (1, 0, 0), (0, 0, 1), [P_], 'concrete', g, dens=.7, **N); b.panel((0, th + .07, 0), (-1, 0, 0), (0, 0, 1), [[(-x, z) for x, z in reversed(P_)]], 'concrete', g, dens=.7, **N)
            for y, s in ((-th, -1), (th, 1)): y0, y1 = sorted((y, y + s * .16)); b.box(s0, s1, y0, y1, cima - .28, cima - .06, 'concrete', X.CAL, skip='nsew'.replace('s' if s < 0 else 'n', ''), dens=.6, **N) if False else b.box(s0, s1, y0, y1, cima - .28, cima - .06, 'concrete', X.CAL, skip='ew' + ('n' if s < 0 else 's'), dens=.6, **N)
            b.quad((s0, -th, cima), (s1, -th, cima), (s1, th, cima), (s0, th, cima), 'stone', tuple(v * .92 for v in k))
            for y0, y1 in ((-th, -th + .38), (th - .38, th)): b.box(s0, s1, y0, y1, cima, cima + (.62 if i % 3 else .42), 'stone', k, skip='b' if i % 3 == 0 else 'b')
    return a


def filare(b, x0, y0, rz, L, ground, tinta=(.80, .70, .56)):
    """Un filare di vite in coordinate di mappa: pali, due fili, ceppi; le foglie sono piantine a istanza."""
    ca, sa = math.cos(math.radians(rz)), math.sin(math.radians(rz)); n = max(2, round(L / 3.2)); P = [(x0 + ca * L * i / n, y0 + sa * L * i / n) for i in range(n + 1)]; Z = [float(ground(*p)) for p in P]
    for (x, y), z in zip(P, Z): b.box(x - .045, x + .045, y - .045, y + .045, z - .5, z + 1.55, 'planks', tinta, skip='b', dens=.4, turn=True, **N)
    for (a, za), (c, zc) in zip(zip(P, Z), zip(P[1:], Z[1:])):
        for h in (.75, 1.35): X.tubo(b, [(*a, za + h), (*c, zc + h)], .008, tint=X.ZINCO, n=3, dens=.12)
        with b.push(a[0], a[1], 0, rz=rz): l = L / n; b.quad((0, 0, za), (l, 0, zc), (l, 0, zc + 1.3), (0, 0, za + 1.3), 'planks', visible=False, solid=True)
        for j in range(3):
            t = (j + .5) / 3 + U(-.04, .04); x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t; z = za + (zc - za) * t; b.cyl(x, y, z - .1, z + .62, .045, 'planks', (.38, .29, .21), n=5, r1=.03, cap=False, dens=.4, **N); b.verde.append((x, y, z + .34, U(.58, .74), U(0, 6.28)))
