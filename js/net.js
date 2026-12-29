// Rete: ogni telefono parla direttamente con gli altri (WebRTC, libreria Trystero); i relay Nostr pubblici servono solo a trovarsi.
// Due strade sullo stesso collegamento: i messaggi sicuri (send/on: colpi, morti, bottino) arrivano sempre e in ordine;
// quelli veloci (fast/onFast: posizioni) possono perdersi, ma un pacchetto perso non fa aspettare i successivi.
// Col nostro server (CASA in ponte.js) passa tutto da li' e il collegamento diretto non si usa.
// Se le due reti non si lasciano collegare, gli stessi messaggi passano dal ponte (ponte.js). Ci si trova di solito prima da li', poi si passa alla strada diretta appena si apre;
// se cade, si torna al ponte senza uscire dalla stanza. Per provare solo il ponte: ?net=ponte
// "local" usa BroadcastChannel fra due schede dello stesso browser, per le prove: ?net=local, con ?lag=ms e ?perdi=0..1 per imitare una rete cattiva.
import { ponte, CASA } from './ponte.js';
const APP = 'ultima-zona-4';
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
  return mode === 'local' ? localNet(code) : p2pNet(code, mode !== 'ponte' && !CASA);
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

async function p2pNet(code, diretta) {
  // la strada diretta puo' non partire affatto (libreria non scaricata, WebRTC spento): resta il ponte
  let room = null, id = 'P' + [...crypto.getRandomValues(new Uint8Array(10))].map((x) => x.toString(36)).join('');
  if (diretta) try { const T = await import('../vendor/trystero.js'); room = T.joinRoom({ appId: APP, rtcConfig: { iceServers: STUN.map((s) => ({ urls: 'stun:' + s })) } }, 'room-' + code); id = (await room.getSelf()).peerId; } catch (e) { console.warn('strada diretta', e); if (room) try { room.leave(); } catch (x) { /* mai aperta */ } room = null; }
  const azioni = {}, dir = new Map(); let via = null, chiuso = false;      // dir: chi e' collegato direttamente
  const spedisci = (ns, d, to) => { const p = azioni[ns].send(d, to ? { target: to } : undefined); if (p && p.catch) p.catch(() => {}); };
  // canale veloce: negoziato con lo stesso numero da tutti e due i lati, quindi non serve riaprire la trattativa
  const canale = (id) => {
    const c = room.getPeers()[id], pc = c && (c.connection || c); if (!pc || !pc.createDataChannel) return null;
    try { let q = pc.uzv; if (!q || q.readyState === 'closed') { q = pc.uzv = pc.createDataChannel('v', { negotiated: true, id: 77, ordered: false, maxRetransmits: 0 }); q.binaryType = 'arraybuffer'; } q.onmessage = (e) => H.veloce(e.data, id); return q; } catch (e) { console.warn('canale veloce', e); return null; }
  };
  const manda = (b, to) => {
    let altri = false; for (const id of H.peers.keys()) {
      if (to && id !== to) continue; const p = dir.get(id); if (!p) { altri = true; continue; } const q = p.q;
      if (q && q.readyState === 'open') { if (q.bufferedAmount < 24000) try { q.send(b); } catch (e) { /* si perde, pazienza */ } }
      else if (performance.now() - p.t > 2500) { if (!q || q.readyState === 'closed') p.q = canale(id); spedisci('vv', new Uint8Array(b), id); }      // non si e' aperto: si passa dalla strada sicura
    }
    if (altri && via) via.veloce(b, to);
  };
  const H = hub(manda);
  // dal ponte alla strada diretta: i messaggi aspettano mezzo secondo, cosi' non sorpassano quelli ancora in viaggio sul ponte
  const uno = (ns, d, id) => { const p = dir.get(id); if (p.coda) p.coda.push([ns, d]); else spedisci(ns, d, id); };
  const send = (ns, d, to) => {
    if (!H.peers.size) return; const l = to ? [to] : [...H.peers.keys()], pon = l.filter((id) => !dir.has(id)); if (!to && !pon.length && ![...dir.values()].some((p) => p.coda)) { spedisci(ns, d); return; }
    for (const id of l) if (dir.has(id)) uno(ns, d, id); if (pon.length && via) via.manda(ns, d, to || (pon.length < l.length ? pon : 0));
  };
  if (room) {
    for (const ns of NS) { azioni[ns] = room.makeAction(ns); azioni[ns].onMessage((d, c) => { if (ns !== 'vv') { if (!H.peers.has(c.peerId)) H.entra(c.peerId); H.emit(ns, d, c.peerId); } else if (ArrayBuffer.isView(d)) H.veloce(d.slice().buffer, c.peerId); }); }
    room.onPeerJoin(({ peerId }) => { const p = { t: performance.now(), q: canale(peerId), coda: H.peers.has(peerId) ? [] : null }; dir.set(peerId, p); if (p.coda) setTimeout(() => { const l = p.coda; p.coda = null; if (dir.get(peerId) === p) for (const [ns, d] of l) spedisci(ns, d, peerId); else for (const [ns, d] of l) if (via && H.peers.has(peerId)) via.manda(ns, d, peerId); }, 500); H.entra(peerId); });
    room.onPeerLeave(({ peerId }) => { dir.delete(peerId); if (via && via.ha(peerId)) via.dubbio(peerId); else H.esce(peerId); });
    if (room.onError) room.onError((e) => { console.warn('rete', e && e.code, e && e.message); if (!(e && e.peerId && H.peers.has(e.peerId))) H.errore(e && e.code || ''); });
  }
  const pronto = ponte(APP, code, { id, entra: (a) => H.entra(a), esce: (a) => { if (!dir.has(a)) H.esce(a); }, dato: (ns, d, da) => { if (NS.includes(ns)) H.emit(ns, d, da); }, veloce: (b, da) => H.veloce(b, da) }).then((v) => { if (chiuso) v.chiudi(); else via = v; }).catch((e) => { console.warn('ponte', e); if (!room) throw e; });
  await pronto;
  return { ...H.api, id, mode: 'p2p', send, fast: manda, vie: () => [...H.peers.keys()].map((a) => dir.has(a) ? 'diretta' : 'ponte'), leave() { if (chiuso) return; chiuso = true; H.chiudi(); if (via) via.chiudi(); if (room) try { room.leave(); } catch (e) { /* gia' chiusa */ } } };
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
