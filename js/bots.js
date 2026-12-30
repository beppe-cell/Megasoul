// Avversari guidati dal computer. Girano solo su chi ospita.
// Ogni bot gioca con le regole del giocatore: stesso corpo (urti, salti, scivolate), stessa dispersione, colpi veri lungo la linea di mira.
// Sbaglia come una persona: ci mette a notare, ricorda male dove ti ha visto, insegue la mira in ritardo, si spaventa, ricarica al momento sbagliato.
import * as THREE from 'three';
import { WEAPONS, AMMO, damageAt, magSize, reloadT, PLATES, PLATE, HP } from './weapons.js';
import { Body, hitPlayer, corpo } from './physics.js';
import { Riparo, trova, punto } from './riparo.js';
import { clamp, damp, lerp, ss } from './soldier.js';
import { EMOTE } from './skin.js';

const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3(), e1 = new THREE.Vector3();
const RAD = Math.PI / 180, TAU = Math.PI * 2;
const wrap = (x) => { x = (x + Math.PI) % TAU; return (x < 0 ? x + TAU : x) - Math.PI; };
const rnd = (x, y) => x + Math.random() * (y - x), dado = (p) => Math.random() < p;
const gau = () => (Math.random() + Math.random() + Math.random() - 1.5) * 2;      // media 0, scarto 1
const OCCHI = 1.55, OCCHIC = 1.04;

// ricerca del percorso con costo = tempo; coda a priorita' su array
class Path {
  constructor(w) {
    this.w = w; const n = w.nc, N = w.nn; this.g = new Float32Array(n); this.x = new Float32Array(n); this.f = new Int32Array(n); this.s = new Uint32Array(n); this.k = 0; this.no = new Set(); this.H = new Int32Array(4096); this.P = new Float32Array(4096);
    // costo di ogni passaggio, calcolato una volta sola
    if (!w.nd) { w.nd = new Float32Array(w.nt.length); for (let c = 0; c < n; c++) for (let e = w.ns[c]; e < w.ns[c + 1]; e++) { const t = w.nt[e], a = N[t * 4] - N[c * 4], b = N[t * 4 + 2] - N[c * 4 + 2]; w.nd[e] = Math.sqrt(a * a + b * b) + Math.abs(N[t * 4 + 1] - N[c * 4 + 1]) * 1.6; } }
  }
  find(from, to, lim = 5200) {
    if (from < 0 || to < 0) return null; const w = this.w, N = w.nn, T = w.nt, W = w.ns, D = w.nd, k = ++this.k, g = this.g, X = this.x, F = this.f, S = this.s, no = this.no.size ? this.no : null, tx = N[to * 4], ty = N[to * 4 + 1], tz = N[to * 4 + 2]; let H = this.H, P = this.P, m = 0;
    const h = (i) => { const a = N[i * 4] - tx, b = N[i * 4 + 1] - ty, c = N[i * 4 + 2] - tz; return Math.sqrt(a * a + b * b + c * c) * 1.35; };
    const push = (i, p) => { if (m === H.length) { const a = new Int32Array(m * 2), b = new Float32Array(m * 2); a.set(H); b.set(P); H = this.H = a; P = this.P = b; } let c = m++; while (c) { const q = (c - 1) >> 1; if (P[q] <= p) break; H[c] = H[q]; P[c] = P[q]; c = q; } H[c] = i; P[c] = p; };
    g[from] = 0; X[from] = 1e9; S[from] = k; F[from] = -1; push(from, h(from)); let n = 0, best = from, bh = h(from);
    while (m && n < lim) {
      const c = H[0], x = H[--m], p = P[m]; if (m) { let i = 0; for (;;) { let q = i * 2 + 1; if (q >= m) break; if (q + 1 < m && P[q + 1] < P[q]) q++; if (P[q] >= p) break; H[i] = H[q]; P[i] = P[q]; i = q; } H[i] = x; P[i] = p; }
      const gc = g[c]; if (X[c] <= gc) continue; X[c] = gc; n++;      // gia' aperto con questo stesso costo
      if (c === to) { best = to; break; } const hc = h(c); if (hc < bh) { bh = hc; best = c; }
      for (let e = W[c], z = W[c + 1]; e < z; e++) { const t = T[e], q = Math.fround(gc + D[e]); if (S[t] === k ? g[t] <= q : false) continue; if (t === c || no && no.has(c * 65536 + t)) continue; if (S[t] !== k) { S[t] = k; X[t] = 1e9; } g[t] = q; F[t] = c; push(t, q + h(t)); }
    }
    const o = []; for (let c = best; c >= 0 && o.length < 900; c = F[c]) o.push(c); return o.reverse();
  }
}

// Il carattere: quasi tutti mediocri, pochi bravi. s bravura, ag aggressivita', ca cautela, ne nervosismo, cu curiosita', pas passo.
const carattere = () => ({ s: clamp(.06 + .84 * (Math.random() + Math.random()) / 2, .08, .9), ag: Math.random(), ca: Math.random(), ne: Math.random(), cu: Math.random(), pas: rnd(.93, 1.02), lato: dado(.5) ? 1 : -1 });

export class Bots {
  constructor(game) {
    this.G = game; this.w = game.w; this.P = new Path(this.w); this.l = []; this.noise = []; this.budget = 0; this.addosso = new Uint8Array(game.pl.length);
    this.conta = { salti: 0, scivolate: 0, ripari: 0, spigoli: 0, sporte: 0, ricerche: 0, fughe: 0, blocchi: 0, trasporti: 0 };   // solo per le prove
    this.M = { x: 0, z: 0, sp: 0, sprint: false, cr: false, jump: false }; this.r = { x: 0, z: 0, v: 0, cr: false, le: 0 };
    // cespugli in caselle di 8 metri: nascondono, ma non fermano i colpi
    const g = this.frasche = new Map(); for (const t of this.w.cespugli || []) { const k = ((t[0] + 256) >> 3) * 64 + ((t[2] + 256) >> 3); if (!g.has(k)) g.set(k, []); g.get(k).push(t); }
  }
  add(p, land) {
    const c = carattere(); p.b = { ...c, st: 'libero', think: Math.random(), see: Math.random() * .3, nota: new Float32Array(this.G.pl.length), tgt: null, vis: false, seen: -99, know: null, pp: [0, 0, 0], pv: [0, 0], react: 0, set: 1, lf: 1, alt: 1.2,
      via: null, i: 0, tp: 0, meta: null, skip: new Set(), raff: 0, cool: 0, ak: 0, scat: 0, str: 0, strT: 0, giu: 0, heal: 0, rip: null, esp: null, ripT: -9, loud: -9, lx0: 0, lz0: 0, all: null, allT: -9, hurt: -99, chi: null, land: this.aperto(land), land0: land,
      wy: 0, wp: 0, n1: 0, n2: 0, oc: 0, op: 0, oT: rnd(.5, 2), osc: 0, dx: 0, dz: 0, ferma: 0, fiato: rnd(4, 9), sT: 0, sx: 0, sz: 0, inc: 0, scarto: 0, scartoT: -9, racc: null, rit: rnd(-8, 9), corpo: null, R: null }; this.l.push(p);
  }
  togli(p) { const i = this.l.indexOf(p); if (i >= 0) this.l.splice(i, 1); p.b = null; p.aiuta = false; }
  vuota() { for (const p of this.l) p.b = null; this.l.length = 0; }

