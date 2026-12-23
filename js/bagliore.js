// Disegno fuori schermo con alone di luce e raggi di sole. Gli shader scrivono nell'alfa quanto un punto e' piu' chiaro del bianco
// (1 = niente, 0 = abbagliante: vedi chiudi() in gfx.js), qui si raccoglie, si sfuma a passi sempre piu' piccoli e si somma all'immagine.
import * as THREE from 'three';
import { SUN_DIR } from './gfx.js';

const VS = 'varying vec2 v; void main() { v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const passo = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
const bersaglio = () => new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, generateMipmaps: false });

export class Bagliore {
  constructor(R, campioni = 4) {
    this.R = R; this.rt = new THREE.WebGLRenderTarget(4, 4, { samples: campioni, generateMipmaps: false }); this.n = campioni; this.giu = [0, 1, 2, 3].map(bersaglio); this.rg = bersaglio();
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); this.q = new THREE.Mesh(g); this.q.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.q); this.c = new THREE.Camera();
    const T = (n) => ({ value: null }), P = () => ({ value: new THREE.Vector2() });
    this.scegli = passo(`uniform sampler2D uS; uniform vec2 uP; varying vec2 v; vec4 t(vec2 o) { vec4 c = texture2D(uS, v + o * uP); float m = min(c.r, min(c.g, c.b)), e = max(1.0 - c.a, smoothstep(.95, 1.0, m) * .5); return vec4(c.rgb * e, e); }
      void main() { gl_FragColor = (t(vec2(-1.0, -1.0)) + t(vec2(1.0, -1.0)) + t(vec2(-1.0, 1.0)) + t(vec2(1.0, 1.0))) * .25; }`, { uS: T(), uP: P() });
    this.scendi = passo(`uniform sampler2D uS; uniform vec2 uP; varying vec2 v; void main() { gl_FragColor = texture2D(uS, v) * .5 + (texture2D(uS, v + uP * vec2(-1.0, -1.0)) + texture2D(uS, v + uP * vec2(1.0, -1.0)) + texture2D(uS, v + uP * vec2(-1.0, 1.0)) + texture2D(uS, v + uP)) * .125; }`, { uS: T(), uP: P() });
    this.sali = passo(`uniform sampler2D uS; uniform vec2 uP; varying vec2 v; void main() { gl_FragColor = (texture2D(uS, v + uP * vec2(-.5, -.5)) + texture2D(uS, v + uP * vec2(.5, -.5)) + texture2D(uS, v + uP * vec2(-.5, .5)) + texture2D(uS, v + uP * .5)) * .25; }`, { uS: T(), uP: P() }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
    // raggi: dal punto si cammina verso il sole; dove qualcosa lo copre la luce manca
    this.raggi = passo(`uniform sampler2D uS; uniform vec3 uSole; varying vec2 v; void main() { vec2 d = (uSole.xy - v) / 18.0; float o = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), s = 0.0, w = 1.0; for (int i = 0; i < 16; i++) { s += texture2D(uS, clamp(v + d * (float(i) + o), 0.0, 1.0)).a * w; w *= .94; } gl_FragColor = vec4(s / 10.5); }`, { uS: T(), uSole: { value: new THREE.Vector3() } });
    this.fine = passo(`uniform sampler2D uS, uB, uG; uniform vec3 uK; varying vec2 v; void main() { vec3 c = texture2D(uS, v).rgb, b = texture2D(uB, v).rgb * uK.x + vec3(1.0, .80, .52) * texture2D(uG, v).r * uK.y; gl_FragColor = vec4(1.0 - (1.0 - c) * (1.0 - min(b, vec3(.92))), 1.0); }`, { uS: T(), uB: T(), uG: T(), uK: { value: new THREE.Vector3(.36, 0, 0) } });
    this.p = new THREE.Vector3(); this.f = new THREE.Vector3();
  }
  size(w, h, k) { w = Math.max(8, Math.round(w * k)); h = Math.max(8, Math.round(h * k)); if (this.rt.width === w && this.rt.height === h) return; this.rt.setSize(w, h); this.giu.forEach((t, i) => t.setSize(Math.max(2, w >> i + 2), Math.max(2, h >> i + 2))); this.rg.setSize(Math.max(2, w >> 3), Math.max(2, h >> 3)); }
  // da qui in poi si disegna fuori schermo; samples a zero: la fusione dei campioni si fa una volta sola, in chiudi()
  apri() { this.rt.samples = this.n; this.R.setRenderTarget(this.rt); this.rt.samples = 0; }
  passa(m, a, b, px) { m.uniforms.uS.value = a.texture; if (px && m.uniforms.uP) m.uniforms.uP.value.set(1 / a.width, 1 / a.height); this.q.material = m; this.R.setRenderTarget(b); this.R.render(this.s, this.c); }
  chiudi(cam) {
    const R = this.R, gl = R.getContext(), t = this.rt, P = R.properties.get(t); t.samples = this.n;
    if (P.__webglMultisampledFramebuffer) { R.state.bindFramebuffer(gl.READ_FRAMEBUFFER, P.__webglMultisampledFramebuffer); R.state.bindFramebuffer(gl.DRAW_FRAMEBUFFER, P.__webglFramebuffer); gl.blitFramebuffer(0, 0, t.width, t.height, 0, 0, t.width, t.height, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]); }      // la profondita' non serve piu': i telefoni risparmiano memoria
    const G = this.giu; this.passa(this.scegli, t, G[0], 1); for (let i = 1; i < 4; i++) this.passa(this.scendi, G[i - 1], G[i], 1);
    const a = this.f.set(0, 0, -1).transformDirection(cam.matrixWorld).dot(SUN_DIR), k = THREE.MathUtils.smoothstep(a, .35, .85); if (k > .01) { this.p.copy(SUN_DIR).multiplyScalar(500).add(cam.position).project(cam); this.raggi.uniforms.uSole.value.set(this.p.x * .5 + .5, this.p.y * .5 + .5, 0); this.passa(this.raggi, G[0], this.rg); }
    for (let i = 3; i > 0; i--) this.passa(this.sali, G[i], G[i - 1], 1);
    const u = this.fine.uniforms; u.uB.value = G[0].texture; u.uG.value = this.rg.texture; u.uK.value.y = k * .20; this.passa(this.fine, t, null);
  }
}
