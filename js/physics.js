// Corpo del giocatore: capsula contro strutture e terreno, scale, scivolata, caduta libera, paracadute.
import * as THREE from 'three';
import { clamp, damp } from './soldier.js';

const seg = new THREE.Line3(), box = new THREE.Box3(), tp = new THREE.Vector3(), cp = new THREE.Vector3(), nr = new THREE.Vector3();
export const R = .34, STAND = 1.78, CROUCH = 1.22, EYE = 1.64, EYEC = 1.06;
export const SPORTO = .30;                        // di quanto si sposta la testa di chi si sporge da un riparo
export const ALT = 190, CHUTE = 46;            // quota di volo e altezza a cui si apre il paracadute

// il corpo, alto h e largo r, sta in (x, y, z) senza toccare niente?
export function vuoto(w, x, y, z, h, r) {
  seg.start.set(x, y + r, z); seg.end.set(x, y + h - r, z); box.makeEmpty(); box.expandByPoint(seg.start); box.expandByPoint(seg.end); box.min.addScalar(-r); box.max.addScalar(r); let ok = true;
  w.bvh.shapecast({ intersectsBounds: (b) => b.intersectsBox(box), intersectsTriangle: (t) => { if (t.closestPointToSegment(seg, tp, cp) < r) { ok = false; return true; } return false; } }); return ok;
}

export class Body {
  constructor(w) { this.w = w; this.p = new THREE.Vector3(); this.v = new THREE.Vector3(); this.g = false; this.mode = 'ground'; this.h = STAND; this.cr = false; this.slide = 0; this.nrm = new THREE.Vector3(0, 1, 0); this.jt = 0; this.fallV = 0; this.vy0 = 0; this.stepOff = 0; this.scav = null; }
  // spinge fuori la capsula dai triangoli che tocca
  collide() {
    const p = this.p, h = this.h; let gnd = false;
    seg.start.set(p.x, p.y + R, p.z); seg.end.set(p.x, p.y + h - R, p.z);
    box.makeEmpty(); box.expandByPoint(seg.start); box.expandByPoint(seg.end); box.min.addScalar(-R); box.max.addScalar(R);
    const y0 = seg.start.y;
    this.w.bvh.shapecast({
      intersectsBounds: (b) => b.intersectsBox(box),
      intersectsTriangle: (t) => {
        const d = t.closestPointToSegment(seg, tp, cp);
        if (d < R) {
          const dir = nr.subVectors(cp, tp); let l = dir.length(); if (l < 1e-6) { t.getNormal(dir); l = 1; } dir.divideScalar(l);
          let m = R - d;
          // gradino basso: si sale, non si sbatte
          if (dir.y > .28) { gnd = true; const up = m / Math.max(dir.y, .5); seg.start.y += up; seg.end.y += up; if (dir.y > .6) this.nrm.copy(dir); return false; }
          if (dir.y < -.3 && this.v.y > 0) this.v.y = 0;
          seg.start.addScaledVector(dir, m); seg.end.addScaledVector(dir, m);
        }
        return false;
      },
    });
    p.x = seg.start.x; p.z = seg.start.z; const dy = seg.start.y - y0; if (dy > .0001 || dy < 0) p.y += dy;
    return gnd;
  }
  free(h) { const o = this.h, q = this.p; this.h = h; const x = q.x, y = q.y, z = q.z; q.y += .06; let ok = true; seg.start.set(q.x, q.y + R + .05, q.z); seg.end.set(q.x, q.y + h - R, q.z); box.makeEmpty(); box.expandByPoint(seg.start); box.expandByPoint(seg.end); box.min.addScalar(-R * .8); box.max.addScalar(R * .8);
    this.w.bvh.shapecast({ intersectsBounds: (b) => b.intersectsBox(box), intersectsTriangle: (t) => { if (t.closestPointToSegment(seg, tp, cp) < R * .8) { ok = false; return true; } return false; } }); q.set(x, y, z); this.h = o; return ok; }

