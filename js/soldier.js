// Soldato in terza persona: scheletro animato per calcolo (passo, mira, salto, caduta, morte) con impugnature esatte.
import * as THREE from 'three';
import { M, tpWeapon } from './models.js';
import { litMaterial } from './gfx.js';

const v3 = () => new THREE.Vector3(), qt = () => new THREE.Quaternion();
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
const eu = new THREE.Euler();
const ypr = (q, y, p, r = 0) => q.setFromEuler(eu.set(p, y, r, 'YXZ'));

// Due ossa: dato spalla e polso trova il gomito, dalla parte di pole.
const _u = v3(), _p = v3();
export function twoBone(S, H, l1, l2, pole, E) {
  _u.subVectors(H, S); let L = _u.length(); _u.divideScalar(L || 1);
  const mx = (l1 + l2) * .997; if (L > mx) { H.copy(S).addScaledVector(_u, mx); L = mx; }
  L = Math.max(L, Math.abs(l1 - l2) + .02);
  const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  _p.copy(pole).addScaledVector(_u, -_p.copy(pole).dot(_u)); if (_p.lengthSq() < 1e-8) _p.set(0, -1, 0); _p.normalize();
  E.copy(S).addScaledVector(_u, x).addScaledVector(_p, h);
  return L;
}
const _a = v3(), _b = v3(), _q = qt(), _q2 = qt();
// rotazione minima che porta base*d0 su d1, applicata a base
export function aimFrom(base, d0, d1, out) { _a.copy(d0).applyQuaternion(base).normalize(); _q.setFromUnitVectors(_a, _b.copy(d1).normalize()); return out.copy(_q).multiply(base); }

const BUTT = { falco: .295, nibbio: .3145, toro: .37, lince: .436, vespa: 0 };

export class Soldier {
  constructor(o = {}) {
    const S = M.soldier, B = this.B = {};
    this.root = new THREE.Group(); this.name = o.name;
    const bones = S.names.map((n) => { const b = new THREE.Bone(); b.name = n; B[n] = b; return b; });
    for (const n of S.names) { const p = S.par[n]; B[n].position.copy(S.pos[n]); if (p) { B[n].position.sub(S.pos[p]); B[p].add(B[n]); } }
    this.root.add(B.hips);
    this.skel = new THREE.Skeleton(bones, S.inv);
    this.mat = litMaterial({ ...S.maps, tint: true });
    if (o.suit) this.mat.uniforms.uSuit.value.set(...o.suit); if (o.vest) this.mat.uniforms.uVest.value.set(...o.vest);
    this.lods = S.geos.map((g, i) => { const m = new THREE.SkinnedMesh(g, this.mat); m.bind(this.skel, new THREE.Matrix4()); m.frustumCulled = false; m.visible = i === 0; this.root.add(m); return m; });
    this.lods[Math.min(1, this.lods.length - 1)].layers.enable(1);
    this.R = {}; for (const [a, b] of [['hips', 'spine'], ['spine', 'chest'], ['chest', 'neck'], ['neck', 'head'], ...['R', 'L'].flatMap((s) => [['chest', 'clav' + s], ['clav' + s, 'arm' + s], ['arm' + s, 'fore' + s], ['fore' + s, 'hand' + s], ['hips', 'thigh' + s], ['thigh' + s, 'shin' + s], ['shin' + s, 'foot' + s], ['foot' + s, 'toe' + s]])]) this.R[b] = S.pos[b].clone().sub(S.pos[a]);
    this.P = {}; this.Q = {}; for (const n of S.names) if (!/^(thb|idx|mid|rng|pin)/.test(n)) { this.P[n] = v3(); this.Q[n] = qt(); }
    this.ph = 0; this.sp = 0; this.cr = 0; this.ai = 0; this.run = 0; this.air = 0; this.dir = 0; this.hy = 0; this.t = Math.random() * 9; this.kick = 0; this.rel = 0; this.fall = 0; this.chute = 0; this.dead = 0; this.flinch = 0;
    this.gun = new THREE.Group(); this.root.add(this.gun); this.wk = null; this.lod = 0;
    this.fA = new Map();
  }
  setWeapon(k) {
    if (k === this.wk) return; this.wk = k; this.gun.clear(); this.w = null;
    if (k) { this.w = tpWeapon(k); this.gun.add(this.w); this.w.traverse((m) => { if (m.isMesh) m.layers.enable(1); }); }
    this.fingers(k ? 1 : 0);
  }
  fingers(k) {
    const g = k && this.wk ? M.grips[this.wk] : null;
    for (const s of ['R', 'L']) for (const f of ['thb', 'idx', 'mid', 'rng', 'pin']) for (let i = 1; i < 4; i++) { const b = this.B[f + i + s]; if (g) b.quaternion.fromArray(g[s][f + i]); else b.quaternion.setFromAxisAngle(Z, (s === 'R' ? -1 : 1) * (f === 'thb' ? .15 : .35)); }
    this.fk = k;
  }
  setLod(l) { if (l === this.lod) return; this.lod = l; this.lods.forEach((m, i) => { m.visible = i === l; }); }

