// Modelli: soldato, braccia, armi. Materiali propri al posto di quelli del file.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/meshopt_decoder.js';
import { litMaterial } from './gfx.js';
import { WK } from './weapons.js';
import { parseAnim } from './pose.js';

const V = window.ASSET_V || '';
export const M = { w: {}, tp: {}, grips: null, soldier: null, arms: null, anim: null };
// aspetti del soldato: quali pezzi si montano sul corpo
export const LOOKS = [['corpo', 'head', 'goggles', 'lens', 'helmet', 'zaino'], ['corpo', 'viso', 'glasses', 'helmet'], ['corpo', 'barba', 'glasses', 'cap', 'cuffie', 'scarf', 'zaino'], ['corpo', 'occhi', 'gaiter', 'beanie', 'cuffie']];

export async function loadModels(progress) {
  const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder);
  const get = async (n) => { const b = await (await fetch(`assets/models/${n}.glb${V}`)).arrayBuffer(); progress(b.byteLength); return L.parseAsync(b, ''); };
  const [grips, anim, sol, arms, tp, ...ws] = await Promise.all([fetch(`assets/models/grips.json${V}`).then((r) => r.json()), fetch(`assets/models/anim.bin${V}`).then((r) => r.arrayBuffer()).then((b) => { progress(b.byteLength); return b; }), get('soldier'), get('arms'), get('tp'), ...WK.map(get)]);
  M.grips = grips; M.anim = parseAnim(anim);
  const maps = (m) => { for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) { t.anisotropy = 4; } return { map: m.map, normalMap: m.normalMap, orm: m.roughnessMap }; };
  WK.forEach((k, i) => {
    const o = { parts: [], sock: {} };
    for (const n of ws[i].scene.children) {
      const c = n.isMesh ? [n] : n.children.filter((q) => q.isMesh);
      if (!n.isMesh && !c.length) { o.sock[n.name] = n.position.clone(); continue; }
      for (const q of c.length ? c : [n]) o.parts.push({ name: n.name.replace(/_\d+$/, ''), geo: q.geometry, pos: n.position.clone(), scale: n.scale.clone(), mat: q.material.name === 'glass' ? null : maps(q.material) });
    }
    M.w[k] = o;
  });
  for (const g of tp.scene.children) {
    const o = { sock: {} };
    for (const n of g.children) if (n.isMesh) { o.geo = n.geometry; o.pos = n.position.clone(); o.scale = n.scale.clone(); } else o.sock[n.name.replace(/_\d+$/, '')] = n.position.clone();
    M.tp[g.name] = o;
  }
  const grab = (g) => {
    const s = [], names = []; let sk = null;
    g.scene.traverse((n) => { if (n.isSkinnedMesh) { s.push(n); sk = n.skeleton; } });
    s.sort((a, b) => b.geometry.index.count - a.geometry.index.count);
    const pos = {}; g.scene.updateMatrixWorld(true);
    sk.bones.forEach((b) => { names.push(b.name); pos[b.name] = new THREE.Vector3().setFromMatrixPosition(b.matrixWorld); });
    const par = {}; sk.bones.forEach((b) => { par[b.name] = b.parent && b.parent.isBone ? b.parent.name : null; });
    return { geos: s.map((q) => q.geometry), by: Object.fromEntries(s.map((q) => [q.name, q.geometry])), names, pos, par, inv: sk.boneInverses, maps: maps(s[0].material) };
  };
  M.soldier = grab(sol); M.arms = grab(arms);
  M.soldier.looks = LOOKS.map((l) => [0, 1, 2].map((i) => join(l.map((n) => M.soldier.by[`${n}_${i}`])))); M.soldier.by = M.soldier.geos = null;
  // braccia in prima persona: cio' che pesa su tronco e clavicola segue il braccio del suo lato
  const a = M.arms, si = a.geos[0].attributes.skinIndex, p = a.geos[0].attributes.position, ix = (n) => a.names.indexOf(n), ok = new Set(a.names.filter((n) => /^(arm|shl|elb|fore|hand|thb|idx|mid|rng|pin)/.test(n)).map(ix));
  for (let i = 0; i < si.count; i++) for (let k = 0; k < 4; k++) if (!ok.has(si.getComponent(i, k))) si.setComponent(i, k, ix(p.getX(i) > 0 ? 'armTR' : 'armTL'));
  return M;
}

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

// arma completa (prima persona): gruppo con le parti mobili raggiungibili per nome
export function weaponMesh(k, fp) {
  const d = M.w[k], g = new THREE.Group(); g.userData = { k, sock: d.sock, part: {} };
  d.mats ||= {}; const key = fp ? 'fp' : 'w';
  const mats = d.mats[key] ||= { body: litMaterial({ ...d.parts.find((p) => p.mat).mat, fp }), glass: litMaterial({ glass: true, fp, roughness: .05 }) };
  for (const p of d.parts) {
    const h = g.userData.part[p.name] ||= g.add(new THREE.Group()).children[g.children.length - 1];
    if (!h.userData.home) { h.position.copy(p.pos); h.userData.home = p.pos.clone(); h.name = p.name; }
    const m = new THREE.Mesh(p.geo, p.mat ? mats.body : mats.glass); m.scale.copy(p.scale); if (!p.mat) m.renderOrder = 3; h.add(m);
  }
  g.userData.mats = mats;
  return g;
}
let tpm = null;
export function tpWeapon(k, mat) {
  const d = M.tp[k], m = new THREE.Mesh(d.geo, mat || (tpm ||= litMaterial({ vertexColors: true, roughness: .5, metalness: .35 })));
  m.position.copy(d.pos); m.scale.copy(d.scale); const g = new THREE.Group(); g.add(m); g.userData = { k, sock: d.sock }; return g;
}
