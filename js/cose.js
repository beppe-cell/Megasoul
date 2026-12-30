// Mobili, oggetti e auto: ogni piano di un edificio (o ogni auto) e' un gruppo unito in una maglia sola, preparata in un filo a parte
// (js/unisci.js) quando il giocatore si avvicina. La luce viene dagli otto angoli di ogni copia, in sei direzioni, con l'ombra propria del modello.
import * as THREE from 'three';
import { unisci } from './unisci.js';
import { U, ARIA_V, FINISH, SHADOW, TILING, ZONE, SPEC } from './gfx.js';

// Un vertice, 24 byte: posto i16x4 (w = quota sopra la base), normale i8x4, uv u16x2, luce u8x4 (radice, sole), tinta u8x3 e strato.

function materiale(tex, imax, auto) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, defines: auto ? { ARIAV: 1, AUTO: 1 } : { ARIAV: 1 }, uniforms: { ...U, uTex: { value: tex }, uImax: { value: imax } },
    vertexShader: /* glsl */`
      attribute vec4 position4, aL, aT; varying vec2 vUv; varying vec3 vW, vN, vL, vT; varying float vS, vH; flat varying float vLay;${ARIA_V}
      void main() {
        vec4 w = modelMatrix * vec4(position4.xyz, 1.0); vW = w.xyz; ariaV(vW); vH = position4.w * 4.0; vN = normal; vUv = uv; vL = aL.rgb; vS = aL.a; vT = aT.rgb * 2.5; vLay = floor(aT.a * 255.0 + .5);
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      precision highp sampler2DArray;
      varying vec2 vUv; varying vec3 vW, vN, vL, vT; varying float vS, vH; flat varying float vLay; uniform sampler2DArray uTex; uniform float uImax; uniform vec3 uSunCol;
      ${FINISH} ${SHADOW} ${ZONE} ${TILING} ${SPEC}
      void main() {
        vec4 t = texture(uTex, vec3(vUv, vLay)); vec3 n = normalize(vN), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.0) n = normalize(n - 1.02 * dot(n, V) * V);
        vec3 ind = vL * vL * uImax; float nl = max(dot(n, uSunDir), 0.0), sun = vS > .02 ? vS * dynShadow(vW) * NUBE(vW) : 0.0;
        #ifdef AUTO
          float ver = smoothstep(.62, .88, t.a), vet = 1.0 - smoothstep(.12, .38, t.a); vec4 z = vn4(vW.xz * 1.3 + vW.y * 1.7);
          vec3 a = t.rgb * mix(vec3(1.0), vT, ver); float pol = clamp((1.0 - vH / .80) * (.30 + .75 * z.g), 0.0, .55) * (.35 + .65 * smoothstep(.02, .16, dot(a, vec3(.33)))) + max(n.y, 0.0) * .13 * z.b;      // fango in basso, polvere sopra
          a = mix(a, vec3(.235, .20, .155) * (.8 + .4 * z.r), pol * (1.0 - vet * .55)); a = mix(a, vec3(.012, .016, .018), vet * .9);
          float r = mix(mix(.62, .20, ver), .06, vet) + pol * .5, f0 = mix(.04, .075, vet), nv = max(dot(n, V), 0.0);
          vec3 R = reflect(-V, n), c = a * (ind + uSunCol * nl * sun + lampo(vW, n)) + uSunCol * glint(n, V, min(r, .9)) * sun * (1.0 + ver * .6);
          // riflesso: cielo sopra l'orizzonte, case e terra sotto; la luce che arriva davvero ne regola la forza
          float fr = (f0 + (1.0 - f0) * pow(1.0 - nv, 5.0)) * (1.0 - smoothstep(.35, .95, r)), lu = dot(ind, vec3(.33)); vec3 giu = ind * vec3(.42, .38, .32);
          vec3 rif = mix(giu, skyAt(vec3(R.x, abs(R.y) + .03, R.z), r * 6.0) * clamp(lu * 2.6, .25, 1.0), smoothstep(-.02, .22, R.y + (z.a - .5) * .06));
          rif = mix(vec3(dot(rif, vec3(.3, .59, .11))) * vec3(1.0, 1.02, 1.05), rif, .55); c += rif * fr;      // l'aria sporca smorza il blu del cielo
        #else
          vec3 a = t.rgb * vT; float r = clamp(1.0 - t.a * .82, .16, 1.0);
          vec3 c = a * (ind + uSunCol * nl * sun + lampo(vW, n));
          if (r < .8) { float nv = max(dot(n, V), 0.0); c += uSunCol * glint(n, V, r) * sun + ind * (1.0 - r) * (.05 + .55 * pow(1.0 - nv, 4.0)); }      // al chiuso il lucido prende la luce della stanza
          float sp = smoothstep(.90, .95, t.a);      // specchi: pavimento, parete e soffitto della stanza, che scorrono con lo sguardo
          if (sp > 0.0) { vec3 R = reflect(-V, n), st = mix(vec3(.30, .17, .10), vec3(.80, .74, .64), smoothstep(-.30, -.24, R.y)); st = mix(st, vec3(1.0, .96, .88), smoothstep(.40, .44, R.y)); st *= .72 + .5 * smoothstep(-.7, .7, R.x + R.z) + .10 * vn4(R.xz * 9.0 + R.y * 5.0).g; c = mix(c, (ind + .02) * st * (.55 + .45 * smoothstep(.1, .7, dot(a, vec3(.33)))), sp * smoothstep(.05, .5, dot(a, vec3(.33))) * .9); }
        #endif
        gl_FragColor = chiudi(fogged(zoneGlow(c, vW), vW));
      }`,
  });
}

