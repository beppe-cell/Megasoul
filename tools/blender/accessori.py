"""Accessori del negozio: pezzi rigidi appesi a un osso del soldato (testa o busto) o all'arma, colore per vertice.

uso: python accessori.py <soldato.json> <uscita.bin> [anteprima.png] [nomi...]
Assi di Blender: x destra, y avanti, z su, metri, soldato a riposo. Il colore porta nel quarto canale la finitura:
0 = brilla da solo, 0..0,5 = metallo, 0,5..1 = tutto il resto; dentro ogni meta' cresce la ruvidita'.
"""
import sys, json, struct, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PI = math.pi
def met(r): return max(.02, r * .5)
def opa(r): return .5 + r * .5
LUCE = 0.
def hx(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Pezzo:
    """Accumula parti: ognuna con vertici, facce, colore, finitura e angolo oltre cui lo spigolo resta vivo."""
    def __init__(s): s.p = []
    def agg(s, V, F, c, a=opa(.7), ang=40, spec=False):
        V = np.array(V, float); c = hx(c) if isinstance(c, str) else np.array(c); s.p.append((V, [tuple(f) for f in F], c, a, ang))
        if spec: s.p.append((V * [-1, 1, 1], [tuple(reversed(f)) for f in F], c, a, ang))
        return s
    # solido di rotazione a sezione ellittica: profilo [(raggio, z)], centro, mezzi assi
    def giro(s, pr, c, a=opa(.7), n=24, o=(0, 0, 0), sx=1, sy=1, M=None, ang=40, da=0, fa=2 * PI, spec=False, onda=None, dentro=False):
        V, F = [], []; pieno = abs(fa - da - 2 * PI) < 1e-6; m = n if pieno else n + 1
        for j, (r, z) in enumerate(pr):
            for i in range(m):
                t = da + (fa - da) * i / n; q = onda(t, j) if onda else (1, 0); V.append((o[0] + math.sin(t) * r * sx * q[0], o[1] + math.cos(t) * r * sy * q[0], o[2] + z + q[1]))
        for j in range(len(pr) - 1):
            for i in range(n if pieno else n): k = (i + 1) % m if pieno else i + 1; F.append((j * m + i, j * m + k, (j + 1) * m + k, (j + 1) * m + i))
        V = tras(V, M); return s.agg(V, verso(V, F, dentro), c, a, ang, spec)
    def sfera(s, o, r, c, a=opa(.7), n=16, k=10, M=None, spec=False, taglio=(0, 1)):
        r = (r, r, r) if np.isscalar(r) else r; pr = [(math.sin(PI * (taglio[0] + (taglio[1] - taglio[0]) * j / k)), math.cos(PI * (taglio[0] + (taglio[1] - taglio[0]) * j / k)) * r[2]) for j in range(k + 1)]
        return s.giro(pr, c, a, n, (0, 0, 0), r[0], r[1], M=Matrix.Translation(o) @ (M or Matrix()), spec=spec)
    # tubo lungo un percorso, raggio che cambia, sezione schiacciabile
    def tubo(s, P, R, c, a=opa(.7), n=10, tappi=True, ang=40, piatto=1., su=(0, 0, 1), spec=False):
        P = [Vector(p) for p in P]; R = [R] * len(P) if np.isscalar(R) else R; V, F = [], []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = Vector(su); u = (u - d * u.dot(d)); u = u.normalized() if u.length > 1e-3 else d.orthogonal().normalized(); v = d.cross(u)
            for k in range(n): t = 2 * PI * k / n; V.append(p + (v * math.cos(t) + u * math.sin(t) * piatto) * R[i])
        for i in range(len(P) - 1):
            for k in range(n): q = (k + 1) % n; F.append((i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k))
        if tappi: F += [tuple(reversed(range(n))), tuple(range((len(P) - 1) * n, len(P) * n))]
        return s.agg(V, verso(V, F), c, a, ang, spec)
    # scatola smussata
    def cassa(s, o, d, c, a=opa(.7), b=.004, M=None, seg=1, spec=False, ang=40):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*d, 1)))
        if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, affect='EDGES', profile=.6)
        V = [Matrix.Translation(o) @ (M or Matrix()) @ v.co for v in bm.verts]; bm.verts.index_update(); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return s.agg(V, F, c, a, ang, spec)
    # sagoma piana con spessore: contorno [(x, z)] antiorario visto da +y
    def lastra(s, C, sp, c, a=opa(.7), M=None, b=0, spec=False, ang=35, curva=None):
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, 0, z)) for x, z in C]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, sp, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if b: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=b, segments=1, affect='EDGES')
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4]); bm.verts.index_update(); V = [v.co.copy() for v in bm.verts]
        if curva: V = [Vector(curva(v)) for v in V]
        F = [tuple(v.index for v in q.verts) for q in bm.faces]; bm.free(); return s.agg(tras(V, M), F, c, a, ang, spec)


def tras(V, M): return [M @ Vector(v) for v in V] if M else V
def verso(V, F, dentro=False):     # facce verso fuori, anche se la superficie e' aperta: conta il volume visto dal centro
    P = np.array([tuple(v) for v in V]); P = P - P.mean(0); v = sum(np.dot(P[f[0]], np.cross(P[f[i]], P[f[i + 1]])) for f in F for i in range(1, len(f) - 1)); return [tuple(reversed(f)) for f in F] if (v < 0) != dentro else F
def rx(a): return Matrix.Rotation(a, 4, 'X')
def ry(a): return Matrix.Rotation(a, 4, 'Y')
def rz(a): return Matrix.Rotation(a, 4, 'Z')
def T(*v): return Matrix.Translation(v)

CY = .037                       # centro della testa in avanti
def cupola(s, c, a, k=1., z0=1.69, h=.092, n=24, top=.0, piega=0):   # calotta che copre il cranio, aderente
    pr = [(1.0, 0), (1.0, .018), (.985, .036), (.93, .056), (.80, .074), (.58, .087), (.30, .0945), (.0, .097)]
    return s.giro([(r, z / .097 * (h + top)) for r, z in pr], c, a, n, (0, CY, z0), .087 * k, .113 * k)
def fascia(s, c, a, z, h, k=1.03, n=24, sp=.003): return s.giro([(k, 0), (k + .03, .1 * h), (k + .03, .9 * h), (k, h)], c, a, n, (0, CY, z), .087, .113)
def capelli(s, c):        # taglio corto: attaccatura alta sulla fronte, bassa su tempie e nuca, ciocche fini
    pr = [(.965, -.012), (.985, .002), (.985, .020), (.965, .040), (.90, .059), (.77, .077), (.55, .089), (.28, .0955), (0, .098)]; q = (1, .80, .52, .28, .12, .04, 0, 0, 0)
    on = lambda t, j: (1 + .013 * math.sin(t * 29 + j * 1.9) * (0 < j < 8), .036 * max(0, math.cos(t)) ** 1.2 * q[j] + .0016 * math.sin(t * 19 + j)); return s.giro([(r, z * .93) for r, z in pr], c, opa(.8), 60, (0, CY + .001, 1.678), .0805, .1065, onda=on)
