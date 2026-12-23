// Pose e snodi: lettura delle clip, catene a due ossa con cerniera vera, ossa di aiuto. Usato da soldato e prima persona.
import * as THREE from 'three';
import { M } from './models.js';

export const v3 = () => new THREE.Vector3(), qt = () => new THREE.Quaternion();
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
// Molla per rinculo e contraccolpi: sale in due fotogrammi, torna in quattro volte tanto. `spinta` da' la velocita' che porta al picco voluto.
const SM = .85, PK = 2.445;
export const spinta = (picco, w) => picco * w * PK;
export function molla(k, assi, w, dt) { const n = Math.max(1, Math.ceil(dt / .004)), h = Math.min(dt, .05) / n; for (const x of assi) { const v = 'v' + x; for (let i = 0; i < n; i++) { k[v] += (-w * w * k[x] - 2 * SM * w * k[v]) * h; k[x] += k[v] * h; } } }
const eu = new THREE.Euler();
export const ypr = (q, y, p, r = 0) => q.setFromEuler(eu.set(p, y, r, 'YXZ'));
const _a = v3(), _b = v3(), _c = v3(), _q = qt(), _m = new THREE.Matrix4();

// rotazione minima che porta base*d0 su d1, applicata a base
export function aimFrom(base, d0, d1, out) { _a.copy(d0).applyQuaternion(base).normalize(); _q.setFromUnitVectors(_a, _b.copy(d1).normalize()); return out.copy(_q).multiply(base); }
// rotazione che ha d come primo asse e n come secondo (n viene raddrizzato)
export function frame(d, n, out) { _a.copy(d).normalize(); _b.copy(n).addScaledVector(_a, -_a.dot(n)); if (_b.lengthSq() < 1e-9) _b.set(_a.y, _a.z, _a.x).addScaledVector(_a, -_a.dot(_b)); _b.normalize(); _c.crossVectors(_a, _b); return out.setFromRotationMatrix(_m.makeBasis(_a, _b, _c)); }
// limita quanto q si allontana da ref
export function limit(q, ref, max) { const a = q.angleTo(ref); if (a > max) q.copy(_q.copy(ref).slerp(q, max / a)); return q; }

// Riposo degli arti: direzioni, lunghezze e asse della cerniera (gomito che chiude in avanti, ginocchio che chiude indietro).
export const D0 = {}, L0 = {}, LEN = {}, OFF = {}, F0 = {};
export const HELP = (n) => /^(shl|armT|armM)[RL]$/.test(n) ? 'clav' + n.at(-1) : /^(elb|foreM|foreT)[RL]$/.test(n) ? 'arm' + n.at(-1) : /^gro[RL]$/.test(n) ? 'hips' : /^kne[RL]$/.test(n) ? 'thigh' + n.at(-1) : null;
export function initRig() {
  const p = M.soldier.pos, par = M.soldier.par; const dir = (a, b) => p[b].clone().sub(p[a]);
  for (const n of M.soldier.names) { const q = HELP(n) || par[n]; if (HELP(n)) par[n] = q; OFF[n] = q ? p[n].clone().sub(p[q]) : p[n].clone(); }
  LEN.arm = dir('armR', 'foreR').length(); LEN.fore = dir('foreR', 'handR').length(); LEN.thigh = dir('thighR', 'shinR').length(); LEN.shin = dir('shinR', 'footR').length();
  for (const s of ['R', 'L']) {
    D0[s] = { arm: dir('arm' + s, 'fore' + s).normalize(), fore: dir('fore' + s, 'hand' + s).normalize() };
    L0[s] = { thigh: dir('thigh' + s, 'shin' + s).normalize(), shin: dir('shin' + s, 'foot' + s).normalize() };
    const f = (d, z) => ({ n: v3().crossVectors(d, _b.set(0, 0, z)).normalize(), q: null });
    F0[s] = { arm: f(D0[s].arm, -1), fore: f(D0[s].fore, -1), thigh: f(L0[s].thigh, 1), shin: f(L0[s].shin, 1) };
    for (const [k, d] of [['arm', D0[s].arm], ['fore', D0[s].fore], ['thigh', L0[s].thigh], ['shin', L0[s].shin]]) F0[s][k].q = frame(d, F0[s][k].n.clone(), qt()).invert();
  }
  initFront();
}

