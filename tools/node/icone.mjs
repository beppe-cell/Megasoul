// Disegna le icone delle armi (512x208, sfondo trasparente) con lo stesso motore del gioco.
// uso: node tools/node/icone.mjs [arma...]     esce in assets/ui/armi/<arma>.webp
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..'), only = process.argv.slice(2);
const TYPE = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html', '.webp': 'image/webp' };
const map = fs.readFileSync(`${ROOT}/index.html`, 'utf8').match(/<script type="importmap">[\s\S]*?<\/script>/)[0];
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { r.setHeader('content-type', 'text/html'); r.end(`<!doctype html><script>window.ASSET_V=''</script>${map}`); return; }
  const f = path.join(ROOT, path.normalize(u)); r.setHeader('content-type', TYPE[path.extname(f)] || 'application/octet-stream'); fs.readFile(f, (e, b) => { if (e) { r.statusCode = 404; r.end(); } else r.end(b); });
}).listen(0);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
p.on('pageerror', (e) => console.log('ERR', e.message)); await p.goto(`http://localhost:${srv.address().port}/`);
const out = await p.evaluate(async (only) => {
  const THREE = await import('three'), { M, loadWeapon, weaponMesh } = await import('/js/models.js'), { WK } = await import('/js/weapons.js'), { makeRenderer } = await import('/js/gfx.js');
  M.grips = await (await fetch('/assets/models/grips.json')).json();
  const W = 512, H = 208, SS = 2, cv = document.createElement('canvas'), R = makeRenderer(cv, { aa: false }), rt = new THREE.WebGLRenderTarget(W * SS, H * SS, { samples: 4 }), s = new THREE.Scene(), c = new THREE.OrthographicCamera(-1, 1, 1, -1, .01, 10), px = new Uint8Array(W * H * 4 * SS * SS);
  const big = document.createElement('canvas'), sm = document.createElement('canvas'), x = big.getContext('2d'), y2 = sm.getContext('2d'), box = new THREE.Box3(), sz = new THREE.Vector3(), ce = new THREE.Vector3(), res = {}, LU = Uint8Array.from({ length: 256 }, (_, i) => 255 * (i / 255) ** .72); /* scuri piu' chiari: le icone stanno su fondo nero */ big.width = W * SS; big.height = H * SS; sm.width = W; sm.height = H; y2.imageSmoothingQuality = 'high';
  for (const k of only.length ? only : WK) {
    await loadWeapon(k); const w = weaponMesh(k, true); for (const m of Object.values(w.userData.mats)) { m.uniforms.uUp.value.set(1.0, 1.02, 1.05); m.uniforms.uDn.value.set(.5, .48, .45); }
    s.add(w); w.updateMatrixWorld(true); box.setFromObject(w); box.getSize(sz); box.getCenter(ce); const h = Math.max(sz.z / 2 / (W / H), sz.y / 2) * 1.06; c.left = -h * W / H; c.right = -c.left; c.top = h; c.bottom = -h; c.updateProjectionMatrix(); c.position.set(ce.x - 3, ce.y, ce.z); c.lookAt(ce);
    R.setRenderTarget(rt); R.setClearColor(0, 0); R.clear(); R.render(s, c); R.readRenderTargetPixels(rt, 0, 0, W * SS, H * SS, px); R.setRenderTarget(null); s.remove(w);
    const d = x.createImageData(W * SS, H * SS), l = W * SS * 4; for (let y = 0; y < H * SS; y++) d.data.set(px.subarray((H * SS - 1 - y) * l, (H * SS - y) * l), y * l); for (let i = 0; i < d.data.length; i++) if (i % 4 < 3) d.data[i] = LU[d.data[i]]; x.putImageData(d, 0, 0); y2.clearRect(0, 0, W, H); y2.drawImage(big, 0, 0, W, H); res[k] = sm.toDataURL('image/webp', .86);
  }
  return res;
}, only);
const dir = `${ROOT}/assets/ui/armi`; fs.mkdirSync(dir, { recursive: true });
for (const [k, v] of Object.entries(out)) { fs.writeFileSync(`${dir}/${k}.webp`, Buffer.from(v.split(',')[1], 'base64')); console.log(k, Math.round(fs.statSync(`${dir}/${k}.webp`).size / 1024), 'KB'); }
await b.close(); srv.close();
