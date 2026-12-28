// Negozio: monete guadagnate giocando, cose comprate, cosa si indossa, e la schermata con la prova dal vivo.
import * as THREE from 'three';
import { DIVISE, VERNICI, VOLTI, CARNE, TESTE, VISI, SCHIENE, CIONDOLI, VELE, PERSONAGGI, EMOTE, base, pulisci, verniceDi, vernice, accessoriPronti, Pendolo, GANCI, tinta as fascia } from './skin.js';
import { emotePronte, pronta, clipDi, giroDi } from './emote.js';
import { icona } from './ruota.js';
import { M, weaponMesh, loadWeapon, closeWeapon } from './models.js';
import { Palco, TINTE } from './palco.js';
import { makeChute, butta } from './fx.js';
import { WEAPONS, WK } from './weapons.js';
import { damp, clamp } from './soldier.js';
import * as snd from './audio.js';

const $ = (s) => document.querySelector(s), el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const V = window.ASSET_V || '', REGALO = 500, PREMI = [300, 160, 120, 90, 90, 60, 60, 60];
// disegni delle rubriche, su un quadrato di 24
const ICONE = {
  u: '<circle cx="12" cy="7.500" r="4"/><path d="M4 21c0-4.700 3.600-7 8-7s8 2.300 8 7"/>', s: '<path d="M8.500 3.500L3 6.500l2 5.500 2.500-1V20.500h9V11l2.500 1 2-5.500-5.500-3a3.600 3.600 0 0 1-7 0z"/>',
  e: '<circle cx="13.500" cy="4.500" r="2.500"/><path d="M12.800 9l-1.300 6M12.800 9l5-1 1.700-4M12.500 9.300L8.500 11.500 5 9.500M11.500 15l4 2-1 5M11.500 15L9 18.500 5 19"/>',
  t: '<path d="M3.500 14.500a8.500 9 0 0 1 17 0zM2 14.500h20M12 5.500v4M7 15c.300 3.400 2.200 5 5 5s4.700-1.600 5-5"/>', v: '<path d="M3.500 7.500c4-2.200 13-2.200 17 0 0 8-3.300 12.500-8.500 12.500S3.500 15.500 3.500 7.500z"/><path d="M7 11.500c1.200-1 2.600-1 3.500.300M17 11.500c-1.200-1-2.600-1-3.500.300M9.500 16c1.600 1 3.400 1 5 0"/>',
  b: '<path d="M6.500 9.500a5.500 5.500 0 0 1 11 0V20.500h-11zM9.500 4.500V2.500h5v2M9.300 14h5.400v6.500H9.300zM6.500 12.500H4V19h2.500M17.500 12.500H20V19h-2.500"/>', w: '<path d="M2 8h5l1-1.500h5L14 8h8v2.500h-6.500L14 13h-3.500l-1.500 5.500H5L6.500 13 2 13.500zM10.700 13l-.200-2.500"/>',
  k: '<circle cx="12" cy="4.500" r="2.500"/><path d="M12 7v3.500M12 10.500l1.700 3.500 3.900.500-2.900 2.700.800 3.900-3.500-1.900-3.500 1.900.800-3.900-2.900-2.700 3.900-.500z"/>', p: '<path d="M2.500 11.500a9.500 8.500 0 0 1 19 0c-1.600-1.400-3.200-1.400-4.700 0-1.500-1.500-3.200-1.500-4.800 0-1.500-1.500-3.200-1.500-4.800 0-1.500-1.400-3.100-1.400-4.700 0zM2.500 11.500l9.500 10 9.500-10M7.200 11.500l4.800 10 4.800-10"/>',
};
const svg = (d, c) => `<svg class="${c || ''}" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`, MONETA = svg('<circle cx="12" cy="12" r="10"/><path d="M12 6.500l1.700 3.500 3.800.500-2.800 2.700.700 3.800-3.400-1.800-3.400 1.800.700-3.800-2.800-2.700 3.800-.500z"/>', 'mo'), SPUNTA = svg('<path d="M4.500 12.500l5 5 10-11"/>', 'sp');
const GRADI = { r0: 'Base', r1: 'Comune', r2: 'Raro', r3: 'Epico', r4: 'Leggendario' };
const RUBRICHE = [['u', 'Personaggi', PERSONAGGI], ['e', 'Emote', EMOTE], ['s', 'Divise', DIVISE], ['t', 'Testa', TESTE], ['v', 'Viso', VISI], ['b', 'Schiena', SCHIENE], ['w', 'Armi', VERNICI], ['k', 'Ciondoli', CIONDOLI], ['p', 'Paracadute', VELE]];
// inquadratura per rubrica: altezza che si guarda, quanto deve starci in altezza e in larghezza, giro della figura
const SOLDATO = ['s', 't', 'v', 'b'];   // roba che si vede solo sul soldato
const VISTE = { u: [.93, 2.15, 1.35, .35], s: [.95, 2.1, 1.3, .35], t: [1.66, .95, .8, .35], v: [1.63, .62, .5, .30], b: [1.34, 1.75, 1.2, Math.PI + .55] };
const PELLI = ['#e2b08d', '#c08f6b', '#8a5d43', '#4c3427', '#f0c3a4'];
const AZ = 101 * Math.PI / 180, a = new THREE.Vector3(), P = new THREE.Vector3(), SU = new THREE.Vector3(.34, .42, .50), GIU = new THREE.Vector3(.20, .20, .21), box = new THREE.Box3();
export const ritratto = (k) => `assets/ui/skin/ritratti/${k}.webp${V}`;
// colori di una voce: i suoi, se li ha, altrimenti quelli della rarita'
const paio = (v) => v.cl || TINTE[fascia(v.p)], colora = (e, [a, b]) => { e.style.setProperty('--c1', a); e.style.setProperty('--c2', b); };

