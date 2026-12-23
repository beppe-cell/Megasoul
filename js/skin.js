// Catalogo del negozio: divise, vernici per le armi, accessori. Qui sta anche come si montano sui modelli.
import * as THREE from 'three';
import { WK } from './weapons.js';
import { litMaterial } from './gfx.js';

const V = window.ASSET_V || '';
// disegno: file in assets/ui/skin. k: [ripetizioni al metro, quanto sulla tuta, quanto sull'equipaggiamento, quanto brilla]; r: [ruvidita', metallo]; g: tinta di giubbotto, zaino, elmetto
export const DIVISE = {
  oliva: { n: 'Oliva', p: 0, s: [.36, .40, .24], g: [.62, .50, .33] }, sabbia: { n: 'Sabbia', p: 0, s: [.50, .42, .28], g: [.36, .38, .26] }, ardesia: { n: 'Ardesia', p: 0, s: [.26, .30, .36], g: [.22, .24, .24] },
  cenere: { n: 'Cenere', p: 0, s: [.40, .40, .40], g: [.22, .24, .24] }, terra: { n: 'Terra', p: 0, s: [.44, .30, .22], g: [.48, .46, .42] }, pino: { n: 'Pino', p: 0, s: [.24, .34, .30], g: [.62, .50, .33] },
  deserto: { n: 'Dune', p: 300, d: 'deserto', k: [1.9, 1, .0, 0], r: [.82, 0], g: [.62, .50, .33] }, neve: { n: 'Bufera', p: 300, d: 'neve', k: [1.9, 1, .75, 0], r: [.8, 0], g: [.62, .64, .66] },
  notte: { n: 'Mezzanotte', p: 450, d: 'notte', k: [1.8, 1, .8, 0], r: [.72, 0], g: [.10, .11, .13] }, urbano: { n: 'Asfalto', p: 450, d: 'urbano', k: [1.9, 1, .0, 0], r: [.8, 0], g: [.20, .22, .24] },
  laguna: { n: 'Laguna', p: 700, d: 'laguna', k: [1.7, 1, .0, 0], r: [.7, 0], g: [.10, .22, .28] }, tigre: { n: 'Tigre', p: 800, d: 'tigre', k: [1.9, 1, .0, 0], r: [.75, 0], g: [.13, .11, .10] },
  leopardo: { n: 'Leopardo', p: 900, d: 'leopardo', k: [2.4, 1, .0, 0], r: [.78, 0], g: [.17, .13, .10] }, fiori: { n: 'Vacanza', p: 1000, d: 'fiori', k: [2.2, 1, .0, 0], r: [.75, 0], g: [.52, .42, .28] },
  scozzese: { n: 'Clan', p: 1000, d: 'scozzese', k: [2.2, 1, .0, 0], r: [.85, 0], g: [.14, .15, .18] }, ghiaccio: { n: 'Permafrost', p: 1200, d: 'ghiaccio', k: [1.8, 1, .55, 0], r: [.35, 0], g: [.35, .50, .60] },
  corsa: { n: 'Pilota', p: 1200, d: 'corsa', k: [1.7, 1, .0, 0], r: [.5, 0], g: [.09, .09, .10] }, pirata: { n: 'Pirata', p: 1400, d: 'pirata', k: [2, 1, .0, 0], r: [.75, 0], g: [.10, .09, .08] },
  graffiti: { n: 'Graffiti', p: 1500, d: 'graffiti', k: [1.5, 1, .0, 0], r: [.6, 0], g: [.10, .10, .11] }, drago: { n: 'Drago', p: 1700, d: 'drago', k: [1.5, 1, .9, 0], r: [.38, .25], g: [.20, .15, .08] },
  fulmine: { n: 'Tempesta', p: 1800, d: 'fulmine', k: [1.5, 1, .35, 1.6], r: [.55, 0], g: [.10, .08, .16] }, lava: { n: 'Magma', p: 2000, d: 'lava', k: [1.8, 1, .45, 2.2], r: [.7, 0], g: [.09, .08, .08] },
  circuito: { n: 'Circuito', p: 2200, d: 'circuito', k: [1.7, 1, .30, 1.5], r: [.45, .2], g: [.09, .11, .13] }, galassia: { n: 'Galassia', p: 2500, d: 'galassia', k: [1.2, 1, .8, 1.5], r: [.5, 0], g: [.08, .06, .13] }, oro: { n: 'Re Mida', p: 3000, d: 'oro', k: [1.4, 1, .8, 0], r: [.30, .85], g: [.55, .36, .12] },
};
export const VERNICI = {
  serie: { n: 'Di serie', p: 0 },
  deserto: { n: 'Dune', p: 200, d: 'deserto', k: [5.5, 1, 0, 0], r: [.62, 0] }, neve: { n: 'Bufera', p: 200, d: 'neve', k: [5.5, 1, 0, 0], r: [.6, 0] }, urbano: { n: 'Asfalto', p: 250, d: 'urbano', k: [5.5, 1, 0, 0], r: [.6, 0] },
  laguna: { n: 'Laguna', p: 450, d: 'laguna', k: [3.6, 1, 0, 0], r: [.45, .1] }, carbonio: { n: 'Carbonio', p: 500, d: 'carbonio', k: [11, 1, 0, 0], r: [.28, .1] }, noce: { n: 'Noce', p: 500, d: 'noce', k: [5, 1, 0, 0], r: [.5, 0] },
  tigre: { n: 'Tigre', p: 600, d: 'tigre', k: [5.5, 1, 0, 0], r: [.5, 0] }, corsa: { n: 'Corsa', p: 650, d: 'corsa', k: [4, 1, 0, 0], r: [.25, .1] }, leopardo: { n: 'Leopardo', p: 700, d: 'leopardo', k: [7, 1, 0, 0], r: [.55, 0] },
  fiori: { n: 'Vacanza', p: 750, d: 'fiori', k: [5, 1, 0, 0], r: [.5, 0] }, damasco: { n: 'Damasco', p: 900, d: 'damasco', k: [3, 1, 0, 0], r: [.32, .9] }, ghiaccio: { n: 'Permafrost', p: 1000, d: 'ghiaccio', k: [6, 1, 0, 0], r: [.16, .1] },
  pirata: { n: 'Pirata', p: 1050, d: 'pirata', k: [6, 1, 0, 0], r: [.5, 0] }, graffiti: { n: 'Graffiti', p: 1100, d: 'graffiti', k: [2.8, 1, 0, 0], r: [.4, 0] }, drago: { n: 'Drago', p: 1300, d: 'drago', k: [3.2, 1, 0, 0], r: [.28, .35] },
  fulmine: { n: 'Tempesta', p: 1400, d: 'fulmine', k: [4, 1, 0, 1.4], r: [.4, .2] }, lava: { n: 'Magma', p: 1600, d: 'lava', k: [6, 1, 0, 2.2], r: [.6, 0] }, circuito: { n: 'Circuito', p: 1800, d: 'circuito', k: [4, 1, 0, 1.5], r: [.35, .4] }, galassia: { n: 'Galassia', p: 1900, d: 'galassia', k: [3.5, 1, 0, 1.5], r: [.3, .2] }, oro: { n: 'Re Mida', p: 2500, d: 'oro', k: [3, 1, 0, 0], r: [.22, 1] },
};

