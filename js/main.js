// Avvio: caricamento, menu, stanze, ciclo di disegno, qualita' adattiva.
import * as THREE from 'three';
import { makeRenderer, makeSky, DynShadow, U, SUN_DIR, vento } from './gfx.js';
import { Bagliore } from './bagliore.js';
import { avvia, passo, prova, ridai } from './scalda.js';
import { comparse } from './comparse.js';
import { World } from './world.js';
import { loadModels, loadWeapon, fetchAll } from './models.js';
import { Soldier, clamp, damp, lerp } from './soldier.js';
import { initRig } from './pose.js';
import { ViewModel } from './viewmodel.js';
import { FX } from './fx.js';
import { Hud, icons } from './hud.js';
import { Game, makeRoster, NP } from './game.js';
import { Negozio, ritratto } from './negozio.js';
import { Cerchio } from './palco.js';
import { pulisci, PERSONAGGI } from './skin.js';
import { WEAPONS, WK, RARITY } from './weapons.js';
import { I, S as OPT, initInput, resetInput, act } from './input.js';
import { disponi, modifica, permesso } from './touch.js';
import { Ruota } from './ruota.js';
import { UH, emotePronte } from './emote.js';
import { createNet, makeCode } from './net.js';
import * as snd from './audio.js';

const $ = (s) => document.querySelector(s), Q = new URLSearchParams(location.search);
const store = { get(k, d) { try { const v = localStorage.getItem('uz-' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem('uz-' + k, JSON.stringify(v)); } catch (e) { /* senza memoria va lo stesso */ } } };
// se il guasto viene da una pagina vecchia rimasta in memoria, riparte da sola (index.html, window.nuova) e il messaggio non serve
const err = async (t) => { if (await window.nuova) return; const e = $('#err'); e.textContent = t + ' Tocca qui per riprovare.'; e.hidden = false; e.onclick = () => window.rifai(); }; addEventListener('error', (e) => { if (!document.body.classList.contains('ready')) err('Qualcosa non va: ' + (e.message || 'caricamento interrotto') + '.'); }); addEventListener('unhandledrejection', (e) => { console.error(e.reason); if (!document.body.classList.contains('ready')) err(`Caricamento interrotto (${String(e.reason?.message || e.reason).slice(0, 90)}).`); });
$('#ver').textContent = window.VER || '';

const mobile = matchMedia('(pointer: coarse)').matches, opt = { q: mobile ? 1 : 2, vibra: true, numeri: true, vol: .8, ...store.get('opt', {}) }; Object.assign(OPT, store.get('ctl', {}));
const QL = [{ n: 'Bassa', aa: false, normals: false, tex: 512, sky: 512, aniso: 2, detail: 36, lod: 23, px: 1, sh: false, erba: [13, .30], cose: [3, 13, 3, 14] }, { n: 'Media', aa: true, normals: true, tex: 1024, sky: 1024, aniso: 4, detail: 58, lod: 36, px: 1.6, sh: true, erba: [22, .62], cose: [7, 23, 6, 32], alone: true }, { n: 'Alta', aa: true, normals: true, tex: 1024, aniso: 8, detail: 130, lod: 68, px: 2, sh: true, erba: [34, 1], cose: [11, 40, 10, 55], alone: true, rilievo: true }];
const shop = new Negozio(store), q = { ...QL[clamp((Q.has('q') ? Q.get('q') : opt.q) | 0, 0, 2)] }; if (Q.has('px')) q.px = +Q.get('px');

const cv = $('#view'), R = makeRenderer(cv, q), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(70, 1, .08, 1900); const world = new World(q), shadow = q.sh ? new DynShadow() : null, alone = q.alone ? new Bagliore(R, q.aa ? 4 : 0) : null; if (alone) U.uAl.value = 1; let scale = 1, G = null, hud, vm, fx, net = null, room = null, last = 0, state = 'load', bg = null, sez = 'load', ruota = null; const cer = new Cerchio(R);
// la tela ha i punti veri dello schermo (fino a 2,6 milioni), il mondo se ne disegna di meno: li raccorda la chiusura di js/bagliore.js
const TELA = Q.has('tela') ? +Q.get('tela') : Q.has('px') ? 0 : 3;
function size() { const w = innerWidth, h = innerHeight; const v = devicePixelRatio || 1, d = Math.min(v, q.px); R.setPixelRatio(alone ? Math.max(d, Math.min(v, TELA, Math.sqrt(2.6e6 / (w * h)))) : d * scale); R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); punti(); }
// punti disegnati: con l'alone cambia solo quanto si usa dei bersagli, senza rifarli
function punti() { const d = Math.min(devicePixelRatio || 1, q.px); if (alone) alone.size(innerWidth * d, innerHeight * d, scale); UH.value = (alone ? alone.alto : R.domElement.height) * .5; if (fx) fx.pm.material.uniforms.uH.value = UH.value; }
const riposa = () => { if (state === 'menu' && !shop.on) cer.va($('#' + sez)); else if (G) centra(); }; addEventListener('resize', () => { size(); riposa(); }); size();
// stanza in verticale: il cerchio prende lo spazio che resta sotto i nomi e il messaggio (--giu, css/menu.css)
{ const m = $('#rmsg'), o = new ResizeObserver(() => { if (sez !== 'room' || !m.offsetHeight) return; $('#room').style.setProperty('--giu', m.offsetTop + m.offsetHeight + 'px'); cer.va($('#room'), .4); }); o.observe(m); o.observe($('#rlist')); }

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
  initRig(); scene.add(world.group); world.lightPlants(); const cielo = makeSky(R, q.sky); scene.add(cielo); vm = new ViewModel(); fx = new FX(scene, world); const im = new Image(); im.src = 'assets/ui/map.webp' + (window.ASSET_V || ''); await im.decode().catch(() => {}); hud = new Hud(await createImageBitmap(im).catch(() => im), world.half); hud.show = show; hud.paga = (g, posto) => shop.paga(g, posto); hud.pads = world.man.pads; for (const k of WK) icons[k] = `assets/ui/armi/${k}.webp${window.ASSET_V || ''}`; size(); menuScene(); avvia(R);
  // prova generale: tutto cio' che comparira' in partita si disegna una volta adesso, dietro la schermata di caricamento
  const via = comparse(scene, vm, fx, world); cam.position.set(97, world.height(97, -66) + 1.6, -66); cam.lookAt(sv.copy(SUN_DIR).multiplyScalar(500).add(cam.position)); cam.updateMatrixWorld();
  await prova(R, [[scene, cam], [vm.scene, vm.cam]], alone && alone.rt, () => { if (shadow) shadow.render(R, scene, cam.position); if (alone) alone.apri(); R.clear(); R.render(scene, cam); R.render(vm.scene, vm.cam); if (alone) alone.chiudi(cam); }).catch((e) => console.warn(e)); via(); U.uShadowOn.value = 0; scene.updateMatrixWorld(true); scene.matrixAutoUpdate = scene.matrixWorldAutoUpdate = world.group.matrixWorldAutoUpdate = false; cv.addEventListener('webglcontextrestored', () => { ridai(); cielo.userData.rifai(); });
  ruota = new Ruota({ lista: () => shop.e.g, si: (k) => act('e:' + k), nota: (t) => hud.note(t) }); ui(); initInput({ playing, store, ruota, balla: () => !!G && G.me.alive && G.me.mode === 'ground' && !G.over, arma: () => G && G.wp, lock: () => cv.requestPointerLock && cv.requestPointerLock() }); await car; state = 'menu'; segna(1); dico(''); $('#load').style.pointerEvents = 'none'; show('menu', 0); document.body.classList.add('ready'); setTimeout(() => $('#load').classList.add('out'), 420); setTimeout(() => $('#load').classList.remove('on'), 1000); setTimeout(() => fetchAll().then(() => emotePronte()).catch(() => {}), 600);
  const c = (Q.get('s') || '').toUpperCase(); if (c.length === 5) { $('#code').value = c; if (Q.has('auto')) join(c, false); } if (Q.has('solo')) solo(); Object.assign(window, { __uz: { get G() { return G; }, world, cam, R, vm, fx, hud, alone, scala: (v) => { scale = v; punti(); }, U, THREE, I, OPT, act, scene, info: () => R.info.render } }); requestAnimationFrame(loop);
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
  if (o !== scale) { if (alone) punti(); else size(); }
}
function frame(dt) {
  passo();
  if (!G && shop.on) { shop.frame(dt); R.info.reset(); if (alone) alone.apri(); R.clear(); R.render(shop.palco.scena, cam); if (alone) alone.chiudi(cam); return; }
  if (G) { G.update(dt); hud.update(dt); } else if (bg) menuFrame(dt); vento(U.uTime.value); cam.updateMatrixWorld(); world.cull(cam, clamp(70 / cam.fov, .8, 3.2), G && G.me.alive && G.me.mode === 'ground' ? G.B.p : null); R.info.reset(); scene.updateMatrixWorld();
  if (shadow) { let on = !G; if (G) for (const p of G.pl) if (p.sol.root.visible && p.sol.root.position.distanceToSquared(cam.position) < 900) { on = true; break; } if (on) { cam.getWorldDirection(sv).setY(0).normalize().multiplyScalar(G ? 12 : 2).add(cam.position); sv.y = Math.max(world.height(sv.x, sv.z), cam.position.y - 6); shadow.render(R, scene, sv); } else U.uShadowOn.value = 0; }
  if (alone) alone.apri(); R.setClearColor(0x9fb4c4, 1); R.clear(); if (!G && bg) cer.disegna(scene, cam, bg.s.root, alone); else R.render(scene, cam); if (G && G.me.alive && G.me.mode === 'ground' && vm.w && !G.scoped && !G.terza) { R.clearDepth(); R.render(vm.scene, vm.cam); } if (alone) alone.chiudi(cam);
}
window.__frame = frame;