  // --- squadra (coop): si segue chi guida, cioe' la persona piu' vicina, o il primo ancora in piedi se persone non ce ne sono
  capo(p) {
    if (!this.G.coop) return null; let best = null, bd = 1e9; for (const q of this.G.pl) { if (q.sq !== p.sq || !q.alive || q.ko) continue; const D = q.me || q.pid ? Math.hypot(q.x - p.x, q.z - p.z) : 1e6 + q.i; if (D < bd) { bd = D; best = q; } } return best === p ? null : best;
  }
  // in volo i bot della squadra saltano dietro alla persona che guida e le atterrano vicino
  scorta(p, dt) {
    const G = this.G, B = p.b, t = G.t; if (p.sq !== 0 || B.sc === undefined && p.mode !== 'plane') return false; const c = B.sc === 2 ? null : this.capo(p), u = p.i * 2.4, tx = c && c.x + Math.cos(u) * 7, tz = c && c.z + Math.sin(u) * 7;
    if (p.mode === 'plane') { const q = G.plane(t); if (!c || !(c.me || c.pid)) return false; if (c.mode === 'plane' && !q.end) { p.x = q.x; p.z = q.z; p.y = q.y; return true; } B.sT0 ??= t + .3 + (p.i % 4) * .3; if (t < B.sT0 && !q.end) return true; p.mode = 'fall'; p.x = q.x; p.z = q.z; p.y = q.y - 3; p.vx = G.ph.x * 24; p.vz = G.ph.z * 24; B.sc = 1; return true; }
    if (B.sc === 1) {
      const su = p.y - Math.max(0, this.w.height(p.x, p.z)); if (!c || su < 42 || c.mode === 'ground') { B.sc = 2; const g = c ? [tx, this.w.height(tx, tz), tz] : [p.x, this.w.height(p.x, p.z), p.z]; B.land = this.aperto(g); B.f = [p.x, p.y, p.z]; B.t0 = t; B.T = Math.max(2.5, (p.y - B.land[1]) / 9, Math.hypot(p.x - B.land[0], p.z - B.land[2]) / 11); return true; }
      const k = 1 - Math.exp(-2.2 * dt), lim = 30, vx = clamp((tx - p.x) * .9 + c.vx, -lim, lim), vz = clamp((tz - p.z) * .9 + c.vz, -lim, lim); p.vx += (vx - p.vx) * k; p.vz += (vz - p.vz) * k; p.x += p.vx * dt; p.z += p.vz * dt; p.y += clamp((c.y + 3 + p.i % 4 * 2 - p.y) * 1.5, -58, -4) * dt; p.mode = c.mode === 'chute' ? 'chute' : 'fall';
    } else {
      const k = clamp((t - B.t0) / B.T, 0, 1), q = ss(0, 1, k), [x, y, z] = B.land, px = p.x, pz = p.z; p.x = lerp(B.f[0], x, q); p.z = lerp(B.f[2], z, q); p.y = lerp(B.f[1], y, k); p.mode = 'chute'; p.vx = (p.x - px) / dt; p.vz = (p.z - pz) / dt; if (k >= 1) { p.mode = 'ground'; p.y = y; p.vx = p.vz = 0; B.giu = t + rnd(.1, .4); B.ferma = t + rnd(.2, .7); B.think = rnd(.3, .8); return true; }
    }
    if (Math.hypot(p.vx, p.vz) > .5) p.yaw += wrap(Math.atan2(-p.vx, -p.vz) - p.yaw) * (1 - Math.exp(-3 * dt)); return true;
  }
  // un compagno a terra: ci va il piu' vicino fra i bot, se nessuno gli sta sparando
  chiamata(p, t) {
    const B = p.b, G = this.G; if (!G.coop || p.sq !== 0 || t < (B.soT || 0)) return; B.soT = t + rnd(.4, .7); if (B.st === 'soccorri' || B.vis && t - B.seen < 1) return; for (const q of G.pl) {
      if (!q.ko || !q.alive || q.sq !== p.sq) continue; const D = Math.hypot(q.x - p.x, q.z - p.z); if (D > 90 || this.l.some((o) => o !== p && o.alive && !o.ko && o.sq === p.sq && (o.b.soc === q || !o.b.soc && Math.hypot(q.x - o.x, q.z - o.z) < D - 1))) continue; if (this.budget <= 0) { B.soT = 0; return; } if (this.vai(p, q.x, q.y, q.z)) { B.soc = q; B.soV = false; B.st = 'soccorri'; B.soN = 0; B.soF = t + 25; B.racc = null; B.meta = null; B.ferma = 0; } return; }
  }
  soccorri(p, t, dt) {
    const B = p.b, q = B.soc, M = this.M; if (!q || !q.ko || !q.alive || t > B.soF || B.vis && t - B.hurt < .8) { B.soc = null; B.st = B.tgt ? 'scontro' : 'libero'; B.via = null; return; } const D = Math.hypot(q.x - p.x, q.z - p.z);
    if (D > (B.soV ? 2.8 : 1.5)) { B.soN = 0; const arr = this.segui(p, dt); B.soV = arr && D < 2.6; M.sp = D > 6 ? 6.7 : 3.6; M.sprint = D > 6; if (arr && !(t < B.soR)) { B.soR = t + 1; if (!this.vai(p, q.x, q.y, q.z)) B.soF = 0; } return; }
    M.cr = true; p.aiuta = true; B.all = [q.x, q.z]; B.giraT = 0; B.allT = t + .5; if ((B.soN += dt) > 3.2) { this.G.rianima(q, p); B.soN = 0; }
  }
  // si atterra all'aperto e si entra a piedi: mai attraverso un tetto
  aperto(land) {
    const w = this.w, N = w.nn, s = w.nearNode(...land), libero = (i) => w.ray(N[i * 4], N[i * 4 + 1] + 1, N[i * 4 + 2], 0, 1, 0, 60, null) > 59; if (s < 0) return land; const Q = [s], V = new Set(Q);
    for (let h = 0; h < Q.length && h < 500; h++) { const c = Q[h]; if (libero(c)) return [N[c * 4], N[c * 4 + 1], N[c * 4 + 2]]; for (let e = w.ns[c]; e < w.ns[c + 1]; e++) if (!V.has(w.nt[e])) { V.add(w.nt[e]); Q.push(w.nt[e]); } } return land;
  }

  // --- cosa arriva dal mondo
  hear(x, z, r, from) { if (this.noise.length < 24) this.noise.push([x, z, r, from]); }
  // un colpo gli e' passato vicino: si spaventa e capisce piu' o meno da dove veniva
  sfiora(from, o, f) {
    const dx = f[0] - o.x, dy = f[1] - o.y, dz = f[2] - o.z, L = dx * dx + dy * dy + dz * dz || 1; for (const p of this.l) { if (p.sq === from.sq || !p.alive || p.mode !== 'ground') continue; const k = clamp(((p.x - o.x) * dx + (p.y + 1.1 - o.y) * dy + (p.z - o.z) * dz) / L, 0, 1); if (k < .02 || Math.hypot(o.x + dx * k - p.x, o.y + dy * k - p.y - 1.1, o.z + dz * k - p.z) > 1.7) continue; this.allarme(p, from, .5); } }
  hurt(p, from) { const B = p.b; if (!B) return; B.hurt = this.G.t; B.raff = Math.min(B.raff, 3); B.n1 += gau() * lerp(2.6, 1.0, B.s) * RAD; B.n2 += gau() * lerp(2.0, .8, B.s) * RAD; B.set = Math.min(1, B.set + .35); B.racc = null; if (B.heal > 0 && dado(.7)) B.heal = 0; if (from && from.sq !== p.sq && from.alive) { this.allarme(p, from, 1); if (this.G.coop) for (const q of this.l) if (q !== p && q.sq === p.sq && q.alive && !q.ko && Math.hypot(q.x - p.x, q.z - p.z) < 45) this.allarme(q, from, .35); } }
  allarme(p, from, k) {
    const B = p.b, t = this.G.t, D = Math.hypot(from.x - p.x, from.z - p.z); B.chi = from; B.nota[from.i] = Math.min(1.2, B.nota[from.i] + .55 * k); B.ferma = 0; B.strT = Math.min(B.strT, rnd(0, .25)); if (B.tgt && B.vis) { if (B.tgt !== from && dado(.25)) B.think = 0; return; }
    const er = (lerp(.42, .16, B.s) * D) * k; B.all = [from.x + gau() * er * .6, from.z + gau() * er * .6]; B.allT = t + rnd(1.6, 3.2); B.giraT = Math.max(B.giraT || 0, t + rnd(.12, .45) * (1.3 - B.s)); B.lx0 = B.all[0]; B.lz0 = B.all[1]; B.loud = t; if (B.st === 'libero' || B.st === 'cerca') B.think = Math.min(B.think, rnd(.15, .5));
  }

