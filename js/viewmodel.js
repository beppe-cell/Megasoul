// Prima persona: arma e braccia. Le mani sono figlie dell'arma, quindi la presa non si scolla mai; gomiti e spalle seguono.
import * as THREE from 'three';
import { M, weaponMesh, loadWeapon, closeWeapon, persona, lasciaPersona } from './models.js';
import { litMaterial, U, LUCE } from './gfx.js';
import { aimFrom, armHelp, hinge, damp, clamp, lerp, ss, molla, spinta, D0, LEN } from './pose.js';
import { WEAPONS } from './weapons.js';
import { divisa, vernice, verniceDi, Pendolo, PERSONAGGI } from './skin.js';
import { SKINS } from './soldier.js';

const v3 = () => new THREE.Vector3(), qt = () => new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1);
const eu = new THREE.Euler(), ypr = (q, y, p, r = 0) => q.setFromEuler(eu.set(p, y, r, 'YXZ'));
const F = ['thb', 'idx', 'mid', 'rng', 'pin'], RAD = Math.PI / 180;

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
    this.pend = new Pendolo(true); this.cache = {}; this.wk = null; this.sway = new THREE.Vector2(); this.ads = 0; this.t = 0; this.run = 0; this.eq = 0; this.k = { z: 0, p: 0, y: 0, r: 0, vz: 0, vp: 0, vy: 0, vr: 0 }; this.kw = 36; this.heat = 0; this.lato = 1; this.fl = 0; this.rel = -1; this.air = 0; this.land = 0; this.bob = 0; this.shot = 9; this.plate = 0; this.slide = 0; this.wall = 0; this.Lq = qt(); this.L = v3(); this.giro = 0; this.giroV = 0; this.uso = []; this.via = 0;
    this.QA = {}; for (const s of ['R', 'L']) for (const n of ['clav', 'shl', 'armT', 'armM', 'arm', 'elb', 'fore', 'foreM', 'foreT', 'hand']) this.QA[n + s] = qt();
    this.H = { R: v3(), L: v3() }; this.HQ = { R: qt(), L: qt() };
    // vampata: stella vista di fronte e due lingue incrociate lungo la canna, stesso materiale
    const g = new THREE.PlaneGeometry(1, 1); this.flash = new THREE.Group(); this.fm = new THREE.ShaderMaterial({ ...LUCE, side: THREE.DoubleSide, uniforms: { uAl: U.uAl, a: { value: 0 }, s: { value: 0 }, n: { value: 5 } },
      vertexShader: 'attribute float jet; varying vec2 v; varying float j; void main() { j = jet; v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float a, s, n, uAl; varying vec2 v; varying float j;
        float h(float x) { return fract(sin(x * 91.7 + s * 13.1) * 43758.5); } float ns(float x) { float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h(i), h(i + 1.0), f); }
        void main() {
          float k, q;
          if (j < .5) { float r = length(v), t = atan(v.y, v.x); float lob = pow(abs(cos(t * n * .5 + s)), 2.5), f = (.30 + .62 * lob) * (.62 + .5 * ns(t * 4.0 + 20.0)); k = max(0.0, 1.0 - r / f); q = exp(-r * r * 26.0); }
          else { float x = v.x * .5 + .5, y = abs(v.y), w = (.16 + .5 * sin(min(1.0, x * 1.5) * 3.14159)) * (1.0 - x) * (.7 + .6 * ns(x * 7.0 + s)); k = max(0.0, 1.0 - y / max(w, .001)) * smoothstep(1.0, .55, x + .25 * ns(x * 11.0)); q = k * k * (1.0 - x) * .8; }
          vec3 c = vec3(1.0, .36, .07) * k * 1.3 + vec3(1.0, .74, .34) * k * k * 1.6 + vec3(1.0, .95, .82) * q * 2.4; c *= a; gl_FragColor = vec4(c, uAl * clamp(max(c.r, c.g) * .8, 0.0, .9)); }` });
    const jt = (geo, v) => geo.setAttribute('jet', new THREE.BufferAttribute(new Float32Array(4).fill(v), 1)); this.star = new THREE.Mesh(jt(g.clone(), 0), this.fm); this.flash.add(this.star); this.jets = [0, 1].map((i) => { const m = new THREE.Mesh(jt(g.clone().translate(.5, 0, 0).rotateX(i * Math.PI / 2).rotateY(Math.PI / 2), 1), this.fm); this.flash.add(m); return m; });
    for (const m of this.flash.children) m.renderOrder = 9; this.flash.visible = false; this.gun.add(this.flash);
    this.dot = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: LUCE.blending, blendSrc: LUCE.blendSrc, blendDst: LUCE.blendDst, blendSrcAlpha: LUCE.blendSrcAlpha, blendDstAlpha: LUCE.blendDstAlpha, uniforms: { a: { value: 0 }, uAl: U.uAl },
      vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float a, uAl; varying vec2 v; void main() { float r = length(v); float k = (1.0 - smoothstep(.12, .22, r)) + pow(max(0.0, 1.0 - r), 3.0) * .5; gl_FragColor = vec4(vec3(1.0, .10, .05) * k * a, uAl * min(k * a, 1.0) * .35); }' }));
    this.dot.scale.setScalar(.030); this.dot.renderOrder = 8; this.rig.add(this.dot);
  }
  // maniche, vernici e ciondolo di chi gioca
  vesti(e) { this.e = e; divisa(this.mat, e.s); this.mat.uniforms.uSkin.value.set(...SKINS[e.c % SKINS.length]); for (const k in this.cache) vernice(this.cache[k].userData.mats.body, verniceDi(e, k)); this.figura(PERSONAGGI[e.u] && PERSONAGGI[e.u].m ? e.u : null); }
  // braccia del personaggio al posto di quelle del soldato; finche' il file non arriva restano le altre
  figura(id) {
    if (id === this.pid) return; this.pid = id; const togli = () => { const v = this.per; if (!v) return; this.per = null; this.arms.geometry = M.arms.geos[0]; this.arms.material = this.mat; this.matP.dispose(); this.matP = null; v.n--; lasciaPersona(v); }; if (!id) { togli(); return; }
    const prova = (n) => persona(id, true).then((p) => { if (this.pid !== id) return; togli(); p.n++; this.per = p; this.arms.geometry = p.geos[0]; this.arms.material = this.matP = litMaterial({ ...p.maps, persona: true, fp: true }); }).catch(() => { if (n < 5 && this.pid === id) setTimeout(() => prova(n + 1), 900); }); prova(0);
  }
  // l'arma si apre quando va in mano; finche' il modello non e' pronto le mani restano fuori campo
  set(k) {
    if (this.wk === k) return; if (this.w) this.w.visible = false; this.wk = k; this.eq = 0; this.rel = -1; this.via = 0; this.w = null; this.arms.visible = false; if (!k) return;
    if (M.w[k]) this.monta(k); else { const prova = (n) => loadWeapon(k).then(() => { if (this.wk === k && !this.w) this.monta(k); }).catch(() => { if (n < 6 && this.wk === k) setTimeout(() => prova(n + 1), 700); }); prova(0); }
  }
  monta(k) {
    if (!this.cache[k]) { this.cache[k] = weaponMesh(k, true); this.gun.add(this.cache[k]); vernice(this.cache[k].userData.mats.body, verniceDi(this.e, k)); }
    this.uso = [k, ...this.uso.filter((x) => x !== k)]; while (this.uso.length > 4) { const v = this.uso.pop(); this.gun.remove(this.cache[v]); delete this.cache[v]; closeWeapon(v); }
    this.w = this.cache[k]; this.w.visible = this.arms.visible = true; this.eq = 0; this.giro = this.giroV = 0; const G = M.grips[k]; this.pend.monta(this.e ? this.e.k : null, k, this.w);
    for (const s of ['R', 'L']) for (const f of F) for (let i = 1; i < 4; i++) this.B[f + i + s].quaternion.fromArray(G[s][f + i]);
    const m = this.w.userData.sock.muzzle; this.flash.position.copy(m); this.flash.position.z -= .05;
  }
  fire(k) {
    const f = WEAPONS[this.wk].feel, q = this.k, c = () => Math.random() - .5, w = this.kw = f.w; this.shot = 0; this.heat = Math.min(1, this.heat + f.p * .07); this.lato = -this.lato;
    q.vz += spinta(f.z * (.9 + Math.random() * .2), w); q.vp += spinta(f.p * RAD * (.85 + Math.random() * .3), w); q.vy += spinta(f.p * RAD * .45 * c(), w); q.vr += spinta(f.r * RAD * (this.lato * .55 + c() * .8), w);
    const W = WEAPONS[this.wk], S = W.vamp; this.giroV += Math.PI / 3; const j = .8 + Math.random() * .45, a = this.ads > .6 ? .6 : 1; this.fl = W.quiet ? 0 : 1; this.fm.uniforms.s.value = Math.random() * 9; this.fm.uniforms.n.value = S[2];
    this.star.scale.setScalar(S[0] * j * a); for (const m of this.jets) m.scale.set(S[1] * .55 * j * a, S[1] * .55 * j * a, S[1] * j);
  }
  reload(t) { this.rel = 0; this.relT = t; this.via = 0; }
  // c: { ads 0..1, sprint, speed, ground, look:[dx,dy], pitch, crouch, plate, n colpi nel caricatore }
  update(c, dt, cam, aspect) {
    const S = this, k = this.k; if (!this.w) return; this.t += dt; this.shot += dt;
    this.cam.aspect = aspect; this.cam.fov = aspect < 1 ? 68 : 52; const w = WEAPONS[this.wk], p = w.fp, a = S.ads = c.ads;
    this.cam.fov = lerp(aspect < 1 ? 78 : 58, w.scope ? 40 : 40, a); this.cam.updateProjectionMatrix();
    S.run = damp(S.run, c.sprint ? 1 : 0, 9, dt); S.eq = Math.min(1, S.eq + dt / .38); S.air = damp(S.air, c.ground ? 0 : 1, 9, dt); S.slide = damp(S.slide, c.slide ? 1 : 0, 9, dt); S.plate = damp(S.plate, c.plate ? 1 : 0, 9, dt);
    S.sway.x = damp(S.sway.x, clamp(c.look[0] * 4, -.09, .09), 9, dt); S.sway.y = damp(S.sway.y, clamp(c.look[1] * 4, -.07, .07), 9, dt);
    if (c.speed > .3 && c.ground) S.bob += dt * (3.6 + c.speed * 1.15);
    // molle del rinculo
    molla(k, ['z', 'p', 'y', 'r'], this.kw, dt); S.heat = damp(S.heat, 0, 3.5, dt); const kp = k.p * lerp(1, .30, a), tr = S.heat * Math.min(1, S.shot < .2 ? 1 : 0);
    const g = this.gun, st = this.w.userData.sock.sight, mv = clamp(c.speed / 6, 0, 1) * (c.ground ? 1 : .2), h = 1 - a * .92, r = S.run * (1 - a), e = 1 - (1 - S.eq) ** 3, b = S.bob;
    const nar = aspect < 1 ? .62 : 1;
    g.position.set(p[0] * nar, p[1], p[2]); const ax = -st.x, ay = -st.y, az = -p[3] - st.z; g.position.lerp(_a.set(ax, ay, az), ss(0, 1, a));
    g.position.x += Math.sin(b) * .011 * mv * h - S.sway.x * .10 * h; g.position.y += -Math.abs(Math.cos(b)) * .013 * mv * h + Math.sin(S.t * 1.6) * .0016 * h + S.sway.y * .07 * h - S.air * .012 * h; g.position.z += k.z * lerp(1, .62, a); g.position.y += kp * .045 + Math.sin(S.t * 83) * .0011 * tr * lerp(1, .4, a); g.position.x += Math.sin(S.t * 67 + 1) * .0011 * tr * lerp(1, .4, a);
    ypr(g.quaternion, .045 * h + S.sway.x * lerp(.9, .25, a) + k.y * lerp(1, .22, a), S.sway.y * lerp(.6, .2, a) + kp + Math.sin(S.t * 1.6 + .6) * .003 * h, S.sway.x * .8 * h + k.r * lerp(1, .35, a) + Math.sin(b) * .012 * mv * h);
    // corsa: arma di traverso sul petto; cambio arma: sale dal basso
    if (r > .01) { ypr(_q, w.pistol ? .25 : .80, w.pistol ? .35 : -.18, w.pistol ? .1 : .42); _q2.identity().slerp(_q, r); g.quaternion.multiply(_q2); g.position.x += r * (.005 + Math.sin(b) * .022); g.position.y += r * (.010 - Math.abs(Math.cos(b)) * .025); g.position.z += r * -.02; g.position.x += r * .03; }
    if (S.slide > .01) { ypr(_q, 0, 0, .35 * S.slide * h); g.quaternion.multiply(_q); }
    // al riparo l'arma sta alta contro il petto, pronta a scendere in mira
    S.mu = damp(S.mu || 0, c.riparo ? 1 : 0, c.riparo ? 9 : 16, dt); if (S.mu > .01) { const u = S.mu * (1 - a); ypr(_q, (w.pistol ? .10 : .30) * u, .62 * u, (w.pistol ? .05 : .30) * u); g.quaternion.multiply(_q); g.position.y -= .045 * u; g.position.z += .05 * u; }
    const low = Math.max(1 - e, S.plate); if (low > .001) { g.position.y -= low * .24; ypr(_q, low * .2, -low * .7, 0); g.quaternion.multiply(_q); }
    this.anim(dt, c);
    // nella corsa e nel cambio arma la presa resta: si muove tutto insieme
    this.handles();
    this.rig.position.copy(cam.position); this.rig.quaternion.copy(cam.quaternion); this.rig.updateMatrixWorld(true); this.pend.muovi(dt);
    this.cam.position.copy(cam.position); this.cam.quaternion.copy(cam.quaternion); this.cam.updateMatrixWorld();
    const f = this.flash; f.visible = this.fl > .05 && !(w.scope && a > .8); this.fm.uniforms.a.value = this.fl * this.fl; this.star.quaternion.copy(g.quaternion).invert(); f.scale.setScalar(1.25 - this.fl * .25); this.fl = Math.max(0, this.fl - dt / .055);
    const rd = w.dot; this.dot.visible = rd && a > .55; if (rd) { _a.copy(st).applyQuaternion(g.quaternion).add(g.position); this.dot.position.set(_a.x * .0, _a.y * 0, -1).add(_b.set(-k.y * .11, kp * .5, 0)); this.dot.material.uniforms.a.value = ss(.55, .9, a); }
  }
  // ricarica e parti mobili; la mano sinistra si stacca, prende il caricatore, torna
  anim(dt, c) {
    const part = this.w.userData.part, wk = this.wk, w = WEAPONS[wk], at = (n, x, y, z) => { const o = part[n]; if (o) o.position.copy(o.userData.home).add(_a.set(x, y, z)); };
    const Tf = wk === 'nibbio' ? .052 : w.auto ? .064 : .075, fire = this.shot < Tf ? Math.sin(this.shot / Tf * Math.PI) : 0; this.L.set(0, 0, 0); this.Lq.identity(); this.Rm = null;
    let mg = 0, bolt = 0, off = 0; const g = this.gun, G = M.grips[wk].L.pos;
    if (this.rel >= 0) { this.rel += dt / this.relT; if (this.rel >= 1) this.rel = -1; } const t = this.rel;
    if (w.mech === 'open') this.apre(t, part, w, c, G); else if (w.mech === 'cyl') this.tamburo(t, part, dt, G);
    else if (t >= 0) {
      if (w.mech === 'shell') { const k = Math.sin(t * Math.PI); ypr(_q, .12, .10, -.55 * clamp(c.shells ? 1 : k, 0, 1)); g.quaternion.multiply(_q); this.L.set(.0, -.05 - k * .10, .16 + k * .05); }
      else {
        const belt = w.mech === 'belt', o = ss(0, .14, t) * (1 - ss(.86, 1, t)); ypr(_q, .18 * o, .22 * o, (w.pistol ? -.28 : belt ? -.30 : -.42) * o); g.quaternion.multiply(_q); g.position.y += .02 * o;
        const m = part.mag, home = m ? m.userData.mid : _b.set(0, -.1, 0), mw = w.mw || 0;
        if (home.z > .10) { ypr(_q, .10 * o, .30 * o, -.34 * o); g.quaternion.multiply(_q); g.position.x -= .03 * o; g.position.y += .055 * o; g.position.z -= .13 * o; } // caricatore dietro l'impugnatura: l'arma sale davanti agli occhi
        // tempi: con il nastro prima si alza il coperchio, alla fine lo si richiude
        const [a0, a1, b0, b1, c0, c1, d0, d1] = belt ? [.17, .23, .25, .35, .46, .57, .60, .66] : [.06, .20, .22, .38, .48, .62, .66, .80];
        const toMag = ss(a0, a1, t) * (1 - ss(d0, d1, t)), out = ss(b0, b1, t) * (1 - ss(c0, c1, t)); mg = out;
        this.L.set((home.x - .045 - mw - G[0]) * toMag, (home.y - .085 - G[1]) * toMag - out * .24, (home.z + .055 - G[2]) * toMag + out * .06);
        if (belt) {
          const cv = part.cover, up = ss(.10, .18, t) * (1 - ss(.68, .75, t)), h = cv.userData.home, L = .11; cv.rotation.x = -1.15 * up;
          const on = ss(.02, .09, t) * (1 - ss(.17, .23, t)) + ss(.61, .67, t) * (1 - ss(.76, .86, t)), A = Math.min(.50, 1.15 * up + .10); this.L.lerp(_a.set(-.078 - G[0], h.y + .004 + Math.sin(A) * L - G[1], h.z + Math.cos(A) * L + .030 - G[2]), on);
        }
        const chR = w.chR || (belt ? [.094, -.040, -.022] : null);
        if (chR) { const [e0, e1, e2, e3] = belt ? [.76, .82, .93, 1] : [.72, .80, .92, 1], k = ss(e0, e1, t) * (1 - ss(e2, e3, t)); bolt = ss(e1, e1 + .05, t) * (1 - ss(e2 - .05, e2 - .02, t)); if (k > 0) { this.Rm = k; this.Rp = _rp.set(chR[0], chR[1], chR[2] + bolt * .05); } }
        else if (w.mech === 'lever') off = ss(.74, .82, t) * (1 - ss(.92, .99, t));
        else { const q = bolt = ss(.80, .86, t) * (1 - ss(.90, .94, t)); if (!w.pistol) { const bh = part.bolt ? part.bolt.userData.mid : home, k2 = ss(.74, .82, t) * (1 - ss(.92, 1, t)), h = w.ch; this.L.lerp(h ? _a.set(h[0] - .050 - G[0], h[1] - .035 - G[1], h[2] + .045 - G[2] + q * .05) : _a.set(bh.x - .06 - G[0], bh.y - .03 - G[1], bh.z + .02 - G[2] + q * .05), k2); } }
      }
    } else if (w.mech === 'belt') part.cover.rotation.x = 0;
    if (w.mech === 'belt') { const j = this.shot < .1 ? Math.sin(this.shot * 190) * (1 - this.shot * 10) : 0; at('mag', j * .0012, -mg * .30 + j * .0010, mg * .03); if (t < 0) part.cover.rotation.x = -Math.abs(j) * .008; }
    else at('mag', 0, -mg * .30, mg * .03);
    if (part.mag) part.mag.visible = !(mg > .93);
    at('trigger', 0, 0, fire * .003);
    if (part.slide) at('slide', 0, 0, Math.max(fire * .034, bolt * .034)); else if (w.mech === 'mag' || w.mech === 'belt') at('bolt', 0, 0, Math.max(fire * .045, bolt * .06));
    if (w.mech === 'shell') { const t = clamp((this.shot - .16) / .42, 0, 1), q = Math.sin(t * Math.PI) ** 1.4; at('pump', 0, 0, q * .085); if (part.bolt) at('bolt', 0, 0, q * .06); this.L.z += q * .085; if (t > 0 && t < 1) { ypr(_q, 0, q * .06, q * .05); g.quaternion.multiply(_q); } }
    if (w.mech === 'lever') {
      let t = clamp((this.shot - .28) / .72, 0, 1); if (off > 0) t = this.rel < .87 ? .5 * off : .5; const up = ss(0, .22, t) * (1 - ss(.78, 1, t)), bk = ss(.24, .48, t) * (1 - ss(.52, .76, t)); const o = part.bolt; if (o) { o.position.copy(o.userData.home); o.position.z += bk * .075; o.rotation.z = up * .9; }
      const m = ss(0, .10, t) * (1 - ss(.90, 1, t)); if (m > 0 && t < 1) { this.Rm = m; this.Rp = _rp.set(.092, -.048 + up * .045, .128 + bk * .075); ypr(_q, 0, m * .05, m * .10); g.quaternion.multiply(_q); }
    }
  }
  // canne che si aprono sulla cerniera: fuori i vuoti, dentro i nuovi, si richiude. La sinistra accompagna l'astina, poi va in tasca e torna con le cartucce.
  apre(t, part, w, c, G) {
    const B = part.barrel, S = part.shells, h = B.userData.home, g = this.gun, on = t >= 0, A = on ? .60 * ss(.07, .20, t) * (1 - ss(.80, .90, t)) : 0; B.rotation.x = -A; S.rotation.x = -A;
    if (part.hammer) part.hammer.rotation.x = -(on ? ss(.30, .20, t) : c.n > 0 ? 0 : ss(0, .03, this.shot)) * .55;
    if (!on) { S.position.copy(h); S.visible = true; return; }
    const o = ss(0, .13, t) * (1 - ss(.88, 1, t)); ypr(_q, .16 * o, .26 * o, -.34 * o); g.quaternion.multiply(_q); g.position.y += .030 * o; g.position.z += .02 * o;
    const sn = Math.sin(A), cs = Math.cos(A), giu = _e.set(-.10, -.26, .16);   // giu': dove sta la tasca
    // cartucce: scivolano indietro lungo la canna e cadono, poi tornano con la mano
    const fuori = ss(.22, .30, t), mano = 1 - ss(.44, .60, t), ins = t < .36 ? fuori * .10 : .085 * (1 - ss(.60, .70, t)); S.visible = t < .31 || t > .42;
    S.position.copy(h); S.position.y += sn * ins; S.position.z += cs * ins; if (t > .36) S.position.addScaledVector(giu, mano);
    if (t > .30 && !this.via) this.via = 1;
    // la mano segue l'astina mentre gira
    const y = G[1] - h.y, z = G[2] - h.z; _b.set(0, y * cs + z * sn + h.y - G[1], -y * sn + z * cs + h.z - G[2]); this.Lq.setFromAxisAngle(_x, -A);
    const k = ss(.24, .36, t) * (1 - ss(.72, .80, t)), bx = _c.set(-.058, S.position.y - h.y + (1 - cs) * h.y - sn * h.z - .030, S.position.z + sn * h.y - cs * h.z + .095); bx.sub(_d.fromArray(G)); if (t <= .42) bx.lerp(_d.copy(giu).add(_f.set(-.04, 0, .06)).sub(_a.fromArray(G)), ss(.30, .42, t));
    this.L.copy(_b).lerp(bx, k); this.Lq.slerp(_q2.identity(), k);
  }
  // tamburo: esce a sinistra sul suo braccio, l'asta spinge fuori i bossoli, entrano sei colpi, si richiude; a ogni sparo gira di un sesto
  tamburo(t, part, dt, G) {
    const C = part.cyl, S = part.shells, K = part.crane, on = t >= 0, g = this.gun, s = on ? ss(.10, .20, t) * (1 - ss(.78, .85, t)) : 0, A = s * 1.72, k = K.userData.home, h = C.userData.home, dx = h.x - k.x, dy = h.y - k.y, sn = Math.sin(A), cs = Math.cos(A);
    const q = clamp((this.shot - .05) / .17, 0, 1); if (q > 0 && this.giro < this.giroV) this.giro = Math.max(this.giro, this.giroV - Math.PI / 3 * (1 - ss(0, 1, q))); K.rotation.z = A;
    C.position.set(k.x + dx * cs - dy * sn - s * .004, k.y + dx * sn + dy * cs, h.z); C.rotation.z = A + this.giro; S.rotation.z = C.rotation.z;
    part.hammer.rotation.x = on ? 0 : -.42 * ss(0, .015, this.shot) * (1 - ss(.06, .22, this.shot));
    if (!on) { S.position.copy(C.position); S.visible = true; return; }
    const o = ss(0, .12, t) * (1 - ss(.86, 1, t)); ypr(_q, .10 * o, .46 * o, -.30 * o); g.quaternion.multiply(_q); g.position.y += .045 * o; g.position.x -= .03 * o; g.position.z -= .03 * o;
    const spinge = ss(.27, .33, t) * (1 - ss(.36, .42, t)), cade = ss(.32, .40, t), mano = 1 - ss(.50, .62, t), giu = _e.set(-.10, -.24, .12), ins = t < .44 ? spinge * .022 + cade * .05 : .05 * (1 - ss(.62, .70, t)); S.visible = t < .39 || t > .47;
    S.position.copy(C.position); S.position.z += ins; if (t < .44) S.position.y -= cade * .05; else S.position.addScaledVector(giu, mano); if (t > .38 && !this.via) this.via = 1;
    // mano: spinge fuori il tamburo, batte sull'asta davanti, va in tasca, torna dietro con i colpi, richiude
    const p = C.position, a = _a.set(p.x - .055, p.y - .035, p.z + .060), b = _b.set(p.x - .035, p.y - .020, p.z - .115 + spinge * .022), e = _c.set(S.position.x - .048, S.position.y - .038, S.position.z + .100), f = _d.copy(giu).add(_f.set(-.04, 0, .06));
    a.lerp(b, ss(.20, .27, t)).lerp(f, ss(.37, .46, t)); if (t > .46) a.copy(e); if (t > .70) a.lerp(_b.set(p.x - .055, p.y - .035, p.z + .060), ss(.70, .77, t));
    this.L.copy(a).sub(_f.fromArray(G)).multiplyScalar(ss(.02, .11, t) * (1 - ss(.86, .97, t)));
  }
  handles() {
    const g = this.gun, G = M.grips[this.wk], B = this.B;
    for (const s of ['R', 'L']) {
      const h = G[s], H = this.H[s], Q = this.HQ[s], k = s === 'R' ? 1 : -1; H.fromArray(h.pos); Q.fromArray(h.hand);
      if (s === 'L') { H.add(this.L); Q.premultiply(this.Lq); } else if (this.Rm) { H.lerp(this.Rp, this.Rm); ypr(_q, .35 * this.Rm, 0, -.5 * this.Rm); Q.multiply(_q); }
      H.applyQuaternion(g.quaternion).add(g.position); Q.premultiply(g.quaternion);
      // il gomito sta dove il polso e' quasi dritto; la spalla e' fuori campo e segue
      const u = _a.copy(D0[s].fore).applyQuaternion(Q), d = _d; d.copy(u).negate(); const pis = WEAPONS[this.wk].pistol; _b.set(k * .30, pis ? -.95 : -.62, pis ? .50 : .72).normalize(); d.lerp(_b, pis ? .62 : .52).normalize();
      const E = _e.copy(H).addScaledVector(d, LEN.fore), Sx = _f.set(k * .24, pis ? -.62 : -.36, .20).sub(E).normalize().multiplyScalar(LEN.arm).add(E), q = this.QA;
      // gomito a cerniera vera, torsione del polso spalmata lungo l'avambraccio
      _c.subVectors(H, Sx).normalize(); _n.subVectors(E, Sx); _n.addScaledVector(_c, -_n.dot(_c)); if (_n.lengthSq() < 1e-6) _n.set(k * .3, -1, 0); _n.normalize().cross(_c);
      q['hand' + s].copy(Q); hinge(s, 'arm', Sx, E, _n, q['arm' + s]); hinge(s, 'fore', E, H, _n, q['fore' + s]); q['clav' + s].identity(); armHelp(q, s, Sx, E, H);
      for (const [n, p] of [['shl', Sx], ['armT', Sx], ['armM', Sx], ['arm', Sx], ['elb', E], ['fore', E], ['foreM', E], ['foreT', E], ['hand', H]]) { B[n + s].position.copy(p); B[n + s].quaternion.copy(q[n + s]); }
      this['wr' + s] = u.angleTo(_c.subVectors(H, E)) * 57.3;
    }
  }
  light(up, dn, sun) { for (const m of [this.mat, this.matP, this.pend.mat, this.w && this.w.userData.mats.body, this.w && this.w.userData.mats.glass]) if (m) { m.uniforms.uUp.value.copy(up); m.uniforms.uDn.value.copy(dn); m.uniforms.uSun.value = sun; } }
  muzzle(o) { return o.copy(this.w.userData.sock.muzzle).applyMatrix4(this.gun.matrixWorld); }
}
const _a = v3(), _b = v3(), _c = v3(), _d = v3(), _e = v3(), _f = v3(), _q = qt(), _q2 = qt(), _rp = v3(), _n = v3(), _x = new THREE.Vector3(1, 0, 0);
