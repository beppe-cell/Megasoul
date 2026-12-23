// Negozio: monete guadagnate giocando, cose comprate, cosa si indossa, e la schermata con la prova dal vivo.
import * as THREE from 'three';
import { DIVISE, VERNICI, VOLTI, CARNE, TESTE, VISI, SCHIENE, CIONDOLI, VELE, PERSONAGGI, base, pulisci, verniceDi, vernice, accessoriPronti, Pendolo, GANCI } from './skin.js';
import { M, weaponMesh, loadWeapon, closeWeapon } from './models.js';
import { makeChute, butta } from './fx.js';
import { WEAPONS, WK } from './weapons.js';
import { damp, clamp } from './soldier.js';
import * as snd from './audio.js';

const $ = (s) => document.querySelector(s), el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
const V = window.ASSET_V || '', REGALO = 500, PREMI = [300, 160, 120, 90, 90, 60, 60, 60];
const RUBRICHE = [['u', 'Personaggi', PERSONAGGI], ['s', 'Divise', DIVISE], ['t', 'Testa', TESTE], ['v', 'Viso', VISI], ['b', 'Schiena', SCHIENE], ['w', 'Armi', VERNICI], ['k', 'Ciondoli', CIONDOLI], ['p', 'Paracadute', VELE]];
// inquadratura per rubrica: altezza che si guarda, quanto deve starci in altezza e in larghezza, giro della figura
const SOLDATO = ['s', 't', 'v', 'b'];   // roba che si vede solo sul soldato
const VISTE = { u: [.93, 2.15, 1.35, .35], s: [.95, 2.1, 1.3, .35], t: [1.66, .95, .8, .35], v: [1.63, .62, .5, .30], b: [1.34, 1.75, 1.2, Math.PI + .55] };
const PELLI = ['#e2b08d', '#c08f6b', '#8a5d43', '#4c3427', '#f0c3a4'];
const AZ = 101 * Math.PI / 180, a = new THREE.Vector3(), up = new THREE.Vector3(), dn = new THREE.Vector3(), box = new THREE.Box3();
const fascia = (p) => p >= 1800 ? 'r4' : p >= 1000 ? 'r3' : p >= 500 ? 'r2' : p > 0 ? 'r1' : 'r0';

export class Negozio {
  constructor(store) {
    const d = store.get('negozio', null) || {}; this.store = store; this.m = Number.isFinite(d.m) ? Math.max(0, d.m | 0) : REGALO; this.o = new Set(Array.isArray(d.o) ? d.o.filter((x) => typeof x === 'string') : []); this.e = pulisci(d.e); this.nuovo = !d.e; this.salva(); this.on = false; this.q = 'u'; this.arma = 'falco'; this.yaw = 0; this.ruota = 0;
  }
  salva() { this.store.set('negozio', { m: this.m, o: [...this.o], e: this.e }); for (const x of document.querySelectorAll('.monete b')) x.textContent = this.m.toLocaleString('it'); }
  mio(q, id) { const l = RUBRICHE.find((r) => r[0] === q)[2]; return !l[id].p || this.o.has(q + ':' + id); }
  // premio di fine partita: una volta sola per partita
  paga(G, posto) {
    if (G.premio) return G.premio; const m = G.me, v = [['posto', PREMI[posto - 1] ?? 25], ['eliminati', m.kills * 40], ['danni', Math.round((m.dmgOut || 0) / 10)], ['tempo', Math.round(Math.max(0, m.deadT || G.t) / 5)]].filter((x) => x[1] > 0); const tot = v.reduce((s, x) => s + x[1], 0); this.m += tot; this.salva(); return G.premio = { tot, v };
  }

