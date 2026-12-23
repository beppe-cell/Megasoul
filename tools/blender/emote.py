"""Emote: balli e gesti liberi (Mesh2Motion / Quaternius, CC0) sullo scheletro del gioco, piu' le coreografie nostre.

Come anim.py, con in piu' le dita (per mano cinque coppie di angoli, nocca e seconda falange, e quanto si raccolgono a punta) e con le braccia
tenute fuori da tutti i corpi del gioco (ingombro.py).

uso: python emote.py <cartella dei .glb> <corpi.json> <uscita emote.bin> [nomi,...]
     corpi.json: node tools/node/negozio.mjs ingombro <corpi.json>
"""
import sys, os, json, struct
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as nd
import anim as A
from anim import I, N, POS, OFF, qrot, qmul, qinv, norm, fk, mat2q
from ingombro import Corpi, libera, misura, liscia, braccio
from gesti import NOSTRE, SOPRA

DITA = ['thumb', 'index', 'middle', 'ring', 'pinky']
RIPOSO = np.radians([[4, 8], [8, 11], [9, 12], [10, 13], [12, 13]])   # piega gia' presente nel nostro modello

# nome: (file, ciclo, taglio in secondi, altro)
CLIPS = {
    'ciao': ('greeting', 0, None, {}), 'applauso': ('clapping', 1, None, {}), 'attenti': ('salute', 0, None, {}), 'passetto': ('dance-simple', 1, None, {}),
    'tifo': ('cheer-two-arms', 1, None, {}), 'nono': ('reject', 0, None, {}), 'flessioni': ('pushup', 1, None, {'pancia': 1}), 'saltelli': ('jumping-jacks', 1, None, {}),
    'confuso': ('confused', 0, None, {}), 'pugni': ('dance-arm-pump', 1, None, {}), 'pianto': ('sit-ground-crying', 1, None, {'seduto': 1}), 'zombi': ('zombie-walk', 1, None, {}),
    'rispetto': ('bow', 0, None, {}), 'charleston': ('dance-charleston', 1, None, {}), 'onda': ('dance-body-roll', 1, None, {}), 'disco': ('dance-reach-hip', 1, None, {}),
    'lunare': ('moonwalk', 1, None, {}), 'mortale': ('backflip', 0, None, {}), 'calcio': ('kick-spin', 0, None, {'morbido': .6}), 'vittoria': ('victory', 0, None, {}),
    'aura': ('power-up', 1, None, {}), 'nirvana': ('meditate', 1, None, {'seduto': 1}), 'cantante': ('singing', 1, None, {}), 'assolo': ('guitar-playing', 1, None, {}),
}


def dita(s):
    """Quanto e' piegato ogni dito nella sorgente: angolo con segno fra una falange e la precedente. (F, 2, 11)"""
    F = len(s.t); out = np.zeros((F, 2, 5, 2))
    u = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
    for h, l in enumerate('rl'):
        P = s.P; across = u(P['pinky_01_' + l] - P['index_01_' + l]); fwd = u(P['middle_01_' + l] - P['hand_' + l])
        for i, d in enumerate(DITA):
            a, b, c = (P[f'{d}_0{k}_{l}'] for k in (1, 2, 3)); e0, e1 = u(b - a), u(c - b)
            if i == 0: out[:, h, 0, 1] = np.arccos(np.clip((e0 * e1).sum(-1), -1, 1)); continue
            ax = across if h == 0 else -across
            sg = lambda x, y: np.arctan2((np.cross(y, x) * ax).sum(-1), (x * y).sum(-1))
            out[:, h, i, 0] = sg(fwd, e0); out[:, h, i, 1] = sg(e0, e1)
    out -= RIPOSO; out[:, :, 0, 0] = np.clip(out[:, :, 1:, 0].mean(2) / 1.4, 0, 1) * .75; o = np.zeros((F, 2, 11)); o[..., :10] = out.reshape(F, 2, 10); return o


def chiudi(c):
    """Come anim.close, ma porta con se' anche le dita."""
    Q, P, D, F = c['Q'], c['P'], c['D'], len(c['Q']); dq = lambda a, b: np.arccos(np.clip(np.abs((Q[a] * Q[b]).sum(-1)), 0, 1)).mean()
    step = np.mean([dq(i, i + 1) for i in range(F - 1)]); gap = dq(F - 1, 0); dt = c['dur'] / (F - 1); extra = dt * min(1.5, gap / step) if gap > .4 * step else 0.0; T = c['dur'] + extra; n = max(2, int(round(T * A.FPS)))
    t = np.arange(n) / n * T; i = np.minimum((t / dt).astype(int), F - 1); last = i == F - 1; u = np.where(last, (t - (F - 1) * dt) / max(extra, 1e-6), t / dt - i); k = np.where(last, 0, np.minimum(i + 1, F - 1))
    L = lambda x: x[i] * (1 - u.reshape((-1,) + (1,) * (x.ndim - 1))) + x[k] * u.reshape((-1,) + (1,) * (x.ndim - 1))
    q = A.lerpq(Q[i], Q[k], u[:, None, None]); p = np.zeros((n, len(N), 3)); p[:, 0] = L(P[:, 0]); fk(q, p); return dict(c, Q=q, P=p, D=L(D), dur=T)


def centra(c):
    """In piedi al centro: conta il punto di mezzo del percorso, non la partenza (chi finisce resta dov'e' partito)."""
    h = c['P'][:, 0]; m = (h[:, [0, 2]].max(0) + h[:, [0, 2]].min(0)) / 2 if c['loop'] else (h[0, [0, 2]] + h[-1, [0, 2]]) / 2; c['P'][..., 0] -= m[0]; c['P'][..., 2] -= m[1]