export class Negozio {
  constructor(store) {
    const d = store.get('negozio', null) || {}; this.store = store; this.m = Number.isFinite(d.m) ? Math.max(0, d.m | 0) : REGALO; this.o = new Set(Array.isArray(d.o) ? d.o.filter((x) => typeof x === 'string') : []); this.e = pulisci(d.e); this.nuovo = !d.e; this.salva(); this.on = false; this.q = 'u'; this.arma = 'falco'; this.posto = 0; this.yaw = 0; this.ruota = 0;
  }
  salva() { this.store.set('negozio', { m: this.m, o: [...this.o], e: this.e }); for (const x of document.querySelectorAll('.monete b')) x.textContent = this.m.toLocaleString('it'); }
  mio(q, id) { const l = RUBRICHE.find((r) => r[0] === q)[2]; return !l[id].p || this.o.has(q + ':' + id); }
  // premio di fine partita: una volta sola per partita
  paga(G, posto) {
    if (G.premio) return G.premio; const m = G.me, v = [['posto', PREMI[posto - 1] ?? 25], ['eliminati', m.kills * 40], ['danni', Math.round((m.dmgOut || 0) / 10)], ['tempo', Math.round(Math.max(0, m.deadT || G.t) / 5)]].filter((x) => x[1] > 0); const tot = v.reduce((s, x) => s + x[1], 0); this.m += tot; this.salva(); return G.premio = { tot, v };
  }

