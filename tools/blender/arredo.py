"""Disposizione di mobili, auto e oggetti veri (modelli di modelli.py) sopra gli ingombri di houses.py.

Gli ingombri restano quelli di prima, invisibili: collisioni, percorsi e bottino non cambiano. Qui si sceglie che cosa si vede.
b.cose = [(modello, matrice 3x4 con scala, tinta, gruppo)]; un gruppo = un piano di un edificio, oppure un'auto.
Usa un generatore di numeri casuali suo, cosi' il resto della mappa non si sposta.
"""
import json, math
import numpy as np

MOD, V, RIP = {}, {}, {}
R = np.random.default_rng(1707)
LEGNO = [(1, 1, 1), (.92, .84, .74), (.74, .62, .52), (1.10, 1.02, .92)]
STOFFE = [(1, 1, 1), (.62, .74, .80), (.86, .56, .44), (.66, .74, .54), (.94, .84, .60)]
TENDE = [(1.02, .98, .88), (.92, .74, .46), (.58, .70, .74), (.80, .46, .38), (.66, .72, .54)]
sc = lambda *l: l[int(R.integers(len(l)))]


def carica(d):
    MOD.update(json.load(open(f'{d}/mod/modelli.json')))
    for n in MOD: V[n] = (np.fromfile(f'{d}/mod/{n}.p.bin', np.float32).reshape(-1, 9), np.fromfile(f'{d}/mod/{n}.i0.bin', np.uint32).reshape(-1, 3), np.fromfile(f'{d}/mod/{n}.i1.bin', np.uint32).reshape(-1, 3))


def dim(n): return np.array(MOD[n]['hi']) - MOD[n]['lo']


def cosa(b, n, x=0, y=0, z=0, rz=0, s=(1, 1, 1), tinta=(1, 1, 1), ombra=1, gruppo=None):
    """Mette il modello n con l'origine in (x, y, z) nelle coordinate correnti."""
    s = (s, s, s) if np.isscalar(s) else s
    with b.push(x, y, z, rz=rz): b.cose.append((n, b.M[:3] * np.array([*s, 1.0]), tuple(tinta), gruppo if gruppo is not None else b.gruppo, ombra))


def su(b, n, w, d, h=None, **k):
    """Il modello n portato a riempire la pianta w x d (e l'altezza h)."""
    D = dim(n); cosa(b, n, s=(w / D[0], d / D[1], (h / D[2]) if h else 1.0), **k)


def veste(f):
    """L'ingombro resta com'era, solo collisione; il modello lo mette f."""
    def g(vecchia):
        def h(b, w=None, d=None, rng=None, *a, **k):
            b.fantasma += 1
            try: vecchia(b, *(q for q in (w, d, rng) if q is not None), *a, **k)
            finally: b.fantasma -= 1
            f(b, w, d)
        return h
    return g


def ripiani(n):
    """Quote dei ripiani di uno scaffale, lette dalla geometria: facce verso l'alto abbastanza larghe."""
    if n not in RIP:
        v, I, _ = V[n]; P = v[I, :3]; c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); up = c[:, 2] / (np.linalg.norm(c, axis=1) + 1e-12) > .95; D = dim(n); z = P[up, :, 2].mean(1); a = c[up, 2] / 2; h = np.bincount(np.round(z * 100).astype(int), a, 260); q = h + np.r_[h[1:], 0]; L = []
        for i in np.argsort(-q):
            if q[i] < .42 * D[0] * D[1] or len(L) > 8: break
            if all(abs(i / 100 - x) > .09 for x in L): L.append((i + (h[min(i + 1, 259)] > h[i])) / 100)
        RIP[n] = sorted(x for x in L if x < D[2] - .12) or [.02]; print('ripiani', n, RIP[n])
    return RIP[n]


