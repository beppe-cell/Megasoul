#!/usr/bin/env python3
"""Costruisce i suoni di spari e colpi in assets/sfx da registrazioni libere (CC0).

  python3 tools/suoni/suoni.py <spari> <impatti> <uscita> [nome...]

<spari>    cartella "Prepared SFX Library" di The Free Firearm Sound Library (opengameart.org)
<impatti>  cartella con dentro qub7/qubodupImpact/, thwack/PCM/ e impz/Impacts/ (opengameart.org: impact, thwack-sounds, impactsgunsfx)

Ogni sparo ha due file: il colpo (X_1..3, secco e denso) e la coda (X_c, ripresa da lontano, stereo).
Il gioco tiene viva una sola coda per arma: cosi' la raffica resta pulita e l'ultimo colpo rimbomba.
"""
import os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
R = np.random.default_rng(7)

# --- mattoni
def leggi(p, ch=2):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).astype(np.float64); return x.reshape(-1, ch).T if ch > 1 else x
def scrivi(p, x, kb):
    x = np.atleast_2d(x); pk = np.abs(x).max(); assert np.isfinite(x).all() and .05 < pk <= 1.0, (p, pk)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', str(len(x)), '-ar', str(SR), '-i', '-', '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', f'{kb}k', p], input=x.T.astype(np.float32).tobytes(), check=True)
n_ = lambda s: int(round(s * SR))
t_ = lambda s: np.arange(n_(s)) / SR
db = lambda d: 10 ** (d / 20)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, (a, b), 'band', fs=SR, output='sos'), x)
def campana(x, f, g, q=.8):                       # equalizzatore a campana, guadagno in dB
    A = 10 ** (g / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A]); return lfilter(b / a[0], a / a[0], x)
def satura(x, d): return np.tanh(x * d) / np.tanh(d)
def lungo(x, s): n = n_(s); return x[..., :n] if x.shape[-1] >= n else np.concatenate([x, np.zeros(x.shape[:-1] + (n - x.shape[-1],))], -1)
def chiudi(x, da, a):                             # sfuma da..a, poi taglia
    x = lungo(x, a); k = np.clip((np.arange(x.shape[-1]) / SR - da) / (a - da), 0, 1); return x * (.5 + .5 * np.cos(np.pi * k))
def comprime(x, soglia, rapporto, att, ril):      # alza il corpo del suono e lascia passare l'attacco
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(0); e = np.empty_like(m); s = 0.; ka, kr = np.exp(-1 / (att * SR)), np.exp(-1 / (ril * SR))
    for i, v in enumerate(m): s = v + (s - v) * (ka if v > s else kr); e[i] = s
    g = np.minimum(1, (np.maximum(e, 1e-6) / db(soglia)) ** (1 / rapporto - 1)); return x * g
def norma(x, pk=1.0): return x * (pk / np.abs(x).max())
def tetto(x, d, pk=.94): return norma(satura(norma(x), d), pk)
def colpo_basso(f0, f1, d, tf, h=1.6):            # pugno: seno che scende, con armoniche per gli altoparlanti piccoli
    t = t_(d * 5); f = f1 + (f0 - f1) * np.exp(-t / tf); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / d) * np.minimum(1, t / .0012); return satura(x, h)
def sagoma(x, tau, base=.62, picco=.005):          # forma dello sparo: punta secca, poi il corpo che cala
    t = np.arange(len(x)) / SR; return x * np.where(t < picco, 1, base + (1 - base) * np.exp(-(t - picco) / .003)) * np.exp(-np.maximum(0, t - picco) / tau)
def fruscio(d, att=.0008): t = t_(d * 6); return R.normal(size=len(t)) * .33 * np.exp(-t / d) * np.minimum(1, t / att)
def modi(fs, ds, gs, d=None):                     # metallo: seni smorzati con altezze non in armonia
    t = t_(d or max(ds) * 6); return sum(g * np.sin(2 * np.pi * f * t + R.uniform(0, 6)) * np.exp(-t / q) for f, q, g in zip(fs, ds, gs)) * np.minimum(1, t / .0003)
def metti(*l):                                    # l: (suono, guadagno, ritardo)
    n = max(n_(t) + len(x) for x, g, t in l); y = np.zeros(n)
    for x, g, t in l: i = n_(t); y[i:i + len(x)] += x * g
    return y
