// La lanterna in cima al faro: lente a gradini fra due corone d'ottone, appesa alla trave. La mappa cotta aveva solo un cilindro, tolto da tools/node/ripulisci.mjs.
import * as THREE from 'three';
import { U, FINISH, SPEC, SHADOW, ARIA_V, ZONE } from './gfx.js';

export function lanterna(x, y, z) {
  // profilo [raggio, quota]: lo spigolo fra un tratto e l'altro resta vivo perche' ogni tratto ha i suoi vertici
  const tr = [], ott = (l) => tr.push([l, 0]), vet = (l) => tr.push([l, 1]);
  ott([[0, 1.32], [.045, 1.32], [.045, 1.17], [.10, 1.15], [.13, 1.10]]); ott([[.13, 1.10], [.30, 1.06], [.43, .985], [.455, .97]]); ott([[.455, .97], [.455, .925], [.405, .92]]);
  // gradini: ogni prisma sporge in basso e rientra in alto, piu' fitti lontano dal centro; in mezzo la lente tonda
  const g = 5, h0 = .19, h1 = .92, hm = (h0 + h1) / 2, m = .13; for (let i = 0; i < g; i++) { const a = h1 - (h1 - hm - m) * i / g, b = h1 - (h1 - hm - m) * (i + 1) / g, r = .335 + .010 * i; vet([[r, a], [r + .062, b + .012], [r + .062, b]]); vet([[r + .062, b], [r + .010, b]]); }
  vet(Array.from({ length: 9 }, (_, i) => { const t = i / 8 * 2 - 1; return [.392 + .055 * Math.sqrt(1 - t * t * .96), hm - m * t]; }));
  for (let i = g - 1; i >= 0; i--) { const a = h0 + (hm - m - h0) * i / g, b = h0 + (hm - m - h0) * (i + 1) / g, r = .335 + .010 * i; vet([[r + .010, b], [r + .062, b]]); vet([[r + .062, b], [r + .062, b - .012], [r, a]]); }
  ott([[.405, .19], [.455, .185], [.455, .14]]); ott([[.455, .14], [.42, .11], [.20, .05], [.12, .02]]); ott([[.12, .02], [.05, .0], [0, -.01]]);
  const S = 40, P = [], N = [], K = [], I = []; for (const [l, v] of tr) { const b = P.length / 3; l.forEach(([r, h], j) => { const p = l[Math.max(j - 1, 0)], q = l[Math.min(j + 1, l.length - 1)], dr = q[0] - p[0], dh = q[1] - p[1], n = Math.hypot(dr, dh) || 1; for (let i = 0; i <= S; i++) { const a = i / S * Math.PI * 2, c = Math.cos(a), s = Math.sin(a); P.push(r * c, h, r * s); N.push(-dh / n * c, dr / n, -dh / n * s); K.push(v); } });
    for (let j = 0; j < l.length - 1; j++) for (let i = 0; i < S; i++) { const a = b + j * (S + 1) + i, c = a + S + 1; I.push(a, a + 1, c, a + 1, c + 1, c); } }
  // quattro montanti d'ottone davanti alla lente
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + Math.PI / 4, c = Math.cos(a), s = Math.sin(a), b = P.length / 3, w = .013; for (const [u, v] of [[-1, 0], [-1, 1], [1, 1], [1, 0]]) for (const h of [.17, .94]) { const r = .43 + v * .022; P.push(r * c - u * w * s, h, r * s + u * w * c); N.push(c * (v ? .7 : 0) - s * u * .7, 0, s * (v ? .7 : 0) + c * u * .7); K.push(0); } for (let i = 0; i < 3; i++) { const p = b + i * 2; I.push(p, p + 1, p + 2, p + 1, p + 3, p + 2); } }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N), 3)); geo.setAttribute('aVet', new THREE.BufferAttribute(new Float32Array(K), 1)); geo.setIndex(I);
  const mat = new THREE.ShaderMaterial({ defines: { ARIAV: 1 }, side: THREE.DoubleSide, uniforms: { ...U },
    vertexShader: `attribute float aVet; varying vec3 vW, vN; varying float vK, vH;${ARIA_V} void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normal; vK = aVet; vH = position.y; ariaV(vW); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform vec3 uSunCol; varying vec3 vW, vN; varying float vK, vH; ${FINISH}${SHADOW}${ZONE}${SPEC}
      void main() { vec3 V = normalize(cameraPosition - vW), n = normalize(vN); if (dot(n, V) < 0.0) n = -n; vec3 R = reflect(-V, n); float nv = max(dot(n, V), 0.0), fr = pow(1.0 - nv, 4.0), sole = NUBE(vW) * .55;
        // l'ottone prende il colore del cielo e della luce; il vetro lo mostra capovolto, come fa ogni prisma, col chiarore della lampada al centro
        vec3 ott = vec3(.62, .37, .12) * (skyAt(R, 2.2) * (.42 + .75 * fr) + vec3(.05, .045, .04)) * (.62 + .38 * n.y) + uSunCol * glint(n, V, .34) * sole * vec3(1.6, 1.15, .55);
        vec3 T = refract(-V, n, .66); vec3 dentro = skyAt(vec3(-T.x, -T.y * .8 + .12, -T.z), 1.6) * vec3(.62, .74, .70) * (.55 + .45 * nv); float cuore = exp(-pow(length(vec2(1.0 - nv, (vH - .555) * 2.2)), 2.0) * 9.0);
        vec3 vet = dentro + vec3(1.25, .86, .42) * cuore + skyAt(R, .8) * (.05 + .8 * fr) + uSunCol * glint(n, V, .16) * sole;
        gl_FragColor = chiudi(fogged(zoneGlow(vK > .5 ? vet : ott, vW), vW)); }` });
  const o = new THREE.Mesh(geo, mat); o.position.set(x, y, z); o.matrixAutoUpdate = false; o.updateMatrix(); o.updateMatrixWorld(); return o;
}