// --- partita
function begin(o) { iride(); if (bg) scene.remove(bg.s.root); cam.clearViewOffset(); document.body.classList.add('gioco'); resetInput(); if (G) G.dispose(); vm.set(null); vm.vesti(shop.e); state = 'game'; show(null); { const r = store.get('ris', 0); if (r && r[0] === opt.q && !Q.has('px')) { scale = clamp(r[1], .55, 1); size(); } prima = null; nt = 0; } loadWeapon('vespa').catch(() => {}); G = new Game({ w: world, scene, cam, vm, fx, hud, opt, ...o }); snd.unlock(); if (!I.touch) { try { const p = cv.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* serve un clic */ } } if (I.touch && document.documentElement.requestFullscreen && !Q.has('nofs')) document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(() => {}); }
function toMenu() { if (G) { G.dispose(); G = null; } hud.stop(); if (net) { try { net.leave(); } catch (e) { /* gia' chiusa */ } net = null; } room = null; resetInput(); ruota.chiudi(); if (document.pointerLockElement) document.exitPointerLock(); state = 'menu'; scale = 1; size(); menuScene(); snd.ambient(0, 0, 0); document.body.classList.remove('gioco'); show('menu', .9, Math.hypot(innerWidth, innerHeight)); }
const nick = () => ($('#nick').value.trim() || 'Soldato').slice(0, 14), me = (id) => ({ pid: id, name: nick(), e: shop.e });
const lone = () => ({ id: 'me', send() {}, on() {}, onJoin() {}, onLeave() {}, peers: () => [], leave() {} });
function solo() { snd.unlock(); net = lone(); const seed = Q.has('seed') ? +Q.get('seed') : (Math.random() * 1e9) | 0; begin({ net, host: true, seed, roster: makeRoster([me('me')], seed) }); }