def laccio(s, z, dz, cy, rx_, ry_, a0, r=.0042):     # elastico attorno alla nuca, aderente
    return s.tubo([(rx_ * math.sin(q), cy + ry_ * math.cos(q), z + dz * (1 - math.cos(q)) * .5) for q in np.linspace(a0, 2 * PI - a0, 25)], r, '15171a', opa(.8), 6, su=(0, 0, 1), piatto=2)


A = {}
def acc(osso, tipo):
    def d(f): A[f.__name__] = (osso, tipo, f); return f
    return d

# ---------- testa
@acc('head', 't')
def giungla(s):      # cappello a falda morbida
    c, d = '59613c', '474d30'; cupola(s, c, opa(.92), 1.0, 1.70, .078)
    on = lambda t, j: (1, (.010 * math.cos(2 * t) - .012 * math.cos(t) ** 2 + .004 * math.sin(5 * t)) * (0, .35, 1, 1, .35, 0)[j])
    s.giro([(1.0, .000), (1.28, -.004), (1.62, -.016), (1.625, -.021), (1.28, -.011), (.98, -.008)], c, opa(.92), 32, (0, CY, 1.708), .085, .110, onda=on); fascia(s, d, opa(.9), 1.706, .020, 1.005)
    for k in range(9): t = k / 9 * 2 * PI + .3; s.cassa((math.sin(t) * .0905, CY + math.cos(t) * .117, 1.716), (.010, .004, .024), '3d4329', opa(.9), .001, rz(-t))
@acc('head', 't')
def mandriano(s):    # cappello da mandriano
    c = '7a5230'; on = lambda t, j: (1, .042 * abs(math.sin(t)) ** 2.2 * (0, .15, .55, 1, 1, .55, .15, 0)[j] - .010 * math.cos(t) ** 2 * (0, .2, .6, 1, 1, .6, .2, 0)[j])
    s.giro([(1.0, .004), (1.25, .000), (1.60, -.002), (1.98, .002), (1.985, -.002), (1.60, -.007), (1.25, -.005), (.98, -.004)], c, opa(.85), 36, (0, CY, 1.705), .087, .108, onda=on)
    pr = [(1.03, 0), (1.03, .03), (.99, .07), (.93, .098), (.84, .112), (.62, .112), (.30, .098), (0, .090)]
    def pz(t, j): k = (0, .01, .05, .11, .14, .10, .04, 0)[j]; return (1 - k * abs(math.sin(t)) ** 1.6 * (.75 + .35 * math.cos(t)), (0, 0, 0, .004, .008, .010, .004, 0)[j] * math.cos(2 * t))
    s.giro(pr, c, opa(.85), 32, (0, CY, 1.703), .087, .113, onda=pz); fascia(s, '2a1a10', opa(.45), 1.706, .020, 1.04); s.cassa((-.0945, CY + .01, 1.717), (.004, .018, .020), 'c9a14a', met(.3), .001)
@acc('head', 't')
def cilindro(s):
    c = '17171b'; on = lambda t, j: (1, .016 * math.sin(t) ** 2 * (0, .5, 1, 1, .5, 0)[j])
    s.giro([(1.0, .003), (1.22, .000), (1.50, .000), (1.505, -.005), (1.22, -.006), (.98, -.003)], c, opa(.38), 32, (0, CY, 1.705), .087, .108, onda=on)
    s.giro([(1.03, 0), (1.0, .06), (1.0, .11), (1.09, .172), (1.10, .178), (1.07, .182), (0, .183)], c, opa(.34), 32, (0, CY, 1.703), .087, .112); s.giro([(1.05, 0), (1.045, .034)], '8f1d24', opa(.4), 32, (0, CY, 1.7055), .087, .112)
@acc('head', 't')
def corona(s):
    capelli(s, '3a2415'); n = 10; m = n * 6; V, F = [], []
    for j, (r, z) in enumerate([(1.0, 0), (1.045, 0), (1.045, 1), (1.0, 1)]):
        for i in range(m): t = 2 * PI * i / m; u = abs((i / 6) % 1 - .5) * 2; h = .026 + .036 * max(0, u * 1.15 - .15) ** 1.4; V.append((math.sin(t) * .094 * r, CY + math.cos(t) * .120 * r, 1.712 + z * h))
    for j in range(4):
        for i in range(m): k = (i + 1) % m; q = (j + 1) % 4; F.append((j * m + i, j * m + k, q * m + k, q * m + i))
    s.agg(V, F, 'f0b93a', met(.22), 30); s.giro([(1.055, 0), (1.075, .003), (1.055, .006)], 'ffd77a', met(.2), 40, (0, CY, 1.713), .094, .120)
    for i in range(n):
        t = 2 * PI * i / n; s.sfera((math.sin(t) * .0975, CY + math.cos(t) * .1245, 1.728), (.0065, .0065, .0085), ('c81e34', '1e5fd0', '18a05a')[i % 3], opa(.08), 8, 6); s.sfera((math.sin(t) * .096, CY + math.cos(t) * .1225, 1.777), .0062, 'fff0c8', opa(.2), 8, 6)
@acc('head', 't')
def corna(s):        # elmo con le corna
    pr = [(1.10, -.028), (1.12, -.012), (1.10, .014), (1.05, .044), (.93, .070), (.70, .092), (.36, .105), (0, .110)]; s.giro(pr, '8d9297', met(.42), 28, (0, CY, 1.70), .087, .113); s.giro([(1.13, -.032), (1.18, -.028), (1.18, -.008), (1.13, -.004)], 'a87832', met(.35), 28, (0, CY, 1.70), .087, .113)
    s.tubo([(0, CY + .132 * math.cos(q), 1.70 + .118 * math.sin(q)) for q in np.linspace(.0, PI, 13)], .0085, 'a87832', met(.35), 8, su=(1, 0, 0), piatto=1.5); s.lastra([(-.011, 1.625), (.011, 1.625), (.013, 1.695), (-.013, 1.695)], .006, 'a87832', met(.35), T(0, CY + .135, 0), .0015)
    for k in range(12): t = 2 * PI * (k + .5) / 12; s.sfera((math.sin(t) * .103, CY + math.cos(t) * .133, 1.682), .0045, 'd9b36a', met(.3), 6, 4)
    P = [(.088, CY, 1.722), (.120, CY + .004, 1.730), (.152, CY + .010, 1.748), (.172, CY + .018, 1.782), (.176, CY + .026, 1.822), (.166, CY + .032, 1.862)]; s.tubo(P, [.026, .0245, .0215, .0165, .010, .0015], 'e6dcc0', opa(.45), 12, spec=True); s.tubo([(.092, CY, 1.723), (.104, CY + .001, 1.7255)], [.030, .028], 'a87832', met(.35), 14, spec=True)
