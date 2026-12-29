// Server di Ultima Zona (Cloudflare Workers + Durable Objects). Passa i pacchi fra chi sta nella stessa stanza e basta:
// arrivano gia' cifrati da giocatore a giocatore, quindi qui non si legge niente; non si scrive niente su disco e non si tiene nessun registro.
// Ogni stanza e' un oggetto a se', tenuto nell'Unione Europea.
import { DurableObject } from 'cloudflare:workers';

const SITI = ['https://beppe-cell.github.io'], LOCALE = /^http:\/\/(127\.0\.0\.1|localhost):\d+$/;
const POSTI = { r: 24, p: 300 };                                    // persone al massimo: stanza di gioco, piazza dove ci si cerca
const PACCO = 128 * 1024, AL_SEC = 45, SCORTA = 120, BYTE_SEC = 96 * 1024, BYTE_SCORTA = 512 * 1024;      // oltre, si chiude la porta

export default {
  async fetch(q, env) {
    const u = new URL(q.url), m = /^\/([rp])\/([0-9a-f]{32})$/.exec(u.pathname), da = q.headers.get('Origin') || '';
    if (u.pathname === '/') return new Response('Ultima Zona: server acceso.', { headers: { 'content-type': 'text/plain; charset=utf-8' } });
    if (!m) return new Response(null, { status: 404 });
    if (!SITI.includes(da) && !(env.PROVE === '1' && LOCALE.test(da))) return new Response(null, { status: 403 });
    if (q.headers.get('Upgrade') !== 'websocket') return new Response(null, { status: 426 });
    const casa = env.PROVE === '1' ? env.STANZE : env.STANZE.jurisdiction('eu');
    return casa.get(casa.idFromName(m[1] + m[2])).fetch(new Request(`https://stanza/${m[1]}`, { headers: { Upgrade: 'websocket' } }));      // indirizzo IP e intestazioni di chi gioca si fermano qui
  },
};

export class Stanza extends DurableObject {
  constructor(ctx, env) { super(ctx, env); this.conti = new WeakMap(); ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('p', 'q')); }
  async fetch(q) {
    if (this.ctx.getWebSockets().length >= POSTI[new URL(q.url).pathname[1]]) return new Response(null, { status: 503 });
    const { 0: fuori, 1: dentro } = new WebSocketPair(); this.ctx.acceptWebSocket(dentro); return new Response(null, { status: 101, webSocket: fuori });
  }
  webSocketMessage(w, b) {
    const n = Date.now(); let c = this.conti.get(w); if (!c) this.conti.set(w, c = { t: n, m: SCORTA, b: BYTE_SCORTA });
    const s = (n - c.t) / 1000; c.t = n; c.m = Math.min(SCORTA, c.m + s * AL_SEC) - 1; c.b = Math.min(BYTE_SCORTA, c.b + s * BYTE_SEC) - (b.byteLength || 0);
    if (typeof b === 'string' || b.byteLength > PACCO || c.m < 0 || c.b < 0) { w.close(1008, 'troppo'); return; }
    for (const x of this.ctx.getWebSockets()) if (x !== w) try { x.send(b); } catch (e) { /* se ne sta andando */ }
  }
  webSocketClose(w, codice) { try { w.close(codice === 1005 || codice === 1006 ? 1000 : codice); } catch (e) { /* gia' chiuso */ } }
  webSocketError() { /* il collegamento e' caduto: chi gioca lo riapre da solo */ }
}
