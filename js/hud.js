// Interfaccia in partita: vita, munizioni, mappa, bussola, avvisi, colpi.
import { WEAPONS, RARITY, AMMO, PLATE, HP, magSize, reloadT } from './weapons.js';
import { clamp, lerp } from './soldier.js';
import { I } from './input.js';
const $ = (s) => document.querySelector(s), set = (e, t) => { if (e._t !== t) { e._t = t; e.textContent = t; } }, css = (e, k, v) => { const q = '_' + k; if (e[q] !== v) { e[q] = v; e.style.setProperty(k, v); } }, cls = (e, c, on) => { const q = '_c' + c; if (e[q] !== on) { e[q] = on; e.classList.toggle(c, on); } }, vis = (e, on) => { if (e.hidden === on) e.hidden = !on; };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
export const icons = {};
const PLATE_IC = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#5cbcf5"><path d="M6 3h12l2 4v9l-4 5H8l-4-5V7z"/></svg>');

// nomi sulla mappa grande: prima le contrade minori, piu' piccole, poi i luoghi principali
const LUOGHI = [[12, { cantiere: 'Cantiere', trulli: 'Trulli', mulino: 'Mulino', segheria: 'Segheria', officina: 'Officina', capanni: 'Capanni', torre: 'Torre', chiesetta: 'Cappella', quartiere: 'Case nuove', masseria: 'Masseria', serre: 'Serre', serbatoio: 'Acquedotto', frantoio: 'Frantoio', vigna: 'Vigna' }],
  [15, { borgo: 'Borgo', porto: 'Porto', industria: 'Fabbrica', avamposto: 'Avamposto', fattoria: 'Fattoria', motel: 'Motel', villa: 'Villa', faro: 'Faro', campeggio: 'Campeggio' }]];