@acc('head', 't')
def cresta(s):       # punk
    capelli(s, '1c1614'); r = np.random.default_rng(4)
    for i in range(13):
        q = i / 12; an = -.62 + 2.85 * q; o = Vector((0, CY + math.cos(an) * .100, 1.69 + math.sin(an) * .084)); d = Vector((0, math.cos(an) * .9 + .1, math.sin(an) + .25)).normalized() if an > 0 else Vector((0, 1, .55)).normalized()
        if an < .12: continue
        L = .040 + .062 * math.sin(PI * min(1, (q - .2) / .8 + .12)) ** .7
        for k in (0, 1): e = d.copy(); e.x = (k - .5) * .16; e.y += r.normal() * .10; e.normalize(); s.tubo([o - d * .012, o + e * L * .45, o + e * L], [.0155, .0115, .001], ('e0218a', 'ff5fb0')[(i + k) % 2], opa(.5), 6, su=(1, 0, 0), piatto=.55)
@acc('head', 't')
def corti(s):        # capelli corti: calotta con ciocche leggere
    capelli(s, '2e1d13')
@acc('head', 't')
def gatto(s):        # cuffia di lana con cuffie e orecchie
    cupola(s, '2b2e36', opa(.95), 1.03, 1.692, .097); fascia(s, '23262d', opa(.95), 1.690, .026, 1.025)
    s.tubo([(.112 * math.cos(q), .030, 1.655 + .146 * math.sin(q)) for q in np.linspace(0, PI, 17)], .0085, 'f4a6c6', opa(.35), 8, su=(0, 1, 0), piatto=1.9)
    for m in (1, -1):
        M = T(m * .098, .030, 1.650) @ ry(m * PI / 2); s.giro([(0, 0), (.031, 0), (.034, .003), (.034, .020), (.030, .026), (.021, .028), (0, .0285)], 'f4a6c6', opa(.35), 18, M=M); s.giro([(.0215, .0286), (.017, .0300), (0, .0302)], 'ffd9ea', LUCE, 18, M=M); s.giro([(.030, -.010), (.033, -.006), (.031, .001)], '1d1f24', opa(.8), 18, M=M)
        M = T(m * .060, .026, 1.785) @ ry(m * .42); s.agg(tras([(-.030, .010, 0), (.030, .010, 0), (.030, -.010, 0), (-.030, -.010, 0), (0, .002, .058), (0, -.006, .055)], M), [(1, 0, 4), (0, 3, 5, 4), (3, 2, 5), (2, 1, 4, 5), (0, 1, 2, 3)], 'f4a6c6', opa(.35), 30); s.agg(tras([(-.019, .0116, .006), (.019, .0116, .006), (0, .0052, .042)], M), [(1, 0, 2)], 'ffd9ea', LUCE, 30)
@acc('head', 't')
def paglia(s):
    c = 'd8b56a'; on = lambda t, j: (1, (.006 * math.sin(3 * t + 1) + .004 * math.sin(7 * t)) * (0, .3, .7, 1, 1, .7, .3, 0)[j]); s.giro([(1.0, .003), (1.4, -.004), (1.8, -.012), (2.25, -.022), (2.255, -.026), (1.8, -.017), (1.4, -.009), (.98, -.004)], c, opa(.95), 36, (0, CY, 1.706), .087, .107, onda=on)
    for k, (r, z) in enumerate([(1.45, -.0035), (1.72, -.0085), (2.0, -.0145)]): s.giro([(r, z), (r + .035, z + .0018), (r + .07, z - .001)], 'b98f45', opa(.95), 36, (0, CY, 1.706), .087, .107, onda=lambda t, j: (1, .004 * math.sin(3 * t + 1)))
    s.giro([(1.03, 0), (1.02, .03), (.98, .060), (.86, .078), (.5, .085), (0, .086)], c, opa(.95), 28, (0, CY, 1.703), .087, .113); s.giro([(1.055, 0), (1.045, .024)], 'b3262b', opa(.7), 28, (0, CY, 1.7065), .087, .113)

# --- teste intere: coprono anche il viso
@acc('head', 'T')
def zucca(s):
    n = 72; pr = []; o = (0, .042, 1.655)
    for j in range(17): q = PI * (.035 + .93 * j / 16); pr.append((math.sin(q) ** .82, -math.cos(q) * .128))
    on = lambda t, j: (1 - .075 * abs(math.cos(t * 5.0)) ** 6 * 1.0, 0); s.giro([(0, -.118)] + pr + [(0, .112)], 'e07818', opa(.42), n, o, .150, .158, onda=on, ang=60)
    s.tubo([(0, .042, 1.762), (.004, .040, 1.790), (.014, .034, 1.815), (.030, .028, 1.828)], [.024, .015, .013, .015], '5d6b2a', opa(.8), 8)
    def su(v): x, y, z = v; e = math.sqrt(max(0, 1 - (x / .150) ** 2 - ((z - 1.655) / .130) ** 2)); return (x, .042 + .158 * e ** .82 * .985 + .0035 + y, z)
    s.lastra([(.030, 1.672), (.086, 1.682), (.062, 1.722)], .001, 'ffb21e', LUCE, curva=su, spec=True); s.lastra([(-.014, 1.640), (.014, 1.640), (0, 1.664)], .001, 'ffb21e', LUCE, curva=su)
    D = [(-.085, 1.622), (-.060, 1.598), (-.042, 1.590), (-.040, 1.604), (-.020, 1.603), (-.018, 1.583), (.018, 1.583), (.020, 1.603), (.040, 1.604), (.042, 1.590), (.060, 1.598), (.085, 1.622), (.052, 1.618), (.050, 1.608), (.034, 1.613), (.030, 1.624), (-.030, 1.624), (-.034, 1.613), (-.050, 1.608), (-.052, 1.618)]
    for a, b in ((0, 1),): s.lastra(D, .001, 'ffb21e', LUCE, curva=su)
@acc('head', 'T')
def integrale(s):    # casco da moto
    n = 40; Z = [1.515, 1.522, 1.545, 1.575, 1.610, 1.648, 1.686, 1.722, 1.754, 1.782, 1.802, 1.812, 1.8145]; Rr = [.80, .87, .93, .97, 1.0, 1.0, .985, .945, .87, .73, .50, .25, 0]
    mento = lambda z: .020 * math.exp(-((z - 1.565) / .035) ** 2); V, F, G = [], [], []
    for j, (z, r) in enumerate(zip(Z, Rr)):
        for i in range(n): t = 2 * PI * i / n; f = max(0, math.cos(t)); V.append((math.sin(t) * .128 * r, .032 + math.cos(t) * .158 * r + mento(z) * f ** 3, z))
    for j in range(len(Z) - 1):
        for i in range(n): k = (i + 1) % n; t = 2 * PI * (i + .5) / n; t = abs(t if t < PI else t - 2 * PI); vis = 4 <= j <= 6 and t < 1.28; (G if vis else F).append((j * n + k, j * n + i, (j + 1) * n + i, (j + 1) * n + k))
    s.agg(V, [f for f in F if True], 'c21f26', opa(.10), 60); W = np.array(V); s.agg((W - [0, .032, 1.65]) * [1.012, 1.012, 1.0] + [0, .032, 1.65], G, '0b1016', opa(.03), 80)
    for x in (0,): s.giro([(1.004, 0), (1.008, .002), (1.004, .004)], '101114', opa(.5), n, (0, .032, 1.608), .128, .158)
    s.lastra([(-.030, 1.545), (.030, 1.545), (.024, 1.560), (-.024, 1.560)], .006, '101114', opa(.6), T(0, .200, 0), .001); s.sfera((.1255, .040, 1.668), (.008, .019, .019), '202227', met(.4), 12, 6, spec=True)
    arco = [(w, .032 + .1595 * math.cos(q), 1.6555 + .1605 * math.sin(q)) for w in (-.018, .018) for q in np.linspace(.62, 2.75, 16)]; s.agg(arco, verso([(x, y - .032, z - 1.60) for x, y, z in arco], [(i, i + 1, 17 + i, 16 + i) for i in range(15)]), 'f2f0ea', opa(.12), 60)
    s.giro([(.80, 0), (.72, -.006), (.70, .010)], '17181b', opa(.9), n, (0, .032, 1.515), .128, .158)
