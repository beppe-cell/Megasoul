// Ruota delle emote: sei spicchi attorno al nome. Tocco: si apre dal tasto, poi si tocca uno spicchio, oppure si trascina il dito fino
// a lui e si lascia. Tastiera: tenendo premuto B si punta col mouse e si lascia; un colpo solo la tiene aperta (clic o 1-6).
import { EMOTE, RUOTA, tinta } from './skin.js';
import { TINTE } from './palco.js';
import { emotePronte, pronta, giroDi } from './emote.js';
import { prepara, ui as suoni } from './audio.js';

const V = window.ASSET_V || '', R0 = 66, R1 = 176, D = Math.PI / 180, NS = 'http://www.w3.org/2000/svg';
const el = (n, a) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); return e; }, pt = (r, a) => `${(r * Math.sin(a * D)).toFixed(2)} ${(-r * Math.cos(a * D)).toFixed(2)}`;
export const icona = (k) => `assets/ui/skin/ico/e-${k}.webp${V}`;

export class Ruota {
  // o: lista() i posti, si(k) emote scelta, nota(t) avviso
  constructor(o) {
    this.o = o; this.on = false; this.s = -1; this.v = [0, 0]; const e = this.e = document.querySelector('#ruota'), g = this.g = el('svg', { viewBox: '-200 -200 400 400' }); this.sp = [];
    g.append(el('circle', { r: 196, class: 'giro' }), el('circle', { r: 184, class: 'fondo' }));
    for (let i = 0; i < RUOTA; i++) { const a = i * 60 - 29, b = i * 60 + 29, G = el('g', { class: 'sp' }), m = i * 60 * D; for (const c of ['f', 'c']) G.append(el('path', { class: c, d: `M${pt(R0, a)}L${pt(R1, a)}A${R1} ${R1} 0 0 1 ${pt(R1, b)}L${pt(R0, b)}A${R0} ${R0} 0 0 0 ${pt(R0, a)}Z` })); const x = Math.sin(m) * 121, y = -Math.cos(m) * 121; G.append(el('circle', { cx: x, cy: y, r: 45, class: 'd' }), el('image', { x: x - 64, y: y - 50, width: 128, height: 100 }), Object.assign(el('text', { x, y: y + 13, class: 'piu' }), { textContent: '+' }), Object.assign(el('text', { x: Math.sin(m) * 184, y: -Math.cos(m) * 184 + 5, class: 'n' }), { textContent: i + 1 })); g.append(G); this.sp.push(G); }
    this.t = el('text', { class: 'nome', y: 7 }); g.append(this.t); e.append(g);
    g.addEventListener('pointerdown', (x) => { x.preventDefault(); x.stopPropagation(); this.punta(x.clientX, x.clientY); }); g.addEventListener('pointermove', (x) => { if (x.pressure || x.buttons) this.punta(x.clientX, x.clientY); }); g.addEventListener('pointerup', (x) => { this.punta(x.clientX, x.clientY); this.s < 0 ? this.chiudi() : this.scegli(); }); for (const n of ['touchstart', 'touchmove']) g.addEventListener(n, (x) => { x.preventDefault(); x.stopPropagation(); }, { passive: false });
  }
  apri() {
    if (this.on) return; this.on = true; this.s = -1; this.v = [0, 0]; const l = this.l = this.o.lista(); emotePronte().then(() => { for (const k of l) if (k) prepara(EMOTE[k].m, giroDi(k)); }).catch(() => {});
    this.sp.forEach((g, i) => { const k = l[i], im = g.children[3]; g.classList.toggle('vuoto', !k); if (k) im.setAttribute('href', icona(k)); else im.removeAttribute('href'); const c = k ? TINTE[tinta(EMOTE[k].p)] : null; g.style.setProperty('--a', c ? c[0] : 'transparent'); g.style.setProperty('--b', c ? c[1] : 'transparent'); }); this.segna(-1); this.e.hidden = false; clearTimeout(this.tm); this.tm = setTimeout(() => this.chiudi(), 9000); suoni.click();
  }
  chiudi() { if (!this.on) return; this.on = false; this.e.hidden = true; clearTimeout(this.tm); }
  segna(i) { if (i !== this.s) this.sp.forEach((g, j) => g.classList.toggle('on', j === i)); this.s = i; const k = i < 0 ? null : this.l[i], t = i < 0 ? 'Emote' : k ? EMOTE[k].n : 'Vuoto'; this.t.textContent = t; this.t.style.fontSize = Math.min(31, 236 / t.length) + 'px'; }
  dir(x, y, min) { this.segna(Math.hypot(x, y) < min ? -1 : ((Math.round(Math.atan2(x, -y) / D / 60) % RUOTA) + RUOTA) % RUOTA); }
  punta(x, y) { const q = this.g.getBoundingClientRect(), k = q.width / 400; this.dir((x - q.left - q.width / 2) / k, (y - q.top - q.height / 2) / k, R0 * .85); }
  // mouse bloccato: gli spostamenti si sommano in una levetta immaginaria
  sposta(dx, dy) { const v = this.v; v[0] += dx; v[1] += dy; const l = Math.hypot(...v); if (l > 90) { v[0] *= 90 / l; v[1] *= 90 / l; } this.dir(v[0], v[1], 26); }
  scegli(i = this.s) { const k = i >= 0 && this.l[i]; this.chiudi(); if (i < 0) return; if (!k) { this.o.nota('Posto vuoto: si riempie nel negozio'); return; } if (!pronta(k)) { this.o.nota('Le emote stanno arrivando, riprova'); return; } this.o.si(k); }
}
