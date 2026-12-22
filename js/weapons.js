// Armi, munizioni, bottino. Ogni arma ha il suo campo: nessuna e' la migliore ovunque.
export const AMMO = { leggere: { n: 'Leggere', max: 180, box: 40 }, medie: { n: 'Medie', max: 150, box: 30 }, cartucce: { n: 'Cartucce', max: 32, box: 8 }, pesanti: { n: 'Pesanti', max: 25, box: 5 } };
export const RARITY = [
  { n: 'Comune', c: '#aab4bd', dmg: 1, mag: 1, w: 50 }, { n: 'Rara', c: '#3fa0ff', dmg: 1.04, mag: 1.17, w: 30 },
  { n: 'Epica', c: '#b061ff', dmg: 1.08, mag: 1.33, w: 14 }, { n: 'Leggendaria', c: '#ffab2e', dmg: 1.12, mag: 1.5, w: 6 }];

// dmg danno, rpm colpi al minuto, r0..r1 distanza a cui il danno cala fino a rmin, hip/ads dispersione in gradi,
// kick rinculo verticale e laterale in gradi, zoom campo visivo in mira, adsT tempo per mirare, move passo con l'arma in mano,
// feel come si sente in mano: z arretramento in metri, p alzata, r torsione, cam colpo alla testa in gradi, fov apertura, w prontezza della molla, per giro del disegno laterale in colpi
export const WEAPONS = {
  falco: { n: 'Falco 27', t: "Fucile d'assalto", ammo: 'medie', dmg: 27, head: 1.5, rpm: 690, mag: 30, auto: true, reload: 2.2, r0: 45, r1: 120, rmin: .66, hip: 2.4, ads: .16, bloom: .11, kick: [.68, .24], feel: { z: .036, p: 2.9, r: 3.0, w: 36, cam: .50, roll: .55, fov: 1.0, per: 11 }, zoom: 46, adsT: .22, move: .95, pro: 'Equilibrato, preciso a media distanza', con: 'Cede da vicino e da lontanissimo' },
  nibbio: { n: 'Nibbio 9', t: 'Mitraglietta', ammo: 'leggere', dmg: 21, head: 1.4, rpm: 900, mag: 32, auto: true, reload: 1.75, r0: 16, r1: 55, rmin: .5, hip: 1.7, ads: .42, bloom: .08, kick: [.46, .30], feel: { z: .025, p: 1.9, r: 2.4, w: 44, cam: .34, roll: .40, fov: .7, per: 7 }, zoom: 52, adsT: .15, move: 1.02, pro: 'La più rapida, ottima sparando dal fianco', con: 'Perde metà danno oltre i 50 m' },
  toro: { n: 'Toro 12', t: 'Fucile a pompa', ammo: 'cartucce', dmg: 15, pellets: 9, head: 1.15, rpm: 72, mag: 6, auto: false, reload: .52, shell: true, r0: 8, r1: 26, rmin: .22, hip: 3.6, ads: 2.5, bloom: 0, kick: [3.8, .9], feel: { z: .072, p: 9.0, r: 4.0, w: 17, cam: 2.2, roll: 1.5, fov: 3.4, per: 3 }, zoom: 55, adsT: .2, move: .97, pro: 'Devastante entro 10 m', con: 'Lento, inutile oltre i 25 m' },
  lince: { n: 'Lince 50', t: 'Fucile di precisione', ammo: 'pesanti', dmg: 98, head: 2.6, rpm: 46, mag: 5, auto: false, reload: 2.9, r0: 200, r1: 400, rmin: .85, hip: 6.5, ads: .015, bloom: 0, kick: [4.2, .5], feel: { z: .078, p: 6.5, r: 3.0, w: 15, cam: 2.4, roll: 1.2, fov: 4.0, per: 3 }, zoom: 13, adsT: .36, move: .88, scope: true, pro: 'Un colpo alla testa basta quasi sempre', con: 'Lentissimo, in casa sei indifeso' },
  vespa: { n: 'Vespa 45', t: 'Pistola', ammo: 'leggere', dmg: 26, head: 1.6, rpm: 380, mag: 15, auto: false, reload: 1.45, r0: 18, r1: 60, rmin: .55, hip: 1.5, ads: .3, bloom: .3, kick: [1.35, .35], feel: { z: .024, p: 7.5, r: 3.2, w: 30, cam: .62, roll: .55, fov: 1.1, per: 5 }, zoom: 55, adsT: .13, move: 1.06, pro: 'Leggera e pronta: ti muovi più veloce', con: 'Poco volume di fuoco' },
};
export const WK = Object.keys(WEAPONS);
export const HP = 100, PLATE = 50, PLATES = 3;

