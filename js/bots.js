// Avversari guidati dal computer: percorso sul grafo, bottino, zona, vista, udito, scontro. Girano solo su chi ospita.
import * as THREE from 'three';
import { WEAPONS, AMMO, damageAt, magSize, reloadT, PLATES, PLATE, HP } from './weapons.js';
import { clamp, damp, lerp } from './soldier.js';

const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3();
// ricerca del percorso con costo = tempo; coda a priorita' su array
class Path {
  constructor(w) { this.w = w; const n = w.nc; this.g = new Float32Array(n); this.f = new Int32Array(n); this.s = new Uint32Array(n); this.k = 0; }
  find(from, to, lim = 5200) {
    const w = this.w, N = w.nn, k = ++this.k, g = this.g, F = this.f, S = this.s, H = [], P = []; if (from < 0 || to < 0) return null;
    const h = (i) => Math.hypot(N[i * 4] - N[to * 4], N[i * 4 + 1] - N[to * 4 + 1], N[i * 4 + 2] - N[to * 4 + 2]) * 1.15;
    const push = (i, p) => { let c = H.length; H.push(i); P.push(p); while (c) { const q = (c - 1) >> 1; if (P[q] <= p) break; H[c] = H[q]; P[c] = P[q]; c = q; } H[c] = i; P[c] = p; };
    const pop = () => { const r = H[0], x = H.pop(), p = P.pop(); if (H.length) { let c = 0; for (;;) { let q = c * 2 + 1; if (q >= H.length) break; if (q + 1 < H.length && P[q + 1] < P[q]) q++; if (P[q] >= p) break; H[c] = H[q]; P[c] = P[q]; c = q; } H[c] = x; P[c] = p; } return r; };
    g[from] = 0; S[from] = k; F[from] = -1; push(from, h(from)); let n = 0, best = from, bh = h(from);
    while (H.length && n++ < lim) { const c = pop(); if (c === to) { best = to; break; } const hc = h(c); if (hc < bh) { bh = hc; best = c; }
      for (let e = w.ns[c]; e < w.ns[c + 1]; e++) { const t = w.nt[e], dy = Math.abs(N[t * 4 + 1] - N[c * 4 + 1]), q = g[c] + Math.hypot(N[t * 4] - N[c * 4], N[t * 4 + 2] - N[c * 4 + 2]) + dy * 1.6; if (S[t] === k && g[t] <= q) continue; S[t] = k; g[t] = q; F[t] = c; push(t, q + h(t)); } }
    const o = []; for (let c = best; c >= 0 && o.length < 900; c = F[c]) o.push(c); return o.reverse();
  }
}

