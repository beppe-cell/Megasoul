// Luce volumetrica. All'avvio il mondo si disegna una volta visto dal sole, che non si muove: ne resta la mappa di dove arriva la luce.
// Una seconda mappa, dall'alto, dice quale aria sta al coperto (rosso le case, verde le chiome): li' c'e' piu' pulviscolo e i raggi si vedono.
// Poi, per ogni punto dello schermo, si cammina nell'aria dall'occhio alla superficie e si conta quanta strada e' illuminata: i raggi
// entrano dalle finestre, passano fra le case e fra le foglie. Si calcola a un quarto dei punti; js/bagliore.js lo allarga senza sbavare sui bordi.
import * as THREE from 'three';
import { SUN_DIR } from './gfx.js';

const LARGA = 2560, ALTA = 1548, TETTI = 1024, LONTANO = 90;
const VERTICE = 'varying vec2 v; void main() { v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
export const PROF = 'uniform vec2 uPiani; float prof(float d) { return uPiani.x * uPiani.y / (uPiani.y - d * (uPiani.y - uPiani.x)); } float corta(float z) { return sqrt(min(z / 90.0, 1.0)); }';

export class Sole {
  constructor(world, passi) {
    this.w = world;
    const tela = (w, h) => { const t = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), d = t.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedShortType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; return { t, M: { value: new THREE.Matrix4() } }; };
    this.sole = tela(LARGA, ALTA); this.tetti = new THREE.WebGLRenderTarget(TETTI, TETTI, { depthBuffer: false, generateMipmaps: false });
    this.ingombri = new THREE.WebGLRenderTarget(TETTI * 2, TETTI * 2, { depthBuffer: false, generateMipmaps: false, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });      // venti centimetri a punto: i muri sottili ci devono stare
    this.piani = { value: new THREE.Vector2(.08, 1900) }; const V = () => ({ value: new THREE.Vector3() }), Q = () => ({ value: new THREE.Vector4() });
    const base = { vertexShader: VERTICE, depthTest: false, depthWrite: false };
    this.cammina = new THREE.ShaderMaterial({ ...base, defines: { PASSI: passi }, uniforms: { uZ: { value: null }, uZ_: Q(), uMappa: { value: this.sole.t.depthTexture }, uMs: this.sole.M, uTetti: { value: this.tetti.texture }, uMeta: { value: world.half }, uPiani: this.piani, uPr: Q(), uA: V(), uDx: V(), uDy: V(), uDz: V(), uSole: { value: SUN_DIR } },
      fragmentShader: /* glsl */`
        uniform highp sampler2D uZ; uniform highp sampler2DShadow uMappa; uniform sampler2D uTetti; uniform mat4 uMs; uniform float uMeta; uniform vec4 uZ_, uPr; uniform vec3 uA, uDx, uDy, uDz, uSole; varying vec2 v; ${PROF}
        const float ARIA = .0022, CASE = .30, CHIOME = .08, TETTO = .52;      // quanta luce raccoglie un metro d'aria: all'aperto, e in piu' in casa e sotto gli alberi
        void main() {
          float d = texture2D(uZ, v * uZ_.xy).r, z = d < .02 ? .5 : prof(d); vec2 q = (v * 2.0 - 1.0 + uPr.zw) / uPr.xy; vec3 e = uDx * q.x + uDy * q.y + uDz; float l = length(e), L = min(z * l, ${LONTANO}.0); e /= l;
          vec3 p = (uMs * vec4(uA, 1.0)).xyz, s = mat3(uMs) * e * L, p2 = vec3(uA.xz / (2.0 * uMeta) + .5, uA.y + .4), s2 = vec3(e.xz / (2.0 * uMeta), e.y) * L;
          ivec2 g = ivec2(gl_FragCoord.xy) & 3; float o = (float(((g.x ^ g.y) & 1) * 8 + (g.y & 1) * 4 + (((g.x ^ g.y) >> 1) & 1) * 2 + (g.y >> 1)) + .5) / 16.0, n = 0.0, T = 1.0;      // sedici partenze diverse ogni quattro punti per quattro: la media le annulla
          float c = max(dot(e, uSole), 0.0), c2 = c * c, fase = .60 + 2.0 * (c2 * .35 + c2 * c2 * c2 * .65);      // verso il sole il pulviscolo splende di piu'
          // passi piu' fitti vicino all'occhio; ognuno aggiunge la luce che riceve, velata dall'aria gia' attraversata
          for (int i = 0; i < PASSI; i++) { float a = (float(i) + o) / float(PASSI), h = (.25 + 1.5 * a) * L / float(PASSI); a *= .25 + .75 * a;
            vec3 b = p2 + s2 * a; vec2 t = clamp(textureLod(uTetti, b.xy, 0.0).rg * 63.75 - 8.0 - b.z, 0.0, 1.0); float k = exp(-(ARIA + max(CASE * t.x, CHIOME * t.y)) * h); n += T * (1.0 - k) * mix(fase, 3.4, t.x) * texture(uMappa, p + s * a); T *= k; }
          gl_FragColor = vec4(TETTO * (1.0 - exp(-n / TETTO)), corta(z), 0.0, 1.0);      // con un tetto: chi sta dentro la luce si deve vedere
        }` });
    // toglie la grana dei passi: media di sedici punti, solo fra quelli alla stessa distanza
    this.liscia = new THREE.ShaderMaterial({ ...base, uniforms: { uS: { value: null }, uS_: Q(), uP: { value: new THREE.Vector2() } },
      fragmentShader: /* glsl */`uniform sampler2D uS; uniform vec4 uS_; uniform vec2 uP; varying vec2 v;
        void main() { vec2 q = v * uS_.xy; float z = texture2D(uS, q).g, n = 0.0, w = 0.0; for (int j = -2; j < 2; j++) for (int i = -2; i < 2; i++) { vec2 c = texture2D(uS, clamp(q + vec2(float(i), float(j)) * uP, vec2(0.0), uS_.zw)).rg; float h = max(1.0 - abs(c.g - z) * 14.0, .001); n += c.r * h; w += h; } gl_FragColor = vec4(n / w, z, 0.0, 1.0); }` });
  }
  // il mondo visto dal sole e dall'alto, una volta sola (e di nuovo se il telefono ha tolto la scheda grafica al gioco)
  mappa(R) {
    const w = this.w, h = w.half;
    const s = new THREE.Scene(), VF = 'attribute vec4 aC, aP; attribute vec2 aQ; varying vec4 vU; void main() { float c = cos(aQ.x), s = sin(aQ.x); vec3 p = mat3(c, 0, -s, 0, 1, 0, s, 0, c) * position * aP.w + aP.xyz; vU = vec4(uv.x, 1.0 - uv.y, aC.a, p.y); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }', FF = 'uniform sampler2D uMap; varying vec4 vU; void main() { if (vU.z > .5 && texture2D(uMap, vU.xy).a < .42) discard; ', uMap = w.leaf.uniforms.uMap;
    const mat = (o) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, ...o }), somma = { depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true };      // resta il punto piu' alto
    const VP = 'varying float vY; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vY = w.y; gl_Position = projectionMatrix * viewMatrix * w; }';
    const M = [mat({ colorWrite: false, vertexShader: VP, fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }' }), mat({ colorWrite: false, uniforms: { uMap }, vertexShader: VF, fragmentShader: FF + 'gl_FragColor = vec4(1.0); }' }),
      mat({ ...somma, vertexShader: VP, fragmentShader: 'varying float vY; void main() { gl_FragColor = vec4((vY + 8.0) / 63.75, 0.0, 0.0, 1.0); }' }), mat({ ...somma, uniforms: { uMap }, vertexShader: VF, fragmentShader: FF + 'gl_FragColor = vec4(0.0, (vU.w + 8.0) / 63.75, 0.0, 1.0); }' })];
    const O = [], metti = (m, i, suolo) => { const o = new THREE.Mesh(m.geometry, M[i]); o.matrixAutoUpdate = false; o.matrix.copy(m.matrix); o.frustumCulled = false; s.add(o); O.push([o, i, suolo]); };
    for (const m of w.chunks) metti(m, 0); for (const m of w.tiles) metti(m, 0, true); for (const l of w.piante) metti(l[0], 1);
    const prima = R.getRenderTarget(), cc = R.getClearColor(new THREE.Color()), c = new THREE.OrthographicCamera(), B = new THREE.Box3(), a = new THREE.Vector3();
    c.position.copy(SUN_DIR).multiplyScalar(500); c.lookAt(0, 0, 0); c.updateMatrixWorld(); c.matrixWorldInverse.copy(c.matrixWorld).invert();
    for (const x of [-h, h]) for (const y of [-3, 45]) for (const z of [-h, h]) B.expandByPoint(a.set(x, y, z).applyMatrix4(c.matrixWorldInverse));
    Object.assign(c, { left: B.min.x, right: B.max.x, bottom: B.min.y, top: B.max.y, near: -B.max.z, far: -B.min.z }); c.updateProjectionMatrix();
    this.sole.M.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5 - .12 / (c.far - c.near), 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    R.setRenderTarget(this.sole.t); R.clear(); R.render(s, c);
    // dall'alto: x a destra, z in su, come le coordinate della mappa
    for (const [o, i, suolo] of O) { o.material = M[i + 2]; o.visible = !suolo; }
    c.position.set(0, 0, 0); c.quaternion.identity(); c.updateMatrixWorld(); Object.assign(c, { left: -1, right: 1, bottom: -1, top: 1, near: 0, far: 1 }); c.updateProjectionMatrix(); c.projectionMatrix.set(1 / h, 0, 0, 0, 0, 0, 1 / h, 0, 0, 1e-3, 0, 0, 0, 0, 0, 1);
    R.setRenderTarget(this.tetti); R.setClearColor(0, 1); R.clear(); R.render(s, c);
    // gli ingombri di js/campo.js: come sopra senza le chiome, piu' auto e oggetti, ciascuno con il suo scatolone
    for (const [o, i] of O) if (i) o.visible = false; const co = new THREE.Mesh(w.cose.scatole(), M[2]); co.frustumCulled = false; s.add(co); R.setRenderTarget(this.ingombri); R.clear(); R.render(s, c); co.geometry.dispose(); R.setClearColor(cc, 1);
    R.setRenderTarget(prima); for (const m of M) m.dispose();
  }
  prepara(cam) {
    const u = this.cammina.uniforms, e = cam.matrixWorld.elements, P = cam.projectionMatrix.elements;
    u.uDx.value.set(e[0], e[1], e[2]); u.uDy.value.set(e[4], e[5], e[6]); u.uDz.value.set(-e[8], -e[9], -e[10]); u.uA.value.set(e[12], e[13], e[14]); u.uPr.value.set(P[0], P[5], P[8], P[9]); this.piani.value.set(cam.near, cam.far);
  }
}
