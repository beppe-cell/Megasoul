// Soldato in terza persona. Gambe, bacino e cadute vengono da clip vere (CC0) riportate sul nostro scheletro; mira, prese e
// ricarica si calcolano. Alla fine contano solo le rotazioni: le ossa restano sempre attaccate e della stessa lunghezza.
import * as THREE from 'three';
import { M, LOOKS, tpWeapon, corpoDi, persona, lasciaPersona } from './models.js';
import { litMaterial } from './gfx.js';
import { WEAPONS } from './weapons.js';
import { accessoriPronti, forma, divisa, pezziDi, verniceDi, PERSONAGGI, EMOTE } from './skin.js';
import { pronta, clipDi, giroDi, segui, Effetto } from './emote.js';
import { v3, qt, ypr, aimFrom, twoBone, hinge, elbow, limit, armHelp, Mix, setBody, inside, front, D0, OFF, LEN, clamp, lerp, ss, damp, wrap, molla, spinta } from './pose.js';
export { clamp, lerp, ss, damp } from './pose.js';

const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const col = (i) => Object.fromEntries(Object.entries(WEAPONS).map(([k, w]) => [k, w.tp[i]])), SIDES = ['R', 'L'];
const BUTT = col(0), LONG = col(1); // distanza del calcio; e da fuori le armi lunghe sono un filo piu' corte: la mano sinistra ci arriva senza tirarle nel petto
const MAG0 = [0, -.07, .04], BX = .17, BZ = .07; // da dove il calcio comincia a cercare l'appoggio nell'incavo della spalla
// arma in corsa e contro un muro: giro, alzo, rollio, posizione rispetto alle spalle
const POSE = { corsa: [.433, -.007, .128, .141, -.099, -.377], corsaP: [-.046, -.304, .093, .008, -.17, -.362], muro: [-.09, 1.35, .75, .11, -.01, -.25], muroP: [.06, 1.24, .09, .09, -.07, -.24] };
const BLADE = col(2); // quanto si girano le spalle: piu' l'arma e' lunga, piu' la spalla sinistra va avanti
export const SKINS = [[1, 1, 1], [.86, .74, .66], [.60, .44, .36], [.33, .24, .195], [1.06, .97, .90]];
const PIEGA = .36;            // busto di chi si sporge da un riparo, in radianti
const DITA = ['thb', 'idx', 'mid', 'rng', 'pin'], RACC = [0, -.62, -.20, .22, .66], C45 = Math.SQRT1_2; // RACC: verso il medio, con le dita a punta
const ASSE = [new THREE.Vector3(C45, -C45, 0), new THREE.Vector3(-C45, -C45, 0)], DORSO = [new THREE.Vector3(C45, C45, 0), new THREE.Vector3(-C45, C45, 0)]; // assi delle mani a riposo: verso le dita, dorso
const DIE = { back: ['dieB', 'dieC'], front: ['dieA'], any: ['dieD'] };

// Andatura: per ogni clip la parte di ciclo in cui ciascun piede e' a terra (destro da-a, sinistro da-a), letta dall'altezza della suola.
const APPOGGI = { walk: [.03, .55, .53, 1.05], run: [.10, .48, .60, .98], sprint: [.11, .37, .58, .84], cwalk: [0, .50, .52, 1.01] };
// bacino, per andatura (cammina, corre, scatta, accucciato): giro verso la gamba avanti, fianco che cede, peso verso il piede a terra, giro delle spalle al contrario
const BACINO = [[.015, .035, .016, -.03], [.115, .050, .010, 0], [.165, .055, .006, 0], [.085, .030, .018, -.07]];
const SPINTA = 120; // accelerazione massima del piede in aria, metri al secondo quadrato
const giro = (x) => x - Math.floor(x), GI = 6.283185;
// la clip da accucciato porta avanti il piede di scatto e poi aspetta: qui il tempo rallenta mentre il piede passa e recupera dopo
const basso = (p) => { const h = p < .5 ? 0 : .5, u = (p - h) * 2; return h + (u - .0875 * (Math.sin(GI * (u - .44)) + Math.sin(GI * .44))) / 2; };
const GIU = [.25, .06];           // punto della clip delle flessioni usato da chi e' a terra, e quanto ondeggia
export class Soldier {
  constructor(o = {}) {
    const S = M.soldier, B = this.B = {}; this.N = M.anim.bones; this.pi = this.N.map((n) => this.N.indexOf(S.par[n]));
    this.root = new THREE.Group(); this.name = o.name;
    const bones = S.names.map((n) => { const b = new THREE.Bone(); b.name = n; B[n] = b; return b; });
    for (const n of S.names) { const p = S.par[n]; B[n].position.copy(OFF[n]); if (p) B[p].add(B[n]); }
    this.root.add(B.hips); this.skel = new THREE.Skeleton(bones, S.inv);
    this.mat = litMaterial({ ...S.maps, tint: true }); const u = this.mat.uniforms; if (o.suit) u.uSuit.value.set(...o.suit); if (o.vest) u.uVest.value.set(...o.vest); u.uSkin.value.set(...SKINS[(o.skin || 0) % SKINS.length]);
    this.corpo = corpoDi(o.e ? pezziDi(o.e).pz : o.pezzi || LOOKS[(o.look || 0) % LOOKS.length]); this.lods = this.corpo.map((g, i) => { const m = new THREE.SkinnedMesh(g, this.mat); m.bind(this.skel, new THREE.Matrix4()); m.frustumCulled = false; m.visible = i === 0; this.root.add(m); return m; });
    this.lod = 0; this.ombra();
    this.P = {}; this.Q = {}; this.help = []; for (const n of S.names) if (!/^(thb|idx|mid|rng|pin)/.test(n)) { this.Q[n] = qt(); if (this.N.includes(n)) this.P[n] = v3(); else this.help.push(n); }
    this.mix = new Mix(this.N.length); this.old = this.N.map(qt); this.now = this.N.map(qt); this.oldH = v3(); this.fade = 0; this.fadeT = .2; this.key = '';
    this.t = Math.random() * 9; this.ph = Math.random(); this.sp = 0; this.cr = 0; this.ai = 0; this.run = 0; this.air = 0; this.land = 9; this.landK = 0; this.da = 0; this.back = 1; this.kick = 0; this.rel = 0; this.rt = 0; this.fall = 0; this.chute = 0; this.dead = 0; this.fq = qt(); this.cl = { p: 0, r: 0, y: 0, h: 0, vp: 0, vr: 0, vy: 0, vh: 0 }; this.sl = 0;
    this.sw = { R: null, L: null }; this.slow = qt(); this.piedi = SIDES.map(() => ({ on: false, no: false, x: 0, z: 0, y: 0, ex: 0, ez: 0, ey: 0, p: 1, t: 1, k: 0, g: null, v: v3(), m: v3(), n: v3(), q: v3() })); this.c = [0, .5, .5, 1]; this.fermo = true; this.passi = 0;
    this.gun = new THREE.Group(); this.root.add(this.gun); this.wk = null; this.lod = 0; if (o.e) this.vesti(o.e);
  }
  // tutto l'aspetto in un colpo solo, anche a figura gia' in scena (il negozio lo cambia mentre lo si guarda)
  vesti(e) {
    this.e = e; const { pz, a } = pezziDi(e), g = this.corpo = corpoDi(pz, this.corpo); if (!this.per) this.lods.forEach((m, i) => { m.geometry = g[i]; }); divisa(this.mat, e.s); this.mat.uniforms.uSkin.value.set(...SKINS[e.c % SKINS.length]);
    const k = a.join(); if (k !== this.aKey) { this.aKey = k; this.accessori(a); } this.figura(PERSONAGGI[e.u] && PERSONAGGI[e.u].m ? e.u : null); if (this.wk) this.setWeapon(this.wk);
  }
  // personaggio intero al posto del soldato: finche' il suo file non arriva si vede il soldato
  figura(id) {
    if (id === this.pid) return; this.pid = id; if (!id) { this.togliFigura(); return; }
    const prova = (n) => persona(id).then((p) => {
      if (this.pid !== id || this.via) return; const v = this.per, m = this.matP; p.n++; this.per = p; this.matP = litMaterial({ ...p.maps, persona: true }); this.lods.forEach((q, i) => { q.geometry = p.lod[i]; q.material = this.matP; }); for (const x of this.acc || []) for (const q of x) q.visible = false; this.lit = false; if (v) { v.n--; m.dispose(); lasciaPersona(v); }
    }).catch(() => { if (n < 5 && this.pid === id && !this.via) setTimeout(() => prova(n + 1), 900); }); prova(0);
  }
  togliFigura() { const p = this.per; if (!p) return; this.per = null; this.lods.forEach((m, i) => { m.geometry = this.corpo[i]; m.material = this.mat; }); this.matP.dispose(); this.matP = null; for (const a of this.acc || []) a.forEach((m, i) => { m.visible = i === Math.min(this.lod, 1); }); this.lit = false; p.n--; lasciaPersona(p); }
  // pezzi rigidi del negozio appesi a testa e busto: arrivano quando il file e' pronto
  accessori(l) {
    for (const m of this.acc || []) for (const q of m) q.removeFromParent(); this.acc = []; const S = M.soldier, n = this.nAcc = (this.nAcc || 0) + 1; l = l.filter(Boolean); if (!l.length) return;
    accessoriPronti().then(() => { if (n !== this.nAcc) return; for (const k of l) { const d = forma(k); if (!d || !this.B[d.o]) continue; this.matA ||= litMaterial({ vertexColors: true, finitura: true }); this.acc.push(d.l.map((g, i) => { const m = new THREE.Mesh(g, this.matA); m.frustumCulled = false; m.visible = !this.per && i === Math.min(this.lod, 1); m.layers.enable(1); this.B[d.o].add(m); return m; })); } this.lit = false; }).catch(() => {});
  }
  setWeapon(k, v = verniceDi(this.e, k)) {
    if (k === this.wk && v === this.wv) return; this.wk = k; this.wv = v; this.gun.clear(); this.w = null;
    if (k) { this.w = tpWeapon(k, null, v); this.gun.add(this.w); this.w.traverse((m) => { if (m.isMesh) m.layers.enable(1); }); this.hull = hull(this.w); this.gun.scale.z = LONG[k]; }
    this.fingers(k ? 1 : 0);
  }
  fingers(k) {
    const g = k && this.wk ? M.grips[this.wk] : null;
    for (const s of SIDES) for (const f of ['thb', 'idx', 'mid', 'rng', 'pin']) for (let i = 1; i < 4; i++) { const b = this.B[f + i + s]; if (g) b.quaternion.fromArray(g[s][f + i]); else b.quaternion.setFromAxisAngle(Z, (s === 'R' ? -1 : 1) * (f === 'thb' ? .15 : .35)); }
    this.fk = k;
  }
  // l'ombra la fa sempre il corpo di mezzo, anche quando da vicino si vede quello fine: in quel caso lo guarda solo il sole (strato 1)
  ombra() { const k = Math.min(1, this.lods.length - 1); this.lods.forEach((m, i) => { m.visible = i === this.lod || (i === k && this.lod < k); if (i !== k) return; m.layers.set(1); if (i === this.lod) m.layers.enable(0); }); }
  setLod(l) { if (l === this.lod) return; this.lod = l; this.ombra(); for (const a of this.acc || []) a.forEach((m, i) => { m.visible = !this.per && i === Math.min(l, 1); }); }