ROBA = dict(casa=['libri0', 'libri1', 'libri2', 'libri3', 'libri1', 'piatti', 'radio'], bottega=['lattine0', 'lattine1', 'lattine2', 'scatole0', 'scatole1', 'scatole2', 'bottiglie0', 'bottiglie1', 'cartoni'], deposito=['cartoni', 'cartoni', 'lattine1', 'bottiglie1', 'scatole1', 'cartoni'], ufficio=['libri0', 'libri1', 'libri2', 'libri3', 'cartoni'])


def riempi(b, n, w, d, sx, sy, sz, tipo, piena=.72):
    q = [z * sz for z in ripiani(n)]; q.append(dim(n)[2] * sz + .05)
    for z, zn in zip(q, q[1:]):
        x = .06
        while x < w - .30:
            o = sc(*ROBA[tipo]); D = dim(o)
            if D[2] < zn - z - .02 and x + D[0] < w - .04 and R.random() < piena: cosa(b, o, x, max(.01, min(.05, d - D[1] - .03)), z + .003, s=(1, min(1, (d - .05) / D[1]), 1), tinta=(.74, .74, .74)); x += D[0] + R.uniform(.01, .09)
            else: x += R.uniform(.12, .30)


# ------------------------------------------------------------------ mobili al posto degli ingombri
def tavolo(b, w, d):
    with b.push(0, .5): su(b, sc('tavolo0', 'tavolo0', 'tavolo1'), w, d - 1.0, tinta=sc((1, 1, 1), (1.5, 1.2, .95), (.95, .72, .52)))
    n = sc('sedia0', 'sedia1', 'sedia2'); t = sc((1, 1, 1), (.62, .46, .34), (.82, .80, .74)) if n != 'sedia2' else sc((1, 1, 1), (1.5, 1.3, 1.1)); D = dim(n)
    for x in (w * .25, w * .75):
        for y, r in ((0, 0), (d, 180)):
            if R.random() < .06: continue
            with b.push(x + R.uniform(-.03, .03), y, 0, rz=r + R.uniform(-7, 7)): cosa(b, n, -D[0] / 2, R.uniform(0, .06), tinta=t)
    if R.random() < .7: cosa(b, 'piatti', w * .12, .5 + (d - 1) * .3, .765, R.uniform(0, 40), s=.9)


def divano(b, w, d):
    n = sc('divano0', 'divano0', 'divano1', 'divano2'); su(b, n, w, d, tinta=sc(*STOFFE) if n == 'divano0' else sc((1, 1, 1), (2.4, 1.5, 1.0), (1.5, 1.7, 1.3)) if n == 'divano1' else sc((1, 1, 1), (.9, 1.0, .85)))


def letto(b, w, d):
    if w > 1.2: su(b, 'letto', w, d, tinta=sc((1, 1, 1), (.80, .88, .96), (1.0, .90, .78)))
    else:
        D = dim('lettino')
        with b.push(0, d, 0, rz=-90): cosa(b, 'lettino', s=(d / D[0], w / D[1], .9))


def armadio(b, w, d): su(b, 'armadio', w, d, tinta=sc((1, 1, 1), (1.7, 1.6, 1.4), (1.3, 1.1, .85)))


def scaffale(b, w, d):
    n = {'casa': ('libreria', 'etagere'), 'ufficio': ('libreria', 'etagere'), 'bottega': ('scaffale', 'scaffale', 'ferro'), 'deposito': ('ferro', 'libreria')}[b.tipo]; n = sc(*n); D = dim(n); k = max(1, round(w / D[0])) if n in ('scaffale', 'ferro') else 1; t = sc(*LEGNO) if n != 'ferro' else (1, 1, 1)
    for i in range(k):
        with b.push(i * w / k): su(b, n, w / k - .004, d, 1.9, tinta=t); riempi(b, n, w / k, d, w / k / D[0], d / D[1], 1.9 / D[2], b.tipo, .80 if b.tipo == 'bottega' else .66)


