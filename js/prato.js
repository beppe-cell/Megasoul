// Sottobosco attorno a chi guarda: ciuffi d'erba, fiori, sassi e foglie secche. Celle di 8 metri seminate una volta sola,
// sempre uguali per tutti; ogni fotogramma si disegnano solo quelle davanti all'occhio, un disegno per tipo.
import * as THREE from 'three';
import { U, FINISH, SHADOW, CHIAZZE } from './gfx.js';

const S = 8, TIPI = ['erba', 'fiori', 'sassi', 'foglie'];
// quanti ne porta al massimo una cella
const PIENO = [190, 16, 34, 60];
const rnd = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// ogni modello: posizione, aB = (scarto laterale x, z, quota lungo il filo 0..1, colore)
function filo(o, x, z, h, w, a, piega, col, giunti = 2) {
  const cx = Math.cos(a), cz = Math.sin(a), n = o.p.length / 3;
  for (let i = 0; i <= giunti; i++) {
    const t = i / (giunti + 1), k = piega * t * t, y = h * t * (1 - piega * .25 * t), q = w * (1 - t * .55);
    for (const s of [-1, 1]) { o.p.push(x - cz * k * h, y, z + cx * k * h); o.b.push(cx * q * s, cz * q * s, t, col); }
  }
  o.p.push(x - cz * piega * h, h * (1 - piega * .25), z + cx * piega * h); o.b.push(0, 0, 1, col);
  for (let i = 0; i < giunti; i++) { const k = n + i * 2; o.i.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } const k = n + giunti * 2; o.i.push(k, k + 1, k + 2);
}
function modelli() {
  const R = rnd(41), M = {}, nuovo = (k) => M[k] = { p: [], b: [], i: [] };
  let o = nuovo('erba');
  for (let i = 0; i < 17; i++) { const a = i * 2.4 + R() * .5, r = .40 * Math.sqrt((i + .5) / 17), q = R(); filo(o, Math.cos(a) * r, Math.sin(a) * r, .09 + q * q * .24, .0055 + R() * .004, R() * 6.283, .2 + R() * .6, R(), 1); }
  o = nuovo('fiori');
  for (let i = 0; i < 4; i++) {
    const a = i * 1.7 + R(), r = .05 + R() * .09, x = Math.cos(a) * r, z = Math.sin(a) * r, h = .20 + R() * .16; filo(o, x, z, h, .004, a, .12, R(), 1);
    const n = o.p.length / 3, tx = x - Math.sin(a) * .12 * h, tz = z + Math.cos(a) * .12 * h, y = h * .97; o.p.push(tx, y - .006, tz); o.b.push(0, 0, 1, 3);       // corolla: cono aperto a sei petali
    for (let k = 0; k < 6; k++) { const q = k / 6 * 6.283; o.p.push(tx + Math.cos(q) * .021, y + .006, tz + Math.sin(q) * .021); o.b.push(0, 0, 1, 2); } for (let k = 0; k < 6; k++) o.i.push(n, n + 1 + k, n + 1 + (k + 1) % 6);
  }
  o = nuovo('sassi');
  const g = new THREE.IcosahedronGeometry(1, 0), P = g.attributes.position, m = new Map();
  for (let i = 0; i < P.count; i++) { const k = [P.getX(i), P.getY(i), P.getZ(i)].map((v) => v.toFixed(3)).join(); if (!m.has(k)) m.set(k, .72 + R() * .5); const s = m.get(k); o.p.push(P.getX(i) * s, P.getY(i) * s * .62 + .22, P.getZ(i) * s * .86); o.i.push(i); }
  for (let i = 0; i < P.count; i += 3) { const v = [0, 1, 2].map((k) => new THREE.Vector3().fromArray(o.p, (i + k) * 3)), n = v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0])).normalize(); for (let k = 0; k < 3; k++) o.b.push(n.x, n.y, n.z, 0); }
  o = nuovo('foglie');
  for (const [x, y, z, t] of [[0, 0, -1, 0], [-.42, .16, -.25, 1], [0, .04, -.1, 0], [.42, .16, -.25, 1], [-.30, .12, .45, 1], [.30, .12, .45, 1], [0, .10, 1, 0]]) { o.p.push(x, y, z); o.b.push(x > 0 ? -.35 : x < 0 ? .35 : 0, .9, 0, t); }
  o.i.push(0, 1, 2, 0, 2, 3, 1, 4, 2, 2, 5, 3, 4, 6, 2, 2, 6, 5);
  return M;
}