export const magSize = (w) => Math.round(WEAPONS[w.k].mag * RARITY[w.r].mag);
export function damageAt(k, r, dist, head) {
  const w = WEAPONS[k], f = Math.min(1, Math.max(0, (dist - w.r0) / (w.r1 - w.r0)));
  return w.dmg * RARITY[r].dmg * (1 - (1 - w.rmin) * f) * (head ? w.head : 1);
}

export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const pick = (r, l) => { let s = 0; for (const x of l) s += x[1]; let k = r() * s; for (const x of l) if ((k -= x[1]) < 0) return x[0]; return l[0][0]; };

// Bottino di partenza: uguale per tutti perche' nasce dallo stesso seme.
export function makeLoot(spots, seed) {
  const R = rng(seed), out = [];
  spots.forEach((s, i) => {
    const q = R(); if (q < .16) return;
    const it = { id: i + 1, x: s[0], y: s[1], z: s[2], a: R() * 6.283 };
    if (q < .52) { it.t = 'w'; it.k = pick(R, [['falco', 26], ['nibbio', 26], ['toro', 20], ['lince', 11], ['vespa', 17]]); it.r = pick(R, RARITY.map((x, j) => [j, x.w])); it.n = magSize(it); }
    else if (q < .80) { it.t = 'a'; it.k = pick(R, [['leggere', 34], ['medie', 34], ['cartucce', 18], ['pesanti', 14]]); it.n = AMMO[it.k].box; }
    else { it.t = 'p'; it.n = R() < .3 ? 2 : 1; }
    out.push(it);
  });
  return out;
}

// Zona: centro e raggio di ogni fase, dal seme. [attesa, chiusura, raggio, danno al secondo]
const PH = [[55, 40, 150, 2], [35, 32, 92, 3], [30, 28, 52, 5], [25, 24, 26, 8], [20, 20, 10, 12], [15, 25, 0, 18]];
export function makeZone(seed, height) {
  const R = rng(seed ^ 0x51ab), z = [{ x: 0, z: 0, r: 290 }]; let t = 0; const ph = [];
  for (const [w, s, r, d] of PH) {
    const p = z[z.length - 1]; let x = p.x, y = p.z;
    for (let i = 0; i < 60; i++) { const a = R() * 6.283, m = (p.r > 200 ? 85 : (p.r - r) * .92) * Math.sqrt(R()); const nx = p.x + Math.cos(a) * m, ny = p.z + Math.sin(a) * m; if (Math.abs(nx) < 165 && Math.abs(ny) < 165 && height(nx, ny) > 2) { x = nx; y = ny; break; } }
    z.push({ x, z: y, r }); ph.push({ t0: t, t1: t + w, t2: t + w + s, a: p, b: z[z.length - 1], d }); t += w + s;
  }
  return ph;
}
export function zoneAt(ph, t) {
  for (let i = 0; i < ph.length; i++) {
    const p = ph[i]; if (t >= p.t2 && i < ph.length - 1) continue;
    const k = Math.min(1, Math.max(0, (t - p.t1) / (p.t2 - p.t1)));
    return { i, x: p.a.x + (p.b.x - p.a.x) * k, z: p.a.z + (p.b.z - p.a.z) * k, r: p.a.r + (p.b.r - p.a.r) * k, n: p.b, dmg: p.d, moving: t >= p.t1 && t < p.t2, left: t < p.t1 ? p.t1 - t : Math.max(0, p.t2 - t) };
  }
}
