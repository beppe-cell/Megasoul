// Prova la rete dei percorsi col corpo vero del gioco: ogni tratto viene camminato, e quelli che non si riescono a fare vanno tolti.
// node cammina.mjs <cartella del sito> <tratti.json>     poi export.py li toglie e pack-world.mjs rifa' world.bin
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), [root, out] = process.argv.slice(2);
const MT = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png' };
const s = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!path.resolve(f).startsWith(path.resolve(root)) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise((k) => s.listen(0, k)); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const p = await b.newPage({ viewport: { width: 320, height: 200 } }); await p.goto(`http://localhost:${s.address().port}/?q=0&px=.4`); await p.waitForFunction(() => window.__uz && document.body.classList.contains('ready'), null, { timeout: 60000 });
  const r = await p.evaluate(async () => {
    window.requestAnimationFrame = () => 0; const { Body } = await import('./js/physics.js'), W = __uz.world, N = W.nn, B = new Body(W), no = [], salto = []; B.sub = .017; let n = 0;
    const prova = (i, j, jump) => { B.p.set(N[i * 4], N[i * 4 + 1], N[i * 4 + 2]); B.v.set(0, 0, 0); B.g = true; B.mode = 'ground'; const L = Math.hypot(N[j * 4] - N[i * 4], N[j * 4 + 2] - N[i * 4 + 2]), M = Math.ceil((L / 4.7 * 1.5 + .4) * 30);
      for (let k = 0; k < M; k++) { const dx = N[j * 4] - B.p.x, dz = N[j * 4 + 2] - B.p.z, D = Math.hypot(dx, dz); if (D < .42 && Math.abs(B.p.y - N[j * 4 + 1]) < 1.2) return true; B.step({ x: dx / D, z: dz / D, speed: 4.7, jump: jump && k % 12 === 3 }, 1 / 30); } return false; };
    for (let i = 0; i < W.nc; i++) for (let e = W.ns[i]; e < W.ns[i + 1]; e++) { const j = W.nt[e]; if (j === i) continue; n++; if (!prova(i, j)) (prova(i, j, true) ? salto : no).push([i, j]); }
    // chi si raggiunge solo saltando resta se dietro c'e' un posto vero, non il piano di un letto
    const S = new Set(no.concat(salto).map(([i, j]) => i * 65536 + j)), lab = new Int32Array(W.nc).fill(-1), G = []; for (let s = 0; s < W.nc; s++) { if (lab[s] >= 0) continue; const Q = [s]; lab[s] = G.length; for (let h = 0; h < Q.length; h++) for (let e = W.ns[Q[h]]; e < W.ns[Q[h] + 1]; e++) { const j = W.nt[e]; if (S.has(Q[h] * 65536 + j) || S.has(j * 65536 + Q[h]) || lab[j] >= 0) continue; lab[j] = lab[s]; Q.push(j); } G.push(Q.length); }
    const via = salto.filter(([i, j]) => G[lab[i]] < 14 || G[lab[j]] < 14); return { archi: W.nt.length, togli: no.concat(via), n, no: no.length, salto: salto.length - via.length, isole: G.filter((g) => g > 13).sort((a, b) => b - a) };
  });
  fs.writeFileSync(out, JSON.stringify({ archi: r.archi, togli: r.togli })); console.log(`tratti ${r.n}, impossibili ${r.no}, da saltare ${r.salto}, tolti ${r.togli.length}; zone ${r.isole.join(' ')}`);
} finally { await b.close(); s.close(); }
