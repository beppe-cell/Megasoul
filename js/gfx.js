// Renderer, luce comune, materiali: mondo con luce cotta, terreno, mare, cielo, oggetti in movimento.
import * as THREE from 'three';

export const SUN_DIR = (() => {            // verso il sole: sud-ovest, 32 gradi (gli stessi della cottura)
  const el = 32 * Math.PI / 180, az = 222 * Math.PI / 180;
  return new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
})();
export const SUN_COL = new THREE.Vector3(1.0, 0.81, 0.58).multiplyScalar(3.7 / Math.PI);

// uniform condivisi da tutti i materiali
export const U = {
  uSunDir: { value: SUN_DIR }, uSunCol: { value: SUN_COL }, uTime: { value: 0 },
  uFog: { value: new THREE.Vector4(0.56, 0.68, 0.85, 0.00105) }, uFogSun: { value: new THREE.Vector3(1.12, 0.86, 0.58) },
  uExpo: { value: 1.12 }, uShadow: { value: null }, uPen: { value: null }, uShadowM: { value: new THREE.Matrix4() }, uShadowOn: { value: 0 },
  uSky: { value: null }, uSkyK: { value: 1 }, uFl: { value: new THREE.Vector4(0, 0, 0, 0) }, uFlC: { value: new THREE.Vector3(1, .64, .32) },   // uFl: vampata piu' vicina, posto e forza; uFlC: colore
  uZone: { value: new THREE.Vector4(0, 0, 9999, 0) },
  uNoi: { value: noiseTex() },
  uAl: { value: 0 },                                          // 1: l'alfa porta all'alone quanto il punto supera il bianco
  uVento: { value: new THREE.Vector4() },                     // scorrimento: xy nuvole, zw foschia
  uFosch: { value: new THREE.Vector3(.0030, 2.0, 6.0) },      // foschia bassa: densita' al metro, quota di base, spessore
};
// luce che si somma: sullo schermo aggiunge colore, nell'alfa segna quanto deve fare alone
export const LUCE = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
export function vento(t) { U.uVento.value.set(3.1 + t * .16, 7.7 + t * .095, t * .10, -t * .06); }

