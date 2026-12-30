// Avvio: caricamento, menu, stanze, ciclo di disegno, qualita' adattiva.
import * as THREE from 'three';
import { makeRenderer, makeSky, DynShadow, U, SUN_DIR, vento } from './gfx.js';
import { Bagliore } from './bagliore.js';
import { avvia, passo, prova, ridai } from './scalda.js';
import { Sole } from './sole.js';
import { comparse } from './comparse.js';
import { World } from './world.js';
import { loadModels, loadWeapon, fetchAll } from './models.js';
import { Soldier, clamp, damp, lerp } from './soldier.js';
import { initRig } from './pose.js';
import { ViewModel } from './viewmodel.js';
import { FX } from './fx.js';
import { Hud, icons } from './hud.js';
import { conto, controlla, nomeSano } from './conto.js';
import { Game, makeRoster, NP, MODI, ENTRO } from './game.js';
import { Negozio, ritratto } from './negozio.js';
import { Cerchio } from './palco.js';
import { pulisci, PERSONAGGI } from './skin.js';
import { WEAPONS, WK, RARITY } from './weapons.js';
import { I, S as OPT, initInput, resetInput, act } from './input.js';
import { disponi, modifica, permesso } from './touch.js';
import { Ruota } from './ruota.js';
import { UH, emotePronte } from './emote.js';
import { createNet, makeCode } from './net.js';
import { Volti } from './volti.js';
import { Campo } from './campo.js';
import * as snd from './audio.js';

const $ = (s) => document.querySelector(s), Q = new URLSearchParams(location.search);
const store = { get(k, d) { try { const v = localStorage.getItem('uz-' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem('uz-' + k, JSON.stringify(v)); } catch (e) { /* senza memoria va lo stesso */ } } };
// se il guasto viene da una pagina vecchia rimasta in memoria, riparte da sola (index.html, window.nuova) e il messaggio non serve
const err = async (t) => { if (await window.nuova) return; const e = $('#err'); e.textContent = t + ' Tocca qui per riprovare.'; e.hidden = false; e.onclick = () => window.rifai(); }; addEventListener('error', (e) => { if (!document.body.classList.contains('ready')) err('Qualcosa non va: ' + (e.message || 'caricamento interrotto') + '.'); }); addEventListener('unhandledrejection', (e) => { console.error(e.reason); if (!document.body.classList.contains('ready')) err(`Caricamento interrotto (${String(e.reason?.message || e.reason).slice(0, 90)}).`); });
$('#ver').textContent = window.VER || '';

const mobile = matchMedia('(pointer: coarse)').matches, opt = { q: mobile ? 1 : 2, vibra: true, numeri: true, vol: .8, aperta: true, ...store.get('opt', {}) }; Object.assign(OPT, store.get('ctl', {}));
const QL = [{ n: 'Bassa', aa: false, normals: false, tex: 512, sky: 512, aniso: 2, detail: 36, lod: 23, px: 1, sh: false, erba: [13, .30], cose: [3, 13, 3, 14] }, { n: 'Media', aa: true, normals: true, tex: 1024, sky: 1024, aniso: 4, detail: 58, lod: 36, px: 1.6, sh: true, erba: [22, .62], cose: [7, 23, 6, 32], alone: true, passi: 16, campo: [48, 1.2] }, { n: 'Alta', aa: true, normals: true, tex: 1024, aniso: 8, detail: 90, lod: 54, px: 2, sh: true, erba: [32, 1], cose: [10, 34, 9, 50], alone: true, passi: 28, campo: [76, 1], rilievo: true }];
const shop = new Negozio(store), q = { ...QL[clamp((Q.has('q') ? Q.get('q') : opt.q) | 0, 0, 2)] }; if (Q.has('px')) q.px = +Q.get('px');

const cv = $('#view'), R = makeRenderer(cv, q), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(70, 1, .08, 1900); const world = new World(q), shadow = q.sh ? new DynShadow(R) : null, alone = q.alone ? new Bagliore(R, q.aa ? 4 : 0) : null; if (alone) U.uAl.value = 1; let scale = 1, G = null, hud, vm, fx, net = null, room = null, last = 0, state = 'load', bg = null, sez = 'load', ruota = null; const cer = new Cerchio(R);
// la tela ha i punti veri dello schermo (fino a 2,6 milioni), il mondo se ne disegna di meno: li raccorda la chiusura di js/bagliore.js
const TELA = Q.has('tela') ? +Q.get('tela') : Q.has('px') ? 0 : 3;
function size() { const w = innerWidth, h = innerHeight; const v = devicePixelRatio || 1, d = Math.min(v, q.px); R.setPixelRatio(alone ? Math.max(d, Math.min(v, TELA, Math.sqrt(2.6e6 / (w * h)))) : d * scale); R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); punti(); }
// punti disegnati: con l'alone cambia solo quanto si usa dei bersagli, senza rifarli
function punti() { const d = Math.min(devicePixelRatio || 1, q.px); if (alone) alone.size(innerWidth * d, innerHeight * d, scale); UH.value = (alone ? alone.alto : R.domElement.height) * .5; if (fx) fx.pm.material.uniforms.uH.value = UH.value; }
const riposa = () => { if (state === 'menu' && !shop.on) cer.va($('#' + sez)); else if (G) centra(); }; addEventListener('resize', () => { size(); riposa(); }); size();

// una schermata alla volta; fuori dalla partita il cerchio corre al posto che la schermata gli da'
const show = (id, s = .75, da) => { sez = id; for (const x of document.querySelectorAll('section')) if (x.id !== 'load') x.classList.toggle('on', x.id === id); document.body.classList.toggle('fermo', !!id); if (id && id !== 'shop' && !G) cer.va($('#' + id), s, da); centra(); };
// a partita ferma l'inquadratura si sposta al centro del foro
function centra() { if (!vm) return; const q = G && sez && $('#' + sez).querySelector('.zc').getBoundingClientRect(), W = innerWidth, H = innerHeight; for (const c of [cam, vm.cam]) if (q && q.width) c.setViewOffset(W, H, W / 2 - q.left - q.width / 2, H / 2 - q.top - q.height / 2, W, H); else c.clearViewOffset(); }
// la partita si apre dal cerchio del menu
function iride() { const e = $('#iride'), k = cer.k; if (matchMedia('(prefers-reduced-motion:reduce)').matches) return; e.style.setProperty('--x', k.x + 'px'); e.style.setProperty('--y', k.y + 'px'); e.style.setProperty('--foro', k.z + 'px'); e.style.setProperty('--arancio', `rgb(${cer.u.uC.value.toArray().map((v) => Math.round(v * 255))})`); e.hidden = false; void e.offsetWidth; clearTimeout(iride.t); iride.t = setTimeout(() => { e.style.setProperty('--foro', Math.hypot(innerWidth, innerHeight) + 'px'); iride.t = setTimeout(() => { e.hidden = true; }, 760); }, 40); }
const playing = () => state === 'game' && !document.querySelector('section.on:not(#load)');

