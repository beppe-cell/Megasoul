// Che cosa si puo' vedere da dove si sta: una tabella preparata da tools/node/visibili.mjs dice, per ogni casella calpestabile, quali pezzi del mondo
// non sono nascosti dai muri. Gli altri non si disegnano: l'immagine e' la stessa. In aria e dove la tabella non arriva si disegna tutto.
import { MeshoptDecoder } from '../vendor/meshopt_decoder.js';

export class Visto {
  constructor(buf, half) {
    const n = new Uint32Array(buf, 0, 1)[0], h = this.h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), d = new Uint8Array(h.n * h.S); MeshoptDecoder.decodeVertexBuffer(d, h.n, h.S, new Uint8Array(buf, 4 + n));
    const v = new DataView(d.buffer), B = h.B; this.half = half; this.celle = new Map(); this.k = -1; this.alto = false; this.r = null;
    for (let i = 0; i < h.n; i++) { const a = i * h.S, k = d[a + 1] * 256 + d[a], basso = d.subarray(a + 8, a + 8 + B), alto = d.subarray(a + 8 + B, a + 8 + 2 * B); for (let j = 0; j < B; j++) alto[j] ^= basso[j]; const e = { y0: v.getInt16(a + 2, true) / 100, y1: v.getInt16(a + 4, true) / 100, basso, alto }; if (this.celle.has(k)) this.celle.get(k).push(e); else this.celle.set(k, [e]); }
  }
  // elenco (un bit a pezzo) per l'occhio in p, o null se da li' non si sa
  da(p) {
    const h = this.h, l = this.celle.get(Math.floor((p.z + this.half) / h.lato) * 256 + Math.floor((p.x + this.half) / h.lato)); if (!l) return null;
    let e = null; for (const x of l) if (x.y0 <= p.y - h.sotto) e = x; return !e || p.y > e.y1 + h.sopra ? null : p.y > e.y0 + h.basso ? e.alto : e.basso;      // piani dal basso in alto: conta l'ultimo sotto l'occhio
  }
}
