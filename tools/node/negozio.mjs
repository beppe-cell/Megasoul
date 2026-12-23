// Strumenti del negozio, col motore del gioco.
// uso: node tools/node/negozio.mjs misure <soldato.json>          pezzi del soldato a riposo, letti poi da tools/blender/accessori.py
//      node tools/node/negozio.mjs icone [rubriche] [nomi,...]    icone 192x150 a fondo trasparente in assets/ui/skin/ico
//      node tools/node/negozio.mjs ritratti [nomi,...]            figure alte 360x720 dei personaggi in assets/ui/skin/ritratti
//      node tools/node/negozio.mjs quote <quote.json>             quote del terreno, lette poi da tools/textures/curve.py
// rubriche: s divise, t testa, v viso, b schiena, w vernici, k ciondoli, p paracadute, u personaggi
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..'), [cosa, a1, a2] = process.argv.slice(2);
const TYPE = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html', '.webp': 'image/webp', '.css': 'text/css' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, path.normalize(u === '/' ? '/index.html' : u)); r.setHeader('content-type', TYPE[path.extname(f)] || 'application/octet-stream'); fs.readFile(f, (e, b) => { if (e) { r.statusCode = 404; r.end(); } else r.end(b); }); }).listen(0);
const nav = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await nav.newPage({ viewport: { width: 512, height: 400 } });
p.on('pageerror', (e) => console.log('ERR', e.message)); await p.goto(`http://localhost:${srv.address().port}/index.html?px=1&q=0`); await p.waitForFunction(() => window.__uz && document.body.classList.contains('ready'), null, { timeout: 60000 });