(async () => {
  const TOT = 29.4e6; let got = 0; const segna = (p) => { $('#load').style.setProperty('--p', p); for (const e of document.querySelectorAll('.lperc')) e.textContent = Math.round(p * 100); }, dico = (t) => { for (const e of document.querySelectorAll('.lmsg')) e.textContent = t; }, pr = (n) => { got += n; segna(Math.min(.96, got / TOT)); }; const car = document.fonts ? document.fonts.load('italic 800 60px "Barlow C"').catch(() => {}) : 0;
  let wg = 0; await Promise.all([world.load(R, (n) => { pr(n - wg); wg = n; }), loadModels(pr)]); dico('Accendo le luci'); await new Promise((r) => setTimeout(r, 20));
  initRig(); scene.add(world.group); world.lightPlants(); const cielo = makeSky(R, q.sky); scene.add(cielo); vm = new ViewModel(); fx = new FX(scene, world); const im = new Image(); im.src = 'assets/ui/map.webp' + (window.ASSET_V || ''); await im.decode().catch(() => {}); hud = new Hud(await createImageBitmap(im).catch(() => im), world.half); hud.show = show; hud.dopo = dopo; hud.paga = (g, posto) => shop.paga(g, posto); hud.pads = world.man.pads; for (const k of WK) icons[k] = `assets/ui/armi/${k}.webp${window.ASSET_V || ''}`; size(); menuScene(); avvia(R);
  // prova generale: tutto cio' che comparira' in partita si disegna una volta adesso, dietro la schermata di caricamento
  const via = comparse(scene, vm, fx, world); cam.position.set(97, world.height(97, -66) + 1.6, -66); cam.lookAt(sv.copy(SUN_DIR).multiplyScalar(500).add(cam.position)); cam.updateMatrixWorld();
  if (alone) { alone.sole = new Sole(world, q.passi); alone.sole.mappa(R); if (q.campo && world.prato) world.campo = new Campo(world, q, world.suolo, alone.sole.ingombri.texture, world.prato.pie); }
  await prova(R, [[scene, cam], [vm.scene, vm.cam]], alone && alone.rt, () => { if (shadow) shadow.render(R, scene, cam.position); if (alone) alone.apri(); R.clear(); R.render(scene, cam); R.render(vm.scene, vm.cam); if (alone) { alone.chiudi(cam); alone.apri(); R.clear(); alone.chiudi(cam, true); } }).catch((e) => console.warn(e)); via(); U.uShadowOn.value = 0; scene.updateMatrixWorld(true); scene.matrixAutoUpdate = scene.matrixWorldAutoUpdate = world.group.matrixWorldAutoUpdate = false; cv.addEventListener('webglcontextrestored', () => { ridai(); cielo.userData.rifai(); if (alone) alone.sole.mappa(R); });
  ruota = new Ruota({ lista: () => shop.e.g, si: (k) => act('e:' + k), nota: (t) => hud.note(t) }); ui(); initInput({ playing, store, ruota, balla: () => !!G && G.me.alive && !G.me.ko && G.me.mode === 'ground' && !G.over, arma: () => G && G.wp, lock: () => cv.requestPointerLock && cv.requestPointerLock() }); await car; state = 'menu'; segna(1); dico(''); $('#load').style.pointerEvents = 'none'; show('menu', 0); document.body.classList.add('ready'); setTimeout(() => $('#load').classList.add('out'), 420); setTimeout(() => $('#load').classList.remove('on'), 1000); setTimeout(() => world.preparaStrade(), 300); setTimeout(() => fetchAll().then(() => emotePronte()).catch(() => {}), 600);
  const c = (Q.get('s') || '').toUpperCase(), invito = () => { if (c.length === 5) { $('#code').value = c; stanza(c); } }; if (store.get('acc', 0) || Q.has('solo')) invito(); else crea(invito); if (Q.has('coop')) modo = 'coop'; if (Q.has('solo')) solo(); Object.assign(window, { __uz: { get G() { return G; }, get net() { return net; }, get stanza() { return room; }, get piazza() { return piazza; }, solo, world, cam, R, vm, fx, hud, alone, scala: (v) => { scale = v; punti(); }, U, THREE, I, OPT, act, scene, info: () => R.info.render } }); requestAnimationFrame(loop);
})();

// --- sfondo del menu: l'acquedotto, un soldato in primo piano
function menuScene() { if (!bg) { bg = { s: new Soldier({ e: shop.e }), t: 0 }; bg.s.setWeapon('falco'); bg.s.root.position.set(97, world.height(97, -66), -66); } scene.add(bg.s.root); bg.s.root.visible = true; bg.t = 0; U.uZone.value.w = 0; U.uShadowOn.value = 0; vm.set(null); }
// il soldato sta al centro del cerchio e la testa esce dal bordo: dal raggio si ricava quanto stringere l'inquadratura
const MEZZA = .56, CUORE = 1.27, DIST = 2.3, guarda = new THREE.Vector3();
function menuFrame(dt) {
  cer.passo(dt); const b = bg, p = b.s.root.position, W = innerWidth, H = innerHeight, k = cer.k; b.t += dt; U.uTime.value += dt; const B = 1.62 + Math.sin(b.t * .13) * .05;
  b.s.root.rotation.y = B + .34 + Math.sin(b.t * .25) * .05; b.s.update({ v: [0, 0], pitch: Math.sin(b.t * .4) * .03, ground: 1, ads: (b.t % 13) > 9 }, dt); b.s.light(world, p, dt);
  guarda.set(p.x, p.y + CUORE, p.z); cam.position.set(p.x - Math.sin(B) * DIST, 0, p.z - Math.cos(B) * DIST); cam.position.y = Math.max(p.y + 1.16, world.height(cam.position.x, cam.position.z) + .4); cam.lookAt(guarda); cam.fov = 2 * Math.atan(MEZZA * H / 2 / Math.max(3, k.z) / DIST) * 180 / Math.PI; cam.aspect = W / H; cam.setViewOffset(W, H, W / 2 - k.x, H / 2 - k.y, W, H); cam.updateMatrixWorld();
}

