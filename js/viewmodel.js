// Prima persona: arma e braccia. Le mani sono figlie dell'arma, quindi la presa non si scolla mai; gomiti e spalle seguono.
import * as THREE from 'three';
import { M, weaponMesh } from './models.js';
import { litMaterial } from './gfx.js';
import { aimFrom, armHelp, hinge, damp, clamp, lerp, ss, D0, LEN } from './pose.js';
import { WEAPONS } from './weapons.js';

const v3 = () => new THREE.Vector3(), qt = () => new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1);
const eu = new THREE.Euler(), ypr = (q, y, p, r = 0) => q.setFromEuler(eu.set(p, y, r, 'YXZ'));
// posizione dell'arma rispetto all'occhio, a riposo; e distanza dell'occhio dal mirino in mira
const POSE = {
  falco: { hip: [.102, -.124, -.318], eye: .19 }, nibbio: { hip: [.100, -.122, -.315], eye: .20 }, toro: { hip: [.102, -.114, -.335], eye: .12 },
  lince: { hip: [.112, -.132, -.335], eye: .09 }, vespa: { hip: [.060, -.105, -.455], eye: .44 },
};
const F = ['thb', 'idx', 'mid', 'rng', 'pin'];

export class ViewModel {
  constructor() {
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(52, 1, .012, 6); this.rig = new THREE.Group(); this.scene.add(this.rig);
    this.gun = new THREE.Group(); this.rig.add(this.gun);
    const A = M.arms, B = this.B = {}; const bones = A.names.map((n) => { const b = new THREE.Bone(); b.name = n; B[n] = b; return b; });
    this.keep = bones;
    for (const n of A.names) { if (!/^(arm|shl|elb|fore|hand|thb|idx|mid|rng|pin)/.test(n)) continue; const f = /^(thb|idx|mid|rng|pin)/.test(n), p = f ? A.par[n] : null; if (p) { B[n].position.copy(A.pos[n]).sub(A.pos[p]); B[p].add(B[n]); } else this.rig.add(B[n]); }
    for (const b of bones) if (!b.parent) this.rig.add(b);
    this.mat = litMaterial({ ...A.maps, tint: true, fp: true });
    this.arms = new THREE.SkinnedMesh(A.geos[0], this.mat); this.arms.bind(new THREE.Skeleton(bones, A.inv), new THREE.Matrix4()); this.arms.frustumCulled = false; this.rig.add(this.arms);
    this.cache = {}; this.wk = null; this.sway = new THREE.Vector2(); this.ads = 0; this.t = 0; this.run = 0; this.eq = 0; this.k = { z: 0, p: 0, y: 0, r: 0, vz: 0, vp: 0, vy: 0, vr: 0 }; this.rel = -1; this.air = 0; this.land = 0; this.bob = 0; this.shot = 9; this.plate = 0; this.slide = 0; this.wall = 0;
    this.QA = {}; for (const s of ['R', 'L']) for (const n of ['clav', 'shl', 'armT', 'armM', 'arm', 'elb', 'fore', 'foreM', 'foreT', 'hand']) this.QA[n + s] = qt();
    this.H = { R: v3(), L: v3() }; this.HQ = { R: qt(), L: qt() };
    const g = new THREE.PlaneGeometry(1, 1); this.flash = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { a: { value: 0 }, s: { value: 0 } },
      vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float a, s; varying vec2 v; void main() { float r = length(v), t = atan(v.y, v.x) + s; float f = .45 + .4 * abs(cos(t * 2.5)) + .15 * sin(t * 7.0 + s * 9.0); float k = pow(max(0.0, 1.0 - r / f), 1.6); vec3 c = mix(vec3(1.0, .45, .12), vec3(1.0, .95, .75), k); gl_FragColor = vec4(c * k * 2.2 * a, 1.0); }' }));
    this.flash.visible = false; this.gun.add(this.flash); this.flash.renderOrder = 9;
    this.dot = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { a: { value: 0 } },
      vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float a; varying vec2 v; void main() { float r = length(v); float k = (1.0 - smoothstep(.12, .22, r)) + pow(max(0.0, 1.0 - r), 3.0) * .5; gl_FragColor = vec4(vec3(1.0, .10, .05) * k * a, 1.0); }' }));
    this.dot.scale.setScalar(.030); this.dot.renderOrder = 8; this.rig.add(this.dot);
  }
  set(k) {
    if (this.wk === k) return; if (this.w) this.w.visible = false; this.wk = k; this.eq = 0; this.rel = -1; this.arms.visible = !!k; if (!k) { this.w = null; return; }
    if (!this.cache[k]) { this.cache[k] = weaponMesh(k, true); this.gun.add(this.cache[k]); }
    this.w = this.cache[k]; this.w.visible = true; const G = M.grips[k];
    for (const s of ['R', 'L']) for (const f of F) for (let i = 1; i < 4; i++) this.B[f + i + s].quaternion.fromArray(G[s][f + i]);
    const m = this.w.userData.sock.muzzle; this.flash.position.copy(m); this.flash.position.z -= .05;
  }
  fire(k) {
    const w = WEAPONS[this.wk], h = { falco: 1, nibbio: .75, toro: 2.6, lince: 3, vespa: 1.35 }[this.wk]; this.shot = 0;
    const q = this.k; q.vz += 1.9 * h; q.vp += (this.wk === 'vespa' ? 9 : 3.6) * h; q.vy += (Math.random() - .5) * 3 * h; q.vr += (Math.random() - .5) * 7 * h;
    this.flash.material.uniforms.s.value = Math.random() * 9; this.flash.scale.setScalar((this.wk === 'toro' ? .30 : this.wk === 'vespa' ? .14 : .20) * (.8 + Math.random() * .5) * (this.ads > .6 ? .55 : 1));
  }
  reload(t) { this.rel = 0; this.relT = t; }
  // c: { ads 0..1, sprint, speed, ground, look:[dx,dy], pitch, crouch, plate }
  update(c, dt, cam, aspect) {
    const S = this, k = this.k; if (!this.w) return; this.t += dt; this.shot += dt;
    this.cam.aspect = aspect; this.cam.fov = aspect < 1 ? 68 : 52; const p = POSE[this.wk], a = S.ads = c.ads, w = WEAPONS[this.wk];
    this.cam.fov = lerp(aspect < 1 ? 78 : 58, w.scope ? 40 : 40, a); this.cam.updateProjectionMatrix();
    S.run = damp(S.run, c.sprint ? 1 : 0, 9, dt); S.eq = Math.min(1, S.eq + dt / .38); S.air = damp(S.air, c.ground ? 0 : 1, 9, dt); S.slide = damp(S.slide, c.slide ? 1 : 0, 9, dt); S.plate = damp(S.plate, c.plate ? 1 : 0, 9, dt);
    S.sway.x = damp(S.sway.x, clamp(c.look[0] * 4, -.09, .09), 9, dt); S.sway.y = damp(S.sway.y, clamp(c.look[1] * 4, -.07, .07), 9, dt);
    if (c.speed > .3 && c.ground) S.bob += dt * (3.6 + c.speed * 1.15);
    // molle del rinculo
    for (const [x, v, s, d] of [['z', 'vz', 260, 22], ['p', 'vp', 230, 19], ['y', 'vy', 200, 17], ['r', 'vr', 180, 15]]) { const n = Math.min(3, Math.ceil(dt / .008)); for (let i = 0; i < n; i++) { const h = dt / n; k[v] += (-s * k[x] - d * k[v]) * h; k[x] += k[v] * h; } }
    const g = this.gun, st = this.w.userData.sock.sight, mv = clamp(c.speed / 6, 0, 1) * (c.ground ? 1 : .2), h = 1 - a * .92, r = S.run * (1 - a), e = 1 - (1 - S.eq) ** 3, b = S.bob;
    const nar = aspect < 1 ? .62 : 1;
    g.position.set(p.hip[0] * nar, p.hip[1], p.hip[2]); const ax = -st.x, ay = -st.y, az = -p.eye - st.z; g.position.lerp(_a.set(ax, ay, az), ss(0, 1, a));
    g.position.x += Math.sin(b) * .011 * mv * h - S.sway.x * .10 * h; g.position.y += -Math.abs(Math.cos(b)) * .013 * mv * h + Math.sin(S.t * 1.6) * .0016 * h + S.sway.y * .07 * h - S.air * .012 * h; g.position.z += k.z * .050 * lerp(1, .7, a);
    ypr(g.quaternion, .045 * h + S.sway.x * lerp(.9, .25, a) + k.y * .010 * h, S.sway.y * lerp(.6, .2, a) + k.p * .030 * lerp(1, .28, a) + Math.sin(S.t * 1.6 + .6) * .003 * h, S.sway.x * .8 * h + k.r * .011 * h + Math.sin(b) * .012 * mv * h);
    // corsa: arma di traverso sul petto; cambio arma: sale dal basso
    if (r > .01) { ypr(_q, this.wk === 'vespa' ? .25 : .80, this.wk === 'vespa' ? .35 : -.18, this.wk === 'vespa' ? .1 : .42); _q2.identity().slerp(_q, r); g.quaternion.multiply(_q2); g.position.x += r * (.005 + Math.sin(b) * .022); g.position.y += r * (.010 - Math.abs(Math.cos(b)) * .025); g.position.z += r * -.02; g.position.x += r * .03; }
    if (S.slide > .01) { ypr(_q, 0, 0, .35 * S.slide * h); g.quaternion.multiply(_q); }
    const low = Math.max(1 - e, S.plate); if (low > .001) { g.position.y -= low * .24; ypr(_q, low * .2, -low * .7, 0); g.quaternion.multiply(_q); }
    this.anim(dt, c);
    // nella corsa e nel cambio arma la presa resta: si muove tutto insieme
    this.handles();
    this.rig.position.copy(cam.position); this.rig.quaternion.copy(cam.quaternion); this.rig.updateMatrixWorld(true);
    this.cam.position.copy(cam.position); this.cam.quaternion.copy(cam.quaternion); this.cam.updateMatrixWorld();
    const f = this.flash; f.visible = this.shot < .045 && !(w.scope && a > .8); f.material.uniforms.a.value = f.visible ? 1 : 0; f.quaternion.copy(g.quaternion).invert();
    const rd = this.wk === 'falco' || this.wk === 'nibbio'; this.dot.visible = rd && a > .55; if (rd) { _a.copy(st).applyQuaternion(g.quaternion).add(g.position); this.dot.position.set(_a.x * .0, _a.y * 0, -1).add(_b.set(k.y * .0006, k.p * .0012, 0)); this.dot.material.uniforms.a.value = ss(.55, .9, a); }
  }
  // ricarica e parti mobili; la mano sinistra si stacca, prende il caricatore, torna
  anim(dt, c) {
    const part = this.w.userData.part, wk = this.wk, at = (n, x, y, z) => { const o = part[n]; if (o) o.position.copy(o.userData.home).add(_a.set(x, y, z)); };
    const fire = this.shot < .12 ? Math.sin(Math.min(1, this.shot / .09) * Math.PI) : 0; this.L = _off.set(0, 0, 0); this.Lr = 0; this.Rr = 0; this.Rm = null; this.tilt = null;
    let mg = 0, bolt = 0, off = 0; const g = this.gun;
    if (this.rel >= 0) {
      this.rel += dt / this.relT; const t = this.rel; if (t >= 1) this.rel = -1;
      if (wk === 'toro') { const w = Math.sin(clamp(t, 0, 1) * Math.PI); ypr(_q, .12, .10, -.55 * clamp(c.shells ? 1 : w, 0, 1)); g.quaternion.multiply(_q); this.L.set(.0, -.05 - w * .10, .16 + w * .05); this.Lr = .5; }
      else {
        const o = ss(0, .14, t) * (1 - ss(.86, 1, t)); ypr(_q, .18 * o, .22 * o, (wk === 'vespa' ? -.28 : -.42) * o); g.quaternion.multiply(_q); g.position.y += .02 * o;
        const m = this.w.userData.part.mag, home = m ? m.userData.home : _b.set(0, -.1, 0); const G = M.grips[wk].L.pos;
        const toMag = ss(.06, .20, t) * (1 - ss(.66, .80, t)), out = ss(.22, .38, t) * (1 - ss(.48, .62, t)); mg = out;
        this.L.set((home.x - .045 - G[0]) * toMag, (home.y - .085 - G[1]) * toMag - out * .24, (home.z + .055 - G[2]) * toMag + out * .06); this.Lr = toMag;
        if (wk !== 'lince') { const q = ss(.80, .86, t) * (1 - ss(.90, .94, t)); bolt = q; if (wk !== 'vespa') { const bh = part.bolt ? part.bolt.userData.home : home; const k2 = ss(.74, .82, t) * (1 - ss(.92, 1, t)); this.L.lerp(_a.set(bh.x - .06 - G[0], bh.y - .03 - G[1], bh.z + .02 - G[2] + q * .05), k2); } } else off = ss(.74, .82, t) * (1 - ss(.92, .99, t));
      }
    }
    at('mag', 0, -mg * .30, mg * .03); if (part.mag) part.mag.visible = !(mg > .93);
    at('trigger', 0, 0, fire * .003);
    if (wk === 'vespa') at('slide', 0, 0, Math.max(fire * .034, bolt * .034)); else if (wk === 'falco' || wk === 'nibbio') at('bolt', 0, 0, Math.max(fire * .045, bolt * .06));
    if (wk === 'toro') { const t = clamp((this.shot - .16) / .42, 0, 1), q = Math.sin(t * Math.PI) ** 1.4; at('pump', 0, 0, q * .085); if (part.bolt) at('bolt', 0, 0, q * .06); this.L.z += q * .085; if (t > 0 && t < 1) { ypr(_q, 0, q * .06, q * .05); g.quaternion.multiply(_q); } }
    if (wk === 'lince') {
      let t = clamp((this.shot - .28) / .72, 0, 1); if (off > 0) t = this.rel < .87 ? .5 * off : .5; const up = ss(0, .22, t) * (1 - ss(.78, 1, t)), bk = ss(.24, .48, t) * (1 - ss(.52, .76, t)); const o = part.bolt; if (o) { o.position.copy(o.userData.home); o.position.z += bk * .075; o.rotation.z = up * .9; }
      const m = ss(0, .10, t) * (1 - ss(.90, 1, t)); if (m > 0 && t < 1) { this.Rm = m; this.Rp = _rp.set(.092, -.048 + up * .045, .128 + bk * .075); ypr(_q, 0, m * .05, m * .10); g.quaternion.multiply(_q); }
    }
  }
  handles() {
    const g = this.gun, G = M.grips[this.wk], B = this.B;
    for (const s of ['R', 'L']) {
      const h = G[s], H = this.H[s], Q = this.HQ[s], k = s === 'R' ? 1 : -1; H.fromArray(h.pos); Q.fromArray(h.hand);
      if (s === 'L') { H.add(this.L); if (this.Lr) { ypr(_q, 0, 0, 0); } } else if (this.Rm) { H.lerp(this.Rp, this.Rm); ypr(_q, .35 * this.Rm, 0, -.5 * this.Rm); Q.multiply(_q); }
      H.applyQuaternion(g.quaternion).add(g.position); Q.premultiply(g.quaternion);
      // il gomito sta dove il polso e' quasi dritto; la spalla e' fuori campo e segue
      const u = _a.copy(D0[s].fore).applyQuaternion(Q), d = _d; d.copy(u).negate(); const pis = this.wk === 'vespa'; _b.set(k * .30, pis ? -.95 : -.62, pis ? .50 : .72).normalize(); d.lerp(_b, pis ? .62 : .52).normalize();
      const E = _e.copy(H).addScaledVector(d, LEN.fore), Sx = _f.set(k * .24, pis ? -.62 : -.36, .20).sub(E).normalize().multiplyScalar(LEN.arm).add(E), q = this.QA;
      // gomito a cerniera vera, torsione del polso spalmata lungo l'avambraccio
      _c.subVectors(H, Sx).normalize(); _n.subVectors(E, Sx); _n.addScaledVector(_c, -_n.dot(_c)); if (_n.lengthSq() < 1e-6) _n.set(k * .3, -1, 0); _n.normalize().cross(_c);
      q['hand' + s].copy(Q); hinge(s, 'arm', Sx, E, _n, q['arm' + s]); hinge(s, 'fore', E, H, _n, q['fore' + s]); q['clav' + s].identity(); armHelp(q, s, Sx, E, H);
      for (const [n, p] of [['shl', Sx], ['armT', Sx], ['armM', Sx], ['arm', Sx], ['elb', E], ['fore', E], ['foreM', E], ['foreT', E], ['hand', H]]) { B[n + s].position.copy(p); B[n + s].quaternion.copy(q[n + s]); }
      this['wr' + s] = u.angleTo(_c.subVectors(H, E)) * 57.3;
    }
  }
  light(up, dn, sun) { for (const m of [this.mat, this.w && this.w.userData.mats.body, this.w && this.w.userData.mats.glass]) if (m) { m.uniforms.uUp.value.copy(up); m.uniforms.uDn.value.copy(dn); m.uniforms.uSun.value = sun; } }
  muzzle(o) { return o.copy(this.w.userData.sock.muzzle).applyMatrix4(this.gun.matrixWorld); }
}
const _a = v3(), _b = v3(), _c = v3(), _d = v3(), _e = v3(), _f = v3(), _q = qt(), _q2 = qt(), _off = v3(), _rp = v3(), _n = v3();
