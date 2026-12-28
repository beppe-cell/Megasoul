// Che cosa si vede da ogni punto dove si puo' stare: muri, dettagli, terreno, mobili e piante nascosti dai muri non si disegnano (js/visto.js).
// Va rifatto ogni volta che cambia assets/world/world.bin. Serve playwright; si puo' dividere in parti, anche in parallelo:
//   node tools/node/visibili.mjs prova <parte.bin> <da> <a> [occhi per nodo] [seme]     nodi da..a: guarda e scrive cio' che trova
//   node tools/node/visibili.mjs unisci <parte.bin> ...                                  mette insieme le parti in assets/world/visto.bin
import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path'; import { createRequire } from 'node:module';
const RAD = path.resolve(import.meta.dirname, '../..'), [, , fare, ...arg] = process.argv, chiama = createRequire(import.meta.url), CASELLA = 4, SOPRA = 3.05, SOTTO = .7;

// nella pagina: ogni pezzo di mondo ha un numero; si disegna il numero al posto del colore e si legge chi e' rimasto davanti
function guarda({ da, a, occhi, seme }) {
  const W = __uz.world, N = W.nn, cv = new OffscreenCanvas(320, 440), gl = cv.getContext('webgl2', { antialias: false, depth: true }), LA = 320, AL = 440, TV = Math.tan(56 * Math.PI / 180);
  let s = seme * 7919 + 17; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const sh = (t, x) => { const o = gl.createShader(t); gl.shaderSource(o, x); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); return o; }, P = gl.createProgram();
  gl.attachShader(P, sh(gl.VERTEX_SHADER, '#version 300 es\nlayout(location=0) in vec4 p; layout(location=1) in vec4 q; layout(location=2) in float g; uniform mat4 uV; uniform vec4 uM; void main() { float c = cos(g), s = sin(g); vec3 v = p.xyz * uM.w + uM.xyz; v = vec3(v.x * c + v.z * s, v.y, -v.x * s + v.z * c); gl_Position = uV * vec4(v * q.w + q.xyz, 1.0); }'));
  gl.attachShader(P, sh(gl.FRAGMENT_SHADER, '#version 300 es\nprecision highp float; uniform vec4 uC; out vec4 o; void main() { o = uC; }')); gl.linkProgram(P); gl.useProgram(P); const uV = gl.getUniformLocation(P, 'uV'), uM = gl.getUniformLocation(P, 'uM'), uC = gl.getUniformLocation(P, 'uC');
  const buf = (t, d) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, gl.STATIC_DRAW); return b; }, pezzi = [], TI = { Uint8Array: gl.UNSIGNED_BYTE, Uint16Array: gl.UNSIGNED_SHORT, Uint32Array: gl.UNSIGNED_INT, Int16Array: gl.SHORT, Float32Array: gl.FLOAT };
  // o: { pos, n, norm, passo, ix, m: [x, y, z, scala], copre, due, inst }
  const metti = (id, o) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); buf(gl.ARRAY_BUFFER, o.pos); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, o.n, TI[o.pos.constructor.name], !!o.norm, o.passo || 0, 0);
    if (o.inst) { buf(gl.ARRAY_BUFFER, o.inst[0]); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(1, 1); buf(gl.ARRAY_BUFFER, o.inst[1]); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 8, 0); gl.vertexAttribDivisor(2, 1); }
    buf(gl.ELEMENT_ARRAY_BUFFER, o.ix); gl.bindVertexArray(null); pezzi.push({ id, v, t: TI[o.ix.constructor.name], c: o.ix.length, m: o.m || [0, 0, 0, 1], copre: !!o.copre, due: !!o.due, k: o.inst ? o.inst[0].length / 4 : 0, s: o.s, r: o.r, lo: o.lo, hi: o.hi, col: [(id + 1 & 255) / 255, (id + 1 >> 8) / 255, 0, 1] }); };
  // dettagli e mobili si provano con scatole che li contengono: tante di meno, e al piu' risultano visti quando non lo sono
  const CUBO = [new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1]), [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]];
  const scatole = (l) => { const p = new Float32Array(l.length * 24), x = new Uint32Array(l.length * 36); l.forEach((b, i) => { for (let k = 0; k < 8; k++) for (let j = 0; j < 3; j++) p[i * 24 + k * 3 + j] = CUBO[0][k * 3 + j] ? b[j + 3] - .01 : b[j] + .01; for (let k = 0; k < 36; k++) x[i * 36 + k] = CUBO[1][k] + i * 8; }); return { pos: p, n: 3, ix: x, due: 1 }; };
  const vicine = (m) => { const g = m.geometry, p = g.attributes.position.array, x = g.index.array, k = m.scale.x / 65535, o = m.position, H = new Map(); for (let i = 0; i < x.length; i += 3) { const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let j = 0; j < 3; j++) for (let e = 0; e < 3; e++) { const v = p[x[i + j] * 4 + e] * k + o.getComponent(e); b[e] = Math.min(b[e], v); b[e + 3] = Math.max(b[e + 3], v); } const q = [0, 1, 2].map((e) => Math.floor((b[e] + b[e + 3]) / 3)).join(), c = H.get(q); if (!c) H.set(q, b); else for (let e = 0; e < 3; e++) { c[e] = Math.min(c[e], b[e]); c[e + 3] = Math.max(c[e + 3], b[e + 3]); } } return [...H.values()]; };
  let id = 0; const nomi = [];
  W.chunks.forEach((m) => { const g = m.geometry, k = m.scale.x, u = m.userData; if (u.d) metti(id++, { ...scatole(vicine(m)), s: u.c, r: u.r }); else metti(id++, { pos: g.attributes.position.array, n: 4, norm: 1, ix: g.index.array, m: [m.position.x, m.position.y, m.position.z, k], copre: !u.d, s: u.c, r: u.r }); }); nomi.push(id);
  W.tiles.forEach((m) => { const g = m.geometry; g.computeBoundingSphere(); metti(id++, { pos: g.attributes.position.array, n: 3, ix: g.index.array, copre: 1, s: g.boundingSphere.center, r: g.boundingSphere.radius }); }); nomi.push(id);
  W.cose.gr.forEach((g) => { const l = []; for (let i = g.a; i < g.b; i++) { const c = W.cose.co[i], m = W.cose.mod[c.k], b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let e = 0; e < 8; e++) { const v = [e & 1 ? m.hi[0] : m.lo[0], e & 2 ? m.hi[1] : m.lo[1], e & 4 ? m.hi[2] : m.lo[2]]; for (let j = 0; j < 3; j++) { const w = c.p[j] + c.m[j * 3] * v[0] + c.m[j * 3 + 1] * v[1] + c.m[j * 3 + 2] * v[2]; b[j] = Math.min(b[j], w); b[j + 3] = Math.max(b[j + 3], w); } } l.push(b); } metti(id++, { ...scatole(l), s: g.c, r: g.r }); }); nomi.push(id);
  W.piante.forEach((l) => { const m = l[1], g = m.geometry; metti(id++, { pos: g.attributes.position.data.array, n: 3, passo: 48, ix: g.index.array, m: [0, 0, 0, 1.08], due: 1, inst: [g.attributes.aP.array, g.attributes.aQ.array], s: m.userData.c, r: m.userData.r }); }); nomi.push(id);
  const B = Math.ceil(id / 8), out = new Uint8Array((a - da) * B * 2), px = new Uint8Array(LA * AL * 4), p32 = new Uint32Array(px.buffer), noto = new Uint8Array(id + 1), M = new Float32Array(16), cont = new Uint32Array(id + 2); gl.viewport(0, 0, LA, AL); gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 1); gl.vertexAttrib4f(1, 0, 0, 0, 1); gl.vertexAttrib1f(2, 0);
  const NE = .08, FA = 1900, z0 = (FA + NE) / (NE - FA), z1 = 2 * FA * NE / (NE - FA), SQ = Math.SQRT1_2, NV = 1 / Math.hypot(1, TV);
  const occhio = (x, y, z) => { const g0 = rnd() * Math.PI / 2; for (let f = 0; f < 4; f++) {      // quattro facce, girate a caso
    const g = g0 + f * Math.PI / 2, S = Math.sin(g), C = Math.cos(g); // destra (C,0,S), avanti (S,0,-C)
    M.set([C, 0, -S * z0, S, 0, 1 / TV, 0, 0, S, 0, C * z0, -C, -(C * x + S * z), -y / TV, (S * x - C * z) * z0 + z1, -(S * x - C * z)]); gl.uniformMatrix4fv(uV, false, M);
    const V = []; for (const o of pezzi) { if (!o.copre && noto[o.id]) continue; const dx = o.s.x - x, dy = o.s.y - y, dz = o.s.z - z, av = S * dx - C * dz, de = C * dx + S * dz; if (av < -o.r || (Math.abs(de) - av) * SQ > o.r || (Math.abs(dy) - av * TV) * NV > o.r) continue; V.push([o.copre ? av - o.r * .3 : 1e6, o]); } V.sort((a, b) => a[0] - b[0]);
    gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.CULL_FACE); let c = true, d = false;
    for (const [, o] of V) { if (c !== o.copre) { c = o.copre; gl.depthMask(c); } if (d !== o.due) { d = o.due; d ? gl.disable(gl.CULL_FACE) : gl.enable(gl.CULL_FACE); } gl.uniform4f(uM, ...o.m); gl.uniform4f(uC, ...o.col); gl.bindVertexArray(o.v); if (o.k) gl.drawElementsInstanced(gl.TRIANGLES, o.c, o.t, 0, o.k); else gl.drawElements(gl.TRIANGLES, o.c, o.t, 0); }
    gl.bindVertexArray(null); gl.readPixels(0, 0, LA, AL, gl.RGBA, gl.UNSIGNED_BYTE, px); let u = 0; for (let i = 0; i < p32.length; i++) { const v = p32[i]; if (v !== u) { u = v; noto[(v & 65535) - 1 & 65535] = 1; } } } };
  let nuovi = 0; const t0 = performance.now();
  for (let i = da; i < a; i++) {
    noto.fill(0); const x = N[i * 4], y = N[i * 4 + 1], z = N[i * 4 + 2], fuori = Math.abs(W.height(x, z) - y) < .35;
    for (const o of pezzi) if (Math.hypot(o.s.x - x, o.s.y - y, o.s.z - z) < o.r * .25) noto[o.id] = 1;
    // due elenchi: chi sta coi piedi per terra (occhio fino a 1,85 m), e chi salta o sta su una cassa (fino a 3,05), che comprende il primo
    for (let alto = 0; alto < 2; alto++) {
      for (let e = 0; e < occhi >> alto; e++) {
        let X = x, Z = z, Y = y, h = alto ? 2.95 : e ? 1.1 : 1.7;
        if (e > 1 - alto) { const g = rnd() * 6.2832, dx = Math.sin(g), dz = Math.cos(g), R = (e & 1 ? 1.2 : 2.6) * (.55 + .45 * rnd()), r = Math.min(R, W.ray(x, y + 1.15, z, dx, 0, dz, R + .2, null) - .17); if (r < .15) continue; X += dx * r; Z += dz * r; if (fuori) { const H = W.height(X, Z); if (Math.abs(H - y) < 1.6) Y = H; } h = alto ? 1.9 + rnd() * 1.15 : 1 + rnd() * .85; }
        const su = W.ray(X, Y + .9, Z, 0, 1, 0, 3, null) + .9; h = Math.min(h, su - .12); if (h < .9) continue; occhio(X, Y + h, Z);
      }
      for (let o = 0; o < id; o++) if (noto[o]) { out[((i - da) * 2 + alto) * B + (o >> 3)] |= 1 << (o & 7); nuovi += !alto; }
    }
  }
  let b = ''; for (let i = 0; i < out.length; i += 30000) b += String.fromCharCode(...out.subarray(i, i + 30000)); return { b: btoa(b), B, id, nomi, nodi: N.length / 4, medi: nuovi / (a - da), ms: (performance.now() - t0) / (a - da), err: gl.getError() };
}