// --- ciclo
const sv = new THREE.Vector3();
function loop(t) {
  requestAnimationFrame(loop); const ms = t - last, dt = Math.min(.05, ms / 1000 || .016); last = t; if (document.hidden && !Q.has('bgrun')) return; frame(dt); if (state === 'game' && !Q.has('px') && ms < 250) adatta(ms); else nt = 0;
}
// Qualita' adattiva: se il telefono non regge i 50 fotogrammi si disegnano meno punti, poi si torna su. Conta il fotogramma di mezzo su novanta, cosi' un singolo
// intoppo non sfoca niente; se con meno punti non si guadagna (telefono in risparmio energetico, fermo a 30) si rimettono tutti e si aspetta, ogni volta di piu'.
// Quando salire fa perdere fotogrammi si torna alla misura buona e ci si resta un minuto, poi due, poi quattro: niente su e giu' continuo.
const tempi = new Float32Array(90), ord = new Float32Array(90); let nt = 0, bene = 0, prima = null, buona = 0, pausa = 0, attesa = 20, tetto = 1, sosta = 0, riposo = 40;
function adatta(ms) {
  tempi[nt++] = ms; if (nt < 90) return; nt = 0; ord.set(tempi); const m = ord.sort()[45], o = scale; if (sosta > 0 && !--sosta) tetto = 1; if (pausa > 0) { pausa--; return; }
  if (m > 20.8) {
    bene = 0; prima ||= { s: scale, m, n: 0 };
    if (prima.n >= 2 && m > prima.m * .93) { scale = prima.s; prima = null; pausa = attesa; attesa = Math.min(600, attesa * 3); }
    else if (buona && buona < scale) { scale = tetto = buona; buona = 0; sosta = riposo; riposo = Math.min(600, riposo * 2); }
    else if (scale > .55) { prima.n++; buona = 0; scale = Math.max(.55, scale * (m > 31 ? .8 : .9)); }
  } else { prima = null; if (m < 17.6) { if (buona !== scale) store.set('ris', [opt.q, buona = scale]); if (scale < tetto && ++bene > 3) { bene = 0; scale = Math.min(tetto, scale * 1.06); } } }
  if (o !== scale) { world.campoK = clamp(.5 + (scale - .55) / .7, .5, 1); if (alone) punti(); else size(); }
}
function frame(dt) {
  passo();
  if (!G && shop.on) { shop.frame(dt); R.info.reset(); if (alone) alone.apri(); R.clear(); R.render(shop.palco.scena, cam); if (alone) alone.chiudi(cam); return; }
  if (G) { G.update(dt); hud.update(dt); } else if (bg) { menuFrame(dt); if (sez === 'room') volti.passo(dt); } vento(U.uTime.value); cam.updateMatrixWorld(); world.cull(cam, clamp(70 / cam.fov, .8, 3.2), G && G.me.alive && G.me.mode === 'ground' ? G.B.p : null); R.info.reset(); scene.updateMatrixWorld();
  if (shadow) { let on = !G; if (G) for (const p of G.pl) if (p.sol.root.visible && p.sol.root.position.distanceToSquared(cam.position) < 900) { on = true; break; } if (on) { cam.getWorldDirection(sv).setY(0).normalize().multiplyScalar(G ? 12 : 2).add(cam.position); sv.y = Math.max(world.height(sv.x, sv.z), cam.position.y - 6); shadow.render(R, scene, sv); } else U.uShadowOn.value = 0; }
  if (alone) alone.apri(); R.setClearColor(0x9fb4c4, 1); R.clear(); if (!G && bg) cer.disegna(scene, cam, bg.s.root, alone); else R.render(scene, cam); if (G && G.me.alive && !G.me.ko && G.me.mode === 'ground' && vm.w && !G.scoped && !G.terza) { if (alone) alone.davanti(true); else R.clearDepth(); R.render(vm.scene, vm.cam); if (alone) alone.davanti(false); } if (alone) { tinta(dt); alone.chiudi(cam, !!G); }
}
// colori: in partita la correzione, che si spegne verso il grigio fuori dalla zona, feriti a terra o con poca vita. Menu e negozio restano com'erano
function tinta(dt) {
  const m = G && G.me, z = G && G.z, su = m && m.alive && m.mode === 'ground', fuori = su && G.t > 24 && Math.hypot(m.x - z.x, m.z - z.z) > z.r, a = !su ? 0 : m.ko ? .75 : Math.max(fuori ? .55 : 0, clamp((40 - m.hp) / 40, 0, 1) * .7), u = alone.fine.uniforms.uCol.value; u.x = G ? 1 : 0; u.y = damp(u.y, G ? a : 0, 3, dt);
}
window.__frame = frame;

