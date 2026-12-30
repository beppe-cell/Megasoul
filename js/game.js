// La partita: chi ospita decide danni, bottino, zona e morti; ogni giocatore muove se stesso.
// Sedici posti: ognuno e' di una persona o di un bot, e puo' passare di mano a partita iniziata. Chi se ne va o non risponde lascia il posto a un bot e se lo riprende
// quando torna; se sparisce chi ospita, il primo dei presenti ne prende il lavoro. `ep` conta questi passaggi: vale sempre chi ha piu' gente con se', poi l'ep piu' alto.
import * as THREE from 'three';
import { WEAPONS, WK, reloadT, AMMO, RARITY, HP, PLATE, PLATES, magSize, damageAt, makeLoot, makeZone, zoneAt, rng } from './weapons.js';
import { Soldier, clamp, damp, lerp, ss } from './soldier.js';
import { Body, hitPlayer, corpo, EYE, EYEC, ALT, SPORTO } from './physics.js';
import { Riparo, trova } from './riparo.js';
import { davanti, Scavalca } from './finestra.js';
import { Bots } from './bots.js';
import { makeChute, makePlane, butta } from './fx.js';
import { I, S as OPT, drain } from './input.js';
import * as snd from './audio.js';
import { U } from './gfx.js';
import { molla, spinta } from './pose.js';
import { pulisci, aCaso, tipi, VELE, EMOTE, EK } from './skin.js';
import { emotePronte, pronta, clipDi, giroDi } from './emote.js';
import { scordaCorpi } from './models.js';

const v3 = () => new THREE.Vector3(), a = v3(), b = v3(), c = v3(), d = v3(), o = v3(), up = v3(), dn = v3(), q4 = new THREE.Quaternion(), eu = new THREE.Euler();
export const NP = 16, CARRY = 4, ZT0 = 24;
const RAD = Math.PI / 180;
const MODE = ['plane', 'fall', 'chute', 'ground', 'dead'];
const NAMES = ['Corvo', 'Lupo', 'Aspide', 'Grifo', 'Tasso', 'Volpe', 'Falena', 'Mastino', 'Vento', 'Brace', 'Scoglio', 'Ortica', 'Tuono', 'Sale', 'Rovo', 'Cenere', 'Istrice', 'Martora', 'Ghiro', 'Lampo', 'Maestrale', 'Ruggine', 'Spillo', 'Cobalto'];
// squadre: in tutti contro tutti ognuno fa per se'; in coop la squadra 0 e' delle persone (almeno quattro, completata dai bot) e gli altri bot vanno a gruppi di quattro
export const MODI = { tutti: { n: 'Tutti contro tutti', max: NP }, coop: { n: 'Coop', max: 8 } }, ENTRO = 75;     // ENTRO: secondi dall'inizio in cui si entra ancora in una partita tutti contro tutti
export function makeRoster(humans, seed, modo = 'tutti') {
  const R = rng(seed ^ 77), n = NAMES.filter((x) => !humans.some((h) => String(h.name).toLowerCase() === x.toLowerCase())), out = humans.map((h) => ({ ...h })), tp = tipi(R); while (out.length < NP) out.push({ pid: null, name: n.splice((R() * n.length) | 0, 1)[0], bot: 1, e: aCaso(R, tp) }); const m = modo === 'coop' ? Math.max(4, humans.length) : 0; out.forEach((p, i) => { p.sq = !m ? i : i < m ? 0 : 1 + ((i - m) >> 2); }); return out;
}
const VIA = new Set(['press', 'reload', 'swap', 'w0', 'w1', 'plate', 'riparo', 'space', 'use']);   // comandi che interrompono un'emote
const T_ST = .048, LOST = 3500, VIA_ = 8000, POS = 80, BYTE = 21;                       // stato venti volte al secondo; dopo quanto silenzio si cambia ospite, e un bot prende il posto; posizioni in ottantesimi di metro
// quello che arriva dalla rete non e' mai fidato: oggetti con misure vere e tipi del catalogo, oppure niente
const num = (x, m = 1e6) => typeof x === 'number' && Number.isFinite(x) && Math.abs(x) <= m, sano = (i) => i && num(i.id, 1e9) && num(i.x, 600) && num(i.y, 600) && num(i.z, 600) && num(i.n ?? 0, 9999) && (i.t === 'p' || i.t === 'a' && AMMO[i.k] || i.t === 'w' && WEAPONS[i.k] && RARITY[i.r]) ? i : null;
const wrap = (x) => { x = (x + Math.PI) % (Math.PI * 2); return (x < 0 ? x + Math.PI * 2 : x) - Math.PI; };

export class Game {
  constructor(o) {
    Object.assign(this, o); const G = this; this.t = -1.5; this.H = { p: v3(), n: v3() }; this.R = rng(this.seed); this.zone = makeZone(this.seed, (x, z) => this.w.height(x, z)); this.z = zoneAt(this.zone, 0); this.over = false; this.zi = -1; this.nid = 10000; this.ev = []; this.feed = []; this.modo = MODI[this.modo] ? this.modo : 'tutti'; this.coop = this.modo === 'coop'; this.ep ||= 1; if (this.host) this.hid = this.net.id; this.visti = new Map(); this.orol = new Map(); this.nato = this.ult = performance.now(); this.sveglia = this.nato - 1e4;
    this.items = new Map(); for (const i of makeLoot(this.w.loot, this.seed)) this.items.set(i.id, i); this.base = [...this.items.keys()]; this.fx.setItems(this.items.values());
    const h = this.R() * Math.PI * 2, of = (this.R() - .5) * 110; this.ph = { x: Math.cos(h), z: Math.sin(h), ox: -Math.sin(h) * of, oz: Math.cos(h) * of };
    this.pl = this.roster.map((r, i) => { const p = { i, pid: r.pid, name: r.name, bot: !!r.bot, me: r.pid === this.net.id, uid: r.uid, sq: num(r.sq, 99) ? r.sq : i, ko: false, aiuta: false, x: 0, y: ALT, z: 0, yaw: 0, pitch: 0, vx: 0, vz: 0, cr: false, ads: false, sprint: false, fire: 0, rel: 0, mode: 'plane', hp: HP, ar: 50, plates: 1, w: [{ k: 'vespa', r: 0, n: 15 }, null], cur: 0, ammo: { leggere: 45, medie: 0, cartucce: 0, pesanti: 0, granate: 0 }, alive: true, kills: 0, dmg: 0, hurtT: -9, buf: [], ph: 0, le: 0 };
      p.r = r; this.vesti(p, r.e); return p; });
    this.me = this.pl.find((p) => p.me); this.B = new Body(this.w); this.B.mode = 'plane'; this.planeM = makePlane(); this.planeM.rotation.y = Math.atan2(-this.ph.x, -this.ph.z); this.scene.add(this.planeM); this.chutes = []; this.camY = EYE; this.rec = [0, 0]; this.shk = 0; this.cp = { p: 0, r: 0, f: 0, vp: 0, vr: 0, vf: 0, w: 28 }; this.burst = 0; this.bst = 0; this.volo = []; this.lastS = -9; this.cN = 0; this.cS = -9; this.fov = 72; this.adsK = 0; this.next = 0; this.press = 0; this.bloom = 0; this.plT = 0; this.dip = 0; this.spec = null; this.orbit = [0, .25]; this.near = null; this.wT = 0; this.tick = 0; this.st = 0; this.me.yaw = this.planeM.rotation.y; this.hitT = 9; this.frus = new THREE.Frustum(); this.m4 = new THREE.Matrix4(); this.stepD = 0; this.lite = 0;
    this.terza = false; emotePronte().then(() => { for (const k of this.me.e.g) if (k) snd.prepara(EMOTE[k].m, giroDi(k)); }).catch(() => {});
    this.bots = new Bots(this); if (this.host) this.startBots(false); this.bind(); this.hud.start(this); if (this.foto) this.applica(this.foto, this.hid);
  }
  vesti(p, e) { if (p.sol) { this.scene.remove(p.sol.root); p.sol.dispose(); snd.ballo(p.i, null); p.mk = null; } p.e = p.r.e = pulisci(e, rng(this.seed + p.i * 131)); p.sol = new Soldier({ e: p.e }); p.sol.setWeapon(p.wk || 'vespa'); p.sol.root.visible = false; this.scene.add(p.sol.root); }
  startBots(mid) { for (const p of this.pl) if (p.bot && !p.b) this.guida(p, mid); }
  // un bot prende p: dall'inizio, oppure al posto di chi se n'e' andato
  guida(p, mid) {
    const L = this.w.loot, N = this.w.nn, C = this.campi ||= {}, c = this.coop && C[p.sq]; let s; for (let i = 0; i < 40; i++) { s = L[(Math.random() * L.length) | 0]; if (c ? i > 38 || Math.hypot(s[0] - c[0], s[2] - c[2]) < 34 : Math.abs(this.along(s[0], s[2]).d) < 150) break; } if (this.coop && !c) C[p.sq] = s; else if (c && Math.hypot(s[0] - c[0], s[2] - c[2]) > 34) s = c;
    const n = this.w.nearNode(s[0], s[1], s[2]); this.bots.add(p, [N[n * 4], N[n * 4 + 1], N[n * 4 + 2]]); if (!mid) return; p.rel = 0; p.buf.length = 0; p.em = null; p.aiuta = p.sprint = p.ads = false; if (p.mode === 'fall' || p.mode === 'chute') Object.assign(p.b, { t0: this.t, f: [p.x, p.y, p.z], T: 7 });
    const k = p.wk; if (k && WEAPONS[k] && !p.w.some((w) => w && w.k === k)) { p.w[1] = { k, r: 1, n: magSize({ k, r: 1 }) }; p.cur = 1; p.ammo[WEAPONS[k].ammo] = AMMO[WEAPONS[k].ammo].box * 2; }
  }
  along(x, z) { const s = this.ph; return { t: (x - s.ox) * s.x + (z - s.oz) * s.z, d: -(x - s.ox) * s.z + (z - s.oz) * s.x }; }
  plane(t) { const s = -285 + 41 * t; return { x: this.ph.ox + this.ph.x * s, y: ALT, z: this.ph.oz + this.ph.z * s, s, end: s > 122 }; }
  alive() { let n = 0; for (const p of this.pl) if (p.alive) n++; return n; }
  squadre(no) { const l = new Set(); for (const p of this.pl) if (p.alive && p.sq !== no) l.add(p.sq); return l.size; }

