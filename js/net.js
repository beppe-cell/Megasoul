// Rete: P2P WebRTC senza server (Trystero, segnalazione via relay Nostr pubblici)
// oppure trasporto "local" (BroadcastChannel) per provare due schede sullo stesso browser.
const APP = 'ultima-zona-1';

export const NS = ['hi', 'lb', 'go', 'st', 'bs', 'sh', 'hit', 'hp', 'kl', 'pk', 'lt', 'iv', 'rq', 'tm', 'end', 'bye'];

export function makeCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (let i = 0; i < 5; i++) s += A[Math.floor(Math.random() * A.length)];
  return s;
}

export async function createNet(code, mode = 'p2p') {
  return mode === 'local' ? localNet(code) : p2pNet(code);
}

function hub() {
  const h = { handlers: {}, join: [], leave: [] };
  h.emit = (ns, d, from) => { const l = h.handlers[ns]; if (l) for (const f of l) f(d, from); };
  return h;
}

async function p2pNet(code) {
  const T = await import('../vendor/trystero.js');
  const room = T.joinRoom({ appId: APP }, 'room-' + code);
  const self = await room.getSelf();
  const H = hub();
  const actions = {};
  for (const ns of NS) {
    const a = room.makeAction(ns);
    actions[ns] = a;
    a.onMessage((d, ctx) => H.emit(ns, d, ctx.peerId));
  }
  const peers = new Set();
  room.onPeerJoin(({ peerId }) => { peers.add(peerId); for (const f of H.join) f(peerId); });
  room.onPeerLeave(({ peerId }) => { peers.delete(peerId); for (const f of H.leave) f(peerId); });
  room.onError && room.onError((e) => console.warn('room error', e && e.code, e && e.message));
  return {
    id: self.peerId,
    mode: 'p2p',
    send(ns, d, to) {
      if (!peers.size) return;
      const p = actions[ns].send(d, to ? { target: to } : undefined);
      if (p && p.catch) p.catch(() => {});
    },
    on(ns, f) { (H.handlers[ns] ||= []).push(f); },
    onJoin(f) { H.join.push(f); },
    onLeave(f) { H.leave.push(f); },
    peers() { return [...peers]; },
    leave() { try { room.leave(); } catch (e) { /* ignora */ } },
  };
}

function localNet(code) {
  const id = 'L' + Math.random().toString(36).slice(2, 9);
  const bc = new BroadcastChannel('uz-' + code);
  const H = hub();
  const seen = new Map();
  const hello = () => bc.postMessage({ f: id, ns: '_hi' });
  bc.onmessage = (e) => {
    const m = e.data;
    if (!m || m.f === id) return;
    if (m.to && m.to !== id) return;
    if (m.ns === '_bye') {
      if (seen.delete(m.f)) for (const f of H.leave) f(m.f);
      return;
    }
    if (!seen.has(m.f)) {
      seen.set(m.f, performance.now());
      for (const f of H.join) f(m.f);
      hello();
    }
    seen.set(m.f, performance.now());
    if (m.ns[0] === '_') return;
    H.emit(m.ns, m.d, m.f);
  };
  const hb = setInterval(() => {
    hello();
    const now = performance.now();
    for (const [p, t] of seen) {
      if (now - t > 6000) { seen.delete(p); for (const f of H.leave) f(p); }
    }
  }, 1000);
  setTimeout(hello, 50);
  return {
    id,
    mode: 'local',
    send(ns, d, to) { bc.postMessage({ f: id, ns, d, to }); },
    on(ns, f) { (H.handlers[ns] ||= []).push(f); },
    onJoin(f) { H.join.push(f); },
    onLeave(f) { H.leave.push(f); },
    peers() { return [...seen.keys()]; },
    leave() { bc.postMessage({ f: id, ns: '_bye' }); clearInterval(hb); bc.close(); },
  };
}