export class Cose {
  constructor(w, man, get, tex, q) {
    this.w = w; this.q = q; this.group = new THREE.Group(); w.group.add(this.group); const C = man.cose; this.coda = null; this.t = 0;
    this.mat = [materiale(tex, man.imax, 0), materiale(tex, man.imax, 1)]; const u32 = (a) => new Uint32Array(a.buffer, a.byteOffset, a.byteLength >> 2);
    this.mod = C.mod.map(([n, lo, hi, s], k) => { const b = get('mv' + k); return { n, lo, hi, s, b, d: new DataView(b.buffer, b.byteOffset, b.byteLength), c: b.byteLength / 16, i: [u32(get('ma' + k)), u32(get('mb' + k))] }; });
    const ib = get('ci_'), d = new DataView(ib.buffer, ib.byteOffset, ib.byteLength), n = ib.byteLength / 36, L = this.luce = get('cl_'); this.sole = get('cs_'); this.co = []; let at = 0;
    for (let i = 0; i < n; i++) { const o = i * 36, m = new Float32Array(9), k = d.getUint8(o + 33); for (let j = 0; j < 9; j++) m[j] = d.getInt16(o + 12 + j * 2, true) / 8191; this.co.push({ p: [0, 4, 8].map((j) => d.getFloat32(o + j, true)), m, t: [ib[o + 30], ib[o + 31], ib[o + 32]], k, at, l: L.subarray(i * 144, i * 144 + 144) }); at += this.mod[k].c; }
    this.gr = C.gr.map(([a, b, auto], n) => {
      const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let nv = 0; const ni = [0, 0];
      for (let i = a; i < b; i++) { const c = this.co[i], m = this.mod[c.k]; nv += m.c; ni[0] += m.i[0].length; ni[1] += m.i[1].length; for (let e = 0; e < 8; e++) { const x = e & 1 ? m.hi[0] : m.lo[0], y = e & 2 ? m.hi[1] : m.lo[1], z = e & 4 ? m.hi[2] : m.lo[2]; for (let j = 0; j < 3; j++) { const v = c.p[j] + c.m[j * 3] * x + c.m[j * 3 + 1] * y + c.m[j * 3 + 2] * z; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; } } }
      return { n, a, b, auto, lo, hi, nv, ni, c: new THREE.Vector3(...lo.map((v, j) => (v + hi[j]) / 2)), r: Math.hypot(...lo.map((v, j) => hi[j] - v)) / 2, s: Math.max(...lo.map((v, j) => hi[j] - v)) / 2 + .001, d: 1e9, mesh: null, uso: 0 };
    });
  }

  // il filo riceve una volta sola modelli, copie e luce; se non parte si fa qui, un gruppo per fotogramma
  avvia() {
    try {
      const f = new Worker(new URL('./unisci.js' + (window.ASSET_V || ''), import.meta.url), { type: 'module' }); f.onerror = () => { this.filo = null; this.coda = null; }; f.onmessage = ({ data }) => { this.arrivo = data; };
      const mod = this.mod.map(({ lo, hi, s, b, c, i }) => ({ lo, hi, s, c, b: b.slice(), i: i.map((x) => x.slice()) })), sole = this.sole.slice(), luce = this.luce.slice();
      f.postMessage({ D: { mod, sole, luce, co: this.co.map(({ p, m, t, k, at }) => ({ p, m, t, k, at })) } }, [sole.buffer, luce.buffer, ...mod.flatMap((m) => [m.b, ...m.i]).map((a) => a.buffer)]); this.filo = f;
    } catch (e) { this.filo = null; }
  }
  dati(g) { return { a: g.a, b: g.b, lo: g.lo, c: g.c.toArray(), s: g.s, nv: g.nv, ni: g.ni }; }
  monta(g, { P, N, T, L, C, I }) {
    const A = { position4: [P, 4], normal: [N, 4], uv: [T, 2], aL: [L, 4], aT: [C, 4] }; for (const k in A) A[k] = new THREE.BufferAttribute(A[k][0], A[k][1], true);
    g.mesh = I.map((ix, z) => {
      const G = new THREE.BufferGeometry(); for (const k in A) G.setAttribute(k, A[k]); G.setIndex(new THREE.BufferAttribute(ix, 1)); G.boundingSphere = new THREE.Sphere(new THREE.Vector3(), g.r / g.s);
      const m = new THREE.Mesh(G, this.mat[g.auto === 1 ? 1 : 0]); m.position.copy(g.c); m.scale.setScalar(g.s); m.matrixAutoUpdate = false; m.updateMatrix(); m.updateMatrixWorld(); m.visible = false; this.group.add(m); return m;
    });
  }