  // --- rete
  bind() {
    const N = this.net, off = this.off = [], P = (id) => this.pl.find((p) => p.pid === id);
    // capo: vale solo se lo dice chi ospita; ospite: solo chi ospita ascolta
    const on = (k, f) => off.push(N.on(k, (m, da) => { if (!this.dead_ && m && typeof m === 'object') f(m, da); })), capo = (k, f) => on(k, (m, da) => { if (!this.host && da === this.hid) f(m, da); }), ospite = (k, f) => on(k, (m, da) => { const p = P(da); if (this.host && p) f(m, p, da); });
    off.push(N.onFast((b, da) => { if (!this.dead_) this.pacco(b, da); }), N.onLeave((id) => { this.visti.delete(id); this.orol.delete(id); }), N.onJoin((id) => { if (this.host && !this.dead_) this.annuncia(id); }));
    on('sh', (m, da) => { const p = this.pl[m[0]]; if (!p || p.me || !Array.isArray(m) || m.length > 60 || !m.every((x) => num(x, 1e4)) || !(p.pid === da || !p.pid && da === this.hid)) return; const e = [], k = WK[m[1]], wp = WEAPONS[k]; if (!wp) return; for (let i = 5; i + 3 < m.length; i += 4) e.push([m[i], m[i + 1], m[i + 2], m[i + 3]]); a.set(m[2], m[3], m[4]); if (wp.nade && e[0] && e[0][3] === 3) { this.boom(p, k, a.clone(), c.set(...e[0]).clone(), 0); return; } this.shotFx(p, k, a, e, false); if (this.host) { this.bots.hear(p.x, p.z, wp.quiet || 75, p); if (e[0]) this.bots.sfiora(p, a.set(m[2], m[3], m[4]), e[0]); } });
    ospite('hit', (m, p) => { const q = this.pl[m[0]]; if (p.alive && !p.ko && q && num(m[1], 1e4) && m[1] > 0) this.apply(p, q, Math.min(m[1], 420), ['head', 'leg'].includes(m[2]) ? m[2] : 'body', WK[m[3]] || null); });
    capo('hp', (m) => this.onHp(...m)); capo('kl', (m) => this.onKill(...m)); capo('ko', (m) => this.onKo(...m)); capo('su', (m) => this.onSu(...m)); capo('end', (m) => this.onEnd(m[0]));
    ospite('pk', (m, p) => { if (m.id) { const i = this.items.get(m.id); if (i && p.alive && !p.ko && Math.hypot(i.x - p.x, i.z - p.z) < 6) this.take(p, i); } if (Array.isArray(m.add)) this.drop(m.add.slice(0, 12).filter((i) => sano({ ...i, id: 1 }))); });
    capo('lt', (m) => { if (Array.isArray(m.d)) for (const i of m.d) this.items.delete(i); if (Array.isArray(m.a)) for (const i of m.a) if (sano(i)) { this.items.set(i.id, i); this.nid = Math.max(this.nid, i.id + 1); } this.fx.setItems(this.items.values()); if (m.to === this.me.i && sano(m.it) && this.me.alive) this.got(m.it); });
    ospite('rq', (m, p) => { if (m[0] === 'pl') this.plate(p, true); else if (m[0] === 'self' && num(m[1])) this.apply(null, p, clamp(m[1], 0, 100), 'fall', null); else if (m[0] === 'su') this.rianima(this.pl[m[1]], p); });
    on('iv', (m, da) => { const p = P(da); if (p && !p.me) this.borsa(p, m); }); capo('tm', (m) => { if (!num(m[0])) return; const e = m[0] - this.t; this.t += Math.abs(e) > .6 ? e : e * .15; });
    // posti e passaggi di mano
    capo('sl', (m) => this.posto(...m)); on('ra', (m, da) => { if (this.host && !this.fermo()) this.siedi(m, da); }); on('via', (m, da) => { if (m[0] && this.visti.has(da)) this.visti.get(da).t = -1e9; });
    on('ch', (m, da) => {
      if (m.seed !== this.seed || !num(m.ep) || !num(m.n)) return; if (this.host && this.fermo()) this.cedi(da, m.ep); else if (this.host) { const mia = this.seguaci(), io = m.n !== mia ? mia > m.n : m.ep !== this.ep ? this.ep > m.ep : N.id < da; if (!io) this.cedi(da, m.ep); else { this.ep = Math.max(this.ep, m.ep + 1); this.annuncia(); } }
      else if (da === this.hid ? m.ep !== this.ep : m.ep > this.ep) { this.hid = da; this.ep = m.ep; this.orf = 0; this.chiedi(); }
    });
  }
  send(k, m, to) { this.net.send(k, m, to); }
  borsa(p, m) { if (!m || !Array.isArray(m.w) || !m.ammo) return; const w = (x) => x && WEAPONS[x.k] && RARITY[x.r] ? { k: x.k, r: x.r, n: num(x.n, 999) ? x.n : 0 } : null; p.w = [w(m.w[0]) || { k: 'vespa', r: 0, n: 15 }, w(m.w[1])]; for (const k in p.ammo) p.ammo[k] = num(m.ammo[k], 9999) ? m.ammo[k] : 0; p.plates = num(m.plates, CARRY) ? m.plates : 0; if (num(m.cur, 1)) p.cur = p.w[m.cur] ? m.cur : 0; }
  // posizioni: pacchetto binario [tipo, ep, orologio di chi manda, quanti] e 21 byte a soldato. Viaggia sul canale veloce, dove un pacchetto perso non ferma gli altri
  spedisci(l) {
    const b = new ArrayBuffer(7 + l.length * BYTE), v = new DataView(b), q = (x) => clamp(Math.round(x * POS), -32767, 32767); v.setUint8(0, 1); v.setUint8(1, this.ep & 255); v.setUint32(2, performance.now() >>> 0); v.setUint8(6, l.length); let o = 7;
    for (const p of l) { v.setUint8(o, p.i); v.setUint8(o + 1, MODE.indexOf(p.mode)); v.setInt16(o + 2, q(p.x)); v.setInt16(o + 4, q(p.y)); v.setInt16(o + 6, q(p.z)); v.setInt16(o + 8, Math.round(wrap(p.yaw) * 10000)); v.setInt16(o + 10, Math.round(p.pitch * 10000)); v.setInt16(o + 12, clamp(p.vx, -99, 99) * 100); v.setInt16(o + 14, clamp(p.vz, -99, 99) * 100);
      v.setUint32(o + 16, (p.cr ? 1 : 0) | (p.ads ? 2 : 0) | (p.sprint ? 4 : 0) | (p.air ? 8 : 0) | (p.rel > 0 ? 16 : 0) | (p.aiuta ? 32 : 0) | (Math.round((p.le || 0) * 7) + 8) << 8 | EK.indexOf(p.em) + 1 << 12 | (p.volta ? 1 : 0) << 18); v.setUint8(o + 20, p.w[p.cur] ? WK.indexOf(p.w[p.cur].k) : 255); o += BYTE; } this.net.fast(b);
  }
  pacco(b, da) {
    if (b.byteLength < 7) return; const v = new DataView(b), n = v.getUint8(6), ep = v.getUint8(1), now = performance.now(); if (v.getUint8(0) !== 1 || b.byteLength !== 7 + n * BYTE) return; this.visti.set(da, { t: now, ep }); const pari = ep === (this.ep & 255);
    if (!pari && this.host && !(now < this.chT) && !this.fermo()) { this.chT = now + 700; this.annuncia(da); }      // uno rimasto indietro, o un altro che crede di ospitare
    // orologio di chi manda: la differenza piu' piccola e' il viaggio piu' svelto; quanto gli altri ritardano dice quanta scorta serve per non andare a scatti
    const ts = v.getUint32(2), d0 = now - ts; let O = this.orol.get(da); if (!O || Math.abs(d0 - O.off) > 4000) this.orol.set(da, O = { off: d0, jit: 25, rit: 95 }); if (d0 < O.off) O.off = d0; else O.off += (d0 - O.off) * .003; const t = d0 - O.off; O.jit = t > O.jit ? t : O.jit + (t - O.jit) * .015;
    for (let k = 0, o = 7; k < n; k++, o += BYTE) { const p = this.pl[v.getUint8(o)], m = MODE[v.getUint8(o + 1)]; if (!p || p.me || !m || m === 'dead' || !p.alive || !(p.pid === da || pari && !p.pid && da === this.hid)) continue; if (p.or !== O) { p.or = O; p.buf.length = 0; } const B = p.buf; if (B.length && B[B.length - 1][0] >= ts) continue;
      B.push([ts, v.getInt16(o + 2) / POS, v.getInt16(o + 4) / POS, v.getInt16(o + 6) / POS, v.getInt16(o + 8) / 10000, v.getInt16(o + 10) / 10000, v.getInt16(o + 12) / 100, v.getInt16(o + 14) / 100, v.getUint32(o + 16), m, WK[v.getUint8(o + 20)] || null]); if (B.length > 30) B.shift(); }
  }
  interp(p, dt) {
    const B = p.buf, O = p.or; if (!B.length || !O) return; const now = performance.now() - O.off - O.rit; let i = B.length - 1; while (i > 0 && B[i][0] > now) i--; const A = B[i], C = B[Math.min(i + 1, B.length - 1)], k = C === A ? 1 : clamp((now - A[0]) / (C[0] - A[0]), 0, 1);
    const ex = C === A ? clamp((now - A[0]) / 1000, 0, .25) : 0; p.x = lerp(A[1], C[1], k) + C[6] * ex; p.y = lerp(A[2], C[2], k); p.z = lerp(A[3], C[3], k) + C[7] * ex; p.yaw = A[4] + wrap(C[4] - A[4]) * k; p.pitch = lerp(A[5], C[5], k); p.vx = C[6]; p.vz = C[7]; const f = C[8]; p.cr = !!(f & 1); p.ads = !!(f & 2); p.sprint = !!(f & 4); p.air = !!(f & 8); p.rel = f & 16 ? 1 : 0; p.aiuta = !!(f & 32); const q = f >> 8 & 15; p.le = damp(p.le, q ? (q - 8) / 7 : 0, 16, dt); p.em = EK[(f >> 12 & 63) - 1] || null; p.volta = f >> 18 & 1; p.mode = C[9]; p.wk = C[10]; if (i > 2) B.splice(0, i - 1);
  }

  // --- posti: chi c'e', chi manca, chi ospita
  visto(id) { const v = this.visti.get(id); return v ? v.t : this.nato; }
  presente(p, lim) { return !!p.pid && (p.me || this.net.peers().includes(p.pid) && performance.now() - this.visto(p.pid) < lim); }
  // i messaggi arrivano anche a pagina ferma, ma la partita non va avanti: chi e' fermo non puo' ospitare
  fermo() { return performance.now() - this.ult > 1500; }
  seguaci() { let n = 1; for (const p of this.pl) if (!p.me && this.presente(p, 2000)) { const v = this.visti.get(p.pid); if (v && v.ep === (this.ep & 255)) n++; } return n; }
  annuncia(a) { this.send('ch', { seed: this.seed, ep: this.ep, n: this.seguaci() }, a); }
  guardia(dt) {
    const now = performance.now(), buco = now - this.ult > 1500; this.ult = now; if (this.net.solo) return; if (buco) { this.sveglia = now; if (!this.host) this.chiedi(true); } if (now - this.sveglia < 4000 && !buco) this.orf = 0;      // la pagina era ferma: gli altri non sono spariti, ero io
    for (const o of this.orol.values()) o.rit += clamp(clamp(60 + o.jit * 1.15, 75, 340) - o.rit, -30 * dt, 130 * dt);
    if ((this.guT = (this.guT || 0) - dt) > 0) return; this.guT = .2; if (this.host) { if (now - this.sveglia > 4000) for (const p of this.pl) if (p.pid && !p.me && !this.presente(p, VIA_)) this.assenza(p); return; }
    const capo = this.net.peers().includes(this.hid) && now - this.visto(this.hid) < LOST; this.incerto = !capo || now - this.visto(this.hid) > 1300; if (this.chT_ && now > this.chT_) this.chiedi(true); if (capo || now - this.sveglia < 4000 || this.over) { this.orf = 0; return; }
    this.orf ||= now; const l = this.pl.filter((p) => this.presente(p, LOST)); if (l[Math.min(l.length - 1, ((now - this.orf) / 2500) | 0)] === this.me) this.ospita();
  }
  ospita() { this.host = true; this.hid = this.net.id; this.ep++; this.orf = 0; this.incerto = false; this.chT_ = 0; this.guT = 0; this.startBots(true); this.annuncia(); }
  cedi(da, ep) { this.host = false; this.hid = da; this.ep = ep; this.bots.vuota(); this.chiedi(true); }
  // mi presento a chi ospita e gli chiedo com'e' la partita adesso
  chiedi(forza) { const now = performance.now(); if (!forza && now < this.raT) return; this.raT = now + 800; this.chT_ = now + 2500; if (this.hid && this.hid !== this.net.id) this.send('ra', this.io, this.hid); }
  assenza(p) { const id = p.pid; p.pid = null; this.visti.delete(id); this.hud.note(`${p.name} non c'è più${p.alive ? ': continua un bot' : ''}`); p.bot = true; if (p.alive) this.guida(p, true); this.send('sl', [p.i, null, 1]); }
  // un posto per chi si presenta: il suo di prima, oppure quello di un bot
  libero() { if (this.over || !this.coop && this.t > ENTRO) return null; const l = this.pl.filter((p) => p.bot && p.alive && !p.ko && !p.uid && (!this.coop || p.sq === 0)), c = l.filter((p) => !p.b || !p.b.tgt); return (c.length ? c : l)[0] || null; }
  siedi(m, da) {
    const uid = String(m.uid || '').slice(0, 40); let p = this.pl.find((q) => q.pid === da); const tuo = !!p; if (!p && uid) p = this.pl.find((q) => q.uid === uid && !this.presente(q, VIA_)); p ||= this.libero(); if (!p || p.me) { this.send('no', { t: Math.round(this.t), over: this.over }, da); return; }
    if (!tuo) { const nuovo = p.uid !== uid; this.bots.togli(p); this.posto(p.i, da, 0, nuovo ? String(this.nomeDi && this.nomeDi(da) || 'Soldato').slice(0, 20) : 0, nuovo ? m.e || {} : 0, uid); this.send('sl', [p.i, da, 0, nuovo ? p.name : 0, nuovo ? p.e : 0, uid]); } this.visti.set(da, { t: performance.now(), ep: this.ep & 255 }); this.send('ft', { ...this.scatta(p), tuo }, da);
  }
  posto(i, pid, bot, name, e, uid) {
    const p = this.pl[i]; if (!p) return; p.pid = typeof pid === 'string' ? pid : null; p.bot = !!bot; p.buf.length = 0; if (typeof uid === 'string') p.uid = uid; if (e) { p.name = String(name).slice(0, 20); p.kills = p.dmgOut = 0; this.vesti(p, e); } if (p.pid && !p.me) this.hud.note(`${p.name} ${e ? 'entra in partita' : 'è tornato in partita'}`); if (!p.pid && !p.me && !this.host) this.hud.note(`${p.name} non c'è più${p.alive ? ': continua un bot' : ''}`); if (p.me && p.pid !== this.net.id) this.chiedi();
  }
  // istantanea per chi entra, rientra o cambia ospite
  scatta(p) { const f = (x) => Math.round(x * 100) / 100, piu = []; for (const i of this.items.values()) if (i.id >= 10000) piu.push(i); return { ep: this.ep, t: this.t, seed: this.seed, modo: this.modo, via: this.base.filter((i) => !this.items.has(i)), piu, inv: { w: p.w, ammo: p.ammo, plates: p.plates, cur: p.cur }, pl: this.pl.map((q) => ({ pid: q.pid, uid: q.uid, name: q.name, bot: q.bot ? 1 : 0, sq: q.sq, e: q.e, s: [q.alive ? 1 : 0, f(q.hp), f(q.ar), q.kills, q.place || 0, q.ko ? 1 : 0, MODE.indexOf(q.mode), f(q.x), f(q.y), f(q.z), f(q.yaw)] })) }; }
  applica(f, da) {
    if (!Array.isArray(f.pl) || f.pl.length !== this.pl.length || !num(f.t) || !num(f.ep)) return; this.chT_ = 0; this.hid = da; this.ep = f.ep; if (Math.abs(f.t - this.t) > .25) this.t = f.t; const via = new Set(f.via), era = this.me, vivo = era.alive; this.items = new Map(); for (const i of makeLoot(this.w.loot, this.seed)) if (!via.has(i.id)) this.items.set(i.id, i); for (const i of f.piu || []) if (sano(i)) { this.items.set(i.id, i); this.nid = Math.max(this.nid, i.id + 1); } this.fx.setItems(this.items.values()); this.near = null;
    f.pl.forEach((q, i) => {
      const p = this.pl[i], s = q.s; if (!Array.isArray(s) || !s.every((x) => num(x))) return; const io = q.pid === this.net.id, tieni = io && f.tuo && p.me && p.alive && s[0]; p.pid = q.pid || null; p.uid = q.uid; p.bot = !!q.bot; p.me = io; p.sq = q.sq | 0; p.name = String(q.name).slice(0, 20); if (JSON.stringify(q.e) !== JSON.stringify(p.e)) this.vesti(p, q.e);
      if (s[0] && !p.alive) { p.alive = true; p.nrm = null; p.mode = 'ground'; this.vesti(p, p.e); } else if (!s[0] && p.alive) { p.alive = false; p.mode = 'dead'; p.deadT = this.t - 60; } p.hp = s[1]; p.ar = s[2]; p.kills = s[3]; p.place = s[4]; p.ko = !!s[5]; if (tieni || !s[0]) return; p.buf.length = 0; p.mode = MODE[s[6]] || 'ground'; p.x = s[7]; p.y = s[8]; p.z = s[9]; p.yaw = s[10]; p.vx = p.vz = 0;
    });
    const m = this.pl.find((p) => p.me); if (!m) return; const cambia = m !== era || !f.tuo; this.me = m; if (cambia) { this.borsa(m, f.inv); this.prendi(m); } if (!m.alive && !this.over && (cambia || vivo)) { this.B.mode = 'dead'; this.hud.dead(this, m.place, null); }
  }
  // questo soldato adesso lo guido io
  prendi(m) { const B = this.B; B.mode = m.alive ? m.mode : 'dead'; B.p.set(m.x, m.y, m.z); B.v.set(0, 0, 0); B.g = false; B.slide = 0; B.scav = null; this.rip = null; this.copre = this.terza = false; this.spec = null; this.ey = undefined; m.em = null; m.le = m.rel = 0; m.pitch = 0; this.plT = this.aiT = 0; this.aiP = null; if (m.alive) { this.hud.vivo(); if (m.mode === 'ground') this.equip(); } }

