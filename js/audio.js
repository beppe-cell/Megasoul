// Suoni. Spari, colpi e meccanica sono campioni montati a strati da tools/suoni/suoni.py; passi, vento e avvisi sono sintetizzati.
// Catena: spari e mondo in due canali che si abbassano quando un colpo va a segno, poi un limitatore; la conferma del colpo passa sopra a tutto.
import { WK, WEAPONS } from './weapons.js';
const V = window.ASSET_V || ''; let C = null, out, sp, hb, rev, noise, amb; const B = {}, code = new Map(); export const A = { vol: .8, L: [0, 0, 0], yaw: 0 };
const G = { falco: [.80, .145], vipera: [.86, .16], orso: [.92, .17], nibbio: [.72, .115], gufo: [.52, .035], vespa: [.98, .20], ariete: [1.32, .36], toro: [1.35, .34], cinghiale: [1.48, .40], airone: [1.16, .32], lince: [1.45, .46], riccio: [.95, .10] };   // volume del colpo e della coda
const NOMI = [...WK.flatMap((k) => [k + '_1', k + '_2', k + '_3', k + '_c']), 'corpo_1', 'corpo_2', 'corpo_3', 'corpo_4', 'testa_1', 'testa_2', 'corazza_1', 'corazza_2', 'corazza_3', 'rotta', 'uccide', 'uccide_t', 'preso_1', 'preso_2',
  'muro_1', 'muro_2', 'legno_1', 'legno_2', 'ferro_1', 'ferro_2', 'terra_1', 'terra_2', 'fischio_1', 'fischio_2', 'scatto_1', 'scatto_2', 'scatto_3', 'pompa', 'leva', 'bossolo_1', 'bossolo_2', 'boato_1', 'boato_2', 'boato_c'];
const rn = (a, b) => a + Math.random() * (b - a), un = (n, k) => `${n}_${1 + (Math.random() * k | 0)}`;