export class Bots {
  constructor(game) { this.G = game; this.w = game.w; this.P = new Path(this.w); this.l = []; this.noise = []; this.budget = 0; }
  add(p, land) { const s = .35 + Math.random() * .55; p.b = { s, path: null, i: 0, think: Math.random(), see: Math.random() * .3, tgt: null, seen: -9, react: 0, burst: 0, cool: 0, str: 0, strT: 0, err: 1, goal: null, heal: 0, land, off: 0, stuck: 0, lx: 0, lz: 0, loud: 0, yaw: p.yaw, pit: 0, hurt: -9 }; this.l.push(p); }
  hear(x, z, r, from) { if (this.noise.length < 24) this.noise.push([x, z, r, from]); }
  hurt(p, from) { const B = p.b; if (!B) return; B.hurt = this.G.t; if (from && from !== p && from.alive && (!B.tgt || Math.random() < .5)) { B.tgt = from; B.seen = this.G.t; B.react = Math.min(B.react, .22 + (1 - B.s) * .3); B.know = [from.x, from.y, from.z]; } }
  go(p, x, y, z) { const w = this.w, n = w.nearNode(x, y, z); if (n < 0) return false; this.budget -= 1; const s = w.nearNode(p.x, p.y, p.z); const q = this.P.find(s, n); if (!q || !q.length) return false; p.b.path = q; p.b.i = q.length > 1 ? 1 : 0; p.b.off = (Math.random() - .5) * .5; return true; }
  update(dt) {
    this.budget = 3; const G = this.G;
    for (const p of this.l) if (p.alive) { if (p.mode === 'plane') this.jump(p); else if (p.mode === 'fall' || p.mode === 'chute') this.drop(p, dt); else this.one(p, dt); }
    this.noise.length = 0;
  }
  jump(p) { const G = this.G, B = p.b, q = G.plane(G.t); const [x, , z] = B.land, e = Math.hypot(q.x - x, q.z - z); if (B.pd === undefined) B.pd = 1e9; if ((e > B.pd && G.t > .5) || e < 45 || q.end) { p.mode = 'fall'; p.x = q.x; p.z = q.z; p.y = q.y - 3; B.t0 = G.t; B.f = [p.x, p.y, p.z]; B.T = Math.max(8.5, e / 13); B.py = p.y; } B.pd = e; }
  drop(p, dt) {
    const B = p.b, G = this.G, k = clamp((G.t - B.t0) / B.T, 0, 1), [x, y, z] = B.land, u = k * k * (3 - 2 * k), px = p.x, pz = p.z; p.x = lerp(B.f[0], x, u); p.z = lerp(B.f[2], z, u);
    const h = B.f[1] - y, f = k < .5 ? k * k * 3.1 : lerp(.775, 1, (k - .5) / .5); p.y = y + h * (1 - Math.min(1, f)); if (k >= .5 && p.mode === 'fall') p.mode = 'chute'; p.vx = (p.x - px) / dt; p.vz = (p.z - pz) / dt; if (Math.hypot(p.vx, p.vz) > .5) p.yaw = Math.atan2(-p.vx, -p.vz);
    if (k >= 1) { p.mode = 'ground'; p.y = y; p.vx = p.vz = 0; }
  }
  one(p, dt) {
    const G = this.G, w = this.w, B = p.b, t = G.t, W = p.w[p.cur]; B.cool -= dt;
    // --- vista e udito
    if ((B.see -= dt) < 0) {
      B.see = .22 + Math.random() * .12; let bs = null, bd = 1e9; const fx = -Math.sin(p.yaw), fz = -Math.cos(p.yaw); a.set(p.x, p.y + (p.cr ? 1.05 : 1.6), p.z);
      for (const q of G.pl) { if (q === p || !q.alive || q.mode === 'plane' || q.mode === 'fall') continue; const dx = q.x - p.x, dz = q.z - p.z, D = Math.hypot(dx, dz); const hu = q.me || q.pid; const sp0 = q.fire > 0 && !q.muto, mx = (sp0 ? 130 : q.cr ? 55 : 90) * (hu ? 1 : .55); if (D > mx) continue; const f = (dx * fx + dz * fz) / (D || 1); if (f < .25 && D > 5 && q !== B.tgt) continue;
        b.set(q.x, q.y + (q.cr ? .9 : 1.35), q.z); const k = D * (q === B.tgt ? .6 : 1) * (sp0 ? .7 : 1); if (k < bd && w.clear(a, b)) { bd = k; bs = q; } }
      if (bs) { if (B.tgt !== bs || t - B.seen > 2) { B.react = lerp(.75, .28, B.s) + bd * .004 + Math.random() * .2; B.err = lerp(3.4, 1.9, B.s); } B.tgt = bs; B.seen = t; B.know = [bs.x, bs.y, bs.z]; B.vis = true; } else B.vis = false;
      if (B.tgt && (!B.tgt.alive || t - B.seen > 9)) { B.tgt = null; B.goal = null; }
    }
    for (const [x, z, r, f] of this.noise) if (f !== p && !B.tgt && Math.hypot(x - p.x, z - p.z) < r * (.5 + B.s * .5)) { B.loud = t; B.lx0 = x; B.lz0 = z; }
    let mx = 0, mz = 0, sp = 4.5, sprint = false; p.ads = false; const T = B.tgt; let face = null;
    if (p.rel > 0 && (p.rel -= dt) <= 0) { const am = WEAPONS[W.k].ammo, n = Math.min(magSize(W) - W.n, p.ammo[am]); W.n += n; p.ammo[am] -= n; }
    if (B.heal > 0) { sp = 2.6; if ((B.heal -= dt) <= 0) { G.plate(p); } }
    // --- pensiero
    if ((B.think -= dt) < 0 && this.budget > 0) { B.think = .5 + Math.random() * .4; this.think(p, t); }
    if (T && t - B.seen < 9 && W) {
      const dx = B.know[0] - p.x, dz = B.know[2] - p.z, D = Math.hypot(dx, dz), wp = WEAPONS[W.k]; face = Math.atan2(-dx, -dz); const pt = Math.atan2(B.know[1] + (T.cr ? .8 : 1.25) - p.y - (p.cr ? 1.05 : 1.55), D); B.pit = damp(B.pit, pt, 9, dt);
      if (B.vis) {
        B.know = [T.x, T.y, T.z]; B.react -= dt; p.ads = D > 9; B.err = damp(B.err, lerp(1.25, .62, B.s) + Math.hypot(T.vx, T.vz) * .10 + (T.air ? .4 : 0), 1.1 + B.s, dt);
        const aim = Math.abs(((face - p.yaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI);
        if (B.react < 0 && aim < .16 && B.cool <= 0 && !(p.rel > 0) && B.heal <= 0) { if (wp.nade && D < 9) this.altra(p); else if (W.n > 0) this.shoot(p, T, D, W, wp, B); else this.reload(p, W, wp); }
        // movimento in combattimento: passi di lato, cerca la sua distanza
        if ((B.strT -= dt) < 0) { B.strT = .5 + Math.random() * 1.1; B.str = Math.random() < .28 ? 0 : Math.random() < .5 ? -1 : 1; p.cr = D > 14 && Math.random() < .3 * B.s; }
        const want = wp.bot[0], ap = D > want * 1.5 ? 1 : D < want * .45 ? -1 : 0; mx = (-dz * B.str + dx * ap) / (D || 1); mz = (dx * B.str + dz * ap) / (D || 1); sp = p.cr ? 1.9 : 3.3; this.free(p, mx, mz, sp, dt); B.path = null;
      } else { p.cr = false; if (W.n < magSize(W) * .4 && !(p.rel > 0)) this.reload(p, W, wp); if (!B.path && this.budget > 0 && t - B.seen > .8) this.go(p, B.know[0], B.know[1], B.know[2]); this.walk(p, 4.4, dt); face = B.path ? null : face; }
    } else {
      p.cr = false; if (W && W.n < magSize(W) * .6 && !(p.rel > 0)) this.reload(p, W, WEAPONS[W.k]);
      sprint = !!B.path && B.path.length - B.i > 6 && B.heal <= 0; this.walk(p, B.heal > 0 ? 2.4 : sprint ? 6.2 : 4.5, dt); if (!B.path && t - B.loud < 2.5) face = Math.atan2(-(B.lx0 - p.x), -(B.lz0 - p.z)); B.pit = damp(B.pit, 0, 4, dt);
    }
    p.sprint = sprint && Math.hypot(p.vx, p.vz) > 5; if (face === null && Math.hypot(p.vx, p.vz) > .6) face = Math.atan2(-p.vx, -p.vz);
    if (face !== null) { let e = ((face - p.yaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI; p.yaw += clamp(e, -dt * lerp(5, 9, B.s), dt * lerp(5, 9, B.s)) * (Math.abs(e) < .3 ? .55 : 1); } p.pitch = B.pit;
    G.auto(p);
  }
  walk(p, sp, dt) {
    const B = p.b, N = this.w.nn; if (!B.path) { p.vx = damp(p.vx, 0, 10, dt); p.vz = damp(p.vz, 0, 10, dt); return; }
    // salta avanti finche' il nodo successivo e' vicino
    let k = B.path[B.i], dx = N[k * 4] - p.x, dz = N[k * 4 + 2] - p.z, D = Math.hypot(dx, dz); while (D < .5 && B.i < B.path.length - 1) { k = B.path[++B.i]; dx = N[k * 4] - p.x; dz = N[k * 4 + 2] - p.z; D = Math.hypot(dx, dz); }
    if (B.i >= B.path.length - 1 && D < .45) { B.path = null; B.arr = true; return; }
    p.vx = damp(p.vx, dx / D * sp, 9, dt); p.vz = damp(p.vz, dz / D * sp, 9, dt); p.x += p.vx * dt; p.z += p.vz * dt; const y = this.floor(p, N[k * 4 + 1]); p.y = damp(p.y, y, 16, dt);
    if ((B.stuck += dt) > 1.4) { if (Math.hypot(p.x - B.lx, p.z - B.lz) < .5) { B.path = null; B.goal = null; const n = this.w.nearNode(p.x, p.y, p.z); if (n >= 0) { p.x = N[n * 4]; p.y = N[n * 4 + 1]; p.z = N[n * 4 + 2]; } } B.stuck = 0; B.lx = p.x; B.lz = p.z; }
  }
  floor(p, near) { const h = this.w.height(p.x, p.z), r = this.w.ray(p.x, p.y + .95, p.z, 0, -1, 0, 3, null); const y = p.y + .95 - r; return r < 2.99 ? Math.max(y, h) : Math.max(h, Math.min(near, p.y)); }
  free(p, mx, mz, sp, dt) { // passo libero: solo se davanti e' sgombro e c'e' un nodo vicino
    const w = this.w, l = Math.hypot(mx, mz); if (l < .01) { p.vx = damp(p.vx, 0, 10, dt); p.vz = damp(p.vz, 0, 10, dt); return; } mx /= l; mz /= l; if (w.blocked(p.x, p.y + .45, p.z, mx, 0, mz, .75) || w.blocked(p.x, p.y + 1.2, p.z, mx, 0, mz, .7)) { p.b.str *= -1; p.vx = p.vz = 0; return; }
    const nx = p.x + mx * .5, nz = p.z + mz * .5, r = w.ray(nx, p.y + .9, nz, 0, -1, 0, 2.2, null); if (r > 1.7 || r < .35) { p.b.str *= -1; p.vx = p.vz = 0; return; }
    p.vx = damp(p.vx, mx * sp, 8, dt); p.vz = damp(p.vz, mz * sp, 8, dt); p.x += p.vx * dt; p.z += p.vz * dt; p.y = damp(p.y, this.floor(p, p.y), 16, dt);
  }
  reload(p, W, wp) { if (p.ammo[wp.ammo] <= 0) { const o = 1 - p.cur; if (p.w[o] && (p.w[o].n > 0 || p.ammo[WEAPONS[p.w[o].k].ammo] > 0)) p.cur = o; else p.ammo[wp.ammo] += Math.min(12, AMMO[wp.ammo].box); return; } p.rel = wp.shell ? wp.reload * 3.5 : reloadT(W) * 1.15; }
  altra(p) { const o = 1 - p.cur, w = p.w[o]; if (w && (w.n > 0 || p.ammo[WEAPONS[w.k].ammo] > 0)) { p.cur = o; p.b.cool = .5; } else { p.b.str ||= 1; p.b.cool = .3; } }
  shoot(p, T, D, W, wp, B) {
    W.n--; const G = this.G; B.burst++; B.cool = 60 / wp.rpm * (wp.auto ? 1 : 1.35 + (1 - B.s)); if (wp.burst) { if (B.burst % wp.burst === 0) B.cool = wp.gap * (1.1 + (1 - B.s) + Math.random() * .4); } else if (wp.auto && B.burst > (wp.steady ? 12 : 4) + B.s * 5 + Math.random() * 5) { B.burst = 0; B.cool = .28 + Math.random() * .45; } p.fire = .15; if (wp.nade) { this.lancia(p, T, D, W, wp, B); if (W.n <= 0) this.reload(p, W, wp); return; }
    // colpo: errore angolare contro la sagoma apparente del bersaglio
    const err = B.err * (wp.pellets ? 1.5 : 1) * (p.cr ? .85 : 1), n = wp.pellets || 1, hits = []; let dmg = 0, head = false; a.set(p.x, p.y + (p.cr ? 1.05 : 1.5), p.z); const ends = [];
    const pr = clamp(.27 / (D * Math.tan(err * .0349) + .27), 0, .92) * (T.pid || T.me ? clamp(.5 + G.t / 200, .5, .85) : .34) * (T.sprint ? .8 : 1);
    for (let i = 0; i < n; i++) { const h = Math.random() < pr; b.set(T.x, T.y + (T.cr ? .75 : 1.15), T.z); if (h) { const hd = Math.random() < .07 + B.s * .07; head ||= hd; dmg += damageAt(W.k, W.r, D, hd); b.x += (Math.random() - .5) * .2; b.y += (Math.random() - .5) * .4; } else { d.set(Math.random() - .5, (Math.random() - .5) * .8, Math.random() - .5).normalize().multiplyScalar(.5 + D * Math.tan(err * .035) * (.6 + Math.random())); b.add(d); } if (i < 3 || h) { d.subVectors(b, a); const L = d.length(); d.divideScalar(L); if (!h) { const r = this.w.ray(a.x, a.y, a.z, d.x, d.y, d.z, 220, G.H); b.copy(a).addScaledVector(d, r); } ends.push([b.x, b.y, b.z, h ? 1 : 0]); } }
    G.shotFx(p, W.k, a, ends, true); this.hear(p.x, p.z, wp.quiet || 75, p); if (dmg > 0) G.damage(p, T, dmg * .86, head ? 'head' : 'body', W.k); if (W.n <= 0) this.reload(p, W, wp);
  }
  // granata: alza la mira quanto serve per cadere vicino al bersaglio, con l'errore del bot
  lancia(p, T, D, W, wp, B) {
    const N = wp.nade, e = D * Math.tan(B.err * .035) * .9, v2 = N.v * N.v; a.set(p.x, p.y + (p.cr ? 1.05 : 1.5), p.z); b.set(T.x + T.vx * D / N.v * .7 + (Math.random() - .5) * e, T.y + .3, T.z + T.vz * D / N.v * .7 + (Math.random() - .5) * e).sub(a);
    const d2 = Math.max(1, Math.hypot(b.x, b.z)), k = v2 * v2 - N.g * (N.g * d2 * d2 + 2 * b.y * v2), th = k > 0 ? Math.atan((v2 - Math.sqrt(k)) / (N.g * d2)) : .7, c = Math.cos(th) * N.v; d.set(b.x / d2 * c, Math.sin(th) * N.v, b.z / d2 * c);
    this.G.launch(p, W, a, d); this.hear(p.x, p.z, 60, p);
  }
  think(p, t) {
    const B = p.b, G = this.G, W = p.w[p.cur], best = p.w[1] ? 1 : 0; if (!B.tgt && p.cur !== best && p.w[best] && (p.w[best].n > 0 || p.ammo[WEAPONS[p.w[best].k].ammo] > 0)) p.cur = best;
    if (B.tgt && B.vis) return; if (B.heal <= 0 && p.plates > 0 && p.ar <= PLATE * (PLATES - 1) && t - B.hurt > 2.5) { B.heal = 1.5; return; }
    const z = G.z, nx = z.n, inN = Math.hypot(p.x - nx.x, p.z - nx.z) < nx.r - 3, dOut = Math.hypot(p.x - z.x, p.z - z.z) - z.r; const run = Math.hypot(p.x - nx.x, p.z - nx.z) - nx.r;
    if (!inN && (dOut > -6 || z.moving || z.left < run / 4.5 + 12) && !(B.goal && B.goal[0] === 'z' && B.path && Math.hypot(B.goal[1] - nx.x, B.goal[2] - nx.z) < nx.r)) { for (let i = 0; i < 6; i++) { const q = Math.random() * 6.28, m = Math.sqrt(Math.random()) * nx.r * .8, x = nx.x + Math.cos(q) * m, y = nx.z + Math.sin(q) * m; if (this.w.height(x, y) > .8 && this.go(p, x, this.w.height(x, y), y)) { B.goal = ['z', x, y]; return; } } }
    if (B.path && B.goal && B.goal[0] !== 'w') { if (B.goal[0] === 'l' && !G.items.has(B.goal[1])) B.path = null; else return; }
    // bottino vicino che serve
    if (t - B.hurt > 3) { let bi = null, bv = 0; for (const i of G.items.values()) { const D = Math.hypot(i.x - p.x, i.z - p.z) + Math.abs(i.y - p.y) * 3; if (D > 42 || Math.hypot(i.x - nx.x, i.z - nx.z) > nx.r + 25 || (B.skip && B.skip.has(i.id))) continue; const v = G.worth(p, i) / (D + 6); if (v > bv) { bv = v; bi = i; } } if (bi && bv > .05) { if (this.go(p, bi.x, bi.y, bi.z)) { B.goal = ['l', bi.id]; (B.skip ||= new Set()).add(bi.id); return; } } }
    if (B.path) return; if (t - B.loud < 4 && Math.random() < B.s * .7 && this.go(p, B.lx0, this.w.height(B.lx0, B.lz0), B.lz0)) { B.goal = ['w']; return; }
    for (let i = 0; i < 4; i++) { const q = Math.random() * 6.28, m = 15 + Math.random() * 45, x = p.x + Math.cos(q) * m, y = p.z + Math.sin(q) * m; if (Math.hypot(x - nx.x, y - nx.z) > nx.r * .95 && Math.random() < .9) continue; if (Math.abs(x) > 200 || Math.abs(y) > 200 || this.w.height(x, y) < .8) continue; if (this.go(p, x, this.w.height(x, y), y)) { B.goal = ['w']; return; } }
  }
}
