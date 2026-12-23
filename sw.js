// Questo gioco non usa service worker. Il file serve solo a togliere quello di un gioco precedente pubblicato allo stesso indirizzo:
// rispondeva dalla sua memoria ignorando il numero di versione, quindi rimandava per sempre i primi file salvati. Non va cancellato.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) await caches.delete(k);
  await self.clients.claim();
  const L = await self.clients.matchAll({ type: 'window' });
  await self.registration.unregister();
  for (const c of L) if (c.navigate) await c.navigate(c.url).catch(() => {});
})()));
