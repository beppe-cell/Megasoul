// Vegetazione a istanze procedurali: nessun elenco di piante, ne' in memoria ne' da mandare alla scheda grafica. Ogni pianta e' solo un numero
// (gl_InstanceID) che indica una casella di una griglia fissa sul mondo; posto, giro, misura, colore e se c'e' davvero li ricava lo shader dal
// seme della casella, dal tipo di suolo, dall'altezza del terreno e dagli ingombri. La CPU dice soltanto quale rettangolo di caselle sta davanti
// all'occhio. Prosegue il prato di js/prato.js, che arriva a pochi metri, e aggiunge ciuffi alti e cespi a foglia larga ovunque.
import * as THREE from 'three';
import { U, FINISH, SHADOW, CHIAZZE } from './gfx.js';

const rnd = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
// filo: base larga, giunti, punta. aB = (scarto laterale x, z, quota lungo il filo, colore; oltre 1.5 spiga)
function filo(o, x, z, h, w, a, piega, col, giunti, spiga = 0) {
  const cx = Math.cos(a), cz = Math.sin(a), n = o.p.length / 3, P = (t) => { const k = piega * t * t * h; return [x - cz * k, h * t * (1 - piega * .3 * t), z + cx * k]; };
  for (let i = 0; i <= giunti; i++) { const t = i / (giunti + 1), q = w * (giunti > 1 ? Math.sin((t * .8 + .2) * 2.6) : 1 - t * .5); for (const s of [-1, 1]) { o.p.push(...P(t)); o.b.push(cx * q * s, cz * q * s, t, col); } }
  o.p.push(...P(1)); o.b.push(0, 0, 1, col); for (let i = 0; i < giunti; i++) { const k = n + i * 2; o.i.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } const k = n + giunti * 2; o.i.push(k, k + 1, k + 2);
  if (spiga) { const m = o.p.length / 3; for (const [t, s] of [[.74, 0], [.86, -1], [.86, 1], [1.06, 0]]) { o.p.push(...P(t)); o.b.push(cx * spiga * s, cz * spiga * s, Math.min(1, t), 2); } o.i.push(m, m + 1, m + 2, m + 2, m + 1, m + 3); }
}
function modelli() {
  const R = rnd(77), nuovo = () => ({ p: [], b: [], i: [] }), M = [nuovo(), nuovo(), nuovo()];
  for (let i = 0; i < 9; i++) { const a = i * 2.4 + R() * .6, r = .52 * Math.sqrt((i + .5) / 9); filo(M[0], Math.cos(a) * r, Math.sin(a) * r, .16 + R() * R() * .22, .009 + R() * .005, R() * 6.283, .2 + R() * .5, R(), 0); }
  for (let i = 0; i < 15; i++) { const a = i * 2.4 + R(), r = .02 + .17 * Math.sqrt(i / 15), alto = i % 3 === 0; filo(M[1], Math.cos(a) * r, Math.sin(a) * r, alto ? .58 + R() * .22 : .30 + R() * .24, alto ? .0036 : .0066, a - Math.PI / 2 + (R() - .5) * .8, alto ? .20 + R() * .15 : .45 + R() * .5, R(), alto ? 1 : 2, alto ? .011 : 0); }
  for (let i = 0; i < 13; i++) { const a = i * 2.4 + R() * .5, r = .02 + .03 * R(), f = i / 13; filo(M[2], Math.cos(a) * r, Math.sin(a) * r, .17 + .15 * f + R() * .08, .036 + R() * .012, a - Math.PI / 2, 1.7 - 1.1 * f + R() * .3, R(), 2); }
  return M;
}

