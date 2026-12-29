// Ritratti per la lobby: la figura vera, vestita come sara' in partita, fotografata una volta sola e tenuta da parte.
// Chi e' vestito uguale divide lo stesso ritratto. Si lavora a un volto per volta, fra un fotogramma e l'altro, cosi' la schermata non si ferma.
import * as THREE from 'three';
import { Soldier } from './soldier.js';
import { U } from './gfx.js';

const L = 168, A = 208, B = 101 * Math.PI / 180;          // punti del ritratto, e da che parte sta la macchina (le spalle al sole)
const SU = new THREE.Vector3(.36, .44, .52), GIU = new THREE.Vector3(.24, .24, .25), occhio = new THREE.Vector3();
const chiave = (e) => e.u === 'soldato' ? [e.s, e.t, e.v, e.b, e.f, e.c].join() : e.u;

export class Volti {
  constructor(R) { this.R = R; this.fatti = new Map(); this.coda = []; this.adesso = null; }
  // disegna il ritratto di chi e' vestito cosi' su una tela della pagina: subito se c'e' gia', appena pronto se no
  metti(tela, e) {
    const k = chiave(e); if (tela.dataset.k === k) return; tela.dataset.k = k; tela.width = L; tela.height = A; tela.classList.remove('su'); const f = this.fatti.get(k); if (f) { this.copia(tela, f); return; }
    const c = this.coda.find((x) => x.k === k) || (this.adesso && this.adesso.k === k ? this.adesso : null); if (c) c.t.push(tela); else this.coda.push({ k, e, t: [tela], da: 0 });
  }
  copia(tela, f) { tela.getContext('2d').drawImage(f, 0, 0); tela.classList.add('su'); }
  prepara() {
    this.scena = new THREE.Scene(); this.s = new Soldier({}); this.s.setWeapon('falco'); this.scena.add(this.s.root); this.rt = new THREE.WebGLRenderTarget(L, A, { samples: 4, generateMipmaps: false }); this.px = new Uint8Array(L * A * 4);
    const c = this.cam = new THREE.PerspectiveCamera(20, L / A, .1, 20), D = 2.75; c.position.set(-Math.sin(B) * D, 1.62, -Math.cos(B) * D); c.lookAt(occhio.set(0, 1.47, 0)); c.updateMatrixWorld();
  }
  // vestito del tutto? disegni, accessori e personaggi arrivano dalla rete un po' alla volta
  pronto() { const s = this.s, m = s.mat; return (!s.pid || !!s.per) && (!!s.pid || !m.userData.d || m.uniforms.uDk.value.x > 0) && (!!s.pid || !s.aKey || !!(s.acc && s.acc.length)); }
  passo(dt) {
    let q = this.adesso; if (!q) { do { q = this.coda.shift(); } while (q && !q.t.some((t) => t.isConnected && t.dataset.k === q.k)); if (!q) return; if (!this.s) this.prepara(); this.adesso = q; q.da = performance.now(); this.s.vesti(q.e); this.s.pendolo && this.s.pendolo.g.removeFromParent(); return; }
    const pronto = this.pronto(); if (!pronto && performance.now() - q.da < 9000) return; this.adesso = null; const t = this.scatta(dt); if (pronto) this.fatti.set(q.k, t); for (const x of q.t) if (x.dataset.k === q.k) this.copia(x, t);
  }
  scatta() {
    const { R, s, px } = this, r = s.root; r.rotation.y = B + .42; for (let i = 0; i < 4; i++) s.update({ v: [0, 0], pitch: 0, ground: 1, ads: false }, .1); s.posa(SU, GIU, 1); this.scena.updateMatrixWorld(true);
    const al = U.uAl.value, om = U.uShadowOn.value, zo = U.uZone.value.w, ne = U.uFog.value.w, prima = R.getRenderTarget(), col = R.getClearColor(new THREE.Color()), a = R.getClearAlpha(); U.uAl.value = U.uShadowOn.value = U.uZone.value.w = U.uFog.value.w = 0;
    R.setRenderTarget(this.rt); R.setClearColor(0, 0); R.clear(); R.render(this.scena, this.cam); R.readRenderTargetPixels(this.rt, 0, 0, L, A, px); R.setRenderTarget(prima); R.setClearColor(col, a); U.uAl.value = al; U.uShadowOn.value = om; U.uZone.value.w = zo; U.uFog.value.w = ne;
    // la prima riga letta e' quella in basso; sul bordo il colore e' gia' mescolato col vuoto e va riportato pieno
    const t = document.createElement('canvas'); t.width = L; t.height = A; const x = t.getContext('2d'), im = x.createImageData(L, A), d = im.data; for (let y = 0; y < A; y++) for (let i = 0; i < L; i++) { const p = ((A - 1 - y) * L + i) * 4, o = (y * L + i) * 4, v = px[p + 3]; if (!v) continue; const k = 255 / v; d[o] = px[p] * k; d[o + 1] = px[p + 1] * k; d[o + 2] = px[p + 2] * k; d[o + 3] = v; } x.putImageData(im, 0, 0); return t;
  }
  // si va in partita: la memoria serve li'. I ritratti gia' fatti restano, pesano poco
  chiudi() { this.coda.length = 0; this.adesso = null; if (!this.s) return; this.s.dispose(); this.rt.dispose(); this.s = this.scena = this.rt = null; }
}
