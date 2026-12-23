// Il telefono si ferma per decine di millisecondi ogni volta che la scheda grafica prepara qualcosa per la prima volta: uno shader, una texture, una maglia.
// Qui tutto cio' che si vedra' in partita si prepara durante il caricamento, e le texture che arrivano dopo salgono una per fotogramma.
import * as THREE from 'three';

let R = null, ult = 0; const coda = [];
// da qui in poi texture e maglie nuove si mettono in fila invece di salire tutte insieme
export const avvia = (r) => { R = r; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); maglia(g); };
export const inGpu = (l) => new Promise((ok) => {
  l = l.filter(Boolean); if (!R || !l.length) { ok(); return; } l.forEach((t, i) => coda.push([t, i === l.length - 1 ? ok : null]));
  const q = () => { if (!coda.length) return; if (performance.now() - ult > 400) passo(true); setTimeout(q, 120); }; setTimeout(q, 500);      // a schermo fermo nessuno svuota la fila: ci pensa un orologio
});
// una volta per fotogramma
export function passo(solo) {
  if (!solo) ult = performance.now(); const c = coda.shift(); if (!c) return; if (c[0].isBufferGeometry) maglia(c[0]); else R.initTexture(c[0]); if (c[1]) c[1]();
}
// three.js manda una maglia alla scheda solo quando la disegna: se ne disegna un triangolo in un quadratino a parte
let mr; const ms = new THREE.Scene(), mc = new THREE.Camera(), mm = new THREE.Mesh(undefined, new THREE.ShaderMaterial({ depthWrite: false, vertexShader: 'void main() { gl_Position = vec4(position * 1e-9 + 9.0, 1.0); }', fragmentShader: 'void main() { gl_FragColor = vec4(0.0); }' })); mm.frustumCulled = false; ms.add(mm);
function maglia(g) { mr ||= new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false }); const { start, count } = g.drawRange; mm.geometry = g; g.setDrawRange(0, 3); R.setRenderTarget(mr); R.render(ms, mc); R.setRenderTarget(null); g.setDrawRange(start, count); }

// --- immagini aperte nel filo di js/immagini.js. I punti si buttano appena sono sulla scheda (sedici mega per la tuta), resta il file compresso:
// se il telefono toglie la scheda al gioco e poi la ridà, si riaprono da li'.
let filo, num = 0; const attese = new Map(), vive = new Map();
function apri(b) {
  if (filo === undefined) try {
    filo = typeof OffscreenCanvas === 'undefined' ? null : new Worker(new URL('./immagini.js' + (window.ASSET_V || ''), import.meta.url), { type: 'module' });
    if (filo) { filo.onmessage = ({ data }) => { const f = attese.get(data.n); attese.delete(data.n); if (f) f(data.d ? data : null); }; filo.onerror = () => { filo = null; for (const f of attese.values()) f(null); attese.clear(); }; }
  } catch (e) { filo = null; }
  return new Promise((ok) => { if (!filo) { ok(null); return; } const n = ++num; attese.set(n, ok); filo.postMessage({ n, b }); setTimeout(() => { if (attese.delete(n)) ok(null); }, 9000); });
}
const metti = (t, q) => { t.image = { data: new Uint8Array(q.d), width: q.w, height: q.h }; t.needsUpdate = true; };
export async function texture(u) {
  const r = await fetch(u); if (!r.ok) throw new Error(`${u.split('?')[0]}: ${r.status}`); const b = await r.blob(), q = await apri(b); if (!q) return new THREE.TextureLoader().loadAsync(u);
  const t = new THREE.DataTexture(null, 1, 1); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.unpackAlignment = 4; metti(t, q); vive.set(t, b);
  t.onUpdate = () => { t.image = { data: null, width: q.w, height: q.h }; }; t.addEventListener('dispose', () => vive.delete(t)); return t;
}
export function ridai() { for (const [t, b] of vive) apri(b).then((q) => { if (q) metti(t, q); }); }
// al posto del lettore di immagini di GLTFLoader
export const lettore = { load(u, ok, _, ko) { texture(u).then(ok, ko); } };

// Prova generale. coppie: [scena, camera]; disegna(): il giro completo di un fotogramma. Ogni oggetto, anche nascosto, si disegna una volta con un solo triangolo:
// basta perche' shader, stati e maglie siano pronti sulla scheda. dove: il bersaglio su cui si disegna in partita (cambia lo shader).
export async function prova(r, coppie, dove, disegna) {
  r.setRenderTarget(dove); const p = coppie.map(([s, c]) => r.compileAsync(s, c)); r.setRenderTarget(null); await Promise.race([Promise.all(p), new Promise((ok) => setTimeout(ok, 15000))]);
  const V = [], G = new Map();
  for (const [s] of coppie) s.traverse((o) => {
    V.push([o, o.visible, o.frustumCulled]); o.visible = true; o.frustumCulled = false; const g = o.geometry; if (!g) return;
    if (!G.has(g)) { G.set(g, [g.drawRange.start, g.drawRange.count, g.instanceCount]); g.setDrawRange(0, o.isPoints ? 1 : o.isLine ? 2 : 3); if (g.isInstancedBufferGeometry && !(g.instanceCount > 0)) g.instanceCount = 1; }
    if (o.isInstancedMesh && !o.count) { o.count = 1; V[V.length - 1].push(1); }
  });
  try { disegna(); const g = r.getContext(); r.setRenderTarget(null); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); } finally {
    for (const [o, v, f, n] of V) { o.visible = v; o.frustumCulled = f; if (n) o.count = 0; } for (const [g, [a, b, n]] of G) { g.setDrawRange(a, b); if (n !== undefined) g.instanceCount = n; }
  }
}