  // --- percorsi
  vai(p, x, y, z, fine = true) {
    const w = this.w, B = p.b;
    // strada di Recast; chi si e' incastrato (piano) torna ai tratti provati del grafo
    if (w.strade && !(B.piano > this.G.t)) {
      this.budget--; const V = this.strada(() => w.strade.cerca(p.x, p.y, p.z, x, y, z)); if (V) { const u = V[V.length - 1]; if (fine && Math.hypot(u[0] - x, u[2] - z) > .5 && this.sgombro(...u, x, y, z)) V.push([x, y, z]); V.recast = true; B.via = V; B.i = V.length > 1 ? 1 : 0; B.tp = rnd(.2, .4); B.perso = 0; return true; }
      this.budget++;
    }
    const n = w.nearNode(x, y, z); if (n < 0) return false; this.budget--; const s = w.nearNode(p.x, p.y, p.z, true), q = this.P.find(s < 0 ? w.nearNode(p.x, p.y, p.z) : s, n); if (!q || !q.length) return false;
    const N = w.nn, V = q.map((i) => [N[i * 4], N[i * 4 + 1], N[i * 4 + 2], i]); if (fine && Math.hypot(V[V.length - 1][0] - x, V[V.length - 1][2] - z) > .5 && this.sgombro(...V[V.length - 1], x, y, z)) V.push([x, y, z]);
    B.via = V; B.i = 0; B.tp = 0; if (V.length > 1 && !(B.piano > this.G.t) && Math.hypot(V[0][0] - p.x, V[0][2] - p.z) < 2.5 && this.sgombro(p.x, p.y, p.z, ...V[1])) B.i = 1; return true;
  }
  // se la libreria si rompe si torna al grafo per tutta la partita
  strada(f) { try { return f(); } catch (e) { console.warn('strade', e); this.w.strade = null; return null; } }
  // si puo' andare dritti da qui a li'? Due file di raggi alle spalle e il suolo passo per passo
  sgombro(ax, ay, az, x, y, z) {
    const w = this.w, dx = x - ax, dz = z - az, L = Math.hypot(dx, dz); if (L < .3) return true; if (Math.abs(y - ay) > L * .9 + .5) return false; const nx = dx / L, nz = dz / L, sl = (y - ay) / L, k = 1 / Math.hypot(1, sl);
    for (const s of [-.36, .36]) for (const h of [.3, .95, 1.55]) if (w.blocked(ax - nz * s, ay + h, az + nx * s, nx * k, sl * k, nz * k, L / k)) return false;
    let f = ay; for (let q = .5; q < L; q += .6) { const g = this.suolo(ax + nx * q, f, az + nz * q); if (g === null || Math.abs(g - f) > .46 || g < .15) return false; f = g; } return Math.abs(f - y) < 1;
  }
  suolo(x, y, z) { const r = this.w.ray(x, y + .75, z, 0, -1, 0, 1.7, null); return r < 1.69 ? y + .75 - r : null; }
  // segue il percorso tagliando gli angoli che vede liberi. Vero quando e' arrivato
  segui(p, dt) {
    const B = p.b, V = B.via, M = this.M; if (!V) return true; let q = V[B.i], dx = q[0] - p.x, dz = q[2] - p.z, D = Math.hypot(dx, dz); const ult = B.i >= V.length - 1;
    if (ult) { if (D < .4) { B.via = null; return true; } } else if (D < .45 && Math.abs(q[1] - p.y) < 1.3) B.i++; else if ((B.tp -= dt) < 0 && V.recast && this.w.strade) {
      // spinto fuori strada (schivate, urti): se il prossimo angolo non si vede piu' si rifa' il conto da qui
      B.tp = rnd(.18, .32); const s = this.w.strade, n = V[B.i + 1]; if (this.strada(() => s.dritto(p.x, p.y, p.z, ...n))) { B.i++; B.perso = 0; } else if (this.strada(() => s.dritto(p.x, p.y, p.z, ...q))) B.perso = 0; else if (++B.perso > 2 && this.budget > 0) { const f = V[V.length - 1]; this.vai(p, f[0], f[1], f[2]); return false; }
    } else if (B.tp < 0) { B.tp = rnd(.10, .18); const n = V[B.i + 1]; if (!(B.piano > this.G.t) && Math.hypot(n[0] - p.x, n[2] - p.z) < 15 && this.sgombro(p.x, p.y, p.z, ...n)) B.i++; }
    q = V[B.i]; dx = q[0] - p.x; dz = q[2] - p.z; D = Math.hypot(dx, dz) || 1; M.x = dx / D; M.z = dz / D; if (ult && D < 1.3) M.lento = clamp(D / 1.3, .35, 1);
    // nessuno cammina dritto come un filo: la rotta ondeggia quando c'e' spazio
    if (D > 5) { B.onda = clamp((B.onda || 0) + gau() * dt * .8 - (B.onda || 0) * dt * .7, -.16, .16); const c = Math.cos(B.onda), s = Math.sin(B.onda), x = M.x; M.x = x * c - M.z * s; M.z = x * s + M.z * c; } return false;
  }

  // --- un fotogramma
  update(dt) {
    const G = this.G; this.budget = 1; this.cerche = 1; this.addosso.fill(0); for (const p of this.l) if (p.alive && p.b.tgt && p.b.vis) this.addosso[p.b.tgt.i]++;
    // il primo a pensare cambia ogni volta: i calcoli lunghi si dividono fra i fotogrammi
    const n = this.l.length; this.giro = (this.giro || 0) + 1; for (let k = 0; k < n; k++) { const p = this.l[(k + this.giro) % n]; if (!p.alive) continue; if (p.mode !== 'ground' && this.scorta(p, dt)) continue; if (p.mode === 'plane') this.jump(p); else if (p.mode === 'fall' || p.mode === 'chute') this.drop(p, dt); else this.uno(p, dt); } this.noise.length = 0;
  }
  jump(p) { const G = this.G, B = p.b, q = G.plane(G.t); const [x, , z] = B.land, e = Math.hypot(q.x - x, q.z - z); if (B.pd === undefined) B.pd = 1e9; if ((e > B.pd && G.t > .5) || e < 45 || q.end) { p.mode = 'fall'; p.x = q.x; p.z = q.z; p.y = q.y - 3; B.t0 = G.t; B.f = [p.x, p.y, p.z]; B.T = Math.max(8.5, e / 13); B.py = p.y; } B.pd = e; }
  drop(p, dt) { // plana con una curva larga, gli ultimi metri scende quasi a piombo
    const B = p.b, G = this.G, k = clamp((G.t - B.t0) / B.T, 0, 1), [x, y, z] = B.land, u = ss(0, .88, k), px = p.x, pz = p.z, L = Math.hypot(x - B.f[0], z - B.f[2]) || 1, c = Math.sin(u * TAU) * Math.min(9, L * .12) * B.lato; p.x = lerp(B.f[0], x, u) - (z - B.f[2]) / L * c; p.z = lerp(B.f[2], z, u) + (x - B.f[0]) / L * c;
    const h = B.f[1] - y, f = k < .5 ? k * k * 3.1 : lerp(.775, 1, (k - .5) / .5); p.y = y + h * (1 - Math.min(1, f)); if (k >= .5 && p.mode === 'fall') p.mode = 'chute'; p.vx = (p.x - px) / dt; p.vz = (p.z - pz) / dt; if (Math.hypot(p.vx, p.vz) > .5) p.yaw += wrap(Math.atan2(-p.vx, -p.vz) - p.yaw) * (1 - Math.exp(-3 * dt));
    if (k >= 1) { p.mode = 'ground'; p.y = y; p.vx = p.vz = 0; B.giu = G.t + rnd(.15, .5); B.ferma = G.t + rnd(.3, 1.1); B.think = rnd(.3, 1); }
  }

  aTerra(p, dt) { const B = p.b, M = this.M; M.x = M.z = M.sp = 0; M.sprint = M.jump = false; M.cr = true; M.lento = 1; B.tgt = B.soc = B.racc = B.R = null; B.vis = false; B.st = 'libero'; B.via = null; B.raff = 0; p.ads = false; this.muovi(p, this.G.t, dt, null); }
  uno(p, dt) {
    p.aiuta = false; if (p.ko) { this.aTerra(p, dt); return; }
    const G = this.G, B = p.b, t = G.t, W = p.w[p.cur], M = this.M; B.cool -= dt; this.vista(p, dt); this.udito(p, t); this.chiamata(p, t);
    if (p.rel > 0 && (p.rel -= dt) <= 0) { const am = WEAPONS[W.k].ammo, n = Math.min(magSize(W) - W.n, p.ammo[am]); W.n += n; p.ammo[am] -= n; }
    if (B.heal > 0 && (B.heal -= dt) <= 0) G.plate(p);
    if ((B.think -= dt) < 0) { B.think = rnd(.35, .8); if (B.tgt) this.decidi(p, t); if (!B.tgt) { if (B.st !== 'libero' && B.st !== 'fuga' && B.st !== 'soccorri') B.st = 'libero'; if (this.budget > 0) this.pensa(p, t); else B.think = rnd(.02, .12); } }
    M.x = M.z = 0; M.sp = 0; M.sprint = M.cr = M.jump = false; M.lento = 1; p.ads = false; B.mira = 0; if (B.R && B.st !== 'coperto' && B.st !== 'sporgi') B.R = null; const le0 = p.le; this[B.st](p, t, dt, W); if (!B.R || p.le === le0) p.le = Math.abs(p.le) < .01 ? 0 : damp(p.le, 0, 14, dt);
    if (B.ferma > t && B.st === 'libero') M.sp = 0; if (B.giu > t) M.cr = true; if (B.heal > 0) { M.sprint = false; M.sp = Math.min(M.sp, 2.7); p.ads = false; }
    this.festeggia(p, t); this.muovi(p, t, dt, W); if (!p.em) this.guarda(p, t, dt, W); this.grilletto(p, t, dt, W); G.auto(p);
  }

  // chi ha appena eliminato qualcuno, ogni tanto, si concede un'emote; chi vince la fa di sicuro. Smette appena succede qualcosa
  festeggia(p, t) {
    const G = this.G, B = p.b, M = this.M, vinto = G.over && !!G.win && G.win.sq === p.sq; if (vinto && !p.em) B.emI = B.emI || t + .4;
    if (B.emI && t > B.emI) { B.emI = 0; const pronto = !B.tgt && B.st === 'libero' && B.heal <= 0 && !p.air && t - B.hurt > 2, l = p.e.g.filter(Boolean), k = l[(Math.random() * l.length) | 0]; if (k && pronto && !G.spazio(p, EMOTE[k])) { p.em = k; p.volta = p.volta ? 0 : 1; B.emF = t + rnd(2.4, 5.5); B.emN = 0; } else if (k && pronto && (B.emN = (B.emN || 0) + 1) < 5) B.emI = t + .6; else B.emN = 0; }   // poco spazio: riprova qualche passo piu' in la'
    if (!p.em) return; if (!vinto && (B.tgt || t > B.emF || B.st !== 'libero')) { p.em = null; return; } M.sp = 0; M.sprint = M.jump = false; M.cr = !!EMOTE[p.em].terra; B.ferma = t + .25;
  }