// --- partita
function begin(o) { iride(); if (bg) scene.remove(bg.s.root); cam.clearViewOffset(); document.body.classList.add('gioco'); resetInput(); if (G) G.dispose(); vm.set(null); vm.vesti(shop.e); state = 'game'; volti.chiudi(); show(null); { const r = store.get('ris', 0); if (r && r[0] === opt.q && !Q.has('px')) { scale = clamp(r[1], .55, 1); size(); } prima = null; nt = 0; } loadWeapon('vespa').catch(() => {}); G = new Game({ nomeDi: (id) => room && room.pl.has(id) ? room.pl.get(id).name : null, w: world, scene, cam, vm, fx, hud, opt, ...o }); snd.unlock(); if (!I.touch) { try { const p = cv.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* serve un clic */ } } if (I.touch && document.documentElement.requestFullscreen && !Q.has('nofs')) document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(() => {}); }
// si smonta la partita e si torna alle schermate
function smonta() { if (G) { if (G.coop && !G.premio && !G.me.alive) shop.paga(G, G.squadre(G.me.sq) + 1); G.dispose(); G = null; } hud.stop(); resetInput(); ruota.chiudi(); if (document.pointerLockElement) document.exitPointerLock(); state = 'menu'; scale = 1; size(); menuScene(); snd.ambient(0, 0, 0); document.body.classList.remove('gioco'); }
function toMenu() { const era = !!G; lascia(); store.set('ult', null); smonta(); $('#mRie').hidden = true; show('menu', era ? .9 : .75, era ? Math.hypot(innerWidth, innerHeight) : undefined); }
const uid0 = store.get('uid', '') || ((u) => { store.set('uid', u); return u; })([...crypto.getRandomValues(new Uint8Array(12))].map((x) => x.toString(16).padStart(2, '0')).join(''));      // numero a caso, serve a ritrovare il proprio posto. Resta sul telefono: agli altri va un'impronta diversa per ogni stanza, che non permette di riconoscere qualcuno da una all'altra
let sigla = '', biglietto = {}; conto().then((c) => { sigla = c.sigla; });      // biglietto: chiave pubblica e firma per la stanza in cui si sta entrando
const firmaPer = (code) => async (id) => { const c = await conto(); sigla = c.sigla; biglietto = { k: c.k, fir: await c.firma(code, id, nick()) }; };
let uid = ''; const impronta = async (code) => { uid = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${uid0}/${code}`)))].slice(0, 12).map((x) => x.toString(16).padStart(2, '0')).join(''); };
let modo = store.get('modo', 'tutti') === 'coop' ? 'coop' : 'tutti', piazza = null; const rete = Q.get('net') || 'ponte';
const nick = () => nomeSano($('#nick').value) || 'Soldato', io = () => ({ uid, name: nick(), e: shop.e, tag: sigla }), seme = () => Q.has('seed') ? +Q.get('seed') : (Math.random() * 1e9) | 0, attendi = (ms) => new Promise((k) => setTimeout(k, ms)), entro = (p, ms) => Promise.race([p, attendi(ms).then(() => { throw new Error('tempo scaduto'); })]);
const niente = () => () => {}, sola = () => ({ id: 'me', solo: true, send() {}, fast() {}, on: niente, onFast: niente, onJoin: niente, onLeave: niente, onErr: niente, peers: () => [], rtt() {}, leave() {} });
function lascia() { room = null; if (piazza) { piazza.leave(); piazza = null; } if (net) { net.leave(); net = null; } }
function solo() { snd.unlock(); lascia(); net = sola(); const seed = seme(); begin({ net, host: true, seed, modo, io: io(), roster: makeRoster([{ ...io(), pid: 'me' }], seed, modo) }); }

// --- lobby. Prima del via ci sono solo persone: i posti liberi restano liberi, e i bot li prendono quando la partita parte. Chi la crea comanda (capo): sceglie la modalita' e preme Gioca; se se ne va, comanda
// il primo dei presenti. L'elenco lo fa lui e lo manda agli altri ('lb') a ogni cambiamento. Resta aperta da una partita all'altra.
// Tutti si presentano con 'hi' e lo rimandano quando qualcosa cambia (entrano in partita, muoiono, tornano): cosi' ognuno sa chi c'e' e chi sta ancora giocando.
const volti = new Volti(R), inGioco = () => !!G && !G.over && G.me.alive && !G.net.solo, ATTESA = 20000, RESPIRO = 12000;      // conto alla rovescia delle partite aperte, da quando si e' in due; chi arriva lascia sempre un po' di tempo agli altri
const lobby = (o) => ({ code: '', capo: null, modo, pl: new Map(), seed: seme(), lista: null, corre: null, fine: 0, nato: performance.now(), ...o }), comando = () => !!room && !!net && room.capo === net.id;
const umani = (r) => { const l = r.pl.size ? [...r.pl.values()] : [{ ...io(), pid: 'io' }]; return l.sort((a, b) => (b.pid === r.capo) - (a.pid === r.capo)); }, altriInGioco = (r) => [...r.pl.values()].filter((p) => p.gioca && !(net && p.pid === net.id));
const sani = (l, n = 1) => Array.isArray(l) && l.length >= n && l.length <= NP && l.every((p) => p && typeof p === 'object' && typeof p.name === 'string') ? l.map((p, i) => ({ pid: typeof p.pid === 'string' ? p.pid : null, uid: p.uid, name: p.name.slice(0, 20), tag: String(p.tag || '').slice(0, 5), bot: p.bot ? 1 : 0, sq: Number.isInteger(p.sq) ? p.sq : i, e: pulisci(p.e), no: !!p.no })) : null;
function saluta(a) { const r = room; if (!r || !net || net.solo) return; const me = r.pl.get(net.id); if (me) Object.assign(me, io(), { gioca: inGioco() }); net.send('hi', { ...io(), ...biglietto, capo: r.capo === net.id, modo: r.modo, gioca: inGioco(), corre: !!G && !G.over, seed: G ? G.seed : 0 }, a); }
// chi comanda rifa' l'elenco e lo manda; gli altri aspettano il suo
function aggiorna(a) {
  const r = room; if (!r) return; const c = comando(); if (c || !r.capo && r.pub) { r.lista = umani(r).slice(0, MODI[r.modo].max).map(({ pid, uid, name, e, tag }, i) => ({ pid, uid, name, e, tag, sq: r.modo === 'coop' ? 0 : i })); r.corre = null; }
  if (c) { const n = r.pl.size, t = performance.now(); if (!r.pub || n < 2 || altriInGioco(r).length) r.fine = 0; else { r.fine ||= t + ATTESA; if (n > (r.eran || 0)) r.fine = Math.max(r.fine, t + RESPIRO); if (n >= MODI[r.modo].max) r.fine = Math.min(r.fine, t + 5000); } r.eran = n; if (!G) net.send('lb', { seed: r.seed, modo: r.modo, pl: r.lista, c: r.fine ? Math.max(1, Math.round(r.fine - t)) : 0 }, a); } if (r.offri) r.offri(); disegna();
}
function eleggi(r, via) { const l = [...r.pl.keys()].filter((id) => id !== via).sort(); r.capo = l[0] || null; r.fine = 0; if (net && r.capo === net.id) { r.lista = null; saluta(); aggiorna(); if (r.pub && !piazza) apri(r); } }
function collega(r, N) {
  r.pl.set(N.id, { ...io(), pid: N.id }); const mio = () => room === r && net === N, qui = () => mio() && !G; r.nato = performance.now();
  N.onJoin((id) => { if (mio()) saluta(id); }); N.onLeave((id) => { if (!mio()) return; r.pl.delete(id); if (r.capo === id) eleggi(r); aggiorna(); });
  N.onErr((c) => { if (mio() && r.pl.size < 2) { r.guasto = c || 'errore'; disegna(); } });
  N.on('hi', (m, da) => {
    if (!mio() || !m || typeof m !== 'object' || r.pl.size >= NP && !r.pl.has(da)) return; r.guasto = null; const n = { pid: da, uid: String(m.uid || '').slice(0, 40), name: nomeSano(m.name) || 'Soldato', k: m.k, fir: m.fir, tag: '', e: pulisci(m.e), gioca: !!m.gioca }, v = r.pl.get(da), noto = !!v && v.k === n.k && v.fir === n.fir && (v.detto || v.name) === n.name; if (noto) { n.tag = v.tag; n.detto = v.detto; n.name = v.name; } const uguale = v && v.name === n.name && v.gioca === n.gioca && JSON.stringify(v.e) === JSON.stringify(n.e); r.pl.set(da, n);
    if (!noto) controlla(m.k, m.fir, r.code, da, n.name).then((t) => { const p = r.pl.get(da); if (!p || p.fir !== m.fir) return; p.tag = t; if (!t) { p.detto = p.name; p.name = 'Sconosciuto'; } if (mio() && !G) aggiorna(); });      // firma sbagliata: niente nome
    if (m.capo && r.capo !== da) { if (r.capo !== N.id) r.capo = da; else if (da < N.id) { r.capo = da; saluta(); } } if (r.capo === da && MODI[m.modo]) r.modo = m.modo;
    // si torna da una chiusura: il posto si chiede subito. Se no la partita in corso si guarda e si entra col tasto
    if (m.corre && !G && r.uscita !== m.seed && (r.rientro || r.vuole) && !(performance.now() < r.chT)) { r.chT = performance.now() + 1500; N.send('ra', io()); } if (!m.corre && r.corre && !altriInGioco(r).length) r.corre = null;
    if (G && G.net === N && G.host && !G.over && !G.pl.some((p) => p.pid === da)) N.send('lb', { corre: 1, seed: G.seed, modo: G.modo, posto: !!G.libero(), pl: G.pl.map((p) => ({ pid: p.pid, name: p.name, tag: (r.pl.get(p.pid) || {}).tag, bot: p.bot ? 1 : 0, sq: p.sq, e: p.e, no: p.alive ? 0 : 1 })) }, da);
    if (!G) { if (uguale) disegna(); else aggiorna(); if (comando() && uguale) aggiorna(da); }
  });
  N.on('lb', (m, da) => {
    if (!qui() || !m || !MODI[m.modo]) return; const l = (sani(m.pl) || []).filter((p) => p.pid); for (const p of l) { const v = r.pl.get(p.pid); if (v) { p.name = v.name; p.tag = v.tag; } }      // nome e sigla valgono come li ho controllati io
     if (!l.length) return; if (m.corre) { if (r.uscita === m.seed || comando() && r.pl.size > 2) return; r.corre = { seed: m.seed, posto: !!m.posto }; r.modo = m.modo; r.lista = l; r.cerca = false; disegna(); return; }
    r.capo ||= da; if (da !== r.capo || r.corre && altriInGioco(r).length) return; r.corre = null; r.cerca = false; r.modo = m.modo; r.lista = l; r.fine = Number.isFinite(m.c) && m.c > 0 ? performance.now() + Math.min(m.c, 60000) : 0; disegna();
  });
  N.on('ft', (m, da) => { if (!mio() || !m || !Array.isArray(m.pl) || m.pl.length !== NP || !m.pl.every((p) => p && Array.isArray(p.s)) || !m.pl.some((p) => p.pid === N.id)) return; r.no = null; if (G && G.seed === m.seed && !G.over) { G.applica(m, da); return; } if (r.uscita === m.seed || G && inGioco()) return; r.vuole = r.rientro = false; begin({ net: N, host: false, hid: da, ep: m.ep, seed: m.seed, modo: m.modo, io: io(), roster: m.pl, foto: m }); saluta(); });
  N.on('no', (m) => { if (!qui() || !m) return; r.no = m; r.vuole = r.rientro = false; if (r.corre) r.corre.posto = false; disegna(); });
  N.on('go', (m, da) => { if (!mio() || da !== r.capo || !m || inGioco()) return; const l = sani(m.roster, NP); if (!l || !l.some((p) => p.pid === N.id)) return; begin({ net: N, host: false, hid: da, seed: m.seed | 0, modo: m.modo, io: io(), roster: l }); saluta(); });
  N.on('via', (m, da) => { if (qui() && r.pub && r.capo === da) { eleggi(r, da); disegna(); } });      // chi comandava ha messo via il telefono: nelle partite aperte non si aspetta
}
async function stanza(code, o = {}) {
  snd.unlock(); lascia(); const r = room = lobby({ code, ...o, capo: null }); show('room'); disegna();
  let N; try { await impronta(code); N = await entro(createNet(code, rete, firmaPer(code)), 12000); } catch (e) { console.error(e); if (room === r) { r.guasto = 'rete'; disegna(); } return null; } if (room !== r) { N.leave(); return null; } net = N; if (o.capo) r.capo = N.id; collega(r, N); aggiorna(); setTimeout(() => { if (room === r) disegna(); }, 9000); return N;
}
// il tasto grande: chi comanda da' il via con chi c'e', chi trova una partita appena cominciata ci entra
function via() {
  const r = room; if (!r || G) return; if (r.corre) { if (r.corre.posto && net) { r.vuole = true; r.chT = performance.now() + 1500; net.send('ra', io()); disegna(); } return; }
  if (!net) { net = sola(); r.capo = net.id; } if (!comando() || altriInGioco(r).length) return; r.cerca = false;
  if (net.peers().some((id) => !r.pl.has(id))) { const t = performance.now(); r.asp ||= t + 3000; if (t < r.asp) { setTimeout(() => { if (room === r) via(); }, 200); return; } } r.asp = 0;      // qualcuno e' collegato ma non si e' ancora presentato: lo si aspetta un attimo. I bot entrano solo adesso
  const seed = r.seed, m = r.modo, roster = makeRoster(umani(r).slice(0, MODI[m].max).map(({ uid: u, name, e, pid, tag }, i, l) => ({ pid: pid === 'io' ? net.id : pid, uid: u, name: tag && l.some((x) => x.pid !== pid && x.name.toLowerCase() === name.toLowerCase()) ? `${name} #${tag}` : name, e })), seed, m); r.fine = 0; r.seed = seme(); net.send('go', { seed, modo: m, roster }); begin({ net, host: true, seed, modo: m, io: io(), roster }); saluta(); if (r.offri) r.offri();
}
const plur = (n, a, b) => `${n} ${n === 1 ? a : b}`;
function disegna() {
  const r = room; if (!r || sez !== 'room') return; const io_ = net ? net.id : 'io', c = comando() || !net && r.pub, altri = altriInGioco(r), l = r.lista || umani(r), max = MODI[r.modo].max, da_solo = l.length < 2;
  $('#room h2').textContent = r.pub ? 'Lobby' : r.code; $('#room').classList.toggle('codice', !r.pub); $('#rCopy').hidden = !net || net.solo || !r.code; $('#room').classList.toggle('cerca', !!r.cerca); modi($('#rModo'), r.modo, c && !r.corre ? (k) => { r.modo = k; cambia(k); if (r.pub && r.pl.size < 2) gioca(true); else { saluta(); aggiorna(); if (r.offri) r.offri(); } } : null);
  // i sedici posti: si toccano solo le parti cambiate, cosi' chi arriva entra con un salto e gli altri restano fermi
  const u = $('#rlist'); while (u.children.length < NP) { const x = document.createElement('li'); x.innerHTML = '<span class="busto"><canvas></canvas></span><b></b><small></small><em></em>'; u.append(x); }
  [...u.children].forEach((x, i) => { x.hidden = i >= max; const p = l[i], [f, n, t, sg] = x.children, chi = p ? p.pid : ''; if (x.dataset.chi !== chi) { x.dataset.chi = chi; x.classList.remove('entra'); if (chi) { void x.offsetWidth; x.classList.add('entra'); } }
    const me = !!p && (p.pid === io_ || p.pid === 'io'), cp = !!p && !!p.pid && p.pid === r.capo; x.className = [x.classList.contains('entra') ? 'entra' : '', p ? 'vero' : 'vuoto', me ? 'me' : '', cp ? 'capo' : '', p && p.no ? 'no' : ''].filter(Boolean).join(' ');
    n.textContent = p ? p.name : ''; sg.textContent = p && p.tag ? '#' + p.tag : ''; t.textContent = me ? 'Tu' : cp ? 'Ospita' : ''; if (p) volti.metti(f.firstChild, p.e); else { const q = f.firstChild; q.classList.remove('su'); delete q.dataset.k; } });
  const g = $('#rGo'), entra = r.corre && r.corre.posto; g.hidden = !(entra || c && !r.corre && !altri.length); g.firstChild.textContent = entra ? r.vuole ? 'Entro…' : 'Entra' : da_solo ? 'Gioca coi bot' : 'Gioca'; conta();
}
// la riga sotto: quanti siete e cosa si aspetta
function conta() {
  const r = room; if (!r) return; const N = net, l = r.lista, n = l ? l.length : 1, max = MODI[r.modo].max, altri = altriInGioco(r), capo = r.pl.get(r.capo), c = comando() || !N && r.pub, vecchia = performance.now() - r.nato > 12000, quanti = `${plur(n, 'giocatore', 'giocatori')} su ${max}. `, muto = !!N && !!N.aperto && !N.aperto() && performance.now() - r.nato > 5000;
  $('#rmsg').textContent = muto ? 'Server non raggiungibile, riprovo da solo. Controlla la connessione.' : r.guasto === 'rete' && !r.pub ? 'Rete non disponibile. Riprova tra poco.' : r.corre ? r.corre.posto ? 'Partita appena cominciata: c\'è un posto per te.' : 'Partita in corso: entri alla prossima.' : altri.length ? `${altri.length > 1 ? 'Stanno' : 'Sta'} ancora giocando ${altri.map((p) => p.name).join(', ')}. Si riparte quando ${altri.length > 1 ? 'finiscono' : 'finisce'}.`
    : r.fine ? `${quanti}Si parte tra ${Math.max(1, Math.ceil((r.fine - performance.now()) / 1000))} s, i posti liberi vanno ai bot.` : N && N.solo ? r.guasto === 'rete' ? 'Rete non disponibile, riprovo da solo. Intanto puoi giocare coi bot.' : 'Partita chiusa agli altri: giochi contro i bot.'
      : r.pub && n < 2 ? 'Cerco altri giocatori… I bot entrano solo quando la partita parte.' : c ? n > 1 ? `${quanti}Quando ci siete tutti, premi Gioca: i posti liberi vanno ai bot.` : 'Invita gli amici e aspettali qui. I bot entrano solo quando la partita parte.'
        : l && capo ? l.some((p) => p.pid === N.id) ? `${quanti}Si parte quando ${capo.name} preme Gioca.` : 'La squadra è al completo.' : vecchia && r.pl.size < 2 ? 'Non trovo nessuno con questo codice. Controllalo, oppure aspetta che l\'amico riapra la stanza.' : r.rientro ? 'Ritrovo la partita…' : 'Cerco la stanza…';
}
function modi(e, k, f) { if (!e.children.length) for (const [q, m] of Object.entries(MODI)) { const x = document.createElement('button'); x.textContent = m.n; x.dataset.k = q; e.appendChild(x); } for (const x of e.children) { x.classList.toggle('on', x.dataset.k === k); x.disabled = !f; x.onclick = f ? () => { if (x.dataset.k !== k) f(x.dataset.k); } : null; } }
function cambia(k) { modo = k; store.set('modo', k); }

