// Effetti: traccianti, polvere e scintille, fori, bossoli, oggetti a terra, aereo, paracadute, muro della zona.
import * as THREE from 'three';
import { litMaterial, U, FINISH } from './gfx.js';
import { tpWeapon } from './models.js';
import { RARITY } from './weapons.js';

const v3 = () => new THREE.Vector3(), a = v3(), b = v3(), c = v3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), Zp = new THREE.Vector3(0, 0, 1), Yp = new THREE.Vector3(0, 1, 0), M4 = new THREE.Matrix4();

export class FX {
  constructor(scene, world) {
    this.scene = scene; this.w = world; this.g = new THREE.Group(); scene.add(this.g);
    // traccianti: strisce orientate verso l'occhio
    const T = this.T = 48; this.tr = []; const tg = new THREE.BufferGeometry(); this.tp = new Float32Array(T * 4 * 3); this.ta = new Float32Array(T * 4 * 2); const ti = [];
    for (let i = 0; i < T; i++) { ti.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); this.ta.set([0, -1, 0, 1, 1, -1, 1, 1], i * 8); }
    tg.setAttribute('position', new THREE.BufferAttribute(this.tp, 3).setUsage(THREE.DynamicDrawUsage)); tg.setAttribute('uv', new THREE.BufferAttribute(this.ta, 2)); tg.setIndex(ti);
    this.tm = new THREE.Mesh(tg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 v; void main() { float k = pow(max(0.0, 1.0 - abs(v.y)), 2.0) * v.x; gl_FragColor = vec4(vec3(1.0, .78, .42) * k, 1.0); }' })); this.tm.frustumCulled = false; this.tm.renderOrder = 20; this.g.add(this.tm);
    // particelle: un solo gruppo di punti
    const N = this.N = 360; this.pp = new Float32Array(N * 3); this.pc = new Float32Array(N * 4); this.ps = new Float32Array(N); this.pt = new Array(N).fill(null); this.pi = 0; const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.BufferAttribute(this.pp, 3).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('aC', new THREE.BufferAttribute(this.pc, 4).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('aS', new THREE.BufferAttribute(this.ps, 1).setUsage(THREE.DynamicDrawUsage));
    this.pm = new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uH: { value: 700 } }, vertexShader: 'attribute vec4 aC; attribute float aS; uniform float uH; varying vec4 c; void main() { c = aC; vec4 p = viewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = aS * uH * projectionMatrix[1][1] / max(.1, -p.z); }', fragmentShader: 'varying vec4 c; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = dot(p, p); if (r > 1.0) discard; float k = c.a > 1.5 ? 1.0 - r * .6 : (1.0 - r) * c.a; gl_FragColor = vec4(c.rgb, k); }' })); this.pm.frustumCulled = false; this.pm.renderOrder = 19; this.g.add(this.pm);
    // fori
    const D = this.D = 90; this.di = 0; this.dm = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 v; void main() { float r = length(v), t = atan(v.y, v.x); float e = .42 + .10 * sin(t * 5.0) + .07 * sin(t * 11.0 + 1.0); float k = 1.0 - smoothstep(.0, e, r), h = 1.0 - smoothstep(.12, .24, r); gl_FragColor = vec4(mix(vec3(.30, .28, .26), vec3(.02), h), max(k * .75, h)); }' }), D);
    this.dm.count = 0; this.dm.frustumCulled = false; this.dm.renderOrder = 6; this.g.add(this.dm);
    // ombra di contatto sotto i soldati: un disco morbido per ognuno, in un solo disegno
    this.cs = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
      vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 v; void main() { float k = 1.0 - dot(v, v); if (k <= 0.0) discard; gl_FragColor = vec4(.015, .015, .025, k * k * .66); }' }), 24);
    this.cs.count = 0; this.cs.frustumCulled = false; this.cs.renderOrder = 5; this.g.add(this.cs);
    // bossoli
    this.sh = []; const bg = new THREE.CylinderGeometry(.0032, .0032, .015, 6); this.smat = litMaterial({ color: 0xa8752c, roughness: .38, metalness: .9 }); for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(bg, this.smat); m.visible = false; m.userData = { v: v3(), w: v3(), t: 0 }; this.g.add(m); this.sh.push(m); } this.si = 0;
    this.items(); this.wall();
  }
  tracer(from, to) { const d = from.distanceTo(to); if (d < 3) return; if (this.tr.length >= this.T) this.tr.shift(); this.tr.push({ o: from.clone(), d: to.clone().sub(from).divideScalar(d), l: d, t: 0, v: Math.max(260, d / .35) }); }
  part(p, v, col, s, life, g = 0, a = .7, gr = 0) { const i = this.pi = (this.pi + 1) % this.N; this.pt[i] = { p: p.clone(), v: v.clone(), c: col, s, l: life, t: 0, g, a, gr }; }
  impact(p, n, surf, near) {
    const cl = { muro: [.62, .58, .52], legno: [.45, .32, .20], ferro: [.4, .4, .42], terra: [.32, .26, .18] }[surf] || [.5, .5, .5];
    const k = near ? 7 : 4; for (let i = 0; i < k; i++) { b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(2.2).addScaledVector(n, 1 + Math.random() * 2); this.part(p, b, cl, .02 + Math.random() * .03, .35 + Math.random() * .3, 5, .9); }
    b.copy(n).multiplyScalar(.7); this.part(p, b, cl, .10, .7, -.2, .38, .45); if (near) { b.copy(n).multiplyScalar(1.4); this.part(p, b, cl, .07, .5, 0, .35, .5); }
    if (surf === 'ferro') for (let i = 0; i < 6; i++) { b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(5).addScaledVector(n, 3); this.part(p, b, [2.2, 1.5, .6], .012, .22 + Math.random() * .15, 9, 2); }
    if (surf !== 'terra') { const i = this.di++ % this.D; q.setFromUnitVectors(Zp, n); a.copy(p).addScaledVector(n, .004); M4.compose(a, q, c.setScalar(.055 + Math.random() * .03)); this.dm.setMatrixAt(i, M4); this.dm.count = Math.min(this.D, this.di); this.dm.instanceMatrix.needsUpdate = true; }
  }
  // yaw e misure del disco: tondo in piedi, lungo per chi e' a terra
  contact(p, yaw, w, l) {
    const i = this.cs.count, h = this.w.height(p.x, p.z), e = .25; if (i >= 24) return;
    if (Math.abs(h - p.y) < .15) c.set(this.w.height(p.x - e, p.z) - this.w.height(p.x + e, p.z), 2 * e, this.w.height(p.x, p.z - e) - this.w.height(p.x, p.z + e)).normalize(); else c.copy(Yp);
    q.setFromUnitVectors(Zp, c); a.set(p.x, p.y, p.z).addScaledVector(c, .015); q2.setFromAxisAngle(Zp, yaw); q.multiply(q2);
    M4.compose(a, q, b.set(w, l, 1)); this.cs.setMatrixAt(i, M4); this.cs.count = i + 1; this.cs.instanceMatrix.needsUpdate = true;
  }
  hit(p, d, armor) { const cl = armor ? [.55, .75, 1.0] : [.55, .06, .04]; for (let i = 0; i < 7; i++) { b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(2.4).addScaledVector(d, armor ? -1.6 : 1.2); this.part(p, b, cl, armor ? .014 : .025, .25 + Math.random() * .2, 5, armor ? 2 : .8); } this.part(p, b.set(0, .2, 0), cl, .09, .35, 0, .35, .4); }
  dust(p, k = 1) { for (let i = 0; i < 6 * k; i++) { const t = Math.random() * 6.28; b.set(Math.cos(t), .4 + Math.random() * .4, Math.sin(t)).multiplyScalar(1.6); this.part(p, b, [.55, .50, .42], .18, .6 + Math.random() * .3, 0, .28, .6); } }
  casing(p, r) { const m = this.sh[this.si++ % this.sh.length], u = m.userData; m.visible = true; m.position.copy(p); u.v.copy(r).multiplyScalar(1.8 + Math.random() * .8); u.v.y += 1.6 + Math.random() * .6; u.w.set(Math.random() * 20, Math.random() * 20, 0); u.t = 1.3; }
  light(p) { if ((this.lt = (this.lt || 0) + 1) % 20) return; this.w.probe(p, a, b); this.smat.uniforms.uUp.value.copy(a); this.smat.uniforms.uDn.value.copy(b); }
  update(dt, cam) {
    const T = this.tr; for (let i = T.length - 1; i >= 0; i--) { T[i].t += dt; if (T[i].t * T[i].v - 9 > T[i].l) T.splice(i, 1); }
    for (let i = 0; i < this.T; i++) { const t = T[i], k = i * 12; if (!t) { this.tp.fill(0, k, k + 12); continue; } const h = Math.min(t.l, t.t * t.v), s = Math.max(0, h - 9 - t.v * .008); a.copy(t.o).addScaledVector(t.d, s); b.copy(t.o).addScaledVector(t.d, h); c.copy(b).sub(cam.position).cross(t.d).normalize(); const w = .010 + b.distanceTo(cam.position) * .0011, w0 = .010 + a.distanceTo(cam.position) * .0011; this.tp.set([a.x - c.x * w0, a.y - c.y * w0, a.z - c.z * w0, a.x + c.x * w0, a.y + c.y * w0, a.z + c.z * w0, b.x - c.x * w, b.y - c.y * w, b.z - c.z * w, b.x + c.x * w, b.y + c.y * w, b.z + c.z * w], k); }
    this.tm.geometry.attributes.position.needsUpdate = true; this.tm.visible = T.length > 0;
    let live = 0; for (let i = 0; i < this.N; i++) { const p = this.pt[i]; if (!p) { this.ps[i] = 0; continue; } p.t += dt; if (p.t > p.l) { this.pt[i] = null; this.ps[i] = 0; continue; } live++; p.v.y -= p.g * dt; const k = p.t / p.l; p.p.addScaledVector(p.v, dt); p.v.multiplyScalar(1 - 2.2 * dt); this.pp.set([p.p.x, p.p.y, p.p.z], i * 3); this.pc.set([p.c[0], p.c[1], p.c[2], p.a > 1.5 ? 2 : p.a * (1 - k)], i * 4); this.ps[i] = p.s + p.gr * k; }
    if (live || this.had) { for (const n of ['position', 'aC', 'aS']) this.pm.geometry.attributes[n].needsUpdate = true; } this.had = live; this.pm.visible = live > 0;
    for (const m of this.sh) if (m.visible) { const u = m.userData; u.t -= dt; if (u.t < 0) { m.visible = false; continue; } u.v.y -= 9.8 * dt; m.position.addScaledVector(u.v, dt); m.rotation.x += u.w.x * dt; m.rotation.z += u.w.y * dt; }
    this.wm.uniforms.uT.value += dt;
  }
  // --- oggetti a terra: solo i piu' vicini hanno un modello
  items() {
    this.it = new Map(); this.vis = new Map(); this.pool = {}; this.ig = new THREE.Group(); this.g.add(this.ig);
    const box = (w, h, d, x = 0, y = 0, z = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y, z);
    const merge = (l) => { const P = [], N = [], C = [], I = []; let o = 0; for (const [g, col] of l) { const p = g.attributes.position, n = g.attributes.normal, cl = new THREE.Color(col).convertSRGBToLinear(); for (let i = 0; i < p.count; i++) { P.push(p.getX(i), p.getY(i), p.getZ(i)); N.push(n.getX(i), n.getY(i), n.getZ(i)); C.push(cl.r, cl.g, cl.b, 1); } for (const i of g.index.array) I.push(i + o); o += p.count; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I); return g; };
    const can = (col, st) => merge([[box(.26, .15, .15, 0, .075), col], [box(.27, .035, .16, 0, .155), col], [box(.05, .02, .17, 0, .13), '#22262a'], [box(.14, .012, .02, 0, .185), '#22262a'], [box(.262, .05, .152, 0, .07), st]]);
    this.geo = { leggere: can('#4d5a3a', '#d9b23a'), medie: can('#4d5a3a', '#59b05a'), cartucce: can('#5b4634', '#c8452e'), pesanti: can('#3d464e', '#3d8fd0'),
      p: merge([[box(.25, .30, .025, 0, .16, 0), '#2f6f9e'], [box(.21, .26, .03, 0, .16, .002), '#3f8cc2'], [box(.10, .04, .034, 0, .25, .002), '#dfe9ef'], [box(.27, .02, .05, 0, .01), '#20272c']]) };
    this.ring = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  }
  setItems(l) { this.it.clear(); for (const i of l) this.it.set(i.id, i); this.itT = 0; }
  make(k) {
    const g = new THREE.Group(), mat = litMaterial({ vertexColors: true, roughness: .55, metalness: .1 }); let m;
    if (this.geo[k]) { m = new THREE.Mesh(this.geo[k], mat); if (k === 'p') { m.rotation.x = -1.2; m.position.y = .03; } } else { m = new THREE.Group(); const w = tpWeapon(k, mat); w.rotation.z = 1.45; w.position.y = .06; w.rotation.y = 0; m.add(w); m.scale.setScalar(1.12); }
    g.add(m); const r = new THREE.Mesh(this.ring, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color() }, uTime: U.uTime }, vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec2 v; uniform vec3 c; uniform float uTime; void main() { float r = length(v); float k = (1.0 - smoothstep(.72, 1.0, r)) * (.16 + .55 * smoothstep(.55, .9, r)) * (.75 + .25 * sin(uTime * 3.0)); gl_FragColor = vec4(c * k, 1.0); }' })); r.position.y = .02; r.renderOrder = 7; g.add(r);
    g.userData = { mat, r, k }; this.ig.add(g); return g;
  }
  showItems(p, dt) {
    this.itT -= dt; if (this.itT > 0) return; this.itT = .35;
    const l = []; for (const i of this.it.values()) { const d = (i.x - p.x) ** 2 + (i.y - p.y) ** 2 * 2 + (i.z - p.z) ** 2; if (d < 2000) l.push([d, i]); }
    l.sort((x, y) => x[0] - y[0]); l.length = Math.min(l.length, 34); const keep = new Set(l.map((x) => x[1].id));
    for (const [id, g] of this.vis) if (!keep.has(id) || !this.it.has(id)) { g.visible = false; (this.pool[g.userData.k] ||= []).push(g); this.vis.delete(id); }
    for (const [, i] of l) if (!this.vis.has(i.id)) {
      const k = i.t === 'p' ? 'p' : i.k, g = (this.pool[k] ||= []).pop() || this.make(k); g.visible = true; g.position.set(i.x, i.y + .015, i.z); g.rotation.y = i.a || 0; const u = g.userData;
      u.r.material.uniforms.c.value.set(i.t === 'w' ? RARITY[i.r].c : i.t === 'p' ? '#58b8ff' : '#cfd6c0'); u.r.scale.setScalar(i.t === 'w' ? 1.05 : .55);
      this.w.probe(a.set(i.x, i.y + .3, i.z), b, c); u.mat.uniforms.uUp.value.copy(b).addScalar(.06); u.mat.uniforms.uDn.value.copy(c).addScalar(.04); u.mat.uniforms.uSun.value = this.w.sunVis(a); this.vis.set(i.id, g);
    }
  }
  // --- muro della zona
  wall() {
    const g = new THREE.CylinderGeometry(1, 1, 1, 96, 1, true).translate(0, .5, 0);
    this.wm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: { value: 0 }, uR: { value: 100 } }, vertexShader: 'uniform float uR; varying vec3 vW; varying float vH; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vH = position.y; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform float uT; varying vec3 vW; varying float vH; float h(vec2 p) { return fract(sin(dot(p, vec2(12.9, 78.2))) * 43758.5); } float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); } void main() { float d = distance(cameraPosition, vW); vec2 p = vec2((vW.x - vW.z) * .22, vW.y * .18 - uT * .7); float k = n(p) * .6 + n(p * 2.7 + uT * .3) * .4; float near = 1.0 - smoothstep(6.0, 60.0, d); float a = (.16 + .30 * smoothstep(.45, .8, k)) * (1.0 - vH * vH) + near * .10 * k; vec3 c = mix(vec3(.95, .30, .08), vec3(1.0, .72, .35), smoothstep(.55, .85, k)); gl_FragColor = vec4(c, a * smoothstep(.4, 3.0, d)); }' });
    this.wl = new THREE.Mesh(g, this.wm); this.wl.frustumCulled = false; this.wl.renderOrder = 15; this.wl.visible = false; this.g.add(this.wl);
  }
  zone(z, on) { this.wl.visible = on; U.uZone.value.set(z.x, z.z, Math.max(z.r, .01), on ? 1 : 0); this.wl.position.set(z.x, -4, z.z); this.wl.scale.set(Math.max(z.r, .1), 95, Math.max(z.r, .1)); }
  clear() { this.tr.length = 0; this.pt.fill(null); this.di = 0; this.dm.count = 0; for (const g of this.vis.values()) { g.visible = false; (this.pool[g.userData.k] ||= []).push(g); } this.vis.clear(); this.it.clear(); this.wl.visible = false; U.uZone.value.w = 0; }
}