// --- pezzi della figura. pz: pezzi del modello base; a: accessorio del negozio; tutta: copre anche il viso; occhi: prende il posto degli occhiali; nudo: vuole il viso scoperto
export const VOLTI = { rasato: { n: 'Rasato', p: 0, pz: ['viso'] }, barba: { n: 'Barba', p: 0, pz: ['barba'] }, scaldacollo: { n: 'Scaldacollo', p: 0, pz: ['occhi', 'gaiter'], m: 1 }, passamontagna: { n: 'Passamontagna', p: 0, pz: ['head', 'goggles', 'lens'], m: 1 } };
export const CARNE = 5;
export const TESTE = {
  elmetto: { n: 'Elmetto', p: 0, pz: ['helmet'] }, cappellino: { n: 'Cappellino', p: 0, pz: ['cap', 'cuffie'] }, berretto: { n: 'Berretto', p: 0, pz: ['beanie'] }, corti: { n: 'Senza cappello', p: 0, a: 'corti' },
  giungla: { n: 'Esploratore', p: 250 }, paglia: { n: 'Mietitore', p: 350 }, mandriano: { n: 'Mandriano', p: 500 }, cresta: { n: 'Cresta punk', p: 700 }, cilindro: { n: 'Gran galà', p: 900 }, gatto: { n: 'Micio', p: 900 },
  secchio: { n: 'Cavaliere', p: 1000, tutta: 1 }, corna: { n: 'Razziatore', p: 1200 }, zucca: { n: 'Zucca', p: 1400, tutta: 1 }, integrale: { n: 'Casco da corsa', p: 1500, tutta: 1 }, corona: { n: 'Corona', p: 2500 },
};
export const VISI = {
  niente: { n: 'Niente', p: 0 }, occhiali: { n: 'Occhiali', p: 0, pz: ['glasses'], occhi: 1 }, sciarpa: { n: 'Sciarpa', p: 0, pz: ['scarf'] },
  baffi: { n: 'Baffoni', p: 300, nudo: 1 }, cuori: { n: 'Cuori', p: 450, occhi: 1 }, hockey: { n: 'Portiere', p: 900, nudo: 1 }, antigas: { n: 'Antigas', p: 1100, nudo: 1 },
};
export const SCHIENE = {
  niente: { n: 'Niente', p: 0 }, zaino: { n: 'Zainetto', p: 0, pz: ['zaino'] }, radio: { n: 'Radio', p: 500 }, spedizione: { n: 'Spedizione', p: 600 }, chitarra: { n: 'Chitarra', p: 900 }, orsetto: { n: 'Orsetto', p: 1000 }, katana: { n: 'Spade', p: 1300 }, ali: { n: 'Ali dorate', p: 2800 },
};
export const CIONDOLI = { niente: { n: 'Niente', p: 0 }, dado: { n: 'Dado', p: 200 }, pallone: { n: 'Pallone', p: 250 }, stella: { n: 'Stella', p: 300 }, papera: { n: 'Papera', p: 350 }, teschio: { n: 'Teschio', p: 450 } };
const W = '#e9e4d6';
export const VELE = {
  fiamma: { n: 'Fiamma', p: 0, c: ['#d94f30', W] }, grano: { n: 'Grano', p: 0, c: ['#e0a62b', W] }, cielo: { n: 'Cielo', p: 0, c: ['#3f7fb5', W] }, prato: { n: 'Prato', p: 0, c: ['#4f8f5a', W] },
  tricolore: { n: 'Tricolore', p: 300, c: ['#1f8a4c', '#f2efe6', '#c62d36'] }, notturno: { n: 'Notturno', p: 400, c: ['#15181c', '#15181c', '#ff6a2b'] }, arcobaleno: { n: 'Arcobaleno', p: 600, c: ['#d8352f', '#ee8a24', '#f3d034', '#43a552', '#2f7fd0', '#7a4bb8'] },
  tigre: { n: 'Tigre', p: 700, c: [W], d: 'tigre', k: [.8, 1, 0, 0], r: [.8, 0] }, fiori: { n: 'Vacanza', p: 800, c: [W], d: 'fiori', k: [.7, 1, 0, 0], r: [.8, 0] }, pirata: { n: 'Pirata', p: 1000, c: [W], d: 'pirata', k: [.6, 1, 0, 0], r: [.8, 0] }, fulmine: { n: 'Tempesta', p: 1300, c: [W], d: 'fulmine', k: [.45, 1, 0, 1.6], r: [.7, 0] }, galassia: { n: 'Galassia', p: 1600, c: [W], d: 'galassia', k: [.35, 1, 0, 1.4], r: [.7, 0] }, lava: { n: 'Magma', p: 1500, c: [W], d: 'lava', k: [.6, 1, 0, 2], r: [.8, 0] }, oro: { n: 'Re Mida', p: 2200, c: [W], d: 'oro', k: [.8, 1, 0, 0], r: [.3, .8] },
};
for (const l of [TESTE, VISI, SCHIENE, CIONDOLI]) for (const k in l) if (!l[k].pz && k !== 'niente') l[k].a = k;