// --- stanza
async function join(code, host) {
  snd.unlock(); show('room'); $('#rcode b').textContent = code; $('#rlist').textContent = ''; $('#rposti').innerHTML = '<i class="on"></i>' + '<i></i>'.repeat(NP - 1); $('#rGo').hidden = !host; $('#rmsg').textContent = host ? 'Dai il codice ai tuoi amici. I posti vuoti li prendono i bot.' : 'Cerco la stanza…'; const r = room = { code, host, pl: new Map(), on: true };
  try { net = await createNet(code, Q.get('net') || 'p2p'); } catch (e) { console.error(e); $('#rmsg').textContent = 'Rete non disponibile. Riprova tra poco.'; return; } if (room !== r) { net.leave(); return; } const N = net; r.pl.set(N.id, me(N.id)); const draw = () => { const u = $('#rlist'); u.textContent = ''; for (const p of r.pl.values()) { const l = document.createElement('li'); l.textContent = p.name; if (p.pid === N.id) l.className = 'me'; u.appendChild(l); } [...$('#rposti').children].forEach((x, i) => x.classList.toggle('on', i < r.pl.size)); }; draw();
  const hi = (to) => N.send('hi', me(N.id), to); N.onJoin((id) => { if (room === r) hi(id); }); N.onLeave((id) => { r.pl.delete(id); if (room === r && !G) { draw(); if (r.hid === id) $('#rmsg').textContent = 'Chi ospitava è uscito.'; } });
  N.on('hi', (m, f) => { if (!m || typeof m !== 'object') return; if (r.pl.size >= NP) return; r.pl.set(f, { pid: f, name: String(m.name || 'Soldato').slice(0, 14), e: pulisci(m.e) }); if (!G) draw(); if (r.host) N.send('lb', { host: N.id, run: !!G && !G.over }, f); });
  N.on('lb', (m, f) => { r.hid = f; if (!r.host && !G) $('#rmsg').textContent = m.run ? 'Partita in corso: entri alla prossima.' : 'Dentro. Si parte quando chi ospita preme Inizia.'; });
  N.on('go', (m) => { if (r.host || room !== r || !Array.isArray(m.roster) || !m.roster.some((p) => p.pid === N.id)) return; begin({ net: N, host: false, seed: m.seed, roster: m.roster }); }); hi();
}
function goRoom() { if (!room || !net || !room.host) return; const seed = (Math.random() * 1e9) | 0, roster = makeRoster([...room.pl.values()].slice(0, NP), seed); net.send('go', { seed, roster }); begin({ net, host: true, seed, roster }); }

