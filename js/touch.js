// Comandi a tocco: disposizione dei tasti, gesti, giroscopio e pannello per spostarli.
import { I, act, S } from './input.js';

const $ = (s) => document.querySelector(s), clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
// Dove sta ogni tasto: lato di appoggio, distanza del centro dal lato e dal fondo, diametro. Misure pensate per uno schermo alto 390
// (orizzontale) o largo 390 (verticale); `u` le adatta agli altri. Il pollice destro riposa sul fuoco e trova attorno mira, salto,
// abbassati, ricarica e riparo; il sinistro ha la levetta e, sopra, il secondo fuoco. Il lato 'a' parte dal tasto di pausa, in pixel
// veri come lui: l'emote sta li' accanto, lontana dai tasti che servono combattendo.
const POSTI = {
  l: { base: ['l', 122, 100, 122], bFireL: ['l', 50, 188, 66], bFire: ['r', 108, 100, 80], bAds: ['r', 64, 177, 56], bJump: ['r', 34, 112, 50], bCrouch: ['r', 98, 32, 48], bReload: ['r', 172, 58, 46], bPlate: ['r', 224, 34, 46], bCover: ['r', 180, 116, 50], bEmote: ['a', -56, 0, 46], guns: ['c', 0, 57, 0] },
  p: { base: ['l', 94, 150, 122], bFireL: ['l', 46, 262, 62], bFire: ['r', 86, 150, 78], bAds: ['r', 92, 236, 54], bJump: ['r', 32, 198, 50], bCrouch: ['r', 32, 108, 50], bReload: ['r', 112, 74, 46], bPlate: ['r', 172, 98, 46], bCover: ['r', 160, 160, 50], bEmote: ['a', 0, 56, 46], guns: ['c', 0, 327, 0] },
};
export const NOMI = { base: 'Levetta', bFireL: 'Fuoco sinistro', bFire: 'Fuoco', bAds: 'Mira', bJump: 'Salto', bCrouch: 'Abbassati', bReload: 'Ricarica', bPlate: 'Piastra', bCover: 'Riparo', bEmote: 'Emote', guns: 'Armi' };
let u = 1, verso = 'l', safe = [0, 0, 0, 0], store = null, posti = { l: {}, p: {} };
const centro = {};                                            // centro di ogni tasto in pixel, per la levetta e per il pannello

export function disponi() {
  const W = innerWidth, H = innerHeight, r = getComputedStyle(document.documentElement), px = (k) => parseFloat(r.getPropertyValue(k)) || 0; verso = W >= H ? 'l' : 'p'; u = clamp(verso === 'l' ? Math.min(H / 390, W / 760) : Math.min(W / 390, H / 760), .80, 1.35);
  const m = $('#metro'); if (m) { const c = getComputedStyle(m); safe = [parseFloat(c.paddingLeft) || 0, parseFloat(c.paddingRight) || 0, parseFloat(c.paddingBottom) || 0, parseFloat(c.paddingTop) || 0]; }
  document.documentElement.style.setProperty('--u', u + 'px'); document.body.classList.toggle('verticale', verso === 'p'); document.body.classList.toggle('noL', !S.sin);
  for (const [id, [lato, x, y, d]] of Object.entries(POSTI[verso])) {
    const e = $('#' + id), q = posti[verso][id] || {}, s = q.s || 1; if (!e) continue; let cx = (lato === 'l' ? safe[0] + x * u : lato === 'r' ? W - safe[1] - x * u : lato === 'a' ? W - safe[1] - 144 * u - 41 + x : W / 2) + (q.x || 0) * W, cy = (lato === 'a' ? safe[3] + 32 + y : H - safe[2] - y * u) + (q.y || 0) * H;
    const v = lato === 'a' ? 1 : u, R = d ? d * v * s / 2 : 23 * u, RX = d ? R : Math.min(W * .42, 122 * u * s); cx = clamp(cx, RX + 2, W - RX - 2); cy = clamp(cy, R + 2, H - R - 2); centro[id] = [cx, cy, d ? R : RX, d ? R : 23 * u * s];
    e.style.left = cx + 'px'; e.style.top = cy + 'px'; e.style.setProperty('--s', s); e.style.setProperty('--o', q.o ?? 1); if (d) e.style.setProperty('--d', d * v * s + 'px');
  }
}

