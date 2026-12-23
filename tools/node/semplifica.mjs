// Due livelli di dettaglio per i modelli di modelli.py: il secondo usa un sottoinsieme degli stessi vertici.
// uso: node semplifica.mjs <cartella mod>   legge <nome>.{v,i}.bin e lista.json, scrive <nome>.{p,i0,i1}.bin e modelli.json
import fs from 'node:fs';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
const dir = process.argv[2], W = 9;       // posizione, normale, uv, strato
await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const M = JSON.parse(fs.readFileSync(`${dir}/lista.json`)), rd = (f, T) => { const b = fs.readFileSync(`${dir}/${f}`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
let t0 = 0, t1 = 0, nv = 0;
for (const [n, m] of Object.entries(M)) {
  const v = rd(`${n}.v.bin`, Float32Array), c = v.length / W, P = new Float32Array(c * 3), A = new Float32Array(c * 6), size = Math.max(...m.hi.map((h, k) => h - m.lo[k]));
  for (let i = 0; i < c; i++) { for (let k = 0; k < 3; k++) { P[i * 3 + k] = v[i * W + k]; A[i * 6 + k] = v[i * W + 3 + k]; } A[i * 6 + 3] = v[i * W + 6]; A[i * 6 + 4] = v[i * W + 7]; A[i * 6 + 5] = v[i * W + 8]; }
  // distanza massima della forma ridotta da quella di partenza: punti della prima cercati in una griglia di punti della seconda
  const I0 = rd(`${n}.i.bin`, Uint32Array), cell = size * .02, grid = new Map(), key = (x, y, z) => (Math.floor(x / cell) + 512) * 1048576 + (Math.floor(y / cell) + 512) * 1024 + Math.floor(z / cell) + 512;
  const punti = (I, step, f) => { for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3], L = Math.max(Math.hypot(P[a] - P[b], P[a + 1] - P[b + 1], P[a + 2] - P[b + 2]), Math.hypot(P[a] - P[c], P[a + 1] - P[c + 1], P[a + 2] - P[c + 2]), Math.hypot(P[c] - P[b], P[c + 1] - P[b + 1], P[c + 2] - P[b + 2])), k = Math.max(1, Math.ceil(L / step)); for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) { const u = i / k, v = j / k, w = 1 - u - v; f(P[a] * u + P[b] * v + P[c] * w, P[a + 1] * u + P[b + 1] * v + P[c + 1] * w, P[a + 2] * u + P[b + 2] * v + P[c + 2] * w); } } };
  punti(I0, cell, (x, y, z) => grid.set(key(x, y, z), 1));
  const devia = (I) => { let m = 0; punti(I, cell * 2, (x, y, z) => { for (let r = 1; r < 9; r++) { if (r <= m) return; let ok = 0; for (let i = -r; i <= r && !ok; i++) for (let j = -r; j <= r && !ok; j++) for (let k = -r; k <= r; k++) if (grid.has(key(x + i * cell, y + j * cell, z + k * cell))) { ok = 1; break; } if (ok) { m = r === 1 ? m : r; return; } } m = 9; }); return m * 2; };   // in centesimi della misura
  const go = (I, target, err, wn, wu, lim) => {
    if (I.length / 3 <= target) return I;
    let best = null, bs = 1e9;
    for (const [fl, e, k] of [[['Prune'], 1, 1], [['Prune', 'Permissive'], 1, 1], [['Prune', 'Permissive'], .5, 1], [['Prune', 'Permissive'], .25, 1.25], [['Permissive', 'RegularizeLight'], 1, 1], [['LockBorder', 'Permissive'], 1, 1.4], [['Prune'], .5, 1.5], [['Permissive'], .12, 1.6]]) {
      const r = MeshoptSimplifier.simplifyWithAttributes(I, P, 3, A, 6, [wn, wn, wn, wu, wu, 50], null, Math.floor(target * k) * 3, err * e, fl)[0], d = devia(r), o = r.length / 3 / target, sc = Math.max(0, d - lim) * 1 + Math.max(0, o - 1.15) * 6;
      if (sc < bs) { bs = sc; best = r; best.d = d; }
      if (sc <= 0) break;
    }
    return best;
  };
  let a = go(I0, m.lod[0], .06, .25, 1.5, 4), b = go(a, m.lod[1], .35, .12, .8, 8); const da = a.d || 0, db = b.d || 0;
  // vertici usati, in ordine di lettura
  a = new Uint32Array(a); const [remap, u] = MeshoptEncoder.reorderMesh(a, true, false), o = new Float32Array(u * W);
  for (let k = 0; k < remap.length; k++) if (remap[k] !== 0xffffffff) o.set(v.subarray(k * W, k * W + W), remap[k] * W);
  b = Uint32Array.from(b, (k) => remap[k]); MeshoptEncoder.reorderMesh(b.slice(), true, false);
  fs.writeFileSync(`${dir}/${n}.p.bin`, o); fs.writeFileSync(`${dir}/${n}.i0.bin`, a); fs.writeFileSync(`${dir}/${n}.i1.bin`, b);
  m.n = u; m.t = a.length / 3; m.t1 = b.length / 3; t0 += m.t; t1 += m.t1; nv += u;
  console.log(n.padEnd(12), String(u).padStart(6), String(m.t).padStart(6), String(m.t1).padStart(6), ' chiesti', m.lod.join('/').padEnd(9), 'scarto %', da, db, da > 4 || db > 8 ? ' ***' : '', m.t > m.lod[0] * 1.2 || m.t1 > m.lod[1] * 1.3 ? '  <<<' : '');
}
fs.writeFileSync(`${dir}/modelli.json`, JSON.stringify(M));
console.log('vertici', nv, 'triangoli', t0, t1);