  // --- sensi: ogni avversario in vista fa salire un'attenzione; si accorge di lui solo quando e' piena
  vista(p, dt) {
    const B = p.b; if ((B.see -= dt) > 0) return; const G = this.G, w = this.w, t = G.t, k = rnd(.10, .17); B.see = k; const N = B.nota, fx = -Math.sin(p.yaw), fz = -Math.cos(p.yaw), cr = p.cr; corpo(p, cr ? OCCHIC : OCCHI, a);
    const sv = lerp(2.4, 6, B.s) * (p.sprint ? .6 : 1) * (B.racc || B.heal > 0 ? .5 : 1) * (t - B.loud < 4 || t - B.hurt < 6 ? 1.4 : 1); let bs = null, bd = 1e9, vedo = false;
    for (const q of G.pl) {
      const i = q.i; if (q.sq === p.sq) continue; if (!q.alive || q.mode === 'plane' || q.mode === 'fall' || q.ko && B.ag < .6) { N[i] = 0; continue; } const dx = q.x - p.x, dz = q.z - p.z, D = Math.hypot(dx, dz), sp = q.fire > 0 && !q.muto, mx = (sp ? 130 : q.cr ? 55 : 90) * (q.me || q.pid ? 1 : .55), mio = q === B.tgt, f = (dx * fx + dz * fz) / (D || 1);
      const fo = D < 2.2 ? 1 : f > .87 ? 1 : f > .5 ? .6 : f > .05 ? .25 : 0; let v = 0;
      if (D < mx && (fo > 0 || mio)) { corpo(q, q.cr ? .75 : 1.2, b); if (w.clear(a, b)) v = 1; else if (D < 60 && w.clear(a, corpo(q, q.cr ? 1.12 : 1.64, b))) v = .45; if (v && D > 5 && !sp && this.coperto_(a, b)) v *= .1; }
      if (!v) { N[i] = Math.max(0, N[i] - k * .3); continue; }
      N[i] = Math.min(1.5, N[i] + k * sv * (mio ? Math.max(fo, .6) * 2 : fo) * v * Math.max(.05, 1.15 - D / mx) ** 1.5 * (q.cr ? .55 : 1) * (.5 + .5 * Math.min(1, Math.hypot(q.vx, q.vz) / 4)) * (sp ? 3 : 1) * (D < 16 ? 1.6 : 1));
      if (N[i] > .4 && N[i] < 1 && !B.tgt && t > (B.dubbio || 0)) { B.dubbio = t + 1.5; B.all = [q.x + gau() * D * .05, q.z + gau() * D * .05]; B.giraT = t + rnd(.08, .3); B.allT = t + rnd(1.2, 2.4); if (dado(.6)) B.ferma = B.allT - .5; }   // gli e' parso di vedere qualcosa: si gira a controllare
      if (N[i] < (mio ? .5 : 1)) continue; if (mio) vedo = v > .2;
      const s = D * (mio ? .6 : 1) * (sp ? .7 : 1) * (q.ko ? 4 : 1) * (q === B.chi && t - B.hurt < 4 ? .5 : 1); if (s < bd) { bd = s; bs = q; }
    }
    if (bs && bs !== B.tgt) { this.nuovo(p, bs, t); vedo = true; } else if (vedo && !B.vis && t - B.seen > .8) { B.react = Math.max(B.react, rnd(.12, .32) * (1.4 - B.s)); B.set = Math.max(B.set, .65); }
    if (B.vis && !vedo && B.know) { B.know[0] += B.pv[0] * .35; B.know[2] += B.pv[1] * .35; B.persoT = t; B.ins = dado(.25 + .5 * B.ne) ? rnd(.15, .7) : 0; }   // l'ultima direzione che ha visto, non dove sei davvero
    B.vis = !!B.tgt && vedo; if (B.vis) B.seen = t; if (B.tgt && (!B.tgt.alive || t - B.seen > lerp(8, 17, B.cu))) this.molla(p, t);
  }
  coperto_(o, q) { // la linea o -> q passa dentro un cespuglio?
    const dx = q.x - o.x, dz = q.z - o.z, L = Math.hypot(dx, dz), n = Math.ceil(L / 5); let u = -1; for (let i = 0; i <= n; i++) { const k = ((o.x + dx * i / n + 256) >> 3) * 64 + ((o.z + dz * i / n + 256) >> 3); if (k === u) continue; u = k; for (const c of this.frasche.get(k) || []) { const s = ((c[0] - o.x) * dx + (c[2] - o.z) * dz) / (L * L); if (s * L < 1.5 || (s - 1) * L > .6) continue; const j = Math.min(s, 1); if (Math.hypot(o.x + dx * j - c[0], o.z + dz * j - c[2]) < .8 * c[3] && o.y + (q.y - o.y) * j < c[1] + 1.15 * c[3]) return true; } } return false;
  }
  nuovo(p, q, t) { // si accorge di qualcuno: sorpresa, tempo di reazione, mira ancora larga
    const B = p.b, D = Math.hypot(q.x - p.x, q.z - p.z), calmo = t - B.loud > 6 && t - B.hurt > 6; B.tgt = q; B.know = [q.x, q.y, q.z]; B.pp = [q.x + gau() * D * .035, q.y, q.z + gau() * D * .035]; B.pv = [0, 0]; B.react = lerp(.55, .22, B.s) * rnd(.75, 1.5) + (calmo ? rnd(.05, .4) : 0) + (dado(.12 * (1 - B.s)) ? .55 : 0); B.set = 1; B.lf = lerp(rnd(.1, 1.15), rnd(.7, 1.1), B.s); B.alt = dado(.62) ? 1.15 : dado(.2 + B.s * .6) ? 1.36 : .85; B.raff = 0; B.racc = null; B.heal = 0; B.ferma = 0; B.think = Math.min(B.think, B.react * .7); if (B.st === 'libero' || B.st === 'cerca') { B.st = 'scontro'; B.via = null; B.meta = null; } B.strT = 0; }
  molla(p, t) { const B = p.b; if (B.tgt && !B.tgt.alive) { B.ferma = t + rnd(.3, 1.3); if (dado(.12 + .3 * B.ag)) B.emI = t + rnd(.5, 1.4); } B.tgt = null; B.vis = false; B.st = 'libero'; B.via = null; B.meta = null; B.think = Math.min(B.think, .3); B.oT = 0; }
  udito(p, t) {
    const B = p.b; for (const [x, z, r, f] of this.noise) { if (f && f.sq === p.sq || (B.tgt && B.vis)) continue; const D = Math.hypot(x - p.x, z - p.z); if (D > r * lerp(.5, .95, B.s) * (p.sprint ? .7 : 1) || (t - B.loud < 1.2 && !dado(.3))) continue; const er = D * lerp(.32, .12, B.s); B.lx0 = x + gau() * er; B.lz0 = z + gau() * er; B.loud = t; B.vicino = D < 14; if (!B.tgt && (D < 45 || dado(.4))) { B.all = [B.lx0, B.lz0]; B.giraT = t + rnd(.15, .6); B.allT = B.giraT + rnd(.8, D < 25 ? 3 : 1.7); } if (!B.tgt && D < 25) B.think = Math.min(B.think, rnd(.2, .7)); }
  }