const VERT = /* glsl */`
attribute vec4 aB;
uniform sampler2D uLmI, uLmD, uH, uSplat, uIng; uniform float uHalf, uImax, uTime, uHn; uniform vec3 uSunCol, uPie; uniform vec4 uGr, uDa;      // uGr: prima casella, caselle per riga, lato; uDa: distanze dove nasce e dove finisce
varying vec3 vC, vW;
${FINISH}${SHADOW}${CHIAZZE}
uvec3 seme3(uvec3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
vec3 caso(ivec2 c, int k) { return vec3(seme3(uvec3(uint(c.x + 4096), uint(c.y + 4096), uint(k)))) / 4294967295.0; }
float alt(vec2 p) { return textureLod(uH, (p + uHalf) / (2.0 * uHalf) * (uHn - 1.0) / uHn + .5 / uHn, 0.0).r; }
float ing(vec2 p) { return textureLod(uIng, p / (2.0 * uHalf) + .5, 0.0).r * 63.75 - 8.0; }
void niente() { vC = vW = vec3(0.0); gl_Position = vec4(0.0, 0.0, -9.0, 1.0); }
void main() {
  int L = int(uGr.z); ivec2 g = ivec2(gl_InstanceID % L, gl_InstanceID / L) + ivec2(uGr.xy); vec3 r1 = caso(g, TIPO), r2 = caso(g, TIPO + 8);
  vec2 P = (vec2(g) + .5 + (r1.xy - .5) * .96) * uGr.w, q = P / (2.0 * uHalf) + .5; float d = distance(cameraPosition.xz, P);
  // prima le domande che costano poco: distanza e bordo dello schermo
  float via = smoothstep(uDa.x, uDa.y, d) * (1.0 - smoothstep(uDa.z, uDa.w, d + r1.z * uDa.w * .22)); if (via <= .02 || max(abs(q.x - .5), abs(q.y - .5)) > .495) { niente(); return; }
  float h = alt(P); vec4 ce = projectionMatrix * viewMatrix * vec4(P.x, h, P.y, 1.0); if (ce.w < -1.0 || abs(ce.x) > ce.w * 1.05 + 1.6 || h < 2.2) { niente(); return; }
  vec3 s = textureLod(uSplat, q, 0.0).rgb; float duro = max(s.g, s.b), terra = s.r; if (duro > .22) { niente(); return; }
  float e = 1.0; vec3 N = normalize(vec3(h - alt(P + vec2(e, 0.0)), e, h - alt(P + vec2(0.0, e)))); if (N.y < .84) { niente(); return; }
  vec4 z1 = textureLod(uNoi, (P * .30 + 7.3) / 128.0, 0.0); float nuda, sasso, largo = chiazze(P, z1.g, .5, nuda, sasso), folta = textureLod(uNoi, (P * .085 + 23.0) / 128.0, 0.0).b;
  float c = (1.0 - nuda) * (1.0 - .85 * smoothstep(.25, .6, terra));      // quanto e' probabile che qui cresca
  #if TIPO == 0
    c *= .62 + .5 * folta;
  #elif TIPO == 1
    c *= smoothstep(.40, .62, folta) * .90 + .06;
  #else
    c *= smoothstep(.42, .62, largo * .5 + z1.b * .5) * .6 + .08;
  #endif
  via *= smoothstep(0.0, .16, c - r2.x); if (via <= .02) { niente(); return; }
  // niente piante dentro o attraverso muri, auto e oggetti: si guardano il punto e quattro attorno, larghi quanto le foglie
  if (ing(P) > h + .12) { niente(); return; }
  vec4 k = vec4(ing(P + vec2(.32, .32)), ing(P + vec2(-.32, .32)), ing(P + vec2(.32, -.32)), ing(P - .32)); if (max(max(k.x, k.y), max(k.z, k.w)) > h + .12) { niente(); return; }
  vec3 ind = textureLod(uLmI, q, 0.0).rgb; ind = ind * ind * uImax; float dir = textureLod(uLmD, q, 0.0).r, vis = smoothstep(.14, .86, dir / max(dot(N, uSunDir), .08)) * step(.004, dir) * nube(vec3(P.x, h, P.y));
  #if TIPO > 0
    if (vis > .01 && d < 26.0) vis *= dynShadow(vec3(P.x, h + .10, P.y));
  #endif
  float m = (.72 + r2.y * .56) * via, a = r2.z * 6.2832, t = aB.z; mat2 R = mat2(cos(a), sin(a), -sin(a), cos(a)); vec3 p = position * m; p.xz = R * p.xz;
  float ra = textureLod(uNoi, (P * .055 - uTime * vec2(.30, .22)) / 128.0 * 4.0, 0.0).g;      // le stesse raffiche del prato vicino
  p.xz += R * aB.xy * m * (1.0 + d * float(TIPO == 0 ? .15 : TIPO == 1 ? .13 : .03)) + vec2(.8, .6) * (ra * ra * .34 + sin(uTime * 2.1 + P.x * 1.7 + P.y * 1.3 + aB.w * 6.0) * .035) * t * t * position.y / float(TIPO == 2 ? .6 : .3) * via * float(TIPO == 1 ? .6 : 1.0);
  vec2 pi = P + p.xz - uPie.xz; float dp = length(pi), sc = (1.0 - smoothstep(.12, .70, dp)) * step(abs(h - uPie.y), .6); p.xz += pi / max(dp, .05) * sc * .26 * t; p.y *= 1.0 - .6 * sc * t;
  vec3 w = vec3(P.x + p.x, h + p.y - dot(N.xz, p.xz) / N.y - .012, P.y + p.z);
  float dry = smoothstep(.50, .76, z1.g); vec3 alb = vec3(.105, .118, .030) * mix(vec3(1.0), vec3(1.42, 1.12, .95), dry) * (.66 + z1.g * .62) * tintaErba(largo);
  #if TIPO == 0
    alb *= mix(.80, 1.45, t) * (.72 + .56 * aB.w);
  #elif TIPO == 1
    alb = aB.w > 1.5 ? vec3(.32, .25, .130) * (.8 + .4 * r1.z) : alb * mix(vec3(.80), vec3(2.0, 1.62, 1.35), t * (.45 + .55 * aB.w));
  #else
    alb = mix(alb, vec3(.078, .118, .040), .66) * mix(.55, 1.35, t) * (.8 + .4 * aB.w);
  #endif
  float tr = t * float(TIPO == 2 ? .6 : 1.0); vec3 n = normalize(N + vec3(p.x, 0.0, p.z) * 1.6), V = normalize(w - cameraPosition); float nl = dot(n, uSunDir), co = pow(max(dot(V, uSunDir), 0.0), 3.0);
  vC = fogged(alb * mix(.70, 1.0, t) * (ind * (.72 + .28 * n.y) + uSunCol * vis * (max(nl, 0.0) * mix(1.0, .8, tr) + tr * (.14 + co * .9)) + lampo(w, n)), w);
  vW = w; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
}`;

