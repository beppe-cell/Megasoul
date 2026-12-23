// Riparo: riconosce nella geometria della mappa spigoli di palazzi, stipiti, davanzali e muretti; tiene il corpo dietro e lo fa sporgere.
import * as THREE from 'three';
import { clamp, damp } from './soldier.js';
import { SPORTO } from './physics.js';

const H = { p: new THREE.Vector3(), n: new THREE.Vector3() };
const DIST = .42;                 // dal muro al centro del corpo
const DENTRO = .44, FUORI = .02;  // dallo spigolo al centro del corpo: nascosto, sporto
const PORTATA = 1.8, ALTO = 1.5, BASSO = .95;
const VENTAGLIO = [0, .35, -.35, .75, -.75, 1.2, -1.2, 1.7, -1.7, 2.4, -2.4, 3.14];

// La parete davanti al punto h (normale n verso chi si ripara): quanto e' alta e dove finisce ai due lati.
// s e' la coordinata lungo la parete, positiva a destra per chi la guarda.
export function misura(w, hx, y, hz, nx, nz) {
  const tx = nz, tz = -nx, px = hx + nx * DIST, pz = hz + nz * DIST, muro = (s, h) => w.blocked(px + tx * s, y + h, pz + tz * s, -nx, 0, -nz, DIST + .34);
  if (!muro(0, .5) || !muro(0, 1.08)) return null;
  const alto = muro(0, ALTO), h = alto ? ALTO : BASSO;
  const bordo = (g) => {
    for (let s = .15; s <= PORTATA + .01; s += .15) {
      if (muro(g * s, h)) continue; let a = s - .15, b = s; for (let i = 0; i < 4; i++) { const m = (a + b) / 2; if (muro(g * m, h)) a = m; else b = m; }
      // oltre lo spigolo si deve poter stare e vedere: niente nicchie, niente pareti ad angolo, niente vuoto
      const e = b + .30, ex = px + tx * g * e, ez = pz + tz * g * e; if (w.blocked(px, y + h, pz, tx * g, 0, tz * g, e + .10) || w.blocked(px, y + .6, pz, tx * g, 0, tz * g, b + .36) || w.blocked(px, y + .3, pz, tx * g, 0, tz * g, b + .36) || w.blocked(ex, y + h, ez, -nx, 0, -nz, 1.7)) return Infinity;
      const gx = px + tx * g * b, gz = pz + tz * g * b; if (w.ray(gx, y + .8, gz, 0, -1, 0, 1.6, null) > 1.55) return Infinity; return b;
    }
    return Infinity;
  };
  return { x: hx, z: hz, y, nx, nz, tx, tz, alto, R: bordo(1), L: bordo(-1) };
}
const utile = (c) => c && (!c.alto || c.R < 9 || c.L < 9) && c.R + c.L > (c.alto ? .52 : .75);      // un palo non ripara nessuno
// dove stare per non essere visti: indietro dallo spigolo, o in mezzo se il riparo e' stretto
export const dentro = (c, s) => { const a = c.L < 9 ? -c.L + DENTRO : -1e9, b = c.R < 9 ? c.R - DENTRO : 1e9; return a > b ? (a + b) / 2 : clamp(s, a, b); };
export const punto = (c, s, o = [0, 0]) => { o[0] = c.x + c.tx * s + c.nx * DIST; o[1] = c.z + c.tz * s + c.nz * DIST; return o; };