  // --- schermata
  apri(stage) {
    this.st = stage; this.on = true; this.prova = null; this.yaw = 0; this.ruota = 0; this.fatto = false; accessoriPronti().catch(() => {}); if (!this.fatta) { this.fatta = true; this.costruisci(); } this.vai(this.q);
  }
  chiudi() { if (!this.on) return; this.on = false; this.viaArma(); this.viaVela(); this.st.cam.clearViewOffset(); this.st.bg.s.vesti(this.e); this.st.bg.s.root.visible = true; }
  costruisci() {
    const t = $('#shTab'); for (const [q, n] of RUBRICHE) { const b = el('button', '', n); b.dataset.q = q; b.onclick = () => this.vai(q); t.append(b); }
    $('#shDo').onclick = () => this.fai(); $('#shAll').onclick = () => { this.e.w = { '*': this.id }; this.salva(); this.st.bg.s.vesti(this.e); this.elenco(); };
    const z = $('#shVista'); let x = null; z.addEventListener('pointerdown', (e) => { x = e.clientX; try { z.setPointerCapture(e.pointerId); } catch (_) { /* puntatore gia' andato */ } }); z.addEventListener('pointermove', (e) => { if (x === null) return; this.ruota += (e.clientX - x) * .011; x = e.clientX; this.tocco = 2.5; }); for (const n of ['pointerup', 'pointercancel']) z.addEventListener(n, () => { x = null; });
  }
  vai(q) { if (q !== this.q) { this.yaw += this.ruota; this.ruota = 0; } this.q = q; for (const b of $('#shTab').children) { const k = b.dataset.q === q; b.classList.toggle('on', k); if (k) b.scrollIntoView({ block: 'nearest', inline: 'center' }); } this.id = this.messo(); this.prova = null; this.sotto(); this.elenco(true); this.mostra(); }
  lista() { return RUBRICHE.find((r) => r[0] === this.q)[2]; }
  // con un personaggio intero addosso la roba del soldato e' tua ma non in uso
  attivo() { return SOLDATO.includes(this.q) && this.e.u !== 'soldato' ? null : this.messo(); }
  messo() { return this.q === 'w' ? verniceDi(this.e, this.arma) : this.e[this.q]; }
  // seconda riga: arma da verniciare, oppure volto e carnagione
  sotto() {
    const s = $('#shSub'); s.textContent = ''; s.hidden = !['w', 'k', 'v'].includes(this.q);
    if (this.q === 'v') {
      for (const k in VOLTI) { const b = el('button', this.e.f === k ? 'on' : '', VOLTI[k].n); b.onclick = () => { this.e.f = k; if (VOLTI[k].m && VISI[this.e.v].nudo) this.e.v = 'niente'; this.scopri(); this.salva(); this.vai('v'); }; s.append(b); }
      for (let i = 0; i < CARNE; i++) { const b = el('button', 'pelle' + (this.e.c === i ? ' on' : '')); b.style.setProperty('--c', PELLI[i]); b.setAttribute('aria-label', 'Carnagione ' + (i + 1)); b.onclick = () => { this.e.c = i; this.salva(); this.vai('v'); }; s.append(b); }
    } else if (!s.hidden) for (const k of WK) { const b = el('button', 'arma' + (k === this.arma ? ' on' : '')), i = el('img'); i.src = `assets/ui/armi/${k}.webp${V}`; i.alt = WEAPONS[k].n; b.append(i); b.onclick = () => { this.arma = k; for (const x of s.children) x.classList.toggle('on', x === b); if (this.q === 'w') { this.id = this.messo(); this.elenco(true); } this.mostra(); }; s.append(b); if (k === this.arma) requestAnimationFrame(() => b.scrollIntoView({ block: 'nearest', inline: 'center' })); }
  }
  elenco(su) {
    const g = $('#shG'), l = this.lista(), in_ = this.attivo(), y = g.scrollTop; g.textContent = '';
    for (const k in l) {
      const b = el('button', `voce ${fascia(l[k].p)}`), i = el('img'), mio = this.mio(this.q, k); if (this.q === 'k' && k === 'niente') i.style.visibility = 'hidden'; else i.src = `assets/ui/skin/ico/${this.q}-${k}.webp${V}`; i.alt = ''; i.loading = 'lazy'; b.classList.toggle('on', k === this.id); b.classList.toggle('ha', mio);
      b.append(i, el('b', '', l[k].n), el('small', k === in_ ? 'uso' : mio ? '' : 'costo', k === in_ ? 'In uso' : mio ? 'Tuo' : l[k].p.toLocaleString('it'))); b.onclick = () => { this.id = k; for (const x of g.children) x.classList.toggle('on', x === b); this.barra(); this.mostra(); }; g.append(b);
    }
    if (su) { const o = g.querySelector('.on'); g.scrollTop = 0; if (o) o.scrollIntoView({ block: 'nearest' }); } else g.scrollTop = y; this.barra();
  }
  barra() {
    const v = this.lista()[this.id], mio = this.mio(this.q, this.id), uso = this.attivo() === this.id, b = $('#shDo'), manca = v.p - this.m; $('#shN').textContent = v.n;
    $('#shP').textContent = mio ? (this.q === 'w' ? `su ${WEAPONS[this.arma].n}` : uso ? 'La indossi adesso' : 'Pronta da indossare') : this.q === 'w' ? 'Vale per tutte le armi' : manca > 0 ? 'Si guadagna giocando' : 'Resta tua per sempre';
    if (this.q !== 'w' && mio) $('#shP').textContent = uso ? 'In uso' : 'È tuo'; b.textContent = uso && mio ? 'In uso' : mio ? 'Usa' : manca > 0 ? `Mancano ${manca.toLocaleString('it')}` : `Compra ${v.p.toLocaleString('it')}`; b.classList.toggle('spento', (uso && mio) || (!mio && manca > 0)); $('#shAll').hidden = this.q !== 'w' || !mio || (WK.every((k) => verniceDi(this.e, k) === this.id));
  }
  fai() {
    const v = this.lista()[this.id]; if (!this.mio(this.q, this.id)) { if (this.m < v.p) { const b = $('#shDo'); b.classList.remove('no'); void b.offsetWidth; b.classList.add('no'); return; } this.m -= v.p; this.o.add(this.q + ':' + this.id); snd.ui.take(); }
    const e = this.e; if (this.q === 'w') e.w[this.arma] = this.id; else e[this.q] = this.id; if (SOLDATO.includes(this.q)) e.u = 'soldato'; if (this.q === 'v' && VISI[this.id].nudo && VOLTI[e.f].m) e.f = 'rasato'; if (this.q === 'v' && this.id !== 'niente') this.scopri(); this.salva(); if (this.q === 'v') this.sotto(); this.elenco(); this.mostra();
  }
  // un casco chiuso nasconde il viso: chi sceglie qualcosa per il viso torna a un copricapo aperto
  scopri() { if (TESTE[this.e.t].tutta) this.e.t = 'berretto'; }