  // --- danni e morti (solo chi ospita decide)
  damage(from, to, dmg, part, k) { if (this.host) this.apply(from, to, dmg, part, k); else this.send('hit', [to.i, Math.round(dmg * 10) / 10, part, WK.indexOf(k)], this.hid); }
  apply(from, to, dmg, part, k) {
    if (!to || !to.alive || this.over || this.t < 3 || from && from !== to && from.sq === to.sq) return; let h = dmg, abs = 0; if (part !== 'zone' && part !== 'fall') { abs = Math.min(to.ar, dmg); h = dmg - abs; } const ar = Math.round((to.ar - abs) * 10) / 10, hp = Math.max(0, Math.round((to.hp - h) * 10) / 10); if (from && from !== to) from.dmgOut = (from.dmgOut || 0) + Math.min(dmg, to.hp + to.ar);
    const m = [to.i, hp, ar, from ? from.i : -1, part, Math.round(dmg)]; this.send('hp', m); this.onHp(...m); if (to.b) this.bots.hurt(to, from); if (hp <= 0) { if (this.cade(to)) { const q = [to.i, from ? from.i : -1, k ? WK.indexOf(k) : -1, part]; this.send('ko', q); this.onKo(...q); } else this.kill(to, from, k, part); }
  }
  // --- a terra (coop): chi della squadra delle persone finisce la vita resta giu' finche' un compagno lo rialza, il tempo scade o lo finiscono
  cade(p) { return this.coop && p.sq === 0 && !p.ko && p.mode === 'ground' && this.pl.some((q) => q !== p && q.sq === 0 && q.alive && !q.ko); }
  onKo(i, bi, wi, part) {
    const p = this.pl[i], by = this.pl[bi]; if (!p || !p.alive || p.ko) return; p.ko = true; p.koT = this.t; p.hp = HP; p.ar = 0; p.em = null; p.ads = p.sprint = p.aiuta = false; p.rel = p.le = 0; this.hud.kill(p, by, wi >= 0 ? WK[wi] : null, part, true);
    if (p.me) { this.finita(); this.rip = null; this.copre = this.scoped = false; this.near = null; this.adsK = this.runK = this.plT = this.aiT = this.bst = this.press = 0; I.ads = I.adsF = I.crouch = I.fire = false; this.vm.rel = -1; this.B.slide = 0; snd.ui.lose(); this.hud.msg('Sei a terra', 'Un compagno può rialzarti', 4); }
    else if (this.host && by && by.b && by.b.tgt === p) this.bots.molla(by, this.t);
  }
  onSu(i, bi) { const p = this.pl[i], by = this.pl[bi]; if (!p || !p.alive || !p.ko) return; p.ko = p.cr = false; p.hp = 45; p.ar = 0; p.hurtT = this.t; if (p.me) { this.camY = EYE * .6; this.equip(); snd.ui.take(); this.hud.msg('Di nuovo in piedi', by ? `Grazie a ${by.name}` : '', 2.5); } else if (p.sq === this.me.sq) this.hud.note(by && by.me ? `Hai rialzato ${p.name}` : `${p.name} è di nuovo in piedi`); }
  rianima(q, by) { if (!q || !q.ko || !q.alive || !by || !by.alive || by.ko || by.sq !== q.sq || Math.hypot(q.x - by.x, q.z - by.z) > 3.2 || Math.abs(q.y - by.y) > 2) return; const m = [q.i, by.i]; this.send('su', m); this.onSu(...m); }
  onHp(i, hp, ar, fi, part, dmg) {
    const p = this.pl[i], f = this.pl[fi]; if (!p || !p.alive || !num(hp) || !num(ar)) return; const brk = Math.ceil(ar / PLATE) < Math.ceil(p.ar / PLATE) && dmg > 0, cor = p.ar > 0, mio = f && f.me && p !== f; p.hp = hp; p.ar = ar; if (dmg > 0) { if (part !== 'zone') { if (p.me) this.finita(); else if (this.host) p.em = null; } p.hurtT = this.t; if (!mio || this.host) this.urto(p, f, dmg, part); }
    if (p.me && dmg > 0) { this.shk = Math.min(1, this.shk + .30 + dmg / 90); const da = f && f !== p ? wrap(Math.atan2(-(f.x - p.x), -(f.z - p.z)) - p.yaw) : 0, q = this.cp, k = Math.min(1.6, .5 + dmg / 45); q.vp += spinta(Math.cos(da) * .85 * k * RAD, q.w); q.vr += spinta(-Math.sin(da) * 1.6 * k * RAD, q.w); snd.preso(cor, brk); if (navigator.vibrate && I.touch && this.opt.vibra) navigator.vibrate(brk ? [40, 30, 40] : 30); this.hud.hurt(f && f !== p ? Math.atan2(-(f.x - p.x), -(f.z - p.z)) : null, dmg, part); this.plT = 0; }
    // chi ospita ha gia' il risultato; gli altri il colpo l'hanno sentito subito e qui arrivano solo piastra rotta ed eliminazione
    if (mio && dmg > 0 && (this.host || brk || hp <= 0)) this.segno(p, this.host ? dmg : 0, part === 'head', cor, brk, hp <= 0);
  }
  // un mio colpo a segno: suono, croce, numero, spinta alla vista, vibrazione. I colpi di fila sullo stesso bersaglio salgono di tono.
  segno(p, dmg, head, armor, brk, kill) {
    if (this.cT !== p || this.t - this.cS > 1.4) this.cN = 0; this.cT = p; this.cS = this.t; const cam = this.cam.position, D = Math.hypot(p.x - cam.x, p.z - cam.z), q = this.cp;
    snd.segno({ head, armor, brk, kill }, D, this.cN++); this.hud.hit(head, armor, brk, kill, dmg, p);
    if (kill || brk) { q.vf += spinta(kill ? -2.2 : -1.0, q.w); this.shk = Math.min(1, this.shk + (kill ? .16 : .08)); b.set(p.x, p.y + (p.cr ? .75 : 1.2), p.z); d.copy(b).sub(cam).normalize(); if (kill) this.fx.hit(p.colpo || b, d, false, head, 2.2); else this.fx.schegge(p.colpo || b, d); }
    if (navigator.vibrate && I.touch && this.opt.vibra) navigator.vibrate(kill ? [28, 34, 55] : brk ? [22, 24, 30] : head ? 26 : 16);
  }
  // spinta sul corpo di chi e' colpito, dal lato giusto
  urto(p, f, dmg, part) { if (f && f !== p && part !== 'zone' && part !== 'fall') p.sol.urto(wrap(Math.atan2(-(f.x - p.x), -(f.z - p.z)) - p.yaw), part === 'head', Math.min(1.8, .55 + dmg / 55)); }
  kill(p, by, k, part) { if (!p.alive) return; if (by === p) { by = null; part = 'boom'; } const place = this.coop ? this.squadre() : this.alive(); const m = [p.i, by ? by.i : -1, k ? WK.indexOf(k) : -1, part, place]; this.send('kl', m); this.onKill(...m); if (p.bot) this.drop(this.drops(p)); if (this.over) return;
    if (this.coop && p.sq === 0 && !this.pl.some((q) => q.sq === 0 && q.alive && !q.ko)) for (const q of this.pl) if (q.sq === 0 && q.alive) { this.kill(q, null, null, 'zone'); if (this.over) return; }       // nessuno in piedi che possa rialzare gli altri
    // resta una squadra sola, oppure in coop e' caduta tutta la squadra delle persone
    if (this.squadre() <= 1 || this.coop && !this.pl.some((q) => q.sq === 0 && q.alive)) { const l = this.pl.filter((q) => q.alive), w = this.squadre() <= 1 ? l.find((q) => q.pid) || l[0] : null; this.send('end', [w ? w.i : -1]); this.onEnd(w ? w.i : -1); } }
  onKill(i, bi, wi, part, place) {
    const p = this.pl[i], by = this.pl[bi]; if (!p || !p.alive) return; p.alive = p.ko = p.aiuta = false; p.hp = 0; p.le = 0; p.em = null; if (p.me) this.terza = false; p.place = place; if (p.me) { this.rip = null; this.copre = false; } const air = p.mode !== 'ground'; p.mode = 'dead'; p.deadT = this.t; p.sol.from = by && by !== p ? wrap(Math.atan2(-(by.x - p.x), -(by.z - p.z)) - p.yaw) : undefined; if (by && by !== p) by.kills++; if (air) { p.y = Math.max(this.w.height(p.x, p.z), p.y - 60); }
    if (this.w.height(p.x, p.z) > p.y) p.y = this.w.height(p.x, p.z); this.w.normal(p.x, p.z, a); p.nrm = Math.abs(p.y - this.w.height(p.x, p.z)) < .2 ? a.clone() : null;
    this.hud.kill(p, by, wi >= 0 ? WK[wi] : null, part); if (p.me) { this.send('pk', { add: this.host ? null : this.drops(p) }, this.hid); if (this.host) this.drop(this.drops(p)); this.killer = by; this.spec = this.coop ? null : by && by.alive ? by : null; this.specT = 0; snd.ui.lose(); this.B.mode = 'dead'; this.hud.dead(this, place, by); } else if (this.spec === p) this.spec = by && by.alive ? by : null;
  }
  onEnd(i) { if (this.over) return; this.over = true; this.win = this.pl[i]; this.endT = this.t; const me = this.me; this.vinta = !!this.win && this.win.sq === me.sq; if (this.coop) me.place = this.vinta ? 1 : this.squadre(me.sq) + 1; if (this.vinta) { me.place = 1; snd.ui.win(); this.trionfo = me.alive && !me.ko; } this.hud.end(this, this.win); }
  drops(p) { const l = [], at = (i, n) => { const q = i / n * 6.28, r = .55; const x = p.x + Math.cos(q) * r, z = p.z + Math.sin(q) * r, h = this.w.ray(x, p.y + .8, z, 0, -1, 0, 6, null); const ok = !this.w.blocked(p.x, p.y + .5, p.z, Math.cos(q), 0, Math.sin(q), r + .15); return { x: ok ? x : p.x, y: ok && h < 5.9 ? p.y + .8 - h : p.y, z: ok ? z : p.z, a: Math.random() * 6.28 }; }; const L = []; for (const w of p.w) if (w && !(w.k === 'vespa' && w.r === 0)) L.push({ t: 'w', k: w.k, r: w.r, n: w.n }); for (const k in p.ammo) if (p.ammo[k] > 0) L.push({ t: 'a', k, n: Math.min(p.ammo[k], AMMO[k].box * 2) }); L.push({ t: 'p', n: Math.max(1, Math.min(2, p.plates)) }); L.forEach((i, j) => l.push({ ...i, ...at(j, L.length) })); return l; }
  drop(l) { if (!l || !l.length || !this.host) return; for (const i of l) { i.id = this.nid++; this.items.set(i.id, i); } this.send('lt', { a: l }); this.fx.setItems(this.items.values()); }