  // --- schermata
  apri(stage) {
    this.st = stage; this.on = true; this.prova = null; this.yaw = 0; this.ruota = 0; this.fatto = false; accessoriPronti().catch(() => {}); emotePronte().then(() => { if (this.q === 'e') this.te = 0; }).catch(() => {}); if (!this.fatta) { this.fatta = true; this.palco = new Palco(); this.costruisci(); }
    const s = stage.bg.s; this.casa = s.root.position.clone(); s.root.position.set(0, 0, 0); this.palco.scena.add(s.root); this.palco.accendi(); this.vai(this.q);
  }
  chiudi() { if (!this.on) return; this.on = false; this.viaArma(); this.viaVela(); snd.ballo('shop', null); this.palco.spegni(); this.st.cam.clearViewOffset(); const s = this.st.bg.s; s.vesti(this.e); s.root.visible = true; s.root.position.copy(this.casa); this.st.scene.add(s.root); }
  costruisci() {
    const t = $('#shTab'); for (const [q, n] of RUBRICHE) { const b = el('button'); b.innerHTML = svg(ICONE[q]) + `<span>${n}</span>`; b.dataset.q = q; b.setAttribute('aria-label', n); b.onclick = () => this.vai(q); t.append(b); }
    $('#shDo').onclick = () => this.fai(); $('#shAll').onclick = () => { this.e.w = { '*': this.id }; this.salva(); this.st.bg.s.vesti(this.e); this.elenco(); };
    const z = $('#shVista'); let x = null; z.addEventListener('pointerdown', (e) => { x = e.clientX; try { z.setPointerCapture(e.pointerId); } catch (_) { /* puntatore gia' andato */ } }); z.addEventListener('pointermove', (e) => { if (x === null) return; this.ruota += (e.clientX - x) * .011; x = e.clientX; this.tocco = 2.5; }); for (const n of ['pointerup', 'pointercancel']) z.addEventListener(n, () => { x = null; });
  }
  vai(q) { if (q !== this.q) { this.yaw += this.ruota; this.ruota = 0; } this.q = q; for (const b of $('#shTab').children) { const k = b.dataset.q === q; b.classList.toggle('on', k); if (k) b.scrollIntoView({ block: 'nearest', inline: 'center' }); } this.id = this.messo(); this.prova = null; $('#shQ').textContent = RUBRICHE.find((r) => r[0] === q)[1]; this.sotto(); this.elenco(true); this.mostra(); }
  lista() { return RUBRICHE.find((r) => r[0] === this.q)[2]; }
  // con un personaggio intero addosso la roba del soldato e' tua ma non in uso
  attivo() { return SOLDATO.includes(this.q) && this.e.u !== 'soldato' ? null : this.messo(); }
  messo() { return this.q === 'e' ? this.e.g[this.posto] || this.e.g.find(Boolean) || 'ciao' : this.q === 'w' ? verniceDi(this.e, this.arma) : this.e[this.q]; }
  // seconda riga: arma da verniciare, oppure volto e carnagione
  sotto() {
    const s = $('#shSub'); s.textContent = ''; s.hidden = !['w', 'k', 'v', 'e'].includes(this.q); s.classList.toggle('posti', this.q === 'e');
    if (this.q === 'e') { this.e.g.forEach((k, i) => { const b = el('button', 'posto' + (i === this.posto ? ' on' : '') + (k ? '' : ' vuoto')); b.setAttribute('aria-label', `Posto ${i + 1} della ruota: ${k ? EMOTE[k].n : 'vuoto'}`); if (k) { const m = el('img'); m.src = icona(k); m.alt = ''; b.append(m); colora(b, paio(EMOTE[k])); } else b.textContent = '+'; b.onclick = () => { this.posto = i; if (k) this.id = k; this.sotto(); this.elenco(true); if (k) this.mostra(); }; s.append(b); }); return; }
    if (this.q === 'v') {
      for (const k in VOLTI) { const b = el('button', this.e.f === k ? 'on' : '', VOLTI[k].n); b.onclick = () => { this.e.f = k; if (VOLTI[k].m && VISI[this.e.v].nudo) this.e.v = 'niente'; this.scopri(); this.salva(); this.vai('v'); }; s.append(b); }
      for (let i = 0; i < CARNE; i++) { const b = el('button', 'pelle' + (this.e.c === i ? ' on' : '')); b.style.setProperty('--c', PELLI[i]); b.setAttribute('aria-label', 'Carnagione ' + (i + 1)); b.onclick = () => { this.e.c = i; this.salva(); this.vai('v'); }; s.append(b); }
    } else if (!s.hidden) for (const k of WK) { const b = el('button', 'arma' + (k === this.arma ? ' on' : '')), i = el('img'); i.src = `assets/ui/armi/${k}.webp${V}`; i.alt = WEAPONS[k].n; b.append(i); b.onclick = () => { this.arma = k; for (const x of s.children) x.classList.toggle('on', x === b); if (this.q === 'w') { this.id = this.messo(); this.elenco(true); } this.mostra(); }; s.append(b); if (k === this.arma) requestAnimationFrame(() => b.scrollIntoView({ block: 'nearest', inline: 'center' })); }
  }
  elenco(su) {
    const g = $('#shG'), l = this.lista(), in_ = this.attivo(), y = g.scrollTop, fig = this.q === 'u'; g.textContent = ''; g.classList.toggle('figure', fig);
    for (const k in l) {
      const b = el('button', `voce ${fascia(l[k].p)}`), i = el('img'), mio = this.mio(this.q, k), uso = this.usa(k, in_), n = el('span', 'nota'); if (this.q === 'k' && k === 'niente') i.style.visibility = 'hidden'; else i.src = fig ? ritratto(k) : `assets/ui/skin/ico/${this.q}-${k}.webp${V}`; i.alt = ''; i.loading = 'lazy'; b.classList.toggle('on', k === this.id); b.classList.toggle('ha', mio); b.classList.toggle('uso', uso); b.classList.toggle('caro', !mio && l[k].p > this.m);
      n.append(el('b', '', l[k].n)); const c = el('small'); if (uso) c.innerHTML = SPUNTA + (this.q === 'e' ? 'Sulla ruota' : 'In uso'); else if (mio) c.textContent = 'Tuo'; else c.innerHTML = MONETA + l[k].p.toLocaleString('it'); n.append(c); const f = el('span', 'foto'); f.append(i); b.append(f, n); colora(b, paio(l[k]));
      b.onclick = () => { if (this.id === k) return; this.id = k; for (const x of g.children) x.classList.toggle('on', x === b); this.barra(); this.mostra(); }; g.append(b);
    }
    if (su) { const o = g.querySelector('.on'); g.scrollTop = 0; g.classList.remove('entra'); void g.offsetWidth; g.classList.add('entra'); if (o) o.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } else g.scrollTop = y; this.barra();
  }
  // nome sul palco e tasto: il prezzo che manca riempie il tasto quanto si e' gia' messo da parte
  barra() {
    const v = this.lista()[this.id], mio = this.mio(this.q, this.id), uso = this.usa(this.id, this.attivo()) && mio, b = $('#shDo'), em = this.q === 'e', manca = v.p - this.m, g = fascia(v.p), n = $('#shNome'), w = this.q === 'w';
    if (n.dataset.k !== this.q + this.id) { n.dataset.k = this.q + this.id; n.className = g; n.classList.remove('entra'); void n.offsetWidth; n.classList.add('entra'); } $('#shR').textContent = GRADI[g]; $('#shN').textContent = v.n; { const c = paio(v), h = parseInt(c[0].slice(1), 16), s = $('#shop'); this.palco.tinta(c); colora(s, c); s.style.setProperty('--ct', (h >> 16) * .3 + (h >> 8 & 255) * .59 + (h & 255) * .11 > 128 ? 'var(--nero)' : 'var(--carta)'); }
    $('#shP').textContent = v.t || (w ? mio ? `Su ${WEAPONS[this.arma].n}` : 'Vale per tutte le armi' : mio ? '' : manca > 0 ? 'Le monete si guadagnano giocando' : 'Resta tua per sempre');
    b.className = (uso ? 'fatto' : mio ? 'usa' : manca > 0 ? 'poco' : 'compra'); b.style.setProperty('--k', manca > 0 && !mio ? Math.round(this.m / v.p * 100) + '%' : '100%'); b.innerHTML = uso ? SPUNTA + (em ? 'Sulla ruota' : 'In uso') : mio ? em ? `Al posto ${this.posto + 1}` : 'Usa' : manca > 0 ? `Mancano ${MONETA}${manca.toLocaleString('it')}` : `Compra ${MONETA}${v.p.toLocaleString('it')}`; $('#shAll').hidden = !w || !mio || WK.every((k) => verniceDi(this.e, k) === this.id);
  }
  // un'emote e' in uso se sta in uno qualunque dei sei posti
  usa(k, in_) { return this.q === 'e' ? this.e.g.includes(k) : k === in_; }
  fai() {
    const v = this.lista()[this.id], b = $('#shDo'), prima = this.m; if (!this.mio(this.q, this.id)) { if (this.m < v.p) { b.classList.remove('no'); void b.offsetWidth; b.classList.add('no'); return; } this.m -= v.p; this.o.add(this.q + ':' + this.id); snd.ui.take(); this.palco.festa(); }
    const e = this.e; if (this.q === 'e') { const g = e.g, i = g.indexOf(this.id); if (i >= 0) { this.posto = i; this.sotto(); return; } if (prima !== this.m && g[this.posto] && g.includes('')) this.posto = g.indexOf(''); g[this.posto] = this.id; this.salva(); this.sotto(); this.elenco(); if (prima !== this.m) this.scala(prima); return; } if (this.q === 'w') e.w[this.arma] = this.id; else e[this.q] = this.id; if (SOLDATO.includes(this.q)) e.u = 'soldato'; if (this.q === 'v' && VISI[this.id].nudo && VOLTI[e.f].m) e.f = 'rasato'; if (this.q === 'v' && this.id !== 'niente') this.scopri(); this.salva(); if (this.q === 'v') this.sotto(); this.elenco(); this.mostra(); if (prima !== this.m) this.scala(prima);
  }
  // le monete scendono contando
  scala(da) { const a = this.m, t0 = performance.now(), l = document.querySelectorAll('.monete b'), f = () => { const k = Math.min(1, (performance.now() - t0) / 700), n = Math.round(da + (a - da) * (1 - (1 - k) ** 3)); if (this.m !== a) return; for (const x of l) x.textContent = n.toLocaleString('it'); if (k < 1) requestAnimationFrame(f); }; f(); }
  // un casco chiuso nasconde il viso: chi sceglie qualcosa per il viso torna a un copricapo aperto
  scopri() { if (TESTE[this.e.t].tutta) this.e.t = 'berretto'; }

