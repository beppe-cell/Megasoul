// Comandi: tocco (levetta, visuale, tasti), tastiera e mouse, gamepad. Un solo stato per tutti.
export const I = { mx: 0, my: 0, sprint: false, fire: false, ads: false, crouch: false, jump: false, dive: 0, lx: 0, ly: 0, touch: false, q: [] };
export const act = (a) => I.q.push(a);
const $ = (s) => document.querySelector(s);
export const S = { sens: 1, adsSens: .7, inv: false, assist: true, autofire: false, adsHold: false, left: false };

export function initInput(ui) {
  const K = {}, look = $('#look'), stick = $('#stick'), knob = $('#knob'), base = $('#base'); let sid = null, sx = 0, sy = 0, lids = new Map();
  I.touch = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window && navigator.maxTouchPoints > 0 && !matchMedia('(pointer: fine)').matches;
  document.body.classList.toggle('touch', I.touch);
  // --- levetta: nasce dove appoggi il pollice
  stick.addEventListener('touchstart', (e) => { e.preventDefault(); if (sid !== null) return; const t = e.changedTouches[0]; sid = t.identifier; sx = t.clientX; sy = t.clientY; base.style.left = sx + 'px'; base.style.top = sy + 'px'; base.classList.add('on'); }, { passive: false });
  const mv = (e) => { for (const t of e.changedTouches) if (t.identifier === sid) { e.preventDefault(); let dx = t.clientX - sx, dy = t.clientY - sy; const m = 52, l = Math.hypot(dx, dy); if (l > m * 1.7) { const q = (l - m * 1.7) / l; sx += dx * q; sy += dy * q; } const k = Math.min(1, l / m); dx = l ? dx / l * k : 0; dy = l ? dy / l * k : 0; I.mx = dx; I.my = -dy; I.sprint = l > m * 1.25 && dy < -.55; knob.style.transform = `translate(${dx * m}px,${dy * m}px)`; base.classList.toggle('run', I.sprint); } };
  const end = (e) => { for (const t of e.changedTouches) if (t.identifier === sid) { sid = null; I.mx = I.my = 0; I.sprint = false; knob.style.transform = ''; base.classList.remove('on', 'run'); } };
  stick.addEventListener('touchmove', mv, { passive: false }); stick.addEventListener('touchend', end); stick.addEventListener('touchcancel', end);
  // --- visuale: tutta la meta' destra, anche partendo dai tasti di fuoco
  const lk = (el, onDown, onUp) => {
    el.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); for (const t of e.changedTouches) lids.set(t.identifier, [t.clientX, t.clientY]); onDown && onDown(e); }, { passive: false });
    el.addEventListener('touchmove', (e) => { e.preventDefault(); for (const t of e.changedTouches) { const p = lids.get(t.identifier); if (!p) continue; let dx = t.clientX - p[0], dy = t.clientY - p[1]; const v = Math.hypot(dx, dy), a = 1 + Math.min(1.1, v / 26); I.lx += dx * a * .0042 * S.sens; I.ly += dy * a * .0036 * S.sens; p[0] = t.clientX; p[1] = t.clientY; } }, { passive: false });
    const up = (e) => { for (const t of e.changedTouches) lids.delete(t.identifier); onUp && onUp(e); }; el.addEventListener('touchend', up); el.addEventListener('touchcancel', up);
  };
  lk(look);
  const hold = (id, k) => { const el = $(id); lk(el, () => { I[k] = true; if (k === 'fire') act('press'); el.classList.add('on'); }, () => { I[k] = false; el.classList.remove('on'); }); };
  hold('#bFire', 'fire'); hold('#bFireL', 'fire'); hold('#bJump', 'jump');
  const ads = $('#bAds'); lk(ads, () => { I.ads = S.adsHold ? true : !I.ads; ads.classList.toggle('on', I.ads); }, () => { if (S.adsHold) { I.ads = false; ads.classList.remove('on'); } });
  const cr = $('#bCrouch'); lk(cr, () => { I.crouch = !I.crouch; });
  for (const [id, a] of [['#bReload', 'reload'], ['#bPlate', 'plate'], ['#bUse', 'use'], ['#bDrop', 'use'], ['#bMap', 'map']]) { const el = $(id); el.addEventListener(I.touch ? 'touchstart' : 'click', (e) => { e.preventDefault(); e.stopPropagation(); act(a); }, { passive: false }); }
  // --- tasti sempre raggiungibili: stanno sopra a tutto e rispondono al primo tocco
  for (const [id, a] of [['#gPause', 'pause'], ['#gMap', 'map']]) { const el = $(id); el.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); act(a); }, { passive: false }); el.addEventListener('click', () => act(a)); }
  document.addEventListener('touchmove', (e) => { if (ui.playing() && e.cancelable) e.preventDefault(); }, { passive: false }); document.addEventListener('contextmenu', (e) => e.preventDefault()); document.addEventListener('gesturestart', (e) => e.preventDefault());
  // --- tastiera e mouse
  addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; if (!ui.playing()) return; if (['Tab', 'Space', 'ControlLeft', 'KeyM'].includes(e.code)) e.preventDefault(); if (e.repeat) return; K[e.code] = 1;
    const m = { KeyR: 'reload', KeyF: 'use', KeyE: 'use', KeyV: 'plate', Digit4: 'plate', Digit1: 'w0', Digit2: 'w1', KeyQ: 'swap', KeyM: 'map', Tab: 'map', Escape: 'pause', KeyP: 'pause', Space: 'space' }[e.code]; if (m) act(m); if (e.code === 'KeyC' || e.code === 'ControlLeft') I.crouch = !I.crouch; keys(); });
  addEventListener('keyup', (e) => { K[e.code] = 0; keys(); }); addEventListener('blur', () => { for (const k in K) K[k] = 0; keys(); I.fire = false; });
  function keys() { if (I.touch && !Object.values(K).some(Boolean) && sid !== null) return; I.mx = (K.KeyD ? 1 : 0) - (K.KeyA ? 1 : 0); I.my = (K.KeyW ? 1 : 0) - (K.KeyS ? 1 : 0); const l = Math.hypot(I.mx, I.my); if (l > 1) { I.mx /= l; I.my /= l; } I.sprint = !!(K.ShiftLeft || K.ShiftRight) && I.my > 0; I.jump = !!K.Space; }
  const cv = $('#view');
  cv.addEventListener('mousedown', (e) => { if (I.touch || !ui.playing()) return; if (document.pointerLockElement !== cv) { ui.lock(); return; } if (e.button === 0) { I.fire = true; act('press'); } if (e.button === 2) I.ads = true; });
  addEventListener('mouseup', (e) => { if (I.touch) return; if (e.button === 0) I.fire = false; if (e.button === 2) I.ads = false; });
  addEventListener('mousemove', (e) => { if (document.pointerLockElement !== cv) return; I.lx += e.movementX * .0021 * S.sens; I.ly += e.movementY * .0021 * S.sens; });
  addEventListener('wheel', (e) => { if (ui.playing() && !I.touch) act(e.deltaY > 0 ? 'swap' : 'swap'); }, { passive: true });
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && !I.touch && ui.playing()) act('unlock'); });
}
export function drain() { const q = I.q.splice(0); return q; }
export function resetInput() { I.mx = I.my = I.lx = I.ly = 0; I.fire = I.ads = I.crouch = I.jump = I.sprint = false; I.q.length = 0; for (const b of document.querySelectorAll('#hud .btn.on')) b.classList.remove('on'); }
