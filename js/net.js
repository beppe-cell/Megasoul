// Rete: ogni telefono parla direttamente con gli altri (WebRTC, libreria Trystero); i relay Nostr pubblici servono solo a trovarsi.
// Due strade sullo stesso collegamento: i messaggi sicuri (send/on: colpi, morti, bottino) arrivano sempre e in ordine;
// quelli veloci (fast/onFast: posizioni) possono perdersi, ma un pacchetto perso non fa aspettare i successivi.
// "local" usa BroadcastChannel fra due schede dello stesso browser, per le prove: ?net=local, con ?lag=ms e ?perdi=0..1 per imitare una rete cattiva.
const APP = 'ultima-zona-3';
const NS = ['hi', 'lb', 'go', 'ra', 'ft', 'no', 'ch', 'sl', 'via', 'ce', 'of', 'sh', 'hit', 'hp', 'kl', 'ko', 'su', 'pk', 'lt', 'iv', 'rq', 'tm', 'end', 'vv'];
const STUN = ['stun.cloudflare.com:3478', 'stun.l.google.com:19302', 'stun1.l.google.com:19302', 'global.stun.twilio.com:3478'];
const PING = 250, PONG = 251;

export function makeCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (let i = 0; i < 5; i++) s += A[Math.floor(Math.random() * A.length)];
  return s;
}

export async function createNet(code, mode = 'p2p') {
  return mode === 'local' ? localNet(code) : p2pNet(code);
}

// parte comune: chi ascolta cosa, chi c'e', quanto ci mette un pacchetto ad andare e tornare
function hub(manda) {
  const H = { peers: new Map(), rtt: new Map() }, L = { join: [], leave: [], fast: [], err: [] }, ns = {};
  const su = (l, f) => { l.push(f); return () => { const i = l.indexOf(f); if (i >= 0) l.splice(i, 1); }; };
  const chiama = (l, ...a) => { for (const f of [...l]) { try { f(...a); } catch (e) { console.error(e); } } };
  H.emit = (k, d, da) => { if (ns[k]) chiama(ns[k], d, da); };
  H.entra = (id, x) => { if (H.peers.has(id)) return; H.peers.set(id, x || { t: performance.now() }); chiama(L.join, id); };
  H.esce = (id) => { if (!H.peers.delete(id)) return; H.rtt.delete(id); chiama(L.leave, id); };
  H.errore = (t) => chiama(L.err, t);
  H.veloce = (b, da) => {
    if (!(b instanceof ArrayBuffer) || !b.byteLength || b.byteLength > 2000) return;
    const v = new DataView(b), k = v.getUint8(0);
    if (k === PING && b.byteLength === 9) { const r = b.slice(0); new DataView(r).setUint8(0, PONG); manda(r, da); }
    else if (k === PONG && b.byteLength === 9) { const g = performance.now() - v.getFloat64(1), o = H.rtt.get(da); if (g >= 0 && g < 20000) H.rtt.set(da, o === undefined ? g : o + (g - o) * .25); }
    else chiama(L.fast, b, da);
  };
  const giro = setInterval(() => { if (!H.peers.size) return; const b = new ArrayBuffer(9), v = new DataView(b); v.setUint8(0, PING); v.setFloat64(1, performance.now()); manda(b); }, 1000);
  H.api = {
    on: (k, f) => su(ns[k] ||= [], f), onFast: (f) => su(L.fast, f), onJoin: (f) => su(L.join, f), onLeave: (f) => su(L.leave, f), onErr: (f) => su(L.err, f),
    peers: () => [...H.peers.keys()], rtt: (id) => H.rtt.get(id),
  };
  H.chiudi = () => { clearInterval(giro); for (const k in L) L[k].length = 0; for (const k in ns) ns[k].length = 0; };
  return H;
}

