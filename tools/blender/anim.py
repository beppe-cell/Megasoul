"""Porta le animazioni libere (Mesh2Motion / Quaternius, CC0) sullo scheletro del gioco.

Ogni osso del gioco a riposo ha rotazione nulla, quindi basta la rotazione globale della sorgente
rispetto a una posa di riferimento con gli arti girati come i nostri. Le gambe vengono poi risolte
di nuovo con le nostre lunghezze: le caviglie stanno dove le mette la sorgente e nessun osso si allunga.

uso: python anim.py <cartella dei .glb> <uscita anim.bin>
"""
import sys, os, struct, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from soldier import JOINTS

FPS = 24
N = [b[0] for b in JOINTS]
PAR = [N.index(b[1]) if b[1] else -1 for b in JOINTS]
# assi three.js: x destra, y alto, z indietro
G = lambda p: np.array([p[0], p[2], -p[1]], float)
POS = np.array([G(b[2]) for b in JOINTS])
OFF = np.array([POS[i] - (POS[PAR[i]] if PAR[i] >= 0 else 0) for i in range(len(N))])
I = {n: i for i, n in enumerate(N)}
MAP = {'hips': 'pelvis', 'spine': 'spine_01', 'chest': 'spine_03', 'neck': 'neck_01', 'head': 'head'}
for s, l in (('R', 'r'), ('L', 'l')):
    MAP.update({'clav' + s: 'clavicle_' + l, 'arm' + s: 'upperarm_' + l, 'fore' + s: 'lowerarm_' + l, 'hand' + s: 'hand_' + l, 'thigh' + s: 'thigh_' + l, 'shin' + s: 'calf_' + l, 'foot' + s: 'foot_' + l, 'toe' + s: 'ball_' + l})
NEXT = {'arm': 'fore', 'fore': 'hand', 'thigh': 'shin', 'shin': 'foot', 'foot': 'toe'}

# nome nel gioco: (file, ciclo?, taglio [inizio, fine] in secondi o None)
CLIPS = {
    'idle': ('rifle-idle', 1, None), 'walk': ('rifle-walk', 1, None), 'run': ('rifle-run', 1, None), 'sprint': ('sprint', 1, None),
    'cidle': ('crouch-idle', 1, None), 'cwalk': ('crouch-walk', 1, None), 'slide': ('slide', 1, None),
    'air': ('jump-air', 1, None), 'land': ('jump-land', 0, None),
    'dieA': ('death-a', 0, (1.45, 3.75)), 'dieB': ('death-b', 0, None), 'dieC': ('death-c', 0, None), 'dieD': ('death-d', 0, None),
}
STEP = ('walk', 'run', 'sprint', 'cwalk')  # passi: fase 0 = piede destro piu' avanti


# ------------------------------------------------------------------ quaternioni (x, y, z, w)
def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(a):
    return a * np.array([-1, -1, -1, 1.0])