// Rumore morbido gia' interpolato, quattro in una lettura sola: r e a semplici, g e b a tre ottave. 128 celle su 512 pixel, si ripete.
function noiseTex() {
  const n = 128, s = 512, d = new Uint8Array(s * s * 4); let r = 20077;
  const grid = () => { const c = new Float32Array(n * n); for (let i = 0; i < c.length; i++) { r = (Math.imul(r, 1664525) + 1013904223) >>> 0; c[i] = r / 4294967296; } return c; };
  const layer = (c, k, add) => {          // k pixel per cella
    const m = s / k, w = Array.from({ length: k }, (_, i) => { const f = (i + .5) / k; return f * f * (3 - 2 * f); });
    for (let y = 0; y < s; y++) { const j0 = ((y / k) | 0) * n, j1 = ((((y / k) | 0) + 1) % m) * n, v = w[y % k];
      for (let x = 0; x < s; x++) { const i = (x / k) | 0, i1 = (i + 1) % m, u = w[x % k]; add(y * s + x, (c[j0 + i] * (1 - u) + c[j0 + i1] * u) * (1 - v) + (c[j1 + i] * (1 - u) + c[j1 + i1] * u) * v); } }
  };
  for (const ch of [0, 3]) layer(grid(), 4, (i, v) => { d[i * 4 + ch] = v * 255; });
  for (const ch of [1, 2]) {
    const f = new Float32Array(s * s); for (const [k, w] of [[16, .58], [8, .27], [4, .15]]) layer(grid(), k, (i, v) => { f[i] += v * w; });
    for (let i = 0; i < f.length; i++) d[i * 4 + ch] = Math.min(255, Math.max(0, (f[i] - .5) * 1.25 + .5) * 255);
  }
  noiseTex.d = d;
  const t = new THREE.DataTexture(d, s, s, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

// Ombra delle nuvole in un punto, la stessa di nube() negli shader: serve a personaggi e arma in mano.
export function nubeAt(p) {
  const v = U.uVento.value, k = p.y / SUN_DIR.y, x = ((p.x - SUN_DIR.x * k) * .035 + v.x) * 4 - .5, y = ((p.z - SUN_DIR.z * k) * .035 + v.y) * 4 - .5, i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j;
  const g = (i, j) => noiseTex.d[((j & 511) * 512 + (i & 511)) * 4 + 1] / 255, n = (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b, t = Math.min(1, Math.max(0, (n - .50) / .17));
  return 1 - .60 * t * t * (3 - 2 * t);
}

export const NUBE = 'float nube(vec3 p) { return 1.0 - .60 * smoothstep(.50, .67, textureLod(uNoi, ((p.xz - uSunDir.xz * (p.y / uSunDir.y)) * .035 + uVento.xy) / 128.0, 0.0).g); }';

// Aria fra l'occhio e un punto: tinta e densita' al metro di nebbia e foschia bassa. Varia piano, quindi terreno, muri e mobili (ARIAV)
// la calcolano ai vertici insieme all'ombra delle nuvole; sul pixel resta un esponenziale.
export const ARIA = /* glsl */`
uniform sampler2D uNoi; uniform vec4 uVento, uFog; uniform vec3 uFosch, uSunDir, uFogSun;
${NUBE}
vec4 aria(vec3 wp) {
  vec3 v = wp - cameraPosition; float d = max(length(v), .01); v /= d;
  float g = pow(d * uFog.w * mix(1.0, .62, smoothstep(30.0, 150.0, cameraPosition.y)), 1.4);   // dall'alto l'aria e' piu' limpida
  // foschia bassa: la densita' cala con la quota e si somma lungo lo sguardo; a banchi, piu' chiara verso il sole
  float a = (cameraPosition.y - uFosch.y) / uFosch.z, b = (wp.y - uFosch.y) / uFosch.z, k = b - a, h = d * uFosch.x * (abs(k) < .02 ? exp(-a) : (exp(-a) - exp(-b)) / k);
  if (h > .004) h *= .45 + 1.1 * textureLod(uNoi, ((cameraPosition.xz + v.xz * min(d, 55.0)) * .045 + uVento.zw) / 128.0, 0.0).g;
  float s = max(dot(v, uSunDir), 0.0), s5 = s * s; s5 *= s5 * s;
  vec3 t = mix(uFog.rgb, uFogSun, s5 * .7), t2 = mix(vec3(.50, .58, .68), vec3(1.05, .82, .57), s * s * .45 + s5 * .45);
  return vec4((t * g + t2 * h) / max(g + h, 1e-5), (g + h) / d);
}`;
// nel vertice: ARIA_V prima di main, poi ariaV(punto nel mondo)
export const ARIA_V = `${ARIA}
varying vec4 vAria; varying float vNub; void ariaV(vec3 p) { vAria = aria(p); vNub = nube(p); }`;

// Chiusura comune: ombre di nuvole, nebbia, esposizione, curva filmica, tinta finale.
export const FINISH = /* glsl */`
#ifdef TIPO
  #define GRANA vW.xz
#else
  #define GRANA gl_FragCoord.xy
#endif
#ifdef ARIAV
  uniform sampler2D uNoi; uniform vec3 uSunDir; varying vec4 vAria; varying float vNub;
  #define ARIA(p) vAria
  #define NUBE(p) vNub
#else
${ARIA}
  #define ARIA(p) aria(p)
  #define NUBE(p) nube(p)
#endif
uniform vec4 uFl; uniform vec3 uFlC; uniform float uExpo, uSkyK, uAl; uniform samplerCube uSky;
vec3 lampo(vec3 p, vec3 n) { if (uFl.w <= 0.0) return vec3(0.0); vec3 l = uFl.xyz - p; float d = dot(l, l) + .02; return uFlC * uFl.w * (max(dot(n, l) * inversesqrt(d), 0.0) * .8 + .2) / (d + .35); }
vec3 skyAt(vec3 d, float l) { vec3 c = textureLod(uSky, d, l * uSkyK).rgb; return c * c * 2.25; }
vec3 fogged(vec3 c, vec3 wp) { vec4 a = ARIA(wp); return mix(a.rgb, c, exp(-a.w * distance(wp, cameraPosition))); }
vec3 tone(vec3 c) {
  c *= uExpo;
  c = clamp((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14), 0.0, 1.0);
  c = pow(c, vec3(1.0 / 2.2));
  c = mix(c, c * c * (3.0 - 2.0 * c), .22);                    // contrasto: ombre piene, luci nette
  float l = dot(c, vec3(.30, .59, .11));
  c = mix(vec3(l), c, 1.07);
  c += vec3(.016, .006, -.014) * l * l - vec3(.004, -.002, -.012) * (1.0 - l) * (1.0 - l);   // alte luci calde, ombre fredde
  return c + (fract(52.9829189 * fract(dot(GRANA, vec2(.06711056, .00583715)))) - .5) / 255.0;   // niente gradini nei cieli e nelle ombre
}
// ultimo passo di ogni superficie piena: nell'alfa quanto supera il bianco (1 = niente), lo raccoglie bagliore.js
vec4 chiudi(vec3 c) { return vec4(tone(c), 1.0 - uAl * clamp((max(c.r, max(c.g, c.b)) * uExpo - 1.7) * .20, 0.0, 1.0)); }`;

// Ombre in tempo reale a penombra vera: nette dove il corpo tocca terra, larghe e sfumate lontano da chi le fa. uPen e' la mappa delle ombre
// rimpicciolita otto volte: in r la distanza media dal sole di chi copre (gia' pesata), in g quanto copre. Dove g e' zero non c'e' nessuno e una
// lettura basta; altrove la distanza da chi copre decide quanto aprire dodici letture, che la scheda confronta e sfuma da sola.
// Senza DynShadow (qualita' bassa) la funzione non fa niente.
export let SHADOW = 'float dynShadow(vec3 wp) { return 1.0; }';
const DISCO = Array.from({ length: 12 }, (_, i) => { const r = Math.sqrt((i + .5) / 12), a = i * 2.399963; return `vec2(${(r * Math.cos(a)).toFixed(4)}, ${(r * Math.sin(a)).toFixed(4)})`; });
const OMBRE = (pen) => /* glsl */`
uniform highp sampler2DShadow uShadow; uniform highp sampler2D uPen; uniform mat4 uShadowM; uniform float uShadowOn;
float dynShadow(vec3 wp) {
  if (uShadowOn < .5) return 1.0;
  vec3 p = (uShadowM * vec4(wp, 1.0)).xyz;
  if (any(lessThan(p, vec3(0.0))) || any(greaterThan(p, vec3(1.0)))) return 1.0;
  ${pen ? `vec2 q = textureLod(uPen, p.xy, 0.0).rg; if (q.g < .002) return 1.0;
  float e = clamp((p.z - q.r / q.g) * 135.0, .95, 5.5) / 1024.0;` : 'float e = 1.1 / 1024.0;'}
  p.z -= .0022; float s = 0.0;
  ${DISCO.map((d) => `s += texture(uShadow, vec3(p.xy + ${d} * e, p.z));`).join(' ')}
  vec2 b = smoothstep(vec2(0.0), vec2(.08), p.xy) * smoothstep(vec2(0.0), vec2(.08), 1.0 - p.xy);
  return mix(1.0, s / 12.0, b.x * b.y);
}`;

// Bordo della zona sicura disegnato sulle superfici che attraversa.
export const ZONE = /* glsl */`
uniform vec4 uZone;
vec3 zoneGlow(vec3 c, vec3 wp) {
  float d = abs(distance(wp.xz, uZone.xy) - uZone.z);
  return c + vec3(.95, .32, .10) * exp(-d * 2.2) * uZone.w;
}`;

// Come si stende ogni superficie perche' la foto non si veda ripetuta.
// A corsi (pietre, mattoni, assi, tegole): [file per foto, colonne per foto (0 = scorre libero), fase delle fughe, ondulazione in metri].
//   Ogni corso prende una fila a caso della foto e la fa scorrere: le fughe restano intere.
// Libere (intonaco, erba, terra): [0, scorrimento u, scorrimento v, 0]. Due ritagli a caso della foto, uniti a chiazze.
const LAY = { signs: [-1, 0, 0, 0], signs2: [-1, 0, 0, 0],
  plaster: [0, 1, 1, 0], brick: [26, 8, 0, .006], concrete: [2, 0, .5, 0], planks: [12, 0, 0, 0], rooftile: [6, 10, 0, .012], corrug: [1, 14, .5, 0],
  parquet: [20, 0, 0, 0], tile: [8, 4, 0, 0], wood: [0, 1, 1, 0], stone: [12, 0, 0, .03], metal: [0, 1, 1, 0], fabric: [0, 1, 1, 0], crate: [-1, 0, 0, 0],
  tar: [0, 0, 1, 0], hay: [0, 1, 1, 0], grass: [0, 1, 1, 0], dirt: [0, 1, 1, 0], asphalt: [0, 1, 1, 0], cobble: [20, 16, 0, .025], sand: [0, 1, 1, 0], rock: [0, 1, 1, 0], paint: [0, 1, 1, 0],
};
// chiazze di tono, sporco alla base dei muri, colature
const WEAR = {
  plaster: [.30, .9, .45], brick: [.42, .8, .3], concrete: [.36, .9, .8], planks: [.22, .3, 0], rooftile: [.50, 0, 0], corrug: [.24, .5, .6], parquet: [.20, 0, 0], tile: [.26, 0, 0],
  wood: [.14, .2, 0], stone: [.46, .8, .3], metal: [.18, .3, .4], tar: [.45, 0, 0], hay: [.2, .2, 0], cobble: [.4, 0, 0], asphalt: [.4, 0, 0], rock: [.3, .4, 0], dirt: [.3, 0, 0], grass: [.3, 0, 0], sand: [.2, 0, 0],
};
const SIZE = { signs: 4, signs2: 4, plaster: 3, brick: 2, concrete: 3, planks: 2, rooftile: 2, corrug: 2, parquet: 2, tile: 1.6, wood: 1.5, stone: 2.4, metal: 2, fabric: 1, crate: 1.2, tar: 3, hay: 1.4, grass: 4, dirt: 4, asphalt: 4, cobble: 2.4, sand: 4, rock: 5, paint: 2 };   // metri per foto
// tinta delle superfici salvate in grigio puro (valori stampati da tools/blender/textures.py)
const TONE = { plaster: [1.039, .997, .916], concrete: [1.051, .997, .884], asphalt: [1.047, .992, .92], fabric: [1.008, 1.003, .96], tar: [1.012, 1.002, .957],
  paint: [1.003, 1.003, .979], corrug: [1.032, .994, .945], wood: [1.046, .999, .885], metal: [1.029, .996, .943] };
export const TILING = /* glsl */`
float h1(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec4 vn4(vec2 p) { return textureLod(uNoi, p / 128.0, 0.0); }
float vn(vec2 p) { return textureLod(uNoi, p / 128.0, 0.0).r; }
// u in riquadri di foto, m in metri; restituisce le coordinate da leggere
vec2 courses(vec2 u, vec2 m, vec4 t, float size) {
  if (t.w > 0.0) u += (vn4(m * 1.1).ra - .5) * t.w * 2.0 / size;
  float k = floor(u.y * t.x + t.z), h = h1(vec2(k, 7.0 + t.x)), g = h1(vec2(k, 3.0 + t.x));
  if (t.w > .02) u.x += .011 * sin(6.2832 * (u.x * 5.0 + g * 9.0)) + .006 * sin(6.2832 * (u.x * 11.0 + h * 5.0));      // pietre larghe e strette
  u.x += t.y > 0.0 ? floor(h * t.y) / t.y : h;
  u.y += 2.0 * floor(g * t.x * .5) / t.x;
  return u;
}
// scelta dei due ritagli, l = rumore largo che cresce di uno per ogni ritaglio: xy e zw sono gli scorrimenti, w il peso del secondo
float cuts(float l, vec2 amp, out vec4 o) {
  float i = floor(l), f = l - i;
  o = vec4(h1(vec2(i, 1.3)), h1(vec2(i, 8.1)), h1(vec2(i + 1.0, 1.3)), h1(vec2(i + 1.0, 8.1))) * amp.xyxy;
  return smoothstep(.34, .66, f);
}`;
export const SPEC = /* glsl */`
// lobo del sole: roughness percettiva, riflessione 4%
float glint(vec3 n, vec3 V, float r) {
  vec3 H = normalize(V + uSunDir); float a = max(r * r, .02), a2 = a * a, nh = max(dot(n, H), 0.0), nl = max(dot(n, uSunDir), 0.0), nv = max(dot(n, V), .05);
  float d = nh * nh * (a2 - 1.0) + 1.0, g = a * .5, fr = (.04 + .96 * pow(1.0 - max(dot(V, H), 0.0), 5.0)) * clamp(1.4 - r, .3, 1.0);
  return min(a2 / (d * d) * fr * nl / ((nl * (1.0 - g) + g) * (nv * (1.0 - g) + g) * 4.0), 6.0);
}
vec3 mirror(vec3 n, vec3 V, float r, vec3 ind) {
  float oc = smoothstep(.10, .42, dot(ind, vec3(.333)));      // al chiuso il cielo non si specchia
  if (oc < .01) return vec3(0.0);
  float nv = max(dot(n, V), 0.0); vec3 R = reflect(-V, n); R.y = abs(R.y) + .02;
  float f = (.04 + max(.96 - r, 0.0) * pow(1.0 - nv, 5.0)) * clamp(1.15 - r, .1, 1.0);      // il ruvido non specchia: il colore resta pieno
  return f * oc < .018 ? vec3(0.0) : skyAt(R, r * 7.0) * (f * oc - .018);
}`;

// Rilievo vero, solo da vicino: si cammina lungo lo sguardo dentro la mappa delle altezze. k = canale (ciottoli, pietra, mattoni),
// e = spostamento della foto per tutta la profondita'. Restituisce lo spostamento e, in z, l'altezza trovata.
const RILIEVO = /* glsl */`
uniform sampler2D uRil;
vec3 scava(vec2 u, vec2 e, vec4 k, vec2 dx, vec2 dy) {
  const float N = 9.0; float z = 1.0, h = dot(textureGrad(uRil, u, dx, dy), k), z0 = z, h0 = h; vec2 p = u, s = e / N;
  for (int i = 0; i < 9; i++) { if (h >= z) break; z0 = z; h0 = h; z -= 1.0 / N; p += s; h = dot(textureGrad(uRil, p, dx, dy), k); }
  float a = h - z, b = z0 - h0, t = a / max(a + b, 1e-4); return vec3(p - s * t - u, mix(z, z0, t));
}
// ombra delle pietre sulle fughe: tre passi verso il sole
float bordo(vec2 u, vec2 e, vec4 k, float z, vec2 dx, vec2 dy) {
  float o = 0.0; for (int i = 1; i < 4; i++) { float t = float(i) * .30; o = max(o, dot(textureGrad(uRil, u + e * t, dx, dy), k) - z - t * (1.0 - z) - .04); } return 1.0 - clamp(o * 4.5, 0.0, 1.0);
}`;

export function worldMaterial(tex, nrm, lmI, lmD, imax, L, H, half, q, ril) {
  const N = Object.keys(L).length, P = [], W = [], Z = [], C = [];
  for (const [k, i] of Object.entries(L)) { P[i] = new THREE.Vector4(...LAY[k]); W[i] = new THREE.Vector3(...(WEAR[k] || [0, 0, 0])); Z[i] = SIZE[k]; C[i] = new THREE.Vector3(...(TONE[k] || [1, 1, 1])); }
  return new THREE.ShaderMaterial({
    defines: { ARIAV: 1, ...(q.normals ? { NRM: 1 } : {}), ...(ril ? { POM: 1 } : {}), NL: N, STONE: L.stone, BRICK: L.brick, COBB: L.cobble, LEGNO: L.wood, FERRO: L.metal, VERN: L.paint },
    uniforms: { ...U, uTex: { value: tex }, uNrm: { value: nrm }, uLmI: { value: lmI }, uLmD: { value: lmD }, uImax: { value: imax }, uLay: { value: P }, uWear: { value: W }, uSize: { value: Z }, uTone: { value: C }, uH: { value: H }, uHalf: { value: half }, uRil: { value: ril } },
    vertexShader: /* glsl */`
      attribute vec4 aTan; attribute vec2 aLm; attribute vec4 aCol; uniform vec4 uLay[NL]; uniform vec3 uWear[NL], uTone[NL]; uniform float uSize[NL], uHalf; uniform sampler2D uH;
      varying vec2 vUv, vLm; varying vec3 vW, vN, vT, vB; varying vec3 vCol; varying float vUp; flat varying float vLay, vSz; flat varying vec4 vP; flat varying vec3 vWe;${ARIA_V}
      void main() {
        vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; ariaV(vW);
        vN = normal; vT = aTan.xyz; vB = cross(normal, aTan.xyz) * sign(aTan.w);
        vUv = uv / 512.0; vLm = aLm; vCol = aCol.rgb * 1.25; vLay = floor(aCol.a * 255.0 + .5);
        int l = int(vLay); vP = uLay[l]; vWe = uWear[l]; vSz = uSize[l]; vCol *= uTone[l];
        vUp = w.y - textureLod(uH, w.xz / (2.0 * uHalf) + .5, 0.0).r;       // altezza sul terreno: serve allo sporco di base
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      precision highp sampler2DArray;
      uniform sampler2DArray uTex, uNrm; uniform sampler2D uLmI, uLmD; uniform float uImax; uniform vec3 uSunCol;
      varying vec2 vUv, vLm; varying vec3 vW, vN, vT, vB; varying vec3 vCol; varying float vUp; flat varying float vLay, vSz; flat varying vec4 vP; flat varying vec3 vWe;
      ${FINISH}${SHADOW}${ZONE}${TILING}${SPEC}
      #ifdef POM
      ${RILIEVO}
      #endif
      void main() {
        vec3 N = normalize(vN), V = normalize(cameraPosition - vW); float om = 1.0;
        vec2 u = vUv, m = vec2(dot(vW, vT), dot(vW, vB)), dx = dFdx(u), dy = dFdy(u);
        vec3 alb, t = vec3(.5, .5, .9); vec4 z = vn4(m * 1.2 + 5.0);      // un solo rumore per ritagli, chiazze e schizzi
        vec4 o = vec4(0.0); float w = 0.0;
        if (vP.x > .5) u = courses(u, vUv * vSz, vP, vSz); else if (vP.x >= 0.0) w = cuts(z.b * 7.0, vP.yz, o);
        // lettura normale ovunque; dove la foto salta da un pezzo all'altro si passa il gradiente vero, che costa il doppio
        vec3 a = vec3(u + (w < .5 ? o.xy : o.zw), vLay); vec2 jump = fwidth(a.xy - vUv); bool seam = max(jump.x, jump.y) > .03;
        #ifdef POM
          int li = int(vLay); float dc = distance(cameraPosition, vW);
          if (dc < 16.0 && (li == STONE || li == BRICK)) {
            float am = (li == STONE ? .042 : .014) * (1.0 - smoothstep(9.0, 16.0, dc)) / vSz; vec4 ch = li == STONE ? vec4(0.0, 1.0, 0.0, 0.0) : vec4(0.0, 0.0, 1.0, 0.0);
            vec3 g = scava(a.xy, vec2(-dot(V, vT), dot(V, vB)) / max(dot(V, N), .28) * am, ch, dx, dy); a.xy += g.xy; seam = true;
            float ns = dot(uSunDir, N); if (ns > .05) om = bordo(a.xy, vec2(dot(uSunDir, vT), -dot(uSunDir, vB)) / max(ns, .25) * am, ch, g.z, dx, dy);
            om = mix(1.0, om, 1.0 - smoothstep(9.0, 16.0, dc)); alb = vec3(g.z);
          }
        #endif
        alb = texture(uTex, a).rgb; if (seam) alb = textureGrad(uTex, a, dx, dy).rgb;
        if (w > .01 && w < .99) {
          vec3 c1 = textureGrad(uTex, vec3(u + (w < .5 ? o.zw : o.xy), vLay), dx, dy).rgb; float k = w < .5 ? w : 1.0 - w, e = dot(c1 - alb, vec3(.6)) * k * 2.0;
          alb = mix(alb, c1, clamp(k + e, 0.0, 1.0));
        }
        #ifdef NRM
          t = texture(uNrm, a).rgb; if (seam) t = textureGrad(uNrm, a, dx, dy).rgb;
        #endif
        // scheggiature di legno, ferro e vernice: la foto ne ha poche e scure, e ripetute si riconoscono. Restano solo a chiazze, altrove si richiudono
        int ly = int(vLay); if (ly == LEGNO || ly == FERRO || ly == VERN) {
          vec3 md = textureLod(uTex, a, 5.0).rgb; float q = smoothstep(.80, .52, dot(alb, vec3(.333)) / max(dot(md, vec3(.333)), .01)) * (1.0 - .7 * smoothstep(.64, .78, z.a));
          alb = mix(alb, md, q); t.xy = mix(t.xy, vec2(.5), q);
        }
        alb *= vCol;
        vec3 ind = texture(uLmI, vLm).rgb; ind = ind * ind * uImax;
        float open = .25 + .75 * smoothstep(.12, .34, dot(ind, vec3(.2, .3, .5)));        // al chiuso i muri restano puliti
        // tempo e intemperie: chiazze larghe, colature, terra schizzata alla base
        if (open > .3) {
          alb *= 1.0 + (z.g - .52) * vWe.x * open * vec3(1.55, 1.7, 1.9);
          if (vWe.z > 0.0 && abs(N.y) < .5) {
            vec4 k = vn4(vec2(m.x * 4.6, m.y * .26 + 3.0)); float st = k.r * k.g;
            alb *= 1.0 - vWe.z * open * .42 * smoothstep(.30, .72, st);
          }
          if (vUp < 1.4 && abs(N.y) < .5) {
            float sp = 1.0 - smoothstep(.05, .95, vUp + (z.r - .5) * .8);
            alb = mix(alb, alb * vec3(.60, .53, .43), sp * vWe.y * open * .85);
          }
        }
        // la mappa porta sole per coseno: si ricava la sola visibilita' e si stringe il bordo dell'ombra
        float dir = texture(uLmD, vLm).r, ng = max(dot(N, uSunDir), 0.0), vis = smoothstep(.12, .88, dir / max(ng, .08)) * step(.004, dir);
        vec3 n = N;
        #ifdef NRM
          vec2 b = (t.xy * 2.0 - 1.0) * (1.0 - smoothstep(.010, .028, max(length(dx), length(dy))));   // da lontano il rilievo si spegne: niente marezzo
          n = normalize(N + (vT * b.x - vB * b.y) * 1.25);
          ind *= 1.0 + dot(n - N, vec3(.25, .85, .1)) * .9;          // in ombra il rilievo si legge dalla luce del cielo
        #endif
        float nl = max(dot(n, uSunDir), 0.0), sh = vis > .01 ? dynShadow(vW) * NUBE(vW) * om : 1.0, r = clamp(t.z, .12, 1.0);
        vec3 c = alb * (ind + uSunCol * vis * nl * sh + lampo(vW, n));
        #ifdef NRM
          if (vis > .01) c += uSunCol * glint(n, V, r) * vis * sh;
          c += mirror(n, V, r, ind);
        #endif
        gl_FragColor = chiudi(fogged(zoneGlow(c, vW), vW));
      }`,
  });
}

// Terreno. Fusione per altezza, ritagli girati, doppia scala da lontano e variazione larga vengono da Terrain3D
// (github.com/TokisanGames/Terrain3D, licenza MIT, (c) Cory Petkovsek, Roope Palmroos e collaboratori), riscritte per le nostre texture.
// CHIAZZE: dove l'erba e' secca o folta (largo) e dove manca (nuda), a macchie di decine di metri; la usano il terreno e i ciuffi di prato.js
export const CHIAZZE = `
float chiazze(vec2 p, float n1, float n2, out float nuda, out float sasso) {
  float a = textureLod(uNoi, (p * .047 + 57.0) / 128.0, 0.0).r, l; vec4 b = textureLod(uNoi, (p * .13 + 91.0) / 128.0, 0.0); l = a * .65 + b.r * .35; sasso = b.g;
  nuda = smoothstep(.60, .78, b.b * .52 + n1 * .26 + n2 * .22 + (l - .5) * .25) * .85; return l;
}
vec3 tintaErba(float l) { return mix(mix(vec3(.80, .94, .76), vec3(1.0), smoothstep(.28, .50, l)), vec3(1.30, 1.09, .85), smoothstep(.50, .72, l)); }`;
// CHIARO: luce media di ogni foto, serve a ricavarne l'altezza (chiaro = sporge)
const CHIARO = { grass: .1176, dirt: .1871, asphalt: .1082, cobble: .1548, sand: .428, rock: .2388 };
export function terrainMaterial(tex, nrm, splat, lmI, lmD, imax, L, half, q, ril) {
  return new THREE.ShaderMaterial({
    defines: { ARIAV: 1, ...(q.normals ? { NRM: 1 } : {}), ...(ril ? { POM: 1 } : {}), GRASS: L.grass, DIRT: L.dirt, ASPH: L.asphalt, COBB: L.cobble, SAND: L.sand, ROCK: L.rock, ...Object.fromEntries([['GRASS', 'grass'], ['DIRT', 'dirt'], ['ASPH', 'asphalt'], ['COBB', 'cobble'], ['SAND', 'sand'], ['ROCK', 'rock']].map(([k, n]) => ['M_' + k, CHIARO[n].toFixed(4)])) },
    uniforms: { ...U, uTex: { value: tex }, uNrm: { value: nrm }, uSplat: { value: splat }, uLmI: { value: lmI }, uLmD: { value: lmD }, uImax: { value: imax }, uHalf: { value: half }, uRil: { value: ril } },
    vertexShader: /* glsl */`
      varying vec3 vW, vN;${ARIA_V}
      void main() { vW = position; vN = normal; ariaV(vW); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      precision highp sampler2DArray;
      uniform sampler2DArray uTex, uNrm; uniform sampler2D uSplat, uLmI, uLmD; uniform float uImax, uHalf; uniform vec3 uSunCol;
      varying vec3 vW, vN;
      ${FINISH}${SHADOW}${ZONE}${TILING}${CHIAZZE}${SPEC}
      #ifdef POM
      ${RILIEVO}
      #endif
      vec3 alb, nr, V; vec2 dx, dy; vec4 z1; float om = 1.0;
float tot = 0.0, ds, cav = 0.0;
      const vec3 LUM = vec3(.3, .6, .1);
      vec2 gira(vec2 v, vec2 c) { return vec2(c.x * v.x + c.y * v.y, c.x * v.y - c.y * v.x); }
      // peso di una superficie: vince quella che li' sporge di piu', cosi' i sassi escono dalla terra e l'erba dalla sabbia
      float peso(float w, float h) { h = w + h * .85 + .02; h *= h; h *= h; return h * h * h * w; }
      void posa(vec3 c, vec3 t, float w, float h) { float p = peso(w, h); alb += c * p; nr += t * p; cav += h * p; tot += p; }
      // erba, terra, sabbia, roccia. m = luce media, giro = quanto si puo' girare la foto. Si legge per intero solo il ritaglio che pesa di piu'
      void suolo(int l, float s, float w, float m, float giro) {
        if (w < .04) return; vec2 g = vW.xz / s, cs; vec4 o; vec3 a, c, t = vec3(0.0, 0.0, 1.0);
        float n = z1.b * 9.0 + float(l) * .37, k = cuts(n, vec2(1.0), o), i = floor(n), lo = smoothstep(26.0, 38.0, ds + z1.a * 14.0), e = k < .5 ? k : 1.0 - k; bool B = k >= .5, lon = lo > .5;
        // da lontano la foto si allarga: il disegno non si ripete piu' a vista
        float sc = lon ? .27 : 1.0, ang = (h1(vec2(B ? i + 1.0 : i, 4.7)) - .5) * giro; cs = vec2(cos(ang), sin(ang));
        a = vec3(gira(g * sc, cs) + (B ? o.zw : o.xy), float(l)); vec2 gx = gira(dx, cs) / s, gy = gira(dy, cs) / s;
        // le derivate esplicite costano molto: servono solo dove il ritaglio cambia fra un punto e il vicino
        vec2 fa = fwidth(a.xy); bool cuc = max(fa.x, fa.y) > (length(gx) + length(gy)) * 1.5 + .001; c = texture(uTex, a).rgb; if (cuc) c = textureGrad(uTex, a, gx * sc, gy * sc).rgb;
        #ifdef NRM
          t = texture(uNrm, a).rgb; if (cuc) t = textureGrad(uNrm, a, gx * sc, gy * sc).rgb; t = vec3(gira((t.xy * 2.0 - 1.0) * vec2(1.0, -1.0), vec2(cs.x, -cs.y)) * vec2(1.0, -1.0), t.z);
        #endif
        float mi = lon ? 1.0 - lo : lo;
        if (mi > .02) { sc = lon ? 1.0 : .27; c = mix(c, textureGrad(uTex, vec3(gira(g * sc, cs) + (B ? o.zw : o.xy), float(l)), gx * sc, gy * sc).rgb, mi); }
        else if (e > .02) {
          ang = (h1(vec2(B ? i : i + 1.0, 4.7)) - .5) * giro; cs = vec2(cos(ang), sin(ang));
          vec3 c1 = textureGrad(uTex, vec3(gira(g * sc, cs) + (B ? o.xy : o.zw), float(l)), gira(dx, cs) * sc / s, gira(dy, cs) * sc / s).rgb;
          c = mix(c, c1, clamp(e + dot(c1 - c, LUM) / m * e * (1.0 - e) * 2.0 * (1.0 - 2.0 * e), 0.0, 1.0));
        }
        posa(c, t, w, clamp(dot(c, LUM) / m * .5, 0.0, 1.0));
      }
      // asfalto e sampietrini: il verso conta, non si girano
      void lay(int l, float s, float w, float m) {
        if (w < .04) return;
        vec2 u = vW.xz / s, gx = dx / s, gy = dy / s; vec4 o = vec4(0.0); float k = 0.0; bool seam = false; vec3 c;
        if (l == COBB) {
          // sampietrini ad archi, mai con lo stesso passo ne' la stessa curva
          vec2 p = vW.xz; vec4 z = vn4(p * .17 + 21.0); float bend = .62 + .7 * z.r, x = fract((p.x + z.a * 3.2) / 1.75) - .5;
          u.y += ((.25 - x * x) * .62 * bend + z.b * .9) / s;
          vec2 v = courses(u, p, vec4(20.0, 16.0, 0.0, .03), s), jump = fwidth(v - u); seam = max(jump.x, jump.y) > .03; u = v;
        } else k = cuts(z1.b * 9.0 + float(l) * .37, vec2(1.0), o);
        vec3 a = vec3(u + (k < .5 ? o.xy : o.zw), float(l));
        #ifdef POM
          if (l == COBB) {
            float f = 1.0 - smoothstep(9.0, 16.0, ds);
            if (f > 0.0) {
              vec3 g = scava(a.xy, -V.xz / max(V.y, .30) * .030 * f / s, vec4(1.0, 0.0, 0.0, 0.0), gx, gy); a.xy += g.xy; seam = true;
              om = mix(1.0, bordo(a.xy, uSunDir.xz / uSunDir.y * .030 / s, vec4(1.0, 0.0, 0.0, 0.0), g.z, gx, gy), f * w);
            }
          }
        #endif
        c = texture(uTex, a).rgb; if (seam) c = textureGrad(uTex, a, gx, gy).rgb;
        if (k > .01 && k < .99) {
          vec3 c1 = textureGrad(uTex, vec3(u + (k < .5 ? o.zw : o.xy), float(l)), gx, gy).rgb; float h = k < .5 ? k : 1.0 - k;
          c = mix(c, c1, clamp(h + dot(c1 - c, vec3(.9)) * h * 2.0, 0.0, 1.0));
        }
        float h = clamp(dot(c, LUM) / m * .5, 0.0, 1.0); if (l == ASPH) c *= vec3(1.047, .992, .92);      // TONE.asphalt
        vec3 t = vec3(0.0, 0.0, 1.0);
        #ifdef NRM
          t = texture(uNrm, a).rgb; if (seam) t = textureGrad(uNrm, a, gx, gy).rgb; t.xy = t.xy * 2.0 - 1.0;
        #endif
        posa(c, t, w, h);
      }
      void main() {
        dx = dFdx(vW.xz); dy = dFdy(vW.xz); V = cameraPosition - vW; ds = length(V); V /= ds;
        vec2 q = vW.xz / (2.0 * uHalf) + .5;
        vec3 N = normalize(vN);
        vec3 s = texture(uSplat, q).rgb;
        z1 = vn4(vW.xz * .30 + 7.3); float n1 = z1.g, n2 = vn4(vW.xz * 2.9 + 3.0).g;
        s = clamp(s + (n2 - .5) * .9 * s * (1.0 - s), 0.0, 1.0); s = smoothstep(.20, .80, s);      // bordi frastagliati fra una superficie e l'altra; li rifinisce peso()
        float nuda = 0.0, sasso = 0.0, largo = .5; if (max(s.g, s.b) < .97) largo = chiazze(vW.xz, n1, n2, nuda, sasso);
        float slope = 1.0 - N.y;
        float rock = max(smoothstep(.13, .26, slope + (n2 - .5) * .06), smoothstep(.045, .085, slope) * smoothstep(.60, .72, sasso * .84 + n2 * .16 + .03) * .8) * (1.0 - s.g) * (1.0 - s.b);
        float sand = (1.0 - smoothstep(1.1, 2.3, vW.y + (n2 - .5) * .8)) * (1.0 - rock);
        float hard = max(s.g, s.b);
        float w1 = s.r * (1.0 - hard) * (1.0 - sand) * (1.0 - rock);
        // dove l'erba e' consumata spunta la terra
        float liscio = max(0.0, 1.0 - hard - w1 - rock - sand * (1.0 - hard)); nuda *= liscio; w1 += nuda;
        float wg = liscio - nuda;
        // terra che affiora nel selciato e sull'asfalto, a chiazze
        float mud = smoothstep(.50, .78, n1 * .55 + n2 * .5) * hard;
        alb = vec3(0.0); nr = vec3(0.0);
        suolo(GRASS, 4.0, wg, M_GRASS, 6.28); suolo(DIRT, 4.0, w1, M_DIRT, 6.28); lay(ASPH, 4.0, s.g, M_ASPH); lay(COBB, 2.4, s.b * (1.0 - s.g), M_COBB); suolo(SAND, 4.0, sand * (1.0 - hard), M_SAND, .7); suolo(ROCK, 5.0, rock, M_ROCK, 6.28);
        float tw = wg + w1 + s.g + s.b * (1.0 - s.g) + sand * (1.0 - hard) + rock;
        alb /= tot; nr /= tot; cav /= tot;
        // chiazze larghe: erba secca, pietra consumata, asfalto rappezzato
        float dry = smoothstep(.50, .76, n1) * wg / tw, l = dot(alb, vec3(.3, .6, .1));
        alb *= mix(vec3(1.0), vec3(1.30, 1.10, .95), dry) * mix(1.0, .66 + n1 * .62, (wg + w1 * .6) / tw) * mix(vec3(1.0), tintaErba(largo), wg / tw) * mix(1.0, .80 + largo * .40, (w1 + rock) / tw) * mix(vec3(1.0), (.62 + n1 * .50 + n2 * .24) * mix(vec3(.96, .99, 1.06), vec3(1.10, 1.0, .88), z1.r), hard);
        alb *= mix(vec3(1.0), vec3(.82, .77, .69), rock / tw);      // la roccia si scalda e non spicca come neve
        alb *= mix(1.0, .70 + .52 * cav, 1.0 - smoothstep(18.0, 45.0, ds));      // ombra nelle cavita'
        alb = mix(alb, vec3(.235, .175, .115) * (.7 + .6 * n2), mud * smoothstep(-.05, .22, mud * .95 - cav * .85) * .9);     // la terra riempie prima le fughe
        // pozzanghere nei punti bassi di selciato, asfalto e terra battuta, con l'orlo umido; crepe nell'asfalto
        vec4 z3 = vn4(vW.xz * .34 + 31.0); float pz = (z3.g * .72 + z3.r * .10 + n2 * .13 + .02) * smoothstep(.9985, .9997, N.y) * min(1.0, (hard + s.r * .9) / 1.0) * step(1.2, vW.y);
        float umido = smoothstep(.56, .68, pz), acqua = smoothstep(.665, .685, pz);
        #ifdef NRM
          float fw = max(length(dx), length(dy)); if (s.g > .3 && fw < .03) {
            float c1 = abs(vn4(vW.xz * .62 + n2 * .5 + 11.0).g - .5), c2 = abs(vn4(vW.xz * 1.7 + n2 * .3 + 47.0).b - .5), e = .008 + fw * 1.2;
            alb *= 1.0 - .62 * s.g * (1.0 - fw * 33.0) * max((1.0 - smoothstep(0.0, e, c1)) * smoothstep(.42, .60, z3.b), (1.0 - smoothstep(0.0, e * 1.4, c2)) * smoothstep(.56, .72, z3.b) * .8);
          }
        #endif
        alb *= 1.0 - umido * .42 - acqua * .22;
        vec3 ind = texture(uLmI, q).rgb; ind = ind * ind * uImax;
        float dir = texture(uLmD, q).r, ng = max(dot(N, uSunDir), 0.0), vis = smoothstep(.14, .86, dir / max(ng, .08)) * step(.004, dir);
        float wet = 1.0 - smoothstep(.15, .75, vW.y), r = .9; vec3 n = N;
        #ifdef NRM
          n = normalize(N + vec3(nr.x, 0.0, -nr.y) * mix(1.35, 1.9, smoothstep(20.0, 80.0, ds))); r = clamp(nr.z, .2, 1.0);
          ind *= 1.0 + dot(n - N, vec3(.25, .85, .1)) * .8;
        #endif
        alb *= mix(1.0, .55, wet); r = mix(r, .3, wet * .8);
        n = normalize(mix(n, N, acqua)); r = mix(r * (1.0 - umido * .35), .04, acqua); om = mix(om, 1.0, acqua);
        float sh = vis > .01 ? dynShadow(vW) * NUBE(vW) * om : 1.0;
        vec3 c = alb * (ind + uSunCol * vis * max(dot(n, uSunDir), 0.0) * sh + lampo(vW, n));
        // l'acqua a filo d'occhio, cioe' lontana, riflette case e alberi e non il cielo: niente macchie bianche in fondo alla strada
        #ifdef NRM
          c += (uSunCol * glint(n, V, r) * vis * sh + mirror(n, V, r, ind) * (1.0 - acqua)) * (1.0 - .75 * wg / tw);
          if (acqua > .0) { float fr = pow(1.0 - max(dot(N, V), 0.0), 4.0); vec3 R = reflect(-V, N); vec3 ci = skyAt(vec3(R.x, abs(R.y) + .02, R.z), .6); ci = mix(vec3(dot(ci, vec3(.3, .59, .11))), ci, .5); ci = mix(ind * vec3(.46, .43, .37), ci, smoothstep(.015, .17, R.y + (n2 - .5) * .05)); c += acqua * (ci * (.06 + .62 * fr) * smoothstep(.10, .55, dot(ind, vec3(.333))) - c * fr * .55); }
        #else
          { float fr = pow(1.0 - max(V.y, 0.0), 4.0); c += acqua * (mix(ind * vec3(.46, .43, .37), vec3(.62, .72, .84), smoothstep(.015, .17, V.y)) * (.05 + .55 * fr) * smoothstep(.10, .55, ind.g) - c * fr * .55); }   // Bassa: cielo di un colore solo
        #endif
        gl_FragColor = chiudi(fogged(zoneGlow(c, vW), vW));
      }`,
  });
}

// Vetro rotto nei telai: quasi trasparente, prende cielo e sole di taglio
export function glassMaterial() {
  return new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, depthWrite: false, uniforms: { ...U },
    vertexShader: 'varying vec3 vW, vN; void main() { vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform vec3 uSunCol; varying vec3 vW, vN; ${FINISH}
      void main() { vec3 N = normalize(vN), V = normalize(cameraPosition - vW); if (dot(N, V) < 0.0) N = -N; N = normalize(N + .03 * sin(vW.yzx * 9.0));
        float f = .05 + .95 * pow(1.0 - dot(N, V), 4.0), g = pow(max(dot(reflect(-V, N), uSunDir), 0.0), 260.0) * nube(vW); vec3 R = reflect(-V, N);
        gl_FragColor = vec4(tone(fogged(skyAt(vec3(R.x, abs(R.y), R.z), 1.0) * .85 + uSunCol * g * 9.0, vW)), clamp(.10 + f * .75 + g, 0.0, 1.0)); }` });
}

export function seaMaterial(hm, half) {
  return new THREE.ShaderMaterial({
    uniforms: { ...U, uH: { value: hm }, uHalf: { value: half } },
    vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: /* glsl */`
      uniform sampler2D uH; uniform float uHalf, uTime; uniform vec3 uSunCol; varying vec3 vW;
      ${FINISH}
      vec2 wv(vec2 p, vec2 d, float f, float s) { return d * cos(dot(p, d) * f + uTime * s); }
      void main() {
        vec2 p = vW.xz; float dist = distance(cameraPosition, vW);
        vec2 g = wv(p, vec2(.8, .6), .55, 1.1) * .05 + wv(p, vec2(-.3, .95), .9, 1.5) * .045 + wv(p, vec2(.95, -.3), 1.7, 2.1) * .035
               + wv(p, vec2(-.7, -.7), 3.1, 2.7) * .03 + wv(p, vec2(.1, 1.0), 5.3, 3.4) * .022;
        vec3 n = normalize(vec3(-g.x, 1.0, -g.y) * vec3(1.0, 1.0 + dist * .012, 1.0));
        vec3 V = normalize(cameraPosition - vW);
        vec2 q = p / (2.0 * uHalf) + .5;
        float h = (all(greaterThan(q, vec2(0.0))) && all(lessThan(q, vec2(1.0)))) ? texture(uH, q).r : -6.0;
        float dep = max(-h, 0.0);
        float f = .02 + .98 * pow(1.0 - max(dot(n, V), 0.0), 5.0);
        vec3 R = reflect(-V, n); R.y = abs(R.y);
        vec3 sky = skyAt(R, 1.5);
        vec3 deep = mix(vec3(.10, .34, .34), vec3(.012, .085, .13), 1.0 - exp(-dep * .55));
        vec3 c = mix(deep, sky, min(f, .85));
        c += uSunCol * pow(max(dot(R, uSunDir), 0.0), 420.0) * 9.0;
        float foam = 1.0 - smoothstep(.0, .55, dep + sin(uTime * .9 + p.x * .22) * .16 + sin(p.x * 1.9 + p.y * 1.3 + uTime) * .05);
        c = mix(c, vec3(.85, .88, .88), foam * .75);
        gl_FragColor = vec4(tone(fogged(c, vW)), mix(.72, 1.0, smoothstep(.0, 1.6, dep) ) );
      }`,
    transparent: true,
  });
}

const SKYF = /* glsl */`
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float a = .5, s = 0.0; for (int i = 0; i < 6; i++) { s += a * vn(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.1; a *= .5; } return s; }
// cielo senza nuvole: lo stesso di sky_base in tools/blender/bakeworld.py
vec3 skyBase(vec3 d, vec3 sd) {
  float y = max(d.y, 0.0), k = .5 + .5 * dot(normalize(d.xz + 1e-5), normalize(sd.xz)); k = k * k * k;
  vec3 c = mix(mix(vec3(.60, .71, .86), vec3(1.08, .86, .62), k), vec3(.27, .49, .86), 1.0 - exp(-y * 5.5));
  c = mix(c, vec3(.11, .26, .62), smoothstep(.22, 1.0, y));
  float s = max(dot(d, sd), 0.0); return c + vec3(1.0, .72, .42) * (pow(s, 8.0) * .22 + pow(s, 64.0) * .5);
}
// spessore delle nuvole: cumuli dal bordo netto e base larga
float puff(vec2 p) {
  float b = fbm(p * .62 + 4.3), n = fbm(p * 1.9 + 1.7), e = fbm(p * 6.5);
  return smoothstep(.0, .30, (b - .53) * 1.9 + (n - .5) * .75 + (e - .5) * .22);
}
vec3 skyCol(vec3 d, vec3 sd) {
  vec3 c = skyBase(d, sd); c *= mix(vec3(1.0), vec3(.80, .78, .76), 1.0 - smoothstep(.0, .55, d.y));      // a schermo l'orizzonte non deve bruciare
  float s = max(dot(d, sd), 0.0);
  if (d.y > .01) {
    // velature alte, stirate dal vento
    vec2 h = d.xz / (d.y + .28); h = mat2(.88, .47, -.47, .88) * h;
    float ci = smoothstep(.50, .95, fbm(vec2(h.x * .9, h.y * 4.2) + fbm(h * 1.3) * .9)) * smoothstep(.10, .45, d.y);
    c = mix(c, vec3(1.02, .98, .95) + vec3(.35, .22, .10) * pow(s, 6.0), ci * .34);
    vec2 p = d.xz / (d.y + .10) * .95, q = normalize(sd.xz);
    float k = puff(p);
    if (k > .003) {
      float o = puff(p + q * .10) * .55 + puff(p + q * .26) * .45, lit = exp(-o * 1.5) * (1.0 - .35 * k * k);
      vec3 sh = mix(vec3(.50, .58, .72), skyBase(vec3(d.x, .06, d.z), sd), .25), li = vec3(1.42, 1.24, 1.02);
      vec3 cc = mix(sh, li, lit) + vec3(1.1, .75, .40) * pow(s, 10.0) * (1.0 - k) * .9;
      c = mix(c, cc, k * smoothstep(.015, .13, d.y) * .96);
    }
  }
  if (d.y < 0.0) c = mix(c, vec3(.31, .29, .25), 1.0 - smoothstep(-.08, 0.0, d.y));
  return c;
}`;

export function makeSky(renderer, size = 1024) {
  const g = new THREE.SphereGeometry(1, 48, 24);
  const mk = () => new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { ...U },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `uniform vec3 uSunDir; varying vec3 vD; ${SKYF} void main() { vec3 d = normalize(vD); gl_FragColor = vec4(sqrt(skyCol(d, uSunDir) / 2.25) + (h2(gl_FragCoord.xy) - .5) / 255.0, 1.0); }`,
  });
  // il cielo si disegna una volta in una mappa cubica: poi e' una sola lettura di texture
  const rt = new THREE.WebGLCubeRenderTarget(size, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const s = new THREE.Scene(), m = new THREE.Mesh(g, mk()); m.frustumCulled = false; s.add(m);
  const cc = new THREE.CubeCamera(.1, 10, rt); cc.update(renderer, s);
  U.uSky.value = rt.texture; U.uSkyK.value = Math.log2(size) / 9;
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { ...U },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */`varying vec3 vD; ${FINISH}
      void main() { vec3 d = normalize(vD); vec3 c = skyAt(d, 0.0);
        float s = dot(d, uSunDir); c += vec3(30.0, 24.0, 15.0) * smoothstep(.99980, .99995, s) + vec3(1.0, .72, .40) * (pow(max(s, 0.0), 900.0) * 1.6 + pow(max(s, 0.0), 160.0) * .25);
        c = mix(c, mix(uFog.rgb, uFogSun, pow(max(s, 0.0), 5.0) * .7), (1.0 - smoothstep(.0, .09, d.y)) * .6);
        gl_FragColor = chiudi(c); gl_FragColor.a = min(gl_FragColor.a, 1.0 - uAl * .30 * pow(max(s, 0.0), 14.0)); }`,
  });
  const sky = new THREE.Mesh(g, mat); sky.userData.rifai = () => cc.update(renderer, s); sky.frustumCulled = false; sky.renderOrder = 10;   // per ultimo tra gli opachi: niente pixel sprecati
  return sky;
}

// Oggetti in movimento: soldati, armi, casse. Sole con ombra propria + luce ambiente presa dalle sonde + riflesso del cielo.
export function litMaterial(o = {}) {
  const d = {};
  if (o.map) d.MAPS = 1;
  if (o.vertexColors) d.VCOL = 1;
  if (o.tint) d.TINT = 1;
  if (o.glass) d.GLASS = 1;
  if (o.fp) d.FP = 1;
  if (o.persona) d.PERS = 1;      // personaggi interi: il canale blu porta il metallo fino a 0,8 e la luce propria da 0,9 in su
  if (o.finitura) d.FINI = 1;     // il quarto canale del colore porta metallo, ruvidita' e luce propria (accessori)
  const m = new THREE.ShaderMaterial({
    defines: d, transparent: !!o.glass, depthWrite: !o.glass, side: o.side ?? THREE.FrontSide,
    uniforms: {
      ...U, uMap: { value: o.map || null }, uNor: { value: o.normalMap || null }, uOrm: { value: o.orm || null },
      uUp: { value: new THREE.Vector3(.5, .55, .65) }, uDn: { value: new THREE.Vector3(.25, .22, .2) }, uSun: { value: 1 },
      uSuit: { value: new THREE.Vector3(.36, .40, .24) }, uVest: { value: new THREE.Vector3(.62, .50, .33) }, uSkin: { value: new THREE.Vector3(1, 1, 1) }, uColor: { value: new THREE.Color(o.color ?? 0xffffff) },
      uRM: { value: new THREE.Vector2(o.roughness ?? .6, o.metalness ?? 0) }, uGlow: { value: new THREE.Vector3() }, uHurt: { value: 0 },
      uDis: { value: null }, uDk: { value: new THREE.Vector4() }, uDr: { value: new THREE.Vector3(.7, 0, 0) },
    },
    vertexShader: /* glsl */`
      #include <common>
      #include <skinning_pars_vertex>
      varying vec2 vUv; varying vec3 vW, vN, vC, vO, vQ;
      #ifdef FINI
        varying float vF;
      #endif
      #ifdef VCOL
        attribute vec4 color;
      #endif
      void main() {
        #include <beginnormal_vertex>
        #include <skinbase_vertex>
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vUv = uv; vC = vec3(1.0); vO = position * length(modelMatrix[0].xyz); vQ = normal;   // posto sul modello a riposo: li' si appoggia il disegno della skin
        #ifdef VCOL
          vC = color.rgb;
        #endif
        #ifdef FINI
          vF = color.a;
        #endif
        vec4 w = modelMatrix * vec4(transformed, 1.0); vW = w.xyz;
        vN = normalize(mat3(modelMatrix) * objectNormal);
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap, uNor, uOrm; uniform vec3 uUp, uDn, uSunCol, uSuit, uVest, uSkin, uColor, uGlow; uniform float uSun, uHurt; uniform vec2 uRM; uniform sampler2D uDis; uniform vec4 uDk; uniform vec3 uDr;
      varying vec2 vUv; varying vec3 vW, vN, vC, vO, vQ;
      #ifdef FINI
        varying float vF;
      #endif
      // skin: il disegno e' steso da tre lati, senza cuciture. uDk: ripetizioni al metro, quanto su tuta o vernice, quanto sull'equipaggiamento, quanto brilla. uDr: ruvidita', metallo, scorrimento
      vec4 disegno() { vec3 p = vO * uDk.x, w = pow(abs(normalize(vQ)), vec3(6.0)); w /= w.x + w.y + w.z; return texture2D(uDis, p.zy) * w.x + texture2D(uDis, p.xz) * w.y + texture2D(uDis, p.xy) * w.z; }
      ${FINISH}
      void main() {
        vec3 N = normalize(vN), V = normalize(cameraPosition - vW);
        if (!gl_FrontFacing) N = -N;
        vec3 alb = uColor * vC, luc = vec3(0.0); float ro = uRM.x, me = uRM.y, ao = 1.0;
        #ifdef FINI
          me = step(vF, .497); ro = max(.06, me > .5 ? vF * 2.0 : vF * 2.0 - 1.0); luc = alb * step(vF, .004) * 1.6;
        #endif
        #ifdef MAPS
          alb = texture2D(uMap, vUv).rgb * uColor;
          vec3 o = texture2D(uOrm, vUv).rgb; ao = o.r; ro = o.g; me = o.b;
          vec3 t = texture2D(uNor, vUv).xyz * 2.0 - 1.0;
          vec3 q0 = dFdx(vW), q1 = dFdy(vW); vec2 s0 = dFdx(vUv), s1 = dFdy(vUv);
          vec3 a1 = cross(q1, N), a0 = cross(N, q0);
          vec3 T = a1 * s0.x + a0 * s1.x, B = a1 * s0.y + a0 * s1.y;
          float dm = max(dot(T, T), dot(B, B)); float sc = dm == 0.0 ? 0.0 : inversesqrt(dm);
          N = normalize(T * (t.x * sc) - B * (t.y * sc) + N * t.z);
        #endif
        #ifdef PERS
          luc = alb * smoothstep(.84, .96, me) * 1.9; ao = max(ao, step(.84, me)); me = me > .84 ? 0.0 : min(me * 1.25, 1.0);
        #endif
        #ifdef TINT
          // il canale blu dice che cosa e': 0 niente, 1/4 tuta, 1/2 giubbotto, 3/4 lente, 1 pelle
          float k = me * 4.0; me = 0.0;
          #define IS(n) smoothstep(0.55, 0.35, abs(k - n))
          float skin = IS(4.0);
          alb *= mix(vec3(1.0), uSuit * 2.0, IS(1.0)) * mix(vec3(1.0), uVest * 1.7, IS(2.0)) * mix(vec3(1.0), uSkin, skin);
          if (abs(k - 3.0) < 0.4) { ro = .08; me = .6; }
        #endif
        if (uDk.x > 0.0) {
          vec4 d = disegno(); float m, l = dot(alb, vec3(.3, .6, .1));
          #ifdef TINT
            m = IS(1.0) * uDk.y + IS(2.0) * uDk.z; d.rgb *= mix(1.0, clamp(l / .12, .5, 1.5), .28);
          #else
            // vernice e plastica colorata si', gomma, canna e acciaio nudo no; sugli spigoli consumati torna il metallo
            #ifdef MAPS
              m = max(smoothstep(.34, .44, me) * smoothstep(.74, .64, me), smoothstep(.25, .12, me) * smoothstep(.035, .075, l)) * smoothstep(.95, .86, ro) * uDk.y;
            #else
              m = smoothstep(.035, .07, l) * uDk.y;
            #endif
          #endif
          alb = mix(alb, d.rgb, m); ro = mix(ro, uDr.x + (ro - .6) * .4, m); me = mix(me, uDr.y, m); luc += d.rgb * clamp((d.a - .4) / .6, 0.0, 1.0) * uDk.w * m;
        }
        float nl = max(dot(N, uSunDir), 0.0), nv = max(dot(N, V), 1e-3);
        vec3 H = normalize(V + uSunDir); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
        float a = max(ro * ro, .012), a2 = a * a, dn = nh * nh * (a2 - 1.0) + 1.0;
        vec3 F0 = mix(vec3(.04), alb, me), F = F0 + (1.0 - F0) * pow(1.0 - vh, 5.0);
        float gk = a * .5; float G = 1.0 / ((nl * (1.0 - gk) + gk) * (nv * (1.0 - gk) + gk) * 4.0);
        vec3 sp = F * min(a2 / (3.14159 * dn * dn) * G, 24.0);
        vec3 amb = mix(uDn, uUp, N.y * .5 + .5);
        vec3 df = vec3(nl);
        #ifdef TINT
          // pelle: la luce filtra un po' oltre il bordo dell'ombra, piu' rossa
          vec3 ws = vec3(.22, .09, .05) * skin; df = max((vec3(dot(N, uSunDir)) + ws) / ((1.0 + ws) * (1.0 + ws)), 0.0);
        #endif
        vec3 lm = lampo(vW, N);
        #ifdef FP
          lm *= .55;
        #endif
        vec3 c = (alb * (1.0 - me) + F0 * me * .5) * lm + alb * (1.0 - me) * (amb * ao + uSunCol * df * uSun) + sp * uSunCol * 3.14159 * nl * uSun * .8;
        vec3 R = reflect(-V, N);
        vec3 env = skyAt(R, ro * 7.0);
        float occ = clamp(dot(mix(uDn, uUp, R.y * .5 + .5), vec3(.33)) / .55, 0.0, 1.3);
        vec3 Fe = F0 + (max(vec3(1.0 - ro), F0) - F0) * pow(1.0 - nv, 5.0);
        c += env * Fe * occ * mix(ao, 1.0, .2);
        float al = 1.0;
        #ifdef GLASS
          al = clamp(.10 + dot(Fe, vec3(.6)) + dot(sp, vec3(.2)), 0.0, 1.0); c = env * occ * .9 + sp * uSunCol * uSun;
        #endif
        c += uGlow + luc; c = mix(c, vec3(1.0, .12, .05), uHurt);
        #ifndef FP
          c = fogged(c, vW);
        #endif
        #ifdef GLASS
          gl_FragColor = vec4(tone(c), al);
        #else
          gl_FragColor = chiudi(c);
        #endif
      }`,
  });
  return m;
}

export function makeRenderer(canvas, q) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: q.aa && !q.alone, powerPreference: 'high-performance', stencil: false });
  r.outputColorSpace = THREE.LinearSRGBColorSpace;   // la curva e la gamma sono gia' negli shader
  r.toneMapping = THREE.NoToneMapping;
  r.autoClear = false;
  r.info.autoReset = false;
  return r;
}

// Ombra in tempo reale dei soli personaggi, attorno al punto di vista.
export class DynShadow {
  constructor(R) {
    const s = 1024, pen = R.extensions.has('EXT_color_buffer_float') || R.extensions.has('EXT_color_buffer_half_float');
    this.rt = new THREE.WebGLRenderTarget(s, s, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const d = this.rt.depthTexture = new THREE.DepthTexture(s, s, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter;
    this.cam = new THREE.OrthographicCamera(-22, 22, 22, -22, 1, 90);
    this.cam.layers.set(1);
    this.mat = pen ? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }) : new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
    if (pen) {
      const n = s / 8, t = this.pen = new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, format: THREE.RGFormat, depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); U.uPen.value = t.texture;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); this.c0 = new THREE.Camera(); this.s0 = new THREE.Scene();
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uS: { value: this.rt.texture } }, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: `#include <packing>
          uniform highp sampler2D uS; void main() { ivec2 o = ivec2(gl_FragCoord.xy) * 8 - 4; vec2 a = vec2(0.0); for (int j = 0; j < 8; j++) for (int i = 0; i < 8; i++) { float d = unpackRGBAToDepth(texelFetch(uS, clamp(o + ivec2(i, j) * 2 + (j & 1), ivec2(0), ivec2(${s - 1})), 0)); if (d < .999) a += vec2(d, 1.0); } gl_FragColor = vec4(a / 64.0, 0.0, 1.0); }` })); m.frustumCulled = false; this.s0.add(m);
    }
    U.uShadow.value = d; SHADOW = OMBRE(pen);      // va creata prima dei materiali
    this.ord = (a, b) => !!a.object.isSkinnedMesh - !!b.object.isSkinnedMesh || a.id - b.id;     // figure e oggetti usano due shader: tenerli separati evita di cambiarlo a ogni pezzo
    this.v = new THREE.Vector3(); this.m = new THREE.Matrix4(); this.b = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  }
  render(renderer, scene, p) {
    const c = this.cam, t = 44 / 1024;
    c.position.copy(p).addScaledVector(SUN_DIR, 45); c.up.set(0, 1, 0); c.lookAt(p); c.updateMatrixWorld();
    // aggancio al texel: l'ombra non trema quando ci si muove
    const x = this.v.copy(c.position).applyMatrix4(this.m.makeRotationFromQuaternion(c.quaternion).invert());
    const dx = Math.round(x.x / t) * t - x.x, dy = Math.round(x.y / t) * t - x.y;
    c.translateX(dx); c.translateY(dy); c.updateMatrixWorld();
    U.uShadowM.value.copy(this.b).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse.copy(c.matrixWorld).invert());
    const o = scene.overrideMaterial; scene.overrideMaterial = this.mat;
    renderer.setOpaqueSort(this.ord); renderer.setRenderTarget(this.rt); renderer.getClearColor(this.cc ||= new THREE.Color()); renderer.setClearColor(0xffffff, 1); renderer.clear(); renderer.render(scene, c); renderer.setClearColor(this.cc, 1); renderer.setOpaqueSort(null);
    scene.overrideMaterial = o; if (this.pen) { renderer.setRenderTarget(this.pen); renderer.render(this.s0, this.c0); } renderer.setRenderTarget(null); U.uShadowOn.value = 1;
  }
}