def piano(b, w, d):
    """Cucina: due credenzine sotto e due pensili, fornelli a destra, forno sul piano."""
    t = sc((1, 1, 1), (.70, .84, .80), (.96, .84, .62)); m = (w - .56) / 2; D = dim('base')
    for i in (0, 1):
        with b.push(i * m): su(b, 'base', m - .004, d, .925, tinta=t)
        with b.push(i * m, 0, 1.48): su(b, 'base', m - .004, .34, .66, tinta=t)
    with b.push(w - .555): su(b, 'cucina', .55, d - .01, .93)
    cosa(b, 'forno', w - .56 - .56, .08, .928); cosa(b, 'piatti', w * .3 - .55, .10, .928); cosa(b, 'bottiglie1', w * .3 + .26, .06, .928, s=.8)


def scrivania(b, w, d):
    su(b, 'scrivania', w, d, .762, tinta=sc((1, 1, 1), (.80, .90, .78), (1.05, .92, .74))); cosa(b, sc('radio', 'libri1', 'libri2'), .10, .08, .765); cosa(b, 'abat', w - .22, .20, .765, s=.9)
    with b.push(w * .36, .10, .765): cosa(b, 'tv', 0, 0, s=.86)
    with b.push(w * .55, d + .60, 0, rz=180 + R.uniform(-25, 25)): cosa(b, 'sediola', -.25, 0, tinta=sc((1, 1, 1), (2.2, .8, .6), (1.2, 1.6, 1.0)))


def castello(b, w, d):
    su(b, 'castello', w, d, tinta=(.40, .46, .38))
    for z in (.40, 1.36): t = sc((.52, .56, .40), (.46, .50, .40), (.60, .56, .44)); cosa(b, 'materasso', 0, 0, z, tinta=t); cosa(b, 'cuscino', 0, 0, z, R.uniform(-4, 4), tinta=(1.1, 1.08, 1.0))


def armadietti(b, w, d): su(b, 'armadietto', w, d, tinta=sc((.50, .60, .56), (.56, .60, .64), (.62, .60, .48)))


# ------------------------------------------------------------------ stanze: mobili in piu', tende, tappeti
def tappeto(b, x, y, z, w, d): D = dim('tappeto0'); cosa(b, sc('tappeto0', 'tappeto1'), x, y, z + .002, s=(w / D[0], d / D[1], 1))


TIPO = dict(living='casa', kitchen='casa', bed='casa', store='deposito', office='ufficio', shop='bottega')


def accanto(b, room, w, d, hit):
    """Comodini ai lati dell'ultimo letto appoggiato, dove c'e' posto."""
    if not room.ultimo: return
    (x, y, r), W, D = room.ultimo; c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r))); T = lambda u, v: (x + c * u - s * v, y + s * u + c * v); x0, y0, x1, y1 = room.r; n = 0
    for a in (-w - .04, W + .04):
        p, q = T(a, .02), T(a + w, d); k = (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))
        if k[0] < x0 or k[1] < y0 or k[2] > x1 or k[3] > y1 or any(hit(k, u) for u in room.used) or any(hit(k, (e - .8, f - .8, e + .8, f + .8)) for e, f in room.doors): continue
        room.used.append(k)
        with b.push(p[0], p[1], room.z, rz=r):
            b.box(0, w, 0, d, 0, .56, 'wood', visible=False); su(b, 'comodino', w, d, .56, tinta=sc((1, 1, 1), (1.6, 1.3, 1.0))); n += 1
            if n == 1 or R.random() < .4: cosa(b, 'abat', w / 2, d / 2, .56, tinta=sc((1, 1, 1), (1.0, .84, .62)))
            else: cosa(b, 'libri3', .05, .08, .565, 90, s=.9)


def solido(n, w, d, h, sopra=None, **k):
    def f(b, w_, d_, rng):
        b.box(0, w, 0, d, 0, h, 'wood', visible=False); su(b, n, w, d, h, **k)
        if sopra: sopra(b)
    f.alto = h > 1.2; return f