async function pagina(qs) {
  const { chromium } = chiama('playwright'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.wasm': 'application/wasm', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' };
  const s = http.createServer((q, r) => { let f = path.join(RAD, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(e ? undefined : d); }); }); await new Promise((k) => s.listen(0, '127.0.0.1', k));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 320, height: 160 } }); p.setDefaultTimeout(0);
  await p.goto(`http://127.0.0.1:${s.address().port}/index.html?${qs}`); await p.waitForFunction(() => window.__uz, null, { polling: 100, timeout: 120000 }); await p.evaluate(() => { window.requestAnimationFrame = () => 0; }); return { p, fine: async () => { await b.close(); s.close(); } };
}

if (fare === 'prova') {
  const [f, da, a, occhi = '12', seme = '1'] = arg, g = await pagina('q=0&px=.5'), PASSO = 40, L = []; let i = +da, r;
  const fino = await g.p.evaluate(() => __uz.world.nn.length / 4).then((n) => Math.min(n, +a)); for (; i < fino; i += PASSO) { r = await g.p.evaluate(guarda, { da: i, a: Math.min(fino, i + PASSO), occhi: +occhi, seme: +seme + i }); L.push(Buffer.from(r.b, 'base64')); if ((i - da) % 400 === 0) console.log(i, r.medi.toFixed(1), 'visti di', r.id, r.ms.toFixed(0), 'ms a nodo', r.err || ''); }
  const h = Buffer.from(JSON.stringify({ da: +da, a: fino, B: r.B, id: r.id, nomi: r.nomi, nodi: r.nodi })), n = Buffer.alloc(4); n.writeUInt32LE(h.length); fs.writeFileSync(f, Buffer.concat([n, h, ...L])); await g.fine(); console.log('fatto', da, fino);
}