@acc('head', 'T')
def secchio(s):      # elmo fatto con un secchio
    n = 36; o = (0, .042, 1.52); pr = [(.98, 0), (1.02, .004), (.985, .010), (.955, .095), (.965, .100), (.955, .105), (.915, .215), (.935, .222), (.915, .230), (.89, .262), (.86, .270), (0, .268)]; s.giro(pr, '8f959b', met(.45), n, o, .143, .163, ang=30); s.giro([(.97, .002), (.93, .10)], '1a1b1e', opa(.9), n, o, .143, .163, dentro=True)
    f = lambda z: .042 + .163 * (.985 - .07 * (z - 1.53) / .2) + .0015
    def su(v): x, y, z = v; r = .143 * (.985 - .07 * (z - 1.53) / .2); return (x, .042 + (f(z) - .042) * math.sqrt(max(0, 1 - (x / r) ** 2)) + y, z)
    s.lastra([(.016, 1.648), (.040, 1.645), (.070, 1.650), (.070, 1.664), (.040, 1.667), (.016, 1.664)], .001, '050506', opa(.9), curva=su, spec=True)
    for k in range(5): s.lastra([(-.026 + k * .013 - .003, 1.572), (-.026 + k * .013 + .003, 1.572), (-.026 + k * .013 + .003, 1.606), (-.026 + k * .013 - .003, 1.606)], .001, '050506', opa(.9), curva=su)
    s.tubo([(.1385 * math.cos(q) * 1.02, .042 - .150 * math.sin(q) * .92 - .02, 1.752 - .11 * math.sin(q)) for q in np.linspace(0, PI, 15)], .0032, '5c6167', met(.4), 6); s.sfera((.137, .040, 1.754), .010, '5c6167', met(.4), 8, 6, spec=True)

# ---------- viso
@acc('head', 'v')
def antigas(s):
    def base(v): return v
    c = '23262a'; s.sfera((0, .082, 1.583), (.073, .083, .066), c, opa(.55), 24, 14); s.sfera((0, .078, 1.655), (.081, .075, .040), c, opa(.55), 22, 12)
    for m in (1, -1):
        M = T(m * .033, .131, 1.651) @ rz(-m * .42) @ rx(-PI / 2 - .10); s.giro([(.0265, -.006), (.028, .010), (.0255, .015), (.0225, .015), (.0215, .010)], '3b3f45', met(.45), 20, M=M); s.giro([(.0225, .011), (.016, .0132), (0, .0145)], '6b4a12', opa(.04), 20, M=M)
        M = T(m * .044, .128, 1.560) @ rz(-m * .75) @ rx(-PI / 2 - .25); s.giro([(.018, 0), (.020, .012), (.030, .014), (.031, .020), (.031, .040), (.028, .044), (0, .044)], '4b5638', opa(.5), 20, M=M); s.giro([(.022, .0445), (.020, .0465), (0, .0465)], '15171a', opa(.7), 16, M=M)
    s.giro([(.022, 0), (.024, .016), (.019, .022), (0, .022)], '3b3f45', met(.45), 18, M=T(0, .150, 1.592) @ rx(-PI / 2 - .1))
    s.sfera((0, .110, 1.622), (.042, .052, .046), c, opa(.55), 18, 12); laccio(s, 1.672, .010, .039, .0790, .1050, .75); laccio(s, 1.597, -.014, .040, .0715, .0800, .75)
@acc('head', 'v')
def hockey(s):
    V, F = [], []; nx, nz = 18, 20
    def sag(u, v): x = (u - .5) * 2; z = v; w = .083 * (1 - .32 * max(0, .45 - v) ** 1.0 * 1.6 - .10 * max(0, v - .8) * 5 * .5); a = x * 1.28; return (math.sin(a) * w * 1.04, .030 + math.cos(a) * (.128 + .012 * math.exp(-((v - .5) / .14) ** 2 - (x / .20) ** 2) - .012 * max(0, v - .7)), 1.532 + .205 * v)
    for j in range(nz + 1):
        for i in range(nx + 1): u, v = i / nx, j / nz * .742; V.append(sag(u, .5 + (v - .5) * (1 - .10 * abs(u - .5) ** 2 * 4)))
    buchi = lambda u, v: any(((u - a) / p) ** 2 + ((v - b) / q) ** 2 < 1 for a, b, p, q in ((.335, .60, .085, .060), (.665, .60, .085, .060)))
    neri = lambda u, v: any(((u - a) / .020) ** 2 + ((v - b) / .020) ** 2 < 1 for a in np.linspace(.28, .72, 5) for b in (.20, .30))
    for j in range(nz):
        for i in range(nx): u, v = (i + .5) / nx, (j + .5) / nz; F.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    s.agg(V, [tuple(reversed(f)) for f in F], 'e9e4d6', opa(.35), 60); s.agg([(x * .965, .030 + (y - .030) * .965, z) for x, y, z in V], F, '1b1a18', opa(.9), 60)
    def disco(u, v, ru, rv, c, a, d=1.006, k=12):
        P = [sag(u + ru * math.cos(t), v + rv * math.sin(t)) for t in np.linspace(0, 2 * PI, k, endpoint=False)] + [sag(u, v)]; P = [(x * d, .030 + (y - .030) * d, z) for x, y, z in P]; s.agg(P, [((i + 1) % k, i, k) for i in range(k)], c, a, 80)
    for a in (.335, .665): disco(a, .60, .090, .058, '0a0a0b', opa(.9), k=16)
    for b in (.20, .30, .40):
        for a in np.linspace(.26, .74, 5 if b < .35 else 4): disco(a, b, .017, .014, '0a0a0b', opa(.9), k=8)
    def toppa(R, c, n=5):       # macchia di colore appoggiata alla maschera: righe (u0, u1, v)
        P = [sag(u0 + (u1 - u0) * k / n, v) for u0, u1, v in R for k in range(n + 1)]; m = n + 1; s.agg([(x * 1.009, .030 + (y - .030) * 1.009, z) for x, y, z in P], [(r * m + k + 1, r * m + k, (r + 1) * m + k, (r + 1) * m + k + 1) for r in range(len(R) - 1) for k in range(n)], c, opa(.35), 80)
    toppa([(.470 - .22 * (v - .54), .530 + .22 * (v - .54), v) for v in np.linspace(.54, .738, 7)], '1d6f86')      # banda sulla fronte e due colpi di colore sulle guance
    toppa([(.80, .93, .36), (.77, .93, .40), (.74, .93, .44), (.78, .93, .465)], 'e2762a'); toppa([(.07, .20, .36), (.07, .23, .40), (.07, .26, .44), (.07, .22, .465)], 'e2762a')
    laccio(s, 1.670, .006, .038, .0800, .1055, .95, .0036)