  // --- oggetti
  worth(p, i) { // quanto serve a p: usato dai bot
    if (i.t === 'p') return p.plates < CARRY ? (p.ar < 100 ? 3 : 1.2) : 0; const use = p.w.filter(Boolean).map((w) => WEAPONS[w.k].ammo); if (i.t === 'a') return use.includes(i.k) && p.ammo[i.k] < AMMO[i.k].max * .5 ? 1.2 : 0;
    const val = (w) => WEAPONS[w.k].bot[1] + w.r * .7; if (!p.w[1]) return val(i) * 2.2; return Math.max(0, val(i) - val(p.w[1]) - .5) * 1.6;
  }
  can(p, i) { if (i.t === 'p') return p.plates < CARRY; if (i.t === 'a') return p.ammo[i.k] < AMMO[i.k].max; return true; }
  take(p, i, slot) { // chi ospita: toglie l'oggetto e lo da' a p
    if (!this.items.delete(i.id)) return; this.send('lt', { d: [i.id], to: p.i, it: i }); this.fx.setItems(this.items.values()); if (p.me) this.got(i); else if (p.bot) { const r = this.give(p, i); if (r) this.drop([r]); } }
  give(p, i) { const at = { x: p.x, y: p.y + .02, z: p.z, a: Math.random() * 6 };
    if (i.t === 'a') { const n = Math.min(i.n, AMMO[i.k].max - p.ammo[i.k]); p.ammo[i.k] += n; return i.n > n ? { ...i, n: i.n - n } : null; } if (i.t === 'p') { const n = Math.min(i.n, CARRY - p.plates); p.plates += n; return i.n > n ? { ...i, n: i.n - n } : null; }
    const w = { k: i.k, r: i.r, n: i.n }, am = WEAPONS[i.k].ammo; if (p.ammo[am] < AMMO[am].box) p.ammo[am] += AMMO[am].box; if (!p.w[1]) { p.w[1] = w; p.cur = 1; return null; } const s = p.bot ? 1 : p.cur, old = p.w[s]; p.w[s] = w; p.rel = 0; return { t: 'w', k: old.k, r: old.r, n: old.n, ...at }; }
  got(i) { const m = this.me, c0 = m.cur, k0 = m.w[c0] && m.w[c0].k, r = this.give(m, i); snd.ui.take(); this.hud.took(i); if (r) { if (this.host) this.drop([r]); else this.send('pk', { add: [r] }, this.hid); } if (m.cur !== c0 || m.w[m.cur].k !== k0) this.equip(); this.inv(); this.wait = 0; }
  inv() { const m = this.me; this.send('iv', { w: m.w, ammo: m.ammo, plates: m.plates, cur: m.cur }); }
  ask(i) { if (this.host) this.take(this.me, i); else if (!(this.wait > this.t)) { this.wait = this.t + .5; this.send('pk', { id: i.id }, this.hid); } }
  auto(p) { // i bot raccolgono al volo munizioni e piastre; per le armi si fermano (bots.js)
    if ((p.aT = (p.aT || 0) - 1) > 0) return; p.aT = 14; for (const i of this.items.values()) if (i.t !== 'w' && Math.abs(i.x - p.x) < 1.3 && Math.abs(i.z - p.z) < 1.3 && Math.abs(i.y - p.y) < 1.5 && this.worth(p, i) > .3) { this.take(p, i); break; } }
  plate(p, free) { if (!p.alive || p.ko || p.ar >= PLATE * PLATES || (!free && p.plates <= 0)) return; if (!free) p.plates--; p.ar = Math.min(PLATE * PLATES, p.ar + PLATE); const m = [p.i, p.hp, p.ar, -1, 'plate', 0]; this.send('hp', m); }
  equip() { const m = this.me, w = m.w[m.cur]; m.rel = 0; this.bst = 0; this.plT = 0; this.vm.set(w ? w.k : null); this.next = this.t + .32; }
  swap(i) { const m = this.me, n = i ?? 1 - m.cur; if (n === m.cur || !m.w[n]) return; m.cur = n; this.equip(); snd.ui.click(); }

  // --- spari visti da tutti
  shotFx(p, k, from, ends, send) {
    const m = p.sol, cam = this.cam.position; const wp = WEAPONS[k], zitto = !!wp.quiet; p.fire = .18; p.muto = zitto; m.kick = wp.big ? 1.8 : 1; const vis = m.root.visible && !p.me; if (vis) { m.gun.updateWorldMatrix(true, false); m.muzzle(o); } else o.copy(from); const dist = o.distanceTo(cam);
    snd.shot(k, p.me ? null : o, this.roof && dist < 45, p.i); if (vis && dist < 70 && !zitto) this.lampo(o, 1.6); if (wp.nade) { for (const e of ends) this.vola(p, k, o, d.set(e[0], e[1], e[2]), false); b.set(-Math.sin(p.yaw), .1, -Math.cos(p.yaw)).add(o); } else for (const e of ends) { b.set(e[0], e[1], e[2]); if (dist < 230 && !zitto) this.fx.tracer(o, b); if (!e[3] && b.distanceTo(cam) < 60) { d.copy(b).sub(from).normalize(); const r = this.w.ray(b.x - d.x * .5, b.y - d.y * .5, b.z - d.z * .5, d.x, d.y, d.z, 1.2, this.H); if (this.H.hit) { const sf = this.w.surf(this.H.layer); this.fx.impact(this.H.p, this.H.n, sf, false, this.H.finto); snd.impact(sf, this.H.p); } } else if (e[3] && b.distanceTo(cam) < 60) this.fx.hit(b, d.copy(b).sub(from).normalize(), false, false, .8);
      const L = c.copy(b).sub(from).length(); c.divideScalar(L); const tt = clamp(d.copy(cam).sub(from).dot(c), 0, L); d.copy(from).addScaledVector(c, tt); if (tt > 4 && !p.me && d.distanceTo(cam) < 2.6 && !this.spec) snd.whiz(d); }
    if (dist < 120 && vis) { if (!zitto) this.fx.part(o, d.set(0, 0, 0), [3.2, 2.2, 1.0], .16, .05, 0, 2); if (dist < 40) this.fx.fumo(o, d.copy(b).sub(from).normalize(), .6); }
    if (send) { const r = (x) => Math.round(x * 100) / 100; this.send('sh', [p.i, WK.indexOf(k), r(from.x), r(from.y), r(from.z), ...ends.flatMap((e) => [r(e[0]), r(e[1]), r(e[2]), e[3]])]); }
  }
  lampo(p, w) { const l = U.uFl.value; if (w > l.w) l.set(p.x, p.y, p.z, w); }
  shoot() {
    const m = this.me, W = m.w[m.cur], wp = WEAPONS[W.k], cam = this.cam; W.n--; this.next = this.t + (wp.burst && --this.bst <= 0 ? wp.gap : 60 / wp.rpm); const ads = this.adsK, sp = Math.hypot(this.B.v.x, this.B.v.z);
    const dv = (lerp(wp.hip, wp.ads, ss(.2, 1, ads)) + (this.bloom + sp * .16 * (1 - ads * .75) + (this.B.g ? 0 : 2.2)) * (wp.pellets ? .3 : 1)) * (m.cr ? wp.cr || .75 : 1) * Math.PI / 180; const n = wp.nade ? 0 : wp.pellets || 1, ends = [], hits = new Map();
    a.copy(cam.position); for (let i = 0; i < n; i++) { const r = Math.sqrt(Math.random()) * dv * .5, t = Math.random() * 6.283; d.set(Math.cos(t) * Math.tan(r), Math.sin(t) * Math.tan(r), -1).normalize().applyQuaternion(cam.quaternion); let L = this.w.ray(a.x, a.y, a.z, d.x, d.y, d.z, 450, this.H), hp = null, part = null; for (const p of this.pl) { if (p.sq === m.sq || !p.alive || p.mode === 'plane') continue; const h = hitPlayer(a, d, p, L); if (h) { L = h.d; hp = p; part = h.part; } }
      b.copy(a).addScaledVector(d, L); if (hp) { const g = hits.get(hp) || { dmg: 0, head: false, p: b.clone() }; g.dmg += damageAt(W.k, W.r, L, part === 'head') * (part === 'leg' ? .8 : 1); g.head ||= part === 'head'; hits.set(hp, g); this.fx.hit(b, d, hp.ar > 0 && part !== 'leg', part === 'head', wp.pellets ? .6 : 1); hp.colpo = (hp.colpo || v3()).copy(b); if (L < 90 && i < 3) this.fx.schizzo(b, d, this.H); } else if (this.H.hit) { const sf = this.w.surf(this.H.layer); this.fx.impact(this.H.p, this.H.n, sf, L < 25, this.H.finto); snd.impact(sf, this.H.p); } if (i < 4) ends.push([b.x, b.y, b.z, hp ? 1 : 0]); }
    this.vm.muzzle(o); if (wp.nade) { const q = Math.sqrt(Math.random()) * dv * .5, t = Math.random() * 6.283; this.launch(m, W, a, d.set(Math.cos(t) * Math.tan(q), Math.sin(t) * Math.tan(q), -1).normalize().applyQuaternion(cam.quaternion).multiplyScalar(wp.nade.v), o); } for (const e of ends) this.fx.tracer(o, c.set(e[0], e[1], e[2])); m.fire = .18; m.muto = !!wp.quiet; const r = (x) => Math.round(x * 100) / 100; if (ends.length) this.send('sh', [m.i, WK.indexOf(W.k), r(a.x), r(a.y), r(a.z), ...ends.flatMap((e) => [r(e[0]), r(e[1]), r(e[2]), e[3]])]);
    if (this.host) { this.bots.hear(m.x, m.z, wp.quiet || 80, m); if (ends[0]) this.bots.sfiora(m, a, ends[0]); } for (const [p, g] of hits) { const pt = g.head ? 'head' : 'body'; if (!this.host && p.alive) { this.urto(p, m, g.dmg, pt); this.segno(p, g.dmg, g.head, p.ar > 0, false, false); } this.damage(m, p, g.dmg, pt, W.k); }
    snd.shot(W.k, null, this.roof); this.vm.fire(); if (!wp.quiet) this.lampo(o, wp.big ? 4 : wp.auto ? 2.2 : 1.8); this.fx.fumo(o, d.set(0, 0, -1).applyQuaternion(cam.quaternion), wp.nade ? 5 : wp.big ? 3 : 1);
    // rinculo: la mira sale di `kick` con un disegno laterale che si impara; la testa prende un colpo a parte, che torna da solo
    const f = wp.feel, tc = I.touch ? .75 : 1, kk = lerp(1, .72, ads) * (m.cr ? wp.cr || .8 : 1) * tc * RAD; if (this.t - this.lastS > .28) this.burst = 0; const nb = this.burst++; this.lastS = this.t;
    this.rec[0] += wp.kick[0] * kk * (nb === 0 ? 1.15 : nb < 7 ? 1.05 : wp.steady || .82); this.rec[1] += (Math.sin((nb + .7) / f.per * 6.283) * Math.min(1, nb / 3) * .75 + (Math.random() - .5) * .6) * wp.kick[1] * kk * 1.7;
    const q = this.cp, ca = lerp(1, .6, ads) * (this.scoped ? wp.zoom * .031 : 1) * tc * RAD; q.w = f.w * .8; q.vp += spinta(f.cam * ca, q.w); q.vr += spinta(f.roll * ca * (nb % 2 ? 1 : -1) * (.6 + Math.random() * .6), q.w); q.vf += spinta(f.fov * lerp(1, .65, ads), q.w);
    this.bloom = Math.min(3.2, this.bloom + wp.bloom * 3); this.shk = Math.min(.8, this.shk + (wp.big ? .42 : .075));
    if (navigator.vibrate && I.touch && this.opt.vibra) { if (!hits.size) navigator.vibrate(wp.big ? 45 : 12); } this.eject = wp.ej ?? .02; if (W.n <= 0) this.autoR = this.t + .35;
  }
  // bossoli che cadono quando si apre il tamburo o la doppietta
  vuoti(wp) { const m = this.me; if (wp.cas === 'g') { this.butta(wp, 1); return; } this.butta(wp, wp.mech === 'cyl' ? 5 : 2); snd.casing(this.under(m), wp.pellets ? 1.5 : 1); }
  butta(wp, n) { a.copy(this.vm.w.userData.sock.eject || a.set(0, 0, 0)).applyMatrix4(this.vm.gun.matrixWorld); for (let i = 0; i < n; i++) this.fx.casing(a, b.set((Math.random() - .5) * .5, -.35, .25 + Math.random() * .3).applyQuaternion(this.cam.quaternion), wp.cas); }