export function unlock() {
  if (C) { if (C.state !== 'running') C.resume(); return; }
  const X = window.AudioContext || window.webkitAudioContext; if (!X) return; try { C = new X({ latencyHint: 'interactive' }); } catch { C = new X(); } monta(C, C.destination);
  for (const n of NOMI) fetch(`assets/sfx/${n}.mp3${V}`).then((r) => r.arrayBuffer()).then((b) => C.decodeAudioData(b)).then((b) => { B[n] = pronto(b); }).catch(() => {});
}
// il formato mp3 mette un vuoto davanti: si parte dal primo campione vero, senza ritardo fra dito e scoppio
function pronto(b) { const x = b.getChannelData(0); let m = 0, i = 0; for (let j = 0; j < x.length; j++) m = Math.max(m, Math.abs(x[j])); while (i < x.length && Math.abs(x[i]) < m * .04) i++; return { b, o: Math.max(0, i - 24) / b.sampleRate }; }
function monta(ctx, dest) {
  C = ctx; const gain = (g, to) => { const n = C.createGain(); n.gain.value = g; n.connect(to); return n; }, press = (t, r, a, l, to) => { const n = C.createDynamicsCompressor(); n.threshold.value = t; n.ratio.value = r; n.knee.value = 4; n.attack.value = a; n.release.value = l; n.connect(to); return n; };
  A.master = gain(A.vol, dest); const lim = press(-3, 20, .001, .07, A.master), col = press(-9, 2.5, .008, .10, lim); sp = gain(.72, col); out = gain(.85, col); hb = gain(.80, lim);
  noise = C.createBuffer(1, C.sampleRate * 2, C.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  // eco di stanza: primi rimbalzi dei muri, poi mezza coda di secondo
  const ir = C.createBuffer(2, C.sampleRate * .75, C.sampleRate); for (let c = 0; c < 2; c++) { const x = ir.getChannelData(c); let l = 0; for (let i = 0; i < x.length; i++) { const t = i / C.sampleRate; l += (Math.random() * 2 - 1 - l) * (.55 - Math.min(.38, t)); x[i] = l * Math.exp(-t * 8) * Math.min(1, t / .006); } for (const [t, g] of [[.007, .9], [.013, .7], [.021, .6], [.034, .4], [.048, .3]]) x[(t * (1 + c * .11) * C.sampleRate) | 0] += g; } rev = C.createConvolver(); rev.buffer = ir; rev.connect(gain(.55, col));
}
export function setVol(v) { A.vol = v; if (C) A.master.gain.setTargetAtTime(v, C.currentTime, .05); }
export function listen(p, yaw) { A.L = [p.x, p.y, p.z]; A.yaw = yaw; }
function place(p, ref = 14) { if (!p) return { g: 1, pan: 0, d: 0 }; const dx = p.x - A.L[0], dy = p.y - A.L[1], dz = p.z - A.L[2], d = Math.hypot(dx, dy, dz), s = Math.sin(A.yaw), c = Math.cos(A.yaw), r = (dx * c - dz * s) / (d || 1); return { g: ref / (ref + d), pan: Math.max(-1, Math.min(1, r)) * Math.min(1, d / 3) * .85, d }; }
function chain(g, pan, lp, wet = 0, to = out) { const N = C.createGain(); N.gain.value = g; let n = N; if (lp && lp < 18000) { const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = lp; n.connect(f); n = f; } const P = pan && C.createStereoPanner ? C.createStereoPanner() : null; if (P) { P.pan.value = pan; n.connect(P); n = P; } n.connect(to); if (wet) { const w = C.createGain(); w.gain.value = wet; n.connect(w); w.connect(rev); } return N; }
// suona un campione: g volume, r velocita', t attesa, to canale
function play(n, g, { r = 1, t = 0, pan = 0, lp = 0, wet = 0, to = out } = {}) { const b = B[n]; if (!C || !b || g < .004) return null; const o = chain(g, pan, lp, wet, to), s = C.createBufferSource(); s.buffer = b.b; s.playbackRate.value = r; s.connect(o); s.start(C.currentTime + t, b.o); return o; }
function giu(n, k, t, dur) { const T = C.currentTime + t, g = n.gain, g0 = n === sp ? .72 : .85; g.cancelScheduledValues(T); g.setTargetAtTime(k * g0, T, .004); g.setTargetAtTime(g0, T + dur, .05); }
function nz(g, pan, f, q, a, d, t = 0, type = 'bandpass', lp, f2) { if (!C || g < .004) return; const o = chain(1, pan, lp), e = C.createGain(), fl = C.createBiquadFilter(), T = C.currentTime + t; fl.type = type; fl.frequency.setValueAtTime(f, T); if (f2) fl.frequency.exponentialRampToValueAtTime(f2, T + a + d); fl.Q.value = q; e.gain.setValueAtTime(0.0001, T); e.gain.linearRampToValueAtTime(g, T + a); e.gain.exponentialRampToValueAtTime(.0001, T + a + d); const s = C.createBufferSource(); s.buffer = noise; s.connect(fl); fl.connect(e); e.connect(o); s.start(T, Math.random() * 1.5, a + d + .05); }
function tone(g, pan, f, f2, d, t = 0, type = 'sine', lp) { if (!C || g < .003) return; const o = chain(1, pan, lp), e = C.createGain(), s = C.createOscillator(), T = C.currentTime + t; s.type = type; s.frequency.setValueAtTime(f, T); s.frequency.exponentialRampToValueAtTime(f2, T + d); e.gain.setValueAtTime(.0001, T); e.gain.linearRampToValueAtTime(g, T + .004); e.gain.exponentialRampToValueAtTime(.0001, T + d); s.connect(e); e.connect(o); s.start(T); s.stop(T + d + .02); }

// Sparo. p null = il mio. Una coda sola per tiratore: la nuova spegne la vecchia, cosi' la raffica e' netta e l'ultimo colpo rimbomba.
export function shot(k, p, inside, chi = 0) {
  if (!C) return; const wp = WEAPONS[k], q = place(p, wp.quiet ? 5 : 26); if (q.g < .03 || (p && wp.quiet && q.d > wp.quiet * 2.6)) return; const far = Math.min(1, q.d / 130), t = p ? q.d / 700 : 0, [g, c] = G[k], v = p ? q.g * 1.1 : 1, lp = p ? 18000 * Math.pow(1 - far * .93, 2) + 500 : 0, tono = rn(.975, 1.025);
  if (far < .92) play(un(k, 3), g * v * (1 - far * .75), { r: tono, t, pan: q.pan, lp, wet: inside ? .55 : 0, to: sp });
  const old = code.get(chi); if (old) old.gain.setTargetAtTime(0, C.currentTime + t, .028); const n = play(k + '_c', c * v * (inside ? .30 : 1) * (1 + far * .9), { r: tono, t: t + .012, pan: q.pan * .6, lp: p ? lp * 1.3 : 0, to: sp }); if (n) code.set(chi, n); else code.delete(chi);
  if (!p) { giu(out, .5, 0, .06); if (wp.mech === 'shell') play('pompa', .30, { t: .27, r: rn(.98, 1.03) }); else if (wp.mech === 'lever') play('leva', .30, { t: .33, r: .8 }); }
}
// Granata: botto secco vicino, tuono lungo da lontano; chi e' a pochi metri sente il mondo ovattarsi per un attimo
export function scoppio(p) {
  if (!C) return; const q = place(p, 34), far = Math.min(1, q.d / 160), t = q.d / 700, lp = 18000 * Math.pow(1 - far * .92, 2) + 420; if (far < .95) play(un('boato', 2), 1.7 * q.g * (1 - far * .7), { r: rn(.94, 1.06), t, pan: q.pan, lp, to: hb });
  play('boato_c', .85 * q.g * (1 + far), { r: rn(.94, 1.04), t: t + .02, pan: q.pan * .5, lp: lp * 1.2, to: sp }); if (q.d < 16) { const k = 1 - q.d / 16; giu(sp, 1 - .6 * k, t + .05, .25 + k * .5); giu(out, 1 - .75 * k, t + .05, .25 + k * .8); }
}
// Colpo a segno. n = colpi di fila su quel bersaglio: ognuno un filo piu' acuto. Il mio sparo si abbassa un istante per farlo sentire.
export function segno(o, d = 0, n = 0) {
  if (!C) return; const t = .016 + Math.min(.07, d / 900), r = (1 + Math.min(.16, n * .02)) * rn(.985, 1.015), to = hb;
  if (o.kill) { play(o.head ? 'uccide_t' : 'uccide', 1.0, { t, to }); if (o.head) play(un('testa', 2), .5, { t, to }); giu(sp, .28, t, .20); return; }
  if (o.brk) { play('rotta', .92, { t, to }); play(un('corpo', 4), .4, { t, to }); giu(sp, .38, t, .14); return; }
  if (o.head) play(un('testa', 2), .92, { t, r, to }); else if (o.armor) play(un('corazza', 3), .74, { t, r, to }); else play(un('corpo', 4), .86, { t, r, to });
  giu(sp, .5, t, .06);
}
// Colpito io
export function preso(armor, brk) { if (!C) return; play(un('preso', 2), .95, { r: rn(.94, 1.06), to: hb }); if (brk) play('rotta', .75, { r: .86, to: hb }); else if (armor) play(un('corazza', 3), .55, { r: .8, to: hb }); giu(sp, .5, 0, .10); giu(out, .5, 0, .16); }
// Proiettile su muro, legno, ferro, terra; ogni tanto rimbalza e fischia
let nI = 0, tI = 0;
export function impact(sf, p) { if (!C) return; const T = C.currentTime; if (T - tI > .05) { tI = T; nI = 0; } if (nI++ > 2) return; const q = place(p, 9), t = q.d / 420, lp = 16000 / (1 + q.d * .05), n = { muro: 'muro', legno: 'legno', ferro: 'ferro' }[sf] || 'terra'; if (q.d > 70) return; play(un(n, 2), .72 * q.g, { r: rn(.88, 1.16), t, pan: q.pan, lp }); if (n !== 'terra' && n !== 'legno' && Math.random() < .14) play(un('fischio', 2), .20 * q.g, { r: rn(.8, 1.25), t: t + .01, pan: q.pan, lp }); }
export function casing(sf, g = 1) { play(un('bossolo', 2), (sf === 'terra' || sf === 'acqua' ? .035 : .12) * g, { r: rn(.88, 1.12) * (g > 1 ? .62 : 1), t: rn(.36, .46), pan: .35, lp: sf === 'terra' ? 5000 : 0 }); }
export function whiz(p) { const q = place(p, 5); nz(.5 * q.g, q.pan, 5200, 4, .008, .10, 0, 'bandpass', 0, 1800); nz(.35 * q.g, q.pan, 2600, 1, .001, .03); }
export function step(sf, p, run, me) { if (!C) return; const q = place(p, 6), g = (me ? .13 : .34 * q.g) * (run ? 1.35 : 1); if (g < .012) return; const f = { muro: [1500, 1.2], legno: [620, 2], ferro: [1900, 3], terra: [420, .8], acqua: [900, .7] }[sf] || [900, 1]; nz(g, q.pan, f[0] * (.85 + Math.random() * .3), f[1], .004, .07); tone(g * .7, q.pan, 95, 48, .06); if (sf === 'ferro') tone(g * .25, q.pan, 720 + Math.random() * 200, 640, .12, 0, 'triangle'); if (sf === 'acqua') nz(g, q.pan, 2300, .6, .02, .18); }
const seq = (l) => l.forEach(([t, n, g, r]) => play('scatto_' + n, g, { t, r: r * rn(.97, 1.03), pan: .12 }));
export function reload(k, t) {
  if (!C) return; const w = WEAPONS[k], p = w.pistol ? 1.2 : w.quiet ? 1.12 : k === 'orso' ? .82 : 1;
  if (w.mech === 'shell') return seq([[t * .35, 3, .30, 1], [t * .5, 1, .42, .9]]);
  if (w.mech === 'lever') return seq([[t * .24, 1, .36, 1.1], [t * .58, 2, .46, 1], [t * .76, 1, .40, .9], [t * .97, 2, .44, 1.1]]);
  if (w.mech === 'cyl') { seq([[t * .11, 1, .44, 1.25], [t * .29, 3, .40, 1.1], [t * .62, 3, .34, .95], [t * .69, 1, .36, 1.05], [t * .84, 2, .56, 1.2]]); for (let i = 0; i < 4; i++) play(un('bossolo', 2), .16, { t: t * .40 + .30 + i * .05, r: rn(.8, .95), pan: rn(-.2, .3) }); return; }
  if (w.mech === 'open') { const b = w.nade ? .74 : .92; return seq([[t * .08, 2, .52, b], [t * .11, 1, .30, b * .8], [t * .24, 3, .36, b], [t * .66, 1, .46, b * .85], [t * .70, 3, .26, b], [t * .89, 2, .68, b * .82]]); }
  if (w.mech === 'belt') { seq([[t * .10, 1, .44, .9], [t * .19, 3, .34, .8], [t * .26, 1, .36, .7], [t * .57, 2, .56, .72], [t * .73, 2, .62, .86]]); play('leva', .42, { t: t * .83, r: .78 }); return; }
  seq([[t * .23, 3, .38, p], [t * .27, 1, .22, .8 * p], [t * .58, 2, .50, p], [t * .61, 3, .24, .8 * p], [t * .84, 1, .40, p], [t * .91, 2, .52, 1.12 * p]]);
}
export const ui = { click: () => { nz(.10, 0, 3200, 2, .001, .03); tone(.05, 0, 880, 660, .05); }, take: () => { nz(.16, 0, 1500, 2, .003, .06); tone(.09, 0, 620, 930, .09, .02); }, plate: () => { play('corazza_2', .38, { r: .85 }); play('scatto_2', .34, { t: .13 }); }, dry: () => play('scatto_3', .42, { r: 1.35, pan: .1 }), siren: () => { for (let i = 0; i < 3; i++) { tone(.13, 0, 430, 640, .5, i * 1.0, 'sawtooth', 1300); tone(.13, 0, 640, 430, .48, i * 1.0 + .5, 'sawtooth', 1300); } }, open: () => { nz(.5, 0, 600, .6, .03, .5, 0, 'lowpass'); tone(.2, 0, 90, 50, .25); }, land: (v) => { nz(.2 + v * .02, 0, 300, .7, .003, .16, 0, 'lowpass'); tone(.2 + v * .02, 0, 85, 42, .14); }, win: () => { [523, 659, 784, 1046].forEach((f, i) => { tone(.20, 0, f, f, .5, i * .13, 'triangle'); tone(.10, 0, f / 2, f / 2, .7, i * .13); }); }, lose: () => { [392, 330, 262].forEach((f, i) => tone(.18, 0, f, f * .98, .5, i * .2, 'triangle')); } };
// sottofondo: vento, mare, motore dell'aereo; w vento 0..1, s mare 0..1, m motore 0..1
export function ambient(w, s, m) {
  if (!C) return; if (!amb) { const mk = (f, q, type, lfo) => { const b = C.createBufferSource(); b.buffer = noise; b.loop = true; const fl = C.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; const g = C.createGain(); g.gain.value = 0; b.connect(fl); fl.connect(g); if (lfo) { const o = C.createOscillator(), k = C.createGain(), h = C.createGain(); o.frequency.value = lfo; k.gain.value = .4; h.gain.value = .6; o.connect(k); k.connect(h.gain); o.start(); g.connect(h); h.connect(out); } else g.connect(out); b.start(); return { g, fl }; }; const e = C.createOscillator(), eg = C.createGain(), ef = C.createBiquadFilter(); e.type = 'sawtooth'; e.frequency.value = 62; ef.type = 'lowpass'; ef.frequency.value = 260; eg.gain.value = 0; e.connect(ef); ef.connect(eg); eg.connect(out); e.start(); amb = { w: mk(420, .5, 'bandpass', .13), s: mk(700, .4, 'lowpass', .11), m: { g: eg } }; }
  const t = C.currentTime; amb.w.g.gain.setTargetAtTime(w * .5, t, .3); amb.w.fl.frequency.setTargetAtTime(350 + w * 700, t, .4); amb.s.g.gain.setTargetAtTime(s * .28, t, .5); amb.m.g.gain.setTargetAtTime(m * .22, t, .25);
}
// Musica delle emote (js/musica.js). I brani si calcolano in un filo a parte: a chi gioca non saltano fotogrammi. chi: chi balla.
const balli = new Map(), brani = new Map(); let filo;
function chiedi(id, giro) {
  const k = id + '|' + giro.toFixed(3); if (brani.has(k)) return brani.get(k); if (filo === undefined) try { filo = new Worker(new URL('./musica.js' + V, import.meta.url), { type: 'module' }); filo.onmessage = (e) => { const f = filo.att.get(e.data.k); filo.att.delete(e.data.k); if (f) f(e.data); }; filo.onerror = () => { const l = [...filo.att.values()]; filo = null; for (const f of l) f(null); }; filo.att = new Map(); } catch (e) { filo = null; }
  const fatto = (m) => { const b = C.createBuffer(1, m.x.length, m.sr); b.copyToChannel(m.x, 0); return { b, l: m.l, T: m.T }; }, qui = () => import('./musica.js').then((m) => fatto({ ...m.brano(id, giro), sr: m.SR }));
  const p = filo ? new Promise((ok) => { filo.att.set(k, ok); filo.postMessage({ k, id, giro }); }).then((m) => m ? fatto(m) : qui()) : qui(); brani.set(k, p); p.catch(() => brani.delete(k)); return p;
}
export const prepara = (id, giro) => { if (C) chiedi(id, giro); };
// si chiama a ogni fotogramma: o = { id, giro, volta, t secondi dall'inizio, p posizione (niente: sono io, o la prova nel negozio), g volume }; null la spegne
export function ballo(chi, o) {
  if (!C) return; const a = balli.get(chi), T = C.currentTime, q = o && place(o.p, 9); if (o && q.d > 46) o = null; const k = o && o.id + '|' + o.volta;
  if (a && a.k !== k) { balli.delete(chi); a.via = true; if (a.n) { a.n.gain.setTargetAtTime(0, T, .06); a.s.stop(T + .4); } } if (!o) return; const g = (o.g ?? .9) * q.g * (o.p ? 1 - q.d / 48 : 1), pan = q.pan;
  if (a && a.k === k) { if (a.n && T - a.T > .08) { a.T = T; a.n.gain.setTargetAtTime(g, T, .08); if (a.P) a.P.pan.setTargetAtTime(pan, T, .08); } a.g = g; return; }
  const m = { k, T, g, t0: T - o.t }; balli.set(chi, m); chiedi(o.id, o.giro).then((x) => {
    if (m.via) return; const n = m.n = C.createGain(), s = m.s = C.createBufferSource(); m.P = C.createStereoPanner ? C.createStereoPanner() : null; n.gain.value = m.g; s.buffer = x.b; s.loop = x.l; s.connect(n); if (m.P) { m.P.pan.value = pan; n.connect(m.P); m.P.connect(out); } else n.connect(out);
    const da = C.currentTime - m.t0; if (!x.l && da >= x.T) { m.n = null; return; } s.start(0, x.l ? da % x.T : da);
  }).catch(() => {});
}