// Profilo frontale del busto (giubbotto, tasche, cintura) a riposo: per ogni x,y quanto sporge in avanti. Arma, mani e avambracci restano fuori da qui.
const FW = 61, FH = 80, FS = .01, FX = -.30, FY = .78, FR = new Float32Array(FW * FH); const CR = v3();
function initFront() {
  const g = M.soldier.looks[0][0], p = g.attributes.position, I = g.attributes.skinIndex, W = g.attributes.skinWeight, ix = g.index.array, ok = new Set(['chest', 'spine', 'hips', 'clavR', 'clavL', 'shlR', 'shlL', 'neck'].map((n) => M.soldier.names.indexOf(n))); CR.copy(M.soldier.pos.chest); FR.fill(9);
  const on = (i) => { let s = 0; for (const c of ['getX', 'getY', 'getZ', 'getW']) if (ok.has(I[c](i))) s += W[c](i); return s > .5; };
  for (let t = 0; t < ix.length; t += 3) {
    const a = ix[t], b = ix[t + 1], c = ix[t + 2]; if (!on(a) || !on(b) || !on(c)) continue; const n = Math.ceil(Math.max(Math.hypot(p.getX(a) - p.getX(b), p.getY(a) - p.getY(b)), Math.hypot(p.getX(a) - p.getX(c), p.getY(a) - p.getY(c)), Math.hypot(p.getX(b) - p.getX(c), p.getY(b) - p.getY(c))) / FS * 1.5) + 1;
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) { const u = i / n, v = j / n, w = 1 - u - v, x = Math.round((p.getX(a) * w + p.getX(b) * u + p.getX(c) * v - FX) / FS), y = Math.round((p.getY(a) * w + p.getY(b) * u + p.getY(c) * v - FY) / FS), z = p.getZ(a) * w + p.getZ(b) * u + p.getZ(c) * v; if (x >= 0 && y >= 0 && x < FW && y < FH && z < FR[y * FW + x]) FR[y * FW + x] = z; }
  }
  // inviluppo morbido: le tasche non devono far saltare l'arma
  const A = Float32Array.from(FR); for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) { if (FR[y * FW + x] > 8) continue; let s = 0, w = 0; for (let j = -3; j < 4; j++) for (let i = -3; i < 4; i++) { const X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= FW || Y >= FH || FR[Y * FW + X] > 8) continue; const k = Math.exp(-(i * i + j * j) / 5); s += FR[Y * FW + X] * k; w += k; } A[y * FW + x] = Math.min(FR[y * FW + x], s / w); } FR.set(A);
}
export const front = (x, y) => { x = Math.round((x - FX) / FS); y = Math.round((y - FY) / FS); return x < 0 || y < 0 || x >= FW || y >= FH ? 9 : FR[y * FW + x]; };
// quanto il punto p sta dietro il profilo del busto (negativo o zero = libero); r = raggio attorno al punto
const _f1 = v3(), _iq = qt();
export function setBody(q, pos) { _iq.copy(q).invert(); _bp.copy(pos); }
const _bp = v3();
export function inside(p, r = 0) { _f1.subVectors(p, _bp).applyQuaternion(_iq).add(CR); return Math.max(0, Math.min(.16, _f1.z + r - front(_f1.x, _f1.y))); }

// Due ossa: porta la punta su H (accorciando H se non ci arriva), snodo dalla parte di pole. N = asse della cerniera.
const _u = v3(), _p = v3();
export function twoBone(S, H, l1, l2, pole, E, N) {
  _u.subVectors(H, S); let L = _u.length(); _u.divideScalar(L || 1);
  const mx = (l1 + l2) * .998, mn = Math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * Math.cos(.62)); // lo snodo non chiude oltre 145 gradi
  if (L > mx) L = mx; else if (L < mn) L = mn; H.copy(S).addScaledVector(_u, L);
  const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  _p.copy(pole); _p.addScaledVector(_u, -_p.dot(_u)); if (_p.lengthSq() < 1e-8) { _p.set(0, 0, 1); _p.addScaledVector(_u, -_p.dot(_u)); } _p.normalize();
  E.copy(S).addScaledVector(_u, x).addScaledVector(_p, h);
  if (N) N.crossVectors(_p, _u);
  return L;
}
const _n = v3(), _d = v3();
// osso che va da A a B con la cerniera N
export function hinge(sd, k, A, B, N, out) { return frame(_d.subVectors(B, A), _n.copy(N), out).multiply(F0[sd][k].q); }

