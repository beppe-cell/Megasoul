// I due fondali disegnati attorno alle figure. Il segno e' uno solo, il cerchio della zona:
// Cerchio (menu): il mondo si vede dentro il cerchio, fuori e' campo pieno con le curve di livello, e il personaggio esce dal bordo.
// Palco (negozio): scena a parte col mondo spento, campo di colore, disco piu' chiaro dietro la figura, pedana e luce di taglio.
import * as THREE from 'three';
import { U } from './gfx.js';

const V = window.ASSET_V || '', FERMO = matchMedia('(prefers-reduced-motion:reduce)').matches;
const CAMPO = '#f2551f', LATO = 900;   // colore fuori zona e lato in punti del disegno delle curve: gli stessi di css/menu.css
let curve = null; const linee = () => { if (!curve) { curve = new THREE.TextureLoader().load(`assets/ui/curve.webp${V}`); curve.wrapS = curve.wrapT = THREE.RepeatWrapping; curve.flipY = false; } return curve; };
const colore = (h) => { const n = parseInt(h.slice(1), 16); return new THREE.Vector3(n >> 16, n >> 8 & 255, n & 255).divideScalar(255); };
const GRANA = '(fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 220.0', a = new THREE.Vector3(), b = new THREE.Vector3();

export class Cerchio {
  constructor(R) {
    this.R = R; this.k = new THREE.Vector3(); this.da = new THREE.Vector3(); this.a = new THREE.Vector3(); this.t = 1; this.dura = 1; this.f0 = new THREE.Vector3(); this.f1 = new THREE.Vector3(); this.i0 = new THREE.Vector3(); this.i1 = new THREE.Vector3(); this.tit = 0; this.titA = 0;
    this.u = { uK: { value: this.k }, uH: { value: 1 }, uP: { value: 1 }, uT: { value: 0 }, uG: { value: 0 }, uN: { value: .2 }, tC: { value: linee() }, uC: { value: colore(CAMPO) }, uI: { value: new THREE.Vector3() }, tT: { value: null }, uR: { value: new THREE.Vector4(0, 0, 1, 1) }, uV: { value: 0 } };
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: this.u, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */`uniform vec3 uK, uC, uI; uniform vec4 uR; uniform float uH, uP, uT, uG, uV, uN; uniform sampler2D tC, tT;
        float riga(float d, float w) { return 1.0 - smoothstep(w - .5 / uP, w + .5 / uP, abs(d)); }
        void main() {
          vec2 p = vec2(gl_FragCoord.x, 0.0) / uP; p.y = uH - gl_FragCoord.y / uP; vec2 q = p - uK.xy; float r = length(q), d = r - uK.z + 4.0 * step(uK.z, 2.0), an = atan(q.y, q.x) / 6.2831853, fuori = smoothstep(-.6, .6, d * uP);
          if (uG > .5 && q.y < 0.0) discard;
          vec3 cr = vec3(.945, .91, .84), c = mix(uC, uI, uN * texture2D(tC, p / ${LATO.toFixed(1)}).a);
          float l = riga(d - 11.0, .8) * step(.5, fract(an * 60.0 + uT * .15)); l = max(l, riga(d - 11.0, 2.2) * step(.965, fract(an * 4.0 + .5))) * smoothstep(8.0, 40.0, uK.z);
          c = mix(c, mix(cr, uI, step(.6, uC.b)), l * .85);
          // titolo: scuro sul campo, del colore del campo dove entra nel cerchio
          vec2 t = (p - uR.xy) / uR.zw; float k = t.x > 0.0 && t.y > 0.0 && t.x < 1.0 && t.y < 1.0 ? texture2D(tT, t).a * uV : 0.0;
          c = mix(mix(c, uI, k), uC, 1.0 - fuori);
          gl_FragColor = vec4(c + ${GRANA}, max(fuori, k));
        }` })); this.m.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.m); this.c = new THREE.Camera(); this.x = document.createElement('canvas').getContext('2d');
  }
  // legge posto e colore dal segnaposto .zc della schermata: l'impaginazione sta tutta nel foglio di stile
  legge(sez) { const e = sez.querySelector('.zc'), q = e.getBoundingClientRect(), n = getComputedStyle(e), v = (c, o) => { const m = c.match(/[\d.]+/g).map(Number); return o.set(m[0], m[1], m[2]).divideScalar(255); }; v(n.backgroundColor, this.f1); v(n.color, this.i1); return [q.left + q.width / 2, q.top + q.height / 2, q.width / 2]; }
  // porta il cerchio al segnaposto in tanti secondi; s = 0 subito. da: raggio di partenza
  va(sez, s = 0, da) { const [x, y, r] = this.legge(sez); if (da !== undefined) this.k.set(x, y, da); this.da.copy(this.k); this.f0.copy(this.u.uC.value); this.i0.copy(this.u.uI.value); this.a.set(x, y, r); this.dura = FERMO ? 0 : s; this.t0 = performance.now(); this.v0 = this.u.uV.value; this.t = this.dura ? 0 : 1; if (this.t) { this.k.copy(this.a); this.u.uC.value.copy(this.f1); this.u.uI.value.copy(this.i1); } this.titolo(sez.querySelector('h1')); }
  // il titolo e' disegnato qui, fra il mondo e la figura: stesse righe, stesso carattere e stesso posto dell'h1 della pagina, che resta li' trasparente
  titolo(h) {
    this.titA = h ? 1 : 0; if (!h) return; const q = h.getBoundingClientRect(), n = getComputedStyle(h), fs = parseFloat(n.fontSize), p = Math.min(2, devicePixelRatio || 1), x = this.x, m = fs * .2, W = Math.ceil((q.width + 2 * m) * p), H = Math.ceil((q.height + 2 * m) * p); if (!q.width) return; const chi = [W, H, q.left, q.top, fs].join(); if (chi === this.chi) return; this.chi = chi;
    x.canvas.width = W; x.canvas.height = H; x.scale(p, p); x.font = `${n.fontStyle} ${n.fontWeight} ${fs}px ${n.fontFamily}`; x.fillStyle = '#fff'; for (const l of h.children) { const b = l.getBoundingClientRect(), e = x.measureText(l.textContent), A = e.fontBoundingBoxAscent, D = e.fontBoundingBoxDescent; x.fillText(l.textContent.toUpperCase(), b.left - q.left + m, b.top - q.top + m + (b.height - A - D) / 2 + A); }
    const u = this.u; if (u.tT.value) u.tT.value.dispose(); const t = u.tT.value = new THREE.CanvasTexture(x.canvas); t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; u.uR.value.set(q.left - m, q.top - m, q.width + 2 * m, q.height + 2 * m);
  }
  passo(dt) { const u = this.u; u.uT.value += dt; if (this.t >= 1) u.uV.value = this.titA; else { this.t = Math.min(1, (performance.now() - this.t0) / 1000 / this.dura); const e = 1 - (1 - this.t) ** 4; this.k.lerpVectors(this.da, this.a, e); u.uV.value = this.v0 + (this.titA - this.v0) * Math.min(1, e * 1.5); u.uC.value.lerpVectors(this.f0, this.f1, e); u.uI.value.lerpVectors(this.i0, this.i1, e); } u.uN.value = u.uC.value.z > .6 ? .10 : .17; }
  // mondo (solo dentro il cerchio, il resto non si disegna nemmeno), campo e titolo, poi la figura davanti a tutto: in alto esce dal bordo, in basso la taglia il cerchio
  disegna(scena, cam, figura, alone) {
    const R = this.R, H = innerHeight, u = this.u, t = alone && alone.rt, p = (t ? alone.alto : R.domElement.height) / H, k = this.k, z = t ? 1 : R.getPixelRatio(); u.uP.value = p; u.uH.value = H;
    if (k.z < 2) { u.uG.value = 0; R.render(this.s, this.c); return; }      // le schermate senza cerchio: solo il campo
    const x = Math.max(0, Math.floor((k.x - k.z - 1) * p)), y = Math.max(0, Math.floor((H - k.y - k.z - 1) * p)), w = Math.ceil((k.z * 2 + 3) * p), taglia = (si) => { if (t) { t.scissor.set(x, y, w, w); t.scissorTest = si; alone.apri(); } else { R.setScissor(x / z, y / z, w / z, w / z); R.setScissorTest(si); } };
    figura.visible = false; taglia(true); R.render(scena, cam); taglia(false); figura.visible = true; u.uG.value = 0; R.render(this.s, this.c); R.clearDepth(); R.render(figura, cam); u.uG.value = 1; R.render(this.s, this.c);
  }
}