def qrot(q, v):
    v = np.broadcast_to(v, q.shape[:-1] + (3,))
    u, w = q[..., :3], q[..., 3:]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def qfrom(a, b):
    """Rotazione minima da a verso b (versori)."""
    a, b = np.broadcast_arrays(a / np.linalg.norm(a, axis=-1, keepdims=True), b / np.linalg.norm(b, axis=-1, keepdims=True))
    q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def norm(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def load(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]

    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        c = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        q = np.frombuffer(bin_, {5126: '<f4', 5122: '<i2', 5120: 'i1'}[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], c).astype(float)
        return q / {5122: 32767, 5120: 127}[a['componentType']] if a.get('normalized') else q
    return j, acc


class Src:
    """Scheletro sorgente campionato: rotazioni e posizioni globali per fotogramma, gia' girate verso -Z."""

    def __init__(self, path, times=None):
        j, acc = load(path)
        nd = j['nodes']
        par = {c: i for i, n in enumerate(nd) for c in n.get('children', [])}
        order, seen = [], set()

        def visit(i):
            if i in seen: return
            if i in par: visit(par[i])
            seen.add(i); order.append(i)
        for i in range(len(nd)): visit(i)
        an = j['animations'][0]
        T = {}
        self.dur = 0
        for c in an['channels']:
            s = an['samplers'][c['sampler']]
            t, o = acc(s['input'])[:, 0], acc(s['output'])
            self.dur = max(self.dur, t[-1])
            T[(c['target']['node'], c['target']['path'])] = (t, o, s.get('interpolation', 'LINEAR'))
        if times is None:
            n = max(2, int(round(self.dur * FPS)) + 1)
            times = np.linspace(0, self.dur, n)
        self.t = times
        F = len(times)

        def ch(i, path, dflt):
            if (i, path) not in T:
                return np.tile(np.array(dflt, float), (F, 1))
            t, o, m = T[(i, path)]
            k = np.clip(np.searchsorted(t, times, side='right') - 1, 0, len(t) - 1)
            k1 = np.minimum(k + 1, len(t) - 1)
            u = np.where(t[k1] > t[k], (times - t[k]) / np.maximum(t[k1] - t[k], 1e-9), 0)[:, None]
            u = np.clip(u, 0, 1)
            if m == 'STEP': u = u * 0
            a, b = o[k], o[k1]
            if path == 'rotation':
                b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
                return norm(a * (1 - u) + b * u)
            return a * (1 - u) + b * u
        R, P = {}, {}
        half = np.array([0, 1.0, 0, 0])  # mezzo giro attorno all'alto: da +Z a -Z
        for i in order:
            r = ch(i, 'rotation', nd[i].get('rotation', [0, 0, 0, 1])); p = ch(i, 'translation', nd[i].get('translation', [0, 0, 0]))
            if i in par:
                q = par[i]
                P[i] = P[q] + qrot(R[q], p); R[i] = qmul(R[q], r)
            else:
                R[i] = r; P[i] = p
        self.R = {nd[i]['name']: norm(qmul(np.tile(half, (F, 1)), R[i])) for i in order}
        self.P = {nd[i]['name']: qrot(np.tile(half, (F, 1)), P[i]) for i in order}


def reference(path):
    """Rotazioni globali della sorgente con gli arti allineati ai nostri."""
    s = Src(path, np.array([0.0]))
    ref = {}
    for b, m in MAP.items():
        r = s.R[m][0]
        base, sd = b[:-1], b[-1]
        if base in NEXT:
            a, c = s.P[m][0], s.P[MAP[NEXT[base] + sd]][0]
            al = qfrom(c - a, POS[I[NEXT[base] + sd]] - POS[I[b]])
            r = qmul(al, r)
        elif base == 'hand':
            l = 'r' if sd == 'R' else 'l'
            fr = lambda f, th: np.stack([f, th - f * (th @ f), np.cross(f, th - f * (th @ f))], 1)
            u = lambda v: v / np.linalg.norm(v)
            f = u(s.P['middle_01_' + l][0] - s.P[m][0]); th = u(s.P['index_01_' + l][0] - s.P['pinky_01_' + l][0])
            k = 1 if sd == 'R' else -1
            f1 = u(np.array([k, -1, 0.0])); th1 = np.array([0, 0, -1.0])
            A, B = fr(f, u(th - f * (th @ f))), fr(f1, th1)
            r = qmul(mat2q(B @ A.T), r)
        elif base == 'toe':
            r = qmul(qfrom(s.P['ball_leaf_' + ('r' if sd == 'R' else 'l')][0] - s.P[m][0], np.array([0.12 if sd == 'R' else -0.12, 0, -1.0])), r)
        ref[b] = r
    leg = sum(np.linalg.norm(s.P[a][0] - s.P[b][0]) for a, b in (('thigh_l', 'calf_l'), ('calf_l', 'foot_l')))
    return ref, leg, s


def mat2q(m):
    w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    if w > 1e-3:
        return np.array([(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w])
    e, v = np.linalg.eigh((m + m.T) / 2)
    return np.array([*v[:, 2], 0.0])


L1, L2 = np.linalg.norm(OFF[I['shinR']]), np.linalg.norm(OFF[I['footR']])


def retarget(s, ref, leg):
    F = len(s.t)
    k = (L1 + L2) / leg
    Q = np.zeros((F, len(N), 4)); P = np.zeros((F, len(N), 3))
    for b in N:
        Q[:, I[b]] = norm(qmul(s.R[MAP[b]], qinv(np.tile(ref[b], (F, 1)))))
    # bacino: altezza presa dalle anche, scalata sulle nostre gambe
    hipc = (s.P['thigh_l'] + s.P['thigh_r']) / 2 * k
    mine = (POS[I['thighR']] + POS[I['thighL']]) / 2 - POS[0]
    P[:, 0] = hipc - qrot(Q[:, 0], mine)
    fk(Q, P)
    # piede: stessa altezza della caviglia sopra il terreno
    for sd, l in (('R', 'r'), ('L', 'l')):
        t, h, a = I['thigh' + sd], I['shin' + sd], I['foot' + sd]
        want = s.P['foot_' + l] * k
        want[:, 1] += AN_DY[sd]
        solve_leg(Q, P, t, h, a, want)
    fk(Q, P)
    return Q, P


AN_DY = {'R': 0.0, 'L': 0.0}


def solve_leg(Q, P, t, h, a, want):
    S = P[:, t]
    d = want - S
    L = np.linalg.norm(d, axis=1, keepdims=True)
    u = d / L
    L = np.clip(L, abs(L1 - L2) + 0.03, (L1 + L2) * 0.9985)
    x = (L1 * L1 - L2 * L2 + L * L) / (2 * L)
    y = np.sqrt(np.maximum(0, L1 * L1 - x * x))
    pole = P[:, h] - (S + P[:, a]) / 2
    fw = qrot(Q[:, t], np.array([0, 0, -1.0]))
    pole = pole / np.maximum(np.linalg.norm(pole, axis=1, keepdims=True), 1e-6) * 0.7 + fw * 0.6  # ginocchio sempre in avanti rispetto alla coscia
    pole -= u * (pole * u).sum(1, keepdims=True)
    pole /= np.linalg.norm(pole, axis=1, keepdims=True)
    K = S + u * x + pole * y
    A = S + u * L
    for b, p0, p1, off in ((t, S, K, OFF[h]), (h, K, A, OFF[a])):
        Q[:, b] = norm(qmul(qfrom(qrot(Q[:, b], off), p1 - p0), Q[:, b]))


def fk(Q, P):
    for i in range(1, len(N)):
        P[:, i] = P[:, PAR[i]] + qrot(Q[:, PAR[i]], OFF[i])


def local(Q):
    L = Q.copy()
    for i in range(1, len(N)):
        L[:, i] = norm(qmul(qinv(Q[:, PAR[i]]), Q[:, i]))
    return L


def stance(P, loop=True):
    """Velocita' media del piede a terra: quanto corre davvero la camminata sul posto."""
    v = []
    for sd in 'RL':
        a = (P[:, I['foot' + sd]] + P[:, I['toe' + sd]]) / 2
        d = np.diff(a, axis=0) * FPS_REAL[0]
        y = (P[:-1, I['toe' + sd], 1] + P[1:, I['toe' + sd], 1]) / 2
        low = y < np.percentile(y, 25) + 0.006
        v.append(np.median(d[low][:, [0, 2]], axis=0))
    return np.mean(v, 0)


FPS_REAL = [FPS]


def build(root, names=None):
    ref, leg, s0 = reference(f'{root}/rest-pose.glb')
    global AN_DY
    k = (L1 + L2) / leg
    AN_DY = {sd: POS[I['foot' + sd], 1] - s0.P['foot_' + l][0, 1] * k for sd, l in (('R', 'r'), ('L', 'l'))}
    out = {}
    for n, (f, loop, cut) in CLIPS.items():
        if names and n not in names: continue
        s = Src(f'{root}/{f}.glb')
        if cut:
            t = np.linspace(cut[0], cut[1], max(2, int(round((cut[1] - cut[0]) * FPS)) + 1)); s = Src(f'{root}/{f}.glb', t)
        Q, P = retarget(s, ref, leg)
        out[n] = dict(Q=Q, P=P, dur=float(s.t[-1] - s.t[0]), loop=loop)
    return out


def lerpq(a, b, u):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    return norm(a * (1 - u) + b * u)


def close(c, name):
    """Ciclo chiuso, campionato in modo uniforme; i passi partono tutti dallo stesso momento."""
    Q, P, F = c['Q'], c['P'], len(c['Q'])
    dq = lambda a, b: np.arccos(np.clip(np.abs((Q[a] * Q[b]).sum(-1)), 0, 1)).mean()
    step = np.mean([dq(i, i + 1) for i in range(F - 1)])
    gap = dq(F - 1, 0)
    dt = c['dur'] / (F - 1)
    extra = dt * min(1.5, gap / step) if gap > 0.4 * step else 0.0   # manca l'ultimo tratto: il ciclo dura di piu'
    T = c['dur'] + extra
    sh = 0.0
    n = max(2, int(round(T * FPS)))

    def at(t):
        t = np.asarray(t) % T
        i = np.minimum((t / dt).astype(int), F - 1)
        last = i == F - 1
        u = np.where(last, (t - (F - 1) * dt) / max(extra, 1e-6), t / dt - i)[:, None]
        k = np.where(last, 0, np.minimum(i + 1, F - 1))
        return lerpq(Q[i], Q[k], u[..., None]), P[i, 0] * (1 - u) + P[k, 0] * u
    if name in STEP:
        t = np.arange(96) / 96 * T
        q, h = at(t); p = np.zeros((96, len(N), 3)); p[:, 0] = h; fk(q, p)
        d = p[:, I['footL'], 2] - p[:, I['footR'], 2]   # positivo: destro avanti (avanti = -z)
        f = np.fft.fft(d)[1]
        sh = -np.angle(f) / (2 * np.pi) * T
    q, h = at(np.arange(n) / n * T + sh)
    h = h - np.array([h[:, 0].mean(), 0, 0 if name != 'slide' else 0])
    p = np.zeros((n, len(N), 3)); p[:, 0] = h; fk(q, p)
    return dict(Q=q, P=p, dur=T, loop=1)


def write(C, path):
    """Intestazione JSON + int16: per fotogramma bacino (x, y, z in 1/8192 m) e rotazioni locali."""
    head = {'fps': FPS, 'bones': N, 'clips': {}}
    data, o = [], 0
    for n, c in C.items():
        L = local(c['Q'])
        for f in range(1, len(L)):
            L[f] = np.where((L[f] * L[f - 1]).sum(-1, keepdims=True) < 0, -L[f], L[f])
        a = np.concatenate([np.round(c['P'][:, 0] * 8192), np.round(L.reshape(len(L), -1) * 32767)], 1).astype('<i2')
        head['clips'][n] = {'o': o, 'n': len(L), 'd': round(c['dur'], 4), 'l': c['loop'], 'v': round(float(c['v']), 3)}
        o += len(L); data.append(a)
    h = json.dumps(head, separators=(',', ':')).encode()
    h += b' ' * (-len(h) % 4)
    b = struct.pack('<I', len(h)) + h + np.concatenate(data).tobytes()
    open(path, 'wb').write(b)
    print(path, len(b) // 1024, 'KB', o, 'fotogrammi')


if __name__ == '__main__':
    C = build(sys.argv[1])
    for n, c in C.items():
        if c['loop']:
            C[n] = c = close(c, n)
        FPS_REAL[0] = len(c['P']) / c['dur']
        c['v'] = stance(c['P'])[1] if n in STEP else 0
        mn = min(c['P'][:, I['toe' + s], 1].min() for s in 'RL')
        g = np.arccos(np.clip(np.abs((c['Q'][0] * c['Q'][-1]).sum(-1)), 0, 1)).max() * 114.6
        print(f"{n:7s} {len(c['P']):3d} fot {c['dur']:.2f} s  bacino y {c['P'][:, 0, 1].min():.2f}..{c['P'][:, 0, 1].max():.2f}  passo {c['v']:.2f} m/s  punta min {mn:.3f}  salto a fine ciclo {g:.1f} gradi")
    write(C, sys.argv[2])