def vampa(l, g=(1, 1, 1, 1)):                    # corpo dello scoppio: rumore a bande, le basse durano piu' delle alte
    B = ((110, 300, 1.0), (300, 850, .72), (850, 2600, .46), (2600, 9500, .22)); y = np.zeros(n_(l * 6))
    for (a, b, k), q in zip(B, g): z = bp(R.normal(size=len(y) + 4800), a, b)[4800:]; t = np.arange(len(y)) / SR; y += q * z / z.std() * np.exp(-t / (l * k)) * np.minimum(1, t / .0006)
    return y * .25
FB = np.array([35, 85, 173, 354, 707, 1414, 2828, 5657, 11314])
def intona(x, meta, lim=9):                       # porta le bande verso la curva voluta (dB per banda), con mano leggera
    n = 1 << int(np.ceil(np.log2(len(x) + 9600))); X = np.fft.rfft(np.concatenate([np.zeros(4800), x]), n); f = np.fft.rfftfreq(n, 1 / SR); P = np.abs(X) ** 2; e = np.array([P[(f >= c / 1.414) & (f < c * 1.414)].sum() for c in FB]) + 1e-12
    e = 10 * np.log10(e / e.sum()); g = np.clip(np.array(meta) - e, -lim, lim); G = np.interp(np.log(np.maximum(f, 20)), np.log(FB), g); return np.fft.irfft(X * 10 ** (G / 20), n)[4800:4800 + len(x)]
def attacchi(x, soglia=.30, vuoto=.45):           # dove cominciano gli spari in una ripresa
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(0); p = m.max(); out = []; i = 0
    while True:
        j = np.argmax(m[i:] > p * soglia)
        if m[i + j] <= p * soglia: break
        i += j; k = max(0, i - n_(.004)); s = np.argmax(m[k:i + 1] > p * .05) + k; out.append(max(0, s - 24)); i += n_(vuoto)
        if i >= len(m) - 100: break
    return out

