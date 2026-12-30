// Mondo: carica i dati impacchettati, disegna a blocchi, risponde a raggi, urti, quote, luce ambiente.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { MeshoptDecoder } from '../vendor/meshopt_decoder.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { prendi } from './carica.js';
import { Prato } from './prato.js';
import { Cose } from './cose.js';
import { Visto } from './visto.js';
import { Strade } from './strada.js';
import { lanterna } from './faro.js';
import { worldMaterial, glassMaterial, terrainMaterial, seaMaterial, litMaterial, U, SUN_DIR, FINISH, TILING, NUBE, nubeAt } from './gfx.js';

const V = window.ASSET_V || '', LAYERS = 25, OGGETTI = 14;      // l'ultimo strato e' la corteccia dei tronchi; OGGETTI: atlante di mobili e auto
const url = (f) => `assets/world/${f}${V}`;

async function image(f, onp, w) {
  const b = await prendi(url(f), 'blob'); onp(b.size);
  return createImageBitmap(b, { ...(w ? { resizeWidth: w, resizeHeight: w, resizeQuality: 'medium' } : {}), imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
}
function pixels(img) {
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
  return x.getImageData(0, 0, img.width, img.height).data;
}
function tex2d(img, o = {}) {
  const t = new THREE.Texture(img);
  t.flipY = false; t.generateMipmaps = !!o.mip; t.minFilter = o.mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = THREE.LinearFilter;
  if (o.red) { t.format = THREE.RedFormat; }
  if (o.srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}
// Colori delle superfici: un KTX2 per strato, uniti in un solo array che resta compresso in memoria video.
// size sceglie quanti livelli grandi saltare (telefoni lenti).
async function compressed(files, size, aniso, renderer) {
  const l = new KTX2Loader().setTranscoderPath('vendor/three/addons/libs/basis/').detectSupport(renderer);
  try {
    const T = await Promise.all(files.map(async (f) => l._createTexture(await f)));
    if (T[0].format === THREE.RGBAFormat) size = Math.min(size, 512);   // scheda senza formati compressi: si risparmia memoria
    const skip = Math.max(0, T[0].mipmaps.findIndex((m) => m.width <= size)), mips = [];
    for (let k = skip; k < T[0].mipmaps.length; k++) {
      const { width, height, data: d0 } = T[0].mipmaps[k], data = new Uint8Array(d0.byteLength * T.length);
      T.forEach((t, i) => { const d = t.mipmaps[k].data; data.set(new Uint8Array(d.buffer, d.byteOffset, d.byteLength), i * d0.byteLength); });
      mips.push({ data, width, height });
    }
    const t = new THREE.CompressedArrayTexture(mips, mips[0].width, mips[0].height, T.length, T[0].format, T[0].type);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = false;
    t.anisotropy = aniso; t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true;
    return t;
  } finally { l.dispose(); }
}
// altezze per il rilievo: tre strisce grigie una sotto l'altra (ciottoli, pietra, mattoni) nei canali r, g, b
function rilievo(img) {
  const s = img.width, d = pixels(img), n = s * s * 4, o = new Uint8Array(n); for (let i = 0; i < n; i += 4) { o[i] = d[i]; o[i + 1] = d[n + i]; o[i + 2] = d[2 * n + i]; o[i + 3] = 255; }
  const t = new THREE.DataTexture(o, s, s, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
// striscia verticale di N strati quadrati -> array di texture
async function layers(img, size, srgb, aniso) {
  const n = Math.round(img.height / img.width), s = img.width, data = new Uint8Array(size * size * 4 * n);
  const c = document.createElement('canvas'); c.width = c.height = size;
  const x = c.getContext('2d', { willReadFrequently: true });
  for (let i = 0; i < n; i++) { x.drawImage(img, 0, i * s, s, s, 0, 0, size, size); data.set(x.getImageData(0, 0, size, size).data, i * size * size * 4); }
  const t = new THREE.DataArrayTexture(data, size, size, n);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

// tipo di superficie colpita, per polvere e suoni
export const SURF = { signs: 'ferro', signs2: 'ferro', plaster: 'muro', brick: 'muro', concrete: 'muro', stone: 'muro', rock: 'muro', tile: 'muro', cobble: 'muro', asphalt: 'muro', tar: 'muro', rooftile: 'muro',
  planks: 'legno', wood: 'legno', crate: 'legno', parquet: 'legno', corrug: 'ferro', metal: 'ferro', paint: 'ferro', fabric: 'terra', hay: 'terra', grass: 'terra', dirt: 'terra', sand: 'terra' };

export class World {
  constructor(q) { this.q = q; this.group = new THREE.Group(); }

  async load(renderer, progress) {
    await MeshoptDecoder.ready;
    let got = 0; const onp = (n) => { got += n; progress(got); };
    const col = Array.from({ length: LAYERS }, (_, i) => prendi(url(`tex/${String(i).padStart(2, '0')}.ktx2`)).then((b) => { onp(b.byteLength); return b; }));
    const ogg = Array.from({ length: OGGETTI }, (_, i) => prendi(url(`cose/${String(i).padStart(2, '0')}.ktx2`)).then((b) => { onp(b.byteLength); return b; }));
    const [bin, vis, wn, lv, lmi, lmd, tri, trd, trs, prb, ri] = await Promise.all([
      ...['world', 'visto'].map((f) => prendi(url(f + '.bin')).then((b) => { onp(b.byteLength); return b; })),
      ...['world_n', 'leaves', 'lm_i', 'lm_d', 'tr_i', 'tr_d', 'tr_s', 'probes', ...(this.q.rilievo ? ['rilievo'] : [])].map((f) => image(f + '.webp', onp, f === 'tr_d' && (this.q.tex < 1024 || renderer.capabilities.maxTextureSize < 4096) ? 2048 : 0))]);
    const hl = new Uint32Array(bin, 0, 2)[1];
    const man = this.man = JSON.parse(new TextDecoder().decode(new Uint8Array(bin, 8, hl)));
    const base = 8 + hl, raw = new Uint8Array(bin);
    const get = (n) => {
      const [o, len, k, count, stride] = man.dir[n], src = raw.subarray(base + o, base + o + len);
      if (k === 'r') return src.slice();
      const out = new Uint8Array(count * stride);
      if (k === 'v') MeshoptDecoder.decodeVertexBuffer(out, count, stride, src);
      else if (k === 'i') MeshoptDecoder.decodeIndexBuffer(out, count, stride, src);
      else MeshoptDecoder.decodeIndexSequence(out, count, stride, src);
      return out;
    };
    const u32 = (a) => new Uint32Array(a.buffer, a.byteOffset, a.byteLength >> 2), f32 = (a) => new Float32Array(a.buffer, a.byteOffset, a.byteLength >> 2);
    this.half = man.half; this.hn = man.hn; this.cell = man.cell;
    const q = this.q, an = Math.min(q.aniso, renderer.capabilities.getMaxAnisotropy());
    const T = await compressed(col, q.tex, an, renderer), Nn = q.normals ? await layers(wn, 512, false, Math.min(an, 2)) : null;
    const RI = ri ? rilievo(ri) : null, TI = tex2d(tri), TD = tex2d(trd, { red: true });
    this.names = Object.keys(man.layers);
    const hs = get('hm'), H = this.H = new Float32Array(new Int16Array(hs.buffer, hs.byteOffset, hs.byteLength >> 1)).map((x) => x / 100);
    const hh = new Uint16Array(H.length); for (let i = 0; i < H.length; i++) hh[i] = THREE.DataUtils.toHalfFloat(H[i]);
    const ht = new THREE.DataTexture(hh, this.hn, this.hn, THREE.RedFormat, THREE.HalfFloatType); ht.minFilter = ht.magFilter = THREE.LinearFilter; ht.needsUpdate = true;
    // --- strutture
    const mat = worldMaterial(T, Nn, tex2d(lmi), tex2d(lmd, { red: true }), man.imax, man.layers, ht, man.half, q, RI);
    this.chunks = [];
    for (const c of man.chunks) {
      const [, , , n, st] = man.dir[c.v], src = get(c.v), g = new THREE.BufferGeometry();
      const s16 = new Uint16Array(src.buffer), i16 = new Int16Array(src.buffer), i8 = new Int8Array(src.buffer);
      const w = st >> 1;
      const p = new Uint16Array(n * 4), nn = new Int8Array(n * 4), t = new Int8Array(n * 4), uv = new Int16Array(n * 2), lm = new Uint16Array(n * 2), col = new Uint8Array(n * 4);
      for (let i = 0; i < n; i++) {
        const a = i * w, b = i * st;
        p[i * 4] = s16[a]; p[i * 4 + 1] = s16[a + 1]; p[i * 4 + 2] = s16[a + 2];
        for (let k = 0; k < 4; k++) { nn[i * 4 + k] = i8[b + 8 + k]; t[i * 4 + k] = i8[b + 12 + k]; col[i * 4 + k] = src[b + 24 + k]; }
        uv[i * 2] = i16[a + 8]; uv[i * 2 + 1] = i16[a + 9]; lm[i * 2] = s16[a + 10]; lm[i * 2 + 1] = s16[a + 11];
      }
      g.setAttribute('position', new THREE.BufferAttribute(p, 4, true)); g.setAttribute('normal', new THREE.BufferAttribute(nn, 4, true));
      g.setAttribute('aTan', new THREE.BufferAttribute(t, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2, false));
      g.setAttribute('aLm', new THREE.BufferAttribute(lm, 2, true)); g.setAttribute('aCol', new THREE.BufferAttribute(col, 4, true));
      const ix = u32(get(c.i)); g.setIndex(new THREE.BufferAttribute(n < 65536 ? new Uint16Array(ix) : ix, 1));
      const m = new THREE.Mesh(g, mat);
      m.position.set(...c.lo); m.scale.setScalar(c.s); m.matrixAutoUpdate = false; m.updateMatrix(); m.updateMatrixWorld();
      const ce = c.lo.map((a, i) => (c.hi[i] - a) / 2 / c.s);
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...ce), Math.hypot(...ce));
      m.userData = { d: c.d, c: new THREE.Vector3(...c.lo.map((a, i) => (a + c.hi[i]) / 2)), r: Math.hypot(...ce) * c.s };
      this.group.add(m); this.chunks.push(m);
    }
    this.blF = man.chunks.findIndex((c) => !c.d && c.lo[0] < 152 && c.hi[0] > 152 && c.lo[2] < 141 && c.hi[2] > 141 && c.hi[1] > 25);      // il blocco con la cima del faro: se si vede lui, si vede la lanterna
    // --- terreno
    const TS = tex2d(trs); this.suolo = { lmI: TI, lmD: TD, splat: TS, alt: ht }; this.terrain(terrainMaterial(T, Nn, TS, TI, TD, man.imax, man.layers, man.half, q, RI));
    this.vetri(get('gl'));
    this.lanterna = lanterna(152, 20.98, 141); this.group.add(this.lanterna);
    // --- mare
    const sea = this.sea = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400, 1, 1).rotateX(-Math.PI / 2), seaMaterial(ht, this.half)); sea.renderOrder = 11; sea.frustumCulled = false; this.group.add(sea);
    this.plants(get, f32, u32, lv, T, Nn);
    // --- sonde di luce
    const pp = pixels(prb), np = man.probes.n; this.prN = np; this.prZ = man.probes.z; this.pr = pp; this.prW = np * 2; this.imax = man.imax;
    // --- collisioni
    const cp = new Int32Array(get('cp').buffer), pos = new Float32Array(cp.length); for (let i = 0; i < cp.length; i++) pos[i] = cp[i] / 1000;
    const cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); cg.setIndex(new THREE.BufferAttribute(u32(get('ci')), 1));
    this.cl = get('cl'); this.bvh = new MeshBVH(cg, { indirect: true, maxLeafTris: 8 }); this.cg = cg;
    // --- navigazione e bottino
    this.nn = f32(get('nn')); this.ns = u32(get('ns')); const nt = get('nt'); this.nt = new Uint16Array(nt.buffer, nt.byteOffset, nt.byteLength >> 1);
    this.navGrid(); const lo = f32(get('lo')); this.loot = []; for (let i = 0; i < lo.length; i += 4) this.loot.push([lo[i], lo[i + 1], lo[i + 2], lo[i + 3]]);
    this.splat = pixels(trs); this.splatN = trs.width;
    this.cose = new Cose(this, man, get, await compressed(ogg, q.tex, Math.min(an, 4), renderer), q);
    this.visto = new Visto(vis, this.half); this.ray0 = new THREE.Ray(); if (q.erba) this.prato = new Prato(this, q, TI, TD, this.group);
    return this;
  }

  // schegge rimaste nei telai: tre vertici per triangolo, in centimetri
  vetri(b) {
    const s = new Int16Array(b.buffer, b.byteOffset, b.byteLength >> 1), P = new Float32Array(s.length).map((_, i) => s[i] / 100), g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.computeVertexNormals(); const m = this.vm = new THREE.Mesh(g, glassMaterial()); m.renderOrder = 12; m.matrixAutoUpdate = false; this.group.add(m);
  }
  // alberi che coprono una zona, per le foglie cadute
  chiome(x, z, r) { return this.alberi.filter((t) => t[5] !== 1 && Math.hypot(t[0] - x, t[2] - z) < r + 5); }

  terrain(mat) {
    const n = this.hn, c = this.cell, h = this.half, H = this.H, K = 30; this.tiles = [];
    const nor = (i, j) => { const a = H[j * n + Math.max(i - 1, 0)], b = H[j * n + Math.min(i + 1, n - 1)], d = H[Math.max(j - 1, 0) * n + i], e = H[Math.min(j + 1, n - 1) * n + i]; const v = new THREE.Vector3(a - b, 2 * c, d - e).normalize(); return v; };
    for (let cj = 0; cj < (n - 1) / K; cj++) for (let ci = 0; ci < (n - 1) / K; ci++) {
      const m = K + 1, P = new Float32Array(m * m * 3), N = new Int8Array(m * m * 4), I = new Uint16Array(K * K * 6);
      let mx = -99;
      for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
        const x = ci * K + i, y = cj * K + j, k = j * m + i, v = nor(x, y), z = H[y * n + x]; mx = Math.max(mx, z);
        P[k * 3] = -h + x * c; P[k * 3 + 1] = z; P[k * 3 + 2] = -h + y * c; N[k * 4] = v.x * 127; N[k * 4 + 1] = v.y * 127; N[k * 4 + 2] = v.z * 127;
      }
      if (mx < -2.2) continue;
      let q = 0;
      // la diagonale e' la stessa del calcolo delle quote: da (0, 0) sud-ovest a ... in righe nord-sud la cella si spezza sull'altra
      for (let j = 0; j < K; j++) for (let i = 0; i < K; i++) { const a = j * m + i; I[q++] = a; I[q++] = a + m; I[q++] = a + m + 1; I[q++] = a; I[q++] = a + m + 1; I[q++] = a + 1; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
      const me = new THREE.Mesh(g, mat); me.matrixAutoUpdate = false; me.renderOrder = 5; this.group.add(me); this.tiles.push(me);
    }
    // cornice di colline e fondale lontano: il mondo non finisce di colpo
    const g = new THREE.BufferGeometry(), P = [], I = [];
    const ring = [[0, 0], [60, 6], [170, 24], [420, 46], [430, -8]];
    const S = 96;
    for (let r = 0; r < ring.length; r++) for (let s = 0; s < S; s++) {
      const e = s / S * 4, k = Math.floor(e), t = e - k, a = -h + t * 2 * h; let x, z;
      if (k === 0) { x = a; z = -h; } else if (k === 1) { x = h; z = a; } else if (k === 2) { x = -a; z = h; } else { x = -h; z = -a; }
      const l = Math.hypot(x, z), o = ring[r][0], y0 = this.height(x * .9999, z * .9999), land = THREE.MathUtils.smoothstep(-z, -120, -40);
      const w = Math.sin(s * .9) * .5 + Math.sin(s * 2.3 + r) * .5;
      P.push(x + x / l * o * 1.25, r === 0 ? y0 : (y0 * Math.max(0, 1 - o / 120) + ring[r][1] * (1 + w * .35)) * land - (1 - land) * 4, z + z / l * o * 1.25);
    }
    for (let r = 0; r < ring.length - 1; r++) for (let s = 0; s < S; s++) { const a = r * S + s, b = r * S + (s + 1) % S; I.push(a, b, a + S, b, b + S, a + S); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals();
    const far = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...U },
      vertexShader: 'varying vec3 vW, vN; void main() { vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform vec3 uSunCol; varying vec3 vW, vN; ${FINISH}
        float h(vec2 p) { return fract(sin(dot(p, vec2(12.98, 78.2))) * 43758.5); }
        float ns(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + 1.0), f.x), f.y); }
        void main() { vec3 n = normalize(vN); if (n.y < 0.0) n = -n; float t = ns(vW.xz * .035) * .6 + ns(vW.xz * .11) * .4, b = ns(vW.xz * .30) * .6 + ns(vW.xz * .62) * .4;
          vec3 a = mix(vec3(.060, .088, .022), vec3(.105, .115, .036), t); float w = smoothstep(.50, .60, ns(vW.xz * .021 + 7.0) * .6 + ns(vW.xz * .07) * .4); a = mix(a, vec3(.020, .040, .012) * (.6 + b * 1.1), w * smoothstep(.34, .52, b));
          gl_FragColor = chiudi(fogged(a * (vec3(.42, .50, .60) + uSunCol * max(dot(n, uSunDir), 0.0) * nube(vW)), vW)); }` }));
    far.renderOrder = 6; far.frustumCulled = false; this.group.add(far);
  }

  plants(get, f32, u32, lv, tex, nrm) {
    const t = tex2d(lv, { mip: true, srgb: true }); t.anisotropy = 4;
    const mat = this.leaf = new THREE.ShaderMaterial({
      // orlo delle foglie: il ritaglio decide quanti dei quattro campioni del pixel coprire, cosi' non e' piu' a scaletta. L'alfa sotto, che porta il bagliore, non si tocca
      ...(this.q.alone ? { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}),
      side: THREE.DoubleSide, defines: { BARK: LAYERS - 1, ...(nrm ? { NRM: 1 } : {}), ...(this.q.alone ? { ORLO: 1 } : {}) }, uniforms: { ...U, uMap: { value: t }, uTex: { value: tex }, uNrm: { value: nrm } },
      vertexShader: /* glsl */`
        attribute vec4 aC; attribute vec4 aP; attribute vec2 aQ; attribute vec4 aL; uniform float uTime;
        varying vec2 vUv; varying vec4 vC; varying vec3 vW, vN, vL; varying float vS;
        uniform sampler2D uNoi; uniform vec4 uVento; uniform vec3 uSunDir; ${NUBE}
        void main() {
          float c = cos(aQ.x), s = sin(aQ.x); mat3 R = mat3(c, 0, -s, 0, 1, 0, s, 0, c);
          vec3 p = R * position * aP.w; float lf = aC.a;
          float w = lf * (position.y * .012 + .012);
          p.x += sin(uTime * 1.3 + aP.x * .7 + position.y * .9 + position.x) * w; p.z += cos(uTime * 1.05 + aP.z * .6 + position.z * 1.3) * w;
          vec4 q = vec4(p + aP.xyz, 1.0); vW = q.xyz; vN = R * normal; vC = aC;
          // tronco: una foto a giro, un po' avvitata perche' le placche non si ripetano in colonna; ogni pianta parte da un punto diverso
          vUv = lf > .5 ? vec2(uv.x, 1.0 - uv.y) : vec2(uv.x * .5 + uv.y * .36, -uv.y * 1.7) + fract(aP.xz * vec2(.37, .71)); vL = aL.rgb; vS = aL.a * nube(aP.xyz + vec3(0.0, 3.0, 0.0));
          gl_Position = projectionMatrix * viewMatrix * q;
        }`,
      fragmentShader: /* glsl */`
        precision highp sampler2DArray;
        uniform sampler2D uMap; uniform sampler2DArray uTex, uNrm; uniform vec3 uSunCol; varying vec2 vUv; varying vec4 vC; varying vec3 vW, vN, vL; varying float vS;
        ${FINISH}${TILING}
        void main() {
          vec3 a = vC.rgb, n = normalize(vN), V = normalize(vW - cameraPosition); float tr = 0.0, sp = 0.0, co = 1.0;
          if (vC.a > .5) {
            vec4 t = texture2D(uMap, vUv);
            #ifdef ORLO
              co = clamp((t.a - .42) / max(fwidth(t.a), 1e-3) + .5, 0.0, 1.0); if (co < .06) discard;
            #else
              if (t.a < .42) discard;
            #endif
            a *= t.rgb; a = mix(vec3(dot(a, vec3(.3, .6, .1))), a, .86) * vec3(.90, .84, .74); tr = 1.0;
          } else {
            // la foto divisa per il suo colore medio: la tinta la da' la specie
            vec3 b = vec3(vUv, float(BARK));
            a *= texture(uTex, b).rgb * vec3(3.5, 4.8, 6.4) * (.72 + .5 * vn(vW.xz * .9 + vW.y * .35));
            #ifdef NRM
              vec2 g = (texture(uNrm, b).rg * 2.0 - 1.0) * (1.0 - smoothstep(.010, .028, max(length(dFdx(vUv)), length(dFdy(vUv)))));
              n = normalize(n + (normalize(cross(vec3(0.0, 1.0, 0.0), n) + 1e-4) * g.x + vec3(0.0, 1.0, 0.0) * g.y) * 1.25);
            #endif
          }
          float nl = dot(n, uSunDir), v = max(dot(V, uSunDir), 0.0);
          float d = mix(max(nl, 0.0), pow(clamp((nl + .45) / 1.45, 0.0, 1.0), 1.5), tr);
          // dentro la chioma la luce del cielo cala: la parte bassa resta piu' scura e fredda
          vec3 c = a * (vL * mix(.62 + .38 * n.y, .50 + .50 * smoothstep(-.6, .9, n.y), tr) + uSunCol * d * vS
                 + uSunCol * vec3(.80, 1.05, .28) * tr * (pow(v, 3.0) * .75 + max(-nl, 0.0) * .16) * vS);
          gl_FragColor = chiudi(fogged(c, vW));
          #ifdef ORLO
            gl_FragColor.a = co;
          #endif
        }`,
    });
    const tr = f32(get('tr')), by = [[], [], [], []];
    for (let i = 0; i < tr.length; i += 6) by[tr[i + 5]].push(tr.subarray(i, i + 6));
    this.trees = []; this.piante = []; this.alberi = by[0].concat(by[2]); this.cespugli = by[3];
    const S = 60;
    for (let ty = 0; ty < 4; ty++) for (let l = 0; l < 2; l++) {
      const k = `${ty}${l}`, v = f32(get('pv' + k)), n = v.length / 12, ib = new THREE.InterleavedBuffer(v, 12);
      const cells = new Map();
      for (const t of by[ty]) { const key = Math.floor((t[0] + this.half) / S) + ',' + Math.floor((t[2] + this.half) / S); if (!cells.has(key)) cells.set(key, []); cells.get(key).push(t); }
      const ix = new THREE.BufferAttribute(new Uint16Array(u32(get('pi' + k))), 1); let z = this.piante.length - (l ? cells.size : 0);
      for (const list of cells.values()) {
        const g = new THREE.InstancedBufferGeometry(); g.setIndex(ix);
        g.setAttribute('position', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(ib, 3, 3));
        g.setAttribute('uv', new THREE.InterleavedBufferAttribute(ib, 2, 6)); g.setAttribute('aC', new THREE.InterleavedBufferAttribute(ib, 4, 8));
        const P = new Float32Array(list.length * 4), Q = new Float32Array(list.length * 2), L = this._pl ||= [];
        const c = new THREE.Vector3(); list.forEach((t, i) => { P.set([t[0], t[1], t[2], t[3]], i * 4); Q[i * 2] = t[4]; c.x += t[0]; c.y += t[1]; c.z += t[2]; }); c.divideScalar(list.length);
        const al = new THREE.InstancedBufferAttribute(new Float32Array(list.length * 4).fill(.6), 4);
        g.setAttribute('aP', new THREE.InstancedBufferAttribute(P, 4)); g.setAttribute('aQ', new THREE.InstancedBufferAttribute(Q, 2)); g.setAttribute('aL', al);
        g.instanceCount = list.length;
        let r = 0; for (const t of list) r = Math.max(r, Math.hypot(t[0] - c.x, t[1] - c.y, t[2] - c.z) + 10);
        const m = new THREE.Mesh(g, mat); m.matrixAutoUpdate = false; g.boundingSphere = new THREE.Sphere(c, r); m.renderOrder = 4;
        m.userData = { l, ty, c, r, P, al }; this.group.add(m); if (l) this.piante[z++][1] = m; else this.piante[z++] = [m]; this.trees.push(m);
      }
    }
  }
  // luce delle piante: una sola volta, dalle sonde e dal raggio verso il sole
  lightPlants() {
    const a = new THREE.Vector3(), b = new THREE.Vector3(), p = new THREE.Vector3();
    for (const m of this.trees) {
      const { P, al, ty } = m.userData, h = [6.4, 4.5, 2.8, .7][ty];
      for (let i = 0; i < al.count; i++) {
        p.set(P[i * 4], P[i * 4 + 1] + h * P[i * 4 + 3], P[i * 4 + 2]); this.probe(p, a, b);
        al.setXYZW(i, a.x, a.y, a.z, this.sunRay(p) ? 1 : 0);
      }
      al.needsUpdate = true;
    }
  }

  // visibilita' per distanza, una volta per fotogramma
  cull(cam, k = 1, pie = null) {
    const p = cam.position, v = this.visto.da(p), si = (i) => !v || (v[i >> 3] >> (i & 7) & 1) === 1, [n0, n1, n2] = this.visto.h.nomi; if (this.prato) { this.prato.update(cam, pie, !this.nato); this.nato = true; } if (this.campo) this.campo.update(cam, this.campoK); this.cose.update(cam, k, v, n1);
    this.chunks.forEach((m, i) => { const u = m.userData; const d = p.distanceTo(u.c) - u.r; m.visible = si(i) && (!u.d || d < this.q.detail * k); m.renderOrder = Math.max(d + u.r * .6, 0) * .001; });      // dal piu' vicino: i muri coprono e il resto non si calcola
    this.lanterna.visible = si(this.blF) && p.distanceTo(this.lanterna.position) < 260;
    this.tiles.forEach((m, i) => { m.visible = si(n0 + i); });
    this.piante.forEach((l, i) => { const u = l[0].userData, d = p.distanceTo(u.c) - u.r, near = d < this.q.lod * k * (u.ty === 3 ? .7 : 1), s = si(n2 + i); l[0].visible = s && near; l[1].visible = s && !near && (u.ty !== 3 || d < 170 * k); });
  }

  height(x, z) {
    const n = this.hn, H = this.H, u = Math.min(Math.max((x + this.half) / this.cell, 0), n - 1.001), v = Math.min(Math.max((z + this.half) / this.cell, 0), n - 1.001);
    const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * n + i, h00 = H[k], h10 = H[k + 1], h01 = H[k + n], h11 = H[k + n + 1];
    return a > b ? h00 + (h10 - h00) * a + (h11 - h10) * b : h00 + (h11 - h01) * a + (h01 - h00) * b;
  }
  normal(x, z, o) { const e = .8; return o.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }

  // raggio contro strutture e terreno. Ritorna distanza (o max) e riempie hit
  ray(ox, oy, oz, dx, dy, dz, max, hit) {
    const r = this.ray0; r.origin.set(ox, oy, oz); r.direction.set(dx, dy, dz);
    let best = max; const h = this.bvh.raycastFirst(r, THREE.DoubleSide, 0, max);
    if (h) { best = h.distance; if (hit) { hit.n.copy(h.face.normal); if (hit.n.dot(r.direction) > 0) hit.n.negate(); const l = this.cl[h.faceIndex]; hit.layer = l & 63; hit.finto = l > 63; hit.terrain = false; } }
    // terreno: passo proporzionale all'altezza, poi bisezione
    if (dy < .35) {
      let t = 0, pt = 0;
      for (let i = 0; i < 220 && t < best; i++) {
        const g = oy + dy * t - this.height(ox + dx * t, oz + dz * t);
        if (g < 0) {
          let a = pt, b = t; for (let k = 0; k < 9; k++) { const m = (a + b) / 2; if (oy + dy * m - this.height(ox + dx * m, oz + dz * m) < 0) b = m; else a = m; }
          if (b < best) { best = b; if (hit) { this.normal(ox + dx * b, oz + dz * b, hit.n); hit.layer = this.ground(ox + dx * b, oz + dz * b); hit.finto = false; hit.terrain = true; } }
          break;
        }
        pt = t; t += Math.max(.35, g * .7);
      }
    }
    if (hit) { hit.hit = best < max; hit.d = best; hit.p.set(ox + dx * best, oy + dy * best, oz + dz * best); }
    return best;
  }
  clear(a, b) { const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, l = Math.hypot(dx, dy, dz); if (l < .01) return true; return this.ray(a.x, a.y, a.z, dx / l, dy / l, dz / l, l - .05, null) >= l - .06; }
  blocked(ox, oy, oz, dx, dy, dz, max) { const r = this.ray0; r.origin.set(ox, oy, oz); r.direction.set(dx, dy, dz); return !!this.bvh.raycastFirst(r, THREE.DoubleSide, 0, max); }
  sunRay(p) { return !this.blocked(p.x, p.y, p.z, SUN_DIR.x, SUN_DIR.y, SUN_DIR.z, 90); }
  sunVis(p) { return this.sunRay(p) ? nubeAt(p) : 0; }
  ground(x, z) {
    const n = this.splatN, i = Math.min(n - 1, Math.max(0, ((x / (2 * this.half) + .5) * n) | 0)), j = Math.min(n - 1, Math.max(0, ((z / (2 * this.half) + .5) * n) | 0)), k = (j * n + i) * 4, s = this.splat, L = this.man.layers;
    return s[k + 1] > 128 ? L.asphalt : s[k + 2] > 128 ? L.cobble : this.height(x, z) < 1.8 ? L.sand : s[k] > 120 ? L.dirt : L.grass;
  }
  surf(layer) { return SURF[this.names[layer]] || 'muro'; }

  // luce ambiente nel punto: up = da sopra, dn = da sotto
  probe(p, up, dn) {
    const n = this.prN, W = this.prW, d = this.pr, s = 2 * this.half / n;
    const u = Math.min(Math.max((p.x + this.half) / s - .5, 0), n - 1.001), v = Math.min(Math.max((p.z + this.half) / s - .5, 0), n - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j;
    const h = p.y - Math.max(0, this.height(p.x, p.z)), Z = this.prZ; let l = 0; while (l < Z.length - 2 && h > Z[l + 1]) l++;
    const c = Math.min(1, Math.max(0, (h - Z[l]) / (Z[l + 1] - Z[l])));
    up.set(0, 0, 0); dn.set(0, 0, 0);
    for (let q = 0; q < 8; q++) {
      const w = (q & 1 ? a : 1 - a) * (q & 2 ? b : 1 - b) * (q & 4 ? c : 1 - c); if (w < .001) continue;
      // immagine: strati dal basso (ultimo) verso l'alto, righe da nord a sud dentro lo strato
      const row = (Z.length - 1 - (l + (q >> 2))) * n + j + ((q >> 1) & 1), k = (row * W + i + (q & 1)) * 4, k2 = k + n * 4;
      const f = (x) => (x / 255) ** 2 * this.imax * w;
      up.x += f(d[k]); up.y += f(d[k + 1]); up.z += f(d[k + 2]); dn.x += f(d[k2]); dn.y += f(d[k2 + 1]); dn.z += f(d[k2 + 2]);
    }
  }

  // percorsi con Recast, caricati una volta sola e senza far aspettare nessuno
  preparaStrade() { return this.strP ||= Strade.carica(url).then((s) => { this.strade = s; }).catch((e) => { console.warn('strade', e); }); }

  // --- grafo
  navGrid() {
    const n = this.nn, g = this.ng = new Map();
    for (let i = 0; i < n.length / 4; i++) { let vivo = false; for (let e = this.ns[i]; e < this.ns[i + 1] && !vivo; e++) vivo = this.nt[e] !== i; if (!vivo) continue; const k = ((n[i * 4] + 256) >> 3) * 64 + ((n[i * 4 + 2] + 256) >> 3); if (!g.has(k)) g.set(k, []); g.get(k).push(i); }
    this.nc = n.length / 4;
  }
  // il nodo piu' vicino; con see, il piu' vicino che si raggiunge in linea retta. Si cerca ad anelli di caselle e si guarda dal piu' vicino in poi
  nearNode(x, y, z, see = false) {
    const n = this.nn, cx = (x + 256) >> 3, cz = (z + 256) >> 3, V = this.vicini ||= [];
    for (let r = 1; r < 5; r++) {
      let b = -1, bd = 1e9; V.length = 0;
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
        if (r > 1 && Math.abs(i) < r && Math.abs(j) < r) continue; const l = this.ng.get((cx + i) * 64 + cz + j); if (!l) continue;
        for (const k of l) { const dx = n[k * 4] - x, dy = n[k * 4 + 1] - y, dz = n[k * 4 + 2] - z, d = dx * dx + dz * dz + dy * dy * 6; if (see) V.push([d, k]); else if (d < bd) { bd = d; b = k; } }
      }
      if (!see) { if (b >= 0) return b; continue; }
      V.sort((a, b) => a[0] - b[0]); for (const [d, k] of V) { if (d < 4) return k; const dx = n[k * 4] - x, dy = n[k * 4 + 1] - y, dz = n[k * 4 + 2] - z, L = Math.sqrt(dx * dx + dy * dy + dz * dz); if (!this.blocked(x, y + 1, z, dx / L, dy / L, dz / L, L)) return k; }
    }
    return -1;
  }
}