  // --- granate: chi la lancia (o chi ospita, per i bot) decide dove scoppia e a chi fa male; gli altri la vedono volare
  launch(p, W, from, vel, muso) {
    const r = (x) => Math.round(x * 100) / 100; if (!p.me) { this.shotFx(p, W.k, from, [], false); } this.vola(p, W.k, from, vel, true, W.r, muso); this.send('sh', [p.i, WK.indexOf(W.k), r(from.x), r(from.y), r(from.z), r(vel.x), r(vel.y), r(vel.z), 2]);
  }
  vola(p, k, from, vel, mio, r = 0, muso) { const n = { p, k, r, x: from.clone(), v: vel.clone(), t: 0, mio, fum: 0, o: muso ? muso.clone().sub(from) : null }; this.volo.push(n); if (this.volo.length > 12) this.volo.shift(); }
  voli(dt) {
    for (let i = this.volo.length - 1; i >= 0; i--) {
      const n = this.volo[i], N = WEAPONS[n.k].nade; n.t += dt; if (n.fermo) { if (n.t > .8) this.volo.splice(i, 1); continue; }
      const L = n.v.length() * dt; d.copy(n.v).normalize(); let q = this.w.ray(n.x.x, n.x.y, n.x.z, d.x, d.y, d.z, L, this.H), urto = this.H.hit && q < L; if (urto) c.copy(this.H.n); else c.set(0, 1, 0);
      if (n.mio) for (const p of this.pl) { if (p.sq === n.p.sq || !p.alive || p.mode === 'plane') continue; b.set(p.x, clamp(n.x.y, p.y + .2, p.y + (p.cr ? 1.1 : 1.65)), p.z).sub(n.x); const s = clamp(b.dot(d), 0, Math.min(q, L)); if (b.addScaledVector(d, -s).length() < .42) { q = s; urto = true; c.copy(d).negate(); } }
      n.x.addScaledVector(d, Math.min(q, L)); n.v.y -= N.g * dt;
      if ((n.fum -= dt) < 0) { n.fum = .022; this.fx.part(n.x, b.set(0, .15, 0), [.62, .60, .57], .05, .55, -.2, .30, .30); }
      if (urto || n.t > 6 || n.x.y < -1) { if (n.mio) { this.volo.splice(i, 1); const w = n.x.clone().addScaledVector(c, .08); this.boom(n.p, n.k, w, c.clone(), 1, n.r); } else { n.fermo = true; n.t = 0; } }
    }
    this.fx.granate(this.volo, dt);
  }
  boom(p, k, x, n, mio, r = 0) {
    const N = WEAPONS[k].nade, cam = this.cam.position, D = x.distanceTo(cam); if (!mio) { const i = this.volo.findIndex((q) => q.p === p); if (i >= 0) this.volo.splice(i, 1); }
    this.fx.scoppio(x, n, D); snd.scoppio(x); this.lampo(x, 7); this.flL = this.t + .30; const s = clamp(1.25 - D / 34, 0, 1); if (s > 0) { this.shk = Math.min(1, this.shk + s * .95); const q = this.cp; q.vp += spinta(s * 1.6 * RAD, q.w); q.vr += spinta((Math.random() - .5) * 3 * s * RAD, q.w); if (navigator.vibrate && I.touch && this.opt.vibra && s > .3) navigator.vibrate(Math.round(70 * s)); }
    if (this.host) this.bots.hear(x.x, x.z, 110, p); if (!mio) return; const f = (v) => Math.round(v * 100) / 100; this.send('sh', [p.i, WK.indexOf(k), f(x.x), f(x.y), f(x.z), f(n.x), f(n.y), f(n.z), 3]);
    for (const q of this.pl) {
      if (!q.alive || q.mode === 'plane' || q !== p && q.sq === p.sq) continue; const h = q.cr ? 1.0 : 1.55; b.set(q.x, clamp(x.y, q.y + .2, q.y + h), q.z); const e = Math.max(0, b.distanceTo(x) - .45); if (e >= N.r) continue; b.y = q.y + h * .65; if (!this.w.clear(x, b) && !this.w.clear(x, b.setY(q.y + h))) continue;
      let g = (WEAPONS[k].dmg + (N.min - WEAPONS[k].dmg) * Math.max(0, (e - .7) / (N.r - .7))) * RARITY[r].dmg; if (q === p) g *= .5; else if (p.bot) g *= .7; if (p.me && q !== p && !this.host) { this.urto(q, p, g, 'body'); this.segno(q, g, false, q.ar > 0, false, false); } this.damage(p, q, g, 'body', k);
    }
  }
  reload() { const m = this.me, W = m.w[m.cur]; if (!W || m.rel > 0 || this.plT > 0) return; const wp = WEAPONS[W.k]; if (W.n >= magSize(W) || m.ammo[wp.ammo] <= 0) return; this.bst = 0; const T = reloadT(W); m.rel = T; this.vm.reload(T); snd.reload(W.k, T); }

  // --- un fotogramma
  update(dt) {
    this.guardia(dt); this.t += dt; const t = this.t, m = this.me, fl0 = U.uFl.value; fl0.w = fl0.w < .03 ? 0 : fl0.w * Math.exp(-(this.t < this.flL ? 7 : 38) * dt); U.uTime.value = t; this.press = Math.max(0, this.press - dt);
    this.z = zoneAt(this.zone, t - ZT0); if (t > ZT0 && this.z.i !== this.zi) { this.zi = this.z.i; this.zm = false; this.hud.zone(this.z, 'new'); } if (t > ZT0 && this.z.moving && !this.zm) { this.zm = true; snd.ui.siren(); this.hud.zone(this.z, 'move'); } this.fx.zone(this.z, t > ZT0 && (this.z.i > 0 || this.z.moving));
    if (this.host) this.hostTick(dt); for (const p of this.pl) if (!p.me && p.alive && !p.b) this.interp(p, dt);
    for (const p of this.pl) if (p.fire > 0) p.fire -= dt; this.balli();
    if (m.alive) { if (m.ko) this.strisci(dt); else this.self(dt); } else this.ghost(dt);
    this.voli(dt); this.planeUpd(dt); this.bodies(dt); this.fx.showItems(this.cam.position, dt); this.fx.light(this.cam.position); this.fx.update(dt, this.cam); this.netTick(dt);
    const H = this.cam.position.y - this.w.height(this.cam.position.x, this.cam.position.z), fl = m.alive && m.mode === 'fall', sea = clamp(1 - Math.abs(this.w.height(this.cam.position.x, this.cam.position.z) + .5) / 9, 0, 1); snd.listen(this.cam.position, this.camYaw || 0); const pd = this.planeM.visible ? this.planeM.position.distanceTo(this.cam.position) : 999; snd.ambient(fl ? 1 : m.mode === 'chute' ? .55 : .10 + clamp(H / 60, 0, .25), sea * .8, clamp(1 - pd / 190, 0, 1));
  }
  hostTick(dt) {
    this.bots.update(dt); this.rg = (this.rg || 0) + dt; if (this.rg > .25) { const k = this.rg; this.rg = 0; for (const p of this.pl) if (p.ko) { if (!p.alive) continue; p.hp -= 2.6 * k * (this.pl.some((q) => q.aiuta && q.sq === p.sq && Math.hypot(q.x - p.x, q.z - p.z) < 3) ? 0 : 1); if (p.hp <= 0) this.kill(p, null, null, 'ko'); else this.send('hp', [p.i, Math.round(p.hp * 10) / 10, 0, -1, 'heal', 0]); } else if (p.alive && p.hp < HP && this.t - p.hurtT > 5.5) { p.hp = Math.min(HP, p.hp + 22 * k); if (!p.bot || this.coop && p.sq === 0) this.send('hp', [p.i, Math.round(p.hp * 10) / 10, p.ar, -1, 'heal', 0]); } }
    if (this.t > ZT0 && (this.zt = (this.zt || 0) + dt) > 1) { this.zt = 0; for (const p of this.pl) if (p.alive && p.mode === 'ground' && Math.hypot(p.x - this.z.x, p.z - this.z.z) > this.z.r) this.apply(null, p, this.z.dmg, 'zone', null); }
  }
  netTick(dt) {
    if ((this.st += dt) < T_ST) return; this.st = Math.min(this.st - T_ST, T_ST); if (!this.net.peers().length) return; const l = this.me.alive ? [this.me] : []; if (this.host) for (const p of this.pl) if (p.b && p.alive) l.push(p); this.tick++; if (l.length || this.tick % 8 === 0) this.spedisci(l); if (this.host && this.tick % 20 === 0) this.send('tm', [this.t]); }

  planeUpd(dt) { const P = this.planeM, q = this.plane(this.t); P.visible = this.t < 24; if (!P.visible) return; P.position.set(q.x, q.y + Math.sin(this.t * .8) * .4, q.z); P.rotation.z = Math.sin(this.t * .5) * .02; for (const h of P.userData.props) h.rotation.z += dt * 40; const u = P.userData.mat.uniforms; u.uUp.value.set(.42, .52, .68); u.uDn.value.set(.30, .30, .26); }

  // a terra: ci si trascina, si guarda attorno, si aspetta un compagno
  strisci(dt) {
    const m = this.me, B = this.B, cam = this.cam; drain(); m.yaw = wrap(m.yaw - I.lx); m.pitch = clamp(m.pitch - I.ly * (OPT.inv ? -1 : 1), -1.1, 1.2); I.lx = I.ly = 0; const s = Math.sin(m.yaw), c0 = Math.cos(m.yaw), v = Math.min(1, Math.hypot(I.mx, I.my)); this.bp = (this.bp || 0) + dt * 5 * v;
    B.step({ x: -s * I.my + c0 * I.mx, z: -c0 * I.my - s * I.mx, sprint: false, crouch: true, jump: false, speed: 1.1 * (.55 + .45 * Math.abs(Math.sin(this.bp))) }, dt); m.x = B.p.x; m.y = B.p.y; m.z = B.p.z; m.vx = B.v.x; m.vz = B.v.z; m.cr = true; m.air = !B.g; B.fallV = 0; m.sprint = m.ads = m.aiuta = false;
    this.camY = damp(this.camY, .62, 7, dt); this.ey = damp(this.ey ?? m.y, m.y, 24, dt); this.shk = damp(this.shk, 0, 7, dt); cam.position.set(m.x, this.ey + this.camY + Math.abs(Math.sin(this.bp)) * .035 * v, m.z); cam.quaternion.setFromEuler(eu.set(m.pitch, m.yaw, .10 + Math.sin(this.bp) * .025 * v, 'YXZ')); this.camYaw = m.yaw; const f = cam.aspect < 1 ? 86 : 70; this.fov = damp(this.fov, f, 10, dt); cam.fov = this.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    this.chi = this.pl.find((q) => q !== m && q.aiuta && q.sq === m.sq && Math.hypot(q.x - m.x, q.z - m.z) < 3) || null;
  }
  // compagno a terra a portata di mano: il tasto comincia, restare fermi finisce
  soccorri(dt, ev, sparo) {
    const m = this.me; if ((this.feT = (this.feT || 0) - dt) < 0) { this.feT = .15; this.ferito = this.pl.find((q) => q !== m && q.ko && q.alive && q.sq === m.sq && Math.hypot(q.x - m.x, q.z - m.z) < 2.4 && Math.abs(q.y - m.y) < 1.4) || null; }
    if (this.ferito && !this.aiP && ev.includes('use')) { this.aiP = this.ferito; this.aiT = 3; this.aiX = [m.x, m.z]; m.rel = this.plT = 0; this.vm.rel = -1; snd.ui.plate(); }
    const q = this.aiP; m.aiuta = !!q; if (!q) return false; if (!q.ko || !q.alive || sparo || ev.some((e) => VIA.has(e) && e !== 'use') || Math.hypot(m.x - this.aiX[0], m.z - this.aiX[1]) > .7 || !this.B.g) { this.aiP = null; m.aiuta = false; return false; }
    if ((this.aiT -= dt) <= 0) { this.aiP = null; m.aiuta = false; if (this.host) this.rianima(q, m); else this.send('rq', ['su', q.i], this.hid); return false; } return true;
  }