@acc('head', 'v')
def baffi(s):
    P = [(.0005, .1455, 1.5975), (.012, .1470, 1.5985), (.026, .1420, 1.5940), (.040, .1310, 1.5890), (.053, .1160, 1.5905), (.061, .1060, 1.6000), (.0605, .1040, 1.6110), (.0545, .1060, 1.6165)]; s.tubo(P, [.0055, .0088, .0085, .0066, .0048, .0036, .0026, .0008], '2a1810', opa(.5), 9, spec=True)
@acc('head', 'v')
def cuori(s):        # occhiali a cuore
    C = [(.0, -.021)]; C = [(16 * math.sin(t) ** 3 / 16 * .0265, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17 * .0245) for t in np.linspace(0, 2 * PI, 26, endpoint=False)]; C = C[::-1]
    for m in (1, -1): M = T(m * .034, .1445, 1.655) @ rz(-m * .22); s.lastra(C, .0045, 'e3123f', opa(.25), M, .0008); s.lastra([(x * .80, z * .80) for x, z in C], .0012, '3a0612', opa(.03), M @ T(0, .0045, .0005)); s.tubo([(m * .060, .1405, 1.662), (m * .076, .118, 1.664), (m * .083, .060, 1.662), (m * .0845, .022, 1.655)], .0024, 'e3123f', opa(.25), 6)
    s.tubo([(-.010, .1500, 1.660), (0, .1535, 1.6625), (.010, .1500, 1.660)], .0024, 'e3123f', opa(.25), 6)