const DIETRO = 3.2;
// campo e disco per ogni grado di rarita': gli stessi colori delle schede in css/menu.css
export const TINTE = { r0: ['#93a7a0', '#c6d2c8'], r1: ['#2c8a57', '#83cf8b'], r2: ['#2361cf', '#7fb2fb'], r3: ['#6a39cc', '#b593fb'], r4: ['#f0a013', '#ffd566'] };
export class Palco {
  constructor() {
    this.scena = new THREE.Scene(); this.t = 0; this.f = 0; this.e = 0; const z = () => ({ value: new THREE.Vector3() });
    const u = this.u = { uC: z(), uD: z(), uC0: z(), uD0: z(), uT: { value: 0 }, uE: { value: 1 }, uF: { value: 0 }, uP: { value: 1 }, uAl: U.uAl, tC: { value: null } };
    // v e' misurato in mezze altezze della parte libera dello schermo: il disco sta sempre attorno alla figura
    this.fondo = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthWrite: false,
      vertexShader: 'varying vec2 v; void main() { v = position.xy * 7.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */`uniform vec3 uC, uD, uC0, uD0; uniform float uT, uE, uF, uAl; uniform sampler2D tC; varying vec2 v;
        float orlo(float d) { float e = fwidth(d) * .75 + 1e-5; return smoothstep(e, -e, d); }
        void main() {
          float r = length(v), an = atan(v.y, v.x) / 6.2831853, tc = texture2D(tC, v * vec2(.21, -.21) + .5).a, R = .74;
          // il colore nuovo entra allargandosi dal centro, sopra a quello di prima
          float g = uE * 4.2; vec3 C = mix(uC0, uC, orlo(r - g)), c = C * (1.0 - .16 * tc);
          vec3 d0 = mix(uD0, uD, orlo(r - g)); float k = R * mix(.90, 1.0, smoothstep(0.0, 1.0, uE)) * (1.0 + uF * (1.0 - uF) * 1.1);
          c = mix(c, d0 * (.90 + .14 * (v.y * .5 + .5)), orlo(r - k));
          float w = fwidth(r) * .7; c = mix(c, vec3(.945, .91, .84), .75 * (1.0 - smoothstep(w, w * 2.2, abs(r - R - .055))) * step(.5, fract(an * 60.0 + uT * .15)));
          // acquisto: anelli che partono dal disco
          for (int i = 0; i < 3; i++) { float q = uF * 1.25 - float(i) * .12; c = mix(c, vec3(.97, .94, .88), step(.001, uF) * step(0.0, q) * orlo(abs(r - R - q * 2.2) - .035 * (1.0 - q)) * (1.0 - smoothstep(.5, 1.0, q))); }
          gl_FragColor = vec4(c + ${GRANA}, 1.0);
        }` })); this.fondo.renderOrder = -2; this.fondo.frustumCulled = false; this.scena.add(this.fondo);
    // pedana a tinte piatte, con l'ombra dei piedi
    this.pedana = new THREE.Mesh(new THREE.LatheGeometry([[0, 0], [.66, 0], [.66, -.09], [0, -.09]].map(([x, y]) => new THREE.Vector2(x, y)), 96), new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide,
      vertexShader: 'varying vec3 p; void main() { p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform vec3 uC, uD; varying vec3 p; void main() { float r = length(p.xz), t = step(-.002, p.y), w = fwidth(r); vec3 c = mix(uC * .62, mix(uC, uD, .30), t); c = mix(c, uD, t * smoothstep(.560 - w, .560, r) * smoothstep(.590 + w, .590, r)); c *= 1.0 - .62 * t * exp(-dot(p.xz, p.xz) / .055); gl_FragColor = vec4(c, 1.0); }` })); this.scena.add(this.pedana);
  }
  // mondo spento: niente nebbia ne' zona, e la vampata diventa la luce di taglio
  accendi() { if (this.su) return; this.su = { n: U.uFog.value.w, f: U.uFosch.value.x, z: U.uZone.value.w }; U.uFog.value.w = U.uFosch.value.x = U.uZone.value.w = U.uShadowOn.value = 0; this.u.tC.value = linee(); this.primo = true; }
  spegni() { if (!this.su) return; U.uFog.value.w = this.su.n; U.uFosch.value.x = this.su.f; U.uZone.value.w = this.su.z; U.uFl.value.w = 0; U.uFlC.value.set(1, .64, .32); this.su = null; }
  tinta([c, d]) { const u = this.u; if (this.h === c + d && !this.primo) return; this.h = c + d; u.uC0.value.copy(u.uC.value); u.uD0.value.copy(u.uD.value); u.uC.value.copy(colore(c)); u.uD.value.copy(colore(d)); if (this.primo) { this.primo = false; u.uC0.value.copy(colore(CAMPO)); u.uD0.value.copy(u.uC0.value); } this.e = 0; }
  festa() { this.f = .001; }
  // pedana piu' larga per chi si stende o gira molto
  larga(k, dt) { const s = this.pedana.scale; s.x = s.z = s.x + (k - s.x) * (1 - Math.exp(-7 * dt)); }
  // c: punto guardato, h: mezza altezza visibile li', piedi: la pedana serve solo a figura intera
  frame(cam, c, h, piedi, dt) {
    const u = this.u; this.t += dt; if (this.f) this.f = this.f >= 1 ? 0 : Math.min(1, this.f + dt * 1.1); this.e = Math.min(1, this.e + dt * 1.7); u.uT.value = this.t; u.uF.value = this.f; u.uE.value = FERMO ? 1 : 1 - (1 - this.e) ** 3;
    a.subVectors(c, cam.position); const d = a.length(); a.divideScalar(d); this.fondo.position.copy(c).addScaledVector(a, DIETRO); this.fondo.quaternion.copy(cam.quaternion); this.fondo.scale.setScalar(h * (d + DIETRO) / d * 7); this.pedana.visible = piedi;
    b.set(-a.z, 0, a.x).normalize(); const k = Math.max(.35, Math.min(1, h)); U.uFl.value.set(c.x + a.x * .85 * k + b.x * .62 * k, c.y + .75 * k, c.z + a.z * .85 * k + b.z * .62 * k, (3.0 + (this.f ? 6 * (1 - this.f) : 0)) * k * k); U.uFlC.value.copy(u.uD.value).multiplyScalar(.8).addScalar(.22);
  }
}