export function initTouch(ui) {
  store = ui.store; const p = store.get('posti', null); if (p && p.l && p.p) { posti = p; if (!p.v) { delete p.l.bEmote; delete p.p.bEmote; } } posti.v = 2;   // dalla 1.14.0 l'emote parte da un altro posto
  disponi(); addEventListener('resize', disponi); addEventListener('orientationchange', () => setTimeout(disponi, 250));
  const stick = $('#stick'), look = $('#look'), base = $('#base'), knob = $('#knob'), dita = new Map(); let sid = null, sx = 0, sy = 0;
  const cl = (e, c, on) => { if (e.classList.contains(c) !== !!on) e.classList.toggle(c, !!on); };

  // --- levetta: nasce sotto il pollice (o resta al suo posto); quando il pomello tocca il bordo del cerchio, in avanti, si corre
  const riposo = () => { base.style.left = centro.base[0] + 'px'; base.style.top = centro.base[1] + 'px'; };
  const ferma = () => { I.mx = I.my = 0; I.sprint = false; knob.style.transform = ''; cl(base, 'run', 0); };
  ui.fermaLevetta = ferma;
  stick.addEventListener('touchstart', (e) => {
    e.preventDefault(); if (sid !== null) return; const t = e.changedTouches[0]; sid = t.identifier; ferma(); if (S.fissa) [sx, sy] = centro.base; else { sx = t.clientX; sy = t.clientY; base.style.left = sx + 'px'; base.style.top = sy + 'px'; } cl(base, 'on', 1); muovi(t);
  }, { passive: false });
  const muovi = (t) => {
    let dx = t.clientX - sx, dy = t.clientY - sy; const m = 50 * u * (parseFloat(base.style.getPropertyValue('--s')) || 1); let l = Math.hypot(dx, dy);
    if (!S.fissa && l > m * 2.3) { const q = (l - m * 2.3) / l; sx += dx * q; sy += dy * q; base.style.left = sx + 'px'; base.style.top = sy + 'px'; dx -= dx * q; dy -= dy * q; l = m * 2.3; }
    // il passo pieno arriva a quattro quinti del raggio, poi il bordo: da li' alla corsa. Per smettere si torna un po' piu' dentro, cosi' il pollice puo' tremare
    const x = l ? dx / l : 0, y = l ? dy / l : 0, k = l < m * .12 ? 0 : Math.min(1, l / (m * .8)), p = Math.min(1, l / m); I.mx = x * k; I.my = -y * k; I.sprint = l > m * (I.sprint ? .86 : .96) && y < -.3; knob.style.transform = `translate(${x * p * m}px,${y * p * m}px)`; cl(base, 'run', I.sprint);
  };
  stick.addEventListener('touchmove', (e) => { e.preventDefault(); for (const t of e.changedTouches) if (t.identifier === sid) muovi(t); }, { passive: false });
  const molla = (e) => { for (const t of e.changedTouches) if (t.identifier === sid) { sid = null; cl(base, 'on', 0); ferma(); riposo(); } };
  stick.addEventListener('touchend', molla); stick.addEventListener('touchcancel', molla);

  // --- visuale: tutta la parte destra, anche partendo dai tasti. La velocita' del dito conta in pixel al secondo: cosi' e' uguale a 60 e a 120 Hz
  const gira = (el, giu, su, segue) => {
    el.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); for (const t of e.changedTouches) dita.set(t.identifier, [t.clientX, t.clientY, e.timeStamp, t.clientX, t.clientY]); if (giu) giu(e); }, { passive: false });
    el.addEventListener('touchmove', (e) => {
      e.preventDefault(); for (const t of e.changedTouches) {
        const p = dita.get(t.identifier); if (!p) continue; const dx = t.clientX - p[0], dy = t.clientY - p[1], v = Math.hypot(dx, dy) / Math.max(4, e.timeStamp - p[2]), a = S.acc ? 1 + Math.min(1.1, v / 1.55) * (I.ads || I.adsF ? .45 : 1) : 1.35;   // in mira il dito accelera meno: conta la precisione
         I.lx += dx * a * .0042 * S.sens; I.ly += dy * a * .0036 * S.sens; p[0] = t.clientX; p[1] = t.clientY; p[2] = e.timeStamp;
        if (segue && !S.fuocoFisso) { let x = t.clientX - p[3], y = t.clientY - p[4]; const l = Math.hypot(x, y), m = 44 * u; if (l > m) { x *= m / l; y *= m / l; } el.style.translate = `${x}px ${y}px`; }
      }
    }, { passive: false });
    const up = (e) => { for (const t of e.changedTouches) dita.delete(t.identifier); if (segue) el.style.translate = ''; if (su) su(e); }; el.addEventListener('touchend', up); el.addEventListener('touchcancel', up);
  };
  gira(look);

  // --- fuoco. Destro: dall'anca, oppure alza la mira e spara appena e' in linea; col fucile di precisione spara quando si lascia. Sinistro: sempre dall'anca.
  const giu = new Set(); let tMira = 0;
  const mira = () => { const w = ui.arma(); return !!w && (S.tiro === 1 || S.tiro === 2 && !!w.mira); }, lascia = () => { const w = ui.arma(); return !!w && !!w.scope && w.mech === 'lever'; };
  const fuoco = (id, dx) => { const el = $(id); let m = false, l = false; gira(el, () => { clearTimeout(tMira); giu.add(id); m = dx && mira(); l = m && lascia(); I.adsF = m; if (!l) { I.fire = true; act('press'); } cl(el, 'on', 1); }, () => { giu.delete(id); if (!giu.size) I.fire = false; if (l && giu.size === 0) act('press'); if (m) tMira = setTimeout(() => { I.adsF = false; }, 280); cl(el, 'on', 0); }, dx); };
  fuoco('#bFire', true); fuoco('#bFireL', false);
  const salto = $('#bJump'); gira(salto, () => { I.jump = true; cl(salto, 'on', 1); }, () => { I.jump = false; cl(salto, 'on', 0); });
  gira($('#bAds'), () => { I.ads = S.adsHold ? true : !I.ads; }, () => { if (S.adsHold) I.ads = false; });
  gira($('#bCrouch'), () => { I.crouch = !I.crouch; });
  for (const [id, a] of [['#bReload', 'reload'], ['#bPlate', 'plate'], ['#bCover', 'riparo']]) { const el = $(id); gira(el, () => { act(a); cl(el, 'on', 1); }, () => cl(el, 'on', 0)); }
  for (const [id, a] of [['#g0', 'w0'], ['#g1', 'w1'], ['#bUse', 'use'], ['#bDrop', 'use']]) $(id).addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); act(a); }, { passive: false });

  // --- emote: un tocco apre la ruota e la lascia aperta; trascinando fino a uno spicchio e lasciando parte subito
  { const el = $('#bEmote'); let id = null, x0 = 0, y0 = 0, via = false; const mio = (e) => { for (const t of e.changedTouches) if (t.identifier === id) return t; return null; };
    el.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); const t = e.changedTouches[0], r = ui.ruota; cl(el, 'on', 1); if (r.on) { r.chiudi(); return; } if (!ui.balla()) return; r.apri(); id = t.identifier; x0 = t.clientX; y0 = t.clientY; via = false; }, { passive: false });
    el.addEventListener('touchmove', (e) => { e.preventDefault(); const t = mio(e); if (!t) return; via ||= Math.hypot(t.clientX - x0, t.clientY - y0) > 24 * u; if (via) ui.ruota.punta(t.clientX, t.clientY); }, { passive: false });
    const su = (e) => { cl(el, 'on', 0); if (!mio(e)) return; id = null; if (via && ui.ruota.on && ui.ruota.s >= 0) ui.ruota.scegli(); }; el.addEventListener('touchend', su); el.addEventListener('touchcancel', su); }

  // --- giroscopio: gli assi del telefono girano con l'orientamento dello schermo
  addEventListener('devicemotion', (e) => {
    const r = e.rotationRate; if (!r || !S.giro || !ui.playing() || S.giro === 1 && !(I.ads || I.adsF)) return; const a = ((screen.orientation ? screen.orientation.angle : window.orientation) || 0) * Math.PI / 180, dt = Math.min(.05, e.interval > 1 ? e.interval / 1000 : e.interval || .016), k = dt * Math.PI / 180 * S.giroS, s = Math.sin(a), c = Math.cos(a), x = r.alpha || 0, y = r.beta || 0; // gradi al secondo attorno agli assi del telefono: alpha x (verso destra), beta y (verso l'alto)
    I.lx -= (x * s + y * c) * k; I.ly -= (x * c - y * s) * k;
  });
  if (S.giro) addEventListener('touchend', () => permesso(), { once: true });
}
// iPhone chiede il permesso, e solo dopo un tocco
export async function permesso() { const D = window.DeviceMotionEvent; if (!D) return false; if (!D.requestPermission) return true; try { return await D.requestPermission() === 'granted'; } catch (e) { return false; } }