  via(g) { for (const m of g.mesh) { this.group.remove(m); m.geometry.dispose(); } g.mesh = null; }

  // visibilita' e preparazione, una volta per fotogramma. v: che cosa si vede da qui (js/visto.js), i mobili stanno da n in poi
  // ogni oggetto come scatola piena: per la mappa degli ingombri di js/sole.js
  scatole() {
    const n = this.co.length, P = new Float32Array(n * 24), I = new Uint32Array(n * 36), F = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3];
    this.co.forEach((c, i) => { const m = this.mod[c.k]; for (let e = 0; e < 8; e++) { const x = e & 1 ? m.hi[0] : m.lo[0], y = e & 2 ? m.hi[1] : m.lo[1], z = e & 4 ? m.hi[2] : m.lo[2]; for (let j = 0; j < 3; j++) P[(i * 8 + e) * 3 + j] = c.p[j] + c.m[j * 3] * x + c.m[j * 3 + 1] * y + c.m[j * 3 + 2] * z; } F.forEach((f, k) => { I[i * 36 + k] = i * 8 + f; }); });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); return g;
  }
  update(cam, k, v, n0) {
    const [r0, r1, nmax, rc] = this.q.cose, p = cam.position, viste = this.viste ||= []; let att = null, aV = 0, n = 0, q = 0; viste.length = 0;
    for (const g of this.gr) {
      const x = Math.max(g.lo[0] - p.x, 0, p.x - g.hi[0]), y = Math.max(g.lo[1] - p.y, 0, p.y - g.hi[1] - .8), z = Math.max(g.lo[2] - p.z, 0, p.z - g.hi[2]); g.d = Math.hypot(x, y, z) + (y > 0 && !g.auto ? 4 : 0);      // un altro piano: basta il modello leggero
      if (g.mesh) g.mesh[0].visible = g.mesh[1].visible = false;
      if (g.d < (g.auto ? 170 : r1 + 7) * (g.auto ? 1 : k)) viste.push(g);
    }
    viste.sort((a, b) => a.d - b.d);
    for (const g of viste) {
      const si = !v || v[n0 + g.n >> 3] >> (n0 + g.n & 7) & 1; if (!g.auto) q++;
      if (!g.mesh) { if (si ? !att || !aV : !att && (g.auto || q <= nmax * 2)) { att = g; aV = si; } continue; }      // prima chi si vede; chi sta dietro il muro accanto si prepara lo stesso, cosi' e' pronto quando si svolta
      g.uso = ++this.t; if (!si || !g.auto && (++n > nmax || g.d > r1 * k)) continue;
      const m = g.mesh[g.d < (g.auto ? rc * k : r0) ? 0 : 1]; m.visible = true; m.renderOrder = Math.max(g.d - 1, 0) * .001;
    }
    if (this.filo === undefined) this.avvia();
    if (this.arrivo) {      // una maglia per fotogramma: sale sulla scheda gia' pronta
      const { n: j, r } = this.arrivo, g = this.gr[j]; this.arrivo = null; this.coda = null; if (!g.mesh) this.monta(g, r);
      const v = this.gr.filter((g) => g.mesh && !g.auto && g.d > r1 * k + 10); if (v.length > 26) this.via(v.sort((a, b) => a.uso - b.uso)[0]);
    } else if (att && !this.coda) { if (this.filo) { this.coda = att; this.codaT = performance.now(); this.filo.postMessage({ n: att.n, g: this.dati(att) }); } else this.monta(att, unisci(this, this.dati(att))); }
    else if (this.coda && performance.now() - this.codaT > 4000) { this.filo = null; this.coda = null; }      // il filo non risponde piu'
  }
  // tutto e subito, per le prove e per l'inizio
  pronto(p, r) { for (const g of this.gr) if (!g.mesh && g.c.distanceTo(p) - g.r < r) this.monta(g, unisci(this, this.dati(g))); }
}