def alza(C, c, parti, tieni=True):
    """Il corpo poggia a terra e non ci entra: il bacino sale o scende, i piedi restano dove sono."""
    y = C.basso(c['Q'], c['P'], parti, 'soldato'); d = liscia(.004 - y, 2, c['loop']) if tieni else np.full(len(y), .004 - y.min())
    piedi = {s: c['P'][:, I['foot' + s]].copy() for s in 'RL'}; c['P'][:, :, 1] += d[:, None]
    for s in 'RL': A.solve_leg(c['Q'], c['P'], I['thigh' + s], I['shin' + s], I['foot' + s], piedi[s])
    fk(c['Q'], c['P']); return d


def appoggia(C, c):
    """Nessun corpo entra nel suolo: dove serve il bacino sale; mani e piedi restano dov'erano."""
    Q, P = c['Q'], c['P']; y = C.basso(Q, P, ('head', 'chest', 'spine', 'hips', 'thighR', 'thighL')); d = np.maximum(0, .012 - y)
    if d.max() < .002: return
    d = np.maximum(d, liscia(nd.maximum_filter1d(d, 5, mode='wrap' if c['loop'] else 'nearest'), 2, c['loop'])); m = {s: (P[:, I['hand' + s]].copy(), P[:, I['fore' + s]].copy(), P[:, I['foot' + s]].copy()) for s in 'RL'}; P[:, :, 1] += d[:, None]
    for s in 'RL': A.solve_leg(Q, P, I['thigh' + s], I['shin' + s], I['foot' + s], m[s][2]); braccio(Q, P, s, m[s][0], m[s][1] + np.stack([0 * d, d, 0 * d], 1))
    fk(Q, P)


def scrivi(C, path):
    """Intestazione JSON + int16: bacino (1/8192 m), rotazioni locali, dita (undici valori per mano, due per parola, 1/80 di radiante)."""
    head = {'fps': A.FPS, 'bones': N, 'x': 11, 'clips': {}}
    data, o = [], 0
    for n, c in C.items():
        L = A.local(c['Q'])
        for f in range(1, len(L)):
            L[f] = np.where((L[f] * L[f - 1]).sum(-1, keepdims=True) < 0, -L[f], L[f])
        d = np.clip(np.round(c['D'].reshape(len(L), -1) * 80), -127, 127).astype(np.int8).view(np.int16)
        a = np.concatenate([np.round(c['P'][:, 0] * 8192).astype('<i2'), np.round(L.reshape(len(L), -1) * 32767).astype('<i2'), d], 1)
        head['clips'][n] = {'o': o, 'n': len(L), 'd': round(c['dur'], 4), 'l': c['loop']}
        if 'scena' in c: head['clips'][n]['s'] = c['scena']
        o += len(L); data.append(a)
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    b = struct.pack('<I', len(h)) + h + np.concatenate(data).tobytes()
    open(path, 'wb').write(b); print(path, len(b) // 1024, 'KB', o, 'fotogrammi')


def una_(n): return una(n)


if __name__ == '__main__':
    root, corpi, out = sys.argv[1:4]; soli = sys.argv[4].split(',') if len(sys.argv) > 4 else None
    ref, leg, s0 = A.reference(f'{root}/rest-pose.glb'); k = (A.L1 + A.L2) / leg
    A.AN_DY = {sd: POS[I['foot' + sd], 1] - s0.P['foot_' + l][0, 1] * k for sd, l in (('R', 'r'), ('L', 'l'))}
    G = Corpi(corpi); s = A.Src(f'{root}/head-nod.glb', np.array([0.0])); q, p = A.retarget(s, ref, leg); posa = {'Q': q[0], 'P': p[0]}   # posa in piedi da cui partono le coreografie nostre

    def una(n):
        if n in NOSTRE:
            c = NOSTRE[n](posa); return chiusura(n, c, {})
        f, loop, cut, x = CLIPS[n]; s = A.Src(f'{root}/{f}.glb')
        if cut: s = A.Src(f'{root}/{f}.glb', np.linspace(cut[0], cut[1], int(round((cut[1] - cut[0]) * A.FPS)) + 1))
        Q, P = A.retarget(s, ref, leg); Q[:, I['spine']] = A.lerpq(Q[:, I['hips']], Q[:, I['chest']], .5); P[:, 1:] = 0; fk(Q, P); D = dita(s)
        c = dict(Q=Q, P=P, D=D, dur=float(s.t[-1] - s.t[0]), loop=loop); c = chiudi(c) if loop else c; centra(c)
        if n in SOPRA: c = SOPRA[n](c)
        return chiusura(n, c, x)

    def chiusura(n, c, x):
        if x.get('seduto'): alza(G, c, ('hips', 'thighR', 'thighL'))
        prima = misura(G, c); appoggia(G, c); libera(G, c, sigma=x.get('morbido', 1.6)); dopo = misura(G, c)
        print(f"{n:11s} {len(c['Q']):3d} fot {c['dur']:.2f} s  prima {max(v[0] if isinstance(v, tuple) else v for v in prima.values()):6.1f} mm  dopo", {a: b for a, b in dopo.items() if (b[0] if isinstance(b, tuple) else b) > 3}, flush=True); return n, c
    with mp.get_context('fork').Pool(3) as p: C = dict(p.map(una_, [n for n in [*CLIPS, *NOSTRE] if not soli or n in soli], 1))
    scrivi(C, out)
