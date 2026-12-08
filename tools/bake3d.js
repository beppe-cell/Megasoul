// Render every frame of an animation in 8 directions with prototipo/player3d.html (headless chromium).
// node tools/bake3d.js URL OUTDIR PITCH ANIM   -> OUTDIR/dDDD-fFF.png (448x576, transparent background)
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [url, out, pitch, anim] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage();
  p.on('pageerror', e => console.log('err', e.message));
  p.on('console', m => m.type() == 'error' && console.log('console', m.text().slice(0, 400)));
  await p.goto(url);
  await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
  await p.evaluate(a => { document.getElementById('spin').checked = false; const s = document.getElementById('anim'); s.value = a; s.onchange({ target: s }); }, anim);
  const n = await p.evaluate(() => animFrames());
  for (let d = 0; d < 360; d += 45) for (let f = 0; f < n; f++) {
    const u = await p.evaluate(([d, f, pi]) => { setPitch(pi); renderFrame(d, f); return document.getElementById('c').toDataURL(); }, [d, f, +pitch]);
    fs.writeFileSync(`${out}/d${String(d).padStart(3, '0')}-f${String(f).padStart(2, '0')}.png`, Buffer.from(u.split(',')[1], 'base64'));
  }
  console.log('frames', n);
  await b.close();
})();