const vert = () => /* glsl */`
attribute vec4 aB, iP, iQ;                       // iP: posto e giro; iQ: misura, seme, inclinazione del terreno
uniform sampler2D uLmI, uLmD; uniform float uHalf, uImax, uTime, uR; uniform vec3 uSunCol, uPie; uniform mat4 uProj;
varying vec3 vC, vW; varying float vE;
${FINISH}${SHADOW}${CHIAZZE}
void main() {
  float c = cos(iP.w), s = sin(iP.w), d = distance(cameraPosition, iP.xyz), via = 1.0 - smoothstep(uR * .62, uR, d + iQ.y * uR * .30); mat2 R = mat2(c, s, -s, c);
  vec2 q = iP.xz / (2.0 * uHalf) + .5; vec3 N = normalize(vec3(iQ.z, 1.0, iQ.w)), p = position * iQ.x, n = N, alb; float cre = 1.0, tr = 0.0, sp = 0.0;
  vec4 z1 = textureLod(uNoi, (iP.xz * .30 + 7.3) / 128.0, 0.0); float seme = fract(iQ.y * 17.3);
  #if TIPO < 2
    float nuda, sasso, largo = chiazze(iP.xz, z1.g, .5, nuda, sasso); via *= 1.0 - .8 * smoothstep(.2, .6, nuda) * step(.25, seme);
    float t = aB.z; p.xz = R * p.xz; vec2 lat = R * aB.xy * iQ.x * (1.0 + d * .085);        // da lontano i fili si allargano: niente scintillio
    float ra = textureLod(uNoi, (iP.xz * .055 - uTime * vec2(.30, .22)) / 128.0 * 4.0, 0.0).g;          // raffiche che attraversano il prato
    vec2 ve = vec2(.8, .6) * (ra * ra * .30 + sin(uTime * 2.3 + iP.x * 1.7 + iP.z * 1.3 + aB.w * 6.0) * .035) * t * t * position.y / .3;
    vec2 pi = iP.xz + p.xz - uPie.xz; float dp = length(pi), sc = (1.0 - smoothstep(.12, .62, dp)) * step(abs(iP.y - uPie.y), .6); p.xz += lat + ve + pi / max(dp, .05) * sc * .22 * t; p.y *= (1.0 - .55 * sc * t) * via;
    float dry = smoothstep(.50, .76, z1.g); vec3 terra = vec3(.105, .118, .030) * mix(vec3(1.0), vec3(1.42, 1.12, .95), dry) * (.66 + z1.g * .62) * tintaErba(largo);
    alb = terra * mix(.80, 1.45, t) * (.72 + .56 * aB.w) * mix(vec3(1.0), vec3(1.50, 1.16, .88), step(.72, fract(aB.w * 7.1 + seme)) * t);
    #if TIPO == 1
      if (aB.w > 1.5) alb = aB.w > 2.5 ? vec3(.62, .40, .05) : seme < .45 ? vec3(.78, .76, .70) : seme < .75 ? vec3(.80, .58, .06) : seme < .9 ? vec3(.62, .05, .03) : vec3(.30, .22, .62);
    #endif
    n = normalize(N + vec3(p.x, 0.0, p.z) * 1.6); cre = mix(.72, 1.0, t); tr = t;
  #elif TIPO == 2
    n = vec3(R * aB.xz, aB.y).xzy; p.xz = R * p.xz; p *= via; float g = z1.r;
    alb = mix(vec3(.225, .200, .165), vec3(.150, .142, .130), step(.5, seme)); if (seme > .88) alb = vec3(.36, .13, .07); alb *= .70 + .75 * fract(iQ.y * 91.7); cre = mix(.45, 1.0, smoothstep(-.1, .5, position.y));
  #else
    n = vec3(R * aB.xz, aB.y).xzy; p.xz = R * p.xz; p *= via; float vo = smoothstep(.62, .80, textureLod(uNoi, (iP.xz * .055 - uTime * vec2(.30, .22)) / 128.0 * 4.0, 0.0).g) * step(.7, seme); p.y += vo * .012 * (1.0 + sin(uTime * 9.0 + iP.x * 7.0));
    alb = (seme < .4 ? vec3(.30, .145, .045) : seme < .75 ? vec3(.40, .235, .070) : vec3(.215, .105, .050)) * (.6 + .7 * fract(iQ.y * 91.7)) * mix(.8, 1.15, aB.w); tr = .35;
  #endif
  p.y -= dot(N.xz, p.xz) / N.y; vec4 w = vec4(p + iP.xyz, 1.0); vW = w.xyz;
  vec3 ind = textureLod(uLmI, q, 0.0).rgb; ind = ind * ind * uImax; float dir = textureLod(uLmD, q, 0.0).r, vis = smoothstep(.14, .86, dir / max(dot(N, uSunDir), .08)) * step(.004, dir);
  vis *= nube(iP.xyz); if (vis > .01 && d < 26.0) vis *= dynShadow(iP.xyz + vec3(0.0, .06, 0.0));
  vec3 V = normalize(w.xyz - cameraPosition); float nl = dot(n, uSunDir), co = pow(max(dot(V, uSunDir), 0.0), 3.0);
  vC = fogged(alb * cre * (ind * (.72 + .28 * n.y) + uSunCol * vis * (max(nl, 0.0) * mix(1.0, .8, tr) + tr * (.14 + co * .9)) + lampo(vW, n)), vW);
  gl_Position = projectionMatrix * viewMatrix * w; if (via <= 0.0) gl_Position = vec4(0.0, 0.0, -9.0, 1.0);
}`;

