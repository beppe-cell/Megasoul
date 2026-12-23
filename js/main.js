// Avvio: caricamento, menu, stanze, ciclo di disegno, qualita' adattiva.
import * as THREE from 'three';
import { makeRenderer, makeSky, DynShadow, U, vento } from './gfx.js';
import { Bagliore } from './bagliore.js';
import { World } from './world.js';
import { loadModels, fetchAll } from './models.js';
import { Soldier, clamp, damp, lerp } from './soldier.js';
import { initRig } from './pose.js';
import { ViewModel } from './viewmodel.js';
import { FX } from './fx.js';
import { Hud, icons } from './hud.js';
import { Game, makeRoster, NP } from './game.js';
import { Negozio } from './negozio.js';
import { pulisci } from './skin.js';
import { WEAPONS, WK, RARITY } from './weapons.js';
import { I, S as OPT, initInput, resetInput, act } from './input.js';
import { disponi, modifica, permesso } from './touch.js';
import { createNet, makeCode } from './net.js';
import * as snd from './audio.js';

const $ = (s) => document.querySelector(s), Q = new URLSearchParams(location.search);
const store = { get(k, d) { try { const v = localStorage.getItem('uz-' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem('uz-' + k, JSON.stringify(v)); } catch (e) { /* senza memoria va lo stesso */ } } };
const err = (t) => { const e = $('#err'); e.textContent = t; e.hidden = false; }; addEventListener('error', (e) => { if (!document.body.classList.contains('ready')) err('Qualcosa non va: ' + (e.message || 'caricamento interrotto') + '. Ricarica la pagina.'); }); addEventListener('unhandledrejection', (e) => { console.error(e.reason); if (!document.body.classList.contains('ready')) err('Caricamento interrotto. Controlla la rete e ricarica la pagina.'); });
$('#ver').textContent = window.VER || '';

const mobile = matchMedia('(pointer: coarse)').matches, opt = { q: mobile ? 1 : 2, vibra: true, numeri: true, vol: .8, ...store.get('opt', {}) }; Object.assign(OPT, store.get('ctl', {}));
const QL = [{ n: 'Bassa', aa: false, normals: false, tex: 512, sky: 512, aniso: 2, detail: 32, lod: 22, px: 1, sh: false, erba: [13, .30], cose: [3, 13, 3, 14] }, { n: 'Media', aa: true, normals: true, tex: 1024, sky: 1024, aniso: 4, detail: 48, lod: 34, px: 1.6, sh: true, erba: [22, .62], cose: [6, 20, 5, 28], alone: true }, { n: 'Alta', aa: true, normals: true, tex: 1024, aniso: 8, detail: 75, lod: 50, px: 2, sh: true, erba: [32, 1], cose: [9, 30, 8, 45], alone: true, rilievo: true }];
const shop = new Negozio(store), q = { ...QL[clamp((Q.has('q') ? Q.get('q') : opt.q) | 0, 0, 2)] }; if (Q.has('px')) q.px = +Q.get('px');

const cv = $('#view'), R = makeRenderer(cv, q), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(70, 1, .08, 1900); const world = new World(q), shadow = q.sh ? new DynShadow() : null, alone = q.alone ? new Bagliore(R, q.aa ? 4 : 0) : null; if (alone) U.uAl.value = 1; let scale = 1, G = null, hud, vm, fx, net = null, room = null, last = 0, state = 'load', bg = null;
function size() { const w = innerWidth, h = innerHeight; const d = Math.min(devicePixelRatio || 1, q.px); R.setPixelRatio(alone ? d : d * scale); R.setSize(w, h, false); if (alone) alone.size(w * d, h * d, scale); cam.aspect = w / h; cam.updateProjectionMatrix(); if (fx) fx.pm.material.uniforms.uH.value = (alone ? alone.rt.height : R.domElement.height) * .5; } addEventListener('resize', size); size();

const show = (id) => { for (const s of document.querySelectorAll('section')) if (s.id !== 'load') s.classList.toggle('on', s.id === id); };
const playing = () => state === 'game' && !document.querySelector('section.on:not(#load)');

(async () => {
  const TOT = 25.1e6; let got = 0; const pr = (n) => { got += n; $('.bar i').style.width = Math.min(96, got / TOT * 100) + '%'; };
  const msg = $('#lmsg'); let wg = 0; await Promise.all([world.load(R, (n) => { pr(n - wg); wg = n; }), loadModels(pr)]); msg.textContent = 'Accendo le luci'; await new Promise((r) => setTimeout(r, 20));
  initRig(); scene.add(world.group); world.lightPlants(); scene.add(makeSky(R, q.sky)); vm = new ViewModel(); fx = new FX(scene, world); const im = new Image(); im.src = 'assets/ui/map.webp' + (window.ASSET_V || ''); await im.decode().catch(() => {}); hud = new Hud(im, world.half); hud.show = show; hud.paga = (g, posto) => shop.paga(g, posto); hud.pads = world.man.pads; for (const k of WK) icons[k] = `assets/ui/armi/${k}.webp${window.ASSET_V || ''}`; size(); menuScene();
  ui(); initInput({ playing, store, arma: () => G && G.wp, lock: () => cv.requestPointerLock && cv.requestPointerLock() }); show('menu'); state = 'menu'; document.body.classList.add('ready'); $('.bar i').style.width = '100%'; $('#load').classList.add('out'); setTimeout(() => $('#load').classList.remove('on'), 550); setTimeout(fetchAll, 600);
  const c = (Q.get('s') || '').toUpperCase(); if (c.length === 5) { $('#code').value = c; if (Q.has('auto')) join(c, false); } if (Q.has('solo')) solo(); Object.assign(window, { __uz: { get G() { return G; }, world, cam, R, vm, fx, hud, U, THREE, I, OPT, act, scene, info: () => R.info.render } }); requestAnimationFrame(loop);
})();

// --- sfondo del menu: il borgo, un soldato in primo piano
function menuScene() { if (!bg) { bg = { s: new Soldier({ e: shop.e }), t: 0 }; bg.s.setWeapon('falco'); bg.s.root.position.set(95, world.height(95, 125.5), 125.5); } scene.add(bg.s.root); bg.s.root.visible = true; bg.t = 0; U.uZone.value.w = 0; U.uShadowOn.value = 0; vm.set(null); }
function menuFrame(dt) {
  const b = bg, p = b.s.root.position, por = cam.aspect < 1; b.t += dt; U.uTime.value += dt; const A = (por ? 82 : 101) * Math.PI / 180 + Math.sin(b.t * .11) * .05, B = A - (por ? 0 : .20 * Math.min(1.2, cam.aspect / 1.78)), D = por ? 4.4 : 3.1;
  b.s.root.rotation.y = Math.atan2(Math.sin(B), Math.cos(B)) + .38 + Math.sin(b.t * .25) * .05; b.s.update({ v: [0, 0], pitch: Math.sin(b.t * .4) * .03, ground: 1, ads: (b.t % 13) > 9 }, dt); b.s.light(world, p, dt);
  cam.position.set(p.x - Math.sin(B) * D, p.y + 1.38, p.z - Math.cos(B) * D); cam.position.y = Math.max(cam.position.y, world.height(cam.position.x, cam.position.z) + .5); cam.lookAt(cam.position.x + Math.sin(A) * 5, cam.position.y + (por ? -.95 : .05), cam.position.z + Math.cos(A) * 5); if (cam.fov !== 48) { cam.fov = 48; cam.updateProjectionMatrix(); } cam.updateMatrixWorld();
}

// --- ciclo
let acc = 0, frames = 0, slow = 0;
function loop(t) {
  requestAnimationFrame(loop); let dt = Math.min(.05, (t - last) / 1000 || .016); last = t; if (document.hidden && !Q.has('bgrun')) return; frame(dt);
  // qualita' adattiva: se non regge i 50 fotogrammi abbassa la risoluzione, poi la rialza
  acc += dt; frames++; if (acc > 1.5) { const f = frames / acc; acc = frames = 0; if (state === 'game' && !Q.has('px')) { const o = scale; if (f < 48 && scale > .55) scale = Math.max(.55, scale * (f < 32 ? .8 : .9)); else if (f > 57 && scale < 1) { if (++slow > 3) { scale = Math.min(1, scale * 1.06); slow = 0; } } else slow = 0; if (o !== scale) size(); } }
}
function frame(dt) {
  if (G) { G.update(dt); hud.update(dt); } else if (shop.on) shop.frame(dt); else if (bg) menuFrame(dt); vento(U.uTime.value); cam.updateMatrixWorld(); world.cull(cam, clamp(70 / cam.fov, .8, 3.2), G && G.me.alive && G.me.mode === 'ground' ? G.B.p : null); R.info.reset();
  if (shadow) { let on = !G; if (G) for (const p of G.pl) if (p.sol.root.visible && p.sol.root.position.distanceToSquared(cam.position) < 900) { on = true; break; } if (on) { cam.getWorldDirection(sv).setY(0).normalize().multiplyScalar(G ? 12 : 2).add(cam.position); sv.y = Math.max(world.height(sv.x, sv.z), cam.position.y - 6); shadow.render(R, scene, sv); } else U.uShadowOn.value = 0; }
  if (alone) alone.apri(); R.setClearColor(0x9fb4c4, 1); R.clear(); R.render(scene, cam); if (G && G.me.alive && G.me.mode === 'ground' && vm.w && !G.scoped) { R.clearDepth(); R.render(vm.scene, vm.cam); } if (alone) alone.chiudi(cam);
}
const sv = new THREE.Vector3(); window.__frame = frame;

// --- partita
function begin(o) { if (bg) scene.remove(bg.s.root); resetInput(); if (G) G.dispose(); vm.set(null); vm.vesti(shop.e); state = 'game'; show(null); G = new Game({ w: world, scene, cam, vm, fx, hud, opt, ...o }); snd.unlock(); if (!I.touch) { try { const p = cv.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* serve un clic */ } } if (I.touch && document.documentElement.requestFullscreen && !Q.has('nofs')) document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(() => {}); }
function toMenu() { if (G) { G.dispose(); G = null; } hud.stop(); if (net) { try { net.leave(); } catch (e) { /* gia' chiusa */ } net = null; } room = null; resetInput(); if (document.pointerLockElement) document.exitPointerLock(); state = 'menu'; scale = 1; size(); menuScene(); snd.ambient(0, 0, 0); show('menu'); }
const nick = () => ($('#nick').value.trim() || 'Soldato').slice(0, 14), me = (id) => ({ pid: id, name: nick(), e: shop.e });
const lone = () => ({ id: 'me', send() {}, on() {}, onJoin() {}, onLeave() {}, peers: () => [], leave() {} });
function solo() { snd.unlock(); net = lone(); const seed = Q.has('seed') ? +Q.get('seed') : (Math.random() * 1e9) | 0; begin({ net, host: true, seed, roster: makeRoster([me('me')], seed) }); }

// --- stanza
async function join(code, host) {
  snd.unlock(); show('room'); $('#rcode b').textContent = code; $('#rlist').textContent = ''; $('#rGo').hidden = !host; $('#rmsg').textContent = host ? 'Dai il codice ai tuoi amici. I posti vuoti li prendono i bot.' : 'Cerco la stanza…'; const r = room = { code, host, pl: new Map(), on: true };
  try { net = await createNet(code, Q.get('net') || 'p2p'); } catch (e) { console.error(e); $('#rmsg').textContent = 'Rete non disponibile. Riprova tra poco.'; return; } if (room !== r) { net.leave(); return; } const N = net; r.pl.set(N.id, me(N.id)); const draw = () => { const u = $('#rlist'); u.textContent = ''; for (const p of r.pl.values()) { const l = document.createElement('li'); l.textContent = p.name; if (p.pid === N.id) l.className = 'me'; u.appendChild(l); } }; draw();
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
  shop.salva(); $('#mShop').onclick = () => { show('shop'); shop.apri({ scene, cam, world, bg, vm }); }; $('#shX').onclick = () => { shop.chiudi(); show('menu'); };
  $('#mArs').onclick = () => { arsenal(); show('ars'); }; $('#mSet').onclick = () => { opts(); show('set'); }; $('#mHelp').onclick = () => { help(); show('help'); }; for (const b of document.querySelectorAll('.back')) b.onclick = () => show(state === 'game' ? 'pause' : 'menu');
  $('#pGo').onclick = () => { show(null); if (!I.touch) cv.requestPointerLock(); }; $('#pSet').onclick = () => { opts(); show('set'); }; $('#pQuit').onclick = toMenu; $('#oMenu').onclick = toMenu; $('#oWatch').onclick = () => { show(null); G.specT = 9; if (!G.spec || !G.spec.alive) G.nextSpec(1); hud.watch(G.spec); $('#specbar').hidden = false; }; $('#sPrev').onclick = () => G.nextSpec(-1); $('#sNext').onclick = () => G.nextSpec(1); $('#sQuit').onclick = toMenu;
  for (const [id, i] of [['#g0', 0], ['#g1', 1]]) $(id).addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); act('w' + i); }, { passive: false });
  const pump = () => { if (state === 'game' && G) { const l = I.q; for (let i = l.length - 1; i >= 0; i--) { const a = l[i]; if (a === 'pause' || a === 'unlock') { l.splice(i, 1); if (playing()) { if (!$('#big').hidden) hud.toggleMap(); else { show('pause'); I.fire = false; if (document.pointerLockElement) document.exitPointerLock(); } } } else if (a === 'map') { l.splice(i, 1); hud.toggleMap(); } } } requestAnimationFrame(pump); }; pump();
}
function arsenal() { const b = $('#cards'); if (b.children.length) return; const bar = (n, v) => `<li>${n}<i style="--v:${Math.round(clamp(v, .04, 1) * 100)}%"></i></li>`; b.innerHTML = WK.map((k) => { const w = WEAPONS[k]; return `<div class="card"><img src="${icons[k]}" alt="" loading="lazy"><h3>${w.n}<small>${w.t}</small></h3><ul>${bar('Danno', w.dmg * (w.pellets || w.burst || 1) / 150)}${bar('Cadenza', w.rpm / 900)}${bar('Portata', w.r1 / 260)}${bar('Controllo', 1 - w.kick[0] / 5.4)}${bar('Rapidità', 1.25 - w.adsT * 3)}</ul><p>${w.pro}.</p><p class="c">${w.con}.</p></div>`; }).join(''); }
function opts() {
  const b = $('#opts'); b.textContent = ''; const row = (t, n) => { const d = document.createElement('div'); d.className = 'op'; const s = document.createElement('span'); s.textContent = t; d.append(s, n); b.appendChild(d); }; const save = () => { store.set('opt', opt); store.set('ctl', OPT); };
  const rng = (o, k, a, c, f) => { const i = document.createElement('input'); i.type = 'range'; i.min = a; i.max = c; i.step = .05; i.value = o[k]; i.oninput = () => { o[k] = +i.value; if (f) f(); save(); }; return i; }, sw = (o, k, f) => { const x = document.createElement('button'); x.className = 'sw' + (o[k] ? ' on' : ''); x.setAttribute('role', 'switch'); x.setAttribute('aria-checked', !!o[k]); x.onclick = () => { o[k] = !o[k]; x.classList.toggle('on', o[k]); x.setAttribute('aria-checked', o[k]); if (f) f(); save(); }; return x; };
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
function help() { const l = I.touch ? [['Levetta', 'Muoviti. Spingi in alto per correre; portala fino alla freccia e lascia: corri senza tenerla'], ['Metà destra', 'Guardati attorno, anche tenendo premuto il fuoco'], ['Fuoco destro', 'Con fucili e mitragliatrice alza anche la mira; con pistole, mitraglietta e doppiette spara dall\'anca'], ['Fuoco sinistro', 'Spara sempre dall\'anca'], ['Mirino', 'Prendi la mira'], ['Abbassati mentre corri', 'Scivolata'], ['Riparo', 'Diventa verde vicino a un angolo, uno stipite o un muretto: ti mette a ridosso. Mira o spara e ti sporgi, lascia e torni nascosto'], ['Giubbotto', 'Metti una piastra: tre piastre, 150 di corazza'], ['Riquadri delle armi', 'Tocca per cambiare arma'], ['Mappa', 'Tocca il riquadro in alto a destra'], ['Munizioni e piastre', 'Si raccolgono da sole passandoci sopra'], ['Impostazioni', 'Sposta, ingrandisci o schiarisci ogni tasto']] : [['W A S D', 'Muoviti'], ['Maiusc', 'Corri'], ['C o Ctrl', 'Abbassati, in corsa scivoli'], ['Spazio', 'Salta, lanciati dall\'aereo'], ['X', 'Riparo dietro angoli, stipiti e muretti: mira o spara per sporgerti'], ['Mouse', 'Sinistro spara, destro mira'], ['1 2, rotella', 'Cambia arma'], ['E', 'Raccogli arma'], ['R', 'Ricarica'], ['V', 'Metti una piastra'], ['M', 'Mappa'], ['Esc', 'Pausa']]; $('#helpt').innerHTML = l.map(([a, b]) => `<b>${a}</b><span>${b}</span>`).join(''); }
snd.setVol(opt.vol);
