// Musiche e versi delle emote: brani nostri, calcolati qui una volta sola. Ogni giro dura quanto un numero intero di giri della clip,
// cosi' il passo resta a tempo; le code delle note rientrano dall'inizio e il ciclo non si sente.
export const SR = 24000;
const PI2 = Math.PI * 2, SEMI = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 }, hz = (n) => { const m = /^([a-g])([#b]?)(\d)$/.exec(n); return 440 * 2 ** ((SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) + 12 * (+m[3] + 1) - 69) / 12); };
let seme = 7; const caso = () => { seme = (seme * 16807) % 2147483647; return seme / 1073741823.5 - 1; };

class Nastro {
  constructor(T, b) { this.n = Math.round(T * SR); this.x = new Float32Array(this.n); this.b = T / b; this.T = T; }   // b: battute in un giro
  // somma una nota: fn(tempo, campione) -> valore; t in battute, d in secondi
  metti(t, d, fn) { let i = Math.round(t * this.b * SR); const N = this.n, x = this.x, m = Math.min(Math.round(d * SR), N * 2); i = ((i % N) + N) % N; for (let k = 0; k < m; k++) { x[i] += fn(k / SR, k); if (++i === N) i = 0; } }
  cassa(t, g = .8, f = 46) { this.metti(t, .26, (s) => g * Math.sin(PI2 * (f * s + 3.4 * (1 - Math.exp(-s * 34)))) * Math.exp(-s * 13) + (s < .004 ? g * .4 * caso() : 0)); }
  basso8(t, d, n, g = .7) { const f = hz(n); this.metti(t, d, (s) => g * Math.tanh(1.7 * Math.sin(PI2 * (f * s + 1.2 * (1 - Math.exp(-s * 40))))) * Math.exp(-s * 1.8) * Math.min(1, (d - s) * 40)); }
  rullante(t, g = .4) { let l = 0; this.metti(t, .19, (s) => { const w = caso(); l += (w - l) * .45; return g * ((w - l) * Math.exp(-s * 19) * .9 + Math.sin(PI2 * 188 * s) * Math.exp(-s * 30) * .7); }); }
  piatto(t, g = .16, d = 60) { let l = 0, m = 0; this.metti(t, Math.min(.5, 5 / d), (s) => { const w = caso(); l += (w - l) * .8; m += (l - m) * .5; return g * (w - m) * Math.exp(-s * d); }); }
  mani(t, g = .35) { let a = 0, b = 0; for (const [k, v] of [[0, .7], [.011, .8], [.023, 1]]) this.metti(t + k / this.b, .12, (s) => { const w = caso(); a += .36 * (w - a - b * .5); b += .36 * a; return g * v * a * 1.6 * Math.exp(-s * (k > .02 ? 32 : 120)); }); }
  sonagli(t, g = .2) { const F = [4130, 5270, 6410, 7650]; let l = 0; this.metti(t, .13, (s) => { const w = caso(); l += (w - l) * .6; let v = (w - l) * .7; for (const f of F) v += Math.sin(PI2 * f * s) * .28; return g * v * Math.exp(-s * 36); }); }
  // corda pizzicata: rumore che gira in un tubo lungo una vibrazione
  corda(t, n, g = .4, d = 1.1, buio = .5, tieni = .996) { const f = typeof n === 'number' ? n : hz(n), L = Math.max(2, Math.round(SR / f)), r = new Float32Array(L); let l = 0, j = 0; for (let k = 0; k < L; k++) { l += (caso() - l) * (1 - buio * .75); r[k] = l; } this.metti(t, d, (s) => { const v = r[j], q = (j + 1) % L; r[j] = (v + r[q]) * .5 * tieni; j = q; return g * v * Math.min(1, (d - s) * 30); }); }
  // onda con filtro che si chiude: o 'dente' o 'quadra'; st: voci leggermente stonate
  onda(t, n, d, g, { tipo = 'dente', lp = 2400, chiude = 0, st = [0], a = .006, r = .05, vib = 0, vf = 5.6, piu = 0 } = {}) {
    const f = typeof n === 'number' ? n : hz(n), P = st.map(() => Math.abs(caso())); let y = 0, z = 0; this.metti(t, d + r, (s) => {
      const v = vib ? 1 + vib * Math.sin(PI2 * vf * s) * Math.min(1, s * 4) : 1; let w = 0; for (let i = 0; i < P.length; i++) { P[i] += f * v * 2 ** (st[i] / 1200) / SR; P[i] -= P[i] | 0; w += tipo === 'dente' ? P[i] * 2 - 1 : tipo === 'quadra' ? (P[i] < .5 ? 1 : -1) * .8 : Math.sin(PI2 * P[i]); }
      const c = 1 - Math.exp(-PI2 * Math.min(9000, lp * (chiude ? .16 + .84 * Math.exp(-s * chiude) : 1) + piu * s) / SR); y += (w / P.length - y) * c; z += (y - z) * c; return g * z * Math.min(1, s / a) * (s < d ? 1 : Math.max(0, 1 - (s - d) / r)); }); }
  // voce: onda a dente in tre risonanze (vocale)
  voce(t, n, d, g, V = 'a', { a = .05, r = .12, vib = .008, scivola = 1 } = {}) {
    const F = { a: [760, 1180, 2600], e: [480, 1850, 2550], o: [460, 850, 2500], u: [330, 760, 2300], i: [300, 2200, 2900] }[V], f = typeof n === 'number' ? n : hz(n), R = F.map((q, i) => { const w = PI2 * q / SR, k = Math.exp(-Math.PI * (70 + i * 45) / SR); return [2 * k * Math.cos(w), -k * k, 1 - k]; }), y = [[0, 0], [0, 0], [0, 0]], G = [1, .55, .28]; let p = 0;
    this.metti(t, d + r, (s) => { p += f * (1 + (scivola - 1) * Math.min(1, s / d)) * (1 + vib * Math.sin(PI2 * 5.4 * s) * Math.min(1, s * 3)) / SR; p -= p | 0; const w = p * 2 - 1 + caso() * .06; let o = 0; for (let i = 0; i < 3; i++) { const q = R[i], v = w * q[2] + q[0] * y[i][0] + q[1] * y[i][1]; y[i][1] = y[i][0]; y[i][0] = v; o += v * G[i] * 3.2; } return g * o * Math.min(1, s / a) * (s < d ? 1 : Math.max(0, 1 - (s - d) / r)); }); }
  campana(t, n, g = .25, d = 1.6, m = 3.5) { const f = typeof n === 'number' ? n : hz(n); this.metti(t, d, (s) => g * Math.sin(PI2 * f * s + 1.6 * Math.exp(-s * 5) * Math.sin(PI2 * f * m * s)) * Math.exp(-s * 4.2 / d * 1.2) * Math.min(1, s * 400)); }
  soffio(t, d, g, f0, f1, q = .25, forma = (u) => Math.sin(Math.PI * u) ** 1.5) { let l = 0, b = 0; this.metti(t, d, (s) => { const u = s / d, f = 2 * Math.sin(Math.PI * Math.min(5200, f0 * (f1 / f0) ** u) / SR); const h = caso() - l - q * b; b += f * h; l += f * b; return g * b * forma(u); }); }
  // righe di note separate da spazi: 'a4 . c5:2 e5:.5' (. pausa, :n durata in passi)
  riga(s, passo, fn, da = 0) { let t = da; for (const q of s.trim().split(/\s+/)) { const [n, d = 1] = q.split(':'); if (n !== '.' && n !== '-') fn(t, n, +d * passo); t += +d * passo; } }
  colpi(s, passo, fn, da = 0) { [...s].forEach((c, i) => { if (c !== '.') fn(da + i * passo, c === 'X' ? 1 : c === 'x' ? .7 : .42); }); }
  acc(t, l, fn) { for (const n of l.split(' ')) fn(t, n); }
}

// [giri di clip in un ciclo, battute in un ciclo, spartito]. giri 0: verso che suona una volta sola
const org = { tipo: 'dente', lp: 2600, st: [-9, 0, 8], a: .018, r: .05, vib: .003 }, BRANI = {
  funk: [4, 8, (s) => {
    s.colpi('X..x..X...x.X...X..x..X...X.x...', .25, (t, g) => s.cassa(t, .75 * g)); s.colpi('....X.......X..o....X..o....X...', .25, (t, g) => s.rullante(t, .42 * g)); s.colpi('x.xox.xox.xox.xo'.repeat(2), .25, (t, g) => s.piatto(t, .15 * g));
    s.riga('e2 . e2 . . g2 . a2 . a2 . b2 . d3 b2 . e2 . e2 . . g2 . a2 . c3 . b2 . a2 g2 .', .25, (t, n, d) => s.onda(t, n, d * s.b * .8, .55, { lp: 1500, chiude: 9 }));
    for (const [t, l] of [[.5, 'g3 b3 d4'], [1.75, 'g3 b3 e4'], [2.5, 'a3 c4 e4'], [3.75, 'a3 d4 f#4'], [4.5, 'g3 b3 d4'], [5.75, 'g3 b3 e4'], [6.5, 'a3 c4 g4'], [7.25, 'b3 d#4 a4']]) s.acc(t, l, (q, n) => s.corda(q, n, .20, .16, .2));
  }],
  club: [4, 16, (s) => {
    for (let i = 0; i < 16; i++) { s.cassa(i, .85); s.piatto(i + .5, .20, 22); if (i % 2) s.mani(i, .34); } s.colpi('o.xoo.xo'.repeat(8), .25, (t, g) => s.piatto(t, .10 * g, 80));
    const B = ['f2', 'f2', 'ab2', 'eb2']; B.forEach((n, k) => { for (let i = 0; i < 4; i++) for (const q of [.5, .75]) s.onda(k * 4 + i + q, n, .13, .50, { lp: 900, chiude: 7, st: [-6, 6] }); });
    s.riga('f4 ab4 c5 . eb5 . c5 ab4 f4 . ab4 c5 . f5 . . f4 ab4 c5 . eb5 . c5 ab4 g4 . ab4 bb4 . eb5 . . ab4 c5 eb5 . f5 . eb5 c5 ab4 . c5 eb5 . ab5 . . eb4 g4 bb4 . eb5 . db5 bb4 g4 . bb4 db5 . g5 . .', .25, (t, n) => s.onda(t, n, .10, .20, { tipo: 'quadra', lp: 3200, chiude: 10, st: [-5, 5], r: .10 }));
  }],
  swing: [2, 8, (s) => {
    const z = (t) => t; for (let i = 0; i < 8; i++) { s.piatto(z(i), .14, 28); if (i % 2) { s.piatto(z(i), .18, 40); s.piatto(z(i + .667), .10, 50); } s.cassa(i, .28, 52); }
    s.riga('c2 e2 g2 a2 d2 f2 g2 b2', 1, (t, n) => s.corda(t, n, .85, .5, .75));
    for (const [t, l] of [[0, 'e4 g4 a4'], [1.667, 'e4 g4 a4'], [4, 'f4 a4 c5'], [5.667, 'f4 g4 b4']]) s.acc(t, l, (q, n) => s.corda(q, n, .24, .35, .1));
    s.riga('g4:.667 a4:.333 c5:.667 e5:1 d5:.333 c5:.667 a4:.333 f4:.667 a4:.333 d5:.667 c5:.333 b4:.667 d5:.333 g5:.667 .:.333', 1, (t, n, d) => s.onda(t, n, d * s.b * .82, .30, { tipo: 'quadra', lp: 2100, a: .012, vib: .006 }));
  }],
  disco: [4, 16, (s) => {
    for (let i = 0; i < 16; i++) { s.cassa(i, .8); s.piatto(i + .5, .19, 20); if (i % 2) { s.rullante(i, .24); s.mani(i, .20); } } s.colpi('x.xx'.repeat(16), .25, (t, g) => s.piatto(t, .09 * g, 80));
    [['d', 'd4 f4 a4 c5'], ['g', 'd4 f4 g4 b4'], ['c', 'c4 e4 g4 b4'], ['a', 'c#4 e4 g4 a4']].forEach(([n, l], k) => { for (let i = 0; i < 4; i++) { s.onda(k * 4 + i, n + '2', .14, .46, { lp: 1100, chiude: 5 }); s.onda(k * 4 + i + .5, n + '3', .10, .36, { lp: 1300, chiude: 7 }); } s.acc(k * 4, l, (q, m) => s.onda(q, m, 3.6 * s.b, .055, { lp: 1900, st: [-11, 0, 11], a: .12, r: .3 })); for (const q of [.75, 1.5, 2.75, 3.25]) s.acc(k * 4 + q, l, (w, m) => s.corda(w, m, .10, .09, 0)); });
    s.riga('. a4 d5 e5 f5:3 e5 d5:2 . a4 c5:2 b4:4 . g4 b4 d5 f5:3 e5 d5:2 b4:2 g4:2 e4:4 .:2 e5:2 g5:3 e5 b4:2 c5:4 .:2 a4 c#5 e5:3 g5 f5:2 e5:2 c#5:2 a4:4', .25, (t, n, d) => s.onda(t, n, d * s.b * .85, .16, { lp: 3000, st: [-7, 7], a: .02, vib: .004 }));
  }],
  trap: [1, 8, (s) => {
    s.basso8(0, 1.2, 'f1', .8); s.basso8(1.75, .5, 'f1', .7); s.basso8(2.5, 1.0, 'ab1', .75); s.basso8(4, 1.1, 'db2', .75); s.basso8(5.5, .5, 'c2', .7); s.basso8(6.25, 1.1, 'c2', .75); for (const t of [0, 1.75, 2.5, 4, 5.5, 6.25]) s.cassa(t, .55);
    for (const t of [2, 6]) { s.rullante(t, .40); s.mani(t, .34); } s.colpi('x.x.x.x.x.xxx.x.x.x.x.x.x.x.oooo', .25, (t, g) => s.piatto(t, .15 * g, 70)); for (let i = 0; i < 6; i++) s.piatto(3.5 + i / 12, .06 + i * .012, 90);
    s.riga('f4 . ab4 c5 . . f5 . eb5 . c5 . ab4 . g4 . f4 . db5 . . c5 . ab4 . g4 . e4 . g4 bb4 .', .25, (t, n) => s.campana(t, n, .20, 1.0, 2)); for (const [t, l] of [[0, 'f3 ab3 c4'], [4, 'db3 f3 ab3'], [6, 'c3 e3 g3']]) s.acc(t, l, (q, n) => s.onda(q, n, (t ? 1.9 : 3.8) * s.b, .06, { lp: 900, st: [-9, 9], a: .2, r: .3 }));
  }],
  pop: [8, 16, (s) => {
    for (let i = 0; i < 16; i += 2) { s.cassa(i, .85); s.rullante(i + 1, .42); if (i % 4 === 2) s.cassa(i + .5, .6); } s.colpi('x.o.x.o.'.repeat(8), .25, (t, g) => s.piatto(t, .15 * g));
    [['a', 'a3 c4 e4'], ['f', 'a3 c4 f4'], ['g', 'b3 d4 g4'], ['e', 'g#3 b3 e4']].forEach(([n, l], k) => { for (let i = 0; i < 8; i++) s.onda(k * 4 + i * .5, n + (i % 4 === 3 ? 3 : 2), .13, .44, { lp: 1000, chiude: 6, st: [-5, 5] }); for (const q of [0, .75, 2.5]) s.acc(k * 4 + q, l, (w, m) => s.onda(w, m, .12, .11, { lp: 3400, chiude: 5, st: [-10, 10], r: .10 })); });
    s.riga('e5 . c5 . d5 . e5 . a5:2 . g5 e5 . . . c5 . a4 . c5 . d5 . f5:2 . e5 c5 . . . d5 . b4 . d5 . e5 . g5:2 . f5 d5 . . . b4 . g#4 . b4 . e5 . d5 c5 b4 . g#4 . . .', .25, (t, n, d) => s.onda(t, n, d * s.b * .8, .17, { tipo: 'quadra', lp: 2600, vib: .004, r: .08 }));
  }],
  tarantella: [2, 16, (s) => {
    const T3 = 1 / 3; for (let i = 0; i < 48; i++) s.sonagli(i * T3, i % 3 === 0 ? .30 : i % 3 === 2 ? .17 : .10); for (let i = 0; i < 16; i++) { s.cassa(i, .34, 70); if (i % 4 === 3) s.rullante(i, .12); }
    [['a2', 'e2', 'a3 c4 e4'], ['a2', 'e2', 'a3 c4 e4'], ['e2', 'b2', 'g#3 b3 e4'], ['a2', 'e2', 'a3 c4 e4'], ['d2', 'a2', 'a3 d4 f4'], ['a2', 'e2', 'a3 c4 e4'], ['e2', 'b2', 'g#3 b3 d4'], ['a2', 'a2', 'a3 c4 e4']].forEach(([a, b, l], k) => { [a, b].forEach((n, j) => { s.corda(k * 2 + j, n, .75, .34, .7); s.acc(k * 2 + j + 2 * T3, l, (q, m) => s.onda(q, m, .06, .10, org)); }); });
    s.riga('e5 a5 b5 c6 b5 a5 e5 a5 b5 c6:2 a5 g#5 b5 a5 g#5 f5 e5 a5:3 e5:2 e5 f5 a5 d6 c6 b5 a5 c6 b5 a5 e5 c5 a4 b4 d5 f5 e5 d5 b4 a4 e5 c5 a4:3', T3, (t, n, d) => s.onda(t, n, d * s.b * .86, .24, org));
  }],
  mandolino: [2, 12, (s) => {
    [['c2', 'e3 g3 c4'], ['g2', 'f3 g3 b3'], ['g2', 'f3 g3 b3'], ['c2', 'e3 g3 c4']].forEach(([n, l], k) => { s.corda(k * 3, n, .8, .6, .7); for (const j of [1, 2]) s.acc(k * 3 + j, l, (q, m) => s.corda(q, m, .20, .30, .35)); });
    s.riga('g4 c5 e5 g5 e5 c5 d5:2 b4 g4:3 a4 b4 d5 f5 d5 b4 c5:2 e5 c5:3', .5, (t, n, d) => { const k = d > .5 ? Math.round(d * s.b / .075) : 1; for (let i = 0; i < k; i++) s.corda(t + i * d / k, n, (k > 1 ? .26 : .40) * (i ? .8 : 1), k > 1 ? .16 : .5, .05, .994); });
    for (let i = 0; i < 12; i++) if (i % 3) s.sonagli(i, .07);
  }],
  ballata: [2, 16, (s) => {
    [['c', 'e4 g4 c5'], ['g', 'd4 g4 b4'], ['a', 'c4 e4 a4'], ['f', 'c4 f4 a4']].forEach(([n, l], k) => { s.onda(k * 4, n + '2', 1.5 * s.b, .40, { lp: 700, r: .1 }); s.onda(k * 4 + 2, n + '2', 1.4 * s.b, .36, { lp: 700, r: .1 }); s.acc(k * 4, l, (q, m) => { s.onda(q, m, 3.8 * s.b, .05, { lp: 1500, st: [-10, 0, 10], a: .15, r: .3 }); for (const j of [0, 1, 1.5, 2, 3, 3.5]) s.corda(k * 4 + j, m, .10, .7, .4); }); for (const j of [0, 2.5]) s.cassa(k * 4 + j, .6); for (const j of [1, 3]) s.rullante(k * 4 + j, .28); for (let i = 0; i < 8; i++) s.piatto(k * 4 + i * .5, .08); });
    s.riga('g4:.5 a4:.5 c5:2 e5:1 d5:1.5 b4:.5 g4:1.5 .:.5 c5:.5 d5:.5 e5:2 c5:1 a4:1 c5:.5 a4:.5 g4:1.5 .:.5', 1, (t, n, d) => s.voce(t, n, d * s.b * .92, .42, d > 1 ? 'a' : 'o', { vib: .010 }));
  }],
  assolo: [2, 16, (s) => {
    [['a2 e3 a3 c4 e4', 'a4 c5 e5 a5'], ['g2 d3 g3 b3 d4', 'g4 b4 d5 g5'], ['f2 c3 f3 a3 c4', 'f4 a4 c5 f5'], ['e2 b2 e3 g#3 b3', 'e4 g#4 b4 e5']].forEach(([l], k) => { [0, 1, 1.5, 2.5, 3, 3.5].forEach((j, i) => { l.split(' ').forEach((n, q, L) => s.corda(k * 4 + j + (i % 2 ? L.length - 1 - q : q) * .022, n, .24 * (i ? .75 : 1), .55, .25)); }); });
    s.riga('a4 c5 e5:2 a5:2 g5 e5 g5:2 e5 d5 b4:4 a4 c5 f5:2 a5:2 g5 f5 e5 g#5 b5 g#5 e5:4', .5, (t, n, d) => s.corda(t, n, .46, Math.min(1.2, d * s.b + .3), .12, .998)); for (let i = 0; i < 16; i++) { if (!(i % 2)) s.cassa(i, .30, 60); else s.mani(i, .13); }
  }],
  palestra: [4, 8, (s) => { for (let i = 0; i < 8; i++) { s.cassa(i, .8); s.mani(i + .5, .30); } s.colpi('x.xx'.repeat(8), .25, (t, g) => s.piatto(t, .12 * g)); for (const [t, d] of [[0, .10], [1, .10], [2, .07], [2.5, .07], [3, .22], [4, .10], [5, .10], [6, .07], [6.5, .07], [7, .22]]) s.metti(t, d + .03, (q) => .13 * (Math.sin(PI2 * 2350 * q + 5 * Math.sin(PI2 * 34 * q)) + caso() * .12) * Math.min(1, q * 200) * Math.min(1, (d + .03 - q) * 60)); s.riga('a2 . a2 a2 . c3 . d3', .5, (t, n) => s.onda(t, n, .15, .4, { lp: 1100, chiude: 6 })); s.riga('a2 . a2 a2 . g2 . e2', .5, (t, n) => s.onda(t, n, .15, .4, { lp: 1100, chiude: 6 }), 4); }],
  marcia: [4, 8, (s) => { s.colpi('X.ooX.ooX.xxX.ooX.ooX.ooX.xxXxXx', .25, (t, g) => s.rullante(t, .40 * g)); for (let i = 0; i < 8; i += 2) s.cassa(i, .8, 55); for (let i = 0; i < 4; i++) { s.voce(i * 2 + .02, 130, .10, .34, 'u', { a: .01, scivola: .8 }); s.voce(i * 2 + 1, 165, .16, .42, 'o', { a: .01, scivola: .7 }); } }],
  stadio: [4, 16, (s) => { s.soffio(0, s.T, .30, 620, 620, 1.1, (u) => .75 + .25 * Math.sin(PI2 * u * 4)); s.soffio(0, s.T, .20, 1100, 1100, .9, (u) => .7 + .3 * Math.sin(PI2 * u * 4 + 1)); for (let r = 0; r < 2; r++) for (const t of [0, 1, 2, 2.5, 3, 4, 4.5, 5, 5.5, 6, 6.5]) for (let k = 0; k < 3; k++) s.mani(r * 8 + t + Math.abs(caso()) * .05, .22); for (const r of [0, 8]) for (const [t, n] of [[7, 196], [7.02, 247], [7.01, 294]]) s.voce(r + t - .2, n, .32, .22, 'o', { scivola: .92 }); for (let i = 0; i < 16; i += 2) s.cassa(i, .6, 60); }],
  violino: [2, 8, (s) => { s.riga('e5:1.5 d5:.5 c5:1 b4:1 c5:1 a4:1 g#4:1.5 .:.5', 1, (t, n, d) => s.onda(t, n, d * s.b * .95, .26, { lp: 2900, st: [-3, 3], a: .07, r: .12, vib: .012, vf: 6 })); for (const [t, l] of [[0, 'a3 c4 e4'], [2, 'e3 g#3 b3'], [4, 'd3 f3 a3'], [6, 'e3 g#3 d4']]) s.acc(t, l, (q, n) => s.onda(q, n, 1.9 * s.b, .07, { lp: 1200, st: [-6, 6], a: .15, r: .2 })); for (const t of [1.1, 1.5, 1.9, 5.1, 5.5, 5.9]) s.voce(t, 330, .13, .16, 'u', { a: .02, scivola: .75 }); }],
  zombi: [4, 8, (s) => { s.onda(0, 55, s.T, .26, { lp: 240, st: [-14, 0, 13], a: .01, r: .01 }); for (const [t, f, d, v] of [[0, 92, .9, 'o'], [2.4, 78, 1.1, 'u'], [4.6, 98, .7, 'a'], [6.2, 70, 1.0, 'o']]) s.voce(t, f, d, .60, v, { a: .15, r: .3, vib: .05, scivola: .78 }); for (let i = 0; i < 8; i++) s.cassa(i, i % 2 ? .22 : .42, 40); s.riga('e4 f4 . e4 . . b3 .', 1, (t, n) => s.campana(t, n, .07, 1.2, 1.41)); }],
  aura: [4, 8, (s) => { s.onda(0, 65.4, s.T, .30, { lp: 420, st: [-12, 0, 12], a: .01, r: .01 }); s.onda(0, 130.8, s.T, .16, { lp: 1200, st: [-10, 9], a: .01, r: .01 }); for (let i = 0; i < 8; i++) { s.soffio(i, s.b * 1.4, .20, 300, 3600, .5, (u) => Math.sin(Math.PI * u)); s.cassa(i, .45, 38); } for (let i = 0; i < 16; i++) s.metti(i * .5 + Math.abs(caso()) * .2, .05, (q) => .22 * caso() * Math.exp(-q * 90)); }],
  nirvana: [4, 8, (s) => { s.acc(0, 'c3 g3 c4 e4 b4', (t, n) => s.onda(t, n, s.T * .5, .07, { lp: 1000, st: [-8, 0, 8], a: s.T * .22, r: s.T * .3 })); s.acc(4, 'f2 c3 a3 e4 g4', (t, n) => s.onda(t, n, s.T * .5, .07, { lp: 1000, st: [-8, 0, 8], a: s.T * .22, r: s.T * .3 })); s.campana(0, 196, .34, 5, 2.76); s.campana(0, 392.6, .10, 4, 2.0); for (const [t, n] of [[2, 'e5'], [3, 'g5'], [5, 'c6'], [6.5, 'b5']]) s.campana(t, n, .09, 2.2, 4); }],
  napoli: [1, 8, (s) => { s.riga('e5 . c5 a4 . e5 f5 e5 d#5 . b4 g#4 . e4 g#4 b4 a4 . c5 e5 . a5 g5 f5 e5 . g#4 b4 a4 . . .', .25, (t, n) => { s.corda(t, n, .34, .30, .05, .993); s.corda(t + .06, n, .20, .24, .05, .993); }); for (const [t, n, l] of [[0, 'a2', 'c4 e4'], [2, 'e2', 'b3 d4'], [4, 'a2', 'c4 e4'], [6, 'e2', 'b3 d4']]) { s.corda(t, n, .7, .4, .7); s.acc(t + 1, l, (q, m) => s.corda(q, m, .22, .2, .3)); } }],
  mani: [1, 1, (s) => { for (const [t, g] of [[0, .5], [.29, .42], [.71, .55], [1.08, .45]]) { s.mani(t / s.T, g); s.mani(t / s.T + .012, g * .6); } }],
  // versi che suonano una volta
  ciao: [0, 1, (s) => { s.corda(.10, 'g4', .30, .8, .3); s.corda(.13, 'c5', .28, .8, .3); s.corda(.16, 'e5', .28, .9, .3); s.corda(.24, 'g5', .30, 1.1, .3); }], tacchi: [0, 1, (s) => { s.rullante(.055, .30); s.cassa(.055, .5, 80); for (let i = 0; i < 9; i++) s.rullante(.14 + i * .0085, .06 + i * .016); s.rullante(.225, .34); }],
  boh: [0, 1, (s) => { s.corda(.14, 'e4', .42, .35, .3, .985); s.corda(.24, 'eb4', .42, .5, .3, .985); s.voce(.16, 150, .42, .34, 'o', { a: .03, scivola: 1.25 }); }], nono: [0, 1, (s) => { for (const t of [.26, .36, .46, .56]) { s.voce(t, t < .3 || t > .5 ? 175 : 150, .13, .40, 'o', { a: .015, scivola: .88 }); s.corda(t, t < .3 || t > .5 ? 'c4' : 'a3', .30, .2, .4, .98); } }],
  gong: [0, 1, (s) => { s.campana(.25, 98, .42, 2.6, 1.41); s.campana(.25, 147.5, .20, 2.2, 2.76); s.soffio(.24, .8, .10, 900, 400, .6, (u) => (1 - u) ** 2); }], perplesso: [0, 1, (s) => s.riga('. e4 . g4 f#4 . c5 . b4 . . eb4 . . . .', 1 / 16, (t, n) => s.corda(t, n, .36, .28, .35, .982))],
  bacio: [0, 1, (s) => { const k = .335; s.soffio(k - .02, .05, .5, 1800, 3200, .35); s.metti(k, .06, (q) => .5 * Math.sin(PI2 * (900 * q + 9000 * q * q)) * Math.exp(-q * 60)); ['c6', 'e6', 'g6', 'b6', 'd7'].forEach((n, i) => s.campana(k + .05 + i * .022, n, .12, .9, 3)); }],
  calcio: [0, 1, (s) => { s.soffio(.17, .34, .60, 500, 2600, .4); s.soffio(.40, .24, .32, 1400, 500, .4); s.cassa(.58, .5, 60); s.voce(.22, 210, .22, .40, 'a', { a: .01, scivola: .72 }); }], mortale: [0, 1, (s) => { s.voce(.17, 190, .10, .24, 'o', { a: .01 }); s.soffio(.20, .95, .55, 380, 1900, .4); s.cassa(.64, .9, 50); s.rullante(.64, .12); for (const [t, n] of [[.68, 'g5'], [.72, 'c6'], [.76, 'e6']]) s.campana(t, n, .12, .7, 3); }],
  fanfara: [0, 1, (s) => { const o = { lp: 3400, st: [-8, 0, 8], a: .015, r: .12, vib: .003 }; for (const [t, l, d] of [[.02, 'g4', .10], [.09, 'g4', .10], [.16, 'c5', .14], [.27, 'c5 e5 g5 c6', 1.05]]) s.acc(t, l, (q, n) => s.onda(q, n, d, .16, o)); for (const t of [.27, .33, .41, .50]) { s.metti(t, .09, (q) => .5 * caso() * Math.exp(-q * 46)); s.soffio(t, .5, .10, 2600, 5000, .7, (u) => (1 - u) ** 2); } s.soffio(.25, 1.35, .26, 800, 700, 1, (u) => Math.sin(Math.PI * Math.min(1, u * 1.4 + .15)) ** .7); }],
};
// brano pronto: campioni, durata del giro, se si ripete. giro: secondi di un giro della clip
const fatti = {};
export function brano(id, giro) {
  const c = BRANI[id]; if (!c) return null; const k = id + '|' + giro.toFixed(3); if (fatti[k]) return fatti[k]; seme = 7; const s = new Nastro(giro * (c[0] || 1), c[1]); c[2](s);
  let m = 0, q = 0; for (const v of s.x) { const a = Math.abs(v); if (a > m) m = a; q += v * v; } const g = Math.min(.11 / Math.sqrt(q / s.n || 1), 1.35 / (m || 1)); for (let i = 0; i < s.n; i++) s.x[i] = Math.tanh(s.x[i] * g * (c[0] ? 1 : 1.2)); return fatti[k] = { x: s.x, T: s.T, l: !!c[0] };
}
// dentro il filo a parte: una richiesta, un brano
if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) self.onmessage = (e) => { const { k, id, giro } = e.data, b = brano(id, giro); fatti[id + '|' + giro.toFixed(3)] = undefined; self.postMessage({ k, x: b.x, T: b.T, l: b.l, sr: SR }, [b.x.buffer]); };