  // --- prova dal vivo
  mostra() {
    const e = this.prova = { ...this.e, w: { ...this.e.w } }; if (this.q === 'e') { this.te = 0; this.volta = (this.volta || 0) + 1; } else if (this.q === 'w') e.w[this.arma] = this.id; else e[this.q] = this.id; if (SOLDATO.includes(this.q)) e.u = 'soldato'; if (this.q === 'v' && TESTE[e.t].tutta) e.t = 'berretto'; const s = this.st.bg.s; s.vesti(e);
    const w = this.q === 'w' || this.q === 'k'; if (w) this.mettiArma(this.arma, verniceDi(e, this.arma), e.k); else this.viaArma(); if (this.q === 'p') this.mettiVela(this.id); else this.viaVela(); s.root.visible = !w && this.q !== 'p';
  }
  mettiArma(k, v, c) {
    if (this.ak !== k) { this.viaArma(); this.ak = k; loadWeapon(k).then(() => { if (!this.on || this.ak !== k || this.am) return; this.am = weaponMesh(k, false); this.am.position.set(0, -99, 0); this.pe ||= new Pendolo(false); this.palco.scena.add(this.am); box.setFromObject(this.am); this.ac = box.getCenter(new THREE.Vector3()).add(new THREE.Vector3(0, 99, 0)); this.al = box.getSize(new THREE.Vector3()); this.dipingi(); }).catch(() => { this.ak = null; }); }
    this.av = v; this.acio = c; this.dipingi();
  }
  dipingi() { if (!this.am) return; vernice(this.am.userData.mats.body, this.av); this.pe.monta(this.acio, this.ak, this.am); }
  viaArma() { const k = this.ak; this.ak = null; if (!this.am) return; this.palco.scena.remove(this.am); this.am = null; if (!this.st.vm.cache[k]) closeWeapon(k); }
  mettiVela(id) { if (this.vk === id) return; this.viaVela(); this.vk = id; this.vela = makeChute(VELE[id]); this.vela.scale.setScalar(.34); this.palco.scena.add(this.vela); }
  viaVela() { this.vk = null; if (this.vela) { butta(this.vela); this.vela = null; } }