  self(dt) {
    const m = this.me, B = this.B, cam = this.cam, t = this.t; let ev = drain();
    // visuale, con aiuto alla mira al tocco
    // in mira la sensibilita' segue l'ingrandimento vero, un po' sotto: lo stesso gesto sposta il mirino di altrettanto con ogni arma, con piu' controllo
    const ing = Math.max(1, (this.largo || .7) / Math.tan(this.fov * Math.PI / 360)); let sens = lerp(1, OPT.adsSens * 1.07 * Math.pow(ing, -.8) * (this.wp && this.wp.scope ? OPT.otSens : 1), this.adsK), lx = I.lx * sens, ly = I.ly * sens * (OPT.inv ? -1 : 1); I.lx = I.ly = 0; this.look = [lx, ly]; if (this.trionfo && m.mode === 'ground' && B.g) { this.trionfo = false; this.emote(m.e.g.find(Boolean) || 'applauso'); if (m.em) this.orb = [m.yaw + Math.PI + .45, .06]; } if (m.em && this.balla(dt, ev, lx, ly)) return;
    if (I.touch && OPT.assist && m.mode === 'ground') { const h = this.assist(dt); if (h) { lx *= h.slow; ly *= h.slow; m.yaw += h.dy; m.pitch += h.dp; } }
    // modo semplice: spara da solo quando il mirino resta sul nemico
    if (I.touch && OPT.autofire && m.mode === 'ground') { const w = this.wp, on = w && !w.nade && this.sotto(w); this.autT = on ? (this.autT || 0) + dt : 0; if (this.autT > .11) { if (w.auto) this.autF = t + .12; else if (t >= this.next) this.press = .18; } }
    m.yaw = wrap(m.yaw - lx); m.pitch = clamp(m.pitch - ly, -1.45, 1.42);
    const s = Math.sin(m.yaw), c0 = Math.cos(m.yaw), fx = -s * I.my + c0 * I.mx, fz = -c0 * I.my - s * I.mx;
    if (m.mode === 'plane') { const q = this.plane(t); m.x = q.x; m.y = q.y; m.z = q.z; if ((ev.some((e) => e === 'use' || e === 'space' || e === 'press') || I.jump) && t > .8 || q.end) { m.mode = 'fall'; B.mode = 'fall'; B.p.set(q.x, q.y - 4, q.z); B.v.set(this.ph.x * 24, -6, this.ph.z * 24); snd.ui.open(); I.jump = false; I.crouch = false; } this.fly(dt, 26, 7); return; }
    if (m.mode === 'fall' || m.mode === 'chute') {
      const dive = clamp(-m.pitch - .55, 0, 1) * I.my; B.step({ x: fx, z: fz, dive }, dt); m.x = B.p.x; m.y = B.p.y; m.z = B.p.z; m.vx = B.v.x; m.vz = B.v.z; m.mode = B.mode; m.dive = dive; if (B.opened) { B.opened = false; snd.ui.open(); this.shk = .5; } if (B.landed) { B.landed = false; snd.ui.land(6); this.fx.dust(B.p, 1.5); this.dip = .22; this.equip(); I.fire = false; }
      if (m.mode !== 'ground') { this.fly(dt, m.mode === 'chute' ? 7.5 : 5.2, m.mode === 'chute' ? 2.6 : 1.4); return; } }
    // --- a terra
    const W = m.w[m.cur], wp = this.wp = W ? WEAPONS[W.k] : null, cura = this.coop && this.soccorri(dt, ev, I.fire); if (cura || this.ferito) ev = ev.filter((e) => e !== 'use'); for (const e of ev) { if (e === 'press') this.press = .18; else if (e === 'reload') this.reload(); else if (e === 'swap') this.swap(); else if (e === 'w0') this.swap(0); else if (e === 'w1') this.swap(1); else if (e === 'use' && this.near) this.ask(this.near); else if (e === 'plate' && m.ar <= PLATE * (PLATES - 1) + 49 && m.ar < PLATE * PLATES && m.plates > 0 && this.plT <= 0) { this.plT = 1.35; m.rel = 0; this.vm.rel = -1; snd.ui.plate(); } else if (e === 'riparo') this.copri(); else if (e.startsWith('e:')) { this.emote(e.slice(2)); if (m.em) { this.balla(dt, [], 0, 0); return; } } }
    const firing = (I.fire || this.press > 0 || this.bst > 0 || this.autF > t) && this.plT <= 0 && !cura && !B.scav, mirando = (I.ads || I.adsF) && !B.scav, ads = mirando && this.plT <= 0 && !(m.rel > 0 && wp && !wp.shell); this.riT = firing || ads ? .35 : Math.max(0, (this.riT || 0) - dt); const run = I.sprint && I.my > .3 && !firing && !ads && this.plT <= 0 && !I.crouch && !(I.touch && this.riT > 0);   // la levetta resta al bordo anche sparando: fra un colpo e l'altro l'arma non torna giu'
    if (this.sciv && !(B.slide > 0) && I.touch && I.sprint && I.crouch) I.crouch = false; this.sciv = B.slide > 0; // finita la scivolata si rialza e continua a correre
    const R = this.rip ? this.riparo(dt, fx, fz, ads || (firing && !!W && (W.n > 0 || !(m.rel > 0)) && !(m.rel > 0 && !wp.shell))) : null;
    const spd = (run ? 6.7 : m.cr ? 2.5 : 4.7) * (wp ? wp.move : 1.05) * lerp(1, .62, this.adsK) * (this.plT > 0 ? .62 : 1) * (B.wet ? .55 : 1); const jump = I.jump && !this.jw; this.jw = I.jump; if (jump && I.crouch) { I.crouch = false; } if (jump && !R && B.g && !B.scav && !(B.slide > 0) && I.my > -.2) { const f = davanti(this.w, m, m.yaw); if (f) { B.scav = new Scavalca(B, f, run); this.press = this.bst = 0; snd.step('legno', null, false, true); if (this.host) this.bots.hear(m.x, m.z, 14, m); } } if (R) B.step({ x: R.x, z: R.z, sprint: false, crouch: R.cr, jump: false, speed: R.v }, dt); else B.step({ x: fx, z: fz, sprint: I.sprint || this.runK > .5, crouch: I.crouch, jump: jump && !(I.crouch), speed: spd }, dt); if (cura) B.cr = true;
    if (B.fallV) { const v = B.fallV; B.fallV = 0; if (v > 3) { snd.ui.land(v); this.dip = Math.min(.3, v * .018); if (v > 13.5) { const h = (v - 13.5) * 9; if (this.host) this.apply(null, m, h, 'fall', null); else this.send('rq', ['self', h], this.hid); } } }
    m.x = B.p.x; m.y = B.p.y; m.z = B.p.z; m.vx = B.v.x; m.vz = B.v.z; m.cr = B.cr; m.air = !B.g; m.ads = ads; const sp = Math.hypot(m.vx, m.vz); m.sprint = run && sp > 5; this.runK = damp(this.runK || 0, run ? 1 : 0, 10, dt);
    // passi
    if (B.g && sp > 1 && !(B.slide > 0)) { this.stepD += sp * dt; if (this.stepD > (m.sprint ? 2.3 : m.cr ? 1.5 : 1.95)) { this.stepD = 0; snd.step(B.wet ? 'acqua' : this.under(m), null, m.sprint, true); if (this.host && !m.cr) this.bots.hear(m.x, m.z, m.sprint ? 17 : 9, m); } }
    // mira, ricarica, piastre
    this.adsK = clamp(this.adsK + (ads ? 1 : -1) * dt / (wp ? wp.adsT : .2), 0, 1); this.bloom = Math.max(0, this.bloom - dt * (firing ? 2.2 : 7));
    if (m.rel > 0) { m.rel -= dt; if (wp.shell && firing && W.n > 0) m.rel = 0; else if (m.rel <= 0) { const n = wp.shell ? 1 : Math.min(magSize(W) - W.n, m.ammo[wp.ammo]); W.n += n; m.ammo[wp.ammo] -= n; m.rel = 0; this.inv(); if (wp.shell && W.n < magSize(W) && m.ammo[wp.ammo] > 0) this.reload(); } }
    if (this.plT > 0) { if ((this.plT -= dt) <= 0) { m.plates--; if (this.host) { this.plate(m, true); } else this.send('rq', ['pl'], this.hid); snd.ui.plate(); this.inv(); } }
    if (this.autoR && t > this.autoR) { this.autoR = 0; if (W && W.n <= 0) { if (m.ammo[wp.ammo] > 0) this.reload(); else if (m.w[1 - m.cur] && (m.w[1 - m.cur].n > 0)) this.swap(); } }
    if (this.plT > 0) this.bst = 0; const attesa = (I.adsF && W && W.n > 0 && this.adsK < .88 && !(m.rel > 0)) || (!!R && !this.rip.pronto); if (attesa && this.press > 0) this.press = .18; if (firing && !attesa && W && t >= this.next && this.runK < .35 && !(m.rel > 0) && this.vm.w) { if (W.n > 0) { if (wp.burst && this.bst <= 0) this.bst = wp.burst; this.shoot(); if (W.n <= 0) this.bst = 0; if (!wp.auto || !(I.fire || this.autF > t)) this.press = 0; } else { snd.ui.dry(); this.next = t + .3; this.press = 0; if (m.ammo[wp.ammo] > 0) this.reload(); } }
    if (this.eject > 0 && (this.eject -= dt) <= 0 && this.vm.w) { this.eject = 0; a.copy(this.vm.w.userData.sock.eject || a.set(0, 0, 0)).applyMatrix4(this.vm.gun.matrixWorld); this.fx.casing(a, b.set(1, 0, 0).applyQuaternion(cam.quaternion), WEAPONS[this.vm.wk].cas); if (!wp || !wp.auto || this.burst % 2) snd.casing(this.under(m), wp && wp.pellets ? 1.5 : 1); }
    if (this.vm.via === 1) { this.vm.via = 2; this.vuoti(wp); }
    if (this.ferito) this.near = null; else this.loot(dt); this.vicino(dt);
    // --- occhio
    const eye = lerp(EYE, EYEC, clamp((1.78 - B.h) / .56, 0, 1)) - Math.max(0, 1.22 - B.h); this.camY = damp(this.camY, eye, 18, dt); this.dip = damp(this.dip, 0, 7, dt); const rk = 1 - Math.exp(-44 * dt), rx = this.rec[0] * rk, ry = this.rec[1] * rk; this.rec[0] -= rx; this.rec[1] -= ry; m.pitch = clamp(m.pitch + rx, -1.45, 1.42); m.yaw += ry; 
    // ritorno: finita la raffica la mira scende da sola, meno quello che hai gia' corretto col dito
    this.back = Math.max(0, (this.back || 0) + rx * .85 - Math.max(0, ly)); const bk = t - this.lastS > (wp && wp.auto ? Math.max(.10, 66 / wp.rpm) : .12) ? this.back * (1 - Math.exp(-7.5 * dt)) : 0; this.back -= bk; m.pitch -= bk;
    // sporgersi: la testa si sposta di lato e il busto si piega; mai dentro un muro
    m.le = R ? R.le : Math.abs(m.le) < .004 ? 0 : damp(m.le, 0, 16, dt); let sg = 0; if (m.le) { const g = Math.sign(m.le), ux = Math.cos(m.yaw) * g, uz = -Math.sin(m.yaw) * g, v = Math.abs(m.le) * SPORTO; sg = g * Math.min(v, Math.max(0, this.w.ray(m.x, this.ey + this.camY, m.z, ux, 0, uz, v + .16, null) - .16)); }
    this.shk = damp(this.shk, 0, 7, dt); const bob = B.g ? sp / 6 * (R ? .4 : 1) * lerp(1, .4, this.adsK) : 0; this.bp = (this.bp || 0) + dt * (3.6 + sp * 1.15); this.ey = damp(this.ey ?? B.p.y, B.p.y, Math.abs((this.ey ?? B.p.y) - B.p.y) > .6 ? 60 : 24, dt);
    cam.position.set(m.x + Math.cos(m.yaw) * (sg + Math.sin(this.bp) * .018 * bob), this.ey + this.camY - this.dip - Math.abs(sg) * .13 - Math.abs(Math.cos(this.bp)) * .030 * bob, m.z - Math.sin(m.yaw) * (sg + Math.sin(this.bp) * .018 * bob));
    const q = this.cp; molla(q, ['p', 'r', 'f'], q.w, dt); const k = this.shk * .013 * (this.scoped ? .35 : lerp(1, .6, this.adsK)), nz = (s) => Math.sin(t * 71 + s) * .6 + Math.sin(t * 43 + s * 2.3) * .4; cam.quaternion.setFromEuler(eu.set(m.pitch + q.p + nz(1) * k, m.yaw + nz(4) * k, q.r + nz(7) * k * 1.4 + (B.slide > 0 ? .05 : 0) - m.le * .10 - (R ? 0 : I.mx * .008), 'YXZ')); this.camYaw = m.yaw;
    // zoom: mirando si stringe un po' piu' dell'arma, e tenendo la mira ancora un filo; col nemico sotto il mirino anche dall'anca
    if ((this.miT = (this.miT || 0) - dt) < 0) { this.miT = .08; this.suB = !!wp && !wp.nade && !m.sprint && this.sotto(wp); } this.ferma = damp(this.ferma || 0, this.adsK > .9 ? 1 : 0, this.adsK > .9 ? 4 : 14, dt); this.su = damp(this.su || 0, this.suB ? 1 : 0, 6, dt); const str = (1 - .06 * this.ferma) * (1 - .045 * this.su);
    const asp = cam.aspect, base = asp < 1 ? 86 : 70, z = wp ? wp.zoom * (asp < 1 ? 1.25 : 1) * .96 * str : base; this.largo = Math.tan(base * Math.PI / 360); this.scoped = wp && wp.scope && this.adsK > .85; const e = ss(0, 1, this.adsK), f = wp && wp.scope ? (this.scoped ? z : lerp(base, 50, e)) : lerp(base * str, z, e); this.fov = wp && wp.scope && this.scoped ? f : damp(this.fov > 100 || this.fov < 20 ? base : this.fov, f + this.runK * 6 + (B.slide > 0 ? 6 : 0), 22, dt); const F = this.fov + q.f * (this.scoped ? .3 : 1); if (Math.abs(cam.fov - F) > .01) { cam.fov = F; cam.updateProjectionMatrix(); } cam.updateMatrixWorld();
    // luce sulle mani
    if ((this.lite -= dt) < 0) { this.lite = .1; this.sunny = this.w.sunVis(cam.position); this.roof = this.w.ray(cam.position.x, cam.position.y, cam.position.z, 0, 1, 0, 9, null) < 8.9; } this.w.probe(cam.position, up, dn); this.lu ||= up.clone(); this.ld ||= dn.clone(); this.lu.lerp(up, 1 - Math.exp(-8 * dt)); this.ld.lerp(dn, 1 - Math.exp(-8 * dt)); this.ls = damp(this.ls ?? 1, this.sunny, 10, dt);
    this.vm.update({ ads: this.adsK, sprint: m.sprint && this.runK > .3 || !!B.scav, speed: sp, ground: B.g, look: this.look, pitch: m.pitch, slide: B.slide > 0, plate: this.plT > 0, riparo: !!R && !this.rip.lato && !firing, shells: wp && wp.shell && m.rel > 0, n: W ? W.n : 0 }, dt, cam, cam.aspect); this.vm.light(this.lu, this.ld, this.ls);
  }
  // --- emote: ci si vede da fuori e la visuale gira attorno. Muoversi, sparare o essere colpiti la interrompe
  spazio(p, e) {
    const w = this.w, r = e.r || .55, h = e.h || 2; if (w.ray(p.x, p.y + .9, p.z, 0, 1, 0, h, null) < h - .9) return 'Qui il soffitto è troppo basso';
    for (let i = 0; i < 8; i++) { const q = i * Math.PI / 4, x = Math.cos(q), z = Math.sin(q); for (const y of [.5, 1.15]) if (w.ray(p.x, p.y + y, p.z, x, 0, z, r + .1, null) < r) return 'Serve più spazio attorno'; if (!(i & 1) && Math.abs(w.ray(p.x + x * .4, p.y + .7, p.z + z * .4, 0, -1, 0, 1.4, null) - .7) > .34) return 'Serve un punto più piano'; } return null;
  }
  emote(k) {
    const m = this.me, B = this.B, e = EMOTE[k]; if (!e || !pronta(k) || !m.alive || m.mode !== 'ground' || !B.g || B.slide > 0) return; const no = this.spazio(m, e); if (no) { this.hud.note(no); return; }
    if (!m.em) { let g = 0; this.orb = [m.yaw + .30, .10]; b.set(m.x, m.y + 1.3, m.z); for (const o of [.30, -.30, .75, -.75, 1.4, -1.4, 2.2, -2.2]) { const r = this.indietro(m.yaw + o, .10, 3); if (r > g + .4) { g = r; this.orb[0] = m.yaw + o; } if (r > 2.4) break; } this.emD = .2; m.sol.key = ''; if (!this.detto && !this.over) { this.detto = true; this.hud.note(I.touch ? 'Trascina a destra per girare attorno, muoviti per smettere' : 'Muovi il mouse per girare attorno, muoviti per smettere'); } } this.rip = null; this.copre = false; this.near = null; this.scoped = false;
    m.em = k; m.volta = m.volta ? 0 : 1; this.emT = 0; this.emF = false; m.rel = this.plT = this.bst = this.adsK = this.press = this.runK = m.le = 0; m.ads = m.sprint = false; this.vm.rel = -1; I.ads = I.adsF = I.crouch = false; if (this.host && !m.cr) this.bots.hear(m.x, m.z, 14, m);
  }
  finita() { const m = this.me; if (!m.em) return; m.em = null; m.cr = false; this.terza = false; m.yaw = wrap(this.orb[0]); m.pitch = clamp(-this.orb[1], -1.2, 1.2); this.rec[0] = this.rec[1] = this.back = 0; if (m.alive) this.equip(); }
  // quanto puo' allontanarsi la camera dal punto b, guardando verso o0 (giro) e o1 (altezza): la fermano i muri e i cespugli che coprirebbero la figura
  indietro(o0, o1, D) {
    const w = this.w, c = Math.cos(o1); a.set(-Math.sin(o0) * c, -Math.sin(o1), -Math.cos(o0) * c); let r = Math.min(D, w.ray(b.x, b.y, b.z, -a.x, -a.y, -a.z, D + .3, null) - .25);
    for (const q of w.cespugli || []) { const x = b.x - q[0], z = b.z - q[2], s = q[3]; if (Math.abs(x) > D + s || Math.abs(z) > D + s) continue; const y = b.y - q[1] - .45 * s, h = x * a.x + y * a.y + z * a.z, k = h * h - x * x - y * y - z * z + s * s, t = h - Math.sqrt(Math.max(0, k)); if (k > 0 && t > 0) r = Math.min(r, Math.max(1.4, t - .1)); } return r;
  }
  // un fotogramma di emote; falso quando finisce, e il fotogramma prosegue in prima persona
  balla(dt, ev, lx, ly) {
    const m = this.me, B = this.B, cam = this.cam, k = m.em, e = EMOTE[k], w = this.w, mv = Math.hypot(I.mx, I.my), n = ev.find((x) => x.startsWith('e:')); if (n && !this.over) { this.emote(n.slice(2)); if (m.em !== k) return this.balla(dt, [], lx, ly); } this.emT += dt; if (mv < .2) this.emF = true; const fine = !clipDi(k).l && this.emT > giroDi(k) + .12;
    if (this.over) { if (fine && this.emT > giroDi(k) + 1.1) { m.volta = m.volta ? 0 : 1; this.emT = 0; } } else if (fine || !B.g || I.fire || I.ads || I.adsF || I.jump || I.crouch || mv > .3 && (this.emF || this.emT > .8) || ev.some((x) => VIA.has(x))) { this.finita(); return false; }
    B.step({ x: 0, z: 0, sprint: false, crouch: false, jump: false, speed: 0 }, dt); m.x = B.p.x; m.y = B.p.y; m.z = B.p.z; m.vx = m.vz = 0; m.cr = !!e.terra; m.air = false;
    const asp = cam.aspect, O = this.orb, D = asp < 1 ? 4 : 3.1; O[0] = wrap(O[0] - lx + (this.over ? dt * .16 : 0)); O[1] = clamp(O[1] + ly, -.45, 1.15); const u = ss(0, 1, this.emD / D); this.ey = damp(this.ey ?? m.y, m.y, 24, dt); b.set(m.x, this.ey + lerp(this.camY, e.terra ? .55 : e.su ? 1.1 : 1.15, u), m.z);
    const q = this.indietro(O[0], O[1], D), r = this.emD = Math.min(q, damp(this.emD, D, 8, dt)); this.terza = r > .75; cam.position.copy(b).addScaledVector(a, -Math.max(.05, r)); cam.position.y = Math.max(cam.position.y, w.height(cam.position.x, cam.position.z) + .2); this.shk = damp(this.shk, 0, 7, dt); cam.quaternion.setFromEuler(eu.set(-O[1], O[0], 0, 'YXZ')); this.camYaw = O[0]; this.fov = damp(this.fov, asp < 1 ? 78 : 62, 10, dt); cam.fov = this.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); return true;
  }
  // musica di chi balla, e pendenza sotto i suoi piedi
  balli() {
    for (const p of this.pl) {
      if (!p.alive || !p.em || p.mode !== 'ground' || !pronta(p.em)) { if (p.mk) { p.mk = null; snd.ballo(p.i, null); } continue; } const k = p.em + (p.volta || 0); if (p.mk !== k) { p.mk = k; p.mt = this.t; }
      snd.ballo(p.i, { id: EMOTE[p.em].m, giro: giroDi(p.em), volta: p.volta || 0, t: this.t - p.mt, p: p.me ? null : p, g: p.me ? .75 : 1 });
    }
  }
  pendio(p, R, dt) {
    const suolo = (p.em || p.ko) && Math.abs(this.w.height(p.x, p.z) - p.y) < .15, terra = p.ko || p.em && EMOTE[p.em].terra; if (suolo) this.w.normal(p.x, p.z, a); else a.set(0, 1, 0); if (terra || p.tn) { p.tn ||= new THREE.Vector3(0, 1, 0); p.tn.lerp(terra ? a : up.set(0, 1, 0), 1 - Math.exp(-9 * dt)).normalize(); if (!terra && p.tn.y > .9999) p.tn = null; else { q4.setFromUnitVectors(up.set(0, 1, 0), p.tn); R.quaternion.setFromAxisAngle(up, p.yaw).premultiply(q4); } }
    if (!suolo || terra || a.y < .5) return null; const s = Math.sin(p.yaw), c = Math.cos(p.yaw), x = -a.x / a.y, z = -a.z / a.y; return [x * c - z * s, x * s + z * c];
  }
  // --- riparo: il tasto entra ed esce; dentro, il corpo sta contro il muro e mira e fuoco lo fanno sporgere
  copri() {
    const m = this.me, B = this.B; if (this.rip) { const c = this.rip.c; this.rip = null; I.crouch = !c.alto; snd.ui.click(); return; } if (!B.g || B.slide > 0) return;
    const c = this.aPortata() || trova(this.w, m.x, m.y, m.z, m.yaw, 2.3); if (!c) { this.hud.note('Nessun riparo vicino'); return; } this.rip = new Riparo(this.w, c); if (c.alto) I.crouch = false; this.R_ = { x: 0, z: 0, v: 0, cr: false, le: 0 }; snd.step(this.under(m), null, true, true); if (navigator.vibrate && I.touch && this.opt.vibra) navigator.vibrate(14);
  }
  riparo(dt, x, z, fuori) {
    const m = this.me, r = this.R_; if (this.rip.passo(this.B, m.yaw, m.pitch, { x, z, fuori, corre: I.sprint && !I.touch, salta: I.jump, giu: I.crouch }, dt, r)) return r; this.rip = null; I.crouch = false; return null;
  }
  // il riparo proprio li' accanto: parete a un passo, posto giusto a un passo, non alle spalle; correndo conta solo quella verso cui si va.
  // Una volta trovato vale un po' piu' largo, cosi' il tasto non sfarfalla
  aPortata() {
    const m = this.me, B = this.B, k = this.copre ? 1.35 : 1; if (!B.g || B.slide > 0) return null; const dx = Math.sin(m.yaw), dz = Math.cos(m.yaw), f = m.sprint ? .35 : this.copre ? -.55 : -.3;
    return trova(this.w, m.x, m.y, m.z, m.yaw, 1.0 * k, (c, o) => dx * c.nx + dz * c.nz > f && Math.hypot(o[0] - m.x, o[1] - m.z) < 1.15 * k);
  }
  vicino(dt) { if ((this.vT = (this.vT || 0) - dt) > 0) return; this.vT = .12; const m = this.me; this.fin = this.B.g && !!davanti(this.w, m, m.yaw); if (this.rip || this.aPortata()) { this.copre = true; this.vN = 0; } else if (this.copre && ++this.vN > 1) this.copre = false; }
  under(p) { const r = this.w.ray(p.x, p.y + .4, p.z, 0, -1, 0, 1, this.H); return r < 1 ? this.w.surf(this.H.layer) : 'terra'; }
  // c'e' un nemico proprio sotto il mirino, in vista e a portata?
  sotto(w) {
    const cam = this.cam; a.set(0, 0, -1).applyQuaternion(cam.quaternion); const lim = this.adsK > .8 ? Math.min(90, w.r1 * 1.1) : Math.min(28, w.r0 + 6);
    for (const p of this.pl) { if (p.sq === this.me.sq || !p.alive || p.ko || p.mode !== 'ground') continue; corpo(p, p.cr ? .8 : 1.25, b).setY(p.y).sub(cam.position); const D = Math.hypot(b.x, b.z); if (D > lim) continue; const h = Math.hypot(a.x, a.z) || 1e-3, dentro = Math.abs(b.x * a.z - b.z * a.x) / h, y = cam.position.y + a.y / h * D - p.y; if (b.x * a.x + b.z * a.z > 0 && dentro < .26 && y > .15 && y < (p.cr ? 1.25 : 1.85) && this.w.clear(cam.position, corpo(p, p.cr ? .8 : 1.25, c))) return true; }
    return false;
  }
  // vicino a un nemico la visuale rallenta, tanto piu' quanto piu' il mirino gli e' addosso, e fa da sola una parte della strada quando lui si sposta.
  // Sul corpo lascia fare al dito: non tira verso il petto chi sta mirando alla testa
  assist(dt) {
    const m = this.me, cam = this.cam, in_ = I.fire || I.ads || I.adsF; let bp = null, bk = 1; a.set(0, 0, -1).applyQuaternion(cam.quaternion); for (const p of this.pl) { if (p.sq === m.sq || !p.alive || p.ko || p.mode !== 'ground') continue; corpo(p, p.cr ? .8 : 1.2, b).sub(cam.position); const D = b.length(); if (D > 75) continue; const k = Math.acos(clamp(b.dot(a) / D, -1, 1)) / (.075 * clamp(14 / D, .5, 1.8)); if (k < bk) { bk = k; bp = p; } }
    if (bp && (this.asT = (this.asT || 0) - dt) < 0) { this.asT = .15; this.asV = this.w.clear(cam.position, corpo(bp, 1.2, c)); } if (!this.asV) bp = null;
    this.asK = damp(this.asK || 0, bp ? 1 - ss(.4, 1, bk) : 0, 16, dt); if (!bp) { this.asB = null; return this.asK > .02 ? { slow: 1 - .45 * this.asK, dy: 0, dp: 0 } : null; }
    const q = corpo(bp, bp.cr ? .8 : 1.2, c), ex = q.x - cam.position.x, ez = q.z - cam.position.z, D = Math.hypot(ex, ez), ty = Math.atan2(-ex, -ez), dy = wrap(ty - m.yaw), giro = this.asB === bp ? clamp(wrap(ty - this.asY), -1.5 * dt, 1.5 * dt) * this.asK * (in_ ? .45 : .2) : 0, lat = .06 / D, giu = Math.atan2(bp.y + (bp.cr ? .5 : .85) - cam.position.y, D), su = Math.atan2(bp.y + (bp.cr ? 1.12 : 1.66) - cam.position.y, D), g = (in_ ? 2.6 : .9) * dt;
    this.asB = bp; this.asY = ty; return { slow: 1 - .45 * this.asK, dy: (dy - clamp(dy, -lat, lat)) * g + giro, dp: (clamp(m.pitch, giu, su) - m.pitch) * g * .7 };
  }
  loot(dt) { // munizioni e piastre da sole; le armi si scambiano col tasto
    if ((this.lT = (this.lT || 0) - dt) > 0) return; this.lT = .12; const m = this.me; let bi = null, bd = 2.3; a.set(-Math.sin(m.yaw), 0, -Math.cos(m.yaw)); for (const i of this.items.values()) { const dx = i.x - m.x, dz = i.z - m.z; if (Math.abs(dx) > 2.4 || Math.abs(dz) > 2.4 || Math.abs(i.y - m.y) > 1.6) continue; const D = Math.hypot(dx, dz); if (i.t !== 'w' && D < 1.35 && this.can(m, i)) { this.ask(i); return; } if (i.t === 'w') { if (!m.w[1] && D < 1.35) { this.ask(i); return; } const k = D * (1.5 - (dx * a.x + dz * a.z) / (D || 1) * .5); if (k < bd) { bd = k; bi = i; } } } this.near = bi; }
  // terza persona in aereo, caduta e paracadute
  fly(dt, dist, h) { const m = this.me, cam = this.cam; this.fd = damp(this.fd ?? dist, dist, 3, dt); this.fh = damp(this.fh ?? h, h, 3, dt); const p = clamp(m.pitch - .22, -1.2, .7); a.set(-Math.sin(m.yaw) * Math.cos(p), Math.sin(p), -Math.cos(m.yaw) * Math.cos(p)); b.set(m.x, m.y + (m.mode === 'plane' ? 2 : 1.2), m.z); const r = m.mode === 'plane' ? this.fd : Math.min(this.fd, this.w.ray(b.x, b.y, b.z, -a.x, -a.y, -a.z, this.fd + .4, null) - .4); cam.position.copy(b).addScaledVector(a, -r); cam.position.y = Math.max(cam.position.y + this.fh * .25, this.w.height(cam.position.x, cam.position.z) + .4); this.shk = damp(this.shk, 0, 5, dt); const k = this.shk * .03 + (m.mode === 'fall' ? .0025 : 0); cam.quaternion.setFromEuler(eu.set(p + .02 + (Math.random() - .5) * k, m.yaw + (Math.random() - .5) * k, 0, 'YXZ')); this.camYaw = m.yaw; const f = damp(this.fov, m.mode === 'fall' ? 84 : 72, 4, dt); this.fov = f; cam.fov = f * (cam.aspect < 1 ? 1.15 : 1); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); }
  ghost(dt) { // dopo la morte: si guarda chi e' rimasto
    const cam = this.cam; for (const e of drain()) { if (e === 'press' || e === 'swap' || e === 'use') this.nextSpec(1); } this.specT = (this.specT || 0) + dt; this.orbit[0] -= I.lx; this.orbit[1] = clamp(this.orbit[1] + I.ly, -.3, 1.2); I.lx = I.ly = 0; if ((!this.spec || !this.spec.alive) && this.specT > 2.2 && !this.over) this.nextSpec(1); const s = this.spec && this.specT > 2.2 ? this.spec : this.over && this.win ? this.win : this.me; const dead = s === this.me && !s.alive; if (dead) this.orbit[0] += dt * .25;
    const yaw = (dead ? 0 : s.yaw) + this.orbit[0] + (this.over && !dead ? Math.PI + .4 : 0), p = this.orbit[1] + (dead ? .25 : 0); this.sy = this.sLast === s ? this.sy + wrap(yaw - this.sy) * (1 - Math.exp(-7 * dt)) : yaw; this.sLast = s; a.set(-Math.sin(this.sy) * Math.cos(p), -Math.sin(p), -Math.cos(this.sy) * Math.cos(p)); b.set(s.x, s.y + (dead ? .6 : 1.5), s.z); const D = dead ? 3.6 : 3.1, r = Math.min(D, this.w.ray(b.x, b.y, b.z, -a.x, -a.y, -a.z, D + .3, null) - .3); cam.position.copy(b).addScaledVector(a, -Math.max(.4, r)); cam.position.y = Math.max(cam.position.y, this.w.height(cam.position.x, cam.position.z) + .25); cam.quaternion.setFromEuler(eu.set(-p, this.sy, 0, 'YXZ')); this.camYaw = this.sy; if (Math.abs(cam.fov - 66) > .1) { cam.fov = 66; cam.updateProjectionMatrix(); } this.fov = 66; cam.updateMatrixWorld(); }
  nextSpec(k) { let l = this.pl.filter((p) => p.alive && p.sq === this.me.sq); if (!l.length) l = this.pl.filter((p) => p.alive); if (!l.length) return; const i = l.indexOf(this.spec); this.spec = l[(i + k + l.length) % l.length]; this.orbit = [0, .25]; this.hud.watch(this.spec); }

  bodies(dt) {
    const cam = this.cam, cp = cam.position; this.m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert()); this.frus.setFromProjectionMatrix(this.m4); this.fr = (this.fr || 0) + 1; const sph = this.sph ||= new THREE.Sphere(); const zoom = 70 / cam.fov; this.fx.cs.count = 0;
    for (const p of this.pl) {
      const s = p.sol, R = s.root, fp = p.me && p.alive && (p.mode === 'ground' && !this.terza || p.mode === 'plane'); const hide = fp || p.mode === 'plane' || (!p.alive && this.t - p.deadT > 40) ; const ch = p.mode === 'chute' && p.alive; if (ch && !p.ch) { p.ch = makeChute(VELE[p.e.p]); this.scene.add(p.ch); p.chT = 0; } if (!ch && p.ch) { butta(p.ch); p.ch = null; }
      if (hide) { R.visible = R.matrixWorldAutoUpdate = false; continue; } const D = cp.distanceTo(sph.center.set(p.x, p.y + 1, p.z)); sph.radius = p.ch ? 6 : 1.7; const vis = D < 320 && this.frus.intersectsSphere(sph); R.visible = R.matrixWorldAutoUpdate = vis || D < 14;      // chi non si vede non aggiorna nemmeno lo scheletro
      if (p.ch) { p.chT += dt; const k = ss(0, .5, p.chT); p.ch.visible = R.visible; p.ch.position.set(p.x, p.y, p.z); p.ch.scale.set(k, lerp(1.25, 1, k), k); p.ch.rotation.set(clamp(-(p.vz * Math.cos(p.yaw) + p.vx * Math.sin(p.yaw)) * -.012, -.2, .2), p.yaw, Math.sin(this.t * 1.1 + p.i) * .05); const u = p.ch.userData.mat.uniforms; u.uUp.value.set(.45, .54, .68); u.uDn.value.set(.42, .38, .32); }
      if (!R.visible) { if (!p.alive && s.dead < 1) { s.dead = 1; s.skip = s.need = true; } this.steps(p, dt, D, true); continue; }
      if (D < 70 && (p.alive ? p.mode === 'ground' && !p.air : p.nrm || p.mode === 'ground')) this.fx.contact(p, p.yaw, p.alive ? 1.05 : 1.2, p.alive ? 1.05 : 2.3);
      const e = D / zoom, skip = e > 110 ? 3 : e > 55 ? 2 : 1; p.acc = (p.acc || 0) + dt; R.position.set(p.x, p.y, p.z); if (!(!p.alive && p.nrm)) R.rotation.set(0, p.yaw, 0); else { q4.setFromUnitVectors(a.set(0, 1, 0), p.nrm); R.quaternion.setFromAxisAngle(a, p.yaw).premultiply(q4); }
      s.setLod(e < 13 ? 0 : e < 42 ? 1 : 2); if ((this.fr + p.i) % skip) continue; const k = p.acc; p.acc = 0; if (!p.alive && s.dead >= 1 && !s.need) { continue; } s.need = false; const w = p.me || p.b ? p.w[p.cur] && p.w[p.cur].k : p.wk || 'vespa'; s.setWeapon(w); const sn = Math.sin(p.yaw), cs = Math.cos(p.yaw), sl = p.mode === 'ground' ? this.feet(p, sn, cs, D) : null, pi = p.alive && (p.em || p.ko || p.tn) ? this.pendio(p, R, k) : null;
      if (!p.alive || p.mode !== 'ground' || e > 60) p.wl = undefined; else if ((this.fr + p.i) % 3 === 0 || skip > 1) { const c = Math.cos(p.pitch); corpo(p, p.cr ? .95 : 1.36, a); p.wl = this.w.ray(a.x, a.y, a.z, -sn * c, Math.sin(p.pitch), -cs * c, 1.6, null); }
      s.update({ wall: p.wl, v: [p.vx * cs - p.vz * sn, p.vx * sn + p.vz * cs], pitch: p.pitch, crouch: p.cr, sprint: p.sprint, ground: !p.air, ads: p.ads, fire: p.fire > 0, reload: p.rel > 0, mode: p.alive ? p.mode : 'dead', dive: p.dive || 0, foot: sl, le: p.le, ko: p.ko, emote: p.em, volta: p.volta, piano: pi }, k); s.light(this.w, p, k); this.steps(p, dt, D);
    }
  }
  feet(p, s, c, D) { if (D > 30 || Math.hypot(p.vx, p.vz) > .5) return null; const h = this.w.height(p.x, p.z); if (Math.abs(h - p.y) > .15) return null; const f = (k) => clamp(this.w.height(p.x + c * k * .13, p.z - s * k * .13) - h, -.2, .2); return [f(1), f(-1)]; }
  steps(p, dt, D, cieco) { if (p.me || !p.alive || D > 24 || p.mode !== 'ground') return; const v = Math.hypot(p.vx, p.vz); if (v < 1 || p.cr) return; const n = p.sol.passi, tocca = !cieco && n !== p.pn; p.pn = n; p.sd = (p.sd || 0) + v * dt; if (cieco ? p.sd > 2 : tocca && p.sd > .5) { p.sd = 0; snd.step(this.under(p), p, v > 5.4, false); } }
  dispose() { this.dead_ = true; for (const f of this.off) f(); for (const p of this.pl) { this.scene.remove(p.sol.root); p.sol.dispose(); snd.ballo(p.i, null); if (p.ch) butta(p.ch); } scordaCorpi(); butta(this.planeM); this.fx.clear(); }
}