# ---------- schiena (il giubbotto arriva a y = -0,143)
Yb = -.150
def cinghia(s, c='2a2b26'): pass
def corpo_chitarra(s, M):
    C = []
    for t in np.linspace(0, 2 * PI, 40, endpoint=False): z = -math.cos(t); C.append((math.sin(t) * (.112 - .022 * z - .030 * math.exp(-((z - .22) / .30) ** 2) + .0), z * .165))
    C = [(-x, z) for x, z in C]; N = M @ T(0, 0, -.06); s.lastra(C, -.055, '8a3f16', opa(.22), N, .004, ang=30); s.lastra([(x * .955, z * .965) for x, z in C], -.002, 'd99a4e', opa(.18), N @ T(0, -.0545, 0), 0)
    s.giro([(.037, 0), (.034, .0015), (0, .0015)], '120c08', opa(.7), 20, M=N @ T(0, -.0565, .035) @ rx(PI / 2)); s.giro([(.046, 0), (.041, .0012), (.036, .0012)], '3a1d0c', opa(.4), 20, M=N @ T(0, -.0562, .035) @ rx(PI / 2))
    s.cassa((0, 0, 0), (.036, .016, .335), '3a2012', opa(.45), .003, N @ T(0, -.052, .275)); s.cassa((0, 0, 0), (.040, .005, .225), '17100c', opa(.4), .001, N @ T(0, -.0615, .225)); s.cassa((0, 0, 0), (.062, .014, .105), '3a2012', opa(.45), .004, N @ T(0, -.050, .485)); s.cassa((0, 0, 0), (.080, .008, .014), '17100c', opa(.5), .002, N @ T(0, -.0585, -.075))
    for k in range(9): s.cassa((0, 0, 0), (.040, .0014, .0018), 'c9c4b4', met(.3), 0, N @ T(0, -.0645, .335 - k * .026))
    for k in range(4): x = -.012 + k * .008; s.tubo([N @ Vector((x, -.0655, .44)), N @ Vector((x, -.0650, -.074))], .0008, 'd9d6cc', met(.25), 4, tappi=False)
    for k in range(6): m = 1 if k % 2 else -1; s.sfera(N @ Vector((m * .040, -.050, .455 + (k // 2) * .030)), (.008, .005, .006), 'c9a14a', met(.3), 8, 5)
@acc('chest', 'b')
def chitarra(s): corpo_chitarra(s, T(.015, Yb + .0045, 1.235) @ ry(-.62))
@acc('chest', 'b')
def katana(s):       # due spade incrociate nei foderi
    for m in (1, -1):
        M = T(0, Yb - (.007 if m > 0 else .031), 1.300) @ ry(m * .72); P = [M @ Vector((.018 * (z / .36) ** 2, 0, z)) for z in np.linspace(-.40, .19, 14)]; s.tubo(P, [.0125] * 14, '7d1219' if m > 0 else '15161a', opa(.12), 10, su=M.to_3x3() @ Vector((1, 0, 0)), piatto=1.5)
        q = M @ T(.0045, 0, .19); s.giro([(.026, 0), (.029, .002), (.029, .006), (.026, .008), (0, .008)], 'c9a14a', met(.28), 18, M=q, sx=1.15); s.giro([(.017, -.03), (.0175, -.002)], 'c9a14a', met(.28), 12, M=q, sx=1.35)
        s.tubo([q @ Vector((0, 0, z)) for z in (.008, .10, .195)], [.0135, .0122, .0135], 'e8e2d2', opa(.7), 10, su=M.to_3x3() @ Vector((1, 0, 0)), piatto=1.3)
        for k in range(8): z = .020 + k * .022; s.cassa((0, 0, 0), (.0135, .030, .0135), '1b1d22', opa(.85), .001, q @ T(0, 0, z) @ rx(PI / 4) @ Matrix.Diagonal((2.72, .60, .82, 1)))
        s.giro([(0, .203), (.015, .203), (.0165, .196), (.015, .188)], 'c9a14a', met(.28), 12, M=q, sx=1.25)
    s.tubo([(-.20, Yb + .012, 1.44), (-.08, Yb - .050, 1.345), (.08, Yb - .050, 1.255), (.20, Yb + .012, 1.16)], .011, '2a2420', opa(.8), 6, su=(0, 1, 0), piatto=.35)
@acc('chest', 'b')
def radio(s):
    s.cassa((0, Yb - .058, 1.315), (.225, .100, .300), '4e5638', opa(.75), .008); s.cassa((0, Yb - .058, 1.478), (.205, .086, .030), '2c3024', opa(.7), .004); s.cassa((0, Yb - .110, 1.300), (.190, .010, .215), '434a30', opa(.75), .003)
    for i in range(3): s.giro([(.014, 0), (.0135, .014), (.011, .017), (0, .017)], '1a1c1e', opa(.5), 14, M=T(-.055 + i * .055, Yb - .115, 1.385) @ rx(PI / 2))
    s.cassa((0, Yb - .117, 1.330), (.110, .004, .032), '0b0d0c', opa(.2), .001); s.cassa((0, Yb - .1196, 1.330), (.090, .001, .018), '62ff8a', LUCE, 0)
    for i in range(5): s.cassa((0, Yb - .117, 1.215 + i * .017), (.120, .004, .006), '22261a', opa(.8), .001)
    s.tubo([(.082, Yb - .058, 1.490), (.084, Yb - .058, 1.525)], .010, '1a1c1e', opa(.6), 10); s.tubo([(.084, Yb - .058, 1.52), (.090, Yb - .064, 1.75), (.104, Yb - .082, 1.98), (.128, Yb - .112, 2.18)], [.0042, .0034, .0026, .0018], '23262a', opa(.5), 6); s.sfera((.128, Yb - .112, 2.182), .006, 'd8432a', opa(.4), 8, 6)
    P = [(-.118, Yb - .07 - .010 * math.cos(k * .9 * PI), 1.42 - k * .0165) for k in range(12)]; s.tubo(P, .0042, '17181a', opa(.6), 6); s.cassa((-.121, Yb - .058, 1.450), (.026, .040, .062), '1c1e20', opa(.55), .006)
@acc('chest', 'b')
def spedizione(s):   # zaino grande con stuoia arrotolata
    c, d = 'a8481f', '3a3d42'; s.cassa((0, Yb - .085, 1.285), (.285, .165, .400), c, opa(.85), .045, seg=3, ang=60); s.sfera((0, Yb - .082, 1.482), (.140, .088, .052), d, opa(.85), 20, 8, taglio=(0, .62)); s.cassa((0, Yb - .180, 1.235), (.205, .052, .205), c, opa(.85), .022, seg=2, ang=60); s.cassa((0, Yb - .200, 1.325), (.200, .020, .030), d, opa(.85), .008, seg=2)
    s.cassa((.158, Yb - .080, 1.215), (.050, .110, .170), d, opa(.85), .020, seg=2, spec=True, ang=60); s.tubo([(-.205, Yb - .085, 1.555), (.205, Yb - .085, 1.555)], .052, '2f6f73', opa(.95), 16)
    for m in (1, -1):
        V = [(m * (.2055 + .001), Yb - .085 + math.cos(t) * .052 * (1 - k * .16), 1.555 + math.sin(t) * .052 * (1 - k * .16)) for k in range(6) for t in [0]]
        for r in (.040, .026, .012): s.giro([(r, 0), (r + .005, .002), (r + .010, 0)], '1f4f52', opa(.95), 16, M=T(m * .205, Yb - .085, 1.555) @ ry(m * PI / 2))
        s.tubo([(m * .115, Yb - .085 + math.cos(q) * .055, 1.555 + math.sin(q) * .055) for q in np.linspace(0, 2 * PI, 17)], .0075, '1b1c1f', opa(.8), 5, su=(1, 0, 0), piatto=1.6, tappi=False); s.cassa((m * .075, Yb - .172, 1.40), (.022, .008, .150), '1b1c1f', opa(.8), .002)
    s.tubo([(.130, Yb - .205, 1.18), (.150, Yb - .215, 1.30), (.130, Yb - .205, 1.42)], .005, 'e8c23a', opa(.5), 6)
@acc('chest', 'b')
def ali(s):          # ali dorate, semichiuse
    r = np.random.default_rng(2)
    for f, (n, L, w, z0, sp) in enumerate([(9, .42, .040, 0, 0), (8, .28, .036, .012, .010), (6, .17, .032, .022, .018)]):
        for i in range(n):
            k = i / (n - 1); an = -.10 + 1.30 * k; l = L * (.72 + .38 * math.sin(PI * (.25 + .6 * (1 - k)))); C = []; m = 7
            for j in range(m + 1): t = j / m; C.append((math.sin(PI * min(1, t * .88 + .10)) ** .55 * w * .5 * (1 if t < 1 else 0), t * l))
            C = C + [(-x, z) for x, z in C[::-1][1:]]; C = [(x, z) for x, z in C]; o = (.040 + .13 * k ** .8 - f * .004, Yb - .020 - sp - .035 * k - .004 * (i % 2), 1.400 + .075 * math.sin(PI * k * .9) - z0); q = Matrix.Translation(o) @ rz(-.30 - .25 * k) @ ry(PI - an * 1.0) ; s.lastra([(x, z) for x, z in C], .0022, ('f0b93a', 'ffd77a', 'd99a26')[(i + f) % 3], met(.26 + .04 * f), q, 0, spec=True, ang=30)
    s.tubo([(.030, Yb - .012, 1.375), (.070, Yb - .030, 1.440), (.125, Yb - .046, 1.470), (.178, Yb - .056, 1.440)], [.022, .021, .018, .010], 'c98a1e', met(.3), 10, spec=True); s.cassa((0, Yb - .010, 1.360), (.090, .030, .120), '4a3417', opa(.6), .008, seg=2)
@acc('chest', 'b')
def orsetto(s):      # zainetto a forma di orso
    c, d = '9a6236', 'd9b083'; y = Yb - .082; s.sfera((0, y, 1.250), (.098, .080, .112), c, opa(.95), 20, 12); s.sfera((0, y - .048, 1.235), (.066, .040, .076), d, opa(.95), 16, 10); s.sfera((0, y - .004, 1.405), (.086, .078, .076), c, opa(.95), 20, 12); s.sfera((0, y - .066, 1.388), (.036, .030, .028), d, opa(.95), 14, 8); s.sfera((0, y - .096, 1.398), (.0125, .008, .009), '1a1210', opa(.25), 10, 6)
    s.sfera((.030, y - .071, 1.424), (.0085, .006, .0095), '120d0b', opa(.1), 10, 6, spec=True); s.sfera((.064, y, 1.468), (.029, .017, .029), c, opa(.95), 14, 8, spec=True); s.sfera((.064, y - .012, 1.468), (.018, .009, .018), d, opa(.95), 12, 6, spec=True)
    s.sfera((.098, y - .018, 1.300), (.031, .033, .062), c, opa(.95), 14, 8, M=ry(-.5), spec=True); s.sfera((.060, y - .040, 1.160), (.040, .054, .037), c, opa(.95), 14, 8, spec=True); s.sfera((.062, y - .090, 1.160), (.026, .010, .026), d, opa(.95), 12, 6, spec=True); s.cassa((0, y - .062, 1.336), (.062, .020, .026), 'b3202a', opa(.5), .008, seg=2); s.sfera((0, y - .073, 1.336), .011, '8f141d', opa(.5), 10, 6)

# ---------- ciondoli per l'arma: origine nel gancio, pendono verso il basso
def catena(s, L=.030):
    for k in range(4): s.tubo([Matrix.Translation((0, 0, -.003 - k * .0068)) @ (rz(PI / 2 * (k % 2)) @ Vector((math.cos(q) * .0028, 0, math.sin(q) * .0046))) for q in np.linspace(0, 2 * PI, 9)], .0009, 'c9ced3', met(.25), 5, tappi=False)
    return -.0275
@acc('arma', 'c')
def dado(s):
    z = catena(s) - .013; M = T(0, 0, z) @ rz(.5) @ rx(.6) @ ry(.6); s.cassa((0, 0, 0), (.020, .020, .020), 'f1ede2', opa(.25), .0028, M, 2)
    for i, (R_, P) in enumerate([(Matrix(), [(0, 0)]), (rx(PI), [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]), (rx(PI / 2), [(-1, -1), (1, 1)]), (rx(-PI / 2), [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)]), (ry(PI / 2), [(-1, -1), (0, 0), (1, 1)]), (ry(-PI / 2), [(-1, -1), (-1, 1), (1, -1), (1, 1)])]):
        for x, y in P: s.giro([(.0019 if len(P) > 1 else .003, .00008), (0, .0002)], 'c81e2a' if len(P) == 1 else '15161a', opa(.4), 10, M=M @ R_ @ T(x * .0048, y * .0048, .010))
@acc('arma', 'c')
def papera(s):
    z = catena(s) - .016; g = 'f7c81e'; s.sfera((0, 0, z), (.0115, .0145, .0095), g, opa(.3), 14, 10); s.sfera((0, .0075, z + .0115), .0085, g, opa(.3), 14, 10); s.sfera((0, .0165, z + .0105), (.0046, .0052, .0018), 'f0641e', opa(.3), 10, 6); s.sfera((.0040, .0140, z + .0140), .0014, '101012', opa(.1), 8, 6, spec=True); s.sfera((.0105, -.001, z + .001), (.0030, .0085, .0055), 'eab612', opa(.3), 10, 6, spec=True); s.tubo([(0, -.011, z + .002), (0, -.0175, z + .0085)], [.0058, .0008], g, opa(.3), 8)
@acc('arma', 'c')
def stella(s):
    z = catena(s) - .016; C = [(math.sin(k * PI / 5) * (.0160 if k % 2 == 0 else .0070), math.cos(k * PI / 5) * (.0160 if k % 2 == 0 else .0070)) for k in range(10)][::-1]
    for m in (1, -1): s.agg([(x, 0, z + q) for x, q in C] + [(0, m * .0046, z)], [((i + 1) % 10, i, 10) if m > 0 else (i, (i + 1) % 10, 10) for i in range(10)][::1], 'f0b93a', met(.2), 10)
@acc('arma', 'c')
def teschio(s):
    z = catena(s) - .014; b = 'e9e2d0'; s.sfera((0, -.001, z), (.0105, .0120, .0105), b, opa(.45), 16, 10); s.cassa((0, .0058, z - .0095), (.0125, .0095, .0085), b, opa(.45), .002, seg=2, ang=60); s.sfera((.0042, .0088, z - .0010), (.0030, .0028, .0032), '0c0b0b', opa(.9), 10, 6, spec=True); s.sfera((0, .0108, z - .0052), (.0012, .0012, .0018), '0c0b0b', opa(.9), 8, 5)
    for k in range(4): s.cassa((-.0039 + k * .0026, .0106, z - .0108), (.0004, .0008, .0050), '2a2622', opa(.9), 0)
@acc('arma', 'c')
def pallone(s):
    z = catena(s) - .013; R_ = .0125; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R_); bm.verts.index_update(); V = [Vector((0, 0, z)) + v.co for v in bm.verts]; P = []; fi = (1 + 5 ** .5) / 2; I = [Vector(q).normalized() for q in [(0, a, b * fi) for a in (-1, 1) for b in (-1, 1)] + [(a, b * fi, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * fi, 0, a) for a in (-1, 1) for b in (-1, 1)]]
    n = [f for f in bm.faces if max(f.calc_center_median().normalized().dot(q) for q in I) > math.cos(.36)]; nn = set(f.index for f in n); s.agg(V, [tuple(v.index for v in f.verts) for f in bm.faces if f.index in nn], '15161a', opa(.25), 80); s.agg(V, [tuple(v.index for v in f.verts) for f in bm.faces if f.index not in nn], 'f3f1ec', opa(.25), 80); bm.free()


# --- dal pezzo ai vertici: normali con spigoli vivi, ombra nei contatti, due livelli
# ---------- oggetti di scena delle emote: origine nel punto che conta (corde sopra la buca, presa, centro), mossi dal gioco
@acc('scena', 's')
def assolo(s): corpo_chitarra(s, rz(PI) @ T(0, .0655, .025))
@acc('scena', 's')
def microfono(s):    # asse in alto, capsula in cima
    s.giro([(0, -.098), (.0115, -.098), (.0125, -.095), (.0130, -.060), (.0155, .020), (.0190, .055), (.0190, .062), (0, .062)], '17181b', opa(.42), 20); s.giro([(.0196, .046), (.0202, .048), (.0202, .054), (.0196, .056)], 'c9a14a', met(.25), 20); s.giro([(.0134, -.090), (.0140, -.088), (.0140, -.082), (.0134, -.080)], 'c9a14a', met(.25), 18)
    s.sfera((0, 0, .086), (.0262, .0262, .0280), '8d9196', met(.42), 20, 12); s.giro([(.0265, .079), (.0282, .081), (.0282, .090), (.0265, .092)], 'c9ccd0', met(.2), 24); s.cassa((0, .0150, .012), (.007, .005, .018), 'd8432a', opa(.4), .0012)
    for k in range(7): t = k / 7 * PI; s.tubo([(math.cos(t) * math.sin(q) * .0268, math.sin(t) * math.sin(q) * .0268, .086 + math.cos(q) * .0286) for q in np.linspace(-PI * .82, PI * .82, 21)], .0007, 'd5d8dc', met(.2), 4, tappi=False)
@acc('scena', 's')
def tamburello(s):   # disco nel piano xz, pelle verso +y
    R = .118; s.giro([(R, -.022), (R + .0045, -.0215), (R + .0055, 0), (R + .0045, .0215), (R, .022), (R - .0035, .0215), (R - .0035, -.0215), (R, -.022)], 'b5652a', opa(.35), 40, M=rx(-PI / 2)); s.giro([(R + .0052, .0085), (R + .0068, .0095), (R + .0068, .0205), (R + .0040, .0235), (R - .002, .0238)], 'c8102e', opa(.55), 40, M=rx(-PI / 2)); s.giro([(R - .001, .0228), (R * .55, .0232), (0, .0232)], 'efe3c8', opa(.8), 40, M=rx(-PI / 2)); s.giro([(0, .0205), (R * .55, .0205), (R - .003, .0200)], 'd9c8a2', opa(.85), 32, M=rx(-PI / 2), dentro=True)
    s.giro([(R * .40, .0236), (R * .47, .0238), (R * .54, .0236)], '1f7a4a', opa(.7), 32, M=rx(-PI / 2)); s.giro([(R * .56, .0236), (R * .60, .0238), (R * .64, .0236)], 'c8102e', opa(.7), 32, M=rx(-PI / 2))
    for k in range(8):
        a = (k + .5) / 8 * 2 * PI; m = ry(a) @ T(0, -.004, R + .002)
        for d in (-.0032, .0032): s.giro([(0, -.0008), (.0135, -.0012), (.0150, 0), (.0135, .0012), (.005, .0026), (0, .0028)], 'e0b04a', met(.22), 14, M=m @ T(0, d, 0) @ rx(-PI / 2))
    for k, c in enumerate(('c8102e', 'f1e8d6', '1f7a4a')): x = .010 * (k - 1); s.tubo([(x, .012, -R - .004), (x * 2.2, .020, -R - .050), (x * 3.4 + .008, .010, -R - .100), (x * 4.4, .018, -R - .150)], [.0050, .0055, .0050, .0040], c, opa(.75), 6, su=(0, 1, 0), piatto=.22)
@acc('scena', 's')
def impasto(s):      # disco di pasta: bordo gonfio, centro sottile, infarinato
    b = lambda t, j: (1 + .030 * math.sin(3 * t + .7) + .018 * math.sin(7 * t + 2.1), .0016 * math.sin(5 * t + j) * (j > 1))
    s.giro([(0, -.0045), (.060, -.0048), (.118, -.0052), (.142, -.0090), (.158, -.0085), (.170, 0), (.164, .0088), (.150, .0110), (.136, .0075), (.120, .0030), (.060, .0024), (0, .0026)], 'ecd6a8', opa(.86), 44, onda=b, ang=75)
    r = np.random.default_rng(5)
    for k in range(26): t, q = r.uniform(0, 2 * PI), .130 * math.sqrt(r.uniform(.02, 1)); s.sfera((math.sin(t) * q, math.cos(t) * q, .0030), (r.uniform(.006, .016), r.uniform(.005, .012), .0006), 'fbf3e2', opa(.95), 8, 3, M=rz(r.uniform(0, 3)))

def orienta(V, F):       # facce verso fuori, parte per parte; le lastre a una faccia restano come sono
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F:
        q = [vs[i] for i in f]; q = [v for i, v in enumerate(q) if (v.co - q[i - 1].co).length > 1e-7]
        if len(set(q)) >= 3:
            try: bm.faces.new(q)
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7); ch = all(len(e.link_faces) == 2 for e in bm.edges)
    if ch: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); return bm