// --- pannello per spostare i tasti: si trascinano, si ingrandiscono, si schiariscono. Vale per il verso in cui si tiene il telefono.
export function modifica(fine) {
  const hud = $('#hud'), ed = $('#edit'), prima = JSON.stringify(posti), era = hud.hidden; let sel = 'bFire', pid = null, ox = 0, oy = 0;
  const q = () => posti[verso][sel] ||= {}, segna = () => { for (const id of Object.keys(NOMI)) $('#' + id).classList.toggle('sel', id === sel); $('#edN').textContent = NOMI[sel]; $('#edS').value = q().s || 1; $('#edO').value = q().o ?? 1; };
  hud.hidden = false; hud.classList.add('edit'); document.body.classList.add('editing'); ed.hidden = false; disponi(); segna();
  const vicino = (x, y) => { let b = null, bd = 1e9; for (const id of Object.keys(NOMI)) { if (id === 'bFireL' && !S.sin) continue; const [cx, cy, rx, ry] = centro[id], d = Math.hypot(Math.max(0, Math.abs(x - cx) - (id === 'guns' ? rx : 0)), Math.max(0, Math.abs(y - cy) - (id === 'guns' ? ry : 0))) / (id === 'guns' ? 30 : rx); if (d < 1.15 && d < bd) { bd = d; b = id; } } return b; };
  const down = (e) => { if (e.target.closest('#edB')) return; e.preventDefault(); const id = vicino(e.clientX, e.clientY); if (!id) return; sel = id; pid = e.pointerId; ox = e.clientX - centro[id][0]; oy = e.clientY - centro[id][1]; segna(); try { ed.setPointerCapture(pid); } catch (x) { /* dito gia' alzato */ } };
  const move = (e) => { if (e.pointerId !== pid) return; const a = centro[sel], o = q(), k = clamp(e.clientX - ox, a[2] + 2, innerWidth - a[2] - 2), j = clamp(e.clientY - oy, a[3] + 2, innerHeight - a[3] - 2); o.x = (o.x || 0) + (k - a[0]) / innerWidth; o.y = (o.y || 0) + (j - a[1]) / innerHeight; disponi(); };
  const up = (e) => { if (e.pointerId === pid) pid = null; }, giro = () => { pid = null; segna(); };
  ed.addEventListener('pointerdown', down); ed.addEventListener('pointermove', move); ed.addEventListener('pointerup', up); ed.addEventListener('pointercancel', up); addEventListener('resize', giro);
  $('#edS').oninput = (e) => { q().s = +e.target.value; disponi(); }; $('#edO').oninput = (e) => { q().o = +e.target.value; disponi(); }; $('#edR').onclick = () => { posti[verso] = {}; disponi(); segna(); };
  const chiudi = (salva) => { ed.removeEventListener('pointerdown', down); ed.removeEventListener('pointermove', move); ed.removeEventListener('pointerup', up); ed.removeEventListener('pointercancel', up); removeEventListener('resize', giro); if (salva) store.set('posti', posti); else posti = JSON.parse(prima); disponi(); hud.classList.remove('edit'); document.body.classList.remove('editing'); hud.hidden = era; ed.hidden = true; for (const id of Object.keys(NOMI)) $('#' + id).classList.remove('sel'); fine(); };
  $('#edX').onclick = () => chiudi(false); $('#edK').onclick = () => chiudi(true);
}
