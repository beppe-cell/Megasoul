// Correzione del colore. Ogni aspetto e' una tabella: per ogni colore che esce dal disegno, quello che va sullo schermo (32 x 32 x 32 voci,
// lette e sfumate dalla scheda grafica con una lettura sola). Si calcolano qui all'avvio, non c'e' niente da scaricare.
import * as THREE from 'three';

const N = 32, cl = (x) => Math.min(1, Math.max(0, x)), ss = (a, b, x) => { const t = cl((x - a) / (b - a)); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t;
// contrasto attorno al grigio medio; alza: quanto si sollevano i neri; ombre, luci: tinta sommata; vivo: piu' colore dove ce n'e' poco; sat: ovunque; verdi: quanto si spostano verso l'oliva
export const ASPETTI = {
  partita: { contrasto: .20, alza: .016, ombre: [-.016, .003, .022], luci: [.026, .010, -.026], vivo: .14, sat: 1.0, verdi: .12 },
  spento: { contrasto: .26, alza: .010, ombre: [-.012, .004, .016], luci: [.006, .008, -.004], vivo: 0, sat: .34, verdi: .15 },      // fuori dalla zona, feriti a terra o con poca vita
};
function tinge(r, g, b, A) {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), s = mx > 0 ? (mx - mn) / mx : 0;
  const ve = cl((g - Math.max(r, b)) / Math.max(mx, .001) * 3) * A.verdi; r = mix(r, g * .93, ve * .34); b = mix(b, b * .86, ve); g *= 1 - .05 * ve;
  let l = r * .30 + g * .59 + b * .11; const k = A.sat * (1 + A.vivo * (1 - s) * ss(.02, .14, s)); let c = [r, g, b].map((v) => l + (v - l) * k);      // i grigi restano grigi, i colori gia' pieni non si bruciano
  const cielo = 1 - .85 * cl((b - r) * 7); l = cl(l); const om = (1 - l) * (1 - l) * ss(0, .10, l + .04), lu = l * l * (1 - ss(.86, 1, l) * .85) * cielo;
  return c.map((v, i) => { v = cl(v); v = mix(v, v * v * (3 - 2 * v), A.contrasto); return cl(v * (1 - A.alza) + A.alza * (1 - v) + A.ombre[i] * om + A.luci[i] * lu); });
}
export function tabella(A) {
  const d = new Uint8Array(N * N * N * 4); let o = 0; for (let b = 0; b < N; b++) for (let g = 0; g < N; g++) for (let r = 0; r < N; r++) { const c = tinge(r / (N - 1), g / (N - 1), b / (N - 1), A); for (let i = 0; i < 3; i++) d[o++] = Math.round(c[i] * 255); d[o++] = 255; }
  const t = new THREE.Data3DTexture(d, N, N, N); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
// uCol: x = quanto pesa la correzione, y = quanto si va verso l'aspetto spento
export const COLORI = /* glsl */`
uniform highp sampler3D uLa, uLb; uniform vec2 uCol;
vec3 colori(vec3 c) {
  if (uCol.x <= 0.0) return c; vec3 q = clamp(c, 0.0, 1.0) * ${((N - 1) / N).toFixed(6)} + ${(.5 / N).toFixed(6)}, a = texture(uLa, q).rgb; if (uCol.y > .004) a = mix(a, texture(uLb, q).rgb, uCol.y);
  return mix(c, a, uCol.x) + (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 255.0;
}`;