// ci si arriva dritti, senza mobili in mezzo?
const via = (w, x, y, z, a, b) => { const dx = a - x, dz = b - z, L = Math.hypot(dx, dz); if (L < .06) return true; const nx = dx / L, nz = dz / L; for (const s of [-.24, .24]) for (const h of [.3, .75, 1.15]) if (w.blocked(x - nz * s, y + h, z + nx * s, nx, 0, nz, L + (L > .3 ? .2 : 0))) return false; return w.ray(a, y + .8, b, 0, -1, 0, 1.5, null) < 1.45; };
// il riparo piu' comodo attorno a chi guarda verso yaw; ok(riparo, posto) puo' scartarne qualcuno
export function trova(w, x, y, z, yaw, max = 1.45, ok = null) {
  const l = []; for (const a of VENTAGLIO) { const q = yaw + a, dx = -Math.sin(q), dz = -Math.cos(q), d = w.ray(x, y + .6, z, dx, 0, dz, max, H); if (d >= max || H.terrain || Math.abs(H.n.y) > .4) continue; const m = Math.hypot(H.n.x, H.n.z); // conta la distanza, ma prima viene la parete che sta fra chi si ripara e dove guarda
    l.push([d + 1.0 * (1 - (Math.sin(yaw) * H.n.x + Math.cos(yaw) * H.n.z) / m), x + dx * d, z + dz * d, H.n.x / m, H.n.z / m]); }
  l.sort((p, q) => p[0] - q[0]); let n = 0; const fatti = [];
  for (const [, hx, hz, nx, nz] of l) { if (fatti.some((f) => f[0] * nx + f[1] * nz > .95 && Math.abs((hx - f[2]) * nx + (hz - f[3]) * nz) < .1)) continue; if (n++ > 3) break; fatti.push([nx, nz, hx, hz]);
    // la parete piu' vicina al corpo, non al raggio: il punto si sposta davanti a chi si ripara
    const tx = nz, tz = -nx, s = (x - hx) * tx + (z - hz) * tz, c = misura(w, hx + tx * s, y, hz + tz * s, nx, nz) || misura(w, hx, y, hz, nx, nz); if (!utile(c)) continue;
    // alto: accanto allo spigolo verso cui si guarda; basso: dove si e' gia'
    const s0 = (x - c.x) * c.tx + (z - c.z) * c.tz, g = -Math.sin(yaw) * c.tx - Math.cos(yaw) * c.tz, O = c.alto ? [[c.R, Math.abs(c.R - s0) - g * .5], [-c.L, Math.abs(c.L + s0) + g * .5]].filter((e) => Math.abs(e[0]) < 9).sort((p, q) => p[1] - q[1]).map((e) => e[0]) : [s0];
    for (const e of O) { c.s = dentro(c, e); const o = punto(c, c.s); if ((!ok || ok(c, o)) && via(w, x, y, z, o[0], o[1])) return c; } }
  return null;
}