  // i: { x, z direzione voluta nel mondo (0..1), sprint, crouch, jump, speed }
  step(i, dt) {
    if (this.mode !== 'ground') return this.air(i, dt);
    // sta passando da una finestra: comanda js/finestra.js
    if (this.scav) { this.cr = true; this.g = false; this.slide = this.jt = this.co = 0; if (!this.scav.passo(this, dt)) this.scav = null; return; }
    const p = this.p, v = this.v, w = this.w;
    const wantC = i.crouch || (this.cr && !this.free(STAND)); if (wantC && !this.cr && i.sprint && this.g && Math.hypot(v.x, v.z) > 5.2) this.slide = .62; this.cr = wantC; if (!wantC) this.slide = 0;
    this.h += clamp((this.cr ? CROUCH : STAND) - this.h, -dt * 5, dt * 5);
    let s = i.speed; if (this.slide > 0) { this.slide -= dt; }
    const acc = this.g ? 13 : 2.6;
    if (this.slide > 0 && this.g) { const l = Math.hypot(v.x, v.z) || 1, t = 4 + 5.2 * (this.slide / .62); v.x = v.x / l * t; v.z = v.z / l * t; }
    else { v.x = damp(v.x, i.x * s, acc, dt); v.z = damp(v.z, i.z * s, acc, dt); }
    this.jt = i.jump ? .12 : this.jt - dt; this.co = this.g ? .10 : (this.co || 0) - dt;
    if (this.jt > 0 && this.co > 0) { v.y = 5.35; this.g = false; this.jt = 0; this.co = 0; this.slide = 0; this.jumped = true; }
    const n = Math.min(6, Math.max(1, Math.ceil(dt / (this.g ? this.sub || .0085 : .0085)))), h = dt / n; const was = this.g; let g = false;
    for (let k = 0; k < n; k++) {
      v.y -= 15.5 * h; if (v.y < -38) v.y = -38; const y0 = p.y;
      p.x += v.x * h; p.y += v.y * h; p.z += v.z * h; this.nrm.set(0, 1, 0);
      let on = this.collide(); if (on && v.y > 0 && !this.jumped) v.y = 0; const ty = w.height(p.x, p.z);
      if (p.y <= ty) { p.y = ty; on = true; w.normal(p.x, p.z, this.nrm); if (this.nrm.y < .62) { v.x += this.nrm.x * 26 * h; v.z += this.nrm.z * 26 * h; on = false; if (v.y < -3) v.y = -3; } }
      // in discesa resta a terra
      else if (was && !this.jumped && v.y <= 0 && p.y - ty < .28 && !on) { p.y = ty; on = true; }
      if (on && v.y <= 0) { if (!was && !g) this.fallV = -v.y; v.y = was ? -1.2 : 0; g = true; }
    }
    this.jumped = false; this.g = g;
    const L = w.half - 6; p.x = clamp(p.x, -L, L); p.z = clamp(p.z, -L, L);
    const sea = w.height(p.x, p.z); if (sea < -1.05 && p.y < -.9) { p.y = Math.max(p.y, -1.02); if (v.y < 0) v.y = 0; this.g = true; }   // in acqua si galleggia col busto fuori
    this.wet = p.y < -.25;
  }
  // caduta libera e paracadute
  air(i, dt) {
    const p = this.p, v = this.v, w = this.w, chute = this.mode === 'chute', dive = i.dive || 0;
    const fx = i.x, fz = i.z, sp = chute ? 11 : 17 + dive * 6, vy = chute ? (dive > .5 ? -11 : -6.2) : -(27 + dive * 16);
    v.x = damp(v.x, fx * sp, chute ? 2.2 : 1.6, dt); v.z = damp(v.z, fz * sp, chute ? 2.2 : 1.6, dt); v.y = damp(v.y, vy, chute ? 3.4 : 1.7, dt);
    p.x += v.x * dt; p.y += v.y * dt; p.z += v.z * dt; const L = w.half - 8; p.x = clamp(p.x, -L, L); p.z = clamp(p.z, -L, L);
    const ty = Math.max(w.height(p.x, p.z), -1); let alt = p.y - ty; const d = w.ray(p.x, p.y + 1, p.z, 0, -1, 0, 80, null) - 1; if (d < 79) alt = Math.min(alt, d);
    this.alt = alt; if (!chute && alt < CHUTE) { this.mode = 'chute'; this.opened = true; }
    if (chute) { this.h = STAND; const on = this.collide(); if (alt < .15 || (on && alt < .6)) { this.mode = 'ground'; this.landed = true; if (p.y < ty) p.y = ty; v.set(v.x * .4, 0, v.z * .4); this.g = true; } }
  }
}