  // --- prova dal vivo
  mostra() {
    const e = this.prova = { ...this.e, w: { ...this.e.w } }; if (this.q === 'w') e.w[this.arma] = this.id; else e[this.q] = this.id; if (SOLDATO.includes(this.q)) e.u = 'soldato'; if (this.q === 'v' && TESTE[e.t].tutta) e.t = 'berretto'; const s = this.st.bg.s; s.vesti(e);
    const w = this.q === 'w' || this.q === 'k'; if (w) this.mettiArma(this.arma, verniceDi(e, this.arma), e.k); else this.viaArma(); if (this.q === 'p') this.mettiVela(this.id); else this.viaVela(); s.root.visible = !w && this.q !== 'p';
  }
  mettiArma(k, v, c) {
    if (this.ak !== k) { this.viaArma(); this.ak = k; loadWeapon(k).then(() => { if (!this.on || this.ak !== k || this.am) return; this.am = weaponMesh(k, false); this.am.position.set(0, -99, 0); this.pe ||= new Pendolo(false); this.st.scene.add(this.am); box.setFromObject(this.am); this.ac = box.getCenter(new THREE.Vector3()).add(new THREE.Vector3(0, 99, 0)); this.al = box.getSize(new THREE.Vector3()); this.dipingi(); }).catch(() => { this.ak = null; }); }
    this.av = v; this.acio = c; this.dipingi();
  }
  dipingi() { if (!this.am) return; vernice(this.am.userData.mats.body, this.av); this.pe.monta(this.acio, this.ak, this.am); }
  viaArma() { const k = this.ak; this.ak = null; if (!this.am) return; this.st.scene.remove(this.am); this.am = null; if (!this.st.vm.cache[k]) closeWeapon(k); }
  mettiVela(id) { if (this.vk === id) return; this.viaVela(); this.vk = id; this.vela = makeChute(VELE[id]); this.vela.scale.setScalar(.34); this.st.scene.add(this.vela); }
  viaVela() { this.vk = null; if (this.vela) { butta(this.vela); this.vela = null; } }