def di_piu(b, room, kind, against, hit):
    """Mobili in piu', dopo il bottino: riempiono i posti rimasti liberi."""
    A = (room.r[2] - room.r[0]) * (room.r[3] - room.r[1]); b.tipo = TIPO.get(kind, 'casa'); w = lambda *a: against(b, R, room, *a)
    if kind == 'living':
        w(1.25, .46, solido('mobiletv', 1.25, .46, .62, lambda b: (cosa(b, 'tv', .36, .02, .62), cosa(b, sc('radio', 'libri0', 'pianta'), .97 if R.random() < .5 else .06, .12, .622, s=.8))))
        if A > 14: w(.80, .88, solido('poltrona', .78, .86, .80))
        if A > 16 and R.random() < .55: w(.55, .36, solido('pendolo', .55, .36, 1.95))
    elif kind == 'kitchen': w(.95, .46, solido('credenza', .95, .46, 2.15, lambda b: (cosa(b, 'piatti', .12, .06, .92), cosa(b, 'bottiglie0', .5, .06, .92, s=.8)), tinta=sc((1, 1, 1), (2.0, 1.6, 1.25))))
    elif kind == 'bed':
        accanto(b, room, .44, .42, hit)
        if A > 9: w(1.10, .50, solido('como', 1.10, .50, .86, lambda b: (cosa(b, sc('pianta', 'radio'), .12, .12, .862), cosa(b, 'libri2', .70, .14, .862))))
    elif kind == 'office' and A > 14: w(.80, .88, solido('poltrona', .78, .86, .80))
    b.stanze.append((b.M.copy(), room.r, room.z, kind, b.gruppo))


def tende(b, T, W, D, z, lati, quota=2.36):
    """Tende ai lati delle finestre, dentro. lati = {lato: aperture}; le stoffe cambiano per piano."""
    t = sc(*TENDE)
    for l, ops in lati.items():
        for s0, s1, h0, h1 in ops:
            if h0 < .3 or s1 - s0 > 1.7 or R.random() < .22: continue
            p = {'s': (s0, T, 0), 'e': (W - T, T + s0, 90), 'n': (W - s0, D - T, 180), 'w': (T, D - T - s0, -90)}[l]; w = s1 - s0
            with b.push(p[0], p[1], z, rz=p[2]):
                n = sc('tenda', 'tenda2'); D_ = dim(n)[0]; h = (quota - .80) / 1.52
                cosa(b, 'asta', -.26, .055, quota + .015, s=((w + .52) / 1.75, 1, 1), tinta=(.42, .32, .24)); cosa(b, n, -.24, 0, .80, s=(1, 1, h), tinta=t); cosa(b, n, w + .24 - D_, 0, .80, s=(1, 1, h), tinta=t)


def lume(b, x, y, z, h): cosa(b, 'lume', x - .18, y - .18, z + h + .06 - .80, ombra=0, tinta=(1, .97, .90))


# ------------------------------------------------------------------ auto
def sagoma(n, k=12):
    """Profilo della carrozzeria visto di lato: quota massima per fascia, dalle facce."""
    v, I, _ = V[n]; D = dim(n); m = MOD[n]['lo']; P = (v[:, :3] - m)[I]; e = np.linspace(0, D[0], k + 1); r = []
    for x in e:       # sezione della superficie col piano x
        a = np.concatenate([P[:, [0, 1]], P[:, [1, 2]], P[:, [2, 0]]]); q = np.clip(x, .02, D[0] - .02); t = (q - a[:, 0, 0]) / np.where(np.abs(a[:, 1, 0] - a[:, 0, 0]) < 1e-9, 1e9, a[:, 1, 0] - a[:, 0, 0]); ok = (t >= 0) & (t <= 1); p = a[ok, 0] + (a[ok, 1] - a[ok, 0]) * t[ok, None]; ok = np.abs(p[:, 1] - D[1] / 2) < D[1] * .36; r.append(p[ok, 2].max() if ok.any() else .5)
    return e, np.array(r), D