  // --- scelte in combattimento
  decidi(p, t) {
    const B = p.b, G = this.G, T = B.tgt, W = p.w[p.cur], wp = WEAPONS[W.k], z = G.z, F = p.hp + p.ar, dOut = Math.hypot(p.x - z.x, p.z - z.z) - z.r, D = Math.hypot(B.know[0] - p.x, B.know[2] - p.z), perso = t - B.seen;
    if (dOut > 2 && (!B.vis || p.hp < 60 || z.dmg > 4)) { this.molla(p, t); return; }                       // la zona brucia: prima si esce
    const voglia = (F < 60 + 70 * B.ca ? .55 : 0) + (p.rel > 0 && D < 50 ? .15 + .4 * B.s : 0) + (t - B.hurt < .8 ? .12 + .3 * B.ca : 0) + (D > wp.bot[0] * 1.8 ? .25 * B.ca : 0);
    if (B.st === 'scontro') { if (t - B.ripT > 2.2 && dado(voglia * .8)) { if (F < 90 && dado(.45 * B.ca) && this.scappa(p, t)) return; if (this.riparati(p, t)) return; } if (!B.vis && perso > rnd(.5, 1.6)) { if (B.ag + (wp.bot[0] < 16 ? .25 : 0) > .45 || dado(.3)) this.insegui(p, t); else if (t - B.ripT > 2 && dado(.6)) this.riparati(p, t); else if (perso > 4) this.insegui(p, t); } }
    else if (B.st === 'cerca') { if (B.vis) { B.st = 'scontro'; B.via = null; } }
  }
  insegui(p, t) { const B = p.b; if (this.budget <= 0 || !B.know) return; B.st = 'cerca'; B.ce = { n: 0, fino: 0 }; this.conta.ricerche++; this.vai(p, ...B.know); }
  // cerca vicino un punto che il nemico non vede: basta che nasconda chi sta accovacciato
  riparati(p, t) {
    const B = p.b, K = B.know; if (this.cerche <= 0 || !K) return false; this.cerche--; B.ripT = t; const w = this.w, z = this.G.z, via = Math.atan2(p.x - K[0], p.z - K[2]); let best = null, bs = 1e9; e1.set(K[0], K[1] + 1.5, K[2]);
    for (let i = 0; i < 16; i++) { const an = via + gau() * 1.15, r = rnd(1.6, 10), x = p.x + Math.sin(an) * r, zz = p.z + Math.cos(an) * r, y = this.suolo(x, p.y, zz); if (y === null || y < .3 || Math.hypot(x - z.x, zz - z.z) > z.r) continue; if (w.clear(e1, b.set(x, y + .85, zz))) continue; const alto = !w.clear(e1, b.setY(y + 1.6)), s = r + (alto ? 0 : 1.2) + (i & 1); if (s < bs && this.sgombro(p.x, p.y, p.z, x, y, zz)) { bs = s; best = [x, y, zz, alto]; } }
    // se c'e' uno spigolo o un muretto vero ci si mette a ridosso, come fa il giocatore col suo tasto: prima fra se' e il nemico, poi vicino al punto trovato
    B.C = null; for (const [x, y, zz, m] of best ? [[p.x, p.y, p.z, 5], [best[0], best[1], best[2], 1.8]] : [[p.x, p.y, p.z, 5]]) {
      const c = trova(w, x, y, zz, Math.atan2(x - K[0], zz - K[2]), m); if (!c) continue; const o = punto(c, c.s), g = this.suolo(o[0], y, o[1]);
      if (g === null || Math.hypot(o[0] - z.x, o[1] - z.z) > z.r || w.clear(e1, b.set(o[0], g + .85, o[1])) || !this.sgombro(p.x, p.y, p.z, o[0], g, o[1])) continue; best = [o[0], g, o[1], c.alto]; bs = Math.hypot(o[0] - p.x, o[1] - p.z); B.C = c; this.conta.spigoli++; break; }
    if (!best) return false; this.conta.ripari++; B.rip = best; B.esp = [p.x, p.y, p.z]; B.via = [best]; B.i = 0; B.st = 'riparo'; B.fine = t + 1 + bs / 3; B.corre = dado(.35 + .5 * B.ca) || p.rel > 0; B.giri = 0; return true;
  }
  scappa(p, t) {
    const B = p.b, K = B.know; if (this.budget <= 0 || !K) return false; const w = this.w, z = this.G.z, N = w.nn, vx = p.x - K[0], vz = p.z - K[2], L = Math.hypot(vx, vz) || 1; e1.set(K[0], K[1] + 1.5, K[2]);
    for (let i = 0; i < 10; i++) { const an = Math.atan2(vx, vz) + gau() * .8, r = rnd(18, 42), n = w.nearNode(p.x + Math.sin(an) * r, p.y, p.z + Math.cos(an) * r); if (n < 0) continue; const x = N[n * 4], y = N[n * 4 + 1], q = N[n * 4 + 2]; if (((x - p.x) * vx + (q - p.z) * vz) / L < 5 || Math.hypot(x - z.x, q - z.z) > z.r - 2 || w.clear(e1, b.set(x, y + 1.3, q))) continue; if (this.vai(p, x, y, q)) { B.st = 'fuga'; B.fine = t + 9; this.conta.fughe++; return true; } } return false;
  }

  // --- stati: riempiono M con la voglia di muoversi
  scontro(p, t, dt, W) {
    const B = p.b, M = this.M, wp = WEAPONS[W.k], dx = B.know[0] - p.x, dz = B.know[2] - p.z, D = Math.hypot(dx, dz) || 1, want = wp.bot[0]; B.mira = 1; p.ads = D > lerp(13, 8, B.s) && !(p.rel > 0) && !p.air;
    if ((B.strT -= dt) < 0) { const r = Math.random(); B.str = r < .22 ? 0 : B.str && r < .8 ? -B.str : dado(.5) ? 1 : -1; B.strT = B.str ? rnd(.25, 1.25) * (dado(.2) ? 1.8 : 1) : rnd(.2, .9); if (D > 11 && dado(.16 + .1 * B.ca)) B.giu = t + rnd(.6, 1.9); if (D < 13 && dado(.10 * B.ne)) M.jump = true; }
    const ap = D > want * 1.5 ? 1 : D < want * .4 ? -1 : B.ag > .72 && D > want * .8 ? .7 : 0; let x = -dz / D * B.str + dx / D * ap * .8, z = dx / D * B.str + dz / D * ap * .8; const l = Math.hypot(x, z); if (l > .05) { x /= l; z /= l; if (!this.passo(p, x, z)) { B.str = -B.str || B.lato; B.strT = rnd(.3, .8); x = z = 0; } } M.x = x; M.z = z; M.sp = 4.7 * lerp(1, .62, B.ak);
  }
  riparo(p, t, dt) { const B = p.b, M = this.M; const arr = this.segui(p, dt); M.sp = B.corre ? 6.7 : 4.7; M.sprint = B.corre; B.mira = B.corre ? 0 : 1; if (B.corre && B.rip && Math.hypot(B.rip[0] - p.x, B.rip[2] - p.z) < 2.6 && Math.hypot(p.vx, p.vz) > 5.4 && dado(.12)) B.giu = t + .7; if (arr || t > B.fine) { B.via = null; B.st = 'coperto'; B.fine = t + rnd(.6, 2.4) + (p.hp < 50 ? 1.6 * B.ca : 0); B.giu = Math.max(B.giu, t + (B.rip[3] ? 0 : .4)); } }
  // a ridosso di uno spigolo: stesse mosse del giocatore. Falso se non si puo' (piu') fare
  ridosso(p, dt, fuori) { const B = p.b, M = this.M, r = this.r; if (!B.C || !B.corpo) return false; B.R ||= new Riparo(this.w, B.C); if (!B.R.passo(B.corpo, p.yaw, p.pitch, { x: 0, z: 0, fuori, giu: false }, dt, r)) { B.R = B.C = null; return false; } M.x = r.x; M.z = r.z; M.sp = r.v; M.cr = r.cr; p.le = r.le; return true; }
  coperto(p, t, dt, W) {
    const B = p.b, M = this.M, wp = WEAPONS[W.k]; if (!this.ridosso(p, dt, false)) M.cr = !B.rip[3] || B.ca > .55; B.mira = 1; p.ads = false; if (W.n < magSize(W) * .7 && !(p.rel > 0)) this.reload(p, W, wp);
    if (p.plates > 0 && p.ar <= PLATE * (PLATES - 1) && B.heal <= 0 && !(p.rel > 0) && t - B.hurt > .6) { B.heal = 1.5; B.fine = Math.max(B.fine, t + 1.7); }
    if (B.vis && t - B.hurt < .5) { B.st = 'scontro'; return; }                                              // l'hanno aggirato
    if (t < B.fine || p.rel > 0 || B.heal > 0) return; if (t - B.seen > 6 || B.giri > 3) { if (B.ag > .4 || dado(.4)) this.insegui(p, t); else this.molla(p, t); return; }
    B.st = 'sporgi'; this.conta.sporte++; B.giri++; B.fine = t + rnd(1.1, 3.2); B.set = Math.max(B.set, .55); if (B.rip[3] && !B.R) { B.via = [B.esp]; B.i = 0; }
  }
  sporgi(p, t, dt) { const B = p.b, M = this.M; B.mira = 1; p.ads = true; if (this.ridosso(p, dt, true)) { if (t > B.fine || (t - B.hurt < .25 && dado(.04 + .08 * B.ca)) || p.rel > 0) { if (B.vis && B.ag > .8 && p.hp > 60) { B.st = 'scontro'; B.via = null; } else { B.st = 'coperto'; B.fine = t + rnd(.5, 1.9); } } return; } if (B.via) { if (B.vis && dado(.2)) B.via = null; else { this.segui(p, dt); M.sp = 3.6; } } if (t > B.fine || (t - B.hurt < .25 && dado(.04 + .08 * B.ca)) || p.rel > 0) { if (B.vis && B.ag > .6 && p.hp > 60) { B.st = 'scontro'; B.via = null; return; } B.via = B.rip[3] ? [B.rip] : null; B.i = 0; B.corre = false; B.st = 'riparo'; B.fine = t + 2; } }
  cerca(p, t, dt, W) {
    const B = p.b, M = this.M, D = Math.hypot(B.know[0] - p.x, B.know[2] - p.z); B.mira = D < 26 ? 1 : 0; const arr = this.segui(p, dt); M.sp = D > 13 ? 4.7 : lerp(3.6, 2.5, B.ca); p.ads = D < 18 && B.ca > .3; if (W.n < magSize(W) * .4 && !(p.rel > 0)) this.reload(p, W, WEAPONS[W.k]);
    if (!arr) return; M.sp = 0; const c = B.ce; if (!c.fino) { c.fino = t + rnd(.9, 2.6); B.oT = 0; B.giro = 1; } B.mira = 0; if (t < c.fino) return;       // guardati intorno, poi prova un altro angolo
    if (c.n++ < 1 + B.cu * 2.5 && this.budget > 0) { const an = Math.random() * TAU, r = rnd(4, 12), n = this.w.nearNode(p.x + Math.sin(an) * r, p.y, p.z + Math.cos(an) * r), N = this.w.nn; if (n >= 0) { this.vai(p, N[n * 4], N[n * 4 + 1], N[n * 4 + 2]); B.know = [N[n * 4], N[n * 4 + 1], N[n * 4 + 2]]; } c.fino = 0; } else if (c.n > 1 + B.cu * 2.5) this.molla(p, t);
  }
  fuga(p, t, dt) { const B = p.b, M = this.M; const arr = this.segui(p, dt); M.sp = 6.7; M.sprint = true; if (arr || t > B.fine) { this.molla(p, t); B.ferma = t + rnd(.4, 1.6); B.giu = t + rnd(.5, 2.5) * B.ca; B.all = [B.lx0 = p.x - p.vx, B.lz0 = p.z - p.vz]; } }
  libero(p, t, dt, W) {
    const B = p.b, M = this.M; if (W && W.n < magSize(W) * .6 && !(p.rel > 0) && B.raffT !== undefined && t - B.raffT > 1 + 2.5 * (1 - B.s)) this.reload(p, W, WEAPONS[W.k]);
    if (B.racc) { const i = this.G.items.get(B.racc.id); M.sp = 0; if (!i) { B.racc = null; return; } if (t > B.racc.t) { B.racc = null; if (Math.hypot(i.x - p.x, i.z - p.z) < 2.1 && this.G.worth(p, i) > .05) this.G.take(p, i); B.ferma = t + rnd(0, .5); B.think = Math.min(B.think, .25); } return; }
    const arr = this.segui(p, dt); if (arr) { if (B.meta) { if (B.meta[0] === 'l' && this.G.items.has(B.meta[1])) B.racc = { id: B.meta[1], t: t + rnd(.3, .85) }; else if (B.meta[0] === 'w') { B.ferma = t + (dado(.35) ? rnd(1.5, 4.5) : rnd(.2, 1.4)); B.oT = 0; if (dado(.25 * B.ca)) B.giu = B.ferma; } B.meta = null; B.think = Math.min(B.think, rnd(.1, .4)); } return; }
    // passo: scatta a tratti, cammina quando ha sentito qualcuno vicino, non corre in casa
    const zona = B.meta && B.meta[0] === 'z', cauto = t - B.loud < 5 && B.vicino && !zona; if ((B.fiato -= dt) < -rnd(1.5, 4)) B.fiato = rnd(4, 10); if ((B.casaT = (B.casaT || 0) - dt) < 0) { B.casaT = rnd(.4, .7); B.casa = this.w.ray(p.x, p.y + 1.7, p.z, 0, 1, 0, 6, null) < 5.9; }
    const V = B.via, lungo = V && (V.length - B.i > 2 || Math.hypot(V[B.i][0] - p.x, V[B.i][2] - p.z) > 7); M.sprint = lungo && !B.casa && !cauto && (B.fiato > 0 || (zona && this.G.z.moving) || !!B.meta && B.meta[0] === 'c'); M.sp = M.sprint ? 6.7 : cauto ? lerp(4.2, 2.4, B.ca) : B.casa ? 3.9 : 4.7; if (cauto) { p.ads = B.ca > .5; }
  }

