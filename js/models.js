// Modelli: soldato, braccia, armi. Materiali propri al posto di quelli del file.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/meshopt_decoder.js';
import { litMaterial } from './gfx.js';
import { WK } from './weapons.js';
import { parseAnim } from './pose.js';
import { vernice } from './skin.js';

import { prendi } from './carica.js';
import { inGpu, lettore } from './scalda.js';

const V = window.ASSET_V || '';
export const M = { w: {}, tp: {}, grips: null, soldier: null, arms: null, anim: null };
// aspetti del soldato: quali pezzi si montano sul corpo
export const LOOKS = [['corpo', 'head', 'goggles', 'lens', 'helmet', 'zaino'], ['corpo', 'viso', 'glasses', 'helmet'], ['corpo', 'barba', 'glasses', 'cap', 'cuffie', 'scarf', 'zaino'], ['corpo', 'occhi', 'gaiter', 'beanie', 'cuffie']];

const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); L.register((p) => { p.textureLoader = lettore; return { name: 'lettore' }; });
const maps = (m) => { for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) { t.anisotropy = 4; } return { map: m.map, normalMap: m.normalMap, orm: m.roughnessMap }; };
export async function loadModels(progress) {
  const get = async (n) => { const b = await prendi(`assets/models/${n}.glb${V}`); progress(b.byteLength); return L.parseAsync(b, ''); };
  const [grips, anim, sol, arms, tp] = await Promise.all([prendi(`assets/models/grips.json${V}`, 'json'), prendi(`assets/models/anim.bin${V}`).then((b) => { progress(b.byteLength); return b; }), get('soldier'), get('arms'), get('tp')]);
  M.grips = grips; M.anim = parseAnim(anim);
  for (const g of tp.scene.children) {
    const o = { sock: {} };
    for (const n of g.children) if (n.isMesh) { o.geo = n.geometry; o.pos = n.position.clone(); o.scale = n.scale.clone(); } else o.sock[n.name.replace(/_\d+$/, '')] = n.position.clone();
    M.tp[g.name] = o;
  }
  M.soldier = grab(sol); M.arms = grab(arms);
  M.soldier.geos = null; M.soldier.looks = LOOKS.map((l) => corpoDi(l)); soloBraccia(M.arms);
  return M;
}
function grab(g) {
  const s = [], names = []; let sk = null;
  g.scene.traverse((n) => { if (n.isSkinnedMesh) { s.push(n); sk = n.skeleton; } });
  s.sort((a, b) => b.geometry.index.count - a.geometry.index.count);
  const pos = {}; g.scene.updateMatrixWorld(true);
  sk.bones.forEach((b) => { names.push(b.name); pos[b.name] = new THREE.Vector3().setFromMatrixPosition(b.matrixWorld); });
  const par = {}; sk.bones.forEach((b) => { par[b.name] = b.parent && b.parent.isBone ? b.parent.name : null; });
  return { geos: s.map((q) => q.geometry), by: Object.fromEntries(s.map((q) => [q.name, q.geometry])), names, pos, par, inv: sk.boneInverses, maps: maps(s[0].material) };
}
// braccia in prima persona: cio' che pesa su tronco e clavicola segue il braccio del suo lato
function soloBraccia(a) {
  const si = a.geos[0].attributes.skinIndex, p = a.geos[0].attributes.position, ix = (n) => a.names.indexOf(n), ok = new Set(a.names.filter((n) => /^(arm|shl|elb|fore|hand|thb|idx|mid|rng|pin)/.test(n)).map(ix));
  for (let i = 0; i < si.count; i++) for (let k = 0; k < 4; k++) if (!ok.has(si.getComponent(i, k))) si.setComponent(i, k, ix(p.getX(i) > 0 ? 'armTR' : 'armTL'));
  return a;
}

// tre livelli di dettaglio per un insieme di pezzi; ogni insieme si prepara una volta sola
const corpi = {};
// "n" conta i soldati che indossano quell'insieme; alla fine di una partita si liberano quelli rimasti senza nessuno
export function scordaCorpi() { for (const k in corpi) if (corpi[k].n < 1) { for (const g of corpi[k]) g.dispose(); delete corpi[k]; } for (const k in figure) if (figure[k].p) lasciaPersona(figure[k].p); }
export function corpoDi(l, prima) { let c = corpi[l.join()]; if (!c) { c = corpi[l.join()] = Object.assign([0, 1, 2].map((i) => join(l.map((n) => M.soldier.by[`${n}_${i}`]))), { n: 0 }); inGpu([...c]); } c.n++; if (prima) prima.n--; return c; }

const GET = ['getX', 'getY', 'getZ', 'getW'];
// unisce piu' pezzi con lo stesso materiale in una geometria sola
function join(g) {
  const o = new THREE.BufferGeometry(), n = g.reduce((a, q) => a + q.attributes.position.count, 0), ix = [];
  for (const [k, c, A, nz] of [['position', 3, Float32Array], ['normal', 3, Int16Array, 32767], ['uv', 2, Uint16Array, 65535], ['skinIndex', 4, Uint8Array], ['skinWeight', 4, Uint8Array, 255]]) {
    const a = new A(n * c); let i = 0; for (const q of g) { const s = q.attributes[k]; for (let v = 0; v < s.count; v++) for (let j = 0; j < c; j++) { const x = s[GET[j]](v); a[i++] = nz ? Math.round(x * nz) : x; } }
    if (k === 'skinWeight') for (let v = 0; v < a.length; v += 4) a[v] += 255 - a[v] - a[v + 1] - a[v + 2] - a[v + 3]; // la somma resta esatta
    o.setAttribute(k, new THREE.BufferAttribute(a, c, !!nz));
  }
  let b = 0; for (const q of g) { const s = q.index.array; for (let i = 0; i < s.length; i++) ix.push(s[i] + b); b += q.attributes.position.count; } o.setIndex(ix); return o;
}

