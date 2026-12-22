// Armi, munizioni, bottino. Ogni arma ha il suo campo: nessuna e' la migliore ovunque. Tutto cio' che distingue un'arma sta in questa tabella.
export const AMMO = { leggere: { n: 'Leggere', max: 180, box: 40 }, medie: { n: 'Medie', max: 180, box: 30 }, cartucce: { n: 'Cartucce', max: 32, box: 8 }, pesanti: { n: 'Pesanti', max: 40, box: 8 }, granate: { n: 'Granate', max: 6, box: 2 } };
export const RARITY = [
  { n: 'Comune', c: '#aab4bd', dmg: 1, mag: 1, w: 50 }, { n: 'Rara', c: '#3fa0ff', dmg: 1.04, mag: 1.17, w: 30 },
  { n: 'Epica', c: '#b061ff', dmg: 1.08, mag: 1.33, w: 14 }, { n: 'Leggendaria', c: '#ffab2e', dmg: 1.12, mag: 1.5, w: 6 }];

// dmg danno, rpm colpi al minuto, r0..r1 distanza a cui il danno cala fino a rmin, hip/ads dispersione in gradi,
// kick rinculo verticale e laterale in gradi, zoom campo visivo in mira, adsT tempo per mirare, move passo con l'arma in mano,
// feel come si sente in mano: z arretramento in metri, p alzata, r torsione, cam colpo alla testa in gradi, fov apertura, w prontezza della molla, per giro del disegno laterale in colpi
// Regole particolari: burst colpi per raffica e gap pausa dopo, quiet metri a cui si sente (niente vampata ne' tracciante), steady rinculo che resta nella raffica lunga,
//   cr quanto conta stare accovacciati, fix il caricatore non cresce con la rarita' (cala il tempo di ricarica), nade granata: v velocita', g caduta, r raggio, min danno al bordo
// Come si maneggia: mech tipo di ricarica (mag, shell, lever, belt, cyl, open), big colpo pesante, pistol si tiene a due mani davanti, dot punto rosso, mira col tocco il tasto di fuoco alza anche la mira, ej secondi prima del bossolo,
//   cas bossolo, vamp vampata (stella, lingue, punte), fp posizione a riposo e distanza dell'occhio in mira, tp calcio-lunghezza-spalle visti da fuori, ch leva da tirare con la sinistra (chR con la destra),
//   bot distanza preferita e valore per i bot
export const WEAPONS = {
  falco: { n: 'Falco 27', t: "Fucile d'assalto", ammo: 'medie', dmg: 27, head: 1.5, rpm: 690, mag: 30, auto: true, reload: 2.2, r0: 45, r1: 120, rmin: .66, hip: 2.4, ads: .16, bloom: .11, kick: [.68, .24], feel: { z: .036, p: 2.9, r: 3.0, w: 36, cam: .50, roll: .55, fov: 1.0, per: 11 }, zoom: 46, adsT: .22, move: .95, pro: 'Equilibrato, preciso a media distanza', con: 'Cede da vicino e da lontanissimo',
    mira: true, mech: 'mag', dot: true, cas: 'f', vamp: [.26, .30, 5], fp: [.102, -.124, -.318, .19], tp: [.295, .92, .78], bot: [30, 3.6] },
  vipera: { n: 'Vipera 3', t: 'Fucile a raffica', ammo: 'medie', dmg: 32, head: 1.6, rpm: 920, burst: 3, gap: .25, mag: 27, auto: true, reload: 2.35, r0: 60, r1: 140, rmin: .72, hip: 2.7, ads: .09, bloom: .07, kick: [.78, .16], feel: { z: .032, p: 2.6, r: 2.2, w: 40, cam: .50, roll: .42, fov: 1.0, per: 6 }, zoom: 42, adsT: .23, move: .95, pro: 'Tre colpi stretti in un attimo', con: 'Raffica sbagliata, mezzo secondo perso',
    mira: true, mech: 'mag', dot: true, cas: 'f', vamp: [.24, .28, 4], fp: [.100, -.120, -.318, .19], tp: [.325, 1, .62], ch: [-.030, .015, -.058], bot: [34, 3.7] },
  orso: { n: 'Orso 60', t: 'Mitragliatrice', ammo: 'medie', dmg: 29, head: 1.35, rpm: 620, mag: 75, auto: true, reload: 4.6, r0: 50, r1: 130, rmin: .72, hip: 4.2, ads: .28, bloom: .05, steady: .50, cr: .45, kick: [.80, .40], feel: { z: .040, p: 2.4, r: 3.4, w: 30, cam: .60, roll: .75, fov: 1.2, per: 9 }, zoom: 48, adsT: .42, move: .80, pro: '75 colpi: accovacciato non si sposta', con: 'Pesa, e ricaricarla è un rischio',
    mira: true, mech: 'belt', cas: 'f', vamp: [.32, .38, 5], fp: [.116, -.138, -.340, .13], tp: [.405, .88, .84], mw: .038, bot: [32, 3.9] },
  nibbio: { n: 'Nibbio 9', t: 'Mitraglietta', ammo: 'leggere', dmg: 21, head: 1.4, rpm: 900, mag: 32, auto: true, reload: 1.75, r0: 16, r1: 55, rmin: .5, hip: 1.7, ads: .42, bloom: .08, kick: [.46, .30], feel: { z: .025, p: 1.9, r: 2.4, w: 44, cam: .34, roll: .40, fov: .7, per: 7 }, zoom: 52, adsT: .15, move: 1.02, pro: 'La più rapida, ottima sparando dal fianco', con: 'Perde metà danno oltre i 50 m',
    mech: 'mag', dot: true, cas: 'p', vamp: [.19, .20, 6], fp: [.100, -.122, -.315, .20], tp: [.3145, 1, .58], bot: [13, 3] },
  gufo: { n: 'Gufo 9', t: 'Carabina silenziata', ammo: 'leggere', dmg: 24, head: 1.6, rpm: 700, mag: 25, auto: true, quiet: 11, reload: 1.95, r0: 24, r1: 75, rmin: .55, hip: 2.1, ads: .20, bloom: .06, kick: [.36, .16], feel: { z: .022, p: 1.4, r: 1.6, w: 42, cam: .24, roll: .28, fov: .5, per: 8 }, zoom: 48, adsT: .19, move: 1.0, pro: 'Niente vampata: oltre 11 m nessuno ti sente', con: 'Danno basso contro chi ha tre piastre',
    mira: true, mech: 'mag', dot: true, cas: 'p', vamp: [.05, .06, 3], fp: [.100, -.122, -.330, .20], tp: [.355, .98, .66], ch: [-.034, .007, -.100], bot: [18, 3.2] },
  toro: { n: 'Toro 12', t: 'Fucile a pompa', ammo: 'cartucce', dmg: 15, pellets: 9, head: 1.15, rpm: 72, mag: 6, auto: false, reload: .52, shell: true, r0: 8, r1: 26, rmin: .22, hip: 3.6, ads: 2.5, bloom: 0, kick: [3.8, .9], feel: { z: .072, p: 9.0, r: 4.0, w: 17, cam: 2.2, roll: 1.5, fov: 3.4, per: 3 }, zoom: 55, adsT: .2, move: .97, pro: 'Devastante entro 10 m', con: 'Lento, inutile oltre i 25 m',
    mech: 'shell', big: true, ej: .34, cas: 'c', vamp: [.46, .52, 3], fp: [.102, -.114, -.335, .12], tp: [.37, .92, .80], bot: [7, 2.4] },
  cinghiale: { n: 'Cinghiale 2', t: 'Doppietta', ammo: 'cartucce', dmg: 15, pellets: 12, head: 1.1, rpm: 270, mag: 2, fix: true, auto: false, reload: 2.1, r0: 6, r1: 18, rmin: .14, hip: 4.6, ads: 3.3, bloom: 0, kick: [5.2, 1.5], feel: { z: .086, p: 11.5, r: 5.0, w: 16, cam: 2.9, roll: 1.9, fov: 4.4, per: 3 }, zoom: 57, adsT: .18, move: 1.0, pro: 'Due colpi attaccati: niente resta in piedi a 6 m', con: 'Poi sei scarico per due secondi',
    mech: 'open', big: true, ej: 0, cas: 'c', vamp: [.54, .60, 4], fp: [.104, -.112, -.325, .13], tp: [.33, 1, .62], bot: [6, 2.5] },
  airone: { n: 'Airone 7', t: 'Semiautomatico', ammo: 'pesanti', dmg: 52, head: 2.0, rpm: 235, mag: 12, auto: false, reload: 2.5, r0: 95, r1: 230, rmin: .8, hip: 4.6, ads: .03, bloom: .22, kick: [1.75, .40], feel: { z: .050, p: 4.4, r: 2.8, w: 25, cam: 1.15, roll: .75, fov: 2.0, per: 5 }, zoom: 21, adsT: .29, move: .91, scope: true, pro: 'Ottica media e colpi in fretta', con: 'Al chiuso si maneggia male',
    mira: true, mech: 'mag', cas: 'f', vamp: [.34, .40, 4], fp: [.110, -.128, -.335, .09], tp: [.38, .88, .84], chR: [.086, -.030, -.012], bot: [55, 3.5] },
  lince: { n: 'Lince 50', t: 'Fucile di precisione', ammo: 'pesanti', dmg: 98, head: 2.6, rpm: 46, mag: 5, auto: false, reload: 2.9, r0: 200, r1: 400, rmin: .85, hip: 6.5, ads: .015, bloom: 0, kick: [4.2, .5], feel: { z: .078, p: 6.5, r: 3.0, w: 15, cam: 2.4, roll: 1.2, fov: 4.0, per: 3 }, zoom: 13, adsT: .36, move: .88, scope: true, pro: 'Un colpo alla testa basta quasi sempre', con: 'Lentissimo, in casa sei indifeso',
    mira: true, mech: 'lever', big: true, ej: .60, cas: 'f', vamp: [.50, .60, 4], fp: [.112, -.132, -.335, .09], tp: [.436, .89, .84], bot: [70, 2.6] },
  ariete: { n: 'Ariete 44', t: 'Revolver', ammo: 'pesanti', dmg: 70, head: 2.0, rpm: 128, mag: 6, fix: true, auto: false, reload: 2.4, r0: 22, r1: 70, rmin: .5, hip: 2.1, ads: .14, bloom: .5, kick: [4.4, .8], feel: { z: .046, p: 13.5, r: 5.0, w: 19, cam: 1.9, roll: 1.2, fov: 2.6, per: 3 }, zoom: 52, adsT: .17, move: 1.04, pro: 'Sta in una mano e picchia come un fucile', con: 'Sei colpi e un rinculo da domare',
    mech: 'cyl', big: true, pistol: true, ej: 0, cas: 'm', vamp: [.34, .36, 4], fp: [.060, -.100, -.455, .46], tp: [0, 1, .10], bot: [16, 2.2] },
  vespa: { n: 'Vespa 45', t: 'Pistola', ammo: 'leggere', dmg: 26, head: 1.6, rpm: 380, mag: 15, auto: false, reload: 1.45, r0: 18, r1: 60, rmin: .55, hip: 1.5, ads: .3, bloom: .3, kick: [1.35, .35], feel: { z: .024, p: 7.5, r: 3.2, w: 30, cam: .62, roll: .55, fov: 1.1, per: 5 }, zoom: 55, adsT: .13, move: 1.06, pro: 'Leggera e pronta: ti muovi più veloce', con: 'Poco volume di fuoco',
    mech: 'mag', pistol: true, cas: 'p', vamp: [.18, .20, 3], fp: [.060, -.105, -.455, .44], tp: [0, 1, .10], bot: [14, 1] },
  riccio: { n: 'Riccio 40', t: 'Lanciagranate', ammo: 'granate', dmg: 125, head: 1, rpm: 90, mag: 1, fix: true, auto: false, reload: 2.3, nade: { v: 46, g: 11, r: 5.2, min: 22 }, r0: 200, r1: 400, rmin: 1, hip: 1.6, ads: .3, bloom: 0, kick: [3.4, .6], feel: { z: .080, p: 7.5, r: 3.0, w: 16, cam: 1.8, roll: 1.0, fov: 3.0, per: 3 }, zoom: 55, adsT: .25, move: .92, pro: 'Esplode: colpisce anche chi sta dietro un angolo', con: 'Un colpo solo, granate rare, ferisce anche te',
    mech: 'open', big: true, ej: 0, cas: 'g', vamp: [.22, .20, 3], fp: [.108, -.122, -.318, .17], tp: [.295, 1, .56], bot: [24, 3.0] },
};
export const WK = Object.keys(WEAPONS);
export const HP = 100, PLATE = 50, PLATES = 3;