// Le parti si sommano (piu' occhi per lo stesso nodo aggiungono e basta), poi i nodi si raccolgono in caselle di quattro metri, un piano alla volta.
if (fare === 'unisci') {
  const { MeshoptEncoder } = chiama('meshoptimizer'); await MeshoptEncoder.ready; let H, V;
  for (const f of arg) { const d = fs.readFileSync(f), n = d.readUInt32LE(0), h = JSON.parse(d.subarray(4, 4 + n)), r = d.subarray(4 + n); H ||= h; V ||= new Uint8Array(h.nodi * h.B * 2); if (h.id !== H.id || h.nodi !== H.nodi) throw Error(f + ': viene da una mappa diversa'); for (let i = 0; i < r.length; i++) V[h.da * h.B * 2 + i] |= r[i]; }
  const bin = fs.readFileSync(path.join(RAD, 'assets/world/world.bin')), hl = bin.readUInt32LE(4), man = JSON.parse(bin.subarray(8, 8 + hl)), [o] = man.dir.nn, N = new Float32Array(bin.buffer.slice(bin.byteOffset + 8 + hl + o, bin.byteOffset + 8 + hl + o + H.nodi * 16)), C = new Map(), B = H.B; let vuoti = 0;
  for (let i = 0; i < H.nodi; i++) { if (!V.subarray(i * B * 2, i * B * 2 + B).some(Boolean)) { vuoti++; continue; } const k = Math.floor((N[i * 4 + 2] + man.half) / CASELLA) * 256 + Math.floor((N[i * 4] + man.half) / CASELLA); if (!C.has(k)) C.set(k, []); C.get(k).push(i); }
  const morton = (k) => { let r = 0; for (let b = 0; b < 8; b++) r += ((k >> b & 1) << (2 * b)) + ((k >> (8 + b) & 1) << (2 * b + 1)); return r; }, E = [];
  for (const [k, l] of [...C].sort((a, b) => morton(a[0]) - morton(b[0]))) { l.sort((a, b) => N[a * 4 + 1] - N[b * 4 + 1]); let p = null; for (const i of l) { const y = N[i * 4 + 1]; if (!p || y - p.y1 > 1.6) E.push(p = { k, y0: y, y1: y, v: new Uint8Array(B * 2) }); p.y1 = y; for (let j = 0; j < B * 2; j++) p.v[j] |= V[i * B * 2 + j]; } }
  // fra un nodo e l'altro si puo' stare ovunque: ogni casella prende anche cio' che vedono i nodi dello stesso piano subito oltre il suo bordo
  const M = 1.7, F = E.map((e) => e.v.slice()); E.forEach((e, q) => { const cx = (e.k & 255) * CASELLA - man.half, cz = (e.k >> 8) * CASELLA - man.half; for (const dx of [-1, 0, 1]) for (const dz of [-1, 0, 1]) { if (!dx && !dz) continue; for (const i of C.get(e.k + dz * 256 + dx) || []) { const x = N[i * 4], y = N[i * 4 + 1], z = N[i * 4 + 2]; if (y < e.y0 - .9 || y > e.y1 + .9 || x < cx - M || x > cx + CASELLA + M || z < cz - M || z > cz + CASELLA + M) continue; for (let j = 0; j < B * 2; j++) F[q][j] |= V[i * B * 2 + j]; } } }); E.forEach((e, i) => { e.v = F[i]; });
  // una riga: casella x e z, quota piu' bassa e piu' alta in centimetri, chi si vede stando a terra, chi si aggiunge saltando
  const S = Math.ceil((8 + B * 2) / 4) * 4, out = new Uint8Array(E.length * S), dv = new DataView(out.buffer); let somma = [0, 0]; const uni = (a) => a.reduce((t, x) => { for (; x; x &= x - 1) t++; return t; }, 0);
  E.forEach((e, i) => { const a = i * S; out[a] = e.k & 255; out[a + 1] = e.k >> 8; dv.setInt16(a + 2, Math.round(e.y0 * 100), true); dv.setInt16(a + 4, Math.round(e.y1 * 100), true); for (let j = 0; j < B; j++) { out[a + 8 + j] = e.v[j]; out[a + 8 + B + j] = e.v[j] ^ e.v[B + j]; } somma[0] += uni(e.v.subarray(0, B)); somma[1] += uni(e.v.subarray(B)); });
  const c = MeshoptEncoder.encodeVertexBuffer(out, E.length, S), h = Buffer.from(JSON.stringify({ n: E.length, S, B, lato: CASELLA, nomi: H.nomi, sopra: SOPRA, sotto: SOTTO, basso: 1.85 })), t = Buffer.alloc(4); t.writeUInt32LE(h.length);
  fs.writeFileSync(path.join(RAD, 'assets/world/visto.bin'), Buffer.concat([t, h, c])); console.log(E.length, 'caselle, nodi senza vista', vuoti, '; in media si vedono', (somma[0] / E.length).toFixed(0), 'e', (somma[1] / E.length).toFixed(0), 'pezzi di', H.id, ';', Math.round((c.length + h.length) / 1024), 'KB');
}