  // proiettile addosso: da = lato da cui arriva rispetto a dove guarda (0 davanti), testa, forza
  urto(da, testa, f) { const c = this.cl, k = Math.max(0, 1 - Math.hypot(c.p, c.r) / .26), q = Math.min(1.3, f) * k; c.vp += spinta(Math.cos(da) * (testa ? .09 : .16) * q, 15); c.vr += spinta(-Math.sin(da) * .13 * q, 15); c.vy += spinta((Math.random() < .5 ? -1 : 1) * .12 * q, 15); if (testa) c.vh += spinta(Math.cos(da) * .34 * Math.min(1.2, f) * Math.max(0, 1 - Math.abs(c.h) / .5), 20); }

  // s: { v:[x,z] velocita' nel riferimento del corpo, pitch, crouch, sprint, ground, ads, fire, reload, mode:'ground'|'fall'|'chute'|'dead', foot, dive }
  update(s, dt) {
    const S = this, sp = Math.hypot(s.v[0], s.v[1]); S.t += dt; S.sp = damp(S.sp, sp, 11, dt); S.tk = damp(S.tk || 0, s.crouch && !s.ground && s.mode === 'ground' ? 1 : 0, s.ground ? 12 : 20, dt); S.cr = damp(S.cr, s.crouch ? 1 : 0, 10 + S.tk * 10, dt);      // tk: raccolto in aria, mentre passa da una finestra
    S.le = damp(S.le || 0, s.le || 0, 20, dt);
    S.ai = damp(S.ai, s.ads || s.fire ? 1 : 0, 12, dt); S.run = damp(S.run, s.sprint && sp > 2 ? 1 : 0, 8, dt); S.kick = damp(S.kick, 0, 14, dt); molla(S.cl, ['p', 'r', 'y'], 15, dt); molla(S.cl, ['h'], 20, dt); S.cl.p = clamp(S.cl.p, -.24, .24); S.cl.r = clamp(S.cl.r, -.18, .18); S.cl.y = clamp(S.cl.y, -.16, .16);
    S.fall = damp(S.fall, s.mode === 'fall' ? 1 : 0, 5, dt); S.chute = damp(S.chute, s.mode === 'chute' ? 1 : 0, 6, dt); S.rel = damp(S.rel, s.reload ? 1 : 0, 10, dt); S.rt = s.reload ? S.rt + dt : 0; S.sl = damp(S.sl, s.crouch && s.ground && sp > 4.1 ? 1 : 0, 12, dt);
    if (s.ground && S.airT > .25) { S.land = 0; S.landK = clamp(S.airT * .9, .25, 1); } S.airT = s.ground ? 0 : (S.airT || 0) + dt; S.land += dt; S.air = damp(S.air, s.ground ? 0 : 1, 9, dt);
    const key = s.mode === 'dead' ? 'd' : s.mode === 'fall' || s.mode === 'chute' ? 'f' : s.ko && pronta('flessioni') ? 'k' : s.emote && pronta(s.emote) ? 'e' + s.emote + (s.volta || 0) : 'g';
    if (key !== S.key) { if (S.key) { S.fade = 1; S.fadeT = key === 'd' ? .16 : .35; S.now.forEach((q, i) => S.old[i].copy(q)); S.oldH.copy(S.P.hips); } if (S.ogg) S.scena(null); if (S.ef) S.ef.gr = -1; S.key = key; S.dead = S.et = 0; S.clip = null; S.sw.R = S.sw.L = null; }
    if (key === 'd') S.die(dt); else if (key === 'f') S.fly(s, dt); else if (key === 'k') S.striscia(s, dt); else if (key !== 'g') S.balla(s, dt); else S.walk(s, dt);
    S.finish(dt); const fx = key[0] === 'e' ? EMOTE[s.emote].fx : null; if (fx && (!S.ef || S.ef.tipo !== fx)) { if (S.ef) S.ef.togli(); S.ef = new Effetto(fx, S.root); } if (S.ef && !S.ef.passo(S.P, S.Q, !!fx, S.et, fx ? giroDi(s.emote) : 1, dt, !fx || !!clipDi(s.emote).l)) { S.ef.togli(); S.ef = null; }
  }
  at(n, p) { return this.P[n].copy(OFF[n]).applyQuaternion(this.Q[p]).add(this.P[p]); }
  // posa della miscela di clip -> rotazioni e posizioni globali
  pose() { const { P, Q, N, pi, mix } = this; for (let i = 0; i < N.length; i++) { const q = Q[N[i]], p = pi[i]; mix.get(i, q); if (p < 0) P[N[i]].set(mix.h[0], mix.h[1], mix.h[2]); else { q.premultiply(Q[N[p]]); this.at(N[i], N[p]); } } }

