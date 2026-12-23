// Mobili, oggetti e auto: ogni piano di un edificio (o ogni auto) e' un gruppo unito in una maglia sola, preparata a pezzetti
// quando il giocatore si avvicina. La luce viene dagli otto angoli di ogni copia, in sei direzioni, con l'ombra propria del modello.
import * as THREE from 'three';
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
    // la radice della luce resta radice: la media fra gli angoli si fa sui valori veri
    this.lin = new Float32Array(256).map((_, i) => (i / 255) ** 2);
    for (let i = 0; i < n; i++) { const o = i * 36, m = new Float32Array(9), k = d.getUint8(o + 33); for (let j = 0; j < 9; j++) m[j] = d.getInt16(o + 12 + j * 2, true) / 8191; this.co.push({ p: [0, 4, 8].map((j) => d.getFloat32(o + j, true)), m, t: [ib[o + 30], ib[o + 31], ib[o + 32]], k, at, l: L.subarray(i * 144, i * 144 + 144) }); at += this.mod[k].c; }
    this.gr = C.gr.map(([a, b, auto]) => {
      const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let nv = 0; const ni = [0, 0];
      for (let i = a; i < b; i++) { const c = this.co[i], m = this.mod[c.k]; nv += m.c; ni[0] += m.i[0].length; ni[1] += m.i[1].length; for (let e = 0; e < 8; e++) { const x = e & 1 ? m.hi[0] : m.lo[0], y = e & 2 ? m.hi[1] : m.lo[1], z = e & 4 ? m.hi[2] : m.lo[2]; for (let j = 0; j < 3; j++) { const v = c.p[j] + c.m[j * 3] * x + c.m[j * 3 + 1] * y + c.m[j * 3 + 2] * z; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; } } }
      return { a, b, auto, lo, hi, nv, ni, c: new THREE.Vector3(...lo.map((v, j) => (v + hi[j]) / 2)), r: Math.hypot(...lo.map((v, j) => hi[j] - v)) / 2, s: Math.max(...lo.map((v, j) => hi[j] - v)) / 2 + .001, d: 1e9, mesh: null, uso: 0 };
    });
  }

  // prepara la maglia di un gruppo, un oggetto alla volta: si interrompe quando il tempo del fotogramma e' finito
  * unisci(g) {
    const P = new Int16Array(g.nv * 4), N = new Int8Array(g.nv * 4), T = new Uint16Array(g.nv * 2), L = new Uint8Array(g.nv * 4), C = new Uint8Array(g.nv * 4), big = g.nv > 65535, I = g.ni.map((n) => big ? new Uint32Array(n) : new Uint16Array(n)), io = [0, 0], F = this.lin, q = 32767 / g.s, base = g.lo[1], cu = new Float32Array(144); let v0 = 0;
    for (let i = g.a; i < g.b; i++) {
      const { p, m, t, k, at, l } = this.co[i], M = this.mod[k], b = M.b, d = M.d, s = M.s / 65535, e = [0, 1, 2].map((j) => M.hi[j] - M.lo[j] || 1), sl = [0, 1, 2].map((j) => Math.hypot(m[j], m[3 + j], m[6 + j]) ** 2 || 1);
      for (let j = 0; j < 144; j++) cu[j] = F[l[j]];
      for (let v = 0; v < M.c; v++) {
        const o = v * 16, w = v0 + v, f = w * 4; const lx = d.getUint16(o, true) * s, ly = d.getUint16(o + 2, true) * s, lz = d.getUint16(o + 4, true) * s, x = lx + M.lo[0], y = ly + M.lo[1], z = lz + M.lo[2];
        const X = p[0] + m[0] * x + m[1] * y + m[2] * z, Y = p[1] + m[3] * x + m[4] * y + m[5] * z, Z = p[2] + m[6] * x + m[7] * y + m[8] * z; P[f] = (X - g.c.x) * q; P[f + 1] = (Y - g.c.y) * q; P[f + 2] = (Z - g.c.z) * q; P[f + 3] = Math.min(1, (Y - base) / 4) * 32767;
        // normale con la scala diversa per asse
        const a = d.getInt8(o + 8) / sl[0], c = d.getInt8(o + 9) / sl[1], r = d.getInt8(o + 10) / sl[2]; let nx = m[0] * a + m[1] * c + m[2] * r, ny = m[3] * a + m[4] * c + m[5] * r, nz = m[6] * a + m[7] * c + m[8] * r; const n = 1 / (Math.hypot(nx, ny, nz) || 1); nx *= n; ny *= n; nz *= n;
        N[f] = nx * 127; N[f + 1] = ny * 127; N[f + 2] = nz * 127; T[w * 2] = d.getUint16(o + 12, true); T[w * 2 + 1] = d.getUint16(o + 14, true);
        // luce: otto angoli per le tre direzioni che la normale guarda
        const fx = Math.min(1, Math.max(0, (lx / e[0] - .12) / .76)), fy = Math.min(1, Math.max(0, (ly / e[1] - .12) / .76)), fz = Math.min(1, Math.max(0, (lz / e[2] - .12) / .76)), dx = nx > 0 ? 0 : 3, dy = ny > 0 ? 6 : 9, dz = nz > 0 ? 12 : 15, wx = nx * nx, wy = ny * ny, wz = nz * nz; let R = 0, G = 0, K = 0;
        for (let c8 = 0; c8 < 8; c8++) {      // ordine degli angoli: x, poi profondita', poi quota
          const w8 = (c8 & 1 ? fx : 1 - fx) * (c8 & 2 ? fz : 1 - fz) * (c8 & 4 ? fy : 1 - fy); if (w8 < .002) continue; const o8 = c8 * 18, a8 = w8 * wx, b8 = w8 * wy, d8 = w8 * wz;
          R += cu[o8 + dx] * a8 + cu[o8 + dy] * b8 + cu[o8 + dz] * d8; G += cu[o8 + dx + 1] * a8 + cu[o8 + dy + 1] * b8 + cu[o8 + dz + 1] * d8; K += cu[o8 + dx + 2] * a8 + cu[o8 + dy + 2] * b8 + cu[o8 + dz + 2] * d8;
        }
        const oc = .16 + .84 * b[o + 7] / 255; L[f] = Math.sqrt(R * oc) * 255; L[f + 1] = Math.sqrt(G * oc) * 255; L[f + 2] = Math.sqrt(K * oc) * 255; L[f + 3] = this.sole[at + v]; C[f] = t[0]; C[f + 1] = t[1]; C[f + 2] = t[2]; C[f + 3] = b[o + 6]; if ((v & 511) === 511) yield;
      }
      for (let z = 0; z < 2; z++) { const src = M.i[z], dst = I[z]; let o = io[z]; for (let j = 0; j < src.length; j++) dst[o++] = src[j] + v0; io[z] = o; }
      v0 += M.c; yield;
    }
    const A = { position4: [P, 4], normal: [N, 4], uv: [T, 2], aL: [L, 4], aT: [C, 4] }; for (const k in A) A[k] = new THREE.BufferAttribute(A[k][0], A[k][1], true);
    g.mesh = I.map((ix, z) => {
      const G = new THREE.BufferGeometry(); for (const k in A) G.setAttribute(k, A[k]); G.setIndex(new THREE.BufferAttribute(ix, 1)); G.boundingSphere = new THREE.Sphere(new THREE.Vector3(), g.r / g.s);
      const m = new THREE.Mesh(G, this.mat[g.auto === 1 ? 1 : 0]); m.position.copy(g.c); m.scale.setScalar(g.s); m.matrixAutoUpdate = false; m.updateMatrix(); m.updateMatrixWorld(); m.visible = false; this.group.add(m); return m;
    });
  }

  via(g) { for (const m of g.mesh) { this.group.remove(m); m.geometry.dispose(); } g.mesh = null; }

  // visibilita' e preparazione, una volta per fotogramma
  update(cam, k) {
    const [r0, r1, nmax, rc] = this.q.cose, p = cam.position; let att = null, n = 0; const viste = [];
    for (const g of this.gr) {
      const x = Math.max(g.lo[0] - p.x, 0, p.x - g.hi[0]), y = Math.max(g.lo[1] - p.y, 0, p.y - g.hi[1] - .8), z = Math.max(g.lo[2] - p.z, 0, p.z - g.hi[2]); g.d = Math.hypot(x, y, z) + (y > 0 && !g.auto ? 4 : 0);      // un altro piano: basta il modello leggero
      if (g.mesh) g.mesh[0].visible = g.mesh[1].visible = false;
      if (g.d < (g.auto ? 170 : r1 + 7) * (g.auto ? 1 : k)) viste.push(g);
    }
    viste.sort((a, b) => a.d - b.d);
    for (const g of viste) {
      if (!g.auto && ++n > nmax) continue;
      if (!g.mesh) { if (!att) att = g; continue; }
      g.uso = ++this.t; if (!g.auto && g.d > r1 * k) continue;
      const m = g.mesh[g.d < (g.auto ? rc * k : r0) ? 0 : 1]; m.visible = true; m.renderOrder = Math.max(g.d - 1, 0) * .001;
    }
    if (att && (!this.coda || (this.coda.g !== att && att.d < 3 && this.coda.g.d > 6))) this.coda = { g: att, f: this.unisci(att) };
    if (this.coda) {
      const t0 = performance.now(), lim = this.coda.g.d < 2 ? 7 : 2.5; do { if (this.coda.f.next().done) { this.coda = null; break; } } while (performance.now() - t0 < lim);
      if (!this.coda) { const v = this.gr.filter((g) => g.mesh && !g.auto && g.d > r1 * k + 10); if (v.length > 26) this.via(v.sort((a, b) => a.uso - b.uso)[0]); }
    }
  }
  // tutto e subito, per le prove e per l'inizio
  pronto(p, r) { for (const g of this.gr) if (!g.mesh && g.c.distanceTo(p) - g.r < r) for (const _ of this.unisci(g)); }
}