if (cosa === 'misure') {
  const o = await p.evaluate(async () => { const { M } = await import('./js/models.js'), r = { pos: {}, p: {} }; for (const n in M.soldier.pos) r.pos[n] = M.soldier.pos[n].toArray(); for (const n of Object.keys(M.soldier.by).filter((n) => /_0$/.test(n))) { const g = M.soldier.by[n], a = g.attributes.position, P = []; for (let i = 0; i < a.count; i++) P.push(+a.getX(i).toFixed(4), +a.getY(i).toFixed(4), +a.getZ(i).toFixed(4)); r.p[n.slice(0, -2)] = { P, I: [...g.index.array] }; } const w = M.tp.falco; r.tp = Object.fromEntries(Object.entries(M.tp).map(([k, d]) => { d.geo.computeBoundingBox(); const b = d.geo.boundingBox; return [k, [b.min.toArray(), b.max.toArray(), d.pos.toArray(), d.scale.toArray()]]; })); return JSON.stringify(r); });
  fs.writeFileSync(a1, o);
} else if (cosa === 'quote') {
  fs.writeFileSync(a1, await p.evaluate(() => { const w = __uz.world, H = w.half, N = 513, a = []; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) a.push(+w.height(-H + 2 * H * i / (N - 1), -H + 2 * H * j / (N - 1)).toFixed(3)); return JSON.stringify({ H, N, a }); }));
} else {
 await p.evaluate(async () => { const T = window.__uz.THREE, K = await import('./js/skin.js'), MM = await import('./js/models.js'), { Soldier } = await import('./js/soldier.js'), FX = await import('./js/fx.js'), { litMaterial, U } = await import('./js/gfx.js'), { TINTE } = await import('./js/palco.js'), R = window.__uz.R; await K.accessoriPronti(); window.requestAnimationFrame = () => 0; R.setPixelRatio(1); U.uZone.value.w = 0; U.uShadowOn.value = 0; const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
   const luce = (m) => { const u = m.uniforms; if (!u || !u.uUp) return; u.uUp.value.set(.62, .68, .78); u.uDn.value.set(.40, .38, .35); u.uSun.value = 1; }; const attendi = (ms) => new Promise((r) => setTimeout(r, ms));
   const foto = async (g, dir, o = {}) => { const W = o.W || 512, H = o.H || 400, [ow, oh] = o.esce || [192, 150]; R.setSize(W, H, false); const s = new T.Scene(); s.add(g); g.updateMatrixWorld(true); g.traverse((m) => { if (m.material) (o.luce || luce)(m.material); }); await attendi(o.ms || 30); for (let i = 0; i < 40; i++) { let ok = true; g.traverse((m) => { const u = m.material && m.material.uniforms; if (u && u.uDis && u.uDis.value && !u.uDk.value.x && m.userData.dis) ok = false; }); if (ok) break; await attendi(50); }
     const b = o.box || new T.Box3().setFromObject(g), c = b.getCenter(new T.Vector3()), z = b.getSize(new T.Vector3()), cam = new T.PerspectiveCamera(20, W / H, .01, 60), r = o.r || Math.max(z.y / 2, Math.hypot(z.x, z.z) / 2 * H / W * .95) * 1.08; cam.position.copy(c).addScaledVector(new T.Vector3(...dir).normalize(), r / Math.tan(10 * Math.PI / 180) + Math.max(z.x, z.z) * .3); cam.lookAt(c); cam.updateMatrixWorld();
     const x = [0, 0xffffff].map((k) => { R.setRenderTarget(null); R.setClearColor(k, 1); R.clear(); R.render(s, cam); const q = cv(W, H), y = q.getContext('2d', { willReadFrequently: true }); y.drawImage(R.domElement, 0, 0); return y.getImageData(0, 0, W, H); }), d = new ImageData(W, H);
     for (let i = 0; i < W * H * 4; i += 4) { let a = 0; for (let j = 0; j < 3; j++) a = Math.max(a, 255 - (x[1].data[i + j] - x[0].data[i + j])); d.data[i + 3] = a; for (let j = 0; j < 3; j++) d.data[i + j] = a ? Math.min(255, x[0].data[i + j] * 255 / a) : 0; } const q = cv(W, H); q.getContext('2d').putImageData(d, 0, 0); const e = cv(ow, oh), y = e.getContext('2d'); y.imageSmoothingQuality = 'high'; y.drawImage(q, 0, 0, ow, oh); return e.toDataURL('image/webp', .84); };
   const S = MM.M.soldier, pezzi = (l, e) => { const m = litMaterial({ ...S.maps, tint: true }); K.divisa(m, e || 'oliva'); const g = new T.Group(); for (const n of l) g.add(new T.Mesh(S.by[n + '_0'], m)); return g; }, vero = (k) => { const G = new T.Group(); G.add(new T.Mesh(K.forma(k).l[0], litMaterial({ vertexColors: true, finitura: true }))); return G; }, sold = (e) => { const s = new Soldier({ e }); s.setWeapon(null); for (let i = 0; i < 40; i++) s.update({ v: [0, 0], pitch: 0, ground: 1, ads: false }, .05); return s; }, box = (a, b) => new T.Box3(new T.Vector3(...a), new T.Vector3(...b)); const B = { s: 'oliva', f: 'rasato', c: 0, t: 'corti', v: 'niente', b: 'niente', k: 'niente', p: 'fiamma', w: {} };
   window.fai = async (q, k) => {
     if (q === 'ritratto') { const s = sold({ ...B, s: 'oliva', t: 'elmetto', f: 'scaldacollo', u: k }); for (let i = 0; i < 100 && k !== 'soldato' && !s.per; i++) await attendi(80); await attendi(200); const p = K.PERSONAGGI[k].p, c = parseInt((p >= 1800 ? TINTE.r4 : TINTE.r0)[1].slice(1), 16); U.uFl.value.set(.95, 1.75, .85, 4.2); U.uFlC.value.set((c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255); const d = await foto(s.root, [-.42, .05, -1], { W: 720, H: 1440, esce: [360, 720], box: box([-.35, .62, -.2], [.35, 1.98, .2]), r: .70, luce: (m) => { const u = m.uniforms; if (u && u.uUp) { u.uUp.value.set(.36, .44, .52); u.uDn.value.set(.22, .22, .23); u.uSun.value = 1; } } }); U.uFl.value.w = 0; return d; }
     if (q === 's') { const s = sold({ ...B, s: k, t: 'berretto' }); await attendi(350); return foto(s.root, [-.45, .12, -1], { box: box([-.42, 1.06, -.2], [.42, 1.80, .2]), r: .37 }); }
     if (q === 'u') { const s = sold({ ...B, s: 'oliva', t: 'elmetto', u: k }); for (let i = 0; i < 100 && k !== 'soldato' && !s.per; i++) await attendi(80); await attendi(200); return foto(s.root, [-.45, .12, -1], { box: box([-.42, 1.06, -.2], [.42, 1.84, .2]), r: .40 }); }
     if (q === 't') { const d = K.TESTE[k]; return d.a ? foto(vero(d.a), [-.55, .22, -1]) : foto(pezzi(d.pz), [-.55, .22, -1]); }
     if (q === 'v') { if (k === 'niente') { const g = pezzi(['viso']); g.add(vero('corti').children[0]); g.children[1].position.fromArray(S.pos.head.toArray()); return foto(g, [-.4, .02, -1]); } const d = K.VISI[k]; return d.a ? foto(vero(d.a), [-.42, .05, -1]) : foto(pezzi(d.pz), [-.42, .1, -1]); }
     if (q === 'b') { if (k === 'niente') return foto(pezzi(['corpo']), [.4, .1, 1], { box: box([-.32, 1.02, -.2], [.32, 1.6, .2]), r: .32 }); const d = K.SCHIENE[k]; return d.a ? foto(vero(d.a), [.5, .15, 1]) : foto(pezzi(d.pz), [.5, .15, 1]); }
     if (q === 'w') { await MM.loadWeapon('falco'); const g = MM.weaponMesh('falco', false); K.vernice(g.userData.mats.body, k); await attendi(300); return foto(g, [-1, .18, .28], { r: .175 }); }
     if (q === 'k') return k === 'niente' ? null : foto(vero(k), [.35, .1, -1]);
     if (q === 'p') { const g = FX.makeChute(K.VELE[k]); await attendi(300); return foto(g, [-.35, -.10, -1], { box: box([-2.6, 4.4, -2.6], [2.6, 6.6, 2.6]), r: 2.3 }); }
     return null; };
   window.K = K; });
 const L = await p.evaluate(() => ({ s: Object.keys(K.DIVISE), t: Object.keys(K.TESTE), v: Object.keys(K.VISI), b: Object.keys(K.SCHIENE), w: Object.keys(K.VERNICI), k: Object.keys(K.CIONDOLI), p: Object.keys(K.VELE), u: Object.keys(K.PERSONAGGI) }));
 if (cosa === 'ritratti') { const out = `${ROOT}/assets/ui/skin/ritratti`; fs.mkdirSync(out, { recursive: true }); for (const k of a1 ? a1.split(',') : L.u) { const b = Buffer.from((await p.evaluate((k) => window.fai('ritratto', k), k)).split(',')[1], 'base64'); fs.writeFileSync(`${out}/${k}.webp`, b); console.log(k, b.length); } }
 let n = 0, by = 0; const qs = cosa === 'ritratti' ? '' : a1 || 'ustvbwkp', solo = a2 ? a2.split(',') : null, out = `${ROOT}/assets/ui/skin/ico`; fs.mkdirSync(out, { recursive: true });
 for (const q of qs) for (const k of L[q]) { if (solo && !solo.includes(k)) continue; const d = await p.evaluate(([q, k]) => window.fai(q, k), [q, k]); if (!d) continue; const b = Buffer.from(d.split(',')[1], 'base64'); fs.writeFileSync(`${out}/${q}-${k}.webp`, b); n++; by += b.length; }
 if (n) console.log(n, 'icone', by, 'byte');
}
await nav.close(); srv.close();
