// Effetti: traccianti, polvere e scintille, fori, bossoli, oggetti a terra, aereo, paracadute, muro della zona.
import * as THREE from 'three';
import { litMaterial, U, FINISH, LUCE } from './gfx.js';
import { tpWeapon } from './models.js';
import { RARITY, WK } from './weapons.js';
import { vesti } from './skin.js';

const v3 = () => new THREE.Vector3(), a = v3(), b = v3(), c = v3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), Zp = new THREE.Vector3(0, 0, 1), Yp = new THREE.Vector3(0, 1, 0), M4 = new THREE.Matrix4();

export class FX {
  constructor(scene, world) {
    this.scene = scene; this.w = world; this.g = new THREE.Group(); scene.add(this.g);
    // traccianti: strisce orientate verso l'occhio
    const T = this.T = 48; this.tr = []; const tg = new THREE.BufferGeometry(); this.tp = new Float32Array(T * 4 * 3); this.ta = new Float32Array(T * 4 * 2); const ti = [];
    for (let i = 0; i < T; i++) { ti.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3); this.ta.set([0, -1, 0, 1, 1, -1, 1, 1], i * 8); }
    tg.setAttribute('position', new THREE.BufferAttribute(this.tp, 3).setUsage(THREE.DynamicDrawUsage)); tg.setAttribute('uv', new THREE.BufferAttribute(this.ta, 2)); tg.setIndex(ti);
    this.tm = new THREE.Mesh(tg, new THREE.ShaderMaterial({ ...LUCE, uniforms: { uAl: U.uAl }, side: THREE.DoubleSide, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }', fragmentShader: 'uniform float uAl; varying vec2 v; void main() { float k = pow(max(0.0, 1.0 - abs(v.y)), 2.0) * v.x; gl_FragColor = vec4(vec3(1.0, .78, .42) * k, uAl * k * .9); }' })); this.tm.frustumCulled = false; this.tm.renderOrder = 20; this.g.add(this.tm);
    // particelle: un solo gruppo di punti
    const N = this.N = 560; this.pp = new Float32Array(N * 3); this.pc = new Float32Array(N * 4); this.ps = new Float32Array(N); this.pt = new Array(N).fill(null); this.pi = 0; const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.BufferAttribute(this.pp, 3).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('aC', new THREE.BufferAttribute(this.pc, 4).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('aS', new THREE.BufferAttribute(this.ps, 1).setUsage(THREE.DynamicDrawUsage));
    this.pm = new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uH: { value: 700 } }, vertexShader: 'attribute vec4 aC; attribute float aS; uniform float uH; varying vec4 c; void main() { c = aC; vec4 p = viewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = aS * uH * projectionMatrix[1][1] / max(.1, -p.z); }', fragmentShader: 'varying vec4 c; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float r = dot(p, p); if (r > 1.0) discard; float k = c.a > 1.5 ? 1.0 - r * .6 : (1.0 - r) * c.a; gl_FragColor = vec4(c.rgb, k); }' })); this.pm.frustumCulled = false; this.pm.renderOrder = 19; this.g.add(this.pm);
    // fori
    // fori e macchie: aB dice se e' sangue, e la forma
    const D = this.D = 90; this.di = 0; this.dm = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, vertexShader: 'attribute vec2 aB; varying float vb, vs; varying vec2 v; void main() { vb = aB.x; vs = aB.y; v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }', fragmentShader: `varying vec2 v; varying float vb, vs; void main() { float r = length(v), t = atan(v.y, v.x);
        if (vb > .5) { float e = .34 + .16 * sin(t * 3.0 + vs) + .12 * sin(t * 7.0 + vs * 2.0) + .10 * sin(t * 13.0 - vs); float k = 1.0 - smoothstep(e * .72, e, r); vec2 g = fract(v * 4.0 + vs) - .5; float s = step(r, .92) * smoothstep(.17, .10, length(g + .22 * vec2(sin(vs * 7.0 + floor(v.x * 4.0)), cos(vs * 5.0 + floor(v.y * 4.0) * 3.0)))) * step(.35, r); gl_FragColor = vec4(mix(vec3(.17, .012, .010), vec3(.07, .004, .004), k), max(k, s * .8) * .86); return; }
        float e = .42 + .10 * sin(t * 5.0) + .07 * sin(t * 11.0 + 1.0); float k = 1.0 - smoothstep(.0, e, r), h = 1.0 - smoothstep(.12, .24, r); gl_FragColor = vec4(mix(vec3(.30, .28, .26), vec3(.02), h), max(k * .75, h)); }` }), D);
    this.db = new THREE.InstancedBufferAttribute(new Float32Array(D * 2), 2); this.dm.geometry.setAttribute('aB', this.db);
    this.dm.count = 0; this.dm.frustumCulled = false; this.dm.renderOrder = 6; this.g.add(this.dm);
    // ombra di contatto sotto i soldati: un disco morbido per ognuno, in un solo disegno
    this.cs = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
      vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 v; void main() { float k = 1.0 - dot(v, v); if (k <= 0.0) discard; gl_FragColor = vec4(.015, .015, .025, k * k * .66); }' }), 24);
    this.cs.count = 0; this.cs.frustumCulled = false; this.cs.renderOrder = 5; this.g.add(this.cs);
    // bossoli torniti (fondello, gola, corpo, colletto, bocca aperta) in misura vera, leggermente ingranditi; per il pompa cartuccia rossa con fondello d'ottone
    const giro = (l) => new THREE.LatheGeometry(l.map(([r, y]) => new THREE.Vector2(r * .85e-3, y * .85e-3)), 12), oro = this.smat = litMaterial({ color: 0xc4ab7c, roughness: .30, metalness: 1 }), ros = this.sros = litMaterial({ color: 0x9c1c14, roughness: .55, metalness: 0 });
    const BG = { fucile: [[0, -20], [4.6, -20], [4.6, -18.6], [3.9, -18.2], [3.9, -17], [4.6, -16.4], [4.4, 10], [3.1, 14], [3.1, 20], [2.6, 20], [2.6, 12]], pistola: [[0, -9], [4.7, -9], [4.7, -7.9], [4, -7.5], [4, -6.6], [4.7, -6], [4.6, 9], [4, 9], [4, 0]] }; this.bg = { f: giro(BG.fucile), p: giro(BG.pistola), c: giro([[0, -28], [10.6, -28], [10.6, -26.6], [9.7, -26.2], [9.7, -12]]), cr: giro([[9.6, -12], [9.6, 26], [8.4, 28], [8, 22]]) };
    this.sh = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(this.bg.f, oro); m.add(new THREE.Mesh(this.bg.cr, ros)); m.visible = false; m.userData = { v: v3(), w: v3(), t: 0 }; this.g.add(m); this.sh.push(m); } this.si = 0;
    this.globi(); this.items(); this.wall();
  }
  tracer(from, to) { const d = from.distanceTo(to); if (d < 3) return; if (this.tr.length >= this.T) this.tr.shift(); this.tr.push({ o: from.clone(), d: to.clone().sub(from).divideScalar(d), l: d, t: 0, v: Math.max(260, d / .35) }); }
  part(p, v, col, s, life, g = 0, a = .7, gr = 0) { const i = this.pi = (this.pi + 1) % this.N; this.pt[i] = { p: p.clone(), v: v.clone(), c: col, s, l: life, t: 0, g, a, gr }; }
  // finto: l'urto e' sull'ingombro di un mobile, il foro resterebbe a mezz'aria
  impact(p, n, surf, near, finto) {
    const cl = { muro: [.62, .58, .52], legno: [.45, .32, .20], ferro: [.4, .4, .42], terra: [.32, .26, .18] }[surf] || [.5, .5, .5];
    const k = near ? 7 : 4; for (let i = 0; i < k; i++) { b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(2.2).addScaledVector(n, 1 + Math.random() * 2); this.part(p, b, cl, .02 + Math.random() * .03, .35 + Math.random() * .3, 5, .9); }
    b.copy(n).multiplyScalar(.7); this.part(p, b, cl, .10, .7, -.2, .38, .45); if (near) { b.copy(n).multiplyScalar(1.4); this.part(p, b, cl, .07, .5, 0, .35, .5); }
    if (surf === 'ferro') for (let i = 0; i < 6; i++) { b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(5).addScaledVector(n, 3); this.part(p, b, [2.2, 1.5, .6], .012, .22 + Math.random() * .15, 9, 2); }
    if (surf !== 'terra' && !finto) this.segno(p, n, .055 + Math.random() * .03, 0);
  }
  // yaw e misure del disco: tondo in piedi, lungo per chi e' a terra
  contact(p, yaw, w, l) {
    const i = this.cs.count, h = this.w.height(p.x, p.z), e = .25; if (i >= 24) return;
    if (Math.abs(h - p.y) < .15) c.set(this.w.height(p.x - e, p.z) - this.w.height(p.x + e, p.z), 2 * e, this.w.height(p.x, p.z - e) - this.w.height(p.x, p.z + e)).normalize(); else c.copy(Yp);
    q.setFromUnitVectors(Zp, c); a.set(p.x, p.y, p.z).addScaledVector(c, .015); q2.setFromAxisAngle(Zp, yaw); q.multiply(q2);
    M4.compose(a, q, b.set(w, l, 1)); this.cs.setMatrixAt(i, M4); this.cs.count = i + 1; this.cs.instanceMatrix.needsUpdate = true;
  }
  segno(p, n, m, sangue) { const i = this.di++ % this.D; q.setFromUnitVectors(Zp, n); q2.setFromAxisAngle(Zp, Math.random() * 6.28); q.multiply(q2); a.copy(p).addScaledVector(n, sangue ? .006 : .004); M4.compose(a, q, c.setScalar(m)); this.dm.setMatrixAt(i, M4); this.db.setXY(i, sangue, Math.random() * 6.28); this.db.needsUpdate = true; this.dm.count = Math.min(this.D, this.di); this.dm.instanceMatrix.needsUpdate = true; }
  // colpo su un corpo: d verso del proiettile, k quantita'. Sangue: nuvola che esce dietro, gocce, sbuffo verso chi spara. Corazza: scintille e polvere di tela.
  hit(p, d, armor, head, k = 1) {
    const v = () => b.set(Math.random() - .5, Math.random() - .5, Math.random() - .5); if (armor) {
      for (let i = 0; i < 7 * k; i++) this.part(p, v().multiplyScalar(5.5).addScaledVector(d, -3.2), i % 3 ? [2.6, 1.7, .7] : [1.5, 1.9, 2.4], .010 + Math.random() * .008, .12 + Math.random() * .16, 9, 2);
      for (let i = 0; i < 3; i++) this.part(p, v().multiplyScalar(.9).addScaledVector(d, -.9), [.46, .44, .40], .05, .38 + Math.random() * .2, -.1, .42, .34); return; }
    const m = head ? 1.5 : 1, r = [.42, .022, .016]; for (let i = 0; i < 9 * k * m; i++) this.part(p, v().multiplyScalar(2.6 * m).addScaledVector(d, 2.4 + Math.random() * 3.4), r, .012 + Math.random() * .020, .28 + Math.random() * .3, 8, .95);
    for (let i = 0; i < 3 * k; i++) this.part(p, v().multiplyScalar(.7).addScaledVector(d, .8 + i * .7), [.50, .035, .026], .06 * m, .30 + Math.random() * .16, .3, .55, .42 * m); for (let i = 0; i < 3 * k; i++) this.part(p, v().multiplyScalar(1.6).addScaledVector(d, -1.6 - i * .5), [.62, .045, .032], .07, .24 + Math.random() * .10, 0, .62, .34 * m); for (let i = 0; i < 6 * k * m; i++) this.part(p, v().multiplyScalar(4.2 * m).addScaledVector(d, -1.4), [.52, .028, .020], .016 + Math.random() * .016, .26 + Math.random() * .22, 8, .95);
  }
  // piastra che va in pezzi
  schegge(p, d) { for (let i = 0; i < 18; i++) { b.set(Math.random() - .5, Math.random() - .3, Math.random() - .5).multiplyScalar(6).addScaledVector(d, -1.5); this.part(p, b, i % 3 ? [.55, .66, .74] : [1.6, 2.2, 2.8], .014 + Math.random() * .018, .3 + Math.random() * .3, 9, i % 3 ? .95 : 2); } b.set(0, .3, 0); this.part(p, b, [.62, .68, .72], .10, .45, 0, .5, .8); }
  // macchia sul muro dietro a chi e' colpito
  schizzo(p, d, H) { const r = this.w.ray(p.x + d.x * .3, p.y + d.y * .3, p.z + d.z * .3, d.x, d.y, d.z, 2.6, H); if (H.hit && r < 2.6) this.segno(H.p, H.n, .22 + r * .16 + Math.random() * .12, 1); }
  // fumo di canna: scivola in avanti e sale
  fumo(p, d, k) { for (let i = 0; i < k; i++) { b.copy(d).multiplyScalar(1.2 + i * 1.1 + Math.random()); b.y += .25; b.x += (Math.random() - .5) * .5; b.z += (Math.random() - .5) * .5; this.part(p, b, [.66, .64, .61], .035, .45 + Math.random() * .35, -.5, Math.min(.30, .13 + k * .05), .42); } }
  dust(p, k = 1) { for (let i = 0; i < 6 * k; i++) { const t = Math.random() * 6.28; b.set(Math.cos(t), .4 + Math.random() * .4, Math.sin(t)).multiplyScalar(1.6); this.part(p, b, [.55, .50, .42], .18, .6 + Math.random() * .3, 0, .28, .6); } }
  // k: f fucile, p pistola, m revolver, c cartuccia rossa, g bossolo della granata
  casing(p, r, k) { const m = this.sh[this.si++ % this.sh.length], u = m.userData, t = k === 'c'; m.geometry = t ? this.bg.c : k === 'f' ? this.bg.f : this.bg.p; m.children[0].visible = t; m.scale.setScalar(k === 'm' ? 1.35 : k === 'g' ? 4 : 1); m.rotation.set(Math.random() - .5, Math.random() * 6, 1.57 + Math.random() - .5); m.visible = true; m.position.copy(p); u.v.copy(r).multiplyScalar(1.8 + Math.random() * .8); if (r.y > -.2) u.v.y += 1.6 + Math.random() * .6; u.w.set(6 + Math.random() * 16, 8 + Math.random() * 14, 0); u.t = 1.3; }
  // granate in volo: pochi modelli riusati
  granate(l, dt) {
    if (!this.gr) { const g = (pr) => new THREE.LatheGeometry(pr.map(([r, y]) => new THREE.Vector2(r, y)), 14).rotateX(-Math.PI / 2); this.gr = [0, 1, 2, 3, 4, 5].map(() => { const m = new THREE.Group(); m.add(new THREE.Mesh(g([[0, -.034], [.021, -.034], [.021, .010], [.0195, .012]]), this.smat), new THREE.Mesh(g([[.0205, .010], [.019, .022], [.012, .034], [0, .039]]), this.sros)); m.visible = false; this.g.add(m); return m; }); }
    for (let i = 0; i < this.gr.length; i++) { const m = this.gr[i], n = l[l.length - 1 - i]; m.visible = !!n && !n.fermo; if (!m.visible) continue; m.position.copy(n.x); if (n.o) m.position.addScaledVector(n.o, Math.exp(-n.t * 7)); m.lookAt(a.copy(n.v).add(m.position)); m.scale.setScalar(1.25); }
  }
  // Scoppio: globi di fuoco che diventano fumo, anello di polvere, scintille e terra. I globi sono quadrati rivolti all'occhio con rumore dentro, tutti in un solo disegno.
  globi() {
    const N = this.gN = 66, g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
    this.gA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4).setUsage(THREE.DynamicDrawUsage); this.gB = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('aP', this.gA); g.setAttribute('aK', this.gB); g.instanceCount = 0; this.gl = [];
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: 'attribute vec4 aP, aK; varying vec2 v; varying vec4 k; void main() { k = aK; float c = cos(aK.w), s = sin(aK.w); v = uv * 2.0 - 1.0; vec4 p = viewMatrix * vec4(aP.xyz, 1.0); p.xy += mat2(c, s, -s, c) * position.xy * aP.w * 2.0; p.z += min(aP.w * .95, max(0.0, -p.z - .6)); gl_Position = projectionMatrix * p; }',
      fragmentShader: `varying vec2 v; varying vec4 k;
        float h(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
        float ru(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y); }
        void main() {
          float r = dot(v, v), t = k.x; if (r > 1.0) discard;
          if (k.y > 2.5) { float f = pow(1.0 - r, 3.0) * (1.0 - t); gl_FragColor = vec4(vec3(1.0, .80, .52) * f, f * .25); return; }
          vec2 p = v * 1.7 + k.z; float n = ru(p + t * .5) * .55 + ru(p * 2.3 - t * .7) * .30 + ru(p * 4.9) * .15;
          float d = smoothstep(.0, k.y < .5 ? .55 : .85, 1.0 - r + (n - .55) * 1.4 - t * t * .6) * (1.0 - smoothstep(.55, 1.0, t)); float top = .72 + .42 * n + .16 * v.y;
          if (k.y > 1.5) { gl_FragColor = vec4(vec3(.56, .50, .41) * top, 1.0) * d * .62; return; }
          vec3 c = vec3(.32, .30, .285) * top * (1.0 + .6 * t); float a = d * .88;
          if (k.y < .5) { float e = (1.0 - r * .75) * (1.35 - t * 2.3) + (n - .5) * 1.5; c = mix(c * .6, vec3(.80, .20, .03), smoothstep(.10, .42, e)); c = mix(c, vec3(1.0, .52, .12), smoothstep(.38, .72, e)); c = mix(c, vec3(1.0, .90, .62), smoothstep(.72, 1.25, e)); a = d; }
          gl_FragColor = vec4(c, 1.0) * a;
        }` });
    this.gm = new THREE.Mesh(g, m); this.gm.frustumCulled = false; this.gm.renderOrder = 21; this.g.add(this.gm);
  }
  globo(p, v, tipo, r0, r1, life, wait = 0, su = 0) { if (this.gl.length >= this.gN) this.gl.shift(); this.gl.push({ p: p.clone(), v: v.clone(), k: tipo, r0, r1, l: life, t: -wait, su, s: Math.random() * 50, a: Math.random() * 6.28, w: (Math.random() - .5) * .9 }); }
  scoppio(p, n, D) {
    const k = D < 60 ? 1 : .6, R = Math.random, P = c.copy(p).addScaledVector(n, .35).clone(), dir = (s, u) => b.set(R() - .5, R() - .5, R() - .5).normalize().multiplyScalar(s).addScaledVector(n, u);
    // fumo che resta e sale, polvere bassa tutt'intorno, poi il fuoco davanti e il lampo
    for (let i = 0; i < 6 * k; i++) this.globo(P, dir(1.0 + R() * 1.1, .5 + R() * .6), 1, .7, 1.9 + R() * .9, 1.8 + R() * 1.0, .10 + R() * .08, .55 + R() * .45);
    for (let i = 0; i < 9 * k; i++) { const t = (i + R()) / (9 * k) * 6.283; b.set(Math.cos(t), .10 + R() * .1, Math.sin(t)).multiplyScalar(5 + R() * 2.5).addScaledVector(n, .5); this.globo(p, b, 2, .35, 1.1 + R() * .5, .8 + R() * .5); }
    for (let i = 0; i < 9 * k; i++) this.globo(P, dir(3.4 + R() * 3.2, 1.4 + R()), 0, .45 + R() * .2, 1.2 + R() * .7, .50 + R() * .35, R() * .05, .8);
    this.globo(P, b.set(0, 0, 0), 3, 3.2, 4.6, .11);
    for (let i = 0; i < 16 * k; i++) this.part(p, dir(7 + R() * 9, 3 + R() * 3), [1, .66 + R() * .2, .24], .018 + R() * .016, .30 + R() * .5, 12, 2);
    for (let i = 0; i < 20 * k; i++) this.part(p, dir(4 + R() * 6, 4 + R() * 3), [.17, .14, .11], .025 + R() * .04, .6 + R() * .8, 12, .95);
    this.segno(p, n, 2.2 + R() * .6, 0);
  }
  updGlobi(dt) {
    const l = this.gl, A = this.gA, B = this.gB; let n = 0; for (let i = l.length - 1; i >= 0; i--) { l[i].t += dt; if (l[i].t >= l[i].l) l.splice(i, 1); }
    for (const o of l) { if (o.t < 0) continue; const f = o.t / o.l, e = 1 - (1 - f) ** 3; o.v.multiplyScalar(Math.exp(-dt * 4.2)); o.v.y += o.su * dt * 2; o.p.addScaledVector(o.v, dt); A.setXYZW(n, o.p.x, o.p.y, o.p.z, o.r0 + (o.r1 - o.r0) * e); B.setXYZW(n, f, o.k, o.s, o.a + o.w * o.t); n++; }
    this.gm.geometry.instanceCount = n; this.gm.visible = n > 0; if (n) { A.needsUpdate = true; B.needsUpdate = true; }
  }
  light(p) { if ((this.lt = (this.lt || 0) + 1) % 20) return; this.w.probe(p, a, b); for (const m of [this.smat, this.sros]) { m.uniforms.uUp.value.copy(a); m.uniforms.uDn.value.copy(b); } }
  update(dt, cam) {
    this.updGlobi(dt);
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
    this.geo = { leggere: can('#4d5a3a', '#d9b23a'), medie: can('#4d5a3a', '#59b05a'), cartucce: can('#5b4634', '#c8452e'), pesanti: can('#3d464e', '#3d8fd0'), granate: can('#33383a', '#e8792b'),
      p: merge([[box(.25, .30, .025, 0, .16, 0), '#2f6f9e'], [box(.21, .26, .03, 0, .16, .002), '#3f8cc2'], [box(.10, .04, .034, 0, .25, .002), '#dfe9ef'], [box(.27, .02, .05, 0, .01), '#20272c']]) };
    this.ring = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  }
  // scorta di oggetti a terra gia' pronti, per non prepararne trenta insieme appena si tocca terra
  scorta() { for (const k of [...Object.keys(this.geo), ...WK]) for (let i = k === 'p' ? 6 : this.geo[k] ? 4 : 2; i--;) { const g = this.make(k); g.visible = false; (this.pool[k] ||= []).push(g); } }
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
    l.sort((x, y) => x[0] - y[0]); l.length = Math.min(l.length, 34); const keep = new Set(l.map((x) => x[1].id)); let nuovi = 4;
    for (const [id, g] of this.vis) if (!keep.has(id) || !this.it.has(id)) { g.visible = false; (this.pool[g.userData.k] ||= []).push(g); this.vis.delete(id); }
    for (const [, i] of l) if (!this.vis.has(i.id)) {
      const k = i.t === 'p' ? 'p' : i.k, P = this.pool[k] ||= []; if (!P.length && !nuovi--) { this.itT = 0; break; } const g = P.pop() || this.make(k); g.visible = true; g.position.set(i.x, i.y + .015, i.z); g.rotation.y = i.a || 0; const u = g.userData;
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
  clear() { this.tr.length = 0; this.gl.length = 0; this.pt.fill(null); this.di = 0; this.dm.count = 0; for (const g of this.vis.values()) { g.visible = false; (this.pool[g.userData.k] ||= []).push(g); } this.vis.clear(); this.it.clear(); this.wl.visible = false; U.uZone.value.w = 0; }
}

