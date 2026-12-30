// Finestre: le riconosce nella geometria della mappa (davanzale, stipiti, architrave) e ci fa passare il corpo, da dentro a fuori e viceversa.
import * as THREE from 'three';
import { clamp } from './soldier.js';
import { vuoto } from './physics.js';

const H = { p: new THREE.Vector3(), n: new THREE.Vector3() }, PASSO = .1, TONDO = .30;      // raggio del corpo raccolto
const RACCOLTO = 1.12, MINIMO = .80;                                                       // altezza del corpo raccolto; nelle finestre basse ci si rannicchia di piu'

// salita sul davanzale: posto e altezza del corpo a k (0..1), da `da` a `su`
const salita = (da, su, h, q, k, o) => { const a = Math.pow(k * k * (3 - 2 * k), 1.4), b = 1 - (1 - k) * (1 - k); o[0] = da[0] + (su[0] - da[0]) * a; o[1] = da[1] + (su[1] - da[1]) * b; o[2] = da[2] + (su[2] - da[2]) * a; o[3] = h + (q - h) * Math.min(1, k * 1.25); return o; };
const orlo = (f) => [f.x - f.nx * (f.s + .10), f.y + .05, f.z - f.nz * (f.s + .10)], O = [0, 0, 0, 0];

// La finestra davanti a chi sta in (x, y, z) e guarda verso (dx, dz), oppure null.
// Ritorna { x, z, y: punto sul davanzale a meta' muro, nx, nz: verso l'altra parte, a: distanza dal corpo, s: mezzo spessore, h: altezza del corpo che ci passa, giu: quanto si scende }
export function finestra(w, x, y, z, dx, dz, max = 1.15) {
  // il davanzale: l'altezza dove la parete davanti finisce e si vede oltre
  let hx = 0, hz = 0, nx = 0, nz = 0, d0 = 0, h0 = 0, c = false;
  for (let h = .35; h < 1.5; h += PASSO) {
    const d = w.ray(x, y + h, z, dx, 0, dz, max + .9, H), muro = d < max && !H.terrain && Math.abs(H.n.y) < .3;
    if (muro) { const l = Math.hypot(H.n.x, H.n.z); nx = -H.n.x / l; nz = -H.n.z / l; if (nx * dx + nz * dz < 0) { nx = -nx; nz = -nz; } hx = x + dx * d; hz = z + dz * d; d0 = d; h0 = h; c = true; } else if (c && d > d0 + .75) break; else c = false;
  }
  if (!c || h0 < .5 || h0 > 1.35 || nx * dx + nz * dz < .62) return null;
  // spessore del muro, visto dall'altra parte
  const L = 1.1, b = w.ray(hx + nx * L, y + h0, hz + nz * L, -nx, 0, -nz, L + .1, null), sp = L - b; if (!(sp > .04 && sp < .62)) return null;
  let cx = hx + nx * sp / 2, cz = hz + nz * sp / 2; const top = w.ray(cx, y + h0 + PASSO + .12, cz, 0, -1, 0, .5, null); if (top > .4) return null; let sy = y + h0 + PASSO + .12 - top;
  // stipiti ai due lati, architrave sopra: senza, e' un muretto o un tavolo
  const tx = -nz, tz = nx, R = w.ray(cx, sy + .55, cz, tx, 0, tz, 3.6, null), S = w.ray(cx, sy + .55, cz, -tx, 0, -tz, 3.6, null); if (R > 3.5 || S > 3.5 || R + S < .72) return null;
  const alto = w.ray(cx, sy + .1, cz, 0, 1, 0, 2.3, null) + .1; if (alto > 2.3 || alto < MINIMO + .06) return null; const h = Math.min(RACCOLTO, alto - .08);
  const qui = w.ray(hx - nx * .45, sy + .1, hz - nz * .45, 0, 1, 0, alto + .3, null) + .1; if (qui < alto + .08) return null;
  // si passa verso il centro, lontano dagli stipiti; se li' c'e' un montante o qualcosa davanti, un po' piu' in la'
  const m = (R - S) / 2, g = Math.max(0, (R + S) / 2 - .48), io = (x - cx) * tx + (z - cz) * tz, meta = g < .6 ? m : clamp(io, m - g, m + g), s = sp / 2, da = [x, y, z]; sy = Math.max(sy, y + h0);
  for (const e of [0, .18, -.18, .45, -.45]) {
    const q = clamp(meta + e, m - g, m + g); if (e && Math.abs(q - meta) < .1) continue;
    const f = passa(w, { x: cx + tx * q, z: cz + tz * q, y: sy, nx, nz, s, h, giu: 0 }, da); if (f) return f;
  }
  return null;
}
// libero dal corpo di chi salta fino a terra, dall'altra parte?
function passa(w, f, da) {
  const { x, z, y, nx, nz, s, h } = f, oltre = s + TONDO + .12, X = x + nx * oltre, Z = z + nz * oltre;
  for (const k of [-s - .1, 0, s + .1, oltre]) if (!vuoto(w, x + nx * k, y + .05, z + nz * k, h, TONDO - .02)) return null;
  // di la' ci si deve poter stare, anche sopra una cassa o una siepe
  const giu = w.ray(X, y + .4, Z, 0, -1, 0, 60, null) - .4; if (giu > 59) return null; let posto = false; for (let e = 0; e < 1.3 && !posto; e += .2) posto = vuoto(w, X, y - Math.max(0, giu) + .08 + e, Z, RACCOLTO, TONDO - .06); if (!posto) return null;
  // arrivandoci di sbieco non si attraversano i mobili accanto
  const su = orlo(f); for (let k = .1; k < .95; k += .06) { salita(da, su, 1.78, h, k, O); if (!vuoto(w, O[0], O[1] + .03, O[2], O[3] - .03, .22)) return null; }
  f.giu = giu; f.a = (x - da[0]) * nx + (z - da[2]) * nz; return f;
}

