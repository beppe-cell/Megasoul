// Le comparse della prova generale (js/scalda.js): un esemplare di ogni cosa che in partita compare all'improvviso. Restano da parte per sempre,
// perche' three.js butta uno shader quando nessun materiale lo usa piu'.
import * as THREE from 'three';
import { M, tpWeapon } from './models.js';
import { litMaterial } from './gfx.js';
import { WK } from './weapons.js';
import { makeChute, makePlane } from './fx.js';
import { Effetto } from './emote.js';
import { VELE } from './skin.js';

export function comparse(scene, vm, fx, world) {
  const g = new THREE.Group(), f = new THREE.Group(), so = M.soldier.maps, br = M.arms.maps, tri = new THREE.BufferGeometry(); scene.add(g); vm.scene.add(f);
  for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 4]]) tri.setAttribute(k, new THREE.BufferAttribute(new Float32Array(3 * n), n));
  const osso = new THREE.Bone(), pelle = tri.clone(); pelle.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(12), 4)); pelle.setAttribute('skinWeight', new THREE.BufferAttribute(new Float32Array(12), 4));
  const pezzo = (p, o, ombra) => { const m = new THREE.Mesh(tri, litMaterial(o)); if (ombra) m.layers.enable(1); p.add(m); }, corpo = (p, o) => { const m = new THREE.SkinnedMesh(pelle, litMaterial(o)); m.bind(new THREE.Skeleton([osso], [new THREE.Matrix4()]), new THREE.Matrix4()); m.layers.enable(1); p.add(m); };
  // personaggi interi, accessori, armi in mano agli altri; poi braccia, armi e ciondolo in prima persona
  corpo(g, { ...so, tint: true }); corpo(g, { ...so, persona: true }); pezzo(g, { vertexColors: true, finitura: true }, true); pezzo(g, { vertexColors: true }, true);
  corpo(f, { ...br, tint: true, fp: true }); corpo(f, { ...br, persona: true, fp: true }); pezzo(f, { ...br, fp: true }); pezzo(f, { glass: true, fp: true }); pezzo(f, { vertexColors: true, finitura: true, fp: true });
  g.add(makeChute(Object.values(VELE)[0]), makePlane()); const e = new THREE.Group(); g.add(e); new Effetto('aura', e); new Effetto('alone', e);
  for (const m of world.cose.mat) g.add(new THREE.Mesh(tri, m)); world.cose.avvia();
  for (const k of WK) { const w = tpWeapon(k); g.add(w); } fx.granate([], 0); fx.scorta();
  return () => { g.removeFromParent(); f.removeFromParent(); };
}