# --- spari: ripresa vicina, ripresa a media distanza, pugno basso
ARMI = {
    'falco': dict(tau=0.052, meta=(-15, -9, -6, -6, -7, -8, -10.5, -13, -19), vampa=(.042, (1, 1, .9, .7)), v=['AR-15/D_32P', 'AK-47/C_28P'], m=['AR-15/D_24P', 'AK-47/C_31P'], basso=(135, 52, .050, .020), kb=.85, corpo=(260, 4.5), aria=(3400, 3.0), d=2.6, l=.30, coda=1.9, cl=6500, tono=1.0),
    'nibbio': dict(tau=0.043, meta=(-22, -12, -8, -6, -6.5, -7, -9, -12, -17), vampa=(.026, (.8, 1, 1, .9)), v=['Carl Gustav M45/G_31P', 'PPSh/P_30P'], m=['Carl Gustav M45/G_20P', 'PPSh/P_16P'], basso=(170, 72, .030, .014), kb=.62, corpo=(330, 4.0), aria=(4200, 3.5), d=2.2, l=.20, coda=1.4, cl=7000, tono=1.06),
    'vespa': dict(tau=0.060, meta=(-20, -10, -6.5, -5.5, -7, -8, -10, -13, -19), vampa=(.036, (1, 1, .9, .7)), v=['1911/A_42P', 'Walther PPQ/X_39P'], m=['1911/A_34P', 'Walther PPQ/X_31P'], basso=(155, 62, .042, .018), kb=.78, corpo=(290, 4.5), aria=(3800, 3.0), d=2.4, l=.28, coda=1.6, cl=6500, tono=.97),
    'toro': dict(tau=0.092, meta=(-10, -7, -5.5, -6.5, -8, -9.5, -12, -15, -21), vampa=(.075, (1.2, 1, .8, .6)), v=['Nova/O_21P', 'CD/H_21P'], m=['Nova/O_17P', 'Mossberg/N_26P'], basso=(110, 40, .095, .035), kb=1.05, corpo=(200, 5.0), aria=(2900, 2.5), d=3.4, l=.50, coda=2.3, cl=5200, tono=.92),
    'lince': dict(tau=0.11, meta=(-9, -7, -6, -7, -8, -9, -11, -13, -18), vampa=(.085, (1.1, 1, .9, .8)), v=['Tikka/W_29P', 'Springfield'], m=['Tikka/W_24P', 'Mosin Nagant/M_26P'], basso=(120, 36, .120, .030), kb=1.05, corpo=(190, 4.5), aria=(3100, 4.0), d=3.2, l=.55, coda=3.0, cl=5600, tono=.95),
    'vipera': dict(tau=0.047, meta=(-17, -10, -7, -6, -6.5, -7.5, -9.5, -12, -17), vampa=(.036, (.9, 1, .95, .8)), v=['SKS/U_19P', 'AR-15/D_32P'], m=['SKS/U_14P', 'AR-15/D_24P'], basso=(150, 58, .042, .018), kb=.78, corpo=(300, 4.5), aria=(3700, 3.5), d=2.6, l=.26, coda=1.8, cl=6800, tono=1.08),
    'orso': dict(tau=0.062, meta=(-12, -7.5, -5.5, -6, -7.5, -9, -11.5, -14, -20), vampa=(.052, (1.2, 1, .9, .7)), v=['AK-47/C_28P', 'Tikka/W_29P'], m=['AK-47/C_31P', 'Tikka/W_24P'], basso=(120, 44, .062, .024), kb=1.0, corpo=(215, 5.0), aria=(3000, 3.0), d=3.0, l=.34, coda=2.1, cl=5800, tono=.88),
    'airone': dict(tau=0.084, meta=(-12, -8, -6, -6.5, -7.5, -8.5, -10.5, -12.5, -18), vampa=(.062, (1.1, 1, .9, .8)), v=['SKS/U_19P', 'Tikka/W_29P'], m=['SKS/U_14P', 'Mosin Nagant/M_26P'], basso=(128, 42, .080, .026), kb=.95, corpo=(230, 4.5), aria=(3300, 4.0), d=3.0, l=.44, coda=2.6, cl=6000, tono=1.02),
    'ariete': dict(tau=0.080, meta=(-13, -8, -6, -6, -7, -8, -10, -12.5, -18), vampa=(.058, (1.1, 1, .9, .8)), v=['Smith & Wesson 642/V_27P', '1911/A_42P'], m=['Smith & Wesson 642/V_22P', 'Ruger Single Six/S_11P'], basso=(140, 44, .078, .026), kb=1.0, corpo=(225, 5.0), aria=(3500, 4.0), d=3.1, l=.42, coda=2.4, cl=6000, tono=.84),
    'cinghiale': dict(tau=0.108, meta=(-8.5, -6, -5.5, -6.5, -8.5, -10, -12.5, -15.5, -21), vampa=(.092, (1.3, 1, .8, .6)), v=['Model 12/K_22P', 'Nova/O_21P'], m=['Model 12/K_17P', 'Mossberg/N_26P'], basso=(102, 35, .115, .040), kb=1.12, corpo=(180, 5.0), aria=(2700, 2.5), d=3.6, l=.58, coda=2.7, cl=4800, tono=.86),
    # silenziata: soffio sordo e il battito dell'otturatore, che altrimenti lo scoppio coprirebbe
    'gufo': dict(tau=0.030, meta=(-30, -15, -8, -5.5, -5.5, -7.5, -10, -13, -19), vampa=(.020, (.8, 1, .8, .35)), v=['Savage 10 .300 Blackout/T_27P', 'Ruger Mark III/R_35P'], m=['Savage 10 .300 Blackout/T_17P', 'Ruger Mark III/R_30P'], basso=(190, 95, .020, .010), kb=.42, corpo=(420, 4.0), aria=(2600, 2.0), d=1.7, l=.19, coda=.7, cl=3200, tono=.92, clac=(1180, .042)),
    # lanciagranate: la carica e' piccola, si sente il tubo vuoto
    'riccio': dict(tau=0.072, meta=(-14, -5.5, -4.5, -6, -9.5, -13, -17, -21, -27), vampa=(.060, (1.3, 1, .4, .15)), v=['Model 12/K_17P', 'Nova/O_17P'], m=['Model 12/K_22P', 'Mossberg/N_26P'], basso=(205, 62, .080, .030), kb=1.5, corpo=(240, 6.0), aria=(1800, 1.0), d=2.4, l=.36, coda=.9, cl=2400, tono=.80, clac=(520, .010)),
}
def ricampiona(x, r): n = int(x.shape[-1] / r); i = np.arange(n) * r; return np.interp(i, np.arange(x.shape[-1]), x)
def sparo(k, spari, out):
    A = ARMI[k]; V, M = [], []
    for l, dst in ((A['v'], V), (A['m'], M)):
        for f in l:
            p = os.path.join(spari, f + '.wav' if f != 'Springfield' else '1917/B_24P.wav'); x = leggi(p)
            for i in attacchi(x)[:3]: dst.append(x[:, i:i + n_(4)])
    fatti = 0
    for i in range(3):
        a = norma(V[i % len(V)][i % 2]); b = norma(M[(i + 1) % len(M)][0]); r = A['tono'] * (1 + (i - 1) * .018); a, b = ricampiona(a, r), ricampiona(b, r)
        x = metti((lungo(a, A['l'] + .1), 1, 0), (lungo(b, A['l'] + .1), .8, 0), (vampa(*A['vampa']), .95, .0004)); x = hp(x, 45); f, g = A['corpo']; x = campana(x, f, g); x = campana(x, *A['aria'])
        x = norma(comprime(norma(x), -20, 3.5, .003, .075)); x = metti((x, 1, 0), (colpo_basso(*A['basso']), A['kb'] * .62, .0010), (hp(fruscio(.0022), 2500), .5, 0)); x = lungo(x, A['l'])
        if 'clac' in A: f, d = A['clac']; x = lungo(metti((x, 1, 0), (norma(metti((modi([f, f * 1.63, f * 2.71, f * 4.1], [.016, .012, .008, .005], [1, .7, .5, .35]), 1, 0), (hp(fruscio(.0025), 1800), .8, 0))), .42, d)), A['l'])
        for _ in range(3): x = tetto(intona(x, A['meta'], 6), A['d'])
        x = chiudi(sagoma(x, A['tau']), A['l'] * .55, A['l']); scrivi(os.path.join(out, f'{k}_{i + 1}.mp3'), norma(x, .94), 112); fatti += 1
    # coda: la ripresa lontana senza il suo scoppio, piu' l'eco diffusa dell'isola; compressa perche' si senta sotto la raffica
    n = n_(A['coda']); t = np.arange(n) / SR; b = lungo(M[0], A['coda'] + 1); b = np.stack([lungo(ricampiona(c / np.abs(c).max(), A['tono']), A['coda']) for c in b]); src = b[0][:n_(.05)]; eco = []
    for c in range(2):
        z = R.normal(size=n) * np.exp(-t / (A['coda'] * .15)) * np.minimum(1, t / .05); z = lp(z, 2600) + .30 * bp(R.normal(size=n), 900, 5000) * np.exp(-t / (A['coda'] * .06)); z /= z.std()
        for d, g in ((.085, 9), (.17, 7), (.31, 6), (.52, 3.5)): j = n_(d * (1 + R.uniform(-.12, .12))); m = min(n - j, n_(.09)); q = np.arange(m) / SR; z[j:j + m] += lp(R.normal(size=m), 1800) * np.minimum(1, q / .012) * np.exp(-q / .022) * g * .55
        eco.append(np.fft.irfft(np.fft.rfft(z, 2 * n) * np.fft.rfft(src, 2 * n), 2 * n)[:n])
    eco = np.stack(eco); eco /= np.abs(eco).max(); b = b * np.clip((t - .012) / .05, .10, 1); b = b * np.exp(-t / (A['coda'] * .22)); b = b / np.abs(b[:, n_(.07):]).max() * .45 + eco * .9; b = np.stack([hp(lp(campana(c, 240, 4), A['cl'], 1), 60) for c in b])
    b = comprime(b / np.abs(b).max(), -20, 1.8, .006, .12) * np.exp(-t / (A['coda'] * .42)); b = tetto(b, 1.5, .9); b = chiudi(b, A['coda'] * .45, A['coda']); scrivi(os.path.join(out, f'{k}_c.mp3'), b, 112)
    return k