// --- personaggi interi: prendono il posto del soldato con tutto quello che indossa. Ciondolo, vernici e vela restano. m: modello in assets/models/personaggi, cl: campo e disco nel negozio, t: una riga di storia
export const PERSONAGGI = {
  soldato: { n: 'Soldato', p: 0, cl: ['#6f7f4a', '#c5cc93'], t: 'Lo vesti tu: divisa, testa, viso e schiena' },
  robot: { n: 'Unità 07', p: 3500, cl: ['#2358c8', '#8cc0ff'], m: 1, t: 'Fatta per cadere in piedi. Perdere non era nel manuale' },
  samurai: { n: 'Kintsugi', p: 4000, cl: ['#b5212c', '#f4c04a'], m: 1, t: 'Ogni crepa è uno scontro vinto, saldata in oro' },
  scheletro: { n: 'Capitan Osso', p: 4500, cl: ['#0d5f62', '#70d2b0'], m: 1, t: 'Affondato tre volte. Il tesoro lo cerca ancora' },
  astronauta: { n: 'Il Disperso', p: 5000, cl: ['#4b2aa6', '#c79bff'], m: 1, t: 'Ha perso la stazione, non la mira' },
};

// --- emote. L'ordine non si cambia: in rete viaggia il numero. m: brano (js/musica.js), fx: effetto (js/emote.js), terra: ci si mette a terra, su: ci si stacca da terra, r e h: spazio che serve attorno e sopra, se piu' del solito
export const EMOTE = {
  ciao: { n: 'Ciao', p: 0, m: 'ciao', t: 'Prima di tutto, l\'educazione' }, applauso: { n: 'Applauso', p: 0, m: 'mani', t: 'Sincero o ironico, decidi tu' }, attenti: { n: 'Attenti!', p: 0, m: 'tacchi', t: 'Tacchi uniti, petto in fuori' }, passetto: { n: 'Passetto', p: 0, m: 'funk', t: 'Due passi per rompere il ghiaccio' },
  tifo: { n: 'Curva', p: 250, m: 'stadio', t: 'Braccia al cielo come al novantesimo' }, boh: { n: 'Boh', p: 300, m: 'boh', t: 'La risposta a quasi tutto' }, nono: { n: 'No no no', p: 300, m: 'nono', t: 'Non se ne parla proprio' }, flessioni: { n: 'Flessioni', p: 350, m: 'marcia', terra: 1, r: .95, t: 'Ancora dieci, recluta' }, saltelli: { n: 'Riscaldamento', p: 350, m: 'palestra', r: .75, h: 2.3, t: 'Su, giù, su, giù' },
  confuso: { n: 'Eh?', p: 500, m: 'perplesso', t: 'Da dove sparavano?' }, rispetto: { n: 'Rispetto', p: 500, m: 'gong', r: .65, t: 'Un inchino a chi se lo merita' }, pugni: { n: 'Pugni in pista', p: 600, m: 'club', t: 'La cassa la fai tu' }, pianto: { n: 'Pianto', p: 600, m: 'violino', fx: 'lacrime', terra: 1, r: .7, t: 'Ti hanno rubato la cassa' }, zombi: { n: 'Zombi', p: 700, m: 'zombi', t: 'Dopo la terza partita di fila' },
  machevuoi: { n: 'Ma che vuoi?', p: 800, m: 'napoli', t: 'Si capisce in tutto il mondo' }, bacio: { n: 'Bacio', p: 800, m: 'bacio', fx: 'cuori', t: 'Senza rancore' },
  calcio: { n: 'Gran calcio', p: 1100, m: 'calcio', fx: 'tonfo', r: 1.35, t: 'Fa scena, non fa danno' }, charleston: { n: 'Charleston', p: 1200, m: 'swing', r: .85, t: 'Direttamente dagli anni Venti' }, cantante: { n: 'Karaoke', p: 1200, m: 'ballata', fx: 'note', t: 'Il microfono è tuo, purtroppo' }, disco: { n: 'Febbre', p: 1300, m: 'disco', fx: 'luccichii', h: 2.2, t: 'Un dito al cielo, l\'altro al fianco' },
  onda: { n: 'Onda', p: 1400, m: 'trap', r: .65, t: 'Dalle spalle ai piedi, senza ossa' }, lunare: { n: 'Passo lunare', p: 1500, m: 'pop', t: 'Vai avanti andando indietro' }, mortale: { n: 'Salto mortale', p: 1500, m: 'mortale', fx: 'tonfo', r: .9, h: 3.5, t: 'Non provarlo a casa' }, assolo: { n: 'Assolo', p: 1600, m: 'assolo', fx: 'note', r: .75, t: 'Ginocchia piegate, occhi chiusi' }, tarantella: { n: 'Tarantella', p: 1700, m: 'tarantella', fx: 'sonagli', r: .65, t: 'Tamburello in mano, non si sta fermi' },
  vittoria: { n: 'Trionfo', p: 1800, m: 'fanfara', fx: 'coriandoli', h: 2.6, t: 'Un salto, i fuochi, i coriandoli' }, aura: { n: 'Aura', p: 2000, m: 'aura', fx: 'aura', r: .65, t: 'La terra trema appena' }, nirvana: { n: 'Nirvana', p: 2200, m: 'nirvana', fx: 'alone', su: .42, r: .65, t: 'La zona si chiude, tu no' }, pizzaiolo: { n: 'Pizzaiolo', p: 2400, m: 'mandolino', fx: 'farina', h: 3, t: 'Volo, giro, presa. Margherita in arrivo' },
};
export const EK = Object.keys(EMOTE), RUOTA = 6;
// grado di rarita' da un prezzo
export const tinta = (p) => p >= 1800 ? 'r4' : p >= 1000 ? 'r3' : p >= 500 ? 'r2' : p > 0 ? 'r1' : 'r0';