// Gomito: fra tutte le posizioni possibili quella in cui polso e avambraccio stanno piu' comodi.
const _ap = v3(), _i1 = v3(), _e = v3(), _o = v3(), _dn = v3(), _t = v3(), _h = v3(), _hn = v3(), _uu = v3(), _pp = v3();
export function elbow(sd, S, H, HQ, body, prev, dt, st) {
  const l1 = LEN.arm, l2 = LEN.fore, k = sd === 'R' ? 1 : -1; _uu.subVectors(H, S); const L = clamp(_uu.length(), .2, (l1 + l2) * .998); _uu.normalize();
  _dn.set(k * .10, -1, .30).applyQuaternion(body); _dn.addScaledVector(_uu, -_dn.dot(_uu)).normalize(); _o.crossVectors(_uu, _dn); if (_o.dot(_t.set(k, 0, 0).applyQuaternion(body)) < 0) _o.negate();
  const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); _h.copy(D0[sd].fore).applyQuaternion(HQ); _hn.copy(F0[sd].fore.n).applyQuaternion(HQ);
  const N = 12, a0 = -.30, a1 = 1.75; _ap.copy(_uu).multiplyScalar(x).add(S); let best = 0, bc = 1e9; const C = _cost;
  for (let i = 0; i < N; i++) {
    const a = a0 + (a1 - a0) * i / (N - 1); _pp.copy(_dn).multiplyScalar(Math.cos(a)).addScaledVector(_o, Math.sin(a)); _e.copy(_uu).multiplyScalar(L - x).addScaledVector(_pp, -h).normalize(); // direzione dell'avambraccio
    const w = Math.acos(clamp(_e.dot(_h), -1, 1)); _t.crossVectors(_pp, _uu); const tw = twist(_e, _t, _hn);
    let c = w * w * 1.1 + Math.max(0, w - .75) ** 2 * 6 + tw * tw * .22 + Math.max(0, Math.abs(tw) - 1.25) ** 2 * 3 + (a - .55) ** 2 * .16; if (prev !== null) c += (a - prev) ** 2 * .10; _t.copy(_ap).addScaledVector(_pp, h); for (let j = 0; j < 4; j++) { const q = inside(_i1.lerpVectors(_t, H, j * .27), .045); c += q * q * 260; } C[i] = c; if (c < bc) { bc = c; best = i; }
  }
  let b = best; if (b > 0 && b < N - 1) { const p = C[b - 1], q = C[b + 1], d = p - 2 * C[b] + q; if (d > 1e-6) b += .5 * (p - q) / d; }
  let a = a0 + (a1 - a0) * b / (N - 1); if (prev !== null) a = damp(prev, a, 15, dt); st[sd] = a;
  return _pp.copy(_dn).multiplyScalar(Math.cos(a)).addScaledVector(_o, Math.sin(a));
}
const _cost = new Float32Array(12), _x1 = v3(), _x2 = v3();
export function twist(d, a, b) { _x1.copy(a).addScaledVector(d, -d.dot(a)).normalize(); _x2.copy(b).addScaledVector(d, -d.dot(b)).normalize(); const c = _x1.dot(_x2), s = _t2.crossVectors(_x1, _x2).dot(d); return Math.atan2(s, c); }
const _t2 = v3();

// Ossa di aiuto del braccio: mezza piega a spalla e gomito, torsione spalmata lungo l'arto. Q contiene clav, arm, fore, hand globali.
export function armHelp(Q, sd, S, E, H) {
  aimFrom(Q['clav' + sd], D0[sd].arm, _d.subVectors(E, S), Q['armT' + sd]);
  Q['armM' + sd].copy(Q['armT' + sd]).slerp(Q['arm' + sd], .5); Q['shl' + sd].copy(Q['clav' + sd]).slerp(Q['armT' + sd], .5); Q['elb' + sd].copy(Q['arm' + sd]).slerp(Q['fore' + sd], .5);
  aimFrom(Q['hand' + sd], D0[sd].fore, _d.subVectors(H, E), Q['foreT' + sd]); Q['foreM' + sd].copy(Q['fore' + sd]).slerp(Q['foreT' + sd], .5);
}

// --- clip: per fotogramma bacino (3) + rotazioni locali (4 per osso) in int16
export function parseAnim(b) {
  const n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n)));
  h.data = new Int16Array(b, 4 + n); h.nb = h.bones.length; h.st = 3 + h.nb * 4 + (h.x || 0); return h; // x: parole in piu' per le dita (emote)
}
export class Mix {
  constructor(nb) { this.q = new Float32Array(nb * 4); this.h = [0, 0, 0]; this.nb = nb; }
  clear() { this.q.fill(0); this.h[0] = this.h[1] = this.h[2] = 0; }
  // aggiunge la clip al fotogramma f con peso w
  add(name, f, w, A = M.anim) {
    if (w < .002) return; const c = A.clips[name], n = c.n, D = A.data, q = this.q; let i, j;
    if (c.l) { f = ((f % n) + n) % n; i = f | 0; j = (i + 1) % n; } else { f = clamp(f, 0, n - 1); i = Math.min(f | 0, n - 1); j = Math.min(i + 1, n - 1); }
    const u = f - i; let a = (c.o + i) * A.st, b = (c.o + j) * A.st; for (let k = 0; k < 3; k++) this.h[k] += (D[a + k] * (1 - u) + D[b + k] * u) * w / 8192; a += 3; b += 3;
    for (let k = 0; k < this.nb * 4; k += 4) {
      const a0 = D[a + k], a1 = D[a + k + 1], a2 = D[a + k + 2], a3 = D[a + k + 3]; let b0 = D[b + k], b1 = D[b + k + 1], b2 = D[b + k + 2], b3 = D[b + k + 3]; if (a0 * b0 + a1 * b1 + a2 * b2 + a3 * b3 < 0) { b0 = -b0; b1 = -b1; b2 = -b2; b3 = -b3; }
      const x = a0 + (b0 - a0) * u, y = a1 + (b1 - a1) * u, z = a2 + (b2 - a2) * u, v = a3 + (b3 - a3) * u; const s = (q[k] * x + q[k + 1] * y + q[k + 2] * z + q[k + 3] * v < 0 ? -w : w) / 32767;
      q[k] += x * s; q[k + 1] += y * s; q[k + 2] += z * s; q[k + 3] += v * s;
    }
  }
  get(i, out) { const q = this.q, k = i * 4; return out.set(q[k], q[k + 1], q[k + 2], q[k + 3]).normalize(); }
}
