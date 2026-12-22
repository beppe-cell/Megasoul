"""Alberi a ciuffi di foglie: pino a ombrello, cipresso, ulivo, cespuglio. Due livelli di dettaglio.

uso: python trees.py <uscita>   ->  trees.npz con, per ogni tipo t e livello l: P{t}{l}, N{t}{l}, UV{t}{l}, C{t}{l}, I{t}{l}
C = (tinta rgb, foglia 0/1). I primi triangoli sono il tronco.
"""
import sys, math
import numpy as np

CELL = {'foglia': (0, .5), 'ago': (.5, .5), 'erba': (0, 0), 'olivo': (.5, 0)}   # angolo in basso a sinistra dell'atlante


class Tree:
    def __init__(self, seed):
        self.P, self.N, self.UV, self.C, self.I = [], [], [], [], []
        self.r = np.random.default_rng(seed)

    def tube(self, pts, rad, n, col):
        base = len(self.P)
        pts = np.array(pts, float)
        for k, (p, r) in enumerate(zip(pts, rad)):
            d = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
            d /= np.linalg.norm(d)
            u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u)
            v = np.cross(d, u)
            for i in range(n + 1):
                a = 2 * math.pi * i / n
                w = u * math.cos(a) + v * math.sin(a)
                self.P.append(p + w * r); self.N.append(w); self.UV.append((i / n * 2, p[2] * .5)); self.C.append((*col, 0))
        for k in range(len(pts) - 1):
            for i in range(n):
                a, b = base + k * (n + 1) + i, base + (k + 1) * (n + 1) + i
                self.I += [(a, b, a + 1), (a + 1, b, b + 1)]

    def card(self, c, nrm, up, size, cell, center, tint, squash=1.0, soft=.55):
        c, nrm, up = (np.array(k, float) for k in (c, nrm, up))
        nrm /= np.linalg.norm(nrm)
        u = np.cross(up, nrm); u /= np.linalg.norm(u) + 1e-9
        v = np.cross(nrm, u)
        base = len(self.P)
        x0, y0 = CELL[cell]
        e = .004
        for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = c + u * s * size / 2 + v * t * size / 2 * squash
            self.P.append(p)
            q = p - center
            q = q / (np.linalg.norm(q) + 1e-9)
            q = q + np.array((0, 0, .35))
            self.N.append(q / np.linalg.norm(q))
            self.UV.append((x0 + e + (s + 1) / 2 * (.5 - 2 * e), y0 + e + (t + 1) / 2 * (.5 - 2 * e)))
            # piu' scuro verso il centro della chioma
            self.C.append((*(np.array(tint) * (soft + (1 - soft) * min(1, np.linalg.norm((p - center) / self.R)))), 1))
        self.I += [(base, base + 1, base + 2), (base, base + 2, base + 3)]

    def arrays(self):
        return np.array(self.P, np.float32), np.array(self.N, np.float32), np.array(self.UV, np.float32), np.array(self.C, np.float32), np.array(self.I, np.int32)


def fib(n, k):
    z = 1 - 2 * (k + .5) / n
    a = k * 2.39996
    r = math.sqrt(1 - z * z)
    return np.array((math.cos(a) * r, math.sin(a) * r, z))


def pine(l):
    t = Tree(3)
    bark = (.46, .33, .24)
    n = 7 if l == 0 else 4
    t.tube([(0, 0, -.5), (.05, .02, 1.5), (.22, .05, 3.6), (.30, -.05, 5.6), (.20, .0, 6.9)], [.30, .22, .18, .14, .08], n, bark)
    if l == 0:
        for a in (.4, 2.3, 4.2): t.tube([(.28, -.03, 4.8 + a * .15), (.28 + math.cos(a) * 1.1, math.sin(a) * 1.1, 6.0 + a * .1), (.28 + math.cos(a) * 1.9, math.sin(a) * 1.9, 6.7)], [.09, .065, .03], 4, bark)
    c = np.array((.2, 0, 6.7)); t.R = np.array((3.0, 3.0, 1.35))
    m = 34 if l == 0 else 11
    for k in range(m):
        d = fib(m, k)
        if d[2] < -.45: d[2] = -.45
        p = c + d * t.R * (.70 if l == 0 else .55)
        nn = d * (1, 1, 1.6) + t.r.normal(0, .35, 3)
        t.card(p, nn, (0, 0, 1) if abs(d[2]) < .8 else (1, 0, 0), t.r.uniform(2.0, 2.7) if l == 0 else 3.7, 'ago', c, (1.25, 1.35, .95), .85)
    return t.arrays()