def ingombro(b, n):
    """Collisione di un'auto: strisce che seguono la sagoma, tetto piu' stretto delle fiancate."""
    e, r, D = sagoma(n); s = min(.08, D[1] * .04); g = 1.0 if D[2] < 2.4 else 9; i = lambda z: s + (.20 * min(1, max(0, (z - g) / .5)))
    q = dict(visible=False, solid=True); w = D[1]
    for x0, x1, a, c in zip(e, e[1:], r, r[1:]):
        k0, k1 = min(a, g), min(c, g)
        b.quad((x0, s, .0), (x1, s, .0), (x1, s, k1), (x0, s, k0), 'metal', **q); b.quad((x1, w - s, .0), (x0, w - s, .0), (x0, w - s, k0), (x1, w - s, k1), 'metal', **q)
        if a > g + .02 and c > g + .02: b.quad((x0, s, g), (x1, s, g), (x1, i(c), c), (x0, i(a), a), 'metal', **q); b.quad((x1, w - s, g), (x0, w - s, g), (x0, w - i(a), a), (x1, w - i(c), c), 'metal', **q)
        b.quad((x0, i(a), a), (x1, i(c), c), (x1, w - i(c), c), (x0, w - i(a), a), 'metal', **q)
    b.quad((0, w - s, 0), (0, s, 0), (0, i(r[0]), r[0]), (0, w - i(r[0]), r[0]), 'metal', **q); b.quad((D[0], s, 0), (D[0], w - s, 0), (D[0], w - i(r[-1]), r[-1]), (D[0], i(r[-1]), r[-1]), 'metal', **q)


GIRO = ['utilitaria', 'furgone', 'utilitaria', 'pickup', 'fuoristrada', 'utilitaria', 'coperta', 'pickup', 'utilitaria', 'furgone', 'utilitaria', 'fuoristrada']


def auto(b, tinta, L, w, tipo=None):
    """Un'auto al centro della pianta L x w; il tipo gira, la tinta la da' chi chiama."""
    n = tipo or GIRO[b.auto % len(GIRO)]; b.auto += 1; D = dim(n)
    with b.push((L - D[0]) / 2, (w - D[1]) / 2): ingombro(b, n); cosa(b, n, tinta=(1.9, 1.75, 1.45) if n == 'coperta' else tinta, gruppo=f'auto{b.auto}')


# ------------------------------------------------------------------ pareti: quadri, specchi, orologi (alla fine, quando si sa dove il muro e' libero)
def pareti(b, bvh):
    from mathutils import Vector
    K = dict(living=['quadro0', 'quadro1', 'quadro2', 'orologio', 'specchio', 'quadro3', 'quadro4'], bed=['quadro1', 'specchio', 'quadro3', 'quadro4'], kitchen=['orologio', 'quadro2', 'quadro4'], office=['orologio', 'quadro0', 'quadro3'], shop=['orologio'], store=[])
    fatti = 0
    for M, (x0, y0, x1, y1), z, kind, g in b.stanze:
        L = list(K.get(kind, [])); R.shuffle(L); presi = []; A = (x1 - x0) * (y1 - y0)
        for n in L[:1 + (A > 9) + (A > 15) + (A > 22)]:
            s = R.uniform(.85, 1.35) if n[0] == 'q' else 1.0; D = dim(n) * s
            for _ in range(26):
                q = int(R.integers(4)); W = (x1 - x0) if q % 2 == 0 else (y1 - y0)
                if W < D[0] + .5: continue
                o = R.uniform(.2, W - D[0] - .2); h = {'q': 1.68, 's': 1.60, 'o': 2.05}[n[0]] - D[2] / 2
                if any(p == q and o < c and a < o + D[0] for p, a, c in presi): continue
                P, r, u, v = {0: ((x0 + o, y0), 0, (1, 0), (0, 1)), 1: ((x1, y0 + o), 90, (0, 1), (-1, 0)), 2: ((x1 - o, y1), 180, (-1, 0), (0, -1)), 3: ((x0, y1 - o), -90, (0, -1), (1, 0))}[q]
                ok = True; muro = []
                for a in np.linspace(-.06, D[0] + .06, 5):
                    for c in np.linspace(h - .05, h + D[2] + .05, 5):
                        p = M[:3, :3] @ np.array((P[0] + u[0] * a + v[0] * .55, P[1] + u[1] * a + v[1] * .55, z + c)) + M[:3, 3]; e = M[:3, :3] @ np.array((-v[0], -v[1], 0.0)); t = bvh.ray_cast(Vector(p), Vector(e), 1.0)
                        if t[0] is None or abs(t[3] - .55) > .03: ok = False; break
                        muro.append(t[3])
                    if not ok: break
                if not ok: continue
                presi.append((q, o - .1, o + D[0] + .1)); m = .55 - min(muro)
                b.M = M.copy(); cosa(b, n, P[0] + v[0] * (m + .004), P[1] + v[1] * (m + .004), z + h, r, s=s, gruppo=g); fatti += 1; break
    b.M = np.eye(4); print('alle pareti', fatti)