  // --- il corpo: stesse regole del giocatore, con l'inerzia di chi corre
  passo(p, x, z) { // un passo di lato e' libero? niente muri, niente vuoto
    const w = this.w; if (w.blocked(p.x, p.y + .45, p.z, x, 0, z, .85) || w.blocked(p.x, p.y + 1.25, p.z, x, 0, z, .8)) return false; const g = this.suolo(p.x + x * .8, p.y, p.z + z * .8); return g !== null && g > .2 && g - p.y > -.8;
  }
  muovi(p, t, dt, W) {
    const B = p.b, M = this.M, w = this.w, C = B.corpo ||= new Body(w), mv = W ? WEAPONS[W.k].move : 1; C.sub = .017; C.mode = 'ground'; if (Math.hypot(C.p.x - p.x, C.p.z - p.z) > .3 || Math.abs(C.p.y - p.y) > .5) { C.g = true; C.v.set(p.vx, 0, p.vz); C.slide = 0; } C.p.set(p.x, p.y, p.z);
    let x = M.x, z = M.z, sp = M.sp * M.lento * mv * B.pas; if (B.scartoT > t) { const c = x; x = x * .3 - z * B.scarto; z = z * .3 + c * B.scarto; }
    const v = Math.hypot(p.vx, p.vz); if (sp > .1 && (x || z)) { // la direzione gira con un raggio, non di scatto: nelle curve strette si rallenta
      if (v < 1.2 || !(B.dx || B.dz)) { B.dx = x; B.dz = z; } else { const h = Math.atan2(B.dx, B.dz), e = wrap(Math.atan2(x, z) - h), r = lerp(11, 5.5, clamp((v - 2) / 4.5, 0, 1)) * dt, n = h + clamp(e, -r, r); B.dx = Math.sin(n); B.dz = Math.cos(n); sp *= clamp(.35 + .65 * Math.cos(e), .3, 1); if (Math.abs(e) > 2.2) { B.dx = x; B.dz = z; } }
      x = B.dx; z = B.dz;
      // ostacolo basso davanti: salta
      if (v > 1.5 && C.g && (B.saT = (B.saT || 0) - dt) < 0) { B.saT = .1; if (w.blocked(p.x, p.y + .38, p.z, x, 0, z, .55 + v * .08) && !w.blocked(p.x, p.y + 1.0, p.z, x, 0, z, 1.3) && !w.blocked(p.x, p.y + 1.7, p.z, x, 0, z, 1.3) && this.suolo(p.x + x * .7, p.y, p.z + z * .7) - p.y > .3) M.jump = true; else if (M.sprint && !B.casa && B.st === 'libero' && dado(.003 * B.ne)) M.jump = true; }
    } else { sp = 0; B.dx = B.dz = 0; }
    // non si sta uno dentro l'altro
    let sx = 0, sz = 0; for (const q of this.G.pl) { if (q === p || !q.alive || q.mode !== 'ground' || Math.abs(q.y - p.y) > 1.5) continue; const ax = p.x - q.x, az = p.z - q.z, D = Math.hypot(ax, az); if (D < .95) { const k = (.95 - D) / .95 * 5 / (D || 1); sx += ax * k || gau(); sz += az * k || gau(); } }
    const ix = x * sp + sx, iz = z * sp + sz, il = Math.hypot(ix, iz); if (M.jump) this.conta.salti++; const sl = C.slide; const x0 = p.x, z0 = p.z; C.v.x = p.vx; C.v.z = p.vz; C.step({ x: il ? ix / il : 0, z: il ? iz / il : 0, sprint: M.sprint && il > 5, crouch: M.cr, jump: M.jump, speed: M.cr ? Math.min(il, 2.5 * mv) : il }, dt); if (C.slide > 0 && !(sl > 0)) this.conta.scivolate++;
    p.x = C.p.x; p.y = C.p.y; p.z = C.p.z; p.vx = C.v.x; p.vz = C.v.z; p.cr = C.cr; p.air = !C.g && !(C.co > 0); const rx = (p.x - x0) / dt, rz = (p.z - z0) / dt, rv = Math.hypot(rx, rz), nv = Math.hypot(p.vx, p.vz); if (nv > .8 && rv < nv * .6) { p.vx = rx; p.vz = rz; }   // contro un muro non si corre sul posto
    p.sprint = M.sprint && nv > 5 && !p.cr && Math.abs(wrap(Math.atan2(-p.vx, -p.vz) - p.yaw)) < .8;
    // fermo mentre vuole andare: scarto e salto, poi un'altra strada, solo alla fine il nodo piu' vicino
    if (M.sp * M.lento > 1.2 && il > .8) { if ((B.sT += dt) > .7) { const m = Math.hypot(p.x - B.sx, p.z - B.sz); B.sT = 0; B.sx = p.x; B.sz = p.z; if (m < .3 && B.via) { B.inc = t - (B.bT || -99) < 14 && Math.hypot(p.x - B.bx, p.z - B.bz) < 2.5 ? (B.incP || 0) + 1 : 1; B.incP = B.inc; B.bT = t; B.bx = p.x; B.bz = p.z;      // di nuovo nello stesso posto: si passa al rimedio dopo
          this.conta.blocchi++; if (B.inc === 1) { B.scarto = dado(.5) ? 1 : -1; B.scartoT = t + .4; M.jump = true; }
          else if (B.inc === 2) { const f = B.via[B.via.length - 1]; B.piano = t + 5; const A = B.via[B.i - 1], Z = B.via[B.i]; if (A && Z && A[3] !== undefined && Z[3] !== undefined && (B.guai = (B.guai || 0) + 1) > 1) this.P.no.add(A[3] * 65536 + Z[3]); if (!this.vai(p, f[0], f[1], f[2], false)) B.via = null; }      // la scorciatoia era sbagliata: si torna sui tratti provati, senza tagliare
          else if (B.inc === 3) { B.via = null; B.meta = null; B.think = 0; } else { const n = w.nearNode(p.x, p.y, p.z, true), k = n < 0 ? w.nearNode(p.x, p.y, p.z) : n, N = w.nn; if (k >= 0) { this.conta.trasporti++; B.via = [[N[k * 4], N[k * 4 + 1], N[k * 4 + 2]]]; B.i = 0; if (B.inc > 5 && !this.visto(p)) { p.x = N[k * 4]; p.y = N[k * 4 + 1]; p.z = N[k * 4 + 2]; B.incP = 0; } } } } } } else { B.sT = 0; B.sx = p.x; B.sz = p.z; }
  }
  visto(p) { for (const q of this.G.pl) if ((q.me || q.pid) && q.alive && Math.hypot(q.x - p.x, q.z - p.z) < 70 && this.w.clear(a.set(q.x, q.y + 1.6, q.z), b.set(p.x, p.y + 1, p.z))) return true; return false; }

