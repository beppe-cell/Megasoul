// Funziona offline: risponde dalla cache e aggiorna in background (stale-while-revalidate).
const CACHE = 'flykiller-v15';
const SHELL = ['./', './index.html', './main.js', './viewmodel.js', './manifest.webmanifest', './vendor/three.module.min.js',
  './vendor/addons/loaders/GLTFLoader.js', './vendor/addons/utils/BufferGeometryUtils.js', './vendor/three-mesh-bvh.module.js',
  './vendor/n8ao.module.js', ...['EffectComposer', 'Pass', 'RenderPass', 'ShaderPass', 'MaskPass', 'UnrealBloomPass'].map((n) => `./vendor/addons/postprocessing/${n}.js`),
  ...['CopyShader', 'LuminosityHighPassShader', 'FXAAShader'].map((n) => `./vendor/addons/shaders/${n}.js`),
  './assets/weapons/m9.glb', './assets/weapons/arms.glb', './assets/maps/duplex.glb', './assets/maps/cozyroom.glb', './assets/enemies/housefly.glb', './assets/env/panorama.jpg', './assets/env/grass.jpg',
  './assets/ui/menu-portrait.jpg', './assets/ui/menu-landscape.jpg',
  ...['shot', 'casing', 'reload', 'dryfire', 'impact', 'splat', 'steps_wood', 'steps_grass', 'breed', 'win', 'lose', 'buzz', 'tick', 'click'].map((n) => `./assets/sfx/${n}.mp3`),
  './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const fonts = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (url.origin !== self.location.origin && !fonts) return;
  e.respondWith(caches.open(CACHE).then(async (c) => {
    const hit = await c.match(req, { ignoreSearch: url.origin === self.location.origin });
    const net = fetch(req).then((res) => {
      if (res && (res.ok || res.type === 'opaque')) c.put(req, res.clone());
      return res;
    }).catch(() => hit);
    return hit || net;
  }));
});
