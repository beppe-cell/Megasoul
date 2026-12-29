// Rete: i giocatori si parlano attraverso il ponte (ponte.js), cifrati e senza vedersi gli indirizzi IP.
// Due tipi di messaggi: quelli sicuri (send/on: colpi, morti, bottino) arrivano tutti e in ordine; di quelli veloci (fast/onFast: posizioni) conta l'ultimo.
// "local" usa BroadcastChannel fra due schede dello stesso browser, per le prove: ?net=local, con ?lag=ms e ?perdi=0..1 per imitare una rete cattiva.
import { ponte } from './ponte.js';
const APP = 'ultima-zona-5';
const NS = ['hi', 'lb', 'go', 'ra', 'ft', 'no', 'ch', 'sl', 'via', 'ce', 'of', 'sh', 'hit', 'hp', 'kl', 'ko', 'su', 'pk', 'lt', 'iv', 'rq', 'tm', 'end', 'vv'];
const PING = 250, PONG = 251;

export function makeCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (let i = 0; i < 5; i++) s += A[Math.floor(Math.random() * A.length)];
  return s;
}

// prima(id): cosa preparare quando si sa il proprio numero, ma prima che gli altri ci vedano
export async function createNet(code, mode = 'ponte', prima = null) {
  return mode === 'local' ? localNet(code, prima) : ponteNet(code, prima);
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

async function ponteNet(code, prima) {
  const id = 'P' + [...crypto.getRandomValues(new Uint8Array(12))].map((x) => x.toString(16).padStart(2, '0')).join(''); let via = null, chiuso = false;
  const manda = (b, to) => { if (via && H.peers.size) via.veloce(b, to); }, H = hub(manda);
  if (prima) await prima(id);
  via = await ponte(APP, code, { id, entra: (a) => H.entra(a), esce: (a) => H.esce(a), dato: (ns, d, da) => { if (NS.includes(ns)) H.emit(ns, d, da); }, veloce: (b, da) => H.veloce(b, da) });
  return { ...H.api, id, mode: 'ponte', aperto: via.aperto, send(ns, d, to) { if (H.peers.size) via.manda(ns, d, to); }, fast: manda, leave() { if (chiuso) return; chiuso = true; H.chiudi(); via.chiudi(); } };
}

async function localNet(code, prima) {
  const Q = new URLSearchParams(location.search), LAG = +Q.get('lag') || 0, PERDI = +Q.get('perdi') || 0;
  const id = 'L' + Math.random().toString(36).slice(2, 9); if (prima) await prima(id); const bc = new BroadcastChannel('uz2-' + code), seen = new Map(); let coda = 0, chiuso = false;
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