  // --- la testa: una molla che insegue il punto guardato. In mira il punto e' quello che il bot crede, con ritardo e mano incerta
  guarda(p, t, dt, W) {
    const B = p.b, T = B.tgt, M = this.M, ey = p.y + (p.cr ? OCCHIC : OCCHI); let ty = null, tp = 0, om = 5.5, ze = 1, vm = 4.2; const wp = W && WEAPONS[W.k], caccia = T && B.mira && (B.vis || t - B.seen < 9);
    B.ak = clamp(B.ak + (p.ads ? 1 : -1) * dt / (wp ? wp.adsT * 1.15 : .2), 0, 1);
    if (caccia) {
      if (B.vis) { const ri = lerp(.30, .13, B.s), k = 1 - Math.exp(-dt / ri); B.pp[0] += (T.x - B.pp[0]) * k; B.pp[1] += (T.y - B.pp[1]) * k; B.pp[2] += (T.z - B.pp[2]) * k; const kv = 1 - Math.exp(-dt * 3.2); B.pv[0] += (T.vx - B.pv[0]) * kv; B.pv[1] += (T.vz - B.pv[1]) * kv; B.know[0] = T.x; B.know[1] = T.y; B.know[2] = T.z; B.rit_ = ri; B.react -= dt; } else { const k = 1 - Math.exp(-3 * dt); for (let i = 0; i < 3; i++) B.pp[i] += (B.know[i] - B.pp[i]) * k; B.pv[0] *= 1 - k; B.pv[1] *= 1 - k; }
      corpo(p, OCCHI, e1); const an = (B.rit_ || .2) * B.lf, dx = B.pp[0] + B.pv[0] * an - e1.x, dz = B.pp[2] + B.pv[1] * an - e1.z, D = Math.max(.8, Math.hypot(dx, dz)); B.D = D;
      // mano: rumore lento in gradi, piu' un errore in metri che da vicino diventa un angolo grande
      B.set = Math.max(0, B.set - dt * lerp(.45, 1.1, B.s) * (B.vis ? 1 : .2)); const mob = Math.hypot(p.vx, p.vz) / 4.7, uman = T.me || T.pid, sig = Math.hypot(lerp(1.75, .72, B.s) * RAD, lerp(.40, .20, B.s) / D) * (1 + 1.5 * B.set) * (1 + .45 * mob) * lerp(1.35, 1, B.ak) * (p.cr ? .85 : 1) * (p.air ? 2.2 : 1) * (t - B.hurt < 1 ? 1.35 : 1) * (uman ? lerp(1.25, 1, clamp(t / 150, 0, 1)) * (this.addosso[T.i] > 1 ? 1.25 : 1) : 1.05), kn = dt / .32, q = sig * Math.sqrt(2 * kn); B.n1 += -B.n1 * kn + q * gau(); B.n2 += -B.n2 * kn + q * .7 * gau();
      ty = Math.atan2(-dx, -dz) + B.n1; tp = Math.atan2(B.pp[1] + (T.cr && B.vis ? B.alt * .62 : B.alt) - ey, D) + B.n2; B.ty = ty; B.tq = tp; om = lerp(8.5, 14.5, B.s) * (B.vis ? 1 : .6); ze = lerp(.62, .85, B.s); vm = lerp(5, 10, B.s);
    } else {
      B.set = Math.min(1, B.set + dt * .3); const V = B.via; let bx = null, bz; if (V) { let q = V[B.i], D = Math.hypot(q[0] - p.x, q[2] - p.z); if (D < 3 && V[B.i + 1]) { q = V[B.i + 1]; D = Math.hypot(q[0] - p.x, q[2] - p.z); } if (D > .6) { bx = q[0]; bz = q[2]; tp = clamp(Math.atan2(q[1] + (B.casa ? 1.45 : 1.2) - ey, Math.max(D, 3)) * .8, -.6, .6); } }
      if (B.all && t > (B.giraT || 0) && t < B.allT && !M.sprint && B.st !== 'fuga') { bx = B.all[0]; bz = B.all[1]; tp = 0; om = 8; vm = 7; }
      if (B.racc) { const i = this.G.items.get(B.racc.id); if (i) { bx = i.x; bz = i.z; tp = clamp(Math.atan2(i.y - ey, Math.hypot(i.x - p.x, i.z - p.z) + .25), -1.05, .2); om = 7; } }
      if (bx !== null) ty = Math.atan2(-(bx - p.x), -(bz - p.z)); else if (T && B.know && B.st !== 'cerca') ty = Math.atan2(-(B.know[0] - p.x), -(B.know[2] - p.z)); else ty = B.base ??= p.yaw; if (bx !== null) B.base = null;
      // occhiate: ai lati quando cammina, tutto intorno da fermo
      if ((B.oT -= dt) < 0) { const ansia = t - B.loud < 8 || t - B.hurt < 12 ? .55 : 1; if (B.oc) { B.oc = 0; B.op = 0; B.oT = rnd(1.1, 4.2) * ansia; if (bx === null && dado(.5)) B.base = wrap((B.base ?? p.yaw) + gau() * .5); } else { B.lato = dado(.3) ? B.lato : -B.lato; B.oc = B.lato * (bx === null ? rnd(.6, 2.5) : rnd(.35, B.casa ? 1.5 : 1.25)); B.op = rnd(-.10, .16); B.oT = rnd(.35, 1.2) + (bx === null ? .3 : 0); } }
      const li = M.sprint ? .55 : B.racc ? 0 : 3; ty += clamp(B.oc, -li, li); tp += B.racc ? 0 : B.op; B.n1 *= Math.exp(-3 * dt); B.n2 *= Math.exp(-3 * dt); if (p.sprint) { om = 7; tp *= .5; }
    }
    const h = Math.min(dt, .034), ex = wrap(ty - p.yaw), ep = clamp(tp, -1.3, 1.2) - p.pitch; B.wy = clamp(B.wy + (om * om * ex - 2 * ze * om * B.wy) * h, -vm, vm); B.wp = clamp(B.wp + (om * om * ep - 2 * ze * om * B.wp) * h, -vm * .7, vm * .7); p.yaw = wrap(p.yaw + B.wy * dt); p.pitch = clamp(p.pitch + B.wp * dt, -1.35, 1.35);
  }