  // un fotogramma: la figura (o l'arma) sta al centro della parte di schermo lasciata libera dal banco
  frame(dt) {
    const { cam, world, bg } = this.st, W = innerWidth, H = innerHeight, r = $('#shBanco').getBoundingClientRect(), por = r.top > H * .15, fw = por ? W : Math.max(80, r.left), fh = por ? Math.max(80, r.top) : H, P = bg.s.root.position, t = performance.now() / 1000, f = 34; this.tocco = Math.max(0, (this.tocco || 0) - dt); let y, hs, ws, g;
    if (this.q === 'w' && this.al) [y, hs, ws, g] = [1.4, this.al.y * 1.5, this.al.z * 1.14, .12]; else if (this.q === 'k' && this.al) [y, hs, ws, g] = [1.4, .20, .26, .45]; else if (this.q === 'p') [y, hs, ws, g] = [1.4, 2.0, 2.25, .3]; else [y, hs, ws, g] = VISTE[this.q] || [1.4, .5, .9, .1];
    const tan = Math.tan(f / 2 * Math.PI / 180), D = Math.max(hs / (2 * tan * fh / H), ws / (2 * tan * fw / H)), k = this.fatto ? 9 : 1e3, giro = g + this.ruota + (this.tocco ? 0 : Math.sin(t * .5) * .10); this.fatto = true; this.d = damp(this.d || D, D, k, dt); this.y = damp(this.y || y, y, k, dt); this.yaw = damp(this.yaw, giro, k, dt);
    const sx = Math.sin(AZ), sz = Math.cos(AZ), Y = P.y + this.y; cam.position.set(P.x - sx * this.d, Y + this.d * .05, P.z - sz * this.d); cam.position.y = Math.max(cam.position.y, world.height(cam.position.x, cam.position.z) + .15); cam.lookAt(P.x, Y, P.z); cam.fov = f; cam.setViewOffset(W, H, W / 2 - fw / 2, H / 2 - fh / 2, W, H); cam.updateMatrixWorld();
    if (bg.s.root.visible) { bg.s.root.rotation.y = AZ + this.yaw; bg.s.update({ v: [0, 0], pitch: 0, ground: 1, ads: false }, dt); bg.s.light(world, P, dt); }
    world.probe(a.set(P.x, P.y + 1.4, P.z), up, dn); const sun = world.sunVis(a), luce = (u) => { u.uUp.value.copy(up).multiplyScalar(1.25); u.uDn.value.copy(dn).multiplyScalar(1.25); u.uSun.value = sun; };
    if (this.am) { const w = this.am, c = this.q === 'k' ? a.fromArray(GANCI[this.ak]).add(up.set(0, -.045, 0)) : a.copy(this.ac); world.probe(dn.set(P.x, P.y + 1.4, P.z), up, dn); w.rotation.y = AZ - Math.PI / 2 + this.yaw; c.applyAxisAngle(THREE.Object3D.DEFAULT_UP, w.rotation.y); w.position.set(P.x, Y, P.z).sub(c); w.updateMatrixWorld(true); this.pe.muovi(dt); for (const m of Object.values(w.userData.mats)) luce(m.uniforms); luce(this.pe.mat.uniforms); }
    if (this.vela) { this.vela.rotation.y = AZ + this.yaw; this.vela.position.set(P.x, Y - 5.0 * .34 + .1, P.z); luce(this.vela.userData.mat.uniforms); }
  }
}