  walk(s, dt) {
    const S = this, { P, Q, mix } = S, F = M.anim.fps, C = M.anim.clips; if (S.fk !== 1 && S.wk || S.fk < 0) S.fingers(S.wk ? 1 : 0); S.gun.visible = !!S.wk; S.sway = 0;
    // direzione del passo: di lato il bacino si gira, all'indietro le gambe vanno al contrario
    const v = S.sp, raw = Math.hypot(s.v[0], s.v[1]); if (raw > .25) { let a = Math.atan2(-s.v[0], -s.v[1]); const lim = S.back > 0 ? 1.92 : 1.40; S.back = Math.abs(a) > lim ? -1 : 1; if (S.back < 0) a = wrap(a + Math.PI); S.dm = a; }
    { const w = 12, x = S.da - (S.dm || 0), h = Math.min(dt, .1), q = Math.exp(-w * h), b = (S.dv || 0) + w * x; S.da = clamp((S.dm || 0) + (x + b * h) * q, -2, 2); S.dv = (b - w * (x + b * h)) * q; } // molla senza rimbalzo: anche quando la marcia si inverte la direzione dei piedi non cambia velocita' di colpo
    const mv = S.mv = ss(.05, .7, v), cr = S.cr, sl = S.sl * .85, air = S.air * .9 * (1 - S.tk), lk = S.landK * (1 - ss(.05, .5, S.land)) * (1 - .65 * mv) * (1 - air), g = (1 - air) * (1 - lk) * (1 - sl);
    const W = [0, 0, 0, 0], V = ['idle', 'walk', 'run', 'sprint'], sv = [0, C.walk.v, C.run.v, C.sprint.v]; let i = 1; while (i < 3 && v > sv[i]) i++; const u = clamp((v - sv[i - 1]) / (sv[i] - sv[i - 1]), 0, 1); W[i - 1] = 1 - u; W[i] = u;
    let len = 0, wm = 0; for (let j = 1; j < 4; j++) { len += W[j] * sv[j] * C[V[j]].d; wm += W[j]; } len = wm > .001 ? len / wm : C.walk.v * C.walk.d;
    const cw = clamp(v / .8, 0, 1), ks = lerp(1, lerp(1, 1.55, ss(.6, 2.3, v)), cr); len = lerp(len, C.cwalk.v * C.cwalk.d * ks, cr);
    // appoggi e bacino dell'andatura di adesso, mescolati come le clip
    const c = S.c, B4 = S.b4 ||= [0, 0, 0, 0], wt = [0, 0, 0, 0]; for (let j = 0; j < 3; j++) wt[j] = wm > .001 ? W[j + 1] / wm * (1 - cr) : j ? 0 : 1 - cr; wt[3] = cr; c.fill(0); B4.fill(0); ['walk', 'run', 'sprint', 'cwalk'].forEach((n, j) => { for (let q = 0; q < 4; q++) { c[q] += APPOGGI[n][q] * wt[j]; B4[q] += BACINO[j][q] * wt[j]; } });
    if ((S.v0 || 0) < .06 && raw > .25) { S.da = clamp(S.dm, -2, 2); S.dv = 0; S.ph = S.parti(cr); } S.v0 = v; S.fermo = raw < .25 && v < (S.fermo ? .35 : .22);
    S.ph = giro(S.ph + S.back * v * dt / len); const da = S.da * mv;
    mix.clear(); mix.add('idle', S.t * F, W[0] * (1 - cr) * g); for (let j = 1; j < 4; j++) mix.add(V[j], S.ph * C[V[j]].n, W[j] * (1 - cr) * g);
    mix.add('cidle', S.t * F, (1 - cw) * cr * g); mix.add('cwalk', basso(S.ph) * C.cwalk.n, cw * cr * g); mix.add('slide', S.t * F, sl * (1 - air) * (1 - lk)); mix.add('air', S.t * F, air); mix.add('land', (.10 + S.land * 1.5) * F, lk); S.pose();
    const ry = S.root.rotation.y, still = (1 - mv) * (1 - air), tiene = s.ground && air < .3 && sl < .25;
    // piedi: posizione e giro presi dalla clip, poi ruotati verso la direzione di marcia
    const hx = P.hips.x, hz = P.hips.z, ca = Math.cos(da), sa = Math.sin(da);
    for (const [k, sd] of SIDES.entries()) {
      const A = S.fA ||= { R: { a: v3(), k: v3(), f: qt(), t: qt() }, L: { a: v3(), k: v3(), f: qt(), t: qt() } }, f = A[sd], l = da * .80; f.a.copy(P['foot' + sd]); f.k.copy(P['shin' + sd]).sub(P['thigh' + sd]).add(P['shin' + sd]).sub(P['foot' + sd]); f.k.y = 0;
      const lx = f.a.x - hx + (k ? -1 : 1) * mv * (.014 + .022 * Math.abs(Math.sin(da))) * (1 - cr), lz = (f.a.z - hz) * ks; f.a.x = lx * ca + lz * sa; f.a.z = -lx * sa + lz * ca; f.a.y += air * (k ? .10 : .20); f.a.z += air * (k ? .10 : -.12);
      if (s.foot) f.a.y += s.foot[k]; f.k.applyAxisAngle(Y, l); ypr(_q, l, 0); f.f.copy(Q['foot' + sd]).premultiply(_q); f.t.copy(Q['toe' + sd]).premultiply(_q);
      S.aggancia(k, f, l, ry, dt, tiene, sd);
    }
    const lag = (S.piedi[0].ey + S.piedi[1].ey) * .5 * still;
    // bacino: segue il passo, ma fra bacino e spalle non piu' di un radiante
    const pis = !!S.wk && !!WEAPONS[S.wk].pistol, sprint = S.run * mv * (1 - cr) * (1 - sl), blade = lerp(S.wk ? -BLADE[S.wk] : 0, -.12, sprint) + da * .22 + lag * .15, hy = clamp(da * .62 + lag * .55, blade - 1, blade + 1);
    P.hips.x = 0; P.hips.z = 0; P.hips.y -= S.tk * .15; if (s.foot) P.hips.y += Math.min(0, s.foot[0], s.foot[1]) * .8; ypr(_q, hy, 0); Q.hips.premultiply(_q); if (cr > .01) { ypr(_q, hy * .85 - .25, -.12); Q.hips.slerp(_q, cr * .5 * (1 - sl)); }
    // il bacino gira con la gamba che va avanti, cede dal lato del piede in aria e porta il peso sull'altro
    const am = mv * (1 - air) * (1 - sl), av = Math.cos(GI * (S.ph - c[0])) * am, pe = Math.cos(GI * (S.ph - (c[0] + c[1]) * .5)) * am; Q.hips.premultiply(_q.setFromAxisAngle(Y, av * B4[0])).multiply(_q.setFromAxisAngle(Z, pe * B4[1])); P.hips.x += pe * B4[2] * ca; P.hips.z -= pe * B4[2] * sa;
    // tronco: segue la mira; dalla clip restano le oscillazioni
    const G = S.wk && M.grips[S.wk]; _qc.copy(Q.chest); if (S.slow0) S.slow.slerp(_qc, 1 - Math.exp(-2.2 * dt)); else S.slow.copy(_qc); S.slow0 = 1;
    _q.copy(S.slow).invert().premultiply(_qc); _q2.identity().slerp(_q, .75 - .30 * S.ai); limit(_q2, _id, .35); _q2.premultiply(_q.setFromAxisAngle(Y, av * B4[3])).multiply(_q.setFromAxisAngle(Z, -pe * B4[1] * .4));
    const lean = -(v * .020 * (S.back > 0 ? 1 : -.5) * mv + sprint * .10 + cr * .22 + lk * .25 + S.tk * .42) + sl * .25 + air * .03;
    ypr(S.fq, blade, lean + s.pitch * (s.pitch > 0 ? .44 : .48) - S.kick * .045).premultiply(_q2).invert(); ypr(Q.chest, blade + S.cl.y, lean + s.pitch * (s.pitch > 0 ? .44 : .48) - S.kick * .045 + S.cl.p, S.cl.r).premultiply(_q2); if (Math.abs(S.le) > .004) { Q.chest.premultiply(_q.setFromAxisAngle(Z, -S.le * PIEGA)); P.hips.x += S.le * .07; ypr(_q, 0, 0, -S.le * .10); Q.hips.premultiply(_q); } S.fq.premultiply(Q.chest);
    Q.spine.copy(Q.hips).slerp(Q.chest, .5); S.at('spine', 'hips'); S.at('chest', 'spine'); S.at('neck', 'chest');
    ypr(Q.head, S.cl.y * 1.4, s.pitch * .85 - .02 - S.ai * .08 + S.cl.p * .5 + S.cl.h, -S.ai * (pis ? 0 : .16)); if (S.le) Q.head.premultiply(_q.setFromAxisAngle(Z, -S.le * PIEGA * .45)); limit(Q.head, Q.chest, 1.05); Q.neck.copy(Q.chest).slerp(Q.head, .5); S.at('head', 'neck');
    S.hy = da; for (const [k, sd] of SIDES.entries()) { const e = S.piedi[k], f = S.fA[sd]; f.on = e.on; f.te = e.k = e.on ? 1 : e.k * Math.exp(-9 * dt); if (f.te > .02) S.tallone(sd, f); }
    for (let i = 0; i < 6; i++) { for (const sd of SIDES) S.leg(sd, S.fA[sd], hy, cr, s.ground && air < .3 ? (s.foot ? s.foot[sd === 'R' ? 0 : 1] : 0) : undefined); if (i === 5 || !S.apart()) break; }
    const kn = (s.ground && air < .3 ? .088 + (s.foot ? Math.min(s.foot[0], s.foot[1]) : 0) : -9) - Math.min(P.shinR.y, P.shinL.y); if (kn > .003) { for (const n of ['hips', 'spine', 'chest', 'neck', 'head']) P[n].y += kn * 1.15; for (const sd of SIDES) S.leg(sd, S.fA[sd], hy, cr, s.foot ? s.foot[sd === 'R' ? 0 : 1] : 0); } // ginocchio sopra il suolo
    if (G) S.armed(s, dt, G, pis, sprint); else S.empty(sprint);
  }
  // Partenza da fermo: fra le fasi con un piede a terra e l'altro da poco in aria, quella piu' vicina a come sono messi i piedi adesso.
  parti(cr) {
    const S = this, { P, mix } = S, n = cr > .5 ? 'cwalk' : 'walk', c = S.c, C = M.anim.clips[n], ca = Math.cos(S.da), sa = Math.sin(S.da), ks = lerp(1, 1.3, cr), X0 = SIDES.map((d) => [P['foot' + d].x, P['foot' + d].z]); let best = S.ph, bc = 1e9;
    for (let j = 0; j < 20; j++) {
      const ph = j / 20, a = SIDES.map((_, k) => { const q = giro(ph - c[k * 2]), w = c[k * 2 + 1] - c[k * 2]; return q < w ? -1 : S.back > 0 ? (q - w) / (1 - w) : 1 - (q - w) / (1 - w); }), k = a[0] < 0 ? 1 : 0; if (a[1 - k] >= 0 || a[k] < .05 || a[k] > .6) continue;
      mix.clear(); mix.add(n, (cr > .5 ? basso(ph) : ph) * C.n, 1); S.pose(); let co = a[k] * .1; for (let q = 0; q < 2; q++) { const A = P['foot' + SIDES[q]], x = A.x - P.hips.x, z = (A.z - P.hips.z) * ks; co += Math.hypot(x * ca + z * sa - X0[q][0], z * ca - x * sa - X0[q][1]) * (q === k ? .6 : 1.4); }
      if (co < bc) { bc = co; best = ph; }
    }
    return best;
  }
  // Piede a terra: la punta resta sullo stesso punto del mondo finche' dura l'appoggio, anche se il corpo gira o cambia passo.
  // Lo scarto rispetto alla clip (e) si smaltisce mentre il piede e' in aria, cosi' riatterra dove la clip lo vuole.
  aggancia(k, f, l, ry, dt, tiene, sd) {
    const S = this, e = S.piedi[k], u = S.piedi[1 - k], c = S.c, r = S.root.position, co = Math.cos(ry), si = Math.sin(ry), T = _p.copy(OFF['toe' + sd]).applyQuaternion(f.f).add(f.a);
    const pianta = () => { e.ex += e.m.x; e.ez += e.m.z; e.m.x = e.m.z = e.n.x = e.n.z = 0; const x = T.x + e.ex, z = T.z + e.ez; e.x = r.x + x * co + z * si; e.z = r.z - x * si + z * co; e.y = ry + l + e.ey; e.on = true; }, smaltisci = (p) => { const g = (q) => 1 - ss(0, .62, q), m = p > e.p ? g(p) / Math.max(g(e.p), .001) : 1; e.ex *= m; e.ez *= m; e.ey *= m; e.p = p; };
    if (e.on) { const x = e.x - r.x, z = e.z - r.z; e.ex = x * co - z * si - T.x; e.ez = x * si + z * co - T.z; e.ey = wrap(e.y - ry - l); if (Math.hypot(e.ex, e.ez) > 1.2) { e.on = false; e.ex = e.ez = e.ey = 0; } }
    const d = Math.hypot(e.ex, e.ez), a = Math.abs(e.ey); let su = 0;
    if (!tiene) { const m = Math.exp(-12 * dt); e.on = false; e.no = false; e.ex *= m; e.ez *= m; e.ey *= m; e.p = e.t = 0; }
    else if (S.fermo) { // da fermo: un passetto quando il piede e' rimasto indietro, uno per volta
      if (e.on && (d > .34 || a > 1.1 || (d > .09 || a > (k ? .42 : .60)) && u.on)) { e.on = false; e.t = e.p = 0; }
      if (!e.on) { e.t = Math.min(1, e.t + dt / .26); smaltisci(e.t); su = Math.sin(e.t * Math.PI) * .07; if (e.t >= 1) pianta(); }
    } else {
      const on = c[k * 2], n = c[k * 2 + 1] - on, q = giro(S.ph - on), giu = q < n; e.t = 0;
      const la = (e.ex * Math.cos(S.da) - e.ez * Math.sin(S.da)) * (k ? 1 : -1); // quanto il piede e' finito verso l'altra gamba
      if (e.on && (!giu || (d > .34 || a > .8 || la > .11))) { e.on = false; e.no = giu; e.p = 0; }
      if (!giu) { e.no = false; const p = (q - n) / (1 - n); smaltisci(S.back > 0 ? p : 1 - p); su = Math.max(S.cr * .055, Math.min(.05, d * .25)) * Math.sin(p * Math.PI); }
      else if (e.no) { const m = Math.exp(-14 * dt); e.ex *= m; e.ez *= m; e.ey *= m; } else if (!e.on) { pianta(); S.passi++; }
    }
    if (e.ey) { _q.setFromAxisAngle(Y, e.ey); f.a.sub(T).applyQuaternion(_q).add(T); f.f.premultiply(_q); f.t.premultiply(_q); f.k.applyQuaternion(_q); }
    f.a.x += e.ex; f.a.z += e.ez; f.a.y += su; S.inerzia(e, f, dt);
  }
  // Inerzia del piede in aria: quando il bersaglio cambia velocita' di colpo (partenze, inversioni, distacco) l'eccesso finisce in uno
  // scarto (m, con velocita' n) che una molla riassorbe. A terra resta solo la parte verticale. Anche il verso del ginocchio cambia per gradi.
  inerzia(e, f, dt) {
    const h = Math.min(dt, .1), l = f.k.length(); f.k.multiplyScalar(1 / Math.max(l, .1)); if (!e.g) { e.g = f.a.clone(); e.q.copy(f.k); return; } if (h <= 0) return;
    _d.subVectors(f.a, e.g).divideScalar(h); _e.subVectors(_d, e.v); e.v.copy(_d); e.g.copy(f.a); const x = _e.length(), mx = SPINTA * h; if (x > mx) e.n.addScaledVector(_e, mx / x - 1);
    if (e.on) e.m.x = e.m.z = e.n.x = e.n.z = 0; const w = 15, q = Math.exp(-w * h); for (const c of ['x', 'y', 'z']) { const m = e.m[c], b = e.n[c] + w * m; e.m[c] = (m + b * h) * q; e.n[c] = (b - w * (m + b * h)) * q; }
    f.a.add(e.m); e.q.lerp(f.k, 1 - Math.exp(-24 * h)); f.k.copy(e.q);
  }
  // gamba che non arriva al piede rimasto indietro: si alza il tallone e la punta resta dov'e'. Con il piede davanti non serve
  tallone(sd, f) {
    const o = OFF['toe' + sd], m = (LEN.thigh + LEN.shin) * lerp(1.12, .955, f.te), T = this.at('thigh' + sd, 'hips'); if (T.distanceTo(f.a) < m) return; _d.set(0, 0, -1).applyQuaternion(f.f); if ((f.a.x - T.x) * _d.x + (f.a.z - T.z) * _d.z > 0) return; _e.copy(o).applyQuaternion(f.f).add(f.a);
    for (let i = 0; i < 6 && T.distanceTo(f.a) > m; i++) { f.f.multiply(_q.setFromAxisAngle(X, -.11)); f.a.copy(_e).sub(_d.copy(o).applyQuaternion(f.f)); }
  }
  // le gambe non si attraversano: se due punti sono troppo vicini, i piedi si allargano (soprattutto quello sollevato)
  apart() {
    const { P } = this, R = this.fA.R, L = this.fA.L; let mx = .004; for (const [a, b, k] of [['R', 'L', 1], ['L', 'R', -1]]) { const T = P['thigh' + a], K = P['shin' + a], A = P['foot' + a];
      for (const [u, v, t, r] of [[T, K, .55, .083], [T, K, .8, .074], [T, K, 1, .068], [K, A, .4, .066], [K, A, .8, .056], [K, A, 1, .055]]) { _p.lerpVectors(u, v, t); for (const [c, d, r0, r1] of [[P['thigh' + b], P['shin' + b], .094, .068], [P['shin' + b], P['foot' + b], .068, .055]]) {
        _d.subVectors(d, c); const q = clamp(_e.subVectors(_p, c).dot(_d) / _d.lengthSq(), 0, 1); _e.copy(c).addScaledVector(_d, q); _d.subVectors(_p, _e); const g = r + lerp(r0, r1, q) - _d.length(); if (g > mx) { mx = g; _d.y = 0; _f.copy(_d).multiplyScalar(k); } } } }
    if (mx <= .004 || _f.lengthSq() < 1e-8) return false; _f.normalize(); { const x = Math.cos(this.hy), z = -Math.sin(this.hy), l = _f.x * x + _f.z * z, q = clamp(.6 - l, 0, 1.6); _f.x += x * q; _f.z += z * q; _f.normalize(); } // la destra va sempre verso destra: se le gambe si sono gia' scavalcate non si spinge dal lato sbagliato
    const h = R.on !== L.on ? (R.on ? .1 : .9) : clamp((R.a.y - L.a.y) * 4 + .5, .15, .85); R.a.addScaledVector(_f, mx * 1.15 * h); L.a.addScaledVector(_f, -mx * 1.15 * (1 - h)); R.k.addScaledVector(_f, mx * 2); L.k.addScaledVector(_f, -mx * 2); return true;
  }
  leg(sd, f, yaw, cr, fl, n = 0) {
    const { P, Q } = this, k = sd === 'R' ? 1 : -1, T = this.at('thigh' + sd, 'hips'), A = P['foot' + sd].copy(f.a);
    _e.set(-Math.sin(yaw) + k * (.10 + cr * .22) * Math.cos(yaw), 0, -Math.cos(yaw) - k * (.10 + cr * .22) * Math.sin(yaw)); _e.addScaledVector(f.k, .8); _e.y = .05;
    const m = LEN.thigh + LEN.shin, a = m * lerp(.94, .955, f.te || 0), b = m * lerp(.985, .990, f.te || 0) - a, l = T.distanceTo(A); if (l > a && this.mv > 0) A.sub(T).multiplyScalar(lerp(1, (a + b * (1 - Math.exp((a - l) / b))) / l, this.mv)).add(T); // in moto la gamba non arriva mai dritta di colpo: il ginocchio non scatta
    twoBone(T, A, LEN.thigh, LEN.shin, _e, P['shin' + sd], _n); hinge(sd, 'thigh', T, P['shin' + sd], _n, Q['thigh' + sd]); hinge(sd, 'shin', P['shin' + sd], A, _n, Q['shin' + sd]);
    Q['foot' + sd].copy(f.f); limit(Q['foot' + sd], Q['shin' + sd], .95); Q['toe' + sd].copy(f.t); limit(Q['toe' + sd], Q['foot' + sd], .8); this.at('toe' + sd, 'foot' + sd);
    if (fl !== undefined && n < 3) { const lo = fl - this.sole(sd); if (lo > .003) { f.a.y += lo * 1.2; this.leg(sd, f, yaw, cr, fl, n + 1); } }
  }
  // punto piu' basso dello stivale: tacco e punta
  sole(sd) { const { P, Q } = this, F = 'foot' + sd, T = 'toe' + sd, z = P[F].y, t = P[T].y, a = OFF[T].y, h = M.soldier.pos[F].y; return Math.min(z + _p.set(0, -h, .085).applyQuaternion(Q[F]).y, z + _p.set(0, -h, -.02).applyQuaternion(Q[F]).y, t + _p.set(0, -h - a, -.085).applyQuaternion(Q[T]).y); }
  // la clavicola ruota verso il braccio (poco), non si allunga
  clav(sd, H) {
    const { P, Q } = this, q = Q['clav' + sd]; q.copy(Q.chest); this.at('clav' + sd, 'chest'); _d.copy(OFF['arm' + sd]).applyQuaternion(q).add(P['clav' + sd]); _d.subVectors(H, _d).normalize(); _e.copy(D0[sd].arm).applyQuaternion(q);
    const a = Math.acos(clamp(_d.dot(_e), -1, 1)), k = clamp((a - .55) * .26, 0, .42); if (k > 0) { _e.cross(_d); if (_e.lengthSq() > 1e-8) q.premultiply(_q.setFromAxisAngle(_e.normalize(), k)); }
    return this.at('arm' + sd, 'clav' + sd);
  }
  // braccio dalla spalla alla mano H; pole null = gomito comodo; free = polso dritto
  arm(sd, dt, pole, free) {
    const { P, Q } = this, A = P['arm' + sd], h = P['hand' + sd].copy(H[sd]); if (!pole) pole = elbow(sd, A, h, HQ[sd], Q.chest, this.sw[sd], dt, this.sw);
    twoBone(A, h, LEN.arm, LEN.fore, pole, P['fore' + sd], _n); hinge(sd, 'arm', A, P['fore' + sd], _n, Q['arm' + sd]); hinge(sd, 'fore', P['fore' + sd], h, _n, Q['fore' + sd]);
    if (free) Q['hand' + sd].copy(Q['fore' + sd]); else Q['hand' + sd].copy(HQ[sd]); if (free !== undefined && free > 0 && free < 1) Q['hand' + sd].copy(HQ[sd]).slerp(Q['fore' + sd], free);
  }
  armed(s, dt, G, pis, sprint) {
    const S = this, { P, Q } = S, g = S.gun, low = (1 - S.ai) * (1 - sprint); _c.set(0, OFF.armR.y + OFF.clavR.y, 0).applyQuaternion(Q.chest).add(P.chest);
    const gp = s.pitch - Math.sign(s.pitch) * Math.max(0, Math.abs(s.pitch) - .8) * .4; ypr(_qa, 0, gp); g.position.set(pis ? .040 : BX, ((pis ? .05 : .020) + S.ai * .055) * (1 - .8 * Math.max(0, Math.sin(gp))), pis ? -.43 : BZ - BUTT[S.wk] * LONG[S.wk]); g.position.y -= low * .055; g.position.z += S.kick * .035; g.position.applyQuaternion(_qa).applyQuaternion(S.fq).add(_c); // il contraccolpo (fq) porta con se' anche l'arma
    ypr(g.quaternion, low * .10 + S.rel * .15, gp - low * .20 + S.kick * .05 + S.rel * .30, S.rel * -.40).premultiply(S.fq);
    if (sprint > .01) { const ph = S.ph * 6.2832; const c = POSE[pis ? 'corsaP' : 'corsa']; ypr(_q2, c[0] - Math.sin(ph) * .07, c[1] + Math.sin(ph * 2) * .04, c[2]); _q2.premultiply(_q.identity().slerp(Q.chest, .6)); _d.set(c[3], c[4], c[5]).applyQuaternion(Q.chest).add(_c); g.position.lerp(_d, sprint); g.quaternion.slerp(_q2, sprint); }
    // muro davanti: l'arma si alza invece di attraversarlo
    const far = -this.w.userData.sock.muzzle.z * g.scale.z + (pis ? .43 : BUTT[S.wk] * LONG[S.wk] - .02) + .10; S.blk = damp(S.blk || 0, s.wall === undefined ? 0 : ss(0, 1, (far - s.wall) / .30), 12, dt);
    if (S.blk > .01) { const c = POSE[pis ? 'muroP' : 'muro']; ypr(_q2, c[0], c[1], c[2]); _d.set(c[3], c[4], c[5]).applyQuaternion(_q.identity().slerp(Q.chest, .5)).add(_c); g.position.lerp(_d, S.blk); g.quaternion.slerp(_q2, S.blk); }
    // il calcio si appoggia: parte da dietro e scorre in avanti finche' l'arma non e' tutta fuori da giubbotto e spalla
    setBody(Q.chest, P.chest); _e.set(0, 0, -1).applyQuaternion(g.quaternion).lerp(_d.set(0, 0, -1).applyQuaternion(Q.chest), pis ? 1 : Math.max(sprint, S.blk)).normalize(); let push = 0;
    for (let i = 0; i < 6; i++) { let m = 0; for (const q of S.hull) m = Math.max(m, inside(_d.copy(q).multiply(g.scale).applyQuaternion(g.quaternion).add(g.position).addScaledVector(_e, push), .003)); if (m < .002) break; push += m * 1.1; }
    S.push = S.push === undefined ? push : damp(S.push, push, push > S.push ? 40 : 10, dt); g.position.addScaledVector(_e, S.push);
    // se una mano non ci arriva, e' l'arma ad avvicinarsi
    const mx = (LEN.arm + LEN.fore) * .985;
    for (let i = 0; i < 3; i++) for (const sd of SIDES) { S.hold(sd, G); if (sd === 'L' && S.rel > .3) continue; const A = S.clav(sd, H[sd]); _d.subVectors(H[sd], A); const L = _d.length(); if (L > mx) g.position.addScaledVector(_d, -(L - mx) / L); }
    S.hold('R', G); S.hold('L', G); let away = 0; if (S.rel > .02) away = S.reload(G);
    for (const sd of SIDES) { S.clav(sd, H[sd]); if (sd === 'L' && away > 0) { S.arm(sd, dt, null, away); } else S.arm(sd, dt, null); }
  }
  hold(sd, G) { const h = G[sd], g = this.gun; H[sd].fromArray(h.pos).multiply(g.scale).applyQuaternion(g.quaternion).add(g.position); HQ[sd].fromArray(h.hand).premultiply(g.quaternion); }
  // G.mag: dove va la mano per il caricatore, il tamburo o le canne aperte
  // la mano sinistra lascia la presa, porta via il caricatore, ne prende uno dal giubbotto, torna
  reload(G) {
    const S = this, g = S.gun, w = WEAPONS[S.wk], q = w.shell ? (S.rt % w.reload) / w.reload : clamp(S.rt / w.reload, 0, 1); _f.set(-.085, OFF.armR.y + OFF.clavR.y - .200, 0); _f.z = front(_f.x, _f.y + M.soldier.pos.chest.y) - M.soldier.pos.chest.z - .055; _f.applyQuaternion(S.Q.chest).add(S.P.chest); // tasca sul petto
    _d.fromArray(G.mag || MAG0).multiply(g.scale).applyQuaternion(g.quaternion).add(g.position);
    let a, b; if (w.shell) { a = ss(.10, .45, q) * (1 - ss(.60, .95, q)); H.L.copy(_d).lerp(_f, a); b = .7; H.L.lerp(_d.fromArray(G.L.pos).multiply(g.scale).applyQuaternion(g.quaternion).add(g.position), 1 - S.rel); }
    else { const on = ss(.02, .16, q) * (1 - ss(.80, .94, q)); a = ss(.24, .40, q) * (1 - ss(.50, .66, q)); _e.copy(_d).lerp(_f, a); H.L.lerp(_e, on * S.rel); b = on * .8; }
    return clamp(b * S.rel, 0, .95);
  }
  empty(sprint) { // mani libere: braccia lungo i fianchi, oscillano al contrario delle gambe
    const S = this, { Q } = S, ph = S.ph * 6.2832, mv = ss(.2, 2, S.sp); for (const sd of SIDES) { const k = sd === 'R' ? 1 : -1; _d.set(k * .22, -.47 + sprint * .16, -.10 - k * Math.cos(ph) * -.26 * mv).applyQuaternion(Q.chest); _c.set(0, OFF.armR.y + OFF.clavR.y, 0).applyQuaternion(Q.chest).add(S.P.chest); H[sd].copy(_c).add(_d); S.clav(sd, H[sd]); S.arm(sd, 0, _e.set(k * .5, -.2, 1).applyQuaternion(Q.chest), 1); }
  }
  fly(s, dt) { // in caduta: pancia sotto, braccia e gambe aperte; con il paracadute: mani alle cinghie
    const S = this, { P, Q } = S, c = S.chute, f = S.fall, t = S.t; if (S.fk) S.fingers(0); S.gun.visible = false;
    const pt = lerp(0, -1.25 - clamp(s.dive || 0, 0, 1) * .2, f), ro = clamp(s.v[0] * .02, -.35, .35), w1 = Math.sin(t * 7.3) * .5 + Math.sin(t * 11.1) * .5;
    P.hips.set(0, .95, 0); ypr(Q.hips, 0, pt + w1 * .02 * f, -ro); ypr(Q.chest, 0, pt + f * .28, -ro); Q.spine.copy(Q.hips).slerp(Q.chest, .5); ypr(Q.head, 0, pt * .45, 0); limit(Q.head, Q.chest, .9); Q.neck.copy(Q.chest).slerp(Q.head, .5);
    S.at('spine', 'hips'); S.at('chest', 'spine'); S.at('neck', 'chest'); S.at('head', 'neck');
    for (const sd of SIDES) {
      const k = sd === 'R' ? 1 : -1, w = Math.sin(t * 8.5 + k * 1.3) * .03 * f, sw = Math.sin(t * 1.3 + k * .6) * .06 * c;
      _d.set(k * lerp(.13, .33, f), lerp(.50, .24 + w, f), lerp(-.10, .02, f)).applyQuaternion(Q.chest); H[sd].copy(OFF['arm' + sd]).add(OFF['clav' + sd]).applyQuaternion(Q.chest).add(P.chest).add(_d); S.clav(sd, H[sd]);
      S.arm(sd, dt, _p.set(k, lerp(-.2, -.55, f), lerp(-.7, .15, f)).applyQuaternion(Q.chest), 1);
      const T = S.at('thigh' + sd, 'hips'), A = P['foot' + sd]; A.set(k * lerp(.03, .16, f), -lerp(.79, .60, f), lerp(.06 + sw + k * .03, .38 + w, f)).applyQuaternion(Q.hips).add(T); _e.set(k * .25, 0, -1).applyQuaternion(Q.hips);
      twoBone(T, A, LEN.thigh, LEN.shin, _e, P['shin' + sd], _n); hinge(sd, 'thigh', T, P['shin' + sd], _n, Q['thigh' + sd]); hinge(sd, 'shin', P['shin' + sd], A, _n, Q['shin' + sd]); Q['foot' + sd].copy(Q['shin' + sd]).multiply(_q.setFromAxisAngle(X, -.5)); Q['toe' + sd].copy(Q['foot' + sd]); S.at('toe' + sd, 'foot' + sd);
    }
  }
  // emote: tutto il corpo viene dalla clip, dita comprese. s.piano: di quanto sale il suolo per metro verso destra e all'indietro
  balla(s, dt) {
    const S = this, { P } = S, c = clipDi(s.emote), A = M.emote; S.gun.visible = false; S.et += dt; const f = S.et * (c.f || A.fps); S.mix.clear(); S.mix.add(s.emote, f, 1, A); S.pose(); S.fk = -1; S.mano(A, c, f); if (s.piano) S.pendio(s.piano); const su = EMOTE[s.emote].su; if (su) { const y = (su + Math.sin(S.et * 1.6) * .035) * ss(0, .9, S.et); for (const n of S.N) P[n].y += y; }
    if (c.s) { if (!S.ogg) S.scena(c.s); if (S.ogg.m && c.s.t) segui(S.ogg.m, c, f); }
  }
  // ferito a terra: basso sulle braccia, si trascina quando si muove
  striscia(s, dt) { const S = this, c = clipDi('flessioni'), n = c.n; S.gun.visible = false; S.et += dt * (.5 + Math.min(1.2, S.sp) * 2.2); const f = n * (GIU[0] + GIU[1] * Math.sin(S.et * 2)); S.mix.clear(); S.mix.add('flessioni', f, 1, M.emote); S.pose(); S.fk = -1; S.mano(M.emote, c, f); if (s.piano) S.pendio(s.piano); }
  // su un pendio ogni piede si sposta con il suolo sotto di lui: il corpo scende quanto il piede piu' basso, l'altra gamba si piega
  pendio([gx, gz]) {
    const { P, Q, N } = this, h = SIDES.map((sd) => clamp(P['foot' + sd].x * gx + P['foot' + sd].z * gz, -.24, .24)), m = Math.min(h[0], h[1]); if (Math.max(Math.abs(h[0]), Math.abs(h[1])) < .004) return; for (const n of N) P[n].y += m;
    for (const [k, sd] of SIDES.entries()) { if (h[k] - m < .002) continue; const T = P['thigh' + sd], K = P['shin' + sd], A = P['foot' + sd]; _p.copy(K).sub(T).addScaledVector(_d.subVectors(A, T), -.5).addScaledVector(_e.set(0, 0, -1).applyQuaternion(Q.hips), .02); A.y += h[k] - m; twoBone(T, A, LEN.thigh, LEN.shin, _p, K, _n); hinge(sd, 'thigh', T, K, _n, Q['thigh' + sd]); hinge(sd, 'shin', K, A, _n, Q['shin' + sd]); this.at('toe' + sd, 'foot' + sd); }
  }
  // oggetto di scena dell'emote: chitarra, tamburello, microfono, impasto
  scena(s) {
    if (this.ogg && this.ogg.m) this.ogg.m.removeFromParent(); this.ogg = null; if (!s) return; const o = this.ogg = { m: null };
    accessoriPronti().then(() => { if (this.ogg !== o || this.via) return; this.matA ||= litMaterial({ vertexColors: true, finitura: true }); const m = o.m = new THREE.Mesh(forma(s.id).l[0], this.matA); m.frustumCulled = false; m.layers.enable(1); if (s.p) { m.position.fromArray(s.p); m.quaternion.fromArray(s.q); } (s.osso ? this.B[s.osso] : this.root).add(m); this.lit = false; }).catch(() => {});
  }
  // dita dalla clip: nocca e seconda falange, la terza segue; pollice: opposizione e piega; undicesimo valore: dita raccolte a punta
  mano(A, c, f) {
    f = c.l ? f % c.n : Math.min(f, c.n - 1); const i = f | 0, j = c.l ? (i + 1) % c.n : Math.min(i + 1, c.n - 1), u = f - i, D = A.byte ||= new Int8Array(A.data.buffer, A.data.byteOffset), a = ((c.o + i + 1) * A.st - A.x) * 2, b = ((c.o + j + 1) * A.st - A.x) * 2;
    for (let h = 0; h < 2; h++) for (let k = 0; k < 5; k++) { const o = h * 11, v = (n) => lerp(D[a + o + n], D[b + o + n], u) / 80, s = h ? 'L' : 'R', g = h ? 1 : -1, p = v(k * 2), q = v(k * 2 + 1), n = DITA[k], B1 = this.B[n + 1 + s].quaternion; if (k) B1.setFromAxisAngle(DORSO[h], -g * RACC[k] * v(10)).multiply(_q.setFromAxisAngle(Z, g * p)); else B1.setFromAxisAngle(ASSE[h], g * p); this.B[n + 2 + s].quaternion.setFromAxisAngle(Z, g * q); this.B[n + 3 + s].quaternion.setFromAxisAngle(Z, g * q * .7); }
  }
  die(dt) { // caduta presa da una clip, scelta secondo da dove arriva il colpo (this.from: angolo rispetto al corpo)
    const S = this; if (S.fk) S.fingers(0); S.gun.visible = false; if (!S.clip) { const a = S.from ?? (Math.random() < .5 ? 0 : 3), l = Math.random() < .25 ? DIE.any : Math.abs(a) < 1.7 ? DIE.back : DIE.front; S.clip = l[(Math.random() * l.length) | 0]; S.from = undefined; S.dt0 = 0; }
    const c = M.anim.clips[S.clip]; S.dt0 += dt; S.dead = Math.min(1, S.dt0 * 1.15 / c.d + .0001); if (S.skip) { S.dead = 1; S.fade = S.fluid = 0; S.skip = false; } S.mix.clear(); S.mix.add(S.clip, S.dead * (c.n - 1), 1); S.pose(); for (const sd of SIDES) { limit(S.Q['foot' + sd], S.Q['shin' + sd], .95); limit(S.Q['toe' + sd], S.Q['foot' + sd], .8); S.at('toe' + sd, 'foot' + sd); H[sd].copy(S.P['hand' + sd]); HQ[sd].copy(S.Q['hand' + sd]); _p.copy(S.P['fore' + sd]).sub(S.P['arm' + sd]).addScaledVector(_d.subVectors(H[sd], S.P['arm' + sd]), -.5); S.arm(sd, 0, _p); }
  }
  // globali -> rotazioni locali, eventuale sfumatura dalla posa precedente, di nuovo globali, ossa di aiuto
  finish(dt) {
    const S = this, { P, Q, N, pi, B, now } = S; for (let i = N.length - 1; i >= 0; i--) now[i].copy(Q[N[i]]); for (let i = N.length - 1; i > 0; i--) now[i].premultiply(_q.copy(Q[N[pi[i]]]).invert());
    if (S.fade > 0) { S.fade = Math.max(0, S.fade - dt / S.fadeT); const k = S.fade * S.fade * (3 - 2 * S.fade); for (let i = 0; i < N.length; i++) now[i].slerp(S.old[i], k); P.hips.lerp(S.oldH, k); S.fkin(); }
    if (S.key === 'd') { S.last ||= N.map(qt); if (S.fluid) for (let i = 1; i < N.length; i++) now[i].copy(_q.copy(S.last[i]).slerp(now[i], 1 - Math.exp(-16 * dt))); now.forEach((q, i) => S.last[i].copy(q)); S.fluid = 1; S.fkin(); S.ground(); S.fkin(); } else S.fluid = 0;
    for (const sd of SIDES) { armHelp(Q, sd, P['arm' + sd], P['fore' + sd], P['hand' + sd]); Q['gro' + sd].copy(Q.hips).slerp(Q['thigh' + sd], .5); Q['kne' + sd].copy(Q['thigh' + sd]).slerp(Q['shin' + sd], .5); }
    B.hips.position.copy(P.hips); for (let i = 0; i < N.length; i++) B[N[i]].quaternion.copy(now[i]); const par = M.soldier.par; for (const n of S.help) B[n].quaternion.copy(Q[par[n]]).invert().multiply(Q[n]);
  }
  fkin() { const { P, Q, N, pi, now } = this; Q.hips.copy(now[0]); for (let i = 1; i < N.length; i++) { Q[N[i]].copy(Q[N[pi[i]]]).multiply(now[i]); this.at(N[i], N[pi[i]]); } }
  ground() { // a terra niente attraversa il suolo: il corpo si appoggia (anche sullo zaino), poi gambe, braccia e dita tornano giu' o si alzano
    const S = this, { P, Q, N, now, pi } = S; let up = 0; for (const n in BODY) for (const o of BODY[n]) up = Math.max(up, .01 - P[n].y - _p.copy(o).applyQuaternion(Q[n]).y);
    if (up > 0) for (const n of N) P[n].y += up;
    for (const sd of SIDES) {
      const T = P['thigh' + sd], K = P['shin' + sd], A = P['foot' + sd], lo = S.sole(sd), k = Math.min(K.y - .075, lo - .01); _d.copy(A); if (lo < .005) _d.y += (.01 - lo) * 1.2; else if (up > .02) _d.y -= Math.min(up, Math.max(0, k)) * ss(.45, .15, lo - up); if (Math.abs(_d.y - A.y) > .002) { A.copy(_d); _p.copy(K).sub(T).addScaledVector(_d.subVectors(A, T), -.5); if (K.y < .08) _p.y += .1; twoBone(T, A, LEN.thigh, LEN.shin, _p, K, _n); hinge(sd, 'thigh', T, K, _n, Q['thigh' + sd]); hinge(sd, 'shin', K, A, _n, Q['shin' + sd]); S.at('toe' + sd, 'foot' + sd); }
      const h = P['hand' + sd], e = P['fore' + sd]; H[sd].copy(h); H[sd].y = Math.max(h.y, .05); _p.copy(e).sub(P['arm' + sd]).addScaledVector(_d.subVectors(h, P['arm' + sd]), -.5); _p.y += .25 * ss(.12, .04, e.y); HQ[sd].copy(Q['hand' + sd]); S.arm(sd, 0, _p);
      const q = Q['hand' + sd]; limit(q, Q['fore' + sd], 1); _d.copy(D0[sd].fore).applyQuaternion(q); const m = clamp((.03 - h.y) / .17, -1, 1); if (_d.y < m) { _e.crossVectors(_d, Y); if (_e.lengthSq() > 1e-6) q.premultiply(_q.setFromAxisAngle(_e.normalize(), Math.asin(m) - Math.asin(clamp(_d.y, -1, 1)))); }
    }
    for (let i = N.length - 1; i > 0; i--) now[i].copy(Q[N[i]]).premultiply(_q.copy(Q[N[pi[i]]]).invert());
  }
  light(world, p, dt) {
    const u = this.mat.uniforms; world.probe(_d.set(p.x, p.y + 1.1, p.z), _e, _f);
    const k = this.lit ? 1 - Math.exp(-8 * dt) : 1; u.uUp.value.lerp(_e, k); u.uDn.value.lerp(_f, k);
    if (!this.lit || (this.tick = (this.tick || 0) + dt) > .12) { this.tick = 0; this.sv = world.sunVis(_d); }
    u.uSun.value = this.lit ? damp(u.uSun.value, this.sv, 12, dt) : this.sv; this.lit = true; this.spandi();
  }
  // luce data da fuori, senza chiederla alla mappa
  posa(up, dn, sun) { const u = this.mat.uniforms; u.uUp.value.copy(up); u.uDn.value.copy(dn); u.uSun.value = sun; this.lit = false; this.spandi(); }
  spandi() {
    const u = this.mat.uniforms; for (const m of [this.matA, this.matP, this.w && this.w.children[0].material]) if (m) { const w = m.uniforms; w.uUp.value.copy(u.uUp.value); w.uDn.value.copy(u.uDn.value); w.uSun.value = u.uSun.value; }
  }
  muzzle(o) { if (!this.w) return o.setFromMatrixPosition(this.root.matrixWorld).setY(this.root.position.y + 1.4); return o.copy(this.w.userData.sock.muzzle).applyMatrix4(this.gun.matrixWorld); }
  dispose() { this.via = true; if (this.ef) { this.ef.togli(); this.ef = null; } if (this.per) { this.per.n--; this.per = null; this.matP.dispose(); } this.nAcc = -1; if (this.corpo) { this.corpo.n--; this.corpo = null; } this.skel.dispose(); this.mat.dispose(); if (this.matA) this.matA.dispose(); }
}
// punti estremi dell'arma, fetta per fetta dal calcio in avanti: servono a tenerla fuori dal giubbotto
const HULL = {};
function hull(w) {
  const m = w.children[0], g = m.geometry; if (HULL[g.uuid]) return HULL[g.uuid]; m.updateMatrix(); const p = g.attributes.position, b = {}, v = v3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrix); if (v.z < -.12) continue; const k = Math.floor(v.z / .05), a = b[k] ||= [null, null, null, null]; for (let j = 0; j < 4; j++) { const f = (j & 1 ? v.x : -v.x) + (j & 2 ? v.y : -v.y) * 1.01; if (!a[j] || f > a[j][1]) a[j] = [v.clone(), f]; } }
  return HULL[g.uuid] = Object.values(b).flat().map((x) => x[0]);
}
// ingombro del corpo a terra, rispetto all'osso: bacino, petto con zaino, testa
const V = (x, y, z) => new THREE.Vector3(x, y, z), BODY = { hips: [V(0, 0, .14), V(0, 0, -.13), V(.18, 0, 0), V(-.18, 0, 0)], chest: [V(.12, .02, .27), V(-.12, .02, .27), V(.10, .25, .25), V(-.10, .25, .25), V(.10, .05, -.20), V(-.10, .05, -.20), V(.19, .12, 0), V(-.19, .12, 0)], shinR: [V(0, -.03, -.08)], shinL: [V(0, -.03, -.08)], head: [V(0, .10, .12), V(0, .08, -.13), V(.10, .08, 0), V(-.10, .08, 0), V(0, .22, 0)] };
const _c = v3(), _d = v3(), _e = v3(), _f = v3(), _n = v3(), _p = v3(), _q = qt(), _q2 = qt(), _qa = qt(), _qc = qt(), _id = qt(), H = { R: v3(), L: v3() }, HQ = { R: qt(), L: qt() };