  // --- il dito
  grilletto(p, t, dt, W) {
    const B = p.b, T = B.tgt; if (p.sprint) B.scat = .16 + .14 * (1 - B.s); else B.scat -= dt; if (!T || !W || !B.mira || p.rel > 0 || B.heal > 0) { B.raff = 0; return; } const wp = WEAPONS[W.k], D = B.D || 10; if (B.R && B.R.lato && !B.R.pronto) return;
    if (W.n <= 0) { if (B.cool <= 0) this.scarico(p, W, wp, D); return; }
    const insiste = !B.vis && t - B.seen < (B.ins || 0) && wp.auto; if ((!B.vis && !insiste) || B.react > 0 || B.scat > 0 || B.cool > 0) { if (!B.vis && !insiste) B.raff = 0; return; }
    if (wp.nade && D < 9) { this.altra(p); return; } if (D > wp.r1 * 1.5 && B.s > .3 && !wp.scope) return;                 // troppo lontano per quest'arma: chi e' bravo non spreca
    if (B.ak < (wp.scope ? .95 : .75) && p.ads && D > 14 && B.s > .25) return; if (wp.scope && wp.rpm < 60 && B.set > lerp(.45, .2, B.s)) return;
    const er = Math.hypot(wrap(B.ty - p.yaw), B.tq - p.pitch), tol = Math.atan(.34 / D) * lerp(1.9, 1.15, B.s) + .008 + (D < 10 ? .05 * B.ne : 0); if (er > (B.raff > 0 ? tol * 3 + .02 : tol)) return;
    if (B.raff <= 0) { const n = wp.burst ? wp.burst : !wp.auto ? 1 : D < 11 ? rnd(8, 20) : D < 30 ? rnd(4, 10) : D < 60 ? rnd(3, 7) : rnd(2, 5); B.raff = wp.burst ? n : Math.round(n * (wp.auto ? 1 + B.ne * .8 : 1) * (wp.steady ? 1.8 : 1)); }
    this.shoot(p, T, D, W, wp, B); B.raff--; const lon = clamp(D / 30, .55, 1.8); B.cool = 60 / wp.rpm * (wp.auto ? 1 : 1.15 + Math.random() * .8 + (1 - B.s) * .7); if (B.raff <= 0 && wp.auto) B.cool = Math.max(B.cool, rnd(.16, .6) * lon * lerp(1.35, .85, B.s) + (wp.burst ? wp.gap : 0)); B.raffT = t;
  }
  scarico(p, W, wp, D) { // caricatore vuoto: chi ha sangue freddo passa alla seconda arma, gli altri ricaricano in faccia al nemico
    const B = p.b, o = p.w[1 - p.cur]; if (D < 14 && o && o.n > 0 && dado(.2 + .5 * B.s)) { p.cur = 1 - p.cur; B.cool = .45 + .2 * (1 - B.s); B.ak = 0; } else { this.reload(p, W, wp); if (dado(.5)) B.think = Math.min(B.think, .1); } }
  reload(p, W, wp) { if (p.ammo[wp.ammo] <= 0) { const o = 1 - p.cur; if (p.w[o] && (p.w[o].n > 0 || p.ammo[WEAPONS[p.w[o].k].ammo] > 0)) p.cur = o; else p.ammo[wp.ammo] += Math.min(12, AMMO[wp.ammo].box); return; } p.rel = wp.shell ? wp.reload * 3.5 : reloadT(W) * lerp(1.3, 1.02, p.b.s); }
  altra(p) { const o = 1 - p.cur, w = p.w[o]; if (w && (w.n > 0 || p.ammo[WEAPONS[w.k].ammo] > 0)) { p.cur = o; p.b.cool = .5; p.b.ak = 0; } else { p.b.str ||= 1; p.b.cool = .3; } }
  // colpo vero: parte dagli occhi lungo lo sguardo, con la dispersione dell'arma, e prende chi trova
  shoot(p, T, D, W, wp, B) {
    W.n--; const G = this.G; p.fire = .15; if (wp.nade) { this.lancia(p, T, D, W, wp, B); if (W.n <= 0) this.reload(p, W, wp); return; }
    const sp = Math.hypot(p.vx, p.vz), dv = (lerp(wp.hip, wp.ads, ss(.2, 1, B.ak)) + (sp * .16 * (1 - B.ak * .75) + (p.air ? 2.2 : 0)) * (wp.pellets ? .3 : 1)) * (p.cr ? wp.cr || .75 : 1) * RAD, n = wp.pellets || 1, ends = [], hits = new Map(); corpo(p, p.cr ? OCCHIC : OCCHI, a);
    for (let i = 0; i < n; i++) {
      const r = Math.sqrt(Math.random()) * dv * .5, q = Math.random() * TAU, y = p.yaw + Math.cos(q) * r, f = p.pitch + Math.sin(q) * r, c = Math.cos(f); d.set(-Math.sin(y) * c, Math.sin(f), -Math.cos(y) * c); let L = this.w.ray(a.x, a.y, a.z, d.x, d.y, d.z, 260, G.H), hp = null, part = null;
      for (const o of G.pl) { if (o.sq === p.sq || !o.alive || o.mode === 'plane') continue; const h = hitPlayer(a, d, o, L); if (h) { L = h.d; hp = o; part = h.part; } } b.copy(a).addScaledVector(d, L);
      if (hp) { const g = hits.get(hp) || { dmg: 0, head: false }; g.dmg += damageAt(W.k, W.r, L, part === 'head') * (part === 'leg' ? .8 : 1); g.head ||= part === 'head'; hits.set(hp, g); } if (i < 3 || hp) ends.push([b.x, b.y, b.z, hp ? 1 : 0]);
    }
    G.shotFx(p, W.k, a, ends, true); this.hear(p.x, p.z, wp.quiet || 75, p); for (const [o, g] of hits) G.damage(p, o, g.dmg * .86, g.head ? 'head' : 'body', W.k); if (!hits.has(T) && T.bot) this.sfiora(p, a, ends[0]);
    // il rinculo sposta davvero la mira: la molla della testa la riporta giu', chi e' bravo prima
    const kk = lerp(1, .72, B.ak) * (p.cr ? wp.cr || .8 : 1) * RAD * lerp(1.25, .85, B.s); p.pitch = Math.min(1.3, p.pitch + wp.kick[0] * kk); p.yaw += gau() * wp.kick[1] * kk; B.set = Math.min(1, B.set + (wp.auto ? .012 : .05));
  }
  // granata: alza la mira quanto serve per cadere vicino al bersaglio, con l'errore del bot
  lancia(p, T, D, W, wp, B) {
    const N = wp.nade, e = D * lerp(.075, .03, B.s) * (1 + B.set), v2 = N.v * N.v; a.set(p.x, p.y + (p.cr ? OCCHIC : OCCHI), p.z); b.set(B.pp[0] + B.pv[0] * D / N.v * .7 + gau() * e, B.pp[1] + .3, B.pp[2] + B.pv[1] * D / N.v * .7 + gau() * e).sub(a);
    const d2 = Math.max(1, Math.hypot(b.x, b.z)), k = v2 * v2 - N.g * (N.g * d2 * d2 + 2 * b.y * v2), th = k > 0 ? Math.atan((v2 - Math.sqrt(k)) / (N.g * d2)) : .7, c = Math.cos(th) * N.v; d.set(b.x / d2 * c, Math.sin(th) * N.v, b.z / d2 * c);
    this.G.launch(p, W, a, d); this.hear(p.x, p.z, 60, p);
  }

  // --- cosa fare quando non c'e' nessuno: piastre, zona, bottino, curiosita', case da visitare
  pensa(p, t) {
    const B = p.b, G = this.G, w = this.w, best = p.w[1] ? 1 : 0; if (B.st === 'fuga' || B.st === 'soccorri') return; if (p.cur !== best && p.w[best] && (p.w[best].n > 0 || p.ammo[WEAPONS[p.w[best].k].ammo] > 0)) p.cur = best; if (B.racc) return;
    if (B.heal <= 0 && !(p.rel > 0) && p.plates > 0 && p.ar <= PLATE * (PLATES - 1) && t - B.hurt > 2 + 3 * (1 - B.s)) { B.heal = 1.5; if (dado(.5)) B.ferma = t + 1.5; if (dado(.4)) B.giu = t + 1.4; return; }
    const z = G.z, nx = z.n, fuori = Math.hypot(p.x - nx.x, p.z - nx.z) - nx.r + 3, dOut = Math.hypot(p.x - z.x, p.z - z.z) - z.r;
    if (fuori > 0 && (dOut > -5 || z.moving || z.left < fuori / 4.5 + 10 + B.rit) && !(B.meta && B.meta[0] === 'z' && B.via && Math.hypot(B.meta[1] - nx.x, B.meta[2] - nx.z) < nx.r)) { let k = null, kd = 1e9; for (let i = 0; i < 6; i++) { const q = Math.random() * TAU, m = Math.sqrt(Math.random()) * nx.r * .85, x = nx.x + Math.cos(q) * m, y = nx.z + Math.sin(q) * m, D = Math.hypot(x - p.x, y - p.z) * rnd(.7, 1.3); if (D < kd && w.height(x, y) > .8) { kd = D; k = [x, y]; } } if (k && this.vai(p, k[0], w.height(...k), k[1], false)) { B.meta = ['z', ...k]; return; } }
    // chi e' in squadra non si allontana da chi guida: lo raggiunge, e vicino a lui raccoglie e si guarda attorno
    const c = this.capo(p), giro = p.sq === 0 ? 13 : 20; if (c) { const D = Math.hypot(c.x - p.x, c.z - p.z); if (D > giro && c.mode !== 'plane' && !(B.via && B.meta && B.meta[0] === 'c' && Math.hypot(B.meta[1] - c.x, B.meta[2] - c.z) < 9)) { if (this.budget <= 0) { B.think = rnd(.02, .1); return; } const u = Math.random() * TAU, m = rnd(2.5, 7), x = c.x + Math.cos(u) * m, z = c.z + Math.sin(u) * m; if (this.vai(p, x, c.y, z, false)) { B.meta = ['c', c.x, c.z]; B.ferma = 0; return; } } if (B.via && B.meta && B.meta[0] === 'c' && D < giro * .45) { B.via = null; B.meta = null; } }
    if (B.via && B.meta && B.meta[0] !== 'w') { if (B.meta[0] === 'l' && !G.items.has(B.meta[1])) B.via = null; else return; }
    if (t - B.hurt > 3 && this.budget > 0) { let bi = null, bv = 0; for (const i of G.items.values()) { const D = Math.hypot(i.x - p.x, i.z - p.z) + Math.abs(i.y - p.y) * 3; if (D > 42 || c && Math.hypot(i.x - c.x, i.z - c.z) > giro + 12 || Math.hypot(i.x - nx.x, i.z - nx.z) > nx.r + 25 || B.skip.has(i.id)) continue; const v = G.worth(p, i) / (D + 6); if (v > bv) { bv = v; bi = i; } } if (bi && bv > .05 && this.vai(p, bi.x, bi.y, bi.z)) { B.meta = ['l', bi.id]; B.skip.add(bi.id); return; } }
    if (B.via || B.ferma > t || this.budget <= 0) return;
    if (t - B.loud < 5 && dado(.15 + .55 * B.cu * B.ag + (B.vicino ? .3 : 0)) && this.vai(p, B.lx0, w.height(B.lx0, B.lz0), B.lz0)) { B.meta = ['w']; return; }
    for (let i = 0; i < 5 && this.budget > 0; i++) { const L = w.loot, q = dado(.65) ? L[(Math.random() * L.length) | 0] : null, an = Math.random() * TAU, m = rnd(12, 55), x = q ? q[0] : p.x + Math.cos(an) * m, y = q ? q[2] : p.z + Math.sin(an) * m, D = Math.hypot(x - p.x, y - p.z); if (q && (D > 75 || D < 6) || c && Math.hypot(x - c.x, y - c.z) > giro) continue; if ((Math.hypot(x - nx.x, y - nx.z) > nx.r * .95 && dado(.9)) || Math.abs(x) > 200 || Math.abs(y) > 200 || w.height(x, y) < .8) continue; if (this.vai(p, x, q ? q[1] : w.height(x, y), y, false)) { B.meta = ['w']; return; } }
  }
}