export class Prato {
  constructor(w, q, tri, trd, gruppo) {
    this.w = w; this.R = q.erba[0]; this.k = q.erba[1]; this.celle = new Map(); this.ch = ''; this.fr = new THREE.Frustum(); this.m4 = new THREE.Matrix4(); this.sf = new THREE.Sphere(new THREE.Vector3(), S * .75); this.vis = []; this.manca = [];
    this.pie = { value: new THREE.Vector3(0, -99, 0) }; const M = modelli(); this.mesh = TIPI.map((k, t) => {
      const o = M[k], g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(o.p, 3)); g.setAttribute('aB', new THREE.Float32BufferAttribute(o.b, 4)); g.setIndex(o.i);
      const n = Math.ceil(PIENO[t] * this.k * Math.PI * (this.R + S) ** 2 / S / S * .62), b = new THREE.InstancedInterleavedBuffer(new Float32Array(n * 8), 8).setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('iP', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('iQ', new THREE.InterleavedBufferAttribute(b, 4, 4)); g.instanceCount = 0;
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ defines: { TIPO: t }, side: t === 2 ? THREE.FrontSide : THREE.DoubleSide, vertexShader: vert(), fragmentShader: `varying vec3 vC, vW; ${FINISH} void main() { gl_FragColor = chiudi(vC); }`,
        uniforms: { ...U, uLmI: { value: tri }, uLmD: { value: trd }, uHalf: { value: w.half }, uImax: { value: w.man.imax }, uR: { value: this.R * (t === 2 ? .8 : t === 3 ? .6 : 1) }, uPie: this.pie } }));
      m.frustumCulled = false; m.renderOrder = 4.5; m.userData = { b, n }; gruppo.add(m); return m;
    });
  }
  // semina: niente dentro le case, sulle strade o sotto una cosa posata a terra; piu' fitta a chiazze e lungo i muri
  semina(ci, cj) {
    const w = this.w, H = w.half, R = rnd(ci * 7919 + cj * 104729 + 5), x0 = ci * S - H, z0 = cj * S - H, L = w.man.layers, O = TIPI.map(() => []), n = { x: 0, y: 0, z: 0 }, nn = new THREE.Vector3();
    const F = w.man.foot.filter((f) => Math.hypot(f[0] - x0 - S / 2, f[1] - z0 - S / 2) < Math.hypot(f[2], f[3]) + S), A = w.chiome(x0 + S / 2, z0 + S / 2, S);
    const r = w.ray0, quota = (x, z, h) => { r.origin.set(x, h + 1.7, z); r.direction.set(0, -1, 0); return !w.bvh.raycastFirst(r, THREE.DoubleSide, 0, 1.69); };
    const muro = (x, z) => { let d = 9; for (const f of F) { const a = f[4], c = Math.cos(a), s = Math.sin(a), dx = x - f[0], dz = -(z - f[1]), u = Math.abs(dx * c + dz * s) - f[2] + 1.2, v = Math.abs(-dx * s + dz * c) - f[3] + 1.2; d = Math.min(d, Math.max(u, v)); } return d; };      // distanza dalla parete: gli ingombri hanno 1,2 m di margine
    const tot = PIENO.map((v) => Math.ceil(v * this.k));
    for (let t = 0; t < 4; t++) for (let i = 0; i < tot[t]; i++) {
      const x = x0 + R() * S, z = z0 + R() * S, a = R(), b = R(), c = R(), e = R(); if (Math.abs(x) > H - 2 || Math.abs(z) > H - 2) continue; const h = w.height(x, z); if (h < 1.5) continue;
      const g = w.ground(x, z), d = F.length ? muro(x, z) : 9; if (d < .04) continue; const ve = g === L.grass, tt = g === L.dirt, su = Math.exp(-d / .45), ch = this.chiazza(x, z); let p, m;
      if (t === 0) { p = ve ? .30 + ch * 1.1 : tt ? .10 + su * .8 : g === L.sand ? .03 : su * .75; m = ve ? .62 + ch * .85 : .55 + a * .35; m *= .8 + a * .5; }
      else if (t === 1) { p = ve ? (ch > .42 && ch < .62 ? .8 : .08) : 0; m = .8 + a * .5; }
      else if (t === 2) { p = tt ? .85 : ve ? .22 : g === L.sand ? .30 : su * .9 + .05; m = .018 + a * a * a * (ve || tt ? .10 : .035); }
      else { let u = 0; for (const q of A) u = Math.max(u, 1 - Math.hypot(q[0] - x, q[2] - z) / (4.2 * q[3])); p = Math.max(su * .8, u * 1.3, .05); m = .026 + a * .026; }
      if (b > p) continue; w.normal(x, z, nn); if (nn.y < .78 || !quota(x, z, h)) continue;
      O[t].push(x, h - (t === 2 ? m * .1 : 0) + (t === 3 ? .008 : 0), z, c * 6.283, m, e, nn.x / nn.y, nn.z / nn.y);
    }
    return { x: x0 + S / 2, z: z0 + S / 2, y: w.height(x0 + S / 2, z0 + S / 2), l: O.map((o) => new Float32Array(o)) };
  }
  chiazza(x, z) { const s = Math.sin(x * .31 + z * .17) + Math.sin(z * .43 - x * .11 + 1.3) + Math.sin((x + z) * .77 + 2.1) * .6; return Math.min(1, Math.max(0, .5 + s * .26)); }
  update(cam, pie, tutto) {
    const w = this.w, p = cam.position, R = this.R, H = w.half; if (pie) this.pie.value.copy(pie); else this.pie.value.y = -99;
    const su = p.y - w.height(p.x, p.z) > R * .8; for (const m of this.mesh) m.visible = !su; if (su) return;
    const i0 = Math.max(0, Math.floor((p.x - R + H) / S)), i1 = Math.min(Math.floor(2 * H / S), Math.floor((p.x + R + H) / S)), j0 = Math.max(0, Math.floor((p.z - R + H) / S)), j1 = Math.min(Math.floor(2 * H / S), Math.floor((p.z + R + H) / S));
    this.fr.setFromProjectionMatrix(this.m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const t0 = performance.now(), V = this.vis; V.length = 0; let ch = '';
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const cx = i * S - H + S / 2, cz = j * S - H + S / 2, d = Math.hypot(cx - p.x, cz - p.z); if (d > R + S * .6) continue; const k = j * 128 + i; let c = this.celle.get(k);
      if (!c) { this.manca.push([d, i, j, k]); continue; }
      this.sf.center.set(cx, c.y, cz); this.sf.radius = S * .85; if (!this.fr.intersectsSphere(this.sf)) continue; c.d = d; V.push(c); ch += k + ',';
    }
    // le celle nuove si seminano dalla piu' vicina, poche per fotogramma: compaiono al fotogramma dopo
    const N = this.manca; if (N.length) { N.sort((a, b) => a[0] - b[0]); for (const [, i, j, k] of N) { const c = this.semina(i, j); c.k = k; this.celle.set(k, c); if (!tutto && performance.now() - t0 > 1.6) break; } N.length = 0; if (tutto) return this.update(cam, pie); }
    if (this.celle.size > 260) for (const [k, c] of this.celle) if (Math.hypot(c.x - p.x, c.z - p.z) > R * 2.2) this.celle.delete(k);
    if (ch === this.ch) return; this.ch = ch; V.sort((a, b) => a.d - b.d);
    // vicino tutti, lontano sempre meno: chi manca e' gia' rimpicciolito a zero dallo shader
    this.mesh.forEach((m, t) => { const { b, n } = m.userData; let q = 0; for (const c of V) { const l = c.l[t], u = Math.min(l.length / 8, n - q); if (u > 0) { b.array.set(u * 8 === l.length ? l : l.subarray(0, u * 8), q * 8); q += u; } } m.geometry.instanceCount = q; b.clearUpdateRanges(); b.addUpdateRange(0, q * 8); b.needsUpdate = true; });
  }
}