// --- partita aperta. Ognuno ha subito la propria lobby e la annuncia in piazza; intanto ascolta quelle degli altri. Chi e' solo va dagli altri: prima dove c'e' piu' gente,
// a parita' dal numero piu' basso, cosi' tutti scelgono lo stesso posto. La ricerca va avanti finche' si e' soli. Chi ha scelto la modalita' a mano non va in un'altra.
const evita = new Map();      // stanze con cui il collegamento non e' riuscito, fino a quando saltarle
function esponi(r, P) {
  piazza = P; let detto = ''; const offerte = new Map(), qui = () => room === r && piazza === P;
  r.offri = (a) => { if (!qui() || r.cerca || !comando() && !(G && G.host)) return; const g = G && G.net === net && G.host ? G : null, posto = g ? !!g.libero() : r.pl.size < MODI[r.modo].max, k = [r.pl.size, !!g, posto, r.modo].join(); if (!a && k === detto) return; if (!a) detto = k; P.send('of', { code: r.code, modo: g ? g.modo : r.modo, n: posto ? r.pl.size : 0, corre: g ? 1 : 0, f: r.fisso ? 1 : 0 }, a); };
  r.scelta = () => [...offerte.values()].filter((o) => (o.modo === r.modo || !r.fisso) && o.code !== r.code && !(performance.now() < evita.get(o.code))).sort((a, b) => a.corre - b.corre || b.n - a.n || b.f - a.f || (a.da < b.da ? -1 : 1))[0];
  // da soli si va dagli altri; fra due che aspettano da soli ne resta uno
  r.guarda = () => { if (!qui() || r.cerca || G || !comando() || r.pl.size > 1) return; const o = r.scelta(); if (o && !o.corre && (o.n > 1 || o.f > (r.fisso ? 1 : 0) || o.f === (r.fisso ? 1 : 0) && o.da < P.id)) passa(r, o); };
  P.on('of', (m, da) => { if (!m || !/^[A-Z2-9]{5}$/.test(m.code) || !Number.isInteger(m.n) || !MODI[m.modo]) return; if (m.n > 0) offerte.set(da, { code: m.code, n: m.n, corre: m.corre ? 1 : 0, modo: m.modo, f: m.f ? 1 : 0, da }); else offerte.delete(da); r.guarda(); });
  P.onLeave((id) => offerte.delete(id)); P.onJoin((id) => r.offri(id)); for (const id of P.peers()) r.offri(id);
}
// la piazza si riprova finche' non si apre: senza, nessuno trova nessuno
async function apri(r) { while (room === r && !piazza && !r.apre && comando()) { r.apre = true; const P = await entro(createNet('piazza', rete), 15000).catch((e) => { console.warn(e); return null; }); r.apre = false; if (P) { if (room !== r || piazza || !comando()) { P.leave(); return; } esponi(r, P); r.offri(); return; } await attendi(3000); } }
async function passa(r, o) {
  const f = r.fisso, q = await stanza(o.code, { pub: true, cerca: true, fisso: f, modo: r.modo }) && room, arrivato = () => room !== q || G || q.capo && q.lista || q.corre; if (q) for (let i = 0; i < 130 && !arrivato() && !(q.guasto && i > 20); i++) await attendi(150);
  if (q && arrivato()) return; if (!q && room && room.code !== o.code) return; evita.set(o.code, performance.now() + 45000); if (room) gioca(f);
}
async function gioca(fisso = false) {
  snd.unlock(); lascia(); const r = room = lobby({ pub: true, fisso: fisso === true }), chiusa = () => { net = sola(); r.capo = net.id; r.cerca = false; r.pl.set(net.id, { ...io(), pid: net.id }); aggiorna(); }, senza = () => { r.guasto = 'rete'; chiusa(); setTimeout(() => { if (room === r && !G) gioca(fisso); }, 6000); }; show('room'); if (!opt.aperta) { chiusa(); return; } if (navigator.onLine === false) { senza(); return; } r.cerca = true; aggiorna();
  const code = makeCode(); await impronta(code); const N = await entro(createNet(code, rete, firmaPer(code)), 15000).catch((e) => { console.warn(e); return null; }); if (room !== r || net) { if (N) N.leave(); return; }      // nel frattempo si e' usciti, o partiti da soli
  if (!N) { senza(); return; } net = N; r.code = code; r.capo = N.id; collega(r, N); aggiorna(); await apri(r); if (room !== r) return;
  for (let i = 0; i < 20 && room === r && !G && !(r.scelta && r.scelta()); i++) await attendi(150);      // un attimo per sentire chi c'e' gia', poi ci si annuncia
  if (room !== r || G) return; const o = r.scelta && r.scelta(); if (o && r.pl.size < 2) { passa(r, o); return; } r.cerca = false; aggiorna();
}
// una volta al secondo: conto alla rovescia, chi comanda e non risponde piu', piazza da lasciare quando non c'e' piu' posto
setInterval(() => {
  const r = room; if (piazza && G && !(G.host && !G.over && G.libero())) { piazza.leave(); piazza = null; } if (!r || !net) return; if (G) { if (r.offri) r.offri(); return; } const t = performance.now(); if (r.fine && t > r.fine) { if (comando()) { via(); return; } if (r.pub && t > r.fine + 5000) { const v = r.capo; r.pl.delete(v); eleggi(r, v); disegna(); } } if (r.corre && !(t < r.riT)) { r.riT = t + 3000; saluta(); } if (r.guarda) r.guarda(); if (room === r) conta(); if (!veglia && !document.hidden && navigator.wakeLock && !Q.has('nofs')) { veglia = true; navigator.wakeLock.request('screen').then((w) => w.addEventListener('release', () => { veglia = false; })).catch(() => {}); }      // lo schermo che si spegne farebbe uscire dalla lobby
}, 1000); let veglia = false;
// finita la partita: rivincita, oppure di nuovo in stanza con chi c'era
function dopo(g) { const p = !g.net.solo && room && !room.pub; $('#oAnc b').textContent = p ? 'Torna alla lobby' : 'Gioca ancora'; store.set('ult', null); saluta(); }
function ancora() { const r = room; if (!r || r.pub || !net || net.solo) { lascia(); smonta(); gioca(); return; } if (G && !G.over) net.send('via', [1]); r.uscita = G ? G.seed : 0; r.no = r.corre = null; r.vuole = false; if (!comando()) r.lista = null; smonta(); show('room', .9, Math.hypot(innerWidth, innerHeight)); saluta(); aggiorna(); }
// rientro dopo una chiusura: finche' la partita online va avanti si segna dov'e'
setInterval(() => { if (G && room && !G.net.solo && !G.over && G.me.alive && (G.net.peers().length || store.get('ult', null))) store.set('ult', { code: room.code, pub: room.pub, modo: room.modo, t: Date.now() }); }, 4000);
async function rientra() { const u = store.get('ult', null); $('#mRie').hidden = true; if (!u) return; const N = await stanza(u.code, { pub: u.pub, rientro: true }), r = room; if (!N) return; for (let i = 0; i < 80 && room === r && !G; i++) await attendi(150); if (room === r && !G) { store.set('ult', null); r.rientro = false; if (r.pl.size < 2 && r.pub) toMenu(); else disegna(); } }
// pagina in secondo piano: si avvisano gli altri, cosi' il posto passa subito a un bot e, se ospito io, ospita un altro.
// Al ritorno nella lobby (per esempio dopo aver mandato il link a un amico) il telefono puo' aver chiuso i collegamenti: se non risponde nessuno si rientra con lo stesso codice.
const pausa_ = () => { if (net && !net.solo && (G || room && room.pub)) net.send('via', [1]); }; let viaDa = 0; addEventListener('pagehide', pausa_);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { viaDa = performance.now(); pausa_(); return; } const r = room, N = net, t = performance.now() - viaDa; if (!r || !N || N.solo || G || t < 3000) return; const rifai = () => { if (room !== r || net !== N || G || N.peers().length) return; if (r.pub) gioca(r.fisso); else stanza(r.code, { capo: r.capo === N.id, modo: r.modo }); }; if (N.peers().length) setTimeout(rifai, 7000); else rifai();
});