def mondo(P, ang, rid=1.):
    """parti -> (posizioni, normali, colori, indici) con i vertici doppi sugli spigoli vivi"""
    OP, ON, OC, OI, IX = [], [], [], [], {}
    for V, F, c, a, an in P:
        bm = orienta(V, F); me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free()
        if rid < 1 and len(me.polygons) > 40:
            ob = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = rid; m.use_collapse_triangulate = True; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); bpy.data.objects.remove(ob)
        elif rid < .2 and len(me.polygons) <= 12 and max((Vector(v.co) - me.vertices[0].co).length for v in me.vertices) < .02: continue
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = True
        for e in bm.edges: e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(an))
        bm.to_mesh(me); bm.free(); N = [tuple(q.vector) for q in me.corner_normals]
        for f in me.polygons:
            t = []
            for li in f.loop_indices:
                p = tuple(round(x, 5) for x in me.vertices[me.loops[li].vertex_index].co); n = tuple(round(x, 2) for x in N[li]); k = (p, n, tuple(c), a)
                if k not in IX: IX[k] = len(OP); OP.append(p); ON.append(N[li]); OC.append((*c, a))
                t.append(IX[k])
            if len(set(t)) == 3: OI.append(t)
    return np.array(OP), np.array(ON), np.array(OC), np.array(OI)