export class Hud {
  constructor(img, half) {
    this.img = img; this.half = half; this.e = {}; for (const i of ['hud', 'top', 'mini', 'cmp', 'zt', 'zona', 'hpn', 'bReload', 'al', 'kc', 'banner', 'feed', 'notes', 'alt', 'life', 'arm', 'hp', 'g0', 'g1', 'ammo', 'prompt', 'prog', 'bDrop', 'cross', 'hm', 'dn', 'scope', 'arco', 'dirs', 'vig', 'gas', 'big', 'bigc', 'bPlate', 'bCrouch', 'bCover', 'hintC', 'bAds', 'specbar', 'over']) this.e[i] = $('#' + i);
    this.mx = this.e.mini.getContext('2d'); this.bx = this.e.bigc.getContext('2d'); this.cx = this.e.cmp.getContext('2d'); this.hurtA = 0; this.hmA = 0; this.gasOn = false; this.n = 0;
    if (document.fonts) Promise.all(['600 22px', '700 30px'].map((f) => document.fonts.load(f + ' "Barlow C"'))).then(() => { this.nas = null; this.bus = -1; }).catch(() => {});
  }
  start(G) { const e = this.e; this.G = G; for (const k of ['feed', 'notes', 'dirs']) e[k].textContent = ''; e.hud.hidden = false; e.top.hidden = false; e.specbar.hidden = true; e.big.hidden = true; cls(e.hud, 'ghost', false); this.vigA = 0; cls(e.banner, 'on', false); this.msg('Scegli dove atterrare', 'Poi lanciati dall\'aereo', 5); }
  stop() { for (const k of ['hud', 'top', 'specbar', 'big']) this.e[k].hidden = true; this.G = null; }
  msg(t, s, d = 3) { const b = this.e.banner; b.textContent = t; if (s) { const m = document.createElement('small'); m.textContent = s; b.appendChild(m); } cls(b, 'on', true); this.msgT = d; }
  line(box, n, d) { box.prepend(n); while (box.children.length > 5) box.lastChild.remove(); setTimeout(() => { n.style.opacity = 0; }, d * 1000); setTimeout(() => n.remove(), d * 1000 + 450); }
  note(t) { const n = document.createElement('div'); n.textContent = t; this.line(this.e.notes, n, 2.4); }
  took(i) { this.note(i.t === 'w' ? `${WEAPONS[i.k].n} (${RARITY[i.r].n.toLowerCase()})` : i.t === 'a' ? `+${i.n} munizioni ${AMMO[i.k].n.toLowerCase()}` : `+${i.n} ${i.n > 1 ? 'piastre' : 'piastra'}`); }
  zone(z, k) { if (k === 'new') this.msg(z.i ? 'Nuova zona sicura' : 'La zona è segnata sulla mappa', `Si chiude tra ${Math.ceil(z.left)} secondi`, 4); else this.msg('La zona si chiude', 'Resta dentro il cerchio', 4); }
  kill(p, by, k, part) {
    const n = document.createElement('div'), s = (t, me) => { const q = document.createElement('span'); q.textContent = t; if (me) q.className = 'me'; n.appendChild(q); }; if (by) { s(by.name, by.me); if (icons[k]) { const i = document.createElement('img'); i.src = icons[k]; i.alt = WEAPONS[k].n; n.appendChild(i); } if (part === 'head') { const h = document.createElement('em'); h.textContent = 'testa'; n.appendChild(h); } } else { const h = document.createElement('em'); h.textContent = part === 'zone' ? 'zona' : part === 'fall' ? 'caduta' : part === 'boom' ? 'granata' : 'uscita'; n.appendChild(h); } s(p.name, p.me); this.line(this.e.feed, n, 6);
    if (by && by.me && !p.me) this.msg(`${p.name} eliminato`, part === 'head' ? 'Colpo alla testa' : '', 2);
  }
  // colpo a segno: croce che scatta e si chiude, piu' grande se elimina; accanto il danno sommato su quel bersaglio
  hit(head, armor, brk, kill, dmg, p) {
    const e = this.e.hm, n = this.e.dn; if (!kill && this.hmK && this.hmA > .45) return this.somma(dmg, p, head, armor, brk, kill); this.hmA = 1; this.hmT = 0; this.hmK = kill; this.hmS = kill ? 1.45 : head || brk ? 1.2 : 1; css(e, '--c', kill ? '#ff4a30' : head ? '#ffb347' : armor ? '#5cbcf5' : '#fff'); cls(e, 'k', !!kill); this.somma(dmg, p, head, armor, brk, kill); if (brk && !kill) this.note('Piastra rotta');
  }
  somma(dmg, p, head, armor, brk, kill) { const n = this.e.dn; if (this.dnP !== p || !(this.dnA > .15)) this.dnV = 0; this.dnP = p; this.dnV += dmg; this.dnA = 1; this.dnB = 1; set(n, String(Math.round(this.dnV))); css(n, '--c', kill ? '#ff4a30' : head ? '#ffb347' : armor ? '#7cc9f7' : '#fff'); }
  hurt(yaw, dmg, part) { this.hurtA = Math.min(1, this.hurtA + .25 + dmg / 80); if (yaw === null) return; const d = document.createElement('div'); d.className = 'dir'; d._yaw = yaw; this.e.dirs.appendChild(d); setTimeout(() => { d.style.opacity = 0; }, 900); setTimeout(() => d.remove(), 1400); }
  dead(G, place, by) { cls(this.e.hud, 'ghost', true); this.vigA = 0; const o = this.e.over; o.classList.remove('win'); this.result(G, place, by ? `Eliminato da ${by.name}` : 'Fuori gioco', G.alive() > 1); }
  end(G, w) { const me = G.me; if (w === me) { cls(this.e.hud, 'ghost', true); setTimeout(() => { if (this.G !== G) return; this.e.over.classList.add('win'); this.result(G, 1, 'Sei l\'ultimo rimasto', false); }, 1600); this.msg('Hai vinto', '', 4); } else { this.msg(w ? `Vince ${w.name}` : 'Partita finita', '', 6); this.result(G, me.place, w ? `Vince ${w.name}` : '', false); } }
  result(G, place, txt, watch) { const m = G.me; $('#oTop').textContent = place === 1 ? '1º posto' : 'Partita finita per te'; $('#oPl').textContent = place === 1 ? 'Vittoria' : place + 'º posto'; $('#oBy').textContent = txt; const dl = $('#oSt'); dl.textContent = ''; for (const [a, b] of [['eliminati', m.kills], ['danni', Math.round(m.dmgOut || 0)], ['sopravvissuto', mmss(Math.max(0, (m.deadT || G.t)))]]) { const d = document.createElement('div'), t = document.createElement('dt'), v = document.createElement('dd'); t.textContent = a; v.textContent = b; d.append(t, v); dl.appendChild(d); } const q = this.paga && place ? this.paga(G, place) : null, mo = $('#oMo'); mo.hidden = !q; if (q) { mo.querySelector('b').textContent = '+' + q.tot.toLocaleString('it'); mo.querySelector('small').textContent = q.v.map(([a, b]) => `${a} ${b}`).join(' · '); } $('#oWatch').hidden = !watch; this.show('over'); }
  watch(p) { if (!p) return; $('#specbar b').textContent = p.name; }
  // lanciagranate: tre tacche sotto il mirino dicono dove cade la granata a 20, 40 e 60 metri
  arco(N, G) { const f = innerHeight / 2 / Math.tan(G.cam.fov * Math.PI / 360), l = this.e.arco.children; for (let i = 0; i < 3; i++) { const D = 20 * (i + 1); css(l[i], '--y', Math.round(N.g * D / (2 * N.v * N.v) * f) + 'px'); } }
  // --- mappa
  mapDraw(x, S, cx, cz, span, yaw, big) {
    const G = this.G, h = this.half, k = S / span, m = G.me, H = x.canvas.height; x.save(); x.fillStyle = '#1d4a5c'; x.fillRect(0, 0, S, H); x.translate(S / 2, H / 2); x.rotate(yaw); x.scale(k, k); x.translate(-cx, -cz); x.drawImage(this.img, -h, -h, h * 2, h * 2);
    const z = G.z, on = G.t > 20; if (on) { x.beginPath(); x.rect(-900, -900, 1800, 1800); x.moveTo(z.x + Math.max(z.r, .1), z.z); x.arc(z.x, z.z, Math.max(z.r, .1), 0, 7, true); x.fillStyle = 'rgba(214,72,20,.34)'; x.fill('evenodd'); x.lineWidth = 2.2 / k; x.strokeStyle = '#ff6a2b'; x.beginPath(); x.arc(z.x, z.z, Math.max(z.r, .1), 0, 7); x.stroke(); if (z.n.r > 0) { x.strokeStyle = '#fff'; x.lineWidth = 1.8 / k; x.beginPath(); x.arc(z.n.x, z.n.z, z.n.r, 0, 7); x.stroke(); const D = Math.hypot(m.x - z.n.x, m.z - z.n.z); if (D > z.n.r && m.alive) { x.setLineDash([5 / k, 5 / k]); x.beginPath(); x.moveTo(m.x, m.z); x.lineTo(z.n.x + (m.x - z.n.x) / D * z.n.r, z.n.z + (m.z - z.n.z) / D * z.n.r); x.stroke(); x.setLineDash([]); } } }
    if (G.t < 20) { const p = G.ph; x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 2 / k; x.setLineDash([9 / k, 7 / k]); x.beginPath(); x.moveTo(p.ox - p.x * 290, p.oz - p.z * 290); x.lineTo(p.ox + p.x * 290, p.oz + p.z * 290); x.stroke(); x.setLineDash([]); }
    const dot = (p, c, r) => { x.save(); x.translate(p.x, p.z); x.rotate(-p.yaw); x.scale(1 / k, 1 / k); x.fillStyle = c; x.strokeStyle = '#12171a'; x.lineWidth = 1.5; x.beginPath(); x.moveTo(0, -r * 1.35); x.lineTo(r, r); x.lineTo(0, r * .5); x.lineTo(-r, r); x.closePath(); x.fill(); x.stroke(); x.restore(); };
    for (const p of G.pl) if (!p.me && p.alive && p.fire > 0 && !p.muto && Math.hypot(p.x - m.x, p.z - m.z) < 110) { x.fillStyle = '#ff5138'; x.beginPath(); x.arc(p.x, p.z, (big ? 7 : 5) / k, 0, 7); x.fill(); }
    const w = m.alive ? m : G.spec || m; dot(w, '#ffb347', big ? 9 * 1024 / (this.e.bigc.clientWidth || 600) : 9);
    if (big) for (const [px, L] of LUOGHI) { const fs = px * 1024 / (this.e.bigc.clientWidth || 600); x.font = `600 ${fs / k}px "Barlow C",sans-serif`; x.textAlign = 'center'; x.lineWidth = fs * .22 / k; x.strokeStyle = 'rgba(12,16,18,.85)'; x.fillStyle = px > 13 ? '#efe6d2' : '#d3cbb8'; for (const [n, t] of Object.entries(L)) { const p = this.pads[n]; if (!p) continue; x.strokeText(t, p[0], p[1]); x.fillText(t, p[0], p[1]); } }
    x.restore();
  }
  // bussola: una striscia disegnata una volta sola (tacche, lettere e ombra), poi si fa solo scorrere
  striscia() {
    const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 1260 + 440; c.height = 44; x.shadowColor = 'rgba(0,0,0,.85)'; x.shadowBlur = 5; x.fillStyle = '#fff8e6'; x.strokeStyle = 'rgba(239,230,210,.75)'; x.textAlign = 'center'; x.lineWidth = 2; const N = { 0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SO', 270: 'O', 315: 'NO' };
    for (let a = -75; a < 435; a += 15) { const X = a * 3.5 + 220, n = N[(a + 360) % 360]; if (n) { x.font = a % 90 ? '600 22px "Barlow C",sans-serif' : '700 30px "Barlow C",sans-serif'; x.fillText(n, X, 32); } else { x.beginPath(); x.moveTo(X, 16); x.lineTo(X, 30); x.stroke(); } } return c;
  }
  compass(yaw) { const x = this.cx, d = Math.round((((-yaw * 180 / Math.PI) % 360 + 360) % 360) * 35) / 10; if (d === this.bus && this.nas) return; this.bus = d; this.nas ||= this.striscia(); x.clearRect(0, 0, 440, 44); x.drawImage(this.nas, -d, 0); x.fillStyle = '#ff6a2b'; x.beginPath(); x.moveTo(214, 0); x.lineTo(226, 0); x.lineTo(220, 8); x.fill(); }
  toggleMap() { const b = this.e.big; b.hidden = !b.hidden; this.bigT = 0; }
  update(dt) {
    const G = this.G, e = this.e; if (!G) return; const m = G.me; this.n++; const w = m.alive ? m : G.spec || m;
    if (!e.big.hidden) { if ((this.bigT = (this.bigT || 0) - dt) <= 0) { this.bigT = .1; this.mapDraw(this.bx, 1024, 0, 0, this.half * 2, 0, true); } } else if (this.n % 3 === 0) { const air = m.alive && m.mode !== 'ground'; this.mapDraw(this.mx, 348, w.x, w.z, air ? 420 : 165, G.camYaw || 0, false); }
    if (this.n % 2 === 0) this.compass(G.camYaw || 0);
    const z = G.z, pre = G.t < 24; set(e.zt.lastChild, pre ? mmss(Math.max(0, 24 - G.t)) : mmss(z.left)); cls(e.zona, 'hot', !pre && z.moving); css(e.zona, '--v', (pre ? Math.max(0, 1 - G.t / 24) : z.frac).toFixed(3)); if (this.n % 10 === 0) { const v = G.alive(); if (this.viv !== v) { this.viv = v; e.al.lastChild.innerHTML = `${v}<small>/${G.pl.length}</small>`; } } set(e.kc.lastChild, String(m.kills));
    if (this.msgT > 0 && (this.msgT -= dt) <= 0) cls(e.banner, 'on', false);
    const air = m.alive && m.mode !== 'ground'; cls(e.hud, 'air', air); vis(e.alt, air && m.mode !== 'plane'); vis(e.bDrop, m.alive && m.mode === 'plane' && G.t > .8); if (air && m.mode !== 'plane') { set(e.alt.firstChild, Math.max(0, Math.round(G.B.alt || 0)) + ' m'); set(e.alt.lastChild, m.mode === 'fall' ? 'Guarda giù per scendere più in fretta' : 'Paracadute'); }
    // vignetta del danno e della zona
    this.hurtA = Math.max(0, this.hurtA - dt * 1.3); const low = m.alive ? clamp((45 - m.hp) / 45, 0, 1) : 0; css(e.vig, 'opacity', Math.max(this.hurtA * .8, low * (.55 + .15 * Math.sin(G.t * 5))).toFixed(2)); const out = m.alive && m.mode === 'ground' && G.t > 24 && Math.hypot(m.x - z.x, m.z - z.z) > z.r; css(e.gas, 'opacity', out ? '1' : '0'); if (out && !this.gasOn) this.msg('Sei fuori dalla zona', 'Corri verso il cerchio bianco', 3); this.gasOn = out;
    for (const d of e.dirs.children) d.style.transform = `rotate(${(-(d._yaw - (G.camYaw || 0))).toFixed(3)}rad) translateY(${I.touch ? -92 : -130}px)`;
    if (this.hmA > 0) { this.hmA -= dt * (this.hmK ? 1.9 : 3.8); this.hmT += dt; const k = Math.max(0, this.hmA), s = this.hmS * (1 + (this.hmK ? 1.3 : .85) * Math.exp(-this.hmT * 26) - .10 * Math.sin(Math.min(1, this.hmT * 9) * 3.14)); e.hm.style.opacity = Math.min(1, k * 2.4).toFixed(2); e.hm.style.transform = `scale(${s.toFixed(3)})`; if (this.hmK) { const q = Math.min(1, this.hmT * 3.2), b = e.hm.lastElementChild.style; b.transform = `scale(${(.35 + (1 - (1 - q) ** 3) * 1.25).toFixed(3)})`; b.opacity = (1 - q).toFixed(2); } }
    if (this.dnA > 0) { this.dnA -= dt * .95; this.dnB = Math.max(0, this.dnB - dt * 7); const on = !this.G.opt || this.G.opt.numeri !== false; e.dn.style.opacity = on && this.dnV > 0 ? Math.min(1, this.dnA * 3).toFixed(2) : 0; e.dn.style.transform = `scale(${(1 + this.dnB * .42).toFixed(3)})`; }
    if (!m.alive || air) { cls(e.hud, 'emo', false); vis(e.prompt, false); vis(e.hintC, false); vis(e.prog, false); vis(e.scope, false); vis(e.arco, false); cls(e.cross, 'off', true); return; }
    // vita e piastre
    css(e.hp.firstChild, 'transform', `scaleX(${(m.hp / HP).toFixed(3)})`); css(e.hp.children[1], 'transform', `scaleX(${(m.hp / HP).toFixed(3)})`); cls(e.life, 'low', m.hp < 35); set(e.hpn, String(Math.max(m.hp > 0 ? 1 : 0, Math.round(m.hp)))); for (let i = 0; i < 3; i++) css(e.arm.children[i], '--v', Math.round(clamp((m.ar - i * PLATE) / PLATE, 0, 1) * 100) + '%');
    set(e.bPlate.lastChild, String(m.plates)); cls(e.bPlate, 'low', m.plates > 0 && m.ar <= 100 && G.plT <= 0); cls(e.bPlate, 'zero', !m.plates); cls(e.bCrouch, 'on', I.crouch); cls(e.bCover, 'dentro', !!G.rip); cls(e.bCover, 'si', !!G.copre); if (!I.touch) vis(e.hintC, !!G.copre && !G.rip); cls(e.bAds, 'on', I.ads); cls(e.hud, 'emo', !!m.em); cls(document.body, 'corre', !!m.sprint && !I.crouch);
    // armi
    for (let i = 0; i < 2; i++) { const g = e['g' + i], q = m.w[i]; cls(g, 'on', m.cur === i); const im = g.firstChild; if (q ? im._k !== q.k : im._k) { im._k = q ? q.k : null; if (q) im.src = icons[q.k]; else im.removeAttribute('src'); } css(g, '--r', q ? RARITY[q.r].c : 'transparent'); set(g.lastChild, String(i + 1)); const am = g.children[1]; set(am.firstChild, q ? String(q.n) : ''); set(am.lastChild, q ? '/' + m.ammo[WEAPONS[q.k].ammo] : ''); cls(g, 'low', !!q && q.n <= magSize(q) * .25); }
    const W = m.w[m.cur]; if (W) { set(e.ammo.firstChild, String(W.n)); set(e.ammo.lastChild, String(m.ammo[WEAPONS[W.k].ammo])); cls(e.ammo, 'low', W.n <= magSize(W) * .25); cls(e.bReload, 'low', W.n <= magSize(W) * .25 && m.ammo[WEAPONS[W.k].ammo] > 0); }
    // mirino
    const wp = G.wp, ads = G.adsK, sc = !!G.scoped; vis(e.scope, sc); cls(e.scope, 'medio', !!wp && wp.zoom > 15); vis(e.arco, !!wp && !!wp.nade && !(m.rel > 0) && !(m.sprint && G.runK > .5)); if (wp && wp.nade) this.arco(wp.nade, G); const sp = Math.hypot(m.vx, m.vz); if (wp) { const g = (lerp(wp.hip, wp.ads, ads) + G.bloom + sp * .16) * Math.PI / 360 / Math.tan(G.cam.fov * Math.PI / 360) * innerHeight; css(e.cross, '--g', Math.round(clamp(g + Math.max(0, (G.vm && G.vm.k.z || 0) * 420), 3, 90)) + 'px'); } cls(e.cross, 'su', !!G.suB); css(e.cross, 'opacity', ads > .5 || m.sprint && G.runK > .5 ? '0' : '.92');
    const n = G.near; vis(e.prompt, !!n); if (n) { const p = e.prompt.firstElementChild; css(e.prompt, '--r', RARITY[n.r].c); if (p._k !== n.id) { p._k = n.id; p.querySelector('img').src = icons[n.k]; p.querySelector('b').textContent = WEAPONS[n.k].n; p.querySelector('small').textContent = `${RARITY[n.r].n}, ${WEAPONS[n.k].t.toLowerCase()}`; } }
    const rl = m.rel > 0 && wp, pl = G.plT > 0; vis(e.prog, !!(rl || pl)); if (rl || pl) { set(e.prog.lastChild, pl ? 'Piastra' : 'Ricarica'); css(e.prog.firstChild, '--v', Math.round((pl ? 1 - G.plT / 1.35 : 1 - m.rel / reloadT(W)) * 100) + '%'); }
  }
}
export { PLATE_IC };
