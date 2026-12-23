// Emote: caricamento delle clip, oggetti di scena lungo la loro traiettoria, effetti attorno a chi balla.
// Tutto sta nel riferimento della figura (piedi a zero, davanti -z): cosi' va bene in partita e nel negozio.
import * as THREE from 'three';
import { M } from './models.js';
import { parseAnim } from './pose.js';

const V = window.ASSET_V || '';
let arrivo = null;
export const emotePronte = (u = `assets/models/emote.bin${V}`) => arrivo ||= fetch(u).then((r) => { if (!r.ok) throw new Error('emote: ' + r.status); return r.arrayBuffer(); }).then((b) => { M.emote = parseAnim(b); }).catch((e) => { arrivo = null; throw e; });
export const clipDi = (k) => M.emote.clips[k];
export const pronta = (k) => !!M.emote && !!M.emote.clips[k];
// secondi di un giro della clip
export const giroDi = (k) => { const c = clipDi(k); return c.n / (c.f || M.emote.fps); };

// oggetto di scena: fermo su un osso, oppure lungo la sua traiettoria (posizione, giro, inclinazione, grandezza) rispetto ai piedi
const Y = new THREE.Vector3(0, 1, 0), X = new THREE.Vector3(1, 0, 0), q1 = new THREE.Quaternion(), a = new THREE.Vector3(), b = new THREE.Vector3();
export function segui(m, c, f) {
  const T = c.s.t, n = T.length, k = ((f % n) + n) % n, i = k | 0, a = T[i], b = T[(i + 1) % n], u = k - i, v = (j) => a[j] + (b[j] - a[j]) * u; m.position.set(v(0), v(1), v(2));
  const g = i === n - 1 ? a[3] + (a[3] - T[i - 1][3]) * u : v(3); m.quaternion.setFromAxisAngle(X, v(4)).multiply(q1.setFromAxisAngle(Y, g)); m.scale.setScalar(v(5));
}

// --- effetti: poche decine di figurine piatte per chi balla, piu' un disco disegnato dallo shader
export const UH = { value: 700 };               // mezza altezza dello schermo in punti
const N = 84, SOFFIO = 0, CUORE = 1, NOTA = 2, CARTA = 3, STELLA = 4, GOCCIA = 5;
const PT = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uH: UH },
  vertexShader: 'attribute vec4 aC; attribute vec3 aS; uniform float uH; varying vec4 c; varying vec2 s; void main() { c = aC; s = aS.yz; vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = c.a > 0.0 ? aS.x * 2.0 * uH * projectionMatrix[1][1] / max(.1, -p.z) : 0.0; }',
  fragmentShader: /* glsl */`varying vec4 c; varying vec2 s;
    float orlo(float d) { return clamp(.5 - d / max(fwidth(d), 1e-4), 0.0, 1.0); }
    void main() {
      vec2 p = (gl_PointCoord * 2.0 - 1.0) * vec2(1.0, -1.0); float k, z = cos(s.y), w = sin(s.y);
      if (s.x < .5) { float r = dot(p, p); k = max(0.0, 1.0 - r); k *= k; }
      else if (s.x < 1.5) { p = mat2(z, w, -w, z) * p * 1.28; p.y += .12; float x = abs(p.x), q = x * x + p.y * p.y - .82; k = orlo(q * q * q - x * x * p.y * p.y * p.y); }
      else if (s.x < 2.5) { p = mat2(z, w, -w, z) * p; vec2 e = p - vec2(-.26, -.62); e = mat2(.90, .43, -.43, .90) * e; float d = length(e / vec2(.36, .26)) - 1.0; d = min(d * .26, max(abs(p.x - .03) - .055, abs(p.y - .10) - .74)); vec2 g = p - vec2(.02, .84); d = min(d, max(max(abs(g.y + g.x * .75) - .15, -g.x), g.x - .52)); k = orlo(d); }
      else if (s.x < 3.5) { p = mat2(z, w, -w, z) * p; k = orlo(max(abs(p.x) - .80 * abs(cos(s.y * 2.3)) - .06, abs(p.y) - .46)); }
      else if (s.x < 4.5) { p = mat2(z, w, -w, z) * abs(p); vec2 q = abs(p); k = orlo(sqrt(q.x) + sqrt(q.y) - .96); }
      else { p.y -= -.12; float r = length(p * vec2(1.0 + max(0.0, p.y) * 1.3, .82)); k = orlo(r - .52); }
      if (k * c.a < .01) discard; gl_FragColor = vec4(c.rgb, k * c.a);
    }` });
