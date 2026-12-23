// Comandi: tastiera e mouse qui, tocco in touch.js. Un solo stato per tutti.
import { initTouch } from './touch.js';
export const I = { mx: 0, my: 0, sprint: false, fire: false, ads: false, adsF: false, auto: false, crouch: false, jump: false, dive: 0, lx: 0, ly: 0, touch: false, q: [] };
export const act = (a) => I.q.push(a);
const $ = (s) => document.querySelector(s);
// tiro: 0 dall'anca, 1 mira e spara, 2 dipende dall'arma. giro: 0 spento, 1 solo in mira, 2 sempre
export const S = { sens: 1, adsSens: .7, otSens: 1, inv: false, assist: true, autofire: false, adsHold: false, sin: true, tiro: 2, fissa: false, fuocoFisso: false, acc: true, giro: 0, giroS: 1 };

export function initInput(ui) {
  const K = {};
  I.touch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window && navigator.maxTouchPoints > 0 && !matchMedia('(pointer: fine)').matches;
  document.body.classList.toggle('touch', I.touch); if (I.touch) initTouch(ui);
  for (const [id, a] of [['#bUse', 'use'], ['#bDrop', 'use']]) $(id).addEventListener('click', (e) => { e.preventDefault(); act(a); });
  // --- tasti sempre raggiungibili: stanno sopra a tutto e rispondono al primo tocco
  for (const [id, a] of [['#gPause', 'pause'], ['#gMap', 'map'], ['#bMap', 'map']]) { const el = $(id); el.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); act(a); }, { passive: false }); el.addEventListener('click', () => act(a)); }
  document.addEventListener('touchmove', (e) => { if (ui.playing() && e.cancelable) e.preventDefault(); }, { passive: false }); document.addEventListener('contextmenu', (e) => e.preventDefault()); document.addEventListener('gesturestart', (e) => e.preventDefault());
  // --- tastiera e mouse
  addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; if (!ui.playing()) return; const r = ui.ruota; if (r.on && !e.repeat) { const n = /^Digit([1-6])$/.exec(e.code); if (n) { r.scegli(n[1] - 1); return; } if (e.code === 'Escape') { r.chiudi(); return; } } if (e.code === 'KeyB' && !e.repeat) { if (r.on) r.chiudi(); else if (ui.balla()) { r.apri(); K.t = e.timeStamp; } return; } if (['Tab', 'Space', 'ControlLeft', 'KeyM'].includes(e.code)) e.preventDefault(); if (e.repeat) return; K[e.code] = 1;
    const m = { KeyR: 'reload', KeyF: 'use', KeyE: 'use', KeyV: 'plate', Digit4: 'plate', Digit1: 'w0', Digit2: 'w1', KeyQ: 'swap', KeyM: 'map', Tab: 'map', Escape: 'pause', KeyP: 'pause', Space: 'space', KeyX: 'riparo' }[e.code]; if (m) act(m); if (e.code === 'KeyC' || e.code === 'ControlLeft') I.crouch = !I.crouch; keys(); });
  addEventListener('keyup', (e) => { K[e.code] = 0; keys(); const r = ui.ruota; if (e.code === 'KeyB' && r.on && (r.s >= 0 || e.timeStamp - K.t > 260)) r.scegli(); }); addEventListener('blur', () => { for (const k in K) K[k] = 0; keys(); I.fire = false; });
  function keys() { if (I.touch && !Object.values(K).some(Boolean)) return; I.mx = (K.KeyD ? 1 : 0) - (K.KeyA ? 1 : 0); I.my = (K.KeyW ? 1 : 0) - (K.KeyS ? 1 : 0); const l = Math.hypot(I.mx, I.my); if (l > 1) { I.mx /= l; I.my /= l; } I.sprint = !!(K.ShiftLeft || K.ShiftRight) && I.my > 0; I.jump = !!K.Space; }
  const cv = $('#view');
  cv.addEventListener('mousedown', (e) => { if (I.touch || !ui.playing()) return; if (document.pointerLockElement !== cv) { ui.lock(); return; } if (ui.ruota.on) { if (e.button === 0) ui.ruota.scegli(); else ui.ruota.chiudi(); return; } if (e.button === 0) { I.fire = true; act('press'); } if (e.button === 2) I.ads = true; });
  addEventListener('mouseup', (e) => { if (I.touch) return; if (e.button === 0) I.fire = false; if (e.button === 2) I.ads = false; });
  addEventListener('mousemove', (e) => { if (document.pointerLockElement !== cv) return; if (ui.ruota.on) { ui.ruota.sposta(e.movementX, e.movementY); return; } I.lx += e.movementX * .0021 * S.sens; I.ly += e.movementY * .0021 * S.sens; });
  addEventListener('wheel', (e) => { if (ui.playing() && !I.touch && !ui.ruota.on) act(e.deltaY > 0 ? 'swap' : 'swap'); }, { passive: true });
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && !I.touch && ui.playing()) act('unlock'); });
}
export function drain() { const q = I.q.splice(0); return q; }
export function resetInput() { I.mx = I.my = I.lx = I.ly = 0; I.fire = I.ads = I.adsF = I.auto = I.crouch = I.jump = I.sprint = false; I.q.length = 0; for (const b of document.querySelectorAll('#hud .btn.on')) b.classList.remove('on'); }