// --- quello che uno porta addosso: g le emote sulla ruota ('' posto vuoto), u personaggio, s divisa, f volto, c carnagione, t testa, v viso, b schiena, k ciondolo, p vela, w vernice per arma ('*' tutte le altre)
export const POSTI = { s: DIVISE, f: VOLTI, t: TESTE, v: VISI, b: SCHIENE, k: CIONDOLI, p: VELE, u: PERSONAGGI };
const gratis = (l) => Object.keys(l).filter((k) => !l[k].p), ha = (o, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k);
export function base(r = Math.random) { const e = { w: {}, c: (r() * CARNE) | 0 }; for (const q in POSTI) { const l = gratis(POSTI[q]).filter((k) => q !== 't' || k !== 'corti'); e[q] = l[(r() * l.length) | 0]; } e.k = 'niente'; e.g = EK.filter((k) => !EMOTE[k].p).concat(Array(RUOTA).fill('')).slice(0, RUOTA); return e; }
// i bot si vestono da soli: quasi sempre roba comune, ogni tanto qualcosa di vistoso
// tipi: i personaggi ammessi in questa partita. Pochi, perche' ognuno e' un modello in piu' da tenere in memoria
export const tipi = (r) => { const l = Object.keys(PERSONAGGI).filter((k) => PERSONAGGI[k].m); return [l.splice((r() * l.length) | 0, 1)[0], l[(r() * l.length) | 0]].filter(Boolean); };
export function aCaso(r, tp) { const e = base(r), pesca = (l) => { const k = Object.keys(l).filter((q) => l[q].p); return k[(k.length * r() ** 1.7) | 0]; }; if (r() < .45) e.s = pesca(DIVISE); if (r() < .30) e.t = pesca(TESTE); if (r() < .16) e.v = pesca(VISI); if (r() < .22) e.b = pesca(SCHIENE); if (r() < .30) e.p = pesca(VELE); if (r() < .35) e.w['*'] = pesca(VERNICI); if (tp && r() < .18) e.u = tp[(r() * tp.length) | 0]; e.g[0] = EK[(EK.length * r()) | 0]; e.g[1] = EK[(EK.length * r()) | 0]; return e; }
// arriva dalla rete o dalla memoria del telefono: passa solo quello che esiste nel catalogo
export function pulisci(x, r) { const e = base(r); if (!x || typeof x !== 'object') return e; for (const q in POSTI) if (ha(POSTI[q], x[q])) e[q] = x[q]; if (Number.isInteger(x.c)) e.c = Math.abs(x.c) % CARNE; if (Array.isArray(x.g)) e.g = e.g.map((_, i) => ha(EMOTE, x.g[i]) ? x.g[i] : ''); const w = x.w; if (w && typeof w === 'object') for (const k of ['*', ...WK]) if (ha(w, k) && ha(VERNICI, w[k])) e.w[k] = w[k]; return e; }
export const verniceDi = (e, k) => e && (e.w[k] || e.w['*']) || 'serie';
export function pezziDi(e) {
  const t = TESTE[e.t], v = VISI[e.v], b = SCHIENE[e.b], pz = ['corpo'], a = []; if (!t.tutta) { let f = VOLTI[e.f]; if (f.m && v.nudo) f = VOLTI.rasato; pz.push(...f.pz.filter((q) => !(v.occhi && (q === 'goggles' || q === 'lens')))); if (v.pz) pz.push(...v.pz); if (v.a) a.push(v.a); } for (const q of [t, b]) { if (q.pz) pz.push(...q.pz); if (q.a) a.push(q.a); } return { pz, a };
}

