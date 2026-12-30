// Disegno fuori schermo con alone di luce e raggi di sole. Gli shader scrivono nell'alfa quanto un punto e' piu' chiaro del bianco
// (1 = niente, 0 = abbagliante: vedi chiudi() in gfx.js), qui si raccoglie, si sfuma a passi sempre piu' piccoli e si somma all'immagine.
import * as THREE from 'three';
import { SUN_DIR } from './gfx.js';
import { PROF } from './sole.js';
import { ASPETTI, COLORI, tabella } from './colori.js';

// I bersagli hanno sempre la misura piena e se ne usa solo una parte, l'angolo in basso a sinistra: cosi' la risoluzione cambia da un fotogramma
// all'altro senza rifare niente. uS_ e' la parte usata (xy) e l'ultimo punto buono (zw), per ogni immagine letta.
const VS = 'varying vec2 v; void main() { v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0.0, 1.0); }', LEGGI = 'vec4 leggi(sampler2D s, vec4 p, vec2 v) { return texture2D(s, clamp(v * p.xy, vec2(0.0), p.zw)); }\n';
const passo = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: LEGGI + fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
const NETTO = '-.62';      // -.5: morbido, -1: affilato
const bersaglio = () => new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, generateMipmaps: false });

export class Bagliore {
  constructor(R, campioni = 4) {
    this.R = R; this.rt = new THREE.WebGLRenderTarget(4, 4, { samples: campioni, generateMipmaps: false }); this.n = campioni; this.giu = [0, 1, 2, 3].map(bersaglio); this.rg = bersaglio(); this.sole = null; this.acceso = false;
    // la profondita' si legge da js/sole.js per sapere fin dove camminare nell'aria
    const z = this.rt.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType); z.minFilter = z.magFilter = THREE.NearestFilter;
    this.vo = [0, 1].map(() => { const t = bersaglio(); t.texture.minFilter = t.texture.magFilter = THREE.NearestFilter; return t; });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); this.q = new THREE.Mesh(g); this.q.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.q); this.c = new THREE.Camera();
    const T = () => ({ value: null }), P = () => ({ value: new THREE.Vector2() }), Z = () => ({ value: new THREE.Vector4(1, 1, 1, 1) });
    this.scegli = passo(`uniform sampler2D uS; uniform vec4 uS_; uniform vec2 uP; varying vec2 v; vec4 t(vec2 o) { vec4 c = leggi(uS, uS_, v + o * uP); float m = min(c.r, min(c.g, c.b)), e = max(1.0 - c.a, smoothstep(.95, 1.0, m) * .5); return vec4(c.rgb * e, e); }
      void main() { gl_FragColor = (t(vec2(-1.0, -1.0)) + t(vec2(1.0, -1.0)) + t(vec2(-1.0, 1.0)) + t(vec2(1.0, 1.0))) * .25; }`, { uS: T(), uS_: Z(), uP: P() });
    this.scendi = passo(`uniform sampler2D uS; uniform vec4 uS_; uniform vec2 uP; varying vec2 v; void main() { gl_FragColor = leggi(uS, uS_, v) * .5 + (leggi(uS, uS_, v + uP * vec2(-1.0, -1.0)) + leggi(uS, uS_, v + uP * vec2(1.0, -1.0)) + leggi(uS, uS_, v + uP * vec2(-1.0, 1.0)) + leggi(uS, uS_, v + uP)) * .125; }`, { uS: T(), uS_: Z(), uP: P() });
    this.sali = passo(`uniform sampler2D uS; uniform vec4 uS_; uniform vec2 uP; varying vec2 v; void main() { gl_FragColor = (leggi(uS, uS_, v + uP * vec2(-.5, -.5)) + leggi(uS, uS_, v + uP * vec2(.5, -.5)) + leggi(uS, uS_, v + uP * vec2(-.5, .5)) + leggi(uS, uS_, v + uP * .5)) * .25; }`, { uS: T(), uS_: Z(), uP: P() }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
    // raggi: dal punto si cammina verso il sole; dove qualcosa lo copre la luce manca
    this.raggi = passo(`uniform sampler2D uS; uniform vec4 uS_; uniform vec3 uSole; varying vec2 v; void main() { vec2 d = (uSole.xy - v) / 18.0; float o = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), s = 0.0, w = 1.0; for (int i = 0; i < 16; i++) { s += leggi(uS, uS_, clamp(v + d * (float(i) + o), 0.0, 1.0)).a * w; w *= .94; } gl_FragColor = vec4(s / 10.5); }`, { uS: T(), uS_: Z(), uSole: { value: new THREE.Vector3() } });
    // chiusura: la tela e' piu' fitta di quanto si disegna, e l'immagine si allarga con una curva cubica che tiene netti i bordi (nove letture ridotte a cinque)
    this.fine = passo(/* glsl */`uniform sampler2D uS, uB, uG, uV; uniform highp sampler2D uZ; uniform vec4 uS_, uB_, uG_, uPx, uVd; ${PROF} ${COLORI} uniform vec3 uK; varying vec2 v; vec3 t(float x, float y) { return texture2D(uS, clamp(vec2(x, y) * uPx.zw, vec2(0.0), uS_.zw)).rgb; }
      // la luce nell'aria e' calcolata a un quarto dei punti: fra i quattro vicini conta chi sta alla stessa distanza, cosi' i bordi restano netti
      float raggi() {
        float d = texture2D(uZ, v * uS_.xy).r; if (d < .02) return 0.0; float z = corta(prof(d)); vec2 P = v * uVd.xy - .5, i = floor(P), f = P - i; float n = 0.0, w = 0.0;
        for (int k = 0; k < 4; k++) { vec2 o = vec2(float(k & 1), float(k >> 1)), a = texture2D(uV, (clamp(i + o, vec2(0.0), uVd.xy - 1.0) + .5) * uVd.zw).rg, b = mix(1.0 - f, f, o); float h = (b.x * b.y + .01) / (.012 + abs(a.g - z)); n += a.r * h; w += h; }
        return n / w;
      }
      void main() {
        vec2 P = v * uPx.xy, i = floor(P - .5) + .5, f = P - i, g = f * f, h = g * f; const float A = ${NETTO};
        vec2 w0 = A * (h - 2.0 * g + f), w1 = (A + 2.0) * h - (A + 3.0) * g + 1.0, w3 = A * (g - h), wm = 1.0 - w0 - w1 - w3, w = w1 + wm, m = i + wm / w;
        vec3 q = t(m.x, m.y), a = t(m.x, i.y - 1.0), b = t(i.x - 1.0, m.y), d = t(i.x + 2.0, m.y), e = t(m.x, i.y + 2.0); vec4 k = vec4(w.x * w0.y, w0.x * w.y, w3.x * w.y, w.x * w3.y); float kq = w.x * w.y;
        vec3 c = (q * kq + a * k.x + b * k.y + d * k.z + e * k.w) / (kq + k.x + k.y + k.z + k.w); c = mix(c, clamp(c, min(q, min(min(a, b), min(d, e))), max(q, max(max(a, b), max(d, e)))), .7);      // niente aloni attorno ai contrasti forti
        vec3 l = leggi(uB, uB_, v).rgb * uK.x + vec3(1.0, .80, .52) * leggi(uG, uG_, v).r * uK.y; if (uK.z > 0.0) l += vec3(1.0, .82, .58) * raggi() * uK.z; gl_FragColor = vec4(colori(1.0 - (1.0 - c) * (1.0 - min(l, vec3(.92)))), 1.0);
      }`, { uS: T(), uB: T(), uG: T(), uS_: Z(), uB_: Z(), uG_: Z(), uPx: Z(), uV: T(), uVd: Z(), uZ: T(), uPiani: { value: new THREE.Vector2(.08, 1900) }, uK: { value: new THREE.Vector3(.36, 0, 0) }, uLa: { value: tabella(ASPETTI.partita) }, uLb: { value: tabella(ASPETTI.spento) }, uCol: { value: new THREE.Vector2() } });
    this.p = new THREE.Vector3(); this.f = new THREE.Vector3();
  }
  // w, h: misura piena; k: quanta se ne usa adesso
  size(w, h, k) {
    w = Math.max(8, Math.round(w)); h = Math.max(8, Math.round(h)); const l = [[this.rt, 0], ...this.giu.map((t, i) => [t, i + 2]), [this.rg, 3], [this.vo[0], 2], [this.vo[1], 2]], W = Math.round(w * k), H = Math.round(h * k);
    for (const [t, n] of l) { const a = Math.max(2, w >> n), b = Math.max(2, h >> n), x = Math.max(2, W >> n), y = Math.max(2, H >> n); if (t.width !== a || t.height !== b) t.setSize(a, b); t.viewport.set(0, 0, x, y); t.scissor.set(0, 0, x, y); t.scissorTest = k < 1; (t.uso ||= new THREE.Vector4()).set(x / a, y / b, (x - .5) / a, (y - .5) / b); }
    this.alto = this.rt.viewport.w;
  }
  // da qui in poi si disegna fuori schermo; samples a zero: la fusione dei campioni si fa una volta sola, in chiudi()
  apri() { this.rt.samples = this.n; this.R.setRenderTarget(this.rt); this.rt.samples = 0; }
  passa(m, a, b, px) { m.uniforms.uS.value = a.texture; m.uniforms.uS_.value.copy(a.uso); if (px && m.uniforms.uP) m.uniforms.uP.value.set(1 / a.viewport.z, 1 / a.viewport.w); this.q.material = m; this.R.setRenderTarget(b); this.R.render(this.s, this.c); }
  // l'arma in mano si disegna dopo il mondo e gli sta sempre davanti: le tocca la fetta di profondita' piu' vicina, cosi' quella del mondo resta leggibile
  davanti(si) { this.R.getContext().depthRange(0, si ? .02 : 1); }
  chiudi(cam, aria = false) {
    const R = this.R, gl = R.getContext(), t = this.rt, P = R.properties.get(t), w = t.viewport.z, h = t.viewport.w; t.samples = this.n;
    if (P.__webglMultisampledFramebuffer) { R.state.bindFramebuffer(gl.READ_FRAMEBUFFER, P.__webglMultisampledFramebuffer); R.state.bindFramebuffer(gl.DRAW_FRAMEBUFFER, P.__webglFramebuffer); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT | (aria ? gl.DEPTH_BUFFER_BIT : 0), gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]); }      // la profondita' non serve piu': i telefoni risparmiano memoria
    const G = this.giu; this.passa(this.scegli, t, G[0], 1); for (let i = 1; i < 4; i++) this.passa(this.scendi, G[i - 1], G[i], 1);
    const a = this.f.set(0, 0, -1).transformDirection(cam.matrixWorld).dot(SUN_DIR), k = THREE.MathUtils.smoothstep(a, .35, .85); if (!aria && k > .01) { this.p.copy(SUN_DIR).multiplyScalar(500).add(cam.position).project(cam); this.raggi.uniforms.uSole.value.set(this.p.x * .5 + .5, this.p.y * .5 + .5, 0); this.passa(this.raggi, G[0], this.rg); }
    if (aria) {
      const S = this.sole, u = S.cammina.uniforms, [a, b] = this.vo; S.prepara(cam); u.uZ.value = t.depthTexture; u.uZ_.value.copy(t.uso); this.q.material = S.cammina; R.setRenderTarget(a); R.render(this.s, this.c);
      const l = S.liscia.uniforms; l.uS.value = a.texture; l.uS_.value.copy(a.uso); l.uP.value.set(1 / a.width, 1 / a.height); this.q.material = S.liscia; R.setRenderTarget(b); R.render(this.s, this.c);
      const f = this.fine.uniforms; f.uV.value = b.texture; f.uVd.value.set(b.viewport.z, b.viewport.w, 1 / b.width, 1 / b.height); f.uZ.value = t.depthTexture; f.uPiani.value.copy(S.piani.value);
    }
    for (let i = 3; i > 0; i--) this.passa(this.sali, G[i], G[i - 1], 1);
    const u = this.fine.uniforms; u.uB.value = G[0].texture; u.uG.value = this.rg.texture; u.uB_.value.copy(G[0].uso); u.uG_.value.copy(this.rg.uso); u.uK.value.y = aria ? 0 : k * .20; u.uK.value.z = aria ? 1 : 0; u.uPx.value.set(w, h, 1 / t.width, 1 / t.height); this.passa(this.fine, t, null);
  }
}