# --- colpi e meccanica
def colpi(nome, imp, out):
    q = lambda f: leggi(os.path.join(imp, f), 1)
    def carne(i):
        x = norma(q(f'qub7/qubodupImpact/qubodupImpactMeat0{1 + i % 2}.flac')); return ricampiona(x[attacchi(x)[0]:], [1.0, .92, 1.12, 1.04][i])
    def botta(i, s=1): x = norma(q('thwack/PCM/thwack-%02d.wav' % [2, 6, 7, 2][i])); return ricampiona(x[attacchi(x)[0]:], [1.0, 1.1, .95, .86][i] * s)
    tac = lambda f=3000, d=.004: norma(bp(fruscio(d, .0003), f * .6, f * 1.7))
    S = lambda n, x, kb=96: scrivi(os.path.join(out, n + '.mp3'), x, kb)
    if nome == 'corpo':                           # proiettile nel corpo: schiocco, tonfo, stoffa
        for i in range(4):
            x = metti((tac(2600 + i * 250), .75, 0), (botta(i), .85, .001), (campana(carne(i), 1500, 4), .55, .002), (colpo_basso(230 - i * 12, 95, .030, .016, 2.2), .55, .001)); x = intona(campana(hp(x, 70), 420, 3), (-30, -9, -5, -5.5, -8, -7.5, -9, -11, -16), 8)
            S(f'corpo_{i + 1}', chiudi(sagoma(tetto(comprime(norma(x), -16, 3, .0015, .05), 2.4), .062, .9), .10, .22))
    if nome == 'boato':                           # granata: schianto, palla d'aria bassa, calcinacci che ricadono
        sasso = norma(q('qub7/qubodupImpact/qubodupImpactStone.flac')); sasso = sasso[attacchi(sasso)[0]:]
        for i in range(2):
            x = metti((vampa(.17, (1.4, 1.1, .8, .45)), 1.2, 0), (hp(fruscio(.005), 1800), .9, 0), (ricampiona(sasso, .34 + i * .05), .8, .002), (colpo_basso(98 - i * 8, 27, .30, .075, 2.6), 1.25, .001)); x = norma(comprime(norma(x), -20, 3.2, .004, .12)); x = tetto(intona(hp(x, 26), (-5, -5, -6, -7.5, -10, -12, -14.5, -17, -22), 6), 3.2)
            x = sagoma(lungo(x, 1.5), .30, .8); det = [(norma(ricampiona(sasso, R.uniform(.9, 1.9))) * R.uniform(.3, 1), .17 * np.exp(-t * 1.2), t) for t in np.sort(R.uniform(.22, 1.05, 11))]; x = lungo(metti((x, 1, 0), *det), 1.5); S(f'boato_{i + 1}', chiudi(tetto(x, 1.4), .9, 1.5), 112)
        n = n_(4.2); t = np.arange(n) / SR; o = []
        for c in range(2):
            z = lp(R.normal(size=n), 420) * 3 * np.exp(-t / .75) + bp(R.normal(size=n), 300, 1800) * .8 * np.exp(-t / .32); z *= np.minimum(1, t / .06)
            for d, g in ((.12, 1.2), (.27, 1.0), (.46, .8), (.78, .6), (1.3, .35)): j = n_(d * (1 + R.uniform(-.1, .1))); m = min(n - j, n_(.5)); w = np.arange(m) / SR; z[j:j + m] += lp(R.normal(size=m), 900) * 2.4 * np.minimum(1, w / .03) * np.exp(-w / .11) * g
            o.append(hp(z, 32))
        o = np.stack(o); S('boato_c', chiudi(tetto(comprime(o / np.abs(o).max(), -22, 2.4, .01, .25), 1.5, .9), 2.2, 4.2), 112)
    if nome == 'testa':                           # testa: elmo che suona, osso, tonfo corto
        for i in range(2):
            k = 1 + i * .05; din = modi([1720 * k, 2630 * k, 3910 * k, 5480 * k, 7350 * k], [.085, .11, .070, .045, .025], [.55, 1, .7, .45, .3]); x = metti((tac(4200, .003), 1, 0), (din, .50, .0005), (botta(0, 1.25), .75, .001), (carne(i), .45, .003), (colpo_basso(260, 110, .030, .012, 2.4), .5, .001)); x = intona(hp(x, 70), (-32, -12, -7, -8, -10, -7, -4.5, -8, -14), 8)
            S(f'testa_{i + 1}', chiudi(sagoma(tetto(hp(x, 80), 2.0), .10, .8), .22, .42))
    if nome == 'corazza':                         # piastra che regge: ceramica e tela, sorda, poco squillo
        for i in range(3):
            k = 1 + (i - 1) * .06; x0 = norma(q('qub7/qubodupImpact/qubodupImpactStone.flac')); x0 = ricampiona(x0[attacchi(x0)[0]:], 1.25 * k); x = metti((tac(3300, .003), .8, 0), (x0, .8, 0), (modi([940 * k, 1510 * k, 2380 * k, 3270 * k], [.028, .034, .022, .015], [1, .8, .6, .4]), .42, .001), (colpo_basso(200, 105, .028, .014, 2), .45, .001)); x = intona(hp(x, 70), (-30, -10, -5.5, -7, -7, -6, -8, -12, -17), 8)
            S(f'corazza_{i + 1}', chiudi(tetto(hp(x, 80), 2.2), .09, .20))
    if nome == 'rotta':                           # piastra che cede: schianto e schegge
        x0 = norma(q('qub7/qubodupImpact/qubodupImpactStone.flac')); l = [(tac(3000, .006), 1, 0), (x0[attacchi(x0)[0]:], .9, 0), (colpo_basso(180, 58, .060, .025, 2.4), 1, .001), (bp(fruscio(.045), 1800, 9000), .55, .002)]
        for j in range(26): t = .008 + .26 * (j / 26) ** 1.5; f = R.uniform(2300, 7200); l.append((modi([f, f * 1.52, f * 2.2], [.012 + R.uniform(0, .03), .012, .008], [1, .6, .4], .12), .30 * (1 - t * 2.4) * R.uniform(.5, 1), t))
        S('rotta', chiudi(tetto(intona(hp(metti(*l), 60), (-22, -10, -7, -9, -9, -9, -6, -6, -11), 9), 2.0), .30, .52), 112)
    if nome == 'uccide':                          # eliminazione: tonfo pesante, osso, un rintocco basso che resta
        for i, testa in enumerate((0, 1)):
            c = norma(q('impz/Impacts/Impact Gun 5.wav')); c = lp(c[attacchi(c, .2)[0]:][:n_(.6)], 900); rint = modi([392, 587.3, 784, 1175, 1762], [.20, .17, .13, .08, .05], [1, .75, .55, .30, .16], .8)
            l = [(tac(2800, .005), 1, 0), (botta(3, .92), 1, .001), (carne(1), .7, .003), (c, .75, .002), (colpo_basso(165, 46, .085, .030, 2.4), 1.05, .001), (rint, .26, .050), (rint[:n_(.5)], .16, .125)]
            if testa: l.append((modi([1720, 2630, 3910, 5480, 7350], [.12, .15, .10, .06, .03], [.55, 1, .7, .45, .3]), .42, .0005))
            S('uccide_t' if testa else 'uccide', chiudi(sagoma(tetto(intona(hp(metti(*l), 38), (-12, -7, -5.5, -7, -8, -9, -10 + 4 * testa, -13, -18), 9), 2.2), .20, .8), .42, .80), 112)
    if nome == 'preso':                           # colpito io: tonfo addosso, ovattato
        for i in range(2): x = metti((lp(botta(i + 1, .8), 2600), 1, 0), (carne(1), .45, .002), (colpo_basso(150, 50, .070, .025, 2.6), 1.1, 0), (tac(1600, .004), .6, 0)); S(f'preso_{i + 1}', chiudi(sagoma(tetto(intona(hp(x, 45), (-13, -7, -5, -6, -8, -11, -15, -20, -28), 9), 2.4), .09, .8), .16, .34))
    if nome == 'muri':                            # proiettili sulle cose
        P = {'muro': ('Stone', 1.35, 900, 3), 'legno': ('Wood', 1.2, 500, 3), 'ferro': ('Metal', 1.3, 2200, 3), 'terra': ('Stone', .8, 260, 2)}
        for m, (f, r, fb, g) in P.items():
            for i in range(2):
                x0 = norma(q(f'qub7/qubodupImpact/qubodupImpact{f}.flac')); x0 = ricampiona(x0[attacchi(x0)[0]:], r * (1 + i * .12)); x = [(campana(x0, fb, g), .9, 0), (tac(3800 if m != 'terra' else 900, .004), 1, 0)]
                if m == 'muro': x += [(bp(fruscio(.030), 1400, 7500), .45, .001)] + [(tac(R.uniform(2500, 6000), .002), R.uniform(.08, .22), R.uniform(.03, .22)) for _ in range(9)]
                if m == 'legno': x += [(modi([310, 520, 890, 1430], [.030, .024, .016, .01], [1, .8, .6, .4]), .5, 0), (bp(fruscio(.012), 1500, 5000), .4, .002)]
                if m == 'ferro': x += [(modi([1130, 1870, 2960, 4310, 6120], [.12, .15, .10, .06, .04], [.7, 1, .8, .5, .4]), .45, 0)]
                if m == 'terra': x += [(lp(fruscio(.040), 1600), .9, 0), (colpo_basso(120, 60, .03, .012), .7, 0)]
                x = tetto(hp(metti(*x), 60), 1.8); S(f'{m}_{i + 1}', chiudi(x, .16, .34 if m != 'ferro' else .5), 80)
        for i in range(2):                        # rimbalzo: fischio che scende e gira
            t = t_(.55); f = (3300 + i * 700) * np.exp(-t * 1.9) + 500; w = np.sin(2 * np.pi * np.cumsum(f * (1 + .03 * np.sin(2 * np.pi * 38 * t))) / SR) * (.6 + .4 * np.sin(2 * np.pi * 38 * t)); S(f'fischio_{i + 1}', chiudi(norma(w * np.exp(-t / .16) + bp(fruscio(.10), 2500, 6000)[:len(t)] * .3 if len(fruscio(.10)) >= len(t) else w * np.exp(-t / .16), .8), .3, .55), 80)
    if nome == 'ferri':                           # meccanica: scatti, pompa, otturatore, bossoli
        cl = lambda f, d, g=1: metti((tac(f * 1.6, .003), .8 * g, 0), (modi([f, f * 1.47, f * 2.09, f * 2.9, f * 4.1], [d, d * .8, d * .6, d * .4, d * .3], [1, .8, .7, .5, .3]), .5 * g, 0), (colpo_basso(230, 120, .014, .006), .55 * g, 0))
        striscia = lambda d, a, b: bp(fruscio(d * 3, d * .4)[:n_(d)], a, b) * np.sin(np.pi * np.linspace(0, 1, n_(d))) ** .7
        S('scatto_1', chiudi(tetto(cl(1250, .020), 1.8), .08, .16), 80); S('scatto_2', chiudi(tetto(cl(860, .028), 1.8), .10, .20), 80); S('scatto_3', chiudi(tetto(cl(1900, .012), 1.8), .05, .12), 80)
        S('pompa', chiudi(tetto(metti((striscia(.10, 700, 3800), 1.1, 0), (cl(620, .030), 1, .10), (striscia(.09, 900, 4500), 1.0, .19), (cl(780, .034), 1.15, .285)), 2.0), .42, .55), 96)
        S('leva', chiudi(tetto(metti((cl(1500, .014), .7, 0), (striscia(.11, 1200, 5000), .8, .06), (cl(820, .026), 1, .19), (striscia(.12, 1000, 4600), .8, .29), (cl(960, .028), 1.05, .41), (cl(1650, .012), .8, .50)), 1.9), .60, .74), 96)
        for i in range(2):
            l = [(modi([4150 * k, 6230 * k, 8900 * k, 11200 * k], [.045, .035, .022, .012], [1, .8, .5, .3], .25), g, t) for k, g, t in ((1 + i * .07, 1, 0), (1.03 + i * .07, .6, .095 + i * .02), (.98 + i * .07, .38, .155 + i * .02), (1.01 + i * .07, .22, .190 + i * .02))]; S(f'bossolo_{i + 1}', chiudi(norma(metti(*l), .8), .25, .42), 80)
    return nome
def uno(a): return sparo(*a[1:]) if a[0] == 's' else colpi(*a[1:])

if __name__ == '__main__':
    spari, imp, out = sys.argv[1:4]; solo = set(sys.argv[4:]); os.makedirs(out, exist_ok=True)
    L = [('s', k, spari, out) for k in ARMI] + [('c', n, imp, out) for n in ('corpo', 'boato', 'testa', 'corazza', 'rotta', 'uccide', 'preso', 'muri', 'ferri')]
    with Pool(4) as p:
        for n in p.imap_unordered(uno, [x for x in L if not solo or x[1] in solo]): print(n, flush=True)