// Bersagli semplici: testa, busto, gambe. Ritorna { d, head, leg } oppure null.
const A = new THREE.Vector3(), B = new THREE.Vector3(), D = new THREE.Vector3();
function capsule(o, d, a, b, r) {              // raggio contro capsula verticale o qualsiasi
  D.subVectors(b, a); A.subVectors(o, a); const dd = D.dot(D), nd = d.dot(D), md = A.dot(D), mn = A.dot(d), k = dd > 1e-9 ? 1 : 0;
  const a2 = dd - nd * nd, c = dd * (A.dot(A) - r * r) - md * md; let t = 1e9;
  if (k && a2 > 1e-7) { const b2 = dd * mn - nd * md, q = b2 * b2 - a2 * c; if (q >= 0) { const s = (-b2 - Math.sqrt(q)) / a2, y = md + s * nd; if (y > 0 && y < dd && s > 0) t = s; } }
  for (const e of [a, b]) { B.subVectors(o, e); const bb = B.dot(d), cc = B.dot(B) - r * r, q = bb * bb - cc; if (q >= 0) { const s = -bb - Math.sqrt(q); if (s > 0 && s < t) t = s; } }
  return t;
}
const a1 = new THREE.Vector3(), b1 = new THREE.Vector3();
// punto del corpo di q all'altezza h, tenendo conto di quanto si sporge (q.le: -1 sinistra, 1 destra)
export function corpo(q, h, o) { const e = q.le ? q.le * SPORTO * clamp((h - (q.cr ? .45 : .85)) / (q.cr ? .62 : .78), 0, 1) : 0; return o.set(q.x + Math.cos(q.yaw) * e, q.y + h - Math.abs(e) * .13, q.z - Math.sin(q.yaw) * e); }
export function hitPlayer(o, d, q, max) {
  const x = q.x, y = q.y, z = q.z, c = q.cr ? 1 : 0, air = q.mode === 'fall'; const f = -Math.sin(q.yaw) * .07, g = -Math.cos(q.yaw) * .07;
  // scarto rapido
  a1.set(x - o.x, y + .9 - o.y, z - o.z); const t = a1.dot(d); if (t < -1.2 || t > max + 1.2) return null; if (a1.lengthSq() - t * t > 1.5) return null;
  const le = q.le || 0, rx = Math.cos(q.yaw) * SPORTO * le, rz = -Math.sin(q.yaw) * SPORTO * le, hy = -Math.abs(le) * .04 + (air ? 1.05 : c ? 1.16 : 1.66); let best = max, k = null; const test = (r, h) => { if (r < best) { best = r; k = h; } };
  test(capsule(o, d, a1.set(x + f * 1.3 + rx, y + hy, z + g * 1.3 + rz), b1.set(x + f * 1.3 + rx, y + hy + .05, z + g * 1.3 + rz), .135), 'head');
  test(capsule(o, d, a1.set(x + rx * .2, y + (c ? .62 : .98), z + rz * .2), b1.set(x + f * c * 2.2 + rx * .66, y + (c ? .92 : 1.36), z + g * c * 2.2 + rz * .66), .235), 'body');
  test(capsule(o, d, a1.set(x, y + .15, z), b1.set(x, y + (c ? .5 : .86), z), c ? .24 : .17), 'leg');
  return k ? { d: best, part: k } : null;
}