  // emote in prova: quelle a ciclo vanno di continuo, le altre si ripetono dopo una pausa. Torna il nome, o niente nella pausa
  ballo(dt) {
    const k = this.id; if (this.q !== 'e' || !pronta(k)) { snd.ballo('shop', null); return null; } const T = giroDi(k), l = clipDi(k).l; this.te += dt; if (!l && this.te > T + 1.3) { this.te = 0; this.volta++; }
    const on = l || this.te < T + .15; if (on || this.te < T + 1) snd.ballo('shop', { id: EMOTE[k].m, giro: T, volta: this.volta, t: this.te, g: .8 }); return on ? k : null;
  }

  // un fotogramma: la figura (o l'arma) sta al centro della parte di schermo lasciata libera dal banco
  frame(dt) {
    const { cam, bg } = this.st, W = innerWidth, H = innerHeight, r = $('#shVista').getBoundingClientRect(), fw = Math.max(60, r.width), fh = Math.max(60, r.height), t = performance.now() / 1000, f = 30, pieno = this.q === 'u' || this.q === 's'; this.tocco = Math.max(0, (this.tocco || 0) - dt); const em = this.ballo(dt); this.palco.larga(this.q === 'e' ? Math.max(1, ((EMOTE[this.id].r || .55) + .12) / .66) : 1, dt); let y, hs, ws, g;
    if (this.q === 'w' && this.al) [y, hs, ws, g] = [1.4, this.al.y * 1.5, this.al.z * 1.14, .12]; else if (this.q === 'k' && this.al) [y, hs, ws, g] = [1.4, .20, .26, .45]; else if (this.q === 'p') [y, hs, ws, g] = [1.4, 2.0, 2.25, .3]; else if (this.q === 'e') { const v = EMOTE[this.id], h = v.h ? v.h + .15 : v.terra ? 1.45 : 2.25 + (v.su || 0) * .3; [y, hs, ws, g] = [h / 2 - .16, h, 2 * (v.r || .6) + .35, v.terra && v.r > .8 ? 1.05 : .30]; } else [y, hs, ws, g] = VISTE[this.q] || [1.4, .5, .9, .1];
    const tan = Math.tan(f / 2 * Math.PI / 180), D = Math.max(hs / (2 * tan * fh / H), ws / (2 * tan * fw / H)), k = this.fatto ? 9 : 1e3, giro = g + this.ruota + (this.tocco ? 0 : Math.sin(t * .5) * .10); this.fatto = true; this.d = damp(this.d || D, D, k, dt); this.y = damp(this.y || y, y, k, dt); this.yaw = damp(this.yaw, giro, k, dt);
    P.set(0, this.y, 0); cam.position.set(-Math.sin(AZ) * this.d, this.y + this.d * (pieno ? .10 : .05), -Math.cos(AZ) * this.d); cam.lookAt(P); cam.fov = f; cam.aspect = W / H;
    // ciondoli: l'arma e' vicinissima e larga quanto lo schermo, quindi scende sotto il titolo e la sua riga
    const pm = H / (2 * tan * this.d), sotto = this.q === 'k' ? Math.max(0, $('#shNome').getBoundingClientRect().bottom + 8 + .078 * pm - r.top - fh / 2) : 0; this.giu = damp(this.giu || 0, sotto, k, dt);
    cam.setViewOffset(W, H, W / 2 - r.left - fw / 2, H / 2 - r.top - fh / 2 - this.giu, W, H); cam.updateMatrixWorld();
    if (bg.s.root.visible) { bg.s.root.rotation.y = AZ + this.yaw; bg.s.update({ v: [0, 0], pitch: 0, ground: 1, ads: false, emote: em, volta: this.volta }, dt); bg.s.posa(SU, GIU, 1); }
    const luce = (u) => { u.uUp.value.copy(SU); u.uDn.value.copy(GIU); u.uSun.value = 1; };
    if (this.am) { const w = this.am, c = this.q === 'k' ? a.fromArray(GANCI[this.ak]) : a.copy(this.ac); if (this.q === 'k') c.y -= .045; w.rotation.y = AZ - Math.PI / 2 + this.yaw; c.applyAxisAngle(THREE.Object3D.DEFAULT_UP, w.rotation.y); w.position.copy(P).sub(c); w.updateMatrixWorld(true); this.pe.muovi(dt); for (const m of Object.values(w.userData.mats)) luce(m.uniforms); luce(this.pe.mat.uniforms); }
    if (this.vela) { this.vela.rotation.y = AZ + this.yaw; this.vela.position.set(0, this.y - 5.0 * .34 + .1, 0); luce(this.vela.userData.mat.uniforms); }
    this.palco.frame(cam, P, this.d * tan * Math.min(fh, fw * 1.2) / H, bg.s.root.visible, dt);
  }
}
