"""Costruttore di geometria statica: pareti con aperture, solai, scale, scatole, solidi.

Ogni superficie piana e' un riquadro della mappa di luce (chart). Assi: x est, y nord, z alto, metri.
"""
import math
import numpy as np

# strati dell'array di texture: nome -> (indice, lato della piastrella in metri)
LAYERS = {n: (i, s) for i, (n, s) in enumerate([
    ('plaster', 3.0), ('brick', 2.0), ('concrete', 3.0), ('planks', 2.0), ('rooftile', 2.0), ('corrug', 2.0), ('parquet', 2.0), ('tile', 1.6),
    ('wood', 1.5), ('stone', 2.4), ('metal', 2.0), ('fabric', 1.0), ('crate', 1.2), ('tar', 3.0), ('hay', 1.4),
    ('grass', 4.0), ('dirt', 4.0), ('asphalt', 4.0), ('cobble', 2.4), ('sand', 4.0), ('rock', 5.0), ('paint', 2.0), ('signs', 4.0), ('signs2', 4.0)])}
W = (1, 1, 1)


class Builder:
    def __init__(self):
        self.P, self.UV, self.LUV, self.LAY, self.TIN, self.CH, self.IDX = [], [], [], [], [], [], []
        self.flag = []           # per triangolo: 1 visibile, 2 solido
        self.charts = []         # (larghezza, altezza, densita')
        self.M = np.eye(4)
        self.stack = []
        self.nodes, self.links, self.loot, self.spots, self.lamps, self.areas = [], [], [], [], [], []
        self.vetri, self.verde = [], []      # vetri: poligoni trasparenti in coordinate di mappa; verde: piantine (x y z scala rotazione)
        self.finestre = []
        self.cose, self.stanze, self.gruppo, self.tipo, self.fantasma, self.auto = [], [], 'fuori', 'casa', 0, 0      # modelli veri (arredo.py)
        self.solid = True
        self.dens = 1.0
        self.n = 0

    # --- trasformazioni
    def push(self, x=0, y=0, z=0, rz=0, rx=0, ry=0):
        self.stack.append(self.M)
        a, b, c = (math.radians(v) for v in (rx, ry, rz))
        X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        T = np.eye(4)
        T[:3, :3] = Z @ Y @ X
        T[:3, 3] = (x, y, z)
        self.M = self.M @ T
        return self

    def pop(self):
        self.M = self.stack.pop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.pop()

    def at(self, p):
        return self.M[:3, :3] @ np.asarray(p, float) + self.M[:3, 3]

    # --- facce
    def panel(self, o, u, v, polys, layer, tint=W, solid=None, visible=True, off=(0, 0), dens=1.0, turn=False):
        """Superficie piana: o origine, u e v versori; polys = liste di punti (s, t) nel piano.
        La normale e' u x v."""
        o, u, v = (np.asarray(k, float) for k in (o, u, v))
        solid = self.solid if solid is None else solid
        if self.fantasma: visible = False
        if not visible and not solid: return
        li, size = LAYERS[layer]
        allp = np.concatenate([np.asarray(p, float) for p in polys])
        lo, hi = allp.min(0), allp.max(0)
        ci = -1
        if visible:
            ci = len(self.charts)
            self.charts.append((hi[0] - lo[0], hi[1] - lo[1], self.dens * dens))
        for p in polys:
            p = np.asarray(p, float)
            w = o + p[:, :1] * u + p[:, 1:] * v
            w = w @ self.M[:3, :3].T + self.M[:3, 3]
            q = (p + off) / size
            if turn:
                q = q[:, ::-1]
            for i in range(len(p)):
                self.P.append(w[i]); self.UV.append(q[i]); self.LUV.append(p[i] - lo)
                self.LAY.append(li); self.TIN.append(tint); self.CH.append(ci)
            for i in range(1, len(p) - 1):
                self.IDX.append((self.n, self.n + i, self.n + i + 1))
                self.flag.append((1 if visible else 0) | (2 if solid else 0))
            self.n += len(p)

    def quad(self, a, b, c, d, layer, tint=W, **k):
        """Quadrilatero piano a-b-c-d in senso antiorario visto da davanti."""
        a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
        u = b - a
        L = np.linalg.norm(u); u = u / L
        n = np.cross(u, c - a); n /= np.linalg.norm(n)
        v = np.cross(n, u)
        f = lambda p: ((p - a) @ u, (p - a) @ v)
        self.panel(a, u, v, [[f(a), f(b), f(c), f(d)]], layer, tint, **k)

    def tri(self, a, b, c, layer, tint=W, **k):
        a, b, c = (np.asarray(p, float) for p in (a, b, c))
        u = b - a; u = u / np.linalg.norm(u)
        n = np.cross(u, c - a); n /= np.linalg.norm(n)
        v = np.cross(n, u)
        f = lambda p: ((p - a) @ u, (p - a) @ v)
        self.panel(a, u, v, [[f(a), f(b), f(c)]], layer, tint, **k)

    def box(self, x0, x1, y0, y1, z0, z1, layer, tint=W, skip='b', top=None, ttint=None, turn=False, **k):
        """Scatola; skip = facce da non fare tra n s e w t b."""
        r = lambda a, b: [[(0, 0), (a, 0), (a, b), (0, b)]]
        X, Y, Z = x1 - x0, y1 - y0, z1 - z0
        k.setdefault('turn', turn)
        if 's' not in skip: self.panel((x0, y0, z0), (1, 0, 0), (0, 0, 1), r(X, Z), layer, tint, **k)
        if 'n' not in skip: self.panel((x1, y1, z0), (-1, 0, 0), (0, 0, 1), r(X, Z), layer, tint, **k)
        if 'e' not in skip: self.panel((x1, y0, z0), (0, 1, 0), (0, 0, 1), r(Y, Z), layer, tint, **k)
        if 'w' not in skip: self.panel((x0, y1, z0), (0, -1, 0), (0, 0, 1), r(Y, Z), layer, tint, **k)
        if 't' not in skip: self.panel((x0, y0, z1), (1, 0, 0), (0, 1, 0), r(X, Y), top or layer, ttint or tint, **k)
        if 'b' not in skip: self.panel((x0, y1, z0), (1, 0, 0), (0, -1, 0), r(X, Y), layer, tint, **k)

    def cyl(self, x, y, z0, z1, r, layer, tint=W, n=12, r1=None, cap=True, axis='z', bottom=False, **k):
        """Cilindro o tronco di cono lungo l'asse dato, con base in (x, y, z0) e lunghezza z1 - z0."""
        r1 = r if r1 is None else r1
        h = z1 - z0
        rot = {'z': {}, 'x': dict(ry=90), 'y': dict(rx=-90)}[axis]
        with self.push(x, y, z0, **rot):
            a = [2 * math.pi * i / n for i in range(n + 1)]
            for i in range(n):
                p, q = a[i], a[i + 1]
                A, B_ = (math.cos(p) * r, math.sin(p) * r, 0), (math.cos(q) * r, math.sin(q) * r, 0)
                C, D = (math.cos(q) * r1, math.sin(q) * r1, h), (math.cos(p) * r1, math.sin(p) * r1, h)
                self.quad(A, B_, C, D, layer, tint, off=(i * 2 * math.pi * r / n, 0), **k)
            if cap:
                self.panel((0, 0, h), (1, 0, 0), (0, 1, 0), [[(math.cos(t) * r1, math.sin(t) * r1) for t in a[:-1]]], layer, tint, **k)
            if bottom:
                self.panel((0, 0, 0), (1, 0, 0), (0, -1, 0), [[(math.cos(t) * r, math.sin(t) * r) for t in a[:-1]]], layer, tint, **k)

    def extrude(self, prof, x0, x1, layer, tint=W, caps=True, **k):
        """Profilo (y, z) antiorario visto da +x, estruso da x0 a x1."""
        n = len(prof)
        for i in range(n):
            (y0, z0), (y1, z1) = prof[i], prof[(i + 1) % n]
            self.quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z1), (x1, y1, z1), layer, tint, **k)
        if caps:
            self.panel((x1, 0, 0), (0, 1, 0), (0, 0, 1), [prof], layer, tint, **k)
            self.panel((x0, 0, 0), (0, -1, 0), (0, 0, 1), [[(-y, z) for y, z in reversed(prof)]], layer, tint, **k)

    # --- edilizia
    def wall(self, a, b, z0, z1, t=0.22, ops=(), out='plaster', inn='plaster', tout=W, tin=W, caps='', trim=True, ttrim=(.9, .88, .84), sill=True, dado=None):
        """Parete da a a b (asse), esterno a destra di a->b. ops = [(s0, s1, h0, h1)] relative a z0, misurate lungo a->b."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        nr = np.array([d[1], -d[0]])  # normale verso l'esterno
        H = z1 - z0
        ops = sorted(ops)
        R = []
        s = 0.0
        for o in ops:
            if o[0] > s + 1e-6: R.append((s, o[0], 0, H))
            if o[2] > 1e-6: R.append((o[0], o[1], 0, o[2]))
            if o[3] < H - 1e-6: R.append((o[0], o[1], o[3], H))
            s = o[1]
        if s < L - 1e-6: R.append((s, L, 0, H))
        d3, up = np.array([*d, 0.0]), np.array([0, 0, 1.0])
        oo = np.array([*(a + nr * t / 2), z0])
        ii = np.array([*(b - nr * t / 2), z0])
        sq = lambda r: [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
        self.panel(oo, d3, up, [sq(r) for r in R], out, tout, off=(0, z0))
        self.panel(ii, -d3, up, [sq((L - r[1], L - r[0], r[2], r[3])) for r in R], inn, tin, off=(0, z0))
        n3 = np.array([*nr, 0.0])
        w = self.dens
        for s0, s1, h0, h1 in ops:
            p = lambda s, k, h: np.array([*(a + d * s + nr * k), z0 + h])
            e = t / 2; v = dict(visible=not trim)      # con la cornice le spallette le riveste lei: due facce sovrapposte si annerirebbero a vicenda nella cottura
            self.quad(p(s0, -e, h0), p(s0, e, h0), p(s0, e, h1), p(s0, -e, h1), out, tout, **v)
            self.quad(p(s1, e, h0), p(s1, -e, h0), p(s1, -e, h1), p(s1, e, h1), out, tout, **v)
            if h1 < H - 1e-6: self.quad(p(s0, e, h1), p(s1, e, h1), p(s1, -e, h1), p(s0, -e, h1), out, tout, **v)      # senza architrave se il varco continua nel muro sopra
            if h0 > 0.02:
                self.quad(p(s0, -e, h0), p(s1, -e, h0), p(s1, e, h0), p(s0, e, h0), out, tout, visible=not (trim and sill and h0 > .3))
            if trim:
                self._frame(a, d, nr, z0, s0, s1, h0, h1, t, ttrim, sill and h0 > 0.3)
        for c in caps:
            if c == 't':      # la testa del muro si interrompe dove un varco arriva fino in cima
                e = [0.0] + [q for o in ops if o[3] >= H - 1e-6 for q in o[:2]] + [L]
                self.panel(oo + up * H, d3, -n3, [[(p, 0), (q, 0), (q, t), (p, t)] for p, q in zip(e[::2], e[1::2]) if q - p > 1e-4], out, tout)
            if c == 'a': self.quad([*(a - nr * t / 2), z0], [*(a + nr * t / 2), z0], [*(a + nr * t / 2), z1], [*(a - nr * t / 2), z1], out, tout)
            if c == 'b': self.quad([*(b + nr * t / 2), z0], [*(b - nr * t / 2), z0], [*(b - nr * t / 2), z1], [*(b + nr * t / 2), z1], out, tout)

    def _frame(self, a, d, nr, z0, s0, s1, h0, h1, t, tint, sill):
        """Cornice attorno all'apertura, senza collisione: fuori, nello spessore del muro e dentro. Alle porte esterne anche la soglia."""
        ang = math.degrees(math.atan2(d[1], d[0]))
        with self.push(a[0], a[1], z0, rz=ang):
            f, g = 0.09, 0.035
            y0, y1 = -t / 2 - g, t / 2 + 0.02
            k = dict(solid=False, dens=0.75); q = dict(solid=False, dens=0.4)
            self.box(s0 - f, s0, y0, y1, h0, h1 + f, 'wood', tint, skip='wtb', **k)
            self.box(s1, s1 + f, y0, y1, h0, h1 + f, 'wood', tint, skip='etb', **k)
            self.box(s0, s1, y0, y1, h1, h1 + f, 'wood', tint, skip='tew', **k)
            for x, w_ in ((s0 - f, 1), (s1 + f, 0)):      # il fianco si vede solo dove la cornice sporge dal muro
                p = [(x, y0, h0), (x, -t / 2, h0), (x, -t / 2, h1 + f), (x, y0, h1 + f)]; self.quad(*(p[::-1] if w_ else p), 'wood', tint, **q)
            self.quad((s0 - f, y0, h1 + f), (s1 + f, y0, h1 + f), (s1 + f, -t / 2, h1 + f), (s0 - f, -t / 2, h1 + f), 'wood', tint, **q)
            if sill:
                self.box(s0 - f - .03, s1 + f + .03, y0 - .07, y1 + .02, h0 - .07, h0, 'concrete', (.95, .93, .9), skip='', **k)
            elif h0 <= .02 and t >= .16:
                self.box(s0, s1, -t / 2 - .02, t / 2 + .02, h0 - .06, h0 + .048, 'concrete', (.92, .90, .86), skip='bew', **k)

    def slab(self, x0, x1, y0, y1, z, t, top, bot, ttop=W, tbot=W, hole=None, sides=False, side='concrete'):
        """Solaio con faccia superiore a quota z e un eventuale foro rettangolare."""
        def rects(f):
            if not hole: return [[(0, 0), (x1 - x0, 0), (x1 - x0, y1 - y0), (0, y1 - y0)]]
            hx0, hx1, hy0, hy1 = hole
            q = [(x0, x1, y0, hy0), (x0, x1, hy1, y1), (x0, hx0, hy0, hy1), (hx1, x1, hy0, hy1)]
            return [[(a - x0, c - y0), (b - x0, c - y0), (b - x0, e - y0), (a - x0, e - y0)] for a, b, c, e in q if b - a > 1e-4 and e - c > 1e-4]
        R = rects(0)
        self.panel((x0, y0, z), (1, 0, 0), (0, 1, 0), R, top, ttop, off=(x0, y0))
        D = y1 - y0
        self.panel((x0, y1, z - t), (1, 0, 0), (0, -1, 0), [[(p[0], D - p[1]) for p in reversed(r)] for r in R], bot, tbot)
        if hole:
            a, b, c, e = hole
            for p, q in (((a, c), (a, e)), ((a, e), (b, e)), ((b, e), (b, c)), ((b, c), (a, c))):
                self.quad((*p, z - t), (*q, z - t), (*q, z), (*p, z), side)
        if sides:
            for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                self.quad((*p, z - t), (*q, z - t), (*q, z), (*p, z), side)

    def stairs(self, x, y, z, rz, w, run, rise, n=None, layer='concrete', tint=W, side='concrete', stint=W, closed=True):
        """Rampa in avanti (+x locale) con partenza in (x, y) sul fianco destro; larga w verso +y."""
        n = n or max(4, round(rise / 0.19))
        r, h = run / n, rise / n
        with self.push(x, y, z, rz=rz):
            for i in range(n):
                self.panel((i * r, w, i * h), (0, -1, 0), (0, 0, 1), [[(0, 0), (w, 0), (w, h), (0, h)]], side, stint, solid=False, dens=0.7)
                self.panel((i * r, 0, (i + 1) * h), (1, 0, 0), (0, 1, 0), [[(0, 0), (r, 0), (r, w), (0, w)]], layer, tint, solid=False, dens=0.8, off=(0, i * .3))
            pr = [(0, 0)]
            for i in range(n):
                pr += [(i * r, (i + 1) * h), ((i + 1) * r, (i + 1) * h)]
            th = 0.0 if closed else 0.22
            low = [(run, 0)] if closed else [(run, rise - h - th), (r, -0.0)]
            # fianchi: strisce verticali sotto ogni gradino
            base = lambda s: 0.0 if closed else max(0.0, s / run * rise - 0.30)
            L_ = [[(i * r, base(i * r)), ((i + 1) * r, base((i + 1) * r)), ((i + 1) * r, (i + 1) * h), (i * r, (i + 1) * h)] for i in range(n)]
            self.panel((0, 0, 0), (1, 0, 0), (0, 0, 1), L_, side, stint, solid=False)
            self.panel((run, w, 0), (-1, 0, 0), (0, 0, 1), [[(run - p[0], p[1]) for p in reversed(q)] for q in L_], side, stint, solid=False)
            if closed:
                self.panel((run, 0, 0), (0, 1, 0), (0, 0, 1), [[(0, 0), (w, 0), (w, rise), (0, rise)]], side, stint)
            else:
                k = 0.30 * run / rise
                self.quad((k, w, 0), (run, w, rise - 0.30), (run, 0, rise - 0.30), (k, 0, 0), side, stint)
            # collisione: piano inclinato e fianchi
            self.quad((-0.02, 0, 0), (run, 0, rise), (run, w, rise), (-0.02, w, 0), layer, visible=False, solid=True)
            if closed:
                self.tri((0, 0, 0), (run, 0, 0), (run, 0, rise), side, visible=False, solid=True)
                self.tri((run, w, 0), (0, w, 0), (run, w, rise), side, visible=False, solid=True)
            # nodi di navigazione
            i0 = self.node(-0.45, w / 2, 0, 'stair')
            m = self.node(run / 2, w / 2, rise / 2, 'stair')
            i1 = self.node(run + 0.45, w / 2, rise, 'stair')
            self.links += [(i0, m), (m, i1)]
        return i0, i1

    def rail(self, pts, z, h=1.0, layer='metal', tint=(.15, .16, .17), solid=True, post=1.4):
        """Ringhiera: corrimano, traverso e montanti; collisione con un pannello invisibile."""
        for a, b in zip(pts, pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            L = np.linalg.norm(b - a)
            with self.push(a[0], a[1], z, rz=math.degrees(math.atan2(*(b - a)[::-1]))):
                k = dict(solid=False, dens=0.35)
                self.box(0, L, -.03, .03, h - .06, h, layer, tint, skip='ew', **k)
                self.box(0, L, -.015, .015, h * .5 - .02, h * .5 + .02, layer, tint, skip='ew', **k)
                m = max(1, round(L / post))
                for i in range(m + 1):
                    s = L * i / m
                    self.box(s - .025, s + .025, -.025, .025, 0, h - .06, layer, tint, skip='bt', **k)
                if solid:
                    self.quad((0, 0, 0), (L, 0, 0), (L, 0, h), (0, 0, h), layer, visible=False, solid=True)

    def node(self, x, y, z, kind='room'):
        p = self.at((x, y, z))
        self.nodes.append((*p, kind))
        return len(self.nodes) - 1

    def spot(self, x, y, z, rare=0):
        """Punto dove puo' comparire bottino."""
        self.loot.append((*self.at((x, y, z)), rare))

    # --- uscita
    def arrays(self):
        return dict(P=np.array(self.P, np.float32), UV=np.array(self.UV, np.float32), LUV=np.array(self.LUV, np.float32), LAY=np.array(self.LAY, np.int32),
                    TIN=np.array(self.TIN, np.float32), CH=np.array(self.CH, np.int32), IDX=np.array(self.IDX, np.int32), FLAG=np.array(self.flag, np.int32),
                    CHARTS=np.array(self.charts, np.float32))


def pack(charts, size, density, pad=2, height=None):
    """Impacca i riquadri nell'atlante a scaffali. Ritorna (origine, scala) in texel, oppure None se non ci stanno."""
    height = height or size
    wh = charts[:, :2] * density * charts[:, 2:3]
    wh = np.maximum(np.ceil(wh), 1).astype(int) + 1
    rot = wh[:, 1] > wh[:, 0]
    s = np.where(rot[:, None], wh[:, ::-1], wh)
    order = np.lexsort((-s[:, 0], -s[:, 1]))
    pos = np.zeros((len(s), 2), int)
    x = y = pad
    shelf = 0
    # scaffali con riuso dello spazio verticale residuo
    free = []  # (x, y, larghezza, altezza)
    for i in order:
        w, h = (int(v) + pad for v in s[i])
        done = False
        for j in range(len(free) - 1, max(-1, len(free) - 60), -1):
            fx, fy, fw, fh = free[j]
            if w <= fw and h <= fh:
                pos[i] = fx, fy
                free[j] = (fx + w, fy, fw - w, h)
                if fh - h > 2: free.append((fx, fy + h, w if fw - w > 0 else fw, fh - h))
                done = True
                break
        if done: continue
        if x + w > size:
            free.append((x, y, size - x, shelf))
            x, y, shelf = pad, y + shelf, 0
        if shelf == 0: shelf = h
        if y + h > height: return None
        pos[i] = x, y
        if shelf - h > 2: free.append((x, y + h, w, shelf - h))
        x += w
    return pos, wh, rot, (y + shelf) / height