// --- menu
function ui() {
  const nk = $('#nick'); nk.value = store.get('nick', ''); nk.placeholder = 'Soldato'; nk.onchange = () => store.set('nick', nk.value.trim()); document.addEventListener('click', (e) => { if (e.target.closest('button')) snd.ui.click(); }); document.addEventListener('pointerdown', () => snd.unlock(), { passive: true });
  $('#mSolo').onclick = solo; $('#mHost').onclick = () => join(makeCode(), true); const jn = () => { const c = $('#code').value.trim().toUpperCase(); if (c.length === 5) join(c, false); else { $('#code').focus(); $('#code').placeholder = '5 LETTERE'; } }; $('#mJoin').onclick = jn; $('#code').onkeydown = (e) => { if (e.key === 'Enter') jn(); };
  $('#rGo').onclick = goRoom; $('#rBack').onclick = toMenu; $('#rCopy').onclick = () => { const u = `${location.origin}${location.pathname}?s=${room.code}`; if (navigator.share && I.touch) navigator.share({ title: 'Ultima Zona', url: u }).catch(() => {}); else navigator.clipboard.writeText(u).then(() => { $('#rCopy').textContent = 'Copiato'; setTimeout(() => { $('#rCopy').textContent = 'Copia link'; }, 1500); }).catch(() => {}); };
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
  row('Volume', rng(opt, 'vol', 0, 1, () => snd.setVol(opt.vol))); row('Numeri del danno', sw(opt, 'numeri'));
  if (mobile) {
    const m = document.createElement('button'); m.className = 'vai'; m.textContent = 'Sposta e ingrandisci i tasti'; m.onclick = () => { show(null); modifica(() => { opts(); show('set'); }); };
    capo('Comandi'); row('Disposizione', m); row('Sparo automatico', scelta(OPT, 'autofire', [[false, 'No'], [true, 'Sul nemico']])); row('Tasto di fuoco destro', scelta(OPT, 'tiro', [[0, 'Spara'], [1, 'Mira e spara'], [2, 'Per arma']])); row('Tasto di fuoco sinistro', sw(OPT, 'sin', disponi)); row('Tasto di fuoco fermo', sw(OPT, 'fuocoFisso')); row('Levetta ferma', sw(OPT, 'fissa')); row('Mira tenendo premuto', sw(OPT, 'adsHold')); row('Aiuto alla mira', sw(OPT, 'assist')); row('Vibrazione', sw(opt, 'vibra'));
  }
  capo('Visuale'); row('Sensibilità', rng(OPT, 'sens', .3, 2.5)); row('Sensibilità in mira', rng(OPT, 'adsSens', .3, 1.5)); row('Sensibilità col cannocchiale', rng(OPT, 'otSens', .4, 2)); if (mobile) { row('Rotazione', scelta(OPT, 'acc', [[false, 'Costante'], [true, 'Accelerata']])); row('Giroscopio', scelta(OPT, 'giro', [[0, 'No'], [1, 'In mira'], [2, 'Sempre']], async (v) => !v || await permesso())); row('Sensibilità giroscopio', rng(OPT, 'giroS', .3, 3)); } row('Asse verticale invertito', sw(OPT, 'inv'));
}
function help() { const l = I.touch ? [['Levetta', 'Muoviti. Portala in avanti fino al bordo del cerchio e corri'], ['Metà destra', 'Guardati attorno, anche tenendo premuto il fuoco'], ['Fuoco destro', 'Con fucili e mitragliatrice alza anche la mira; con pistole, mitraglietta e doppiette spara dall\'anca'], ['Fuoco sinistro', 'Spara sempre dall\'anca'], ['Mirino', 'Prendi la mira'], ['Abbassati mentre corri', 'Scivolata'], ['Riparo', 'Compare quando sei accanto a un angolo, uno stipite o un muretto: ti mette a ridosso. Mira o spara e ti sporgi, lascia e torni nascosto'], ['Giubbotto', 'Metti una piastra: tre piastre, 150 di corazza'], ['Omino con la nota, in alto', 'Apre la ruota delle emote: tocca uno spicchio, o trascina il dito fino a lui e lascia. Si scelgono nel negozio'], ['Riquadri delle armi', 'Tocca per cambiare arma'], ['Mappa', 'Tocca il riquadro in alto a destra'], ['Munizioni e piastre', 'Si raccolgono da sole passandoci sopra'], ['Impostazioni', 'Sposta, ingrandisci o schiarisci ogni tasto']] : [['W A S D', 'Muoviti'], ['Maiusc', 'Corri'], ['C o Ctrl', 'Abbassati, in corsa scivoli'], ['Spazio', 'Salta, lanciati dall\'aereo'], ['X', 'Riparo dietro angoli, stipiti e muretti: mira o spara per sporgerti'], ['Mouse', 'Sinistro spara, destro mira'], ['1 2, rotella', 'Cambia arma'], ['E', 'Raccogli arma'], ['R', 'Ricarica'], ['V', 'Metti una piastra'], ['B', 'Ruota delle emote: tieni premuto, punta col mouse e lascia, oppure 1-6'], ['M', 'Mappa'], ['Esc', 'Pausa']]; $('#helpt').innerHTML = l.map(([a, b]) => `<b>${a}</b><span>${b}</span>`).join(''); }
snd.setVol(opt.vol);