# ------------------------------------------------------------------ niente compenetrazioni: tende, quadri e soprammobili che toccano altro si tolgono
CEDE = [('radio', 'pianta', 'libri', 'lattine', 'scatole', 'bottiglie', 'piatti'), ('quadro', 'specchio', 'orologio'), ('tenda',)]      # chi cede per primo; il resto non si muove mai


def sfoltisci(cose, statico=None):
    """Maschera delle copie da tenere. Due oggetti si toccano davvero se i triangoli si incrociano; il contatto fra ripiano e roba appoggiata non conta."""
    from mathutils.bvhtree import BVHTree
    grado = lambda n: next((i for i, t in enumerate(CEDE) if n.startswith(t)), 9); FISSI = ('libreria', 'etagere', 'scaffale', 'ferro', 'credenza', 'base', 'castello', 'tavolo', 'asta', 'tappeto', 'mobiletv', 'comodino', 'como', 'scrivania'); ok = np.ones(len(cose), bool); G = {}; tolti = {}
    for i, c in enumerate(cose): G.setdefault(c[3], []).append(i)
    for L in G.values():
        P = [V[cose[i][0]][0][:, :3] @ cose[i][1][:, :3].T + cose[i][1][:, 3] for i in L]; lo = np.array([p.min(0) for p in P]) + .008; hi = np.array([p.max(0) for p in P]) - .008; T = {}
        def albero(q):
            if q not in T: T[q] = BVHTree.FromPolygons(P[q].tolist(), V[cose[L[q]][0]][1].tolist())
            return T[q]
        for a in range(len(L)):
            for d in np.flatnonzero((lo[a] < hi).all(1) & (lo < hi[a]).all(1)):
                na, nd = cose[L[a]][0], cose[L[d]][0]; ga, gd = grado(na), grado(nd)
                if a == d or not ok[L[a]] or not ok[L[d]] or ga == 9 or ga > gd or (ga == gd and a > d) or (ga == 0 and nd.startswith(FISSI)) or nd == 'asta': continue
                if len(albero(a).overlap(albero(d))) > 2: ok[L[a]] = False; tolti[na, nd] = tolti.get((na, nd), 0) + 1; break
        # un bastone senza piu' tende se ne va anche lui
        for a, i in enumerate(L):
            if cose[i][0] == 'asta' and not any(ok[j] and cose[j][0].startswith('tenda') and (lo[a] < hi[d] + .06).all() and (lo[d] < hi[a] + .06).all() for d, j in enumerate(L)): ok[i] = False
    print('tolti', int((~ok).sum()), sorted(tolti.items(), key=lambda t: -t[1])[:12]); return ok