def ombra(P, N, I, X, n=48, dist=.10):     # quanto cielo vede ogni vertice, contro se stesso e il soldato
    V = [Vector(p) for p in P]; F = [tuple(int(k) for k in t) for t in I]; o = len(V)
    if X is not None: V += [Vector(p) for p in X[0]]; F += [tuple(int(k) + o for k in t) for t in X[1]]
    B = BVHTree.FromPolygons(V, F); g = (np.arange(n) + .5) / n; ph = np.arange(n) * 2.399963; r = np.sqrt(g); D = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - g)], 1); out = []
    for p, q in zip(P, N):
        q = Vector(q); u = q.orthogonal().normalized(); w = q.cross(u); k = 0
        for d in D:
            h = B.ray_cast(Vector(p) + q * dist * .012, u * d[0] + w * d[1] + q * d[2], dist)
            if h[0] is not None: k += 1 - h[3] / dist
        out.append(1 - k / n)
    return np.array(out)


def main():
    src, out = sys.argv[1:3]; ant = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else None; nomi = sys.argv[4:] or list(A); S = json.load(open(src)); g = lambda n: (np.array(S['p'][n]['P']).reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1], np.array(S['p'][n]['I']).reshape(-1, 3))
    def unisci(*n): V, F, o = [], [], 0; [(V.append(g(k)[0]), F.append(g(k)[1])) for k in n]; q = np.cumsum([0] + [len(v) for v in V[:-1]]); return np.concatenate(V), np.concatenate([f + k for f, k in zip(F, q)])
    base = {'t': unisci('viso'), 'T': None, 'v': unisci('viso'), 'b': unisci('corpo'), 'c': None, 's': None}; pos = S['pos']; capo, dati, W = {}, b'', {}
    for n in nomi:
        osso, tipo, f = A[n]; s = Pezzo(); f(s); L = []; c0 = np.zeros(3) if osso in ('arma', 'scena') else np.array(pos[osso]) * [1, 1, 1]
        for rid in (1., .30) if osso != 'arma' else (1.,):
            P, N, C, I = mondo(s.p, 0, rid); ao = ombra(P, N, I, base[tipo], dist=.012 if osso == 'arma' else .10) if rid == 1. else None
            if ao is not None: tree = [(Vector(p), k) for p, k in zip(P, ao)]; from mathutils.kdtree import KDTree; kd = KDTree(len(P)); [kd.insert(v, i) for i, (v, _) in enumerate(tree)]; kd.balance(); ao0 = ao
            else: ao = np.array([ao0[kd.find(Vector(p))[1]] for p in P])
            C = C.copy(); em = C[:, 3] == 0; C[:, :3] *= np.where(em, 1, .30 + .70 * ao ** 1.3)[:, None]
            G = P[:, [0, 2, 1]] * [1, 1, -1] - c0; M_ = N[:, [0, 2, 1]] * [1, 1, -1]; q = np.abs(G).max() / 32767; a = np.round(G / q).astype('<i2'); b = np.round(M_ * 127).astype('i1'); c = np.clip(np.round(np.sqrt(np.clip(C, 0, 1)) * 255), 0, 255).astype('u1'); c[:, 3] = np.round(C[:, 3] * 255)
            v = np.zeros(len(a), [('p', '<i2', 3), ('n', 'i1', 3), ('_', 'u1'), ('c', 'u1', 4)]); v['p'], v['n'], v['c'] = a, b, c; ix = I.astype('<u2').tobytes(); ix += b'\0' * (-len(ix) % 4); L.append([len(dati), len(a), I.size, float(q)]); vb = v.tobytes(); vb += b'\0' * (-len(vb) % 4); dati += vb + ix
            if rid == 1.: W[n] = (P, N, C, I)
        capo[n] = {'o': osso, 't': tipo, 'l': L}; print(n, 'triangoli', [l[2] // 3 for l in L], 'vertici', [l[1] for l in L])
    h = json.dumps(capo, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(out, 'wb').write(struct.pack('<I', len(h)) + h + dati); print('byte', 4 + len(h) + len(dati))
if __name__ == '__main__': main()