const col = (g, c) => { const n = g.attributes.position.count, A = new Float32Array(n * 4), k = new THREE.Color(c).convertSRGBToLinear(); for (let i = 0; i < n; i++) A.set([k.r, k.g, k.b, 1], i * 4); g.setAttribute('color', new THREE.BufferAttribute(A, 4)); return g; };
// calotta del paracadute: spicchi gonfi, bordo a onde, funi
export function makeChute(c1, c2) {
  const G = new THREE.Group(), P = [], C = [], I = [], nu = 48, nv = 10, R1 = 2.9, k1 = new THREE.Color(c1).convertSRGBToLinear(), k2 = new THREE.Color(c2).convertSRGBToLinear();
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const t = i / nu * Math.PI * 2, s = (i / nu * 12) % 1, v = j / nv, ph = v * 1.45, puff = 1 + .07 * Math.sin(s * Math.PI) * v; P.push(Math.cos(t) * Math.sin(ph) * R1 * puff, Math.cos(ph) * R1 * .72 * (1 + .03 * Math.sin(s * Math.PI)) + (j === nv ? -.12 * (1 - Math.sin(s * Math.PI)) : 0), Math.sin(t) * Math.sin(ph) * R1 * puff * .9); const k = Math.floor(i / nu * 12) % 2 ? k1 : k2; C.push(k.r, k.g, k.b, 1); if (j < nv && i < nu) { const a0 = j * (nu + 1) + i; I.push(a0, a0 + 1, a0 + nu + 1, a0 + 1, a0 + nu + 2, a0 + nu + 1); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); g.computeVertexNormals();
  const mat = litMaterial({ vertexColors: true, roughness: .85, side: THREE.DoubleSide }); const m = new THREE.Mesh(g, mat); m.position.y = 4.4; G.add(m); m.layers.enable(1);
  const L = []; for (let i = 0; i < 12; i++) { const t = i / 12 * Math.PI * 2, e = Math.sin(1.45) * R1; L.push(Math.cos(t) * e, 4.4 + Math.cos(1.45) * R1 * .72 - .1, Math.sin(t) * e * .9, Math.sign(Math.cos(t) || 1) * .16, 1.95, 0); }
  const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(L, 3)); G.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x1c1f20 }))); G.userData.mat = mat; return G;
}
// aereo da trasporto a elica
export function makePlane() {
  const G = new THREE.Group(), mat = litMaterial({ vertexColors: true, roughness: .6, metalness: .1, side: THREE.DoubleSide }), add = (g, c, x, y, z, rx = 0, ry = 0, rz = 0) => { const m = new THREE.Mesh(col(g, c), mat); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); G.add(m); return m; };
  const pr = [[0, -13.2], [.7, -12.9], [1.35, -12], [1.75, -10.6], [1.9, -8.5], [1.9, 3], [1.6, 6.5], [1.0, 10], [.35, 13], [.05, 13.6]].map((p) => new THREE.Vector2(p[0], p[1])); add(new THREE.LatheGeometry(pr, 24).rotateX(Math.PI / 2), '#6f7a6a', 0, 0, 0);
  const wing = (s, ch, t, taper) => { const g = new THREE.BoxGeometry(s, t, ch, 8, 1, 4), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 - Math.abs(p.getX(i)) / (s / 2) * taper, z = p.getZ(i); p.setZ(i, z * k); p.setY(i, p.getY(i) * k * Math.sqrt(Math.max(.05, 1 - (z / ch * 1.9) ** 2))); } g.computeVertexNormals(); return g; };
  add(wing(29, 3.4, .55, .5), '#66715f', 0, 1.75, -1.2); add(wing(11, 2.1, .28, .45), '#66715f', 0, 1.1, 11.6); add(wing(5.2, 2.6, .28, .4), '#66715f', 0, 2.8, 11.6, 0, 0, Math.PI / 2);
  G.userData.props = []; for (const x of [-8.4, -4.4, 4.4, 8.4]) { add(new THREE.CylinderGeometry(.48, .34, 3, 14).rotateX(Math.PI / 2), '#59624f', x, 1.45, -2.9); add(new THREE.SphereGeometry(.3, 10, 8), '#22262a', x, 1.45, -4.5); const p = add(new THREE.CircleGeometry(1.7, 28), '#2b2f33', x, 1.45, -4.55); p.material = new THREE.MeshBasicMaterial({ color: 0x151a1e, transparent: true, opacity: .28, side: THREE.DoubleSide, depthWrite: false }); G.userData.props.push(p); }
  const gl = add(new THREE.SphereGeometry(1.05, 14, 8, 0, Math.PI * 2, 0, 1.1), '#0d1a22', 0, 1.0, -10.9, -.5); gl.scale.set(1.2, .9, 1.1); add(new THREE.BoxGeometry(3.86, .35, 13), '#c8a23a', 0, .1, -2.5).scale.set(1, .35, 1); G.userData.mat = mat; return G;
}