  // s: { v:[x,z] velocita' nel riferimento del corpo, pitch, crouch, sprint, ground, ads, fire, reload(0..1), mode:'ground'|'fall'|'chute'|'dead', dt }
  update(s, dt) {
    const { P, Q, R } = this, S = this; this.t += dt;
    const sp = Math.hypot(s.v[0], s.v[1]); S.sp = damp(S.sp, sp, 12, dt); S.cr = damp(S.cr, s.crouch ? 1 : 0, 11, dt);
    S.ai = damp(S.ai, s.ads || s.fire ? 1 : 0, 12, dt); S.run = damp(S.run, s.sprint ? 1 : 0, 9, dt); S.air = damp(S.air, s.ground ? 0 : 1, 10, dt);
    S.fall = damp(S.fall, s.mode === 'fall' ? 1 : 0, 5, dt); S.chute = damp(S.chute, s.mode === 'chute' ? 1 : 0, 6, dt); S.kick = damp(S.kick, 0, 14, dt); S.flinch = damp(S.flinch, 0, 9, dt);
    S.rel = damp(S.rel, s.reload ? 1 : 0, 10, dt); if (s.mode === 'dead') S.dead = Math.min(1, S.dead + dt / .85); else S.dead = 0;
    if (S.dead > 0) return this.die();
    if (S.fall > .5 || S.chute > .5) return this.fly(s, dt);
    if (!this.fk && this.wk) this.fingers(1);
    this.gun.visible = !!this.wk;
    const mv = ss(.15, 1.4, S.sp), sprint = S.run * mv, cr = S.cr;
    // direzione del passo rispetto al corpo; all'indietro le gambe girano al contrario
    let a = sp > .2 ? Math.atan2(-s.v[0], -s.v[1]) : 0, back = 1; if (Math.abs(a) > 1.75) { a = a > 0 ? a - Math.PI : a + Math.PI; back = -1; }
    S.hy = damp(S.hy, clamp(a, -1.1, 1.1) * mv * .85, 9, dt);
    const step = .40 + .155 * S.sp * (1 - cr * .25), st = lerp(.62, .36, ss(2, 7, S.sp)); S.ph = (S.ph + back * S.sp * dt / (2 * step)) % 1; if (S.ph < 0) S.ph += 1;
    const ph = S.ph * 6.2832, bob = Math.cos(ph * 2) * lerp(.012, .035, ss(2, 7, S.sp)) * mv;
    // bacino e tronco
    const lean = -(S.sp * .022 * (back > 0 ? 1 : -.6) * mv + sprint * .16 + cr * .30), br = Math.sin(this.t * 1.7) * .006;
    const blade = lerp(-.42, -.18, sprint) * (this.wk === 'vespa' ? .25 : 1);
    P.hips.set(Math.sin(ph) * .018 * mv, .975 - .035 - mv * .035 - cr * .37 + bob - S.air * .02, cr * .06 + sprint * .03);
    ypr(Q.hips, S.hy + blade * .45 * (1 - mv * .6) + Math.sin(ph) * .10 * mv, lean * .5, -Math.sin(ph) * .03 * mv);
    ypr(Q.chest, blade + S.hy * .25 - Math.sin(ph) * (.05 + sprint * .16) * mv, lean + s.pitch * .5 - S.kick * .05 + S.flinch * .25, S.flinch * .1);
    Q.spine.copy(Q.hips).slerp(Q.chest, .5);
    const at = (n, p) => P[n].copy(R[n]).applyQuaternion(Q[p]).add(P[p]);
    at('spine', 'hips'); at('chest', 'spine'); P.chest.y += br; at('neck', 'chest');
    ypr(Q.head, 0, s.pitch * .85 - .02 - S.ai * .10, -S.ai * (this.wk === 'vespa' ? 0 : .20)); Q.neck.copy(Q.chest).slerp(Q.head, .55); at('head', 'neck');
    this.legs(step * st, st, mv, cr, S.air, s, a);
    // arma: calcio nella spalla in mira, bassa quando si cammina, di traverso quando si corre
    const g = this.gun, G = this.wk && M.grips[this.wk], pis = this.wk === 'vespa';
    _c.set(0, .205, 0).applyQuaternion(Q.chest).add(P.chest);
    if (G) {
      const low = (1 - S.ai) * (1 - sprint);
      ypr(_qa, 0, s.pitch); g.position.set(pis ? .045 : .092, (pis ? .06 : .035) + S.ai * .045, pis ? -.40 : .012 - BUTT[this.wk]); g.position.y -= low * .045; g.position.z += S.kick * .035;
      g.position.applyQuaternion(_qa).add(_c);
      ypr(g.quaternion, low * .10 + S.rel * .15, s.pitch - low * .20 + S.kick * .05 + S.rel * .35, S.rel * -.5);
      if (sprint > .01) { ypr(_q2, .95 - Math.sin(ph) * .10, -.42 + Math.sin(ph * 2) * .05, .25); if (pis) ypr(_q2, .1, -.9, 0); _d.set(.03 + Math.sin(ph) * .02, -.10, pis ? -.30 : -.24).add(_c); if (!pis) _d.x += .06; g.position.lerp(_d, sprint); g.quaternion.slerp(_q2, sprint); }
      for (const sd of ['R', 'L']) {
        const h = G[sd]; H[sd].fromArray(h.pos).applyQuaternion(g.quaternion).add(g.position); HQ[sd].fromArray(h.hand).premultiply(g.quaternion);
      }
      if (S.rel > .02) { const w = S.rel * (.5 + .5 * Math.sin(this.t * 7)); _d.set(-.10, -.32, -.12).applyQuaternion(Q.chest).add(_c); H.L.lerp(_d, w * .8); }
    }
    for (const sd of ['R', 'L']) {
      const k = sd === 'R' ? 1 : -1; ypr(Q['clav' + sd], 0, 0).premultiply(Q.chest); at('clav' + sd, 'chest'); at('arm' + sd, 'clav' + sd);
      if (!G) { H[sd].set(k * (.30 - S.ai * .1), -.44, -.12 - k * Math.sin(ph) * .22 * mv).applyQuaternion(Q.chest).add(_c); _d.copy(H[sd]).sub(P['arm' + sd]).normalize(); HQ[sd].setFromUnitVectors(D0[sd].fore, _d); }
      else { // la clavicola accompagna la mano lontana
        _d.copy(H[sd]).sub(P['arm' + sd]); const ex = clamp(_d.length() - .47, 0, .09); if (ex > 0) P['arm' + sd].addScaledVector(_d.normalize(), ex); }
      this.arm(sd, .55);
    }
    this.apply();
  }
  arm(sd, tw) {
    const { P, Q } = this, S = P['arm' + sd], E = P['fore' + sd], k = sd === 'R' ? 1 : -1, d = D0[sd];
    // gomito dove il polso resta dritto, ma sempre in basso e in fuori
    _d.copy(d.fore).applyQuaternion(HQ[sd]); _e.copy(H[sd]).addScaledVector(_d, -.255).sub(S).normalize().multiplyScalar(1.0);
    _f.set(k * .55, -1, .25).applyQuaternion(Q.chest).multiplyScalar(.8); _e.add(_f);
    twoBone(S, H[sd], .285, .2555, _e, E);
    P['hand' + sd].copy(H[sd]); Q['hand' + sd].copy(HQ[sd]);
    aimFrom(HQ[sd], d.fore, _d.subVectors(H[sd], E), Q['fore' + sd]);
    aimFrom(Q.chest, d.arm, _d.subVectors(E, S), Q['arm' + sd]); aimFrom(Q['fore' + sd], d.arm, _d.subVectors(E, S), _q2); Q['arm' + sd].slerp(_q2, tw * .7);
  }
  legs(A, st, mv, cr, air, s, a) {
    const { P, Q, R } = this;
    for (const sd of ['R', 'L']) {
      const k = sd === 'R' ? 1 : -1, p = (this.ph + (k > 0 ? 0 : .5)) % 1; let f, up = 0, tp = 0;
      if (p < st) { const u = p / st; f = lerp(A, -A, u); tp = u < .15 ? (1 - u / .15) * .30 : u > .7 ? -(u - .7) / .3 * .75 : 0; up = u > .7 ? (u - .7) / .3 * .05 : 0; }
      else { const u = (p - st) / (1 - st), e = u * u * (3 - 2 * u); f = lerp(-A, A, e); up = .05 * (1 - u) + Math.sin(u * Math.PI) * lerp(.10, .24, ss(2, 7, this.sp)); tp = lerp(-.85, .30, ss(.1, .95, u)); }
      f *= mv; up *= mv; tp *= mv;
      const ax = Math.sin(a) * -1, az = -Math.cos(a), w = lerp(.115, .13, cr) * lerp(1, .6, mv * this.run);
      _d.set(k * w + ax * f, .095 + up, az * f + k * -.0 + (k > 0 ? .09 : -.10) * (1 - mv) * (1 + cr * 1.2));
      _d.y += air * (k > 0 ? .20 : .10); _d.z += air * (k > 0 ? -.12 : .10); tp -= air * .35;
      const T = P['thigh' + sd]; T.copy(R['thigh' + sd]).applyQuaternion(Q.hips).add(P.hips);
      if (s.foot) _d.y += s.foot[k > 0 ? 0 : 1];
      _e.set(k * (.10 + cr * .28) + Math.sin(-this.hy) * .8, 0, -1);
      twoBone(T, _d, .4155, .4165, _e, P['shin' + sd]);
      ypr(_q2, this.hy, 0); aimFrom(_q2, L0[sd].thigh, _f.subVectors(P['shin' + sd], T), Q['thigh' + sd]); aimFrom(Q['thigh' + sd], L0[sd].shin, _f.subVectors(_d, P['shin' + sd]), Q['shin' + sd]);
      P['foot' + sd].copy(_d); ypr(Q['foot' + sd], this.hy - k * .16, tp); ypr(Q['toe' + sd], this.hy - k * .16, tp < 0 ? tp * .35 : tp);
    }
  }
  fly(s, dt) {
    const { P, Q, R } = this, c = this.chute, f = this.fall, t = this.t; if (this.fk) this.fingers(0); this.gun.visible = false;
    const pt = lerp(0, -1.25 - clamp(s.dive || 0, 0, 1) * .2, f), ro = clamp(s.v[0] * .02, -.35, .35);
    P.hips.set(0, .95, 0); ypr(Q.hips, 0, pt, -ro); ypr(Q.chest, 0, pt + f * .25, -ro); Q.spine.copy(Q.hips).slerp(Q.chest, .5); ypr(Q.head, 0, pt * .35, 0); Q.neck.copy(Q.chest).slerp(Q.head, .5);
    const at = (n, p) => P[n].copy(R[n]).applyQuaternion(Q[p]).add(P[p]);
    at('spine', 'hips'); at('chest', 'spine'); at('neck', 'chest'); at('head', 'neck');
    for (const sd of ['R', 'L']) {
      const k = sd === 'R' ? 1 : -1, w = Math.sin(t * 9 + k) * .04 * f, sw = Math.sin(t * 1.3 + k * .6) * .07 * c;
      Q['clav' + sd].copy(Q.chest); at('clav' + sd, 'chest'); at('arm' + sd, 'clav' + sd);
      _d.set(k * lerp(.10, .40, f), lerp(.50, .10 + w, f), lerp(-.06, .02, f)).applyQuaternion(Q.chest); H[sd].copy(P['arm' + sd]).addScaledVector(_d.normalize(), .47);
      _e.copy(H[sd]).sub(P['arm' + sd]).normalize(); if (f > .5) _e.applyAxisAngle(Z, k * .5); aimFrom(Q.chest, D0[sd].fore, _e, HQ[sd]); this.arm(sd, .2);
      const T = P['thigh' + sd]; at('thigh' + sd, 'hips');
      _d.set(k * lerp(.10, .30, f), -lerp(.76, .66, f), lerp(.10 + sw + k * .04, .32, f)).applyQuaternion(Q.hips).add(T); _e.set(k * .2, 0, -1).applyQuaternion(Q.hips);
      twoBone(T, _d, .4155, .4165, _e, P['shin' + sd]); aimFrom(Q.hips, L0[sd].thigh, _f.subVectors(P['shin' + sd], T), Q['thigh' + sd]); aimFrom(Q['thigh' + sd], L0[sd].shin, _f.subVectors(_d, P['shin' + sd]), Q['shin' + sd]);
      P['foot' + sd].copy(_d); _q2.setFromAxisAngle(X, -.5); Q['foot' + sd].copy(Q['shin' + sd]).multiply(_q2); Q['toe' + sd].copy(Q['foot' + sd]);
    }
    this.apply();
  }
  die() {
    const { P, Q, R } = this, t = this.dead, a = ss(0, .55, t), b = ss(.15, .85, t), hit = Math.sin(ss(.75, 1, t) * Math.PI) * .02, k0 = this.side ||= Math.random() < .5 ? 1 : -1, bk = this.bk ??= Math.random() < .65 ? 1 : -1;
    if (this.fk) this.fingers(0); this.gun.visible = false;
    P.hips.set(k0 * .08 * b, lerp(.92, .135, a * .55 + b * .45) + hit, bk * .32 * b);
    const pt = bk * lerp(0, 1.53, b); ypr(Q.hips, k0 * .25 * b, pt * lerp(.55, 1, b), 0); ypr(Q.chest, k0 * .35 * b, pt + bk * (1 - b) * a * -.3, k0 * .10 * b); Q.spine.copy(Q.hips).slerp(Q.chest, .5); ypr(Q.head, k0 * .7 * b, pt * .95 - (1 - b) * a * .4, 0); Q.neck.copy(Q.chest).slerp(Q.head, .5);
    const at = (n, p) => P[n].copy(R[n]).applyQuaternion(Q[p]).add(P[p]);
    at('spine', 'hips'); at('chest', 'spine'); at('neck', 'chest'); at('head', 'neck');
    for (const sd of ['R', 'L']) {
      const k = sd === 'R' ? 1 : -1, near = k === k0; Q['clav' + sd].copy(Q.chest); at('clav' + sd, 'chest'); at('arm' + sd, 'clav' + sd);
      _d.set(k * lerp(.25, near ? .42 : .34, b), lerp(-.4, near ? .14 : -.30, b), bk * lerp(-.1, .02, b)).applyQuaternion(Q.chest); H[sd].copy(P['arm' + sd]).addScaledVector(_d.normalize(), .45); H[sd].y = Math.max(H[sd].y, .05 + (1 - b) * .3);
      _e.copy(H[sd]).sub(P['arm' + sd]).normalize(); aimFrom(Q.chest, D0[sd].fore, _e, HQ[sd]); this.arm(sd, .2);
      if (P['fore' + sd].y < .05) P['fore' + sd].y = .05;
      const T = P['thigh' + sd]; at('thigh' + sd, 'hips');
      _d.set(k * lerp(.12, near ? .26 : .14, b), lerp(-.80, near ? -.66 : -.80, b), 0).applyQuaternion(Q.hips).add(T); _d.y = Math.max(_d.y, .095 - .02 * b); if (b < .5) _d.y = lerp(.095, _d.y, b * 2);
      _e.set(k * .7, 0, -1).applyQuaternion(Q.hips); _e.y = Math.max(_e.y, .1);
      twoBone(T, _d, .4155, .4165, _e, P['shin' + sd]); aimFrom(Q.hips, L0[sd].thigh, _f.subVectors(P['shin' + sd], T), Q['thigh' + sd]); aimFrom(Q['thigh' + sd], L0[sd].shin, _f.subVectors(_d, P['shin' + sd]), Q['shin' + sd]);
      P['foot' + sd].copy(_d); _q2.setFromAxisAngle(Y, -k * .6 * b); Q['foot' + sd].copy(Q['shin' + sd]).multiply(_q2); _q2.setFromAxisAngle(X, -.5 * b); Q['foot' + sd].multiply(_q2); Q['toe' + sd].copy(Q['foot' + sd]);
    }
    this.apply();
  }
  apply() {
    const { P, Q, B } = this, par = M.soldier.par;
    for (const n in P) {
      const b = B[n], p = par[n];
      if (!p) { b.position.copy(P[n]); b.quaternion.copy(Q[n]); continue; }
      _q.copy(Q[p]).invert(); b.quaternion.copy(_q).multiply(Q[n]);
      // le articolazioni restano attaccate: solo la clavicola puo' allungare la spalla
      if (n.startsWith('arm')) b.position.copy(P[n]).sub(P[p]).applyQuaternion(_q);
    }
  }
  light(world, p, dt) {
    const u = this.mat.uniforms; world.probe(_d.set(p.x, p.y + 1.1, p.z), _e, _f);
    const k = this.lit ? 1 - Math.exp(-8 * dt) : 1; u.uUp.value.lerp(_e, k); u.uDn.value.lerp(_f, k);
    if (!this.lit || (this.tick = (this.tick || 0) + dt) > .12) { this.tick = 0; this.sv = world.sunVis(_d); }
    u.uSun.value = this.lit ? damp(u.uSun.value, this.sv, 12, dt) : this.sv; this.lit = true;
    if (this.w) { const w = this.w.children[0].material.uniforms; w.uUp.value.copy(u.uUp.value); w.uDn.value.copy(u.uDn.value); w.uSun.value = u.uSun.value; }
  }
  muzzle(o) { if (!this.w) return o.setFromMatrixPosition(this.root.matrixWorld).setY(this.root.position.y + 1.4); return o.copy(this.w.userData.sock.muzzle).applyMatrix4(this.gun.matrixWorld); }
  dispose() { this.skel.dispose(); this.mat.dispose(); }
}
const _c = v3(), _d = v3(), _e = v3(), _f = v3(), _qa = qt(), H = { R: v3(), L: v3() }, HQ = { R: qt(), L: qt() };
const C = Math.SQRT1_2;
export const D0 = {}, L0 = {};
export function initRig() {
  const p = M.soldier.pos;
  for (const s of ['R', 'L']) {
    D0[s] = { arm: p['fore' + s].clone().sub(p['arm' + s]).normalize(), fore: p['hand' + s].clone().sub(p['fore' + s]).normalize() };
    L0[s] = { thigh: p['shin' + s].clone().sub(p['thigh' + s]).normalize(), shin: p['foot' + s].clone().sub(p['shin' + s]).normalize() };
  }
}