// disco: 0 anelli che si allargano a terra (aura), 1 alone col bordo tratteggiato della zona dietro la testa, 2 ombra e anello sotto chi e' sospeso
const DISCO = (modo) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, uniforms: { uT: { value: 0 }, uK: { value: 0 } },
  vertexShader: 'varying vec2 v; void main() { v = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: /* glsl */`uniform float uT, uK; varying vec2 v; float riga(float d, float w) { float e = fwidth(d) + 1e-4; return 1.0 - smoothstep(w, w + e, abs(d)); }
    void main() { float r = length(v), an = atan(v.y, v.x) / 6.2831853, k = 0.0; vec3 c = vec3(1.0);
      ${[`for (int i = 0; i < 3; i++) { float q = fract(uT * .9 + float(i) / 3.0); k = max(k, riga(r - .22 - q * .74, .030 * (1.0 - q) + .004) * (1.0 - q)); } c = mix(vec3(1.0, .97, .86), vec3(.45, .86, 1.0), smoothstep(.25, .8, r));`,
    `float s = min(1.0, uK * 1.4), R = .70 * s; k = riga(r - R, .022); k = max(k, riga(r - R - .11, .010) * step(.5, fract(an * 36.0 + uT * .10))); k = max(k, step(R + .17, r) * step(r, R + .17 + .10 * s) * riga((fract(an * 12.0) - .5) * r, .018)); k = max(k, .34 * step(r, R)); c = mix(vec3(1.0, .80, .30), vec3(1.0, .95, .78), step(r, R - .02));`,
    `k = riga(r - .62 - .03 * sin(uT * 1.6), .014) * .9; k = max(k, riga(r - .80, .010) * step(.5, fract(an * 30.0 - uT * .12)) * .8); float o = max(0.0, 1.0 - r / .5) * .55; c = mix(vec3(.05, .05, .08), vec3(1.0, .84, .42), step(.5, r)); k = max(k, o);`][modo]}
      if (k * uK < .01) discard; gl_FragColor = vec4(c, k * uK); }` });
const PIANO = new THREE.PlaneGeometry(2, 2), FESTA = [[.95, .33, .12], [1, .71, .18], [.95, .91, .84], [.17, .54, .34], [.14, .38, .81], [.71, .58, .98]], MUSICA = [[1, .71, .18], [.95, .91, .84], [.95, .33, .12]];
const rn = (x, y) => x + Math.random() * (y - x), uno = (l) => l[(Math.random() * l.length) | 0];

export class Effetto {
  constructor(tipo, root) {
    this.tipo = tipo; this.root = root; this.t = 0; this.k = 0; this.l = []; this.d = []; this.conto = {}; const g = this.geo = new THREE.BufferGeometry(); this.p = new Float32Array(N * 3); this.c = new Float32Array(N * 4); this.s = new Float32Array(N * 3); this.i = 0;
    for (const [n, x, k] of [['position', this.p, 3], ['aC', this.c, 4], ['aS', this.s, 3]]) g.setAttribute(n, new THREE.BufferAttribute(x, k).setUsage(THREE.DynamicDrawUsage)); this.m = new THREE.Points(g, PT); this.m.frustumCulled = false; this.m.renderOrder = 18; root.add(this.m); for (let i = 0; i < N; i++) this.l.push(null);
    if (tipo === 'aura') this.disco(0, 1.25, .03, true); if (tipo === 'alone') { this.disco(1, .62, 1.05, false); this.disco(2, .95, .02, true); }
  }
  disco(modo, r, y, terra) { const m = new THREE.Mesh(PIANO, DISCO(modo)); m.scale.setScalar(r); m.position.y = y; if (terra) m.rotation.x = -Math.PI / 2; m.frustumCulled = false; m.renderOrder = terra ? 7 : 1; this.root.add(m); this.d.push(m); }
  // o: figura, colore, d meta' lato in metri, vita, g peso, a opacita', giro, cresce, freno
  getta(p, v, o) { this.i = (this.i + 1) % N; this.l[this.i] = { p: [p.x, p.y, p.z], v: [v.x, v.y, v.z], t: 0, f: SOFFIO, c: [1, 1, 1], d: .03, vita: 1, g: 0, a: 1, giro: 0, r: Math.random() * 6.28, cresce: 0, freno: 0, onda: 0, ...o }; }
  // ogni tanti secondi, senza dipendere dai fotogrammi
  ogni(n, T, dt, f) { let c = (this.conto[n] ?? T) + dt; while (c >= T) { c -= T; f(); } this.conto[n] = c; }
  // P: posizioni delle ossa, Q: rotazioni; vivo: l'emote e' in corso, t: secondi dall'inizio, T: durata di un giro, ciclo: la clip si ripete. Torna falso quando non c'e' piu' niente da disegnare
  passo(P, Q, vivo, t, T, dt, ciclo = true) {
    this.t += dt; this.k = vivo ? Math.min(1, this.k + dt * 2.5) : Math.max(0, this.k - dt * 5); const E = vivo ? this[this.tipo] : null, giro = ciclo ? Math.floor(t / T) : 0, u = t - giro * T; if (E) { if (giro !== this.gr) { this.gr = giro; this.fatto = 0; } E.call(this, P, Q, u, T, dt); }
    let n = 0; for (let i = 0; i < N; i++) { const o = this.l[i], j = i * 4; if (!o) { this.c[j + 3] = 0; continue; } o.t += dt; if (o.t >= o.vita) { this.l[i] = null; this.c[j + 3] = 0; continue; } n++; const e = Math.exp(-o.freno * dt); o.v[1] -= o.g * dt; for (let k = 0; k < 3; k++) { o.v[k] *= e; o.p[k] += o.v[k] * dt; } o.r += o.giro * dt; const z = o.t / o.vita; if (o.p[1] < .02 && o.g > 0) { o.p[1] = .02; o.v[0] = o.v[1] = o.v[2] = 0; o.giro = 0; }
      this.p[i * 3] = o.p[0] + Math.sin(o.t * 3 + i) * o.onda; this.p[i * 3 + 1] = o.p[1]; this.p[i * 3 + 2] = o.p[2]; this.c.set([...o.c, o.a * Math.min(1, z * 12) * Math.min(1, (1 - z) * 4)], j); this.s.set([(o.d + o.cresce * o.t) * Math.min(1, .4 + z * 6), o.f, o.f === SOFFIO || o.f === GOCCIA ? 0 : o.r], i * 3); }
    for (const k of ['position', 'aC', 'aS']) this.geo.attributes[k].needsUpdate = true; this.m.visible = n > 0;
    for (const m of this.d) { m.visible = this.k > 0; m.material.uniforms.uT.value = this.t; m.material.uniforms.uK.value = this.k; } if (this.tipo === 'alone' && this.d[0]) { this.d[0].position.copy(P.head).addScaledVector(a.set(0, 0, 1).applyQuaternion(Q.chest).setY(0).normalize(), .20).y += .08; this.d[0].quaternion.setFromAxisAngle(Y, Math.atan2(a.x, a.z)); }
    return vivo || n > 0 || this.k > 0;
  }
  lacrime(P, Q, u, T, dt) { this.ogni('l', .045, dt, () => { const s = this.lato = -(this.lato || 1); a.set(s * .034, .075, -.115).applyQuaternion(Q.head).add(P.head); b.set(s * rn(.7, 1.2), rn(.9, 1.5), -rn(.4, .8)).applyQuaternion(Q.head); this.getta(a, b, { f: GOCCIA, c: [.62, .84, 1], d: rn(.016, .026), vita: .75, g: 6 }); }); }
  cuori(P, Q, u, T, dt) { if (u > T * .335 && !this.fatto) { this.fatto = true; a.set(.02, .02, -.18).applyQuaternion(Q.head).add(P.head); this.getta(a, b.set(0, .16, -1.1), { f: CUORE, c: [.95, .16, .20], d: .055, cresce: .055, vita: 1.7, freno: .5, r: 0, onda: .02 }); for (let i = 0; i < 9; i++) this.getta(a, b.set(rn(-.45, .45), rn(.05, .6), rn(-1.2, -.4)), { f: CUORE, c: uno([[.95, .16, .20], [1, .45, .50], [.95, .33, .12]]), d: rn(.018, .034), vita: rn(.9, 1.6), freno: .8, giro: 0, r: rn(-.4, .4), onda: .03 }); } }
  nota(p, su = .5) { this.getta(a.copy(p).add(b.set(rn(-.12, .12), rn(0, .1), -.08)), b.set(rn(-.35, .35), su * rn(.8, 1.2), rn(-.25, .05)), { f: NOTA, c: uno(MUSICA), d: rn(.055, .08), vita: 1.9, freno: .35, r: rn(-.3, .3), onda: .05 }); }
  note(P, Q, u, T, dt) { this.ogni('n', .42, dt, () => this.nota(P.handR)); }
  sonagli(P, Q, u, T, dt) { this.ogni('n', .5, dt, () => this.nota(P.handR, .4)); this.ogni('s', .16, dt, () => this.getta(a.copy(P.handR).add(b.set(rn(-.16, .16), rn(-.05, .2), rn(-.12, .1))), b.set(0, 0, 0), { f: STELLA, c: [1, .93, .70], d: rn(.03, .06), vita: .28, r: 0 })); }
  luccichii(P, Q, u, T, dt) { this.ogni('s', .09, dt, () => { const t = Math.random() * 6.28, r = rn(.35, .8); this.getta(a.set(Math.cos(t) * r, rn(.3, 2.1), Math.sin(t) * r), b.set(0, .1, 0), { f: STELLA, c: uno(FESTA), d: rn(.03, .075), vita: rn(.35, .7), r: 0 }); }); }
  coriandoli(P, Q, u, T) { if (u > T * .27 && !this.fatto) { this.fatto = true; for (let i = 0; i < 66; i++) { const t = Math.random() * 6.28, r = rn(.2, 1.7); this.getta(a.set(rn(-.15, .15), 2.05, rn(-.15, .15)), b.set(Math.cos(t) * r, rn(1.4, 4.2), Math.sin(t) * r), { f: CARTA, c: uno(FESTA), d: rn(.024, .040), vita: rn(2.2, 3.4), g: 2.6, freno: 1.15, giro: rn(-9, 9) }); } } }
  polvere(p, n, k = 1, o = .42) { for (let i = 0; i < n; i++) { const t = i / n * 6.28 + rn(-.3, .3); this.getta(a.set(p.x, .05, p.z), b.set(Math.cos(t), .28, Math.sin(t)).multiplyScalar(rn(.8, 1.3) * k), { c: [.72, .66, .56], d: .07, cresce: .30, vita: rn(.45, .7), a: o, freno: 2.4 }); } }
  // atterraggio: un piede torna giu' dopo essere stato in alto
  tonfo(P) { const y = Math.min(P.footR.y, P.footL.y); if (y > .16) this.alto = true; else if (this.alto && y < .13) { this.alto = false; this.polvere(b.addVectors(P.footR, P.footL).multiplyScalar(.5).clone(), 14, 1.2); } }
  aura(P, Q, u, T, dt) { this.ogni('s', .035, dt, () => { const t = Math.random() * 6.28, r = rn(.30, .95); this.getta(a.set(Math.cos(t) * r, rn(0, .3), Math.sin(t) * r), b.set(0, rn(1.6, 3.2), 0), { f: STELLA, c: uno([[.45, .86, 1], [.95, .97, 1], [1, .90, .55]]), d: rn(.022, .055), vita: rn(.4, .75), r: 0 }); }); this.ogni('p', .13, dt, () => { const q = Math.random() * 6.28; this.polvere({ x: Math.cos(q) * .42, z: Math.sin(q) * .42 }, 2, .7, .16); }); }
  alone(P, Q, u, T, dt) { this.ogni('s', .20, dt, () => { const t = Math.random() * 6.28, r = rn(.35, .7); this.getta(a.set(Math.cos(t) * r, rn(.1, .5), Math.sin(t) * r), b.set(0, rn(.2, .5), 0), { f: STELLA, c: [1, .86, .45], d: rn(.02, .045), vita: rn(1.1, 1.9), r: 0, onda: .03 }); }); }
  // al lancio e alla presa dell'impasto: gli istanti sono quelli di tools/blender/gesti.py
  farina(P, Q, u, T) { const q = u > T * .683 ? 2 : u > T * .317 ? 1 : 0; if (q <= this.fatto) return; this.fatto = q; const c = new THREE.Vector3().addVectors(P.handR, P.handL).multiplyScalar(.5); for (let i = 0; i < 12; i++) this.getta(a.copy(c).add(b.set(rn(-.16, .16), .06, rn(-.14, .10))), b.set(rn(-.55, .55), rn(.10, .55), rn(-.55, .30)), { c: [.97, .95, .90], d: .035, cresce: .17, vita: rn(.5, 1), a: .5, freno: 2 }); }
  togli() { this.m.removeFromParent(); this.geo.dispose(); for (const m of this.d) { m.removeFromParent(); m.material.dispose(); } }
}