// come sopra, ma perdona chi non guarda dritto dentro il telaio
export function davanti(w, p, yaw, max = 1.35) { for (const e of [0, .3, -.3, .6, -.6]) { const f = finestra(w, p.x, p.y, p.z, -Math.sin(yaw + e), -Math.cos(yaw + e), max); if (f && -Math.sin(yaw) * f.nx - Math.cos(yaw) * f.nz > .55) return f; } return null; }

// il passaggio: mani sul davanzale, gambe raccolte, giu' dall'altra parte. passo() ritorna true finche' dura
export class Scavalca {
  constructor(B, f, corsa) {
    const p = B.p, o = f.s + TONDO + .10; this.f = f; this.t = 0; this.da = [p.x, p.y, p.z]; this.h0 = B.h; this.v = corsa ? 4.6 : 3.2;
    this.su = orlo(f); this.giu = [f.x + f.nx * o, f.y + .04, f.z + f.nz * o];
    this.T1 = clamp(.20 + (f.y - p.y) * .16 + Math.max(0, f.a - .6) * .12, .22, .48) * (corsa ? .82 : 1); this.T2 = (f.s * 2 + TONDO + .2) / (this.v * .8);
  }
  passo(B, dt) {
    const t = this.t += dt, p = B.p, k = Math.min(1, t / this.T1), da = this.da, su = this.su, giu = this.giu;
    if (k < 1) { salita(da, su, this.h0, this.f.h, k, O); p.set(O[0], O[1], O[2]); B.h = O[3]; }
    else { const e = Math.min(1, (t - this.T1) / this.T2); p.set(su[0] + (giu[0] - su[0]) * e, su[1] + (giu[1] - su[1]) * e, su[2] + (giu[2] - su[2]) * e); B.h = this.f.h; if (e >= 1) { B.v.set(this.f.nx * this.v, .5, this.f.nz * this.v); return false; } }
    B.v.set(this.f.nx * this.v * .6, 0, this.f.nz * this.v * .6); return true;
  }
}