async function p2pNet(code) {
  const T = await import('../vendor/trystero.js');
  const room = T.joinRoom({ appId: APP, rtcConfig: { iceServers: STUN.map((s) => ({ urls: 'stun:' + s })) } }, 'room-' + code);
  const self = await room.getSelf(), azioni = {};
  const spedisci = (ns, d, to) => { const p = azioni[ns].send(d, to ? { target: to } : undefined); if (p && p.catch) p.catch(() => {}); };
  // canale veloce: negoziato con lo stesso numero da tutti e due i lati, quindi non serve riaprire la trattativa
  const canale = (id) => {
    const c = room.getPeers()[id], pc = c && (c.connection || c); if (!pc || !pc.createDataChannel) return null;
    try { let q = pc.uzv; if (!q || q.readyState === 'closed') { q = pc.uzv = pc.createDataChannel('v', { negotiated: true, id: 77, ordered: false, maxRetransmits: 0 }); q.binaryType = 'arraybuffer'; } q.onmessage = (e) => H.veloce(e.data, id); return q; } catch (e) { console.warn('canale veloce', e); return null; }
  };
  const manda = (b, to) => {
    for (const [id, p] of H.peers) {
      if (to && id !== to) continue; const q = p.q;
      if (q && q.readyState === 'open') { if (q.bufferedAmount < 24000) try { q.send(b); } catch (e) { /* si perde, pazienza */ } }
      else if (performance.now() - p.t > 2500) { if (!q || q.readyState === 'closed') p.q = canale(id); spedisci('vv', new Uint8Array(b), id); }      // non si e' aperto: si passa dalla strada sicura
    }
  };
  const H = hub(manda);
  for (const ns of NS) { azioni[ns] = room.makeAction(ns); azioni[ns].onMessage((d, c) => { if (ns !== 'vv') H.emit(ns, d, c.peerId); else if (ArrayBuffer.isView(d)) H.veloce(d.slice().buffer, c.peerId); }); }
  room.onPeerJoin(({ peerId }) => H.entra(peerId, { t: performance.now(), q: canale(peerId) }));
  room.onPeerLeave(({ peerId }) => H.esce(peerId));
  if (room.onError) room.onError((e) => { console.warn('rete', e && e.code, e && e.message); H.errore(e && e.code || ''); });
  return { ...H.api, id: self.peerId, mode: 'p2p', send(ns, d, to) { if (H.peers.size) spedisci(ns, d, to); }, fast: manda, leave() { H.chiudi(); try { room.leave(); } catch (e) { /* gia' chiusa */ } } };
}

function localNet(code) {
  const Q = new URLSearchParams(location.search), LAG = +Q.get('lag') || 0, PERDI = +Q.get('perdi') || 0;
  const id = 'L' + Math.random().toString(36).slice(2, 9), bc = new BroadcastChannel('uz2-' + code), seen = new Map(); let coda = 0, chiuso = false;
  const posta = (m, veloce) => {
    if (chiuso) return; if (veloce && Math.random() < PERDI) return; const n = performance.now(); let q = LAG * (1 + Math.random() * .5) + (!veloce && Math.random() < PERDI ? LAG * 2 : 0);
    if (!veloce) { coda = Math.max(coda, n + q); q = coda - n; } if (q <= 0) bc.postMessage(m); else setTimeout(() => { if (!chiuso) bc.postMessage(m); }, q);
  };
  const H = hub((b, to) => posta({ f: id, ns: '_v', d: b, to }, true)), ciao = () => posta({ f: id, ns: '_hi' });
  bc.onmessage = (e) => {
    const m = e.data; if (!m || m.f === id || (m.to && m.to !== id) || chiuso) return;
    if (m.ns === '_bye') { seen.delete(m.f); H.esce(m.f); return; }
    const nuovo = !seen.has(m.f); seen.set(m.f, performance.now()); if (nuovo) { ciao(); H.entra(m.f); }
    if (m.ns === '_v') H.veloce(m.d, m.f); else if (m.ns[0] !== '_') H.emit(m.ns, m.d, m.f);
  };
  const hb = setInterval(() => { ciao(); const n = performance.now(); for (const [p, t] of seen) if (n - t > 6000) { seen.delete(p); H.esce(p); } }, 1000); setTimeout(ciao, 50);
  return { ...H.api, id, mode: 'local', send(ns, d, to) { posta({ f: id, ns, d, to }); }, fast: (b, to) => posta({ f: id, ns: '_v', d: b, to }, true), leave() { if (chiuso) return; bc.postMessage({ f: id, ns: '_bye' }); chiuso = true; clearInterval(hb); H.chiudi(); bc.close(); } };
}