const col = (g, c) => { const n = g.attributes.position.count, A = new Float32Array(n * 4), k = new THREE.Color(c).convertSRGBToLinear(); for (let i = 0; i < n; i++) A.set([k.r, k.g, k.b, 1], i * 4); g.setAttribute('color', new THREE.BufferAttribute(A, 4)); return g; };
// toglie dalla scena un oggetto fatto apposta per una partita e ne libera la memoria
export const butta = (o) => { o.removeFromParent(); o.traverse((m) => { if (m.geometry) m.geometry.dispose(); }); if (o.userData.mat) o.userData.mat.dispose(); };
// calotta del paracadute: spicchi gonfi, bordo a onde, funi
export function makeChute(v) {
  const G = new THREE.Group(), P = [], C = [], I = [], nu = 48, nv = 10, R1 = 2.9, K = v.c.map((c) => new THREE.Color(c).convertSRGBToLinear());
  // ogni spicchio ha i suoi vertici: cosi' i colori non sfumano l'uno nell'altro
  for (let j = 0; j <= nv; j++) for (let q = 0; q < 12; q++) for (let c = 0; c <= 4; c++) {
    const t = (q * 4 + c) / nu * Math.PI * 2, u = Math.sin(c / 4 * Math.PI), y = j / nv, ph = y * 1.45, puff = 1 + .07 * u * y, k = K[q % K.length]; C.push(k.r, k.g, k.b, 1);
    P.push(Math.cos(t) * Math.sin(ph) * R1 * puff, Math.cos(ph) * R1 * .72 * (1 + .03 * u) + (j === nv ? -.12 * (1 - u) : 0), Math.sin(t) * Math.sin(ph) * R1 * puff * .9); if (j < nv && c < 4) { const a0 = j * 60 + q * 5 + c; I.push(a0, a0 + 1, a0 + 60, a0 + 1, a0 + 61, a0 + 60); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); g.computeVertexNormals();
  const mat = litMaterial({ vertexColors: true, roughness: .85, side: THREE.DoubleSide }); vesti(mat, v); const m = new THREE.Mesh(g, mat); m.position.y = 4.4; G.add(m); m.layers.enable(1);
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