// Personaggi interi: stesso scheletro del soldato, forma e texture proprie. Il file si scarica quando qualcuno li indossa (corpo) o quando li
// indossa chi gioca (braccia in prima persona); a fine partita si libera quello che non ha piu' nessuno.
const figure = {};
export const persona = (id, braccia) => {
  const k = braccia ? `${id}-braccia` : id;
  return figure[k] ||= fetch(`assets/models/personaggi/${k}.glb${V}`).then((r) => { if (!r.ok) throw new Error(`${k}: ${r.status}`); return r.arrayBuffer(); }).then((b) => L.parseAsync(b, '')).then(async (f) => {
    const p = grab(f); await inGpu([...Object.values(p.maps), ...p.geos]); p.n = 0; p.k = k; if (braccia) soloBraccia(p); else p.lod = [0, 1, 2].map((i) => p.by[`corpo_${i}`]); figure[k].p = p; return p;
  }).catch((e) => { delete figure[k]; throw e; });
};
export function lasciaPersona(p) {
  if (p.n > 0 || !figure[p.k] || figure[p.k].p !== p) return; delete figure[p.k]; for (const g of p.geos) g.dispose();
  for (const t of Object.values(p.maps)) if (t) { t.dispose(); if (t.image && t.image.close) t.image.close(); }
}

// Armi viste da vicino: dodici modelli con le loro texture sono troppi da tenere aperti su un telefono. I file si scaricano in sottofondo,
// il modello si apre quando l'arma va in mano e si chiude quando non serve piu'.
const bytes = {}, open = {};
export const fetchWeapon = (k) => bytes[k] ||= fetch(`assets/models/${k}.glb${V}`).then((r) => { if (!r.ok) throw new Error(`${k}: ${r.status}`); return r.arrayBuffer(); }).catch((e) => { delete bytes[k]; throw e; });
export async function fetchAll() { for (const k of WK) await fetchWeapon(k).catch(() => {}); }
export const loadWeapon = (k) => open[k] ||= fetchWeapon(k).then((b) => L.parseAsync(b, '')).then(async (f) => {
  const o = { parts: [], sock: {} };
  for (const n of f.scene.children) {
    const c = n.isMesh ? [n] : n.children.filter((q) => q.isMesh);
    if (!n.isMesh && !c.length) { o.sock[n.name] = n.position.clone(); continue; }
    for (const q of c.length ? c : [n]) o.parts.push({ name: n.name.replace(/_\d+$/, ''), geo: q.geometry, pos: n.position.clone(), perno: n.userData.perno ? new THREE.Vector3().fromArray(n.userData.perno) : n.position.clone(), scale: n.scale.clone(), mat: q.material.name === 'glass' ? null : maps(q.material) });
  }
  await inGpu(o.parts.flatMap((p) => p.mat ? [p.geo, ...Object.values(p.mat)] : [p.geo]).filter((t, i, l) => l.indexOf(t) === i)); return M.w[k] = o;
}).catch((e) => { delete open[k]; throw e; });
export function closeWeapon(k) {
  const o = M.w[k]; if (!o) return; delete M.w[k]; delete open[k]; const T = new Set(); for (const p of o.parts) { p.geo.dispose(); if (p.mat) for (const t of Object.values(p.mat)) if (t) T.add(t); }
  for (const t of T) { t.dispose(); if (t.image && t.image.close) t.image.close(); } for (const g of Object.values(o.mats || {})) for (const m of Object.values(g)) m.dispose();
}

// arma completa (prima persona): gruppo con le parti mobili raggiungibili per nome
export function weaponMesh(k, fp) {
  const d = M.w[k], g = new THREE.Group(); g.userData = { k, sock: d.sock, part: {} };
  d.mats ||= {}; const key = fp ? 'fp' : 'w';
  const mats = d.mats[key] ||= { body: litMaterial({ ...d.parts.find((p) => p.mat).mat, fp }), glass: litMaterial({ glass: true, fp, roughness: .05 }) };
  for (const p of d.parts) {
    const h = g.userData.part[p.name] ||= g.add(new THREE.Group()).children[g.children.length - 1];
    if (!h.userData.home) { h.position.copy(p.perno); h.userData.home = p.perno.clone(); h.userData.mid = p.pos.clone(); h.name = p.name; } // home: il perno; mid: il centro del pezzo, dove lo si afferra
    const m = new THREE.Mesh(p.geo, p.mat ? mats.body : mats.glass); m.scale.copy(p.scale); m.position.subVectors(p.pos, p.perno); if (!p.mat) m.renderOrder = 3; h.add(m);
  }
  g.userData.mats = mats;
  return g;
}
const tpm = {};
export function tpWeapon(k, mat, v = 'serie') {
  let q = mat || tpm[v]; if (!q) { q = tpm[v] = litMaterial({ vertexColors: true, roughness: .5, metalness: .35 }); vernice(q, v); }
  const d = M.tp[k], m = new THREE.Mesh(d.geo, q);
  m.position.copy(d.pos); m.scale.copy(d.scale); const g = new THREE.Group(); g.add(m); g.userData = { k, sock: d.sock }; return g;
}