// --- account: si sceglie il nickname la prima volta che si apre il gioco
function crea(poi) {
  const n = $('#cNome'), b = $('#cGo'), ok = () => { const v = nomeSano(n.value); b.disabled = v.length < 3; $('#cChi').textContent = v.length < 3 ? '' : `${v} #${sigla}`; }; n.value = store.get('nick', ''); n.oninput = ok; n.onkeydown = (e) => { if (e.key === 'Enter' && !b.disabled) b.click(); };
  b.onclick = () => { const v = nomeSano(n.value); if (v.length < 3) return; $('#nick').value = v; store.set('nick', v); store.set('acc', 1); n.blur(); show('menu', .9, Math.hypot(innerWidth, innerHeight)); poi(); }; ok(); conto().then(() => setTimeout(ok)); show('conto', 0);
}

// --- menu
function ui() {
  const nk = $('#nick'); nk.value = store.get('nick', ''); nk.onchange = () => { const n = nomeSano(nk.value); nk.value = n.length < 3 ? store.get('nick', '') : n; store.set('nick', nk.value); }; document.addEventListener('click', (e) => { if (e.target.closest('button')) snd.ui.click(); }); document.addEventListener('pointerdown', () => snd.unlock(), { passive: true });
  $('#mGioca').onclick = () => gioca(); $('#mHost').onclick = () => stanza(makeCode(), { capo: true }); $('#mRie').onclick = rientra; { const u = store.get('ult', null); $('#mRie').hidden = !(u && /^[A-Z2-9]{5}$/.test(u.code) && Date.now() - u.t < 180000); } const jn = () => { const c = $('#code').value.trim().toUpperCase(); if (c.length === 5) stanza(c); else { $('#code').focus(); $('#code').placeholder = '5 LETTERE'; } }; $('#mJoin').onclick = jn; $('#code').onkeydown = (e) => { if (e.key === 'Enter') jn(); };
  $('#rGo').onclick = () => via(); $('#oAnc').onclick = ancora; $('#rBack').onclick = toMenu; $('#rCopy').onclick = () => { const u = `${location.origin}${location.pathname}?s=${room.code}`; if (navigator.share && I.touch) navigator.share({ title: 'Ultima Zona', url: u }).catch(() => {}); else navigator.clipboard.writeText(u).then(() => { $('#rCopy').textContent = 'Copiato'; setTimeout(() => { $('#rCopy').textContent = 'Invita'; }, 1500); }).catch(() => {}); };
  shop.salva(); $('#mShop').onclick = () => { show('shop'); shop.apri({ scene, cam, world, bg, vm }); }; $('#shX').onclick = () => { shop.chiudi(); show('menu', .9, Math.hypot(innerWidth, innerHeight)); }; { const l = Object.keys(PERSONAGGI).filter((k) => PERSONAGGI[k].p), n = l.filter((k) => !shop.mio('u', k)), v = n.length ? n : l; $('#mShop img').src = ritratto(v[Math.random() * v.length | 0]); }
  $('#mArs').onclick = () => { arsenal(); show('ars'); }; $('#mSet').onclick = () => { opts(); show('set'); }; $('#mHelp').onclick = () => { help(); show('help'); }; for (const b of document.querySelectorAll('.back')) b.onclick = () => show(state === 'game' ? 'pause' : 'menu');
  $('#pGo').onclick = () => { show(null); if (!I.touch) cv.requestPointerLock(); }; $('#pSet').onclick = () => { opts(); show('set'); }; $('#pQuit').onclick = toMenu; $('#oMenu').onclick = toMenu; $('#oWatch').onclick = () => { show(null); G.specT = 9; if (!G.spec || !G.spec.alive) G.nextSpec(1); hud.watch(G.spec); $('#specbar').hidden = false; }; $('#sPrev').onclick = () => G.nextSpec(-1); $('#sNext').onclick = () => G.nextSpec(1); $('#sQuit').onclick = toMenu;
  for (const [id, i] of [['#g0', 0], ['#g1', 1]]) $(id).addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); act('w' + i); }, { passive: false });
  const pump = () => { if (state === 'game' && G) { const l = I.q; for (let i = l.length - 1; i >= 0; i--) { const a = l[i]; if (a === 'pause' || a === 'unlock') { l.splice(i, 1); if (playing()) { if (!$('#big').hidden) hud.toggleMap(); else { ruota.chiudi(); show('pause'); I.fire = false; if (document.pointerLockElement) document.exitPointerLock(); } } } else if (a === 'map') { l.splice(i, 1); hud.toggleMap(); } } } requestAnimationFrame(pump); }; pump();
}
function arsenal() { const b = $('#cards'); if (b.children.length) return; const bar = (n, v) => `<li>${n}<i style="--v:${Math.round(clamp(v, .04, 1) * 100)}%"></i></li>`; b.innerHTML = WK.map((k, i) => { const w = WEAPONS[k]; return `<div class="card" style="--c:${['#ffb52e', '#f2551f', '#7fb2fb', '#83cf8b'][i % 4]}"><div class="foto"><img src="${icons[k]}" alt="" loading="lazy"></div><h3>${w.n}</h3><small>${w.t}</small><ul>${bar('Danno', w.dmg * (w.pellets || w.burst || 1) / 150)}${bar('Cadenza', w.rpm / 900)}${bar('Portata', w.r1 / 260)}${bar('Controllo', 1 - w.kick[0] / 5.4)}${bar('Rapidità', 1.25 - w.adsT * 3)}</ul><p>${w.pro}.</p><p class="c">${w.con}.</p></div>`; }).join(''); }
function opts() {
  const b = $('#opts'); b.textContent = ''; const row = (t, n) => { const d = document.createElement('div'); d.className = 'op'; const s = document.createElement('span'); s.textContent = t; d.append(s, n); b.appendChild(d); }; const save = () => { store.set('opt', opt); store.set('ctl', OPT); };
  const rng = (o, k, a, c, f) => { const i = document.createElement('input'); i.type = 'range'; i.min = a; i.max = c; i.step = .05; i.value = o[k]; const v = () => i.style.setProperty('--v', (o[k] - a) / (c - a) * 100 + '%'); v(); i.oninput = () => { o[k] = +i.value; v(); if (f) f(); save(); }; return i; }, sw = (o, k, f) => { const x = document.createElement('button'); x.className = 'sw' + (o[k] ? ' on' : ''); x.setAttribute('role', 'switch'); x.setAttribute('aria-checked', !!o[k]); x.onclick = () => { o[k] = !o[k]; x.classList.toggle('on', o[k]); x.setAttribute('aria-checked', o[k]); if (f) f(); save(); }; return x; };
  const sg = document.createElement('div'); sg.className = 'seg'; QL.forEach((l, i) => { const x = document.createElement('button'); x.textContent = l.n; x.className = i === opt.q ? 'on' : ''; x.onclick = () => { opt.q = i; save(); for (const y of sg.children) y.classList.toggle('on', y === x); if (state !== 'game') location.reload(); }; sg.appendChild(x); }); row(state === 'game' ? 'Grafica (dalla prossima apertura)' : 'Grafica', sg);
  const scelta = (o, k, voci, f) => { const g = document.createElement('div'); g.className = 'seg'; voci.forEach(([v, t]) => { const x = document.createElement('button'); x.textContent = t; x.classList.toggle('on', o[k] === v); x.onclick = async () => { if (f && await f(v) === false) return; o[k] = v; save(); for (const y of g.children) y.classList.toggle('on', y === x); disponi(); }; g.appendChild(x); }); return g; };
  const capo = (t) => { const x = document.createElement('h3'); x.textContent = t; b.appendChild(x); };
  { const x = document.createElement('b'); x.textContent = `${nick()} #${sigla}`; row('Account', x); } row('Volume', rng(opt, 'vol', 0, 1, () => snd.setVol(opt.vol))); row('Numeri del danno', sw(opt, 'numeri'));
  if (mobile) {
    const m = document.createElement('button'); m.className = 'vai'; m.textContent = 'Sposta e ingrandisci i tasti'; m.onclick = () => { show(null); modifica(() => { opts(); show('set'); }); };
    capo('Comandi'); row('Disposizione', m); row('Sparo automatico', scelta(OPT, 'autofire', [[false, 'No'], [true, 'Sul nemico']])); row('Tasto di fuoco destro', scelta(OPT, 'tiro', [[0, 'Spara'], [1, 'Mira e spara'], [2, 'Per arma']])); row('Tasto di fuoco sinistro', sw(OPT, 'sin', disponi)); row('Tasto di fuoco fermo', sw(OPT, 'fuocoFisso')); row('Levetta ferma', sw(OPT, 'fissa')); row('Mira tenendo premuto', sw(OPT, 'adsHold')); row('Aiuto alla mira', sw(OPT, 'assist')); row('Vibrazione', sw(opt, 'vibra'));
  }
  capo('Online'); row('Con "Gioca" possono entrare altri', sw(opt, 'aperta'));
  capo('Visuale'); row('Sensibilità', rng(OPT, 'sens', .3, 2.5)); row('Sensibilità in mira', rng(OPT, 'adsSens', .3, 1.5)); row('Sensibilità col cannocchiale', rng(OPT, 'otSens', .4, 2)); if (mobile) { row('Rotazione', scelta(OPT, 'acc', [[false, 'Costante'], [true, 'Accelerata']])); row('Giroscopio', scelta(OPT, 'giro', [[0, 'No'], [1, 'In mira'], [2, 'Sempre']], async (v) => !v || await permesso())); row('Sensibilità giroscopio', rng(OPT, 'giroS', .3, 3)); } row('Asse verticale invertito', sw(OPT, 'inv'));
}
function help() { const l = I.touch ? [['Levetta', 'Muoviti. Portala in avanti fino al bordo del cerchio e corri'], ['Metà destra', 'Guardati attorno, anche tenendo premuto il fuoco'], ['Fuoco destro', 'Con fucili e mitragliatrice alza anche la mira; con pistole, mitraglietta e doppiette spara dall\'anca'], ['Fuoco sinistro', 'Spara sempre dall\'anca'], ['Mirino', 'Prendi la mira'], ['Abbassati mentre corri', 'Scivolata'], ['Salto', 'Davanti a una finestra il tasto si accende: toccalo per passare dall\'altra parte, anche dai piani alti'], ['Riparo', 'Compare quando sei accanto a un angolo, uno stipite o un muretto: ti mette a ridosso. Mira o spara e ti sporgi, lascia e torni nascosto'], ['Giubbotto', 'Metti una piastra: tre piastre, 150 di corazza'], ['Omino con la nota, in alto', 'Apre la ruota delle emote: tocca uno spicchio, o trascina il dito fino a lui e lascia. Si scelgono nel negozio'], ['Riquadri delle armi', 'Tocca per cambiare arma'], ['Mappa', 'Tocca il riquadro in alto a destra'], ['Munizioni e piastre', 'Si raccolgono da sole passandoci sopra'], ['Impostazioni', 'Sposta, ingrandisci o schiarisci ogni tasto']] : [['W A S D', 'Muoviti'], ['Maiusc', 'Corri'], ['C o Ctrl', 'Abbassati, in corsa scivoli'], ['Spazio', 'Salta, passa dalle finestre, lanciati dall\'aereo'], ['X', 'Riparo dietro angoli, stipiti e muretti: mira o spara per sporgerti'], ['Mouse', 'Sinistro spara, destro mira'], ['1 2, rotella', 'Cambia arma'], ['E', 'Raccogli arma'], ['R', 'Ricarica'], ['V', 'Metti una piastra'], ['B', 'Ruota delle emote: tieni premuto, punta col mouse e lascia, oppure 1-6'], ['M', 'Mappa'], ['Esc', 'Pausa']]; $('#helpt').innerHTML = l.map(([a, b]) => `<b>${a}</b><span>${b}</span>`).join(''); }
snd.setVol(opt.vol);