export const magSize = (w) => { const p = WEAPONS[w.k], b = p.burst || 1; return p.fix ? p.mag : Math.round(p.mag * RARITY[w.r].mag / b) * b; };
export const reloadT = (w) => { const p = WEAPONS[w.k]; return p.fix ? p.reload * (1 - .09 * w.r) : p.reload; };
export function damageAt(k, r, dist, head) {
  const w = WEAPONS[k], f = Math.min(1, Math.max(0, (dist - w.r0) / (w.r1 - w.r0)));
  return w.dmg * RARITY[r].dmg * (1 - (1 - w.rmin) * f) * (head ? w.head : 1);
}

export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const pick = (r, l) => { let s = 0; for (const x of l) s += x[1]; let k = r() * s; for (const x of l) if ((k -= x[1]) < 0) return x[0]; return l[0][0]; };

const LOOT = [['falco', 17], ['nibbio', 16], ['vipera', 12], ['gufo', 11], ['toro', 12], ['cinghiale', 9], ['orso', 8], ['airone', 9], ['lince', 7], ['ariete', 10], ['vespa', 5], ['riccio', 4]];
// Bottino di partenza: uguale per tutti perche' nasce dallo stesso seme.
export function makeLoot(spots, seed) {
  const R = rng(seed), out = [];
  spots.forEach((s, i) => {
    const q = R(); if (q < .16) return;
    const it = { id: i + 1, x: s[0], y: s[1], z: s[2], a: R() * 6.283 };
    if (q < .52) { it.t = 'w'; it.k = pick(R, LOOT); it.r = pick(R, RARITY.map((x, j) => [j, x.w])); it.n = magSize(it); }
    else if (q < .80) { it.t = 'a'; it.k = pick(R, [['leggere', 29], ['medie', 34], ['cartucce', 17], ['pesanti', 16], ['granate', 4]]); it.n = AMMO[it.k].box; }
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
    return { i, x: p.a.x + (p.b.x - p.a.x) * k, z: p.a.z + (p.b.z - p.a.z) * k, r: p.a.r + (p.b.r - p.a.r) * k, n: p.b, dmg: p.d, moving: t >= p.t1 && t < p.t2, frac: t < p.t1 ? 1 - Math.max(0, t - (i ? ph[i - 1].t2 : 24)) / Math.max(1, p.t1 - (i ? ph[i - 1].t2 : 24)) : 1 - k, left: t < p.t1 ? p.t1 - t : Math.max(0, p.t2 - t) };
  }
}