// --- disegni: si scaricano solo quando servono
const tex = {}, carica = new THREE.TextureLoader();
export const quadro = (d) => `assets/ui/skin/${d}.webp${V}`;
function disegno(d) { if (tex[d]) return tex[d]; const t = tex[d] = carica.load(quadro(d)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.premultiplyAlpha = false; return t; }
// mette un disegno su un materiale (o lo toglie)
export function vesti(mat, s) {
  const u = mat.uniforms; if (!s || !s.d) { u.uDk.value.x = 0; return; } u.uDk.value.set(...s.k); u.uDr.value.set(s.r[0], s.r[1], 0);
  const t = disegno(s.d); u.uDis.value = t; if (!t.image) { const k = s.k[0]; u.uDk.value.x = 0; (t.attesa ||= []).push(() => { if (u.uDis.value === t) u.uDk.value.x = k; }); if (!t.sorveglia) { t.sorveglia = true; const q = () => { if (t.image && t.image.width) { t.needsUpdate = true; for (const f of t.attesa) f(); t.attesa = null; } else setTimeout(q, 60); }; q(); } }
}
export function divisa(mat, id) { const s = DIVISE[id] || DIVISE.oliva; mat.uniforms.uSuit.value.set(...(s.s || [.40, .40, .40])); mat.uniforms.uVest.value.set(...s.g); vesti(mat, s); }
export const vernice = (mat, id) => vesti(mat, VERNICI[id]);

// --- accessori: pezzi rigidi su un osso. t testa (sostituisce il copricapo), T testa intera (nasconde anche il viso), v viso, b schiena, c ciondolo dell'arma
let pacco = null, geo = {};
export const accessoriPronti = () => pacco ||= fetch(`assets/ui/skin/accessori.bin${V}`).then((r) => { if (!r.ok) throw new Error('accessori: ' + r.status); return r.arrayBuffer(); }).then((b) => {
  const n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = 4 + n;
  for (const k in h) geo[k] = { o: h[k].o, t: h[k].t, l: h[k].l.map(([s, nv, ni, q]) => {
    const g = new THREE.BufferGeometry(), v = new THREE.InterleavedBuffer(new Int16Array(b, o + s, nv * 7), 7), B = new Uint8Array(b, o + s, nv * 14), P = new Float32Array(nv * 3), N = new Int8Array(nv * 3), C = new Float32Array(nv * 4);
    for (let i = 0; i < nv; i++) { for (let j = 0; j < 3; j++) { P[i * 3 + j] = v.array[i * 7 + j] * q; N[i * 3 + j] = B[i * 14 + 6 + j] << 24 >> 24; const c = B[i * 14 + 10 + j] / 255; C[i * 4 + j] = c * c; } C[i * 4 + 3] = B[i * 14 + 13] / 255; }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3, true)); g.setAttribute('color', new THREE.BufferAttribute(C, 4)); g.setAttribute('uv', new THREE.BufferAttribute(new Uint8Array(nv * 2), 2)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(b.slice(o + s + Math.ceil(nv * 14 / 4) * 4, o + s + Math.ceil(nv * 14 / 4) * 4 + ni * 2)), 1)); return g; }) };
  return geo;
}).catch((e) => { pacco = null; throw e; });
export const forma = (k) => geo[k];