// chi e' al riparo. passo() dice al corpo dove andare e quanto piegarsi
export class Riparo {
  constructor(w, c) { this.w = w; this.c = c; this.s = c.s; this.lato = 0; this.via = 0; this.oltre = 0; this.tieni = 0; this.ms = 0; this.fermo = 0; this.att = 0; this.pronto = true; this.le = 0; this.o = [0, 0]; }
  // da che parte conviene sporgersi per guardare la': 1 destra, -1 sinistra, 2 da sopra, 0 restare
  scegli(yaw, pitch) {
    const c = this.c, w = this.w, k = Math.cos(pitch), dx = -Math.sin(yaw) * k, dy = Math.sin(pitch), dz = -Math.cos(yaw) * k; if (-(dx * c.nx + dz * c.nz) < .12) return 0; const o = [0, 0], h = c.y + (c.alto ? 1.6 : 1.04); let best = 0, bv = 1.6;
    const prova = (l, s, y, pr) => { punto(c, s, o); const v = Math.min(30, w.ray(o[0], y, o[1], dx, dy, dz, 30, null)) + pr - Math.abs(s - this.s) * 1.5; if (v > bv) { bv = v; best = l; } };
    if (c.R < 9 && Math.abs(c.R - this.s) < 1.7) prova(1, c.R + FUORI + SPORTO, h, 4); if (c.L < 9 && Math.abs(c.L + this.s) < 1.7) prova(-1, -c.L - FUORI - SPORTO, h, 4); if (!c.alto) prova(2, this.s, c.y + 1.64, 0); return best;
  }
  // i: { x, z voglia nel mondo, fuori: vuole mirare o sparare, corre, salta, giu: accovacciato }. Ritorna false quando si lascia il riparo
  passo(B, yaw, pitch, i, dt, r) {
    const c = this.c, it = i.x * c.tx + i.z * c.tz, inn = i.x * c.nx + i.z * c.nz, p = B.p, l = Math.hypot(i.x, i.z); if (i.salta || (i.corre && inn > -.35)) return false;
    this.via = inn > .5 && inn > Math.abs(it) ? this.via + dt : 0; if (this.via > .16) return false;
    if (i.fuori) { if (!this.lato || ((this.cieco || 0) > .35)) { const q = this.scegli(yaw, pitch); if (q) this.lato = q; this.cieco = 0; } this.tieni = .22; } else if ((this.tieni -= dt) < 0) this.lato = 0;
    const L = this.lato, s0 = (p.x - c.x) * c.tx + (p.z - c.z) * c.tz; c.y = p.y;
    // allineamento fra la parete e lo sguardo: se si guarda di sbieco ci si piega meno e si fa mezzo passo in piu'
    const al = c.tx * Math.cos(yaw) - c.tz * Math.sin(yaw); let s;
    if (L === 1 || L === -1) { s = L * ((L > 0 ? c.R : c.L) + FUORI + SPORTO * (1 - Math.abs(al))); this.s = dentro(c, L > 0 ? c.R : -c.L); }
    else {
      if (l > .2 && L !== 2) { const v = this.s + it * 2.6 * dt, q = dentro(c, v); this.oltre = Math.abs(v - q) > .001 && Math.abs(it) > .7 ? this.oltre + dt : 0; this.s = q; if (this.oltre > .4) return false; } else this.oltre = 0;
      if (c.R + c.L < DENTRO * 2 && L !== 2) { const f = -Math.sin(yaw) * c.tx - Math.cos(yaw) * c.tz, k = Math.max(.3, Math.sin(yaw) * c.nx + Math.cos(yaw) * c.nz); this.s = clamp((c.R - c.L) / 2 - f / k * .5, -c.L + .16, c.R - .16); }      // tronchi e pilastri: ci si mette dalla parte opposta a dove si guarda
      if ((this.ms += Math.abs(s0 - (this.s0 ?? s0))) > .22 && l > .2) { this.ms = 0; const d = this.w.ray(p.x, p.y + .6, p.z, -c.nx, 0, -c.nz, 1.1, H), m = d < 1.1 && !H.terrain && Math.abs(H.n.y) < .4 ? Math.hypot(H.n.x, H.n.z) : 0, n = m && H.n.x / m * c.nx + H.n.z / m * c.nz > .6 ? misura(this.w, p.x - c.nx * d, p.y, p.z - c.nz * d, H.n.x / m, H.n.z / m) : null; if (n) { const k = this.s - s0; Object.assign(c, n); this.s = dentro(c, k); } }
      this.s0 = (p.x - c.x) * c.tx + (p.z - c.z) * c.tz; s = this.s;
    }
    punto(c, s, this.o); const dx = this.o[0] - p.x, dz = this.o[1] - p.z, D = Math.hypot(dx, dz), v = Math.min(L ? 3.6 : 3.0, D * 6.5); r.x = D > .012 ? dx / D : 0; r.z = D > .012 ? dz / D : 0; r.v = D > .012 ? v : 0;
    if (D > .5) { if ((this.fermo += dt) > 1.1) return false; } else this.fermo = 0;                   // qualcosa in mezzo: si lascia perdere
    r.cr = c.alto ? i.giu : L !== 2; const e = (L === 1 || L === -1) && D < .30 ? L * al : 0; this.le = damp(this.le, e, e ? 15 : 18, dt); r.le = this.le;
    this.att = L ? this.att + dt : 0; this.pronto = L === 0 || this.att > .6 || (L === 2 ? B.h > 1.70 : D < .14 && Math.abs(this.le - e) < .16);
    if (L && this.pronto) { const k = Math.cos(pitch), o = this.o, a = L === 2 ? 0 : SPORTO * L; this.cieco = this.w.ray(p.x + c.tx * a, p.y + (B.cr ? 1.04 : 1.6), p.z + c.tz * a, -Math.sin(yaw) * k, Math.sin(pitch), -Math.cos(yaw) * k, 1, null) < .95 ? (this.cieco || 0) + dt : 0; }
    return true;
  }
}