def cypress(l):
    t = Tree(5)
    t.tube([(0, 0, -.4), (0, .01, 1.4)], [.15, .11], 6 if l == 0 else 4, (.42, .33, .26))
    c = np.array((0, 0, 4.4)); t.R = np.array((.95, .95, 4.0))
    m = 30 if l == 0 else 8
    for k in range(m):
        f = (k + .5) / m
        z = .5 + f * 7.6
        r = 1.0 * math.sin(math.pi * min(1, (f * .86 + .14))) ** .75 * (1 - f * .25)
        a = k * 2.39996
        d = np.array((math.cos(a), math.sin(a), .15))
        t.card((d[0] * r * .42, d[1] * r * .42, z), d + t.r.normal(0, .22, 3), (0, 0, 1), (r * 1.7 + .45) if l == 0 else r * 2.3 + .5, 'ago', c, (.95, 1.08, .85), 1.45 if l == 0 else 2.0, .7)
    t.card((0, 0, 8.4), (1, .2, 0), (0, 0, 1), .8, 'ago', c, (1, 1.12, .9), 1.6)
    return t.arrays()


def olive(l):
    t = Tree(8)
    b = (.50, .45, .38)
    n = 7 if l == 0 else 4
    t.tube([(0, 0, -.4), (.06, .04, .5), (-.05, .02, 1.15)], [.34, .24, .22], n, b)
    if l == 0:
        for a in (.3, 1.9, 3.5, 5.0): t.tube([(-.05, .02, 1.0), (math.cos(a) * .55, math.sin(a) * .55, 1.75), (math.cos(a) * 1.0, math.sin(a) * 1.0, 2.6)], [.15, .09, .04], 4, b)
    c = np.array((0, 0, 2.95)); t.R = np.array((1.9, 1.9, 1.3))
    m = 30 if l == 0 else 9
    for k in range(m):
        d = fib(m, k)
        p = c + d * t.R * (.66 if l == 0 else .5)
        t.card(p, d + t.r.normal(0, .35, 3), (0, 0, 1) if abs(d[2]) < .8 else (1, 0, 0), t.r.uniform(1.35, 1.85) if l == 0 else 2.6, 'olivo', c, (1.0, 1.02, .92))
    return t.arrays()


def bush(l):
    t = Tree(11)
    c = np.array((0, 0, .45)); t.R = np.array((.85, .85, .7))
    m = 13 if l == 0 else 5
    for k in range(m):
        d = fib(m, k)
        d[2] = abs(d[2]) * .8 if d[2] < 0 else d[2]
        p = c + d * t.R * .48
        t.card(p, d * (1, 1, .7) + t.r.normal(0, .3, 3), (0, 0, 1) if abs(d[2]) < .8 else (1, 0, 0), t.r.uniform(.95, 1.35) if l == 0 else 1.6, 'foglia', c, (.95, .95, .85))
    return t.arrays()


if __name__ == '__main__':
    out = {}
    for i, f in enumerate((pine, cypress, olive, bush)):
        for l in (0, 1):
            for k, v in zip(('P', 'N', 'UV', 'C', 'I'), f(l)): out[f'{k}{i}{l}'] = v
            print(f.__name__, l, 'tri', len(out[f'I{i}{l}']))
    np.savez(sys.argv[1] + '/trees.npz', **out)