// --- ciondolo appeso al fianco sinistro dell'arma: un pendolo vero, che segue i movimenti di chi la porta
export const GANCI = { airone: [-.0165, .0120, -.0850], ariete: [-.0115, .0080, -.0360], cinghiale: [-.0242, .0060, .0040], falco: [-.0190, .0160, -.0800], gufo: [-.0119, .0150, -.0750], lince: [-.0164, .0080, -.0550], nibbio: [-.0154, .0180, -.0700], orso: [-.0243, .0180, -.0020], riccio: [-.0240, .0200, -.0180], toro: [-.0170, .0100, .0420], vespa: [-.0135, -.0180, -.0850], vipera: [-.0220, .0180, -.0300] };
const L = .045, h = new THREE.Vector3(), d = new THREE.Vector3(), v = new THREE.Vector3(), G = new THREE.Vector3(0, -9.8, 0), Y = new THREE.Vector3(0, 1, 0);
export class Pendolo {
  constructor(fp) { this.mat = litMaterial({ vertexColors: true, finitura: true, fp }); this.g = new THREE.Group(); this.b = new THREE.Vector3(); this.h0 = new THREE.Vector3(); this.v = new THREE.Vector3(); this.fermo = true; }
  monta(id, k, arma) {
    if (id === this.id && arma === this.arma) return; this.id = id; this.arma = arma; this.g.removeFromParent(); this.g.clear(); this.fermo = true; if (!id || id === 'niente' || !GANCI[k]) return;
    this.g.position.fromArray(GANCI[k]); arma.add(this.g); accessoriPronti().then(() => { if (this.id !== id || this.arma !== arma || !forma(id)) return; const m = new THREE.Mesh(forma(id).l[0], this.mat); m.rotation.y = 2.36; m.frustumCulled = false; this.g.add(m); }).catch(() => {});
  }
  muovi(dt) {
    if (!this.g.children.length || !this.g.parent) return; const A = this.arma; h.copy(this.g.position).applyMatrix4(A.matrixWorld); if (this.fermo || h.distanceToSquared(this.h0) > .3) { this.fermo = false; this.h0.copy(h); this.b.copy(h).y -= L; this.v.set(0, 0, 0); }
    const n = Math.max(1, Math.min(6, Math.ceil(dt / .009))), t = dt / n; if (t <= 0) return; const hx = this.g.position.x; v.subVectors(h, this.h0).divideScalar(dt); const q = this.h0.clone();   // il gancio si sposta un poco a ogni passo
    for (let i = 1; i <= n; i++) { q.lerpVectors(this.h0, h, i / n); this.v.sub(v).multiplyScalar(Math.exp(-3.2 * t)).add(v).addScaledVector(G, t); d.copy(this.b); this.b.addScaledVector(this.v, t); this.b.sub(q); if (this.b.y > -.2 * L) this.b.y = -.2 * L; this.b.setLength(L).add(q); A.worldToLocal(this.b); const lim = hx - .002; if (this.b.x > lim) this.b.x = lim; this.b.applyMatrix4(A.matrixWorld); this.v.subVectors(this.b, d).divideScalar(t); }
    this.h0.copy(h); d.copy(this.b); A.worldToLocal(d).sub(this.g.position).negate().normalize(); this.g.quaternion.setFromUnitVectors(Y, d);
  }
}
