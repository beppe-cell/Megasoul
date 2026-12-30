// Mappa dei percorsi dei bot, fatta con Recast dalla collisione vera del gioco. Nel gioco la legge js/strada.js, con Detour.
// node navmesh.mjs <cartella del sito> <assets/world/strade.bin>     da rifare ogni volta che cambia world.bin
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
import { init, NavMeshQuery, QueryFilter, exportNavMesh } from '@recast-navigation/core'; import { generateTiledNavMesh } from '@recast-navigation/generators';
const { chromium } = createRequire(import.meta.url)('playwright'), [root, out] = process.argv.slice(2); await init();
const MT = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.wasm': 'application/wasm' };
const s = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!path.resolve(f).startsWith(path.resolve(root)) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise((k) => s.listen(0, k)); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let M;
try {
  const p = await b.newPage({ viewport: { width: 320, height: 200 } }); await p.goto(`http://localhost:${s.address().port}/?q=0&px=.4`); await p.waitForFunction(() => window.__uz && document.body.classList.contains('ready'), null, { timeout: 60000 });
  M = await p.evaluate(() => { const W = __uz.world, c = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); }; return { hn: W.hn, half: W.half, cell: W.cell, p: c(W.cg.attributes.position.array), i: c(new Uint32Array(W.cg.index.array)), H: c(new Float32Array(W.H)), nn: c(W.nn), ns: c(W.ns), nt: c(new Uint32Array(W.nt)) }; });
} finally { await b.close(); s.close(); }
const B = (t) => { const k = Buffer.from(t, 'base64'); return k.buffer.slice(k.byteOffset, k.byteOffset + k.length); }, N = new Float32Array(B(M.nn)), W = new Uint32Array(B(M.ns)), T = new Uint32Array(B(M.nt)), nc = N.length / 4;

// strutture piu' terreno; niente mare e niente orlo della mappa, dove il corpo non arriva
const P = Array.from(new Float32Array(B(M.p))), I = Array.from(new Uint32Array(B(M.i))), H = new Float32Array(B(M.H)), n = M.hn, o = P.length / 3, lim = M.half - 6.5;
for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) P.push(i * M.cell - M.half, H[j * n + i], j * M.cell - M.half);
for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = o + j * n + i, b = a + 1, c = a + n, d = c + 1; for (const t of [[a, d, b], [a, c, d]]) if (!t.every((q) => P[q * 3 + 1] < .25) && !t.some((q) => Math.abs(P[q * 3]) > lim || Math.abs(P[q * 3 + 2]) > lim)) I.push(...t); }
// il corpo e' largo 34 cm per lato, alto 1,78 e sale gradini di 25-30 cm
const cs = .12, ch = .05, fai = (offMeshConnections) => { const R = generateTiledNavMesh(P, I, { cs, ch, tileSize: 200, walkableSlopeAngle: 46, walkableHeight: Math.ceil(1.75 / ch), walkableClimb: Math.round(.3 / ch), walkableRadius: 3, maxEdgeLen: 116, maxSimplificationError: 1.1, minRegionArea: 9, mergeRegionArea: 24, maxVertsPerPoly: 6, detailSampleDist: 12, detailSampleMaxError: 1, offMeshConnections }); if (!R.success) throw new Error(R.error); return R.navMesh; };
const F = new QueryFilter(), nodo = (i) => ({ x: N[i * 4], y: N[i * 4 + 1], z: N[i * 4 + 2] }), he = { x: .5, y: .6, z: .5 };
function raggiunti(nav) { // tutto cio' a cui si arriva dalla piazza
  const Q = new NavMeshQuery(nav, { maxNodes: 65535 }), S = Q.findNearestPoly({ x: 0, y: 7, z: -10 }, { filter: F, halfExtents: { x: 5, y: 9, z: 5 } }), r = Q.findPolysAroundCircle(S.nearestRef, S.nearestPoint, 2000, { filter: F, maxPolys: 65535 }), V = new Set(r.resultRefs.slice(0, r.resultCount)), L = []; let fuori = 0;
  for (let i = 0; i < nc; i++) { const f = Q.findNearestPoly(nodo(i), { filter: F, halfExtents: he }); L.push(f.nearestRef ? (V.has(f.nearestRef) ? 2 : 1) : 0); if (!f.nearestRef) fuori++; } Q.destroy(); return { V, L, fuori };
}
// dove la mappa e' spezzata si passa dai tratti gia' camminati col corpo del gioco (tools/node/cammina.mjs)
const C = [], fatti = new Set(); let nav, r; for (let giro = 0; giro < 8; giro++) {
  nav = fai(C); r = raggiunti(nav); console.log(`giro ${giro}: poligoni raggiunti ${r.V.size}, nodi fuori ${r.fuori}, staccati ${r.L.filter((v) => v === 1).length}, cuciture ${C.length}`);
  const nuovi = [], preso = new Set(); for (let i = 0; i < nc; i++) { if (r.L[i] !== 2) continue; const Q = [[i, 0]], S = new Set([i]); for (const [c, g] of Q) for (let e = W[c]; e < W[c + 1]; e++) { const j = T[e]; if (S.has(j) || g > 3) continue; S.add(j); if (r.L[j] === 0) Q.push([j, g + 1]); else if (r.L[j] === 1 && !preso.has(j) && c === i && !fatti.has(i * 65536 + j)) { preso.add(j); fatti.add(i * 65536 + j); nuovi.push({ startPosition: nodo(i), endPosition: nodo(j), radius: .45, bidirectional: true, area: 0, flags: 1 }); } } }
  if (!nuovi.length) break; C.push(...nuovi.slice(0, 400)); nav.destroy();
}
// tetti, tavoli, letti: il poligono resta ma non si usa
let via = 0, tot = 0; for (let t = 0; t < nav.getMaxTiles(); t++) { const m = nav.getTile(t), h = m.header(); if (!h) continue; const base = nav.getPolyRefBase(m); for (let k = 0; k < h.polyCount(); k++) { tot++; if (!r.V.has((base | k) >>> 0)) { nav.setPolyFlags((base | k) >>> 0, 0); via++; } } }
const d = exportNavMesh(nav), z = zlib.gzipSync(d, { level: 9 }); fs.writeFileSync(out, z); console.log(`poligoni ${tot}, spenti ${via}; ${(d.length / 1024) | 0} KB, compressi ${(z.length / 1024) | 0}`);