// lato della casella in metri, dove comincia a nascere, dove e' piena, dove comincia a sparire, dove finisce
const tipi = (q) => { const r = q.erba[0], [F, c] = q.campo; return [[c, r * .55, r * .95, F * .70, F], [1.6, -2, -1, F * .48, F * .80], [2.0, -2, -1, F * .40, F * .66]]; };

export class Campo {
  // lm, sp, h: luce, tipo di suolo e altezze del terreno, gia' in texture; ing: gli ingombri visti dall'alto (js/sole.js)
  constructor(w, q, { lmI, lmD, splat, alt }, ing, pie) {
    this.w = w; this.mesh = modelli().map((o, t) => {
      const T = tipi(q)[t], g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(o.p, 3)); g.setAttribute('aB', new THREE.Float32BufferAttribute(o.b, 4)); g.setIndex(o.i); g.instanceCount = 0;
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ defines: { TIPO: t }, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: `varying vec3 vC, vW; ${FINISH} void main() { gl_FragColor = chiudi(vC); }`,
        uniforms: { ...U, uLmI: { value: lmI }, uLmD: { value: lmD }, uH: { value: alt }, uSplat: { value: splat }, uIng: { value: ing }, uHalf: { value: w.half }, uHn: { value: w.hn }, uImax: { value: w.man.imax }, uPie: pie, uGr: { value: new THREE.Vector4() }, uDa: { value: new THREE.Vector4(...T.slice(1)) } } }));
      m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = 4.6; m.userData = { c: T[0], F: T[4], f: T[3] }; w.group.add(m); return m;
    });
    this.v = new THREE.Vector3(); this.k = 1;
  }
  // il rettangolo di caselle che contiene lo spicchio di prato inquadrato. meta: quota della distanza piena, meno se il telefono fatica; ci si arriva piano
  update(cam, meta = 1) {
    this.k += Math.max(-.004, Math.min(.004, meta - this.k));
    const p = cam.position, d = cam.getWorldDirection(this.v), e = cam.projectionMatrix.elements, su = p.y - this.w.height(p.x, p.z), a = Math.atan2(d.x, d.z);
    const vt = Math.atan(1 / e[5]), giu = Math.asin(Math.min(1, Math.abs(d.y))) + vt, ap = giu > 1.35 ? Math.PI : Math.min(Math.PI, Math.atan(1 / e[0] / Math.max(.05, Math.cos(giu))) + .05);
    for (const m of this.mesh) {
      const { c, f } = m.userData, F = m.userData.F * this.k, D = m.material.uniforms.uDa.value; D.z = f * this.k; D.w = F; if (!(m.visible = su < F * .8)) continue; let x0 = p.x, x1 = p.x, z0 = p.z, z1 = p.z;
      for (let i = 0; i <= 12; i++) { const b = a + ap * (i / 6 - 1), x = p.x + Math.sin(b) * F * 1.03, z = p.z + Math.cos(b) * F * 1.03; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
      const H = this.w.half, k = (v) => Math.floor(Math.min(H, Math.max(-H, v)) / c), i0 = k(x0 - 1.5), j0 = k(z0 - 1.5), W = k(x1 + 1.5) - i0 + 1, N = k(z1 + 1.5) - j0 + 1; m.material.uniforms.uGr.value.set(i0, j0, W, c); m.geometry.instanceCount = W * N;
    }
  }
}
