// Fly Killer: sparatutto per telefono (web app, nessuno store).
// Una casa su due piani dove si nascondono delle mosche: si posano su qualsiasi superficie
// (pavimento, muri, soffitto, vetri, mobili) e ogni 30 secondi ogni coppia ne fa nascere un'altra. Comandi da sparatutto per telefono,
// semplificati: joystick a sinistra per camminare, trascina a destra per mirare, tasto di fuoco.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';
import { N8AOPass } from 'n8ao';
import { makeArms, handFrame } from './viewmodel.js';

const $ = (s) => document.querySelector(s);
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const D2R = THREE.MathUtils.degToRad;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);

// ---------- impostazioni (solo comodità del singolo giocatore) ----------
const store = { // prefisso 'intrusi.' (vecchio nome del gioco): tiene monete e record già salvati
  get(k, d) { try { const v = localStorage.getItem('intrusi.' + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('intrusi.' + k, JSON.stringify(v)); } catch { /* niente */ } },
};
const settings = Object.assign({ control: 'touch' }, store.get('settings', {}));
if (settings.control !== 'gyro' && settings.control !== 'touch') settings.control = 'touch';
if (!settings.stick) { settings.control = 'touch'; settings.stick = 1; } // nuovi comandi: si parte col dito
if (settings.gfx !== 'low') settings.gfx = 'high';
const FORCE_HQ = /[?&]hq\b/.test(location.search); // prove: grafica alta senza controllo della fluidità
const saveSettings = () => store.set('settings', settings);

// ---------- motore ----------
const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' }); // trasparente nel menu: sotto c'è l'immagine
const dpr = () => Math.min(window.devicePixelRatio || 1, settings.gfx === 'high' ? 1.5 : 2); // in alta i passaggi costano: un po' meno pixel
renderer.setPixelRatio(dpr());
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.autoClear = false; // si disegna prima la casa, poi l'arma sopra
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x15101c);
const camera = new THREE.PerspectiveCamera(70, 1, 0.03, 40);
const EYE = 1.6; // altezza degli occhi del giocatore; si parte dal centro del soggiorno
camera.position.set(0, EYE, 0);

// ---------- texture disegnate al volo ----------
function canvasTex(w, h, draw, repeat = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true });
  draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = ANISO;
  return t;
}
function grain(g, w, h, amt) {
  const img = g.getImageData(0, 0, w, h), d = img.data;
  for (let i = 0; i < d.length; i += 4) { const n = (Math.random() - 0.5) * amt; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  g.putImageData(img, 0, 0);
}
function radialTexture(stops) {
  return canvasTex(128, 128, (g) => {
    const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    for (const [o, col] of stops) gr.addColorStop(o, col);
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  }, false);
}
const T = {
  shadow: radialTexture([[0, 'rgba(0,0,0,0.6)'], [0.45, 'rgba(0,0,0,0.32)'], [1, 'rgba(0,0,0,0)']]),
  scorch: radialTexture([[0, 'rgba(12,8,6,0.9)'], [0.3, 'rgba(30,20,16,0.55)'], [1, 'rgba(0,0,0,0)']]),
  splat: radialTexture([[0, 'rgba(70,90,20,0.9)'], [0.35, 'rgba(50,70,15,0.7)'], [0.6, 'rgba(35,45,10,0.35)'], [1, 'rgba(0,0,0,0)']]),
  glow: radialTexture([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,0.7)'], [1, 'rgba(255,255,255,0)']]),
};
const std = (o) => new THREE.MeshStandardMaterial(o);

// ---------- la casa ----------
// Modello "Duplex" di SrMonteiro (sketchfab.com/crispimrafael), licenza CC-BY 4.0.
// Luci e ombre sono già dipinte nella texture: si disegna senza illuminazione.
// Il giocatore parte dal centro del soggiorno a doppia altezza, davanti alla vetrata.
const ORIGIN = V(32.85, 0, -17.1); // punto del modello (metri) dove sta il giocatore
const H = (x, y, z) => V(x - ORIGIN.x, y, z - ORIGIN.z); // coordinate del modello -> mondo
const world = new THREE.Group(); scene.add(world);
const solids = []; // superfici su cui le mosche si posano e che fermano i colpi (una sola mesh con BVH)
let collider = null, flyGltf = null;
// La porta di legno sulla parete ovest del soggiorno (coordinate del modello): dietro c'è la stanza "Cozy Room".
// x = faccia verso il soggiorno, hx = faccia verso la stanza (asse dei cardini), cardini a z1, maniglia verso z0.
const DOOR = { x: 27.0819, hx: 27.0419, z0: -14.372, z1: -13.592, y1: 2.092, t: 0.04, open: D2R(88) };
let door = null, room = null, roomLamp = null;
// Stanza "Cozy Room" (modello dato dall'utente, convertito in cozyroom.glb con le sue texture): metri, origine al
// centro della porta sul pavimento, +z dentro la stanza. Va dietro la porta; la porta esce dalla mesh della casa
// (i suoi triangoli) e gira sui cardini verso la stanza. Restituisce le mesh ferme da mettere nel BVH.
function buildRoom(house, meshes, scene) {
  const pivot = new THREE.Group(); pivot.position.set(DOOR.hx, 0, DOOR.z1); house.add(pivot);
  const toPivot = new THREE.Matrix4().makeTranslation(-DOOR.hx, 0, -DOOR.z1), a = V(), doorMeshes = [];
  const getC = ['getX', 'getY', 'getZ', 'getW'];
  for (const o of meshes) { // il pannello della porta: tutti e tre i vertici sulla sua faccia, pavimento escluso
    if (!o.material.isMeshBasicMaterial) continue;
    const g = o.geometry, pos = g.attributes.position, idx = g.index ? g.index.array : null, n = idx ? idx.length : pos.count;
    const at = (i) => {
      a.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      return a.x > 26.99 && a.x < DOOR.x + 0.0006 && a.z > DOOR.z0 - 0.002 && a.z < DOOR.z1 + 0.002 && a.y > -0.01 && a.y < DOOR.y1 + 0.002 ? a.y : null;
    };
    const keep = [], cut = [];
    for (let t = 0; t < n; t += 3) {
      const ids = idx ? [idx[t], idx[t + 1], idx[t + 2]] : [t, t + 1, t + 2], ys = ids.map(at);
      (ys.every((y) => y !== null) && ys.some((y) => y > 0.01) ? cut : keep).push(...ids);
    }
    if (!cut.length) continue;
    g.setIndex(keep);
    const dg = new THREE.BufferGeometry();
    for (const [k, attr] of Object.entries(g.attributes)) {
      const s = attr.itemSize, out = new Float32Array(cut.length * s);
      cut.forEach((i, j) => { for (let c = 0; c < s; c++) out[j * s + c] = attr[getC[c]](i); });
      dg.setAttribute(k, new THREE.BufferAttribute(out, s));
    }
    dg.applyMatrix4(toPivot.clone().multiply(o.matrixWorld));
    const dm = new THREE.Mesh(dg, o.material); doorMeshes.push(dm); pivot.add(dm);
  }
  const mat = {}; scene.traverse((o) => { if (o.isMesh) { mat[o.material.name] = o.material; for (const k of ['map', 'alphaMap']) if (o.material[k]) o.material[k].anisotropy = ANISO; } });
  const wood = mat['M_wood_closet_&_bad_table'], wall = mat.M_wall_ceiling, w = DOOR.z1 - DOOR.z0;
  // lato stanza del pannello: legno dell'armadio; la faccia verso il soggiorno è quella della casa
  const panel = new THREE.Mesh(new THREE.BoxGeometry(DOOR.t, DOOR.y1, w), [new THREE.MeshBasicMaterial({ visible: false }), wood, wood, wood, wood, wood]);
  panel.position.set(DOOR.t / 2, DOOR.y1 / 2, -w / 2); pivot.add(panel); doorMeshes.push(panel);
  const knob = scene.getObjectByName('knob'); // pomello lato stanza, girato verso la stanza (-x della casa)
  knob.geometry.computeBoundingBox(); const kb = knob.geometry.boundingBox;
  knob.geometry.translate(-(kb.min.x + kb.max.x) / 2, -(kb.min.y + kb.max.y) / 2, 0.009); // 0.009: faccia della vecchia porta
  knob.position.set(0, 1.095, DOOR.z0 + 0.102 - DOOR.z1); knob.rotation.set(0, -Math.PI / 2, 0); pivot.add(knob);
  for (const m of doorMeshes) { m.userData.door = true; solids.push(m); }
  door = { pivot, a: 0, open: false, moving: 0 };
  // la stanza: la parete della porta (con il vano della porta di casa) e gli sguanci li fa il gioco
  room = scene; room.position.set(26.9, 0, (DOOR.z0 + DOOR.z1) / 2); room.rotation.y = -Math.PI / 2;
  const hw = w / 2, d = 26.9 - DOOR.x; // d: spessore del muro fino alla faccia della porta di casa
  const shape = new THREE.Shape([[-0.801, 0], [-hw, 0], [-hw, DOOR.y1], [hw, DOOR.y1], [hw, 0], [3.694, 0], [3.694, 2.56], [-0.801, 2.56]].map(([x, y]) => new THREE.Vector2(x, y)));
  const wallGeo = mergeGeometries([
    new THREE.ShapeGeometry(shape),
    new THREE.PlaneGeometry(-d, DOOR.y1).rotateY(Math.PI / 2).translate(-hw, DOOR.y1 / 2, d / 2),
    new THREE.PlaneGeometry(-d, DOOR.y1).rotateY(-Math.PI / 2).translate(hw, DOOR.y1 / 2, d / 2),
    new THREE.PlaneGeometry(w, -d).rotateX(Math.PI / 2).translate(0, DOOR.y1, d / 2),
  ]);
  const doorWall = new THREE.Mesh(wallGeo, wall);
  const sill = new THREE.Mesh(new THREE.PlaneGeometry(w, -d).rotateX(-Math.PI / 2).translate(0, 0.001, d / 2), mat.M_floor_flat || wall);
  room.add(doorWall, sill);
  house.add(room);
  // luce della stanza (fuori dal gruppo: spegnere il gruppo non deve cambiare il numero di luci)
  roomLamp = new THREE.PointLight(0xffe2b8, 0, 8, 1.6); roomLamp.position.set(26.9 - 2.45, 2.35, (DOOR.z0 + DOOR.z1) / 2 + 1.45); house.add(roomLamp);
  room.visible = false;
  const still = []; room.traverse((o) => { if (o.isMesh) still.push(o); });
  return still;
}
{
  const btn = $('#startBtn'), lbl = btn.querySelector('.lbl-btn'), label = lbl.textContent;
  btn.disabled = true; lbl.textContent = 'Carico la casa…';
  const loader = new GLTFLoader();
  const texLoader = new THREE.TextureLoader();
  const [gltf, fly, roomGltf, panoTex, grassTex] = await Promise.all([
    ...['assets/maps/duplex.glb', 'assets/enemies/housefly.glb', 'assets/maps/cozyroom.glb'].map((u) => loader.loadAsync(u).catch(() => null)),
    ...['assets/env/panorama.jpg', 'assets/env/grass.jpg'].map((u) => texLoader.loadAsync(u).catch(() => null)),
  ]);
  if (!gltf || !fly || !roomGltf || !panoTex || !grassTex) {
    btn.disabled = false; lbl.textContent = 'Riprova';
    btn.addEventListener('click', () => location.reload());
    throw new Error('modelli 3D non caricati');
  }
  flyGltf = fly; T.pano = panoTex; T.grass = grassTex;
  btn.disabled = false; lbl.textContent = label;
  const house = gltf.scene;
  house.updateMatrixWorld(true);
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x9fb6c4, metalness: 0, roughness: 0.05, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 1.4 });
  const meshes = [];
  house.traverse((o) => {
    if (!o.isMesh) return;
    meshes.push(o);
    if (o.material.emissiveMap) { // muri, pavimenti, mobili: la texture contiene già la luce
      const map = o.material.emissiveMap; map.anisotropy = ANISO;
      o.material = new THREE.MeshBasicMaterial({ map, side: o.material.side, toneMapped: false }); // il modello ha facce visibili dai due lati
      return;
    }
    o.material = glass; o.renderOrder = 2;
  });
  const roomSolids = buildRoom(house, meshes, roomGltf.scene);
  house.position.set(-ORIGIN.x, 0, -ORIGIN.z);
  world.add(house); house.updateMatrixWorld(true);
  // tutte le superfici in un'unica mesh invisibile con BVH: atterraggi, colpi e urti costano poco
  // (la porta no: si muove, ha le sue mesh tra i solidi)
  const geos = meshes.concat(roomSolids).map((o) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', o.geometry.attributes.position.clone());
    if (o.geometry.index) g.setIndex(o.geometry.index.clone());
    return g.applyMatrix4(o.matrixWorld);
  });
  const cg = mergeGeometries(geos.map((g) => (g.index ? g : g.setIndex([...Array(g.attributes.position.count).keys()]))));
  cg.boundsTree = new MeshBVH(cg);
  collider = new THREE.Mesh(cg, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  collider.raycast = acceleratedRaycast;
  solids.push(collider);
}
{ // fuori: foto panoramica (generata con Gemini) su un cilindro, e prato in 3D fino al cilindro
  // La foto copre mezzo giro e si ripete specchiata (i suoi bordi non combaciano); il cilindro è alto
  // quanto serve a non deformarla. Il prato 3D copre la parte bassa: si vedono siepi, alberi e cielo.
  const R = 30, img = T.pano.image, H = Math.PI * R * img.height / img.width;
  const HORIZON = 0.47; // altezza dell'orizzonte nella foto, dall'alto
  for (const t of [T.pano, T.grass]) { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = ANISO; }
  T.pano.wrapS = THREE.MirroredRepeatWrapping; T.pano.repeat.x = 2;
  T.grass.wrapS = T.grass.wrapT = THREE.RepeatWrapping;
  const pano = new THREE.Mesh(new THREE.CylinderGeometry(R, R, H, 96, 1, true),
    new THREE.MeshBasicMaterial({ map: T.pano, side: THREE.BackSide, toneMapped: false }));
  pano.position.y = EYE + HORIZON * H - H / 2; // orizzonte della foto all'altezza degli occhi
  pano.rotation.y = Math.PI / 2; // il centro della foto davanti alla vetrata
  // anello e non disco: un vertice proprio sotto il giocatore rovina la profondità su alcune schede grafiche;
  // il buco (1,5 m) resta sotto il pavimento di casa, fuori dalla vetrata c'è già prato
  const lawn = new THREE.Mesh(new THREE.RingGeometry(1.5, 30, 64, 12).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: T.grass, toneMapped: false }));
  T.grass.repeat.set(30, 30); // un quadro d'erba ogni 2 m
  lawn.position.y = -0.04;
  world.add(pano, lawn);
  scene.background = new THREE.Color(0x83acd7); // il cielo in cima alla foto
}

// luci solo per mosche, arma ed effetti (la casa è già illuminata nella texture)
const hemi = new THREE.HemisphereLight(0xf4f1ea, 0xc9b9a3, 1.1);
const sun = new THREE.DirectionalLight(0xfff1dc, 1.6); // entra dalla vetrata, come nella texture
sun.position.copy(H(37, 7, -22)); sun.target.position.set(0, 0.5, 0);
world.add(hemi, sun, sun.target);
// luce riflessa: la casa stessa, fotografata una volta all'altezza degli occhi
world.position.y = -EYE; world.updateMatrixWorld(true);
{
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(scene, 0.04).texture;
  pmrem.dispose();
}
world.position.y = 0; world.updateMatrixWorld(true);
// ---------- arma in prima persona ----------
// Scena a parte disegnata sopra la casa (non entra nei muri), con le stesse luci e riflessi.
const gunScene = new THREE.Scene();
gunScene.environment = scene.environment;
const gunCam = new THREE.PerspectiveCamera(60, 1, 0.01, 5);
const viewRoot = new THREE.Group(); // segue la testa del giocatore
const gunPivot = new THREE.Group(); // posa a riposo + rinculo + ricarica + oscillazione
viewRoot.add(gunPivot); gunScene.add(viewRoot);
gunScene.add(hemi.clone());
{
  const d = sun.clone(); d.target = new THREE.Object3D(); d.target.position.copy(sun.target.position);
  gunScene.add(d, d.target);
}
const MUZZLE = V(0, 0.079, -0.165); // bocca della canna nel modello (metri, origine sull'impugnatura)
const flashTex = canvasTex(128, 128, (g) => { // fiammata a stella
  g.translate(64, 64); g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 7; i++) {
    g.rotate(Math.PI * 2 / 7 + rand(-0.2, 0.2));
    const l = rand(40, 62), gr = g.createLinearGradient(0, 0, l, 0);
    gr.addColorStop(0, 'rgba(255,230,170,0.9)'); gr.addColorStop(1, 'rgba(255,140,40,0)');
    g.fillStyle = gr; g.beginPath(); g.moveTo(0, -7); g.lineTo(l, 0); g.lineTo(0, 7); g.fill();
  }
  const c = g.createRadialGradient(0, 0, 0, 0, 0, 34);
  c.addColorStop(0, 'rgba(255,255,240,1)'); c.addColorStop(0.4, 'rgba(255,200,110,0.8)'); c.addColorStop(1, 'rgba(255,120,30,0)');
  g.fillStyle = c; g.beginPath(); g.arc(0, 0, 34, 0, 7); g.fill();
}, false);
const muzzleFlash = new THREE.Sprite(new THREE.SpriteMaterial({ map: flashTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
muzzleFlash.position.copy(MUZZLE).add(V(0, 0, -0.03)); muzzleFlash.scale.setScalar(0.055); muzzleFlash.visible = false; gunPivot.add(muzzleFlash);
const gunFlashLight = new THREE.PointLight(0xffb060, 0, 1, 2); gunFlashLight.position.copy(MUZZLE); gunPivot.add(gunFlashLight);
const shotLight = new THREE.PointLight(0xffb060, 0, 6, 2); scene.add(shotLight); // il lampo illumina mosche ed effetti
let gunModel = null, svgGun = false, arms = null;
new GLTFLoader().load('assets/weapons/m9.glb', (g) => {
  gunModel = g.scene;
  gunPivot.add(gunModel);
  new GLTFLoader().load('assets/weapons/arms.glb', (a) => { // senza braccia resta la sola pistola
    arms = makeArms(a); viewRoot.add(arms.root); placeArms();
  });
}, undefined, () => { svgGun = true; $('#gun').hidden = false; }); // senza modello resta la pistola disegnata
// Posa dell'arma rispetto all'occhio (metri, gradi; origine della pistola sull'impugnatura).
// hip: a riposo in basso a destra, dito lungo il carrello; aim: mirini al centro, dito sul grilletto.
// Le mani sono agganciate alla pistola (coordinate della pistola) e le braccia seguono con l'IK.
const VM = {
  fov: 46, // campo visivo dell'arma sul lato corto dello schermo
  aimZoom: 0.85, // in mira l'arma si avvicina un po' (campo visivo dell'arma × zoom)
  hipNdc: [0.42, -0.45], // dove sta l'impugnatura a riposo sullo schermo (-1..1): ottica decentrata, non posa forzata
  hip: { p: [0.06, -0.14, -0.46], r: [-3, 24, 18] }, // braccia quasi distese, polsi dritti, canna verso il mirino
  aim: { p: [0, -0.093, -0.479], r: [0, 0, 0] }, // braccia distese ma il polso arriva sempre al bersaglio
  reload: { p: [-0.02, 0.02, 0.02], r: [10, 8, 26] }, // in più sulla posa hip, a metà ricarica
  // mani nel riferimento della pistola (presa calcolata con i campi di distanza di pistola e mano destra:
  // nessun vertice dentro); spalle fuori schermo scelte perché i polsi restino anatomici e le mani arrivino
  R: { w: [0.01671, 0.00632, 0.11311], e: [9.273, -6.409, 18.951], sh: [0.15, -0.14, 0.14], pole: [0.4, -0.6, 0] },
  L: { w: [-0.09106, -0.00804, 0.05769], e: [10.347, -38.327, 9.708], sh: [-0.15, -0.14, 0.1], pole: [-0.4, -0.6, 0] },
  Lout: [-0.06, -0.04, 0], // ricarica: la sinistra apre le dita e scivola fuori a sinistra prima di scendere
  Ldown: { w: [-0.14, -0.36, -0.2], n: [0.81, -0.5, 0.3], f: [0.48, 0.3, -0.82] }, // fuori schermo: prende il caricatore nuovo
};
const GRIP = { // dita: [metacarpo, prossimale, media, distale] di mignolo, anulare, medio, indice (gradi), chiuse fino al contatto
  // destra: presa alta, medio sotto il ponticello, pollice alto sul fianco sinistro; indice lungo il fusto a riposo
  R: { f: [[0, 22.8, 26.22, 18.24], [0, 38.6, 44.39, 33.44], [0, 38.6, 44.39, 71.84], [0, 7.75, 8, 0.75]], spread: [0, 0, 0, 3], thumb: [0.659, 0, 0], thumbBend: [0, 0, -15.78], thumbTwist: [0, 0, 0] },
  Rtrig: [0, 13.75, 20, 17.25, -4.5], // indice sul grilletto (+ apertura)
  // sinistra: tallone del palmo sul pannello sinistro, dita attorno alle dita destre, pollice in avanti sotto il destro
  L: { f: [[0, 6, 6.9, 75], [0, 24.8, 28.52, 19.84], [0, 26.2, 30.13, 40.48], [0, 17.2, 100, 75]], spread: [0, 0, 0, -30], thumb: [0.019, 0, 0], thumbBend: [-15, 6, 10.31], thumbTwist: [30, -3, 0] },
  Lcup: { f: [[0, 25, 30, 15], [0, 25, 30, 15], [0, 25, 30, 15], [0, 20, 25, 15]], spread: [0, 0, 0, 0], thumb: [0.2, 0, 0], thumbBend: [0, 0, 0], thumbTwist: [0, 0, 0] },
};
GRIP.Lrel = { ...GRIP.L, f: [[0, 5, 5, 5], [0, 5, 5, 5], [0, 5, 5, 5], GRIP.L.f[3]] }; // dita aperte, indice ancora piegato sotto il ponticello
const vmQ = (s, g) => { // orientamento della mano dal palmo/dita o da angoli
  if (!g.e) return handFrame(s, g.n, g.f);
  const E = new THREE.Euler(...g.e.map(D2R), 'YXZ');
  return handFrame(s, V(s === 'R' ? -1 : 1, 0, 0).applyEuler(E).toArray(), V(0, 0, -1).applyEuler(E).toArray());
};
const qHandR = vmQ('R', VM.R), qHandL = vmQ('L', VM.L), qDownL = vmQ('L', VM.Ldown);
const qHip = new THREE.Quaternion().setFromEuler(new THREE.Euler(...VM.hip.r.map(D2R))), qAim = new THREE.Quaternion();
const lens = { x: 0, y: 0, k: -1 };
function placeGun() { // stesso campo visivo dell'arma sul lato corto, in verticale e in orizzontale
  gunCam.aspect = camera.aspect;
  const t = Math.tan(D2R(VM.fov) / 2);
  gunCam.fov = gunFov0 = THREE.MathUtils.radToDeg(2 * Math.atan(camera.aspect >= 1 ? t : t / camera.aspect));
  gunCam.updateProjectionMatrix(); gunZoom = 1;
  // spostamento dell'ottica che porta l'arma a riposo nel punto voluto dello schermo
  const ty = Math.tan(D2R(gunCam.fov) / 2), tx = ty * gunCam.aspect, z = -VM.hip.p[2];
  lens.x = VM.hipNdc[0] - VM.hip.p[0] / (tx * z); lens.y = VM.hipNdc[1] - VM.hip.p[1] / (ty * z); lens.k = -1;
}
let gunFov0 = 46, gunZoom = 1;
function lensShift(k) {
  const z = 1 + (VM.aimZoom - 1) * (1 - k); // zoom in mira
  if (Math.abs(z - gunZoom) > 1e-3) { gunZoom = z; gunCam.fov = gunFov0 * z; gunCam.updateProjectionMatrix(); lens.k = -1; }
  if (Math.abs(k - lens.k) < 1e-3) return;
  lens.k = k;
  const m = gunCam.projectionMatrix.elements;
  m[8] = -lens.x * k; m[9] = -lens.y * k;
  gunCam.projectionMatrixInverse.copy(gunCam.projectionMatrix).invert();
}
function placeArms() { // spalle dietro e sotto l'occhio
  arms.root.position.set(0, 0, 0); arms.root.updateMatrixWorld(true);
  const mid = arms.arms.R.up.getWorldPosition(V()).add(arms.arms.L.up.getWorldPosition(V())).multiplyScalar(0.5);
  viewRoot.worldToLocal(mid);
  arms.root.position.fromArray(VM.R.sh).add(_gv.fromArray(VM.L.sh)).multiplyScalar(0.5).sub(mid);
}
let recoil = 0, swayY = 0, swayP = 0, bobT = 0, aimK = 0, aimHold = 0;
const prevQ = new THREE.Quaternion(), _dq = new THREE.Quaternion(), _de = new THREE.Euler(0, 0, 0, 'YXZ');
const _gq = new THREE.Quaternion(), _ge = new THREE.Euler(), _gp = V(), _gv = V();
const ease = (t) => t * t * (3 - 2 * t);
const mixF = (a, b, t) => a.map((v, i) => (Array.isArray(v) ? mixF(v, b[i], t) : v + (b[i] - v) * t));
function updateGun(dt) {
  if (dt > 0) { // ritardo dell'arma quando ti giri
    _dq.copy(prevQ).invert().multiply(camera.quaternion); _de.setFromQuaternion(_dq, 'YXZ');
    const k = 1 - Math.exp(-dt * 10);
    swayY += (clamp(_de.y / dt, -6, 6) - swayY) * k; swayP += (clamp(_de.x / dt, -6, 6) - swayP) * k;
  }
  prevQ.copy(camera.quaternion);
  recoil *= Math.exp(-dt * 12); bobT += dt;
  // in mira solo mentre spari (e un attimo dopo); durante la ricarica torna giù
  aimHold = Math.max(0, aimHold - dt);
  const want = reloading > 0 ? 0 : (firing || aimHold > 0 ? 1 : 0);
  aimK += (want - aimK) * (1 - Math.exp(-dt * (want > aimK ? 18 : 6)));
  const e = ease(clamp(aimK, 0, 1)), hipK = 1 - e;
  const ru = reloading > 0 ? 1 - reloading / 1.1 : 0, rl = reloading > 0 ? Math.sin(ru * Math.PI) : 0;
  const seat = ru > 0.62 && ru < 0.8 ? Math.sin((ru - 0.62) / 0.18 * Math.PI) : 0; // il caricatore entra: colpetto
  const wk = Math.min(1, player.speed / WALK) * (1 - 0.6 * e); // passo: l'arma dondola (meno in mira)
  lensShift(hipK);
  gunPivot.position.set(
    (VM.hip.p[0] + VM.reload.p[0] * rl) * hipK + VM.aim.p[0] * e + swayY * 0.004 + Math.sin(player.walk) * 0.006 * wk,
    (VM.hip.p[1] + VM.reload.p[1] * rl) * hipK + VM.aim.p[1] * e - swayP * 0.003 + Math.sin(bobT * 1.6) * 0.0015 * hipK - Math.abs(Math.cos(player.walk)) * 0.005 * wk + recoil * 0.008 + seat * 0.008,
    (VM.hip.p[2] + VM.reload.p[2] * rl) * hipK + VM.aim.p[2] * e + recoil * 0.03);
  _ge.set(D2R(VM.reload.r[0] * rl + recoil * 9 - swayP * 1.2 + seat * 4), D2R(VM.reload.r[1] * rl - swayY * 1.6), D2R(VM.reload.r[2] * rl));
  gunPivot.quaternion.copy(qHip).slerp(qAim, e).multiply(_gq.setFromEuler(_ge));
  viewRoot.position.copy(camera.position); viewRoot.quaternion.copy(camera.quaternion);
  gunCam.position.copy(camera.position); gunCam.quaternion.copy(camera.quaternion);
  const f = clamp(flashT / 0.05, 0, 1);
  muzzleFlash.visible = f > 0;
  gunFlashLight.intensity = f * 0.08; shotLight.intensity = f * 1.0;
  if (f > 0) shotLight.position.copy(gunPivot.localToWorld(_gp.copy(MUZZLE).add(_gv.set(0, 0.03, -0.15))));
  if (arms) poseArms(e, ru, f);
  const co = (1 - 0.7 * e).toFixed(2);
  if (ui.cross.style.opacity !== co) ui.cross.style.opacity = co; // in mira bastano i mirini
}
// mani: destra sull'impugnatura (indice sul grilletto in mira), sinistra di supporto;
// in ricarica la sinistra va sotto il caricatore, giù a prenderne un altro e torna
const _tR = V(), _tL = V(), _t2 = V(), _t3 = V(), _qR = new THREE.Quaternion(), _qL = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _pR = V(), _pL = V(), _sR = V(), _sL = V();
function poseArms(aim, ru, shot) {
  viewRoot.updateMatrixWorld(true);
  gunPivot.getWorldQuaternion(_q2);
  const tr = GRIP.Rtrig, idx = GRIP.R.f[3];
  const k = Math.max(aim, shot);
  const specR = { ...GRIP.R, f: GRIP.R.f.slice(0, 3).concat([idx.map((v, i) => v + (tr[i] - v) * k)]), spread: [0, 0, 0, GRIP.R.spread[3] + (tr[4] - GRIP.R.spread[3]) * k] };
  arms.curl(arms.arms.R, specR);
  gunPivot.localToWorld(_tR.fromArray(VM.R.w)); _qR.copy(_q2).multiply(qHandR);
  arms.solve(arms.arms.R, _tR, _qR, viewRoot.localToWorld(_pR.fromArray(VM.R.pole)), viewRoot.localToWorld(_sR.fromArray(VM.R.sh)));
  // sinistra in ricarica: apre le dita, scivola fuori a sinistra, scende fuori schermo e torna per la stessa strada
  gunPivot.localToWorld(_tL.fromArray(VM.L.w)); _qL.copy(_q2).multiply(qHandL);
  let away = 0;
  if (ru > 0) { const seg = (a, b) => ease(clamp((ru - a) / (b - a), 0, 1)); away = seg(0.04, 0.32) - seg(0.6, 0.86); }
  let specL = GRIP.L;
  if (away > 0) {
    const t1 = clamp(away / 0.35, 0, 1), t2 = clamp((away - 0.35) / 0.65, 0, 1);
    const a = t2 > 0 ? GRIP.Lrel : GRIP.L, b = t2 > 0 ? GRIP.Lcup : GRIP.Lrel, t = t2 > 0 ? t2 : clamp(t1 * 2, 0, 1);
    specL = { f: mixF(a.f, b.f, t), spread: mixF(a.spread, b.spread, t), thumb: mixF(a.thumb, b.thumb, t), thumbBend: mixF(a.thumbBend, b.thumbBend, t), thumbTwist: mixF(a.thumbTwist, b.thumbTwist, t) };
    gunPivot.localToWorld(_t2.fromArray(VM.L.w).add(_t3.fromArray(VM.Lout))); // fuori dalla presa
    if (t2 > 0) {
      _tL.copy(_t2).lerp(viewRoot.localToWorld(_t3.fromArray(VM.Ldown.w)), ease(t2));
      _qL.slerp(_q3.copy(viewRoot.quaternion).multiply(qDownL), ease(t2));
    } else _tL.lerp(_t2, ease(clamp((t1 - 0.4) / 0.6, 0, 1))); // parte mentre le dita finiscono di aprirsi: le nocche non toccano
  }
  arms.curl(arms.arms.L, specL);
  arms.solve(arms.arms.L, _tL, _qL, viewRoot.localToWorld(_pL.fromArray(VM.L.pole)), viewRoot.localToWorld(_sL.fromArray(VM.L.sh)));
}


// ---------- orientamento: giroscopio o dito ----------
let gyro = false, gyroQ = null;
const zee = V(0, 0, 1);
const eul = new THREE.Euler();
const qz = new THREE.Quaternion();
const qx = new THREE.Quaternion(-Math.SQRT1_2, 0, 0, Math.SQRT1_2); // -90° su X: telefono in piedi = sguardo orizzontale
function screenAngle() {
  const a = screen.orientation && typeof screen.orientation.angle === 'number' ? screen.orientation.angle : (window.orientation || 0);
  return D2R(a);
}
window.addEventListener('deviceorientation', (e) => {
  if (e.alpha == null || e.beta == null) return;
  gyro = true;
  const q = gyroQ || new THREE.Quaternion();
  eul.set(D2R(e.beta), D2R(e.alpha), -D2R(e.gamma), 'YXZ');
  q.setFromEuler(eul).multiply(qx).multiply(qz.setFromAxisAngle(zee, -screenAngle()));
  gyroQ = q;
});
const useGyro = () => settings.control === 'gyro' && gyro;
const fwdOf = (q) => V(0, 0, -1).applyQuaternion(q);
const yawOf = (q) => { const f = fwdOf(q); return Math.atan2(-f.x, -f.z); };
const viewYaw = () => yawOf(camera.quaternion);
let yawAdj = 0, needCenter = true, lookYaw = 0, lookPitch = 0, menuYaw = 0;
const smoothQ = new THREE.Quaternion(), qAdj = new THREE.Quaternion();
const lookEuler = new THREE.Euler(0, 0, 0, 'YXZ');
function updateView(dt) {
  if (state === 'menu') {
    menuYaw += dt * 0.07;
    camera.quaternion.setFromEuler(lookEuler.set(0.08 + Math.sin(menuYaw * 1.7) * 0.05, menuYaw, 0, 'YXZ'));
  } else if (useGyro() && gyroQ) {
    if (needCenter) { smoothQ.copy(gyroQ); yawAdj = -yawOf(gyroQ); needCenter = false; } // davanti = la finestra
    else smoothQ.slerp(gyroQ, 1 - Math.exp(-dt * 40));
    camera.quaternion.copy(qAdj.setFromAxisAngle(UP, yawAdj)).multiply(smoothQ);
  } else camera.quaternion.setFromEuler(lookEuler.set(lookPitch, lookYaw, 0, 'YXZ'));
  camera.updateMatrixWorld();
}
function setControl(v) { // cambia comando senza far saltare la vista
  const f = fwdOf(camera.quaternion);
  settings.control = v;
  if (v === 'touch') { lookYaw = Math.atan2(-f.x, -f.z); lookPitch = Math.asin(clamp(f.y, -1, 1)); }
  else if (gyroQ) { smoothQ.copy(gyroQ); yawAdj = Math.atan2(-f.x, -f.z) - yawOf(gyroQ); }
}
function recenter() { needCenter = true; lookYaw = 0; lookPitch = 0; }
async function askGyro() { // iOS chiede il permesso, e solo dentro un tocco
  if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
    try { await DeviceOrientationEvent.requestPermission(); } catch { /* negato: si usa il dito */ }
  }
}

// ---------- movimento: si cammina per la casa ----------
// Una capsula contro la stessa mesh con BVH di colpi e atterraggi; i gradini si salgono da soli.
const player = { pos: V(), v: V(), vy: 0, ground: true, walk: 0, speed: 0, eyeY: 0 };
const move = { x: 0, y: 0 }; // joystick, da -1 a 1 (y = avanti)
const keys = new Set();
const WALK = 2.3, PR = 0.25, STEP = 0.3; // velocità (m/s), raggio della capsula, gradino più alto
const capA = V(0, PR, 0), capB = V(0, 1.75 - PR, 0);
const _cap = new THREE.Line3(), _cbox = new THREE.Box3(), _tp = V(), _cp = V(), _dv = V(), _wv = V(), DOWN = V(0, -1, 0);
const downRay = new THREE.Raycaster(); downRay.firstHitOnly = true;
function resetPlayer() {
  player.pos.set(0, 0, 0); player.v.set(0, 0, 0); player.vy = 0; player.ground = true; player.speed = 0; player.eyeY = 0;
  move.x = move.y = 0; camera.position.set(0, EYE, 0);
}
function floorAt(x, y, z, reach) { // altezza del pavimento sotto il punto, o null
  downRay.set(_tp.set(x, y, z), DOWN); downRay.far = reach;
  const h = downRay.intersectObject(collider, false)[0];
  return h && Math.abs(h.face.normal.y) > 0.6 ? h.point.y : null;
}
// ---------- la porta della stanza ----------
// Il pannello per gli urti è il segmento a metà spessore, dai cardini alla maniglia (x, z del mondo).
const _dpt = V();
function doorDist(ang, p) { // distanza (orizzontale) di p dal pannello aperto di `ang`; il punto più vicino in _dpt
  const s = Math.sin(ang), c = Math.cos(ang), w = DOOR.z1 - DOOR.z0;
  const ax = DOOR.hx - ORIGIN.x + c * DOOR.t / 2, az = DOOR.z1 - ORIGIN.z - s * DOOR.t / 2, dx = -s * w, dz = -c * w;
  const u = clamp(((p.x - ax) * dx + (p.z - az) * dz) / (w * w), 0, 1);
  _dpt.set(ax + dx * u, 0, az + dz * u);
  return Math.hypot(p.x - _dpt.x, p.z - _dpt.z);
}
const DOOR_R = PR + DOOR.t / 2;
function pushFromDoor(p) { // il giocatore non passa attraverso il pannello
  const d = doorDist(door.a, p);
  if (d >= DOOR_R) return;
  if (d > 1e-4) { p.x = _dpt.x + (p.x - _dpt.x) / d * DOOR_R; p.z = _dpt.z + (p.z - _dpt.z) / d * DOOR_R; return; }
  p.x = _dpt.x + Math.cos(door.a) * DOOR_R; p.z = _dpt.z - Math.sin(door.a) * DOOR_R;
}
const doorCenter = () => V(DOOR.hx - ORIGIN.x - 0.1, 1.1, (DOOR.z0 + DOOR.z1) / 2 - ORIGIN.z);
function inRoom(p) { const x = p.x + ORIGIN.x, z = p.z + ORIGIN.z; return x < 26.92 && x > 21.9 && z > -14.85 && z < -10.2; }
function toggleDoor() {
  if (!door) return;
  door.open = !door.open; sfx.door(door.open);
  const hinge = V(DOOR.hx - ORIGIN.x, 0, DOOR.z1 - ORIGIN.z);
  for (const f of flies) { // mosche posate dove passa il pannello: volano via
    const p = f.g.position;
    if (f.state === 'landed' && p.x < hinge.x + 0.02 && p.y < DOOR.y1 + 0.1 && Math.hypot(p.x - hinge.x, p.z - hinge.z) < DOOR.z1 - DOOR.z0 + 0.15) takeOff(f);
  }
}
function updateDoor(dt) {
  const target = door.open ? DOOR.open : 0, step = 2.4 * dt;
  if (door.a !== target) {
    const next = door.a + clamp(target - door.a, -step, step);
    const pp = player.pos, now = doorDist(door.a, pp);
    if (!(doorDist(next, pp) < DOOR_R && doorDist(next, pp) < now)) { // il giocatore la ferma
      if (next === 0) sfx.doorShut();
      door.a = next; door.pivot.rotation.y = next;
    }
  }
  const show = door.a > 0.002 || inRoom(camera.position); // porta chiusa e giocatore fuori: la stanza non si disegna
  if (room.visible !== show) { room.visible = show; roomLamp.intensity = show ? 6 : 0; }
  const c = doorCenter(), near = state === 'play' && Math.hypot(camera.position.x - c.x, camera.position.z - c.z) < 2.1;
  if (ui.door.hidden === near) ui.door.hidden = !near;
  if (near) setText(ui.doorLbl, door.open ? 'Chiudi' : 'Apri');
}
let stepPh = 0;
const roofRay = new THREE.Raycaster(); roofRay.firstHitOnly = true; const _rp = V();
function underRoof(p) { // dentro casa c'è un soffitto sopra la testa: parquet; fuori, prato
  roofRay.set(_rp.set(p.x, p.y + 1.7, p.z), UP); roofRay.far = 8;
  return roofRay.intersectObjects(solids, false).length > 0;
}
function updatePlayer(dt) {
  let mx = move.x, my = move.y;
  if (keys.size) {
    mx += (keys.has('KeyD') || keys.has('ArrowRight')) - (keys.has('KeyA') || keys.has('ArrowLeft'));
    my += (keys.has('KeyW') || keys.has('ArrowUp')) - (keys.has('KeyS') || keys.has('ArrowDown'));
  }
  const l = Math.hypot(mx, my); if (l > 1) { mx /= l; my /= l; }
  const yaw = viewYaw(), sy = Math.sin(yaw), cy = Math.cos(yaw); // avanti (-sin, -cos), destra (cos, -sin)
  _wv.set(-sy * my + cy * mx, 0, -cy * my - sy * mx).multiplyScalar(WALK);
  player.v.lerp(_wv, 1 - Math.exp(-dt * 14));
  const p = player.pos, hv = player.v.length();
  p.addScaledVector(player.v, dt);
  if (player.ground && hv > 0.2) { // gradino davanti: ci sale sopra prima di urtarlo
    const k = (PR + 0.08) / hv, fy = floorAt(p.x + player.v.x * k, p.y + STEP + 0.05, p.z + player.v.z * k, STEP + 0.3);
    if (fy !== null && fy > p.y + 0.01 && fy <= p.y + STEP) p.y = fy;
  }
  player.vy = player.ground ? -2 : player.vy - 20 * dt; // a terra resta appoggiato (scende anche le scale)
  p.y += player.vy * dt;
  if (door) pushFromDoor(p);
  _cap.start.copy(capA).add(p); _cap.end.copy(capB).add(p);
  _cbox.makeEmpty().expandByPoint(_cap.start).expandByPoint(_cap.end); _cbox.min.addScalar(-PR); _cbox.max.addScalar(PR);
  collider.geometry.boundsTree.shapecast({
    intersectsBounds: (box) => box.intersectsBox(_cbox),
    intersectsTriangle: (tri) => { // spinge fuori la capsula da ogni triangolo che tocca
      const d = tri.closestPointToSegment(_cap, _tp, _cp);
      if (d < PR) { _cp.sub(_tp).normalize(); _cap.start.addScaledVector(_cp, PR - d); _cap.end.addScaledVector(_cp, PR - d); }
    },
  });
  _dv.copy(_cap.start).sub(capA).sub(p);
  player.ground = _dv.y > Math.abs(player.vy * dt) * 0.25;
  p.add(_dv);
  if (player.ground || (_dv.y < 0 && player.vy > 0)) player.vy = 0;
  if (p.y < -0.04) { p.y = -0.04; player.vy = 0; player.ground = true; } // fuori: il prato
  const r = Math.hypot(p.x, p.z); if (r > 24) { p.x *= 24 / r; p.z *= 24 / r; }
  player.speed = Math.hypot(player.v.x, player.v.z);
  player.walk += dt * player.speed * 4.2;
  const ph = Math.floor(player.walk / Math.PI); // un passo a ogni abbassamento della testa
  if (ph !== stepPh) { stepPh = ph; if (player.ground && player.speed > 0.6 && state === 'play') sfx.step(!underRoof(p)); }
  player.eyeY += (p.y - player.eyeY) * (1 - Math.exp(-dt * 16)); // gradini senza scatti
  const bob = Math.abs(Math.sin(player.walk)) * 0.03 * Math.min(1, player.speed / WALK);
  camera.position.set(p.x, player.eyeY + EYE + bob, p.z);
  camera.updateMatrixWorld();
}

// ---------- luce e atmosfera (grafica alta) ----------
// La casa ha la luce dipinta nelle texture e da sola sembra piatta: la profondità arriva dopo,
// sull'immagine. Occlusione ambientale (N8AO) negli angoli, sotto i mobili e sui gradini, un po'
// di bagliore su vetrate e riflessi, curva filmica, contrasto, ombre fredde e luci calde,
// vignettatura e grana leggera, antialias (FXAA). In "Grafica bassa" si disegna senza passaggi.
const GradeShader = {
  uniforms: {
    tDiffuse: { value: null }, exposure: { value: 1.25 }, contrast: { value: 1.06 }, saturation: { value: 1.08 },
    vignette: { value: 0.38 }, grain: { value: 0.022 }, time: { value: 0 },
  },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float exposure, contrast, saturation, vignette, grain, time;
    varying vec2 vUv;
    vec3 aces(vec3 x) { x *= 0.6; return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
    vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
    float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec3 c = srgb(aces(texture2D(tDiffuse, vUv).rgb * exposure));
      c = clamp((c - 0.5) * contrast + 0.5, 0.0, 1.0);
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, saturation);
      c *= mix(vec3(0.95, 0.99, 1.05), vec3(1.05, 1.0, 0.93), smoothstep(0.1, 0.9, l)); // ombre fredde, luci calde
      vec2 d = vUv - 0.5; c *= 1.0 - vignette * smoothstep(0.15, 0.7, dot(d, d) * 2.0);
      c += (hash(vUv * 731.0 + fract(time) * 17.0) - 0.5) * grain;
      gl_FragColor = vec4(c, 1.0);
    }`,
};
let post = null;
function makePost() { // si prepara alla prima partita in grafica alta
  try {
    const comp = new EffectComposer(renderer);
    const ao = new N8AOPass(scene, camera, 64, 64);
    Object.assign(ao.configuration, { halfRes: true, aoSamples: 8, denoiseSamples: 4, denoiseRadius: 10, aoRadius: 0.9, distanceFalloff: 0.7, intensity: 3.6, gammaCorrection: false });
    ao.configuration.color.set(0x1c1612); // ombre calde, come il legno della casa
    const gun = new RenderPass(gunScene, gunCam); gun.clear = false; gun.clearDepth = true;
    const bloom = new UnrealBloomPass(new THREE.Vector2(64, 64), 0.34, 0.55, 0.72);
    const grade = new ShaderPass(GradeShader), fxaa = new ShaderPass(FXAAShader);
    for (const pass of [ao, gun, bloom, grade, fxaa]) comp.addPass(pass);
    post = { comp, ao, gun, bloom, grade, fxaa };
  } catch (e) { console.warn('post-produzione non disponibile', e); post = null; settings.gfx = 'low'; }
}
function applyGfx() { if (settings.gfx === 'high' && !post) makePost(); renderer.setPixelRatio(dpr()); resize(); }
// fluidità: nei primi secondi della prima partita in alta, se va sotto i 38 fotogrammi al secondo si passa a bassa
let perfT = -1, perfN = 0;
function checkPerf(raw) {
  if (FORCE_HQ || settings.gfxChecked || settings.gfx !== 'high' || state !== 'play') return;
  perfT += raw; if (perfT < 0) return; perfN++; // il primo secondo no: si compilano gli shader
  if (perfT < 5) return;
  settings.gfxChecked = true;
  if (perfN / perfT < 38) { settings.gfx = 'low'; applyGfx(); redrawAll(); hint('Grafica bassa: così il gioco è più fluido. Puoi cambiarla in pausa.'); }
  saveSettings();
}

function resize() {
  const W = window.innerWidth, H = window.innerHeight;
  renderer.setSize(W, H, false);
  if (post) {
    const pr = renderer.getPixelRatio();
    post.comp.setPixelRatio(pr); post.comp.setSize(W, H);
    post.fxaa.uniforms.resolution.value.set(1 / (W * pr), 1 / (H * pr));
  }
  camera.aspect = W / H;
  const hf = D2R(62); // campo orizzontale voluto, verticale tra 50 e 85 gradi
  camera.fov = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hf / 2) / camera.aspect)), 50, 85);
  camera.updateProjectionMatrix();
  menuCam.aspect = W / H; menuCam.fov = W > H ? 40 : 52; menuCam.updateProjectionMatrix();
  placeGun();
}
window.addEventListener('resize', resize);

// ---------- audio: effetti registrati (CC0, vedi README), ronzio posizionato in 3D ----------
// I file si scaricano subito; si decodificano al primo tocco, quando il telefono sblocca l'audio.
// Se mancano, restano i suoni sintetizzati di riserva.
const SFX = ['shot', 'casing', 'reload', 'dryfire', 'impact', 'splat', 'steps_wood', 'steps_grass', 'breed', 'win', 'lose', 'buzz', 'tick', 'click'];
const sndFiles = Promise.all(SFX.map((n) => fetch(`assets/sfx/${n}.mp3`).then((r) => (r.ok ? r.arrayBuffer() : null)).catch(() => null)));
const SND = {}; let sndReady = false;
let ac = null, master = null, noiseBuf = null;
function audio() {
  if (!ac) {
    try {
      ac = new (window.AudioContext || window.webkitAudioContext)();
      master = ac.createGain(); master.connect(ac.destination);
      noiseBuf = ac.createBuffer(1, ac.sampleRate * 0.5, ac.sampleRate);
      const ch = noiseBuf.getChannelData(0);
      for (let i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
      sndFiles.then((bufs) => Promise.all(bufs.map((ab, i) => ab && new Promise((ok) => ac.decodeAudioData(ab, (b) => { SND[SFX[i]] = b; ok(); }, () => ok())))))
        .finally(() => { sndReady = true; });
    } catch { ac = null; }
  }
  if (ac && ac.state === 'suspended') ac.resume().catch(() => {});
  return ac;
}
function tone(f0, f1, dur, type = 'sine', vol = 0.2, delay = 0) {
  if (!ac) return;
  const t = ac.currentTime + delay;
  const o = ac.createOscillator(), g = ac.createGain();
  o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
  o.connect(g).connect(master); o.start(t); o.stop(t + dur + 0.02);
}
function burst(dur, f0, f1, vol) {
  if (!ac) return;
  const t = ac.currentTime;
  const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain();
  s.buffer = noiseBuf; f.type = 'lowpass';
  f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
  s.connect(f).connect(g).connect(master); s.start(t); s.stop(t + dur + 0.02);
}
function panner(ref = 0.8, roll = 1.4) {
  const p = ac.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'exponential'; p.refDistance = ref; p.rolloffFactor = roll;
  return p;
}
// suona un file: vol, rate (tono), offset/dur (pezzo del file), delay, at (posizione 3D)
function play(name, { vol = 1, rate = 1, offset = 0, dur, delay = 0, at = null } = {}) {
  const b = SND[name]; if (!ac || !b) return false;
  const s = ac.createBufferSource(), g = ac.createGain();
  s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol;
  let out = s.connect(g);
  if (at) { const p = panner(); setPos(p, at.x, at.y, at.z); out = out.connect(p); }
  out.connect(master);
  const t = ac.currentTime + delay;
  if (dur) s.start(t, offset, dur); else s.start(t, offset);
  return true;
}
let stepLast = -1;
const sfx = {
  shot() {
    if (!play('shot', { vol: 0.85, rate: rand(0.95, 1.05) })) { burst(0.14, 4200, 260, 0.45); tone(220, 55, 0.1, 'square', 0.18); }
    play('casing', { vol: 0.18, rate: rand(0.9, 1.12), delay: rand(0.32, 0.42) });
  },
  impact(at) { play('impact', { vol: 0.5, rate: rand(0.85, 1.15), at }); },
  hit() { tone(900, 500, 0.06, 'triangle', 0.18); },
  kill(at) { if (!play('splat', { vol: 0.9, rate: rand(0.9, 1.1), at })) { burst(0.22, 2500, 200, 0.35); tone(300, 60, 0.25, 'sawtooth', 0.12); } },
  tick() { if (!play('tick', { vol: 0.5 })) tone(1500, 1500, 0.05, 'square', 0.06); },
  empty() { if (!play('dryfire', { vol: 0.7 })) tone(1600, 1500, 0.03, 'square', 0.08); },
  reload() { if (!play('reload', { vol: 0.75 })) { tone(400, 700, 0.08, 'square', 0.08); tone(700, 1000, 0.08, 'square', 0.08, 0.5); } },
  wave() { if (!play('breed', { vol: 0.45 })) { tone(330, 330, 0.16, 'triangle', 0.16); tone(495, 495, 0.22, 'triangle', 0.16, 0.18); } },
  win() { play('win', { vol: 0.55 }); },
  lose() { play('lose', { vol: 0.55 }); },
  click() { play('click', { vol: 0.35 }); },
  door(open) { // scatto della maniglia; aprendo, un fruscio d'aria
    tone(1800, 1200, 0.03, 'square', 0.05);
    if (open) burst(0.35, 420, 140, 0.06);
  },
  doorShut() { burst(0.14, 450, 90, 0.35); tone(110, 60, 0.12, 'sine', 0.25); }, // tonfo contro lo stipite
  step(grass) { // 6 passi diversi nello stesso file, mai lo stesso due volte di fila
    let i = Math.floor(Math.random() * 5); if (i >= stepLast) i++; stepLast = i;
    play(grass ? 'steps_grass' : 'steps_wood', { vol: grass ? 0.3 : 0.26, rate: rand(0.94, 1.06), offset: i * 0.35, dur: 0.33 });
  },
};
const vibrate = (ms) => { try { navigator.vibrate && navigator.vibrate(ms); } catch { /* iOS non vibra */ } };
function setPos(node, x, y, z) {
  if (node.positionX) { node.positionX.value = x; node.positionY.value = y; node.positionZ.value = z; }
  else if (node.setPosition) node.setPosition(x, y, z);
}
// Ronzio di una mosca: la registrazione in loop (tono diverso per ogni mosca), che si sente
// solo da vicino. Finché i file non sono pronti torna null e si riprova al fotogramma dopo.
function makeBuzz(K) {
  if (!ac || (!SND.buzz && !sndReady)) return null;
  try {
    const g = ac.createGain(); g.gain.value = 0;
    const p = panner(0.6, 1.6);
    g.connect(p).connect(master);
    if (SND.buzz) {
      const o = ac.createBufferSource(); o.buffer = SND.buzz; o.loop = true; o.loopStart = 0.25; o.loopEnd = 2.75;
      const rate = rand(0.9, 1.12); o.playbackRate.value = rate;
      o.connect(g); o.start(0, rand(0.25, 2.7));
      return { o, g, p, rate };
    }
    const o = ac.createOscillator(); o.type = 'sawtooth'; o.frequency.value = K.base * rand(0.92, 1.08);
    const lfo = ac.createOscillator(); lfo.frequency.value = rand(5, 11);
    const lg = ac.createGain(); lg.gain.value = K.base * 0.07;
    lfo.connect(lg).connect(o.frequency);
    const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = K.base * 3; f.Q.value = 1.1;
    o.connect(f).connect(g); o.start(); lfo.start();
    return { o, lfo, g, p, synth: true };
  } catch { return null; }
}
function stopBuzz(b) { if (!b) return; try { b.o.stop(); if (b.lfo) b.lfo.stop(); b.p.disconnect(); } catch { /* già fermo */ } }
const fwd = V(), upv = V();
function updateListener(camera) {
  if (!ac) return;
  const L = ac.listener;
  fwd.set(0, 0, -1).applyQuaternion(camera.quaternion); upv.set(0, 1, 0).applyQuaternion(camera.quaternion);
  if (L.forwardX) {
    L.forwardX.value = fwd.x; L.forwardY.value = fwd.y; L.forwardZ.value = fwd.z;
    L.upX.value = upv.x; L.upY.value = upv.y; L.upZ.value = upv.z;
  } else if (L.setOrientation) L.setOrientation(fwd.x, fwd.y, fwd.z, upv.x, upv.y, upv.z);
  setPos(L, camera.position.x, camera.position.y, camera.position.z);
}

// ---------- superfici ----------
const ray = new THREE.Raycaster();
const ray2 = new THREE.Raycaster();
function hitNormal(h, dir) {
  const n = h.face.normal.clone().transformDirection(h.object.matrixWorld);
  if (n.dot(dir) > 0) n.negate();
  return n;
}
// orientamento di una mosca posata: il ventre sulla superficie, la testa verso `f`
const _m = new THREE.Matrix4();
function surfaceQuat(n, f) {
  const z = f.clone().projectOnPlane(n).normalize();
  const x = V().crossVectors(n, z).normalize();
  _m.makeBasis(x, n, z);
  return new THREE.Quaternion().setFromRotationMatrix(_m);
}
function forwardFor(n) {
  if (Math.abs(n.y) > 0.9) { const a = rand(0, Math.PI * 2); return V(Math.sin(a), 0, Math.cos(a)); }
  const side = V().crossVectors(n, UP).normalize();
  const a = rand(-0.8, 0.8); // sui muri la testa guarda in su, più o meno
  return UP.clone().multiplyScalar(Math.cos(a)).addScaledVector(side, Math.sin(a));
}
// un punto dove posarsi: un raggio dagli occhi del giocatore, quindi sempre in vista
function pickSpot(self) {
  const eye = camera.position;
  const spread = D2R(170);
  for (let i = 0; i < 14; i++) {
    const yaw = viewYaw() + rand(-spread, spread), pitch = rand(-0.9, 0.95);
    const d = V(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
    ray2.set(eye, d); ray2.far = 9;
    const h = ray2.intersectObjects(solids, false)[0];
    if (!h || h.distance < 1.1) continue;
    if (flies.some((f) => f !== self && f.spot && f.spot.p.distanceToSquared(h.point) < 0.09)) continue;
    const n = hitNormal(h, d);
    return { p: h.point.clone(), n, q: surfaceQuat(n, forwardFor(n)) };
  }
  const a = viewYaw() + rand(-0.6, 0.6); // ripiego: il pavimento davanti ai piedi
  ray2.set(eye, V(-Math.sin(a) * 0.6, -0.8, -Math.cos(a) * 0.6).normalize()); ray2.far = 6;
  const h = ray2.intersectObjects(solids, false)[0];
  const p = h ? h.point.clone() : V(-Math.sin(a) * 0.9, 0, -Math.cos(a) * 0.9);
  return { p, n: UP.clone(), q: surfaceQuat(UP, forwardFor(UP)) };
}
// la strada è libera da a a b?
const _seg = V();
function clearPath(a, b) {
  _seg.subVectors(b, a); const len = _seg.length();
  if (len < 0.2) return true;
  ray2.set(a, _seg.divideScalar(len)); ray2.far = len - 0.1;
  return !ray2.intersectObjects(solids, false)[0];
}
// nuova meta (le mete si scelgono in linea retta dalla mosca, quindi la strada è libera)
function goTo(f, spot) {
  f.spot = spot; f.flyT = 0; f.via = null;
}
// urto contro le superfici della casa: si ferma sul muro e scivola
const _mv = V();
function collide(f, from) {
  const p = f.g.position;
  _mv.subVectors(p, from); const len = _mv.length();
  if (len < 1e-5) return;
  ray2.set(from, _mv.divideScalar(len)); ray2.far = len + 0.06;
  const h = ray2.intersectObjects(solids, false)[0];
  if (!h) return;
  const n = hitNormal(h, _mv);
  p.copy(h.point).addScaledVector(n, 0.06);
  const vn = f.vel.dot(n);
  if (vn < 0) f.vel.addScaledVector(n, -vn * 1.2);
}
function groundBelow(p) { // dove cade una mosca colpita
  ray2.set(V(p.x, p.y + 0.02, p.z), V(0, -1, 0)); ray2.far = 4;
  const h = ray2.intersectObjects(solids, false)[0];
  return h ? { y: h.point.y, n: hitNormal(h, V(0, -1, 0)) } : { y: 0, n: UP.clone() };
}

// ---------- effetti ----------
const fx = []; // { obj, life, max, kind, v }
function addFx(obj, life, kind, v) { scene.add(obj); fx.push({ obj, life, max: life, kind, v }); }
const qFromUp = (n) => new THREE.Quaternion().setFromUnitVectors(UP, n);
const geoPlane = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); // decalcomania con normale +Y
const decalMat = (map) => new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4 });
function decal(p, n, texture, size, life) {
  const m = new THREE.Mesh(geoPlane, decalMat(texture));
  m.position.copy(p).addScaledVector(n, 0.004);
  m.quaternion.copy(qFromUp(n)); m.rotateY(rand(0, 6.28));
  m.scale.setScalar(size);
  addFx(m, life, 'fade');
}
const geoShard = new THREE.BoxGeometry(0.035, 0.035, 0.035);
function surfaceHit(p, n, moving = false) {
  if (!moving) decal(p, n, T.scorch, 0.12, 3); // sulla porta niente segno: resterebbe a mezz'aria quando gira
  const puff = new THREE.Sprite(new THREE.SpriteMaterial({ map: T.glow, color: 0xe6e0d6, transparent: true, depthWrite: false, opacity: 0.6 }));
  puff.position.copy(p).addScaledVector(n, 0.05); puff.scale.setScalar(0.12);
  addFx(puff, 0.4, 'puff');
  shards(p.clone().addScaledVector(n, 0.03), 0xb0a89a, 4, 1.2);
}
const shardMats = {};
function shards(p, color, n, power) {
  const m = shardMats[color] || (shardMats[color] = std({ color, roughness: 0.6 }));
  for (let i = 0; i < n; i++) {
    const s = new THREE.Mesh(geoShard, m);
    s.position.copy(p); s.scale.setScalar(rand(0.6, 1.4));
    addFx(s, rand(0.7, 1.3), 'shard', V(rand(-1, 1) * power, rand(0.5, 1.6) * power, rand(-1, 1) * power));
  }
}
// pulviscolo: granelli che fluttuano attorno al giocatore e brillano nella luce (solo dentro casa)
const DUST = 260, DUST_BOX = 3.2;
const dust = (() => {
  const pos = new Float32Array(DUST * 3), base = new Float32Array(DUST * 3), ph = new Float32Array(DUST * 3);
  for (let i = 0; i < DUST * 3; i++) { base[i] = Math.random() * DUST_BOX; ph[i] = Math.random() * 6.28; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const m = new THREE.PointsMaterial({ map: T.glow, color: 0xffe6bf, size: 0.007, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; pts.renderOrder = 3; scene.add(pts);
  return { pos, base, ph, g, m, t: 0, inside: 1, checkT: 0 };
})();
function updateDust(dt) {
  const d = dust, c = camera.position, B = DUST_BOX, h = B / 2;
  d.t += dt;
  if ((d.checkT -= dt) <= 0) { d.checkT = 0.5; d.inside = state === 'play' && underRoof(player.pos) ? 1 : 0; }
  d.m.opacity += (d.inside * 0.42 - d.m.opacity) * (1 - Math.exp(-dt * 2));
  if (d.m.opacity < 0.01) return;
  for (let i = 0; i < DUST; i++) { // ogni granello gira piano attorno al suo punto; la scatola segue la camera e si ripete
    const k = i * 3, t = d.t;
    for (let a = 0; a < 3; a++) {
      const drift = Math.sin(t * (0.13 + (i % 7) * 0.02) + d.ph[k + a]) * 0.12 + (a === 1 ? t * 0.012 : 0);
      const v = d.base[k + a] + drift - (c.getComponent(a) - h);
      d.pos[k + a] = c.getComponent(a) - h + (((v % B) + B) % B);
    }
  }
  d.g.attributes.position.needsUpdate = true;
}
function updateFx(dt) {
  updateDust(dt);
  for (let i = fx.length - 1; i >= 0; i--) {
    const f = fx[i]; f.life -= dt;
    const k = Math.max(0, f.life / f.max);
    if (f.kind === 'fade') f.obj.material.opacity = Math.min(1, k * 2);
    else if (f.kind === 'puff') { f.obj.scale.setScalar(0.12 + (1 - k) * 0.4); f.obj.material.opacity = 0.6 * k; }
    else if (f.kind === 'shard') {
      f.v.y -= 9.8 * dt; f.obj.position.addScaledVector(f.v, dt);
      f.obj.rotation.x += 8 * dt; f.obj.rotation.y += 6 * dt;
      if (f.obj.position.y < 0.02) { f.obj.position.y = 0.02; f.v.y *= -0.35; f.v.x *= 0.6; f.v.z *= 0.6; }
      if (k < 0.3) f.obj.scale.setScalar(k / 0.3);
    }
    if (f.life <= 0) {
      scene.remove(f.obj);
      if (f.kind !== 'shard' && f.obj.material) f.obj.material.dispose();
      fx.splice(i, 1);
    }
  }
}

// ---------- mosche ----------
// Modello "Housefly" di schmoldt.art (Sketchfab, CC BY 4.0), senza base e con texture ridotte.
// Geometrie condivise da tutte le mosche. Le ali, unite nel modello, sono divise in sinistra e
// destra, ognuna con il perno alla radice: in volo si aprono di lato, battono su e giù, vanno
// avanti e indietro e si torcono; posata la mosca le ripiega sul dorso.
const FLY_LEN = 0.15; // lunghezza del modello, zampe comprese (metri): grande, ma non gigante
const BODY_UP = FLY_LEN * 0.183; // centro del corpo sopra la superficie su cui è posata
const flyGeo = {}, flyMat = {};
{
  const src = {};
  flyGltf.scene.updateMatrixWorld(true);
  flyGltf.scene.traverse((o) => { if (o.isMesh) src[o.material.name] = o; });
  const bake = (o) => o.geometry.clone().applyMatrix4(o.matrixWorld);
  const body = bake(src.MultiMat_0), hair = bake(src.MultiMat_0h), wings = bake(src.MultiMat_0d);
  body.computeBoundingBox();
  const bb = body.boundingBox, k = FLY_LEN / (bb.max.z - bb.min.z);
  // in metri, testa verso +Z, origine al centro del corpo (le zampe toccano a y = -BODY_UP)
  const fit = new THREE.Matrix4().makeTranslation(0, -BODY_UP, 0)
    .multiply(new THREE.Matrix4().makeScale(k, k, k))
    .multiply(new THREE.Matrix4().makeTranslation(-(bb.min.x + bb.max.x) / 2, -bb.min.y, -(bb.min.z + bb.max.z) / 2));
  for (const g of [body, hair, wings]) g.applyMatrix4(fit);
  flyGeo.body = body; flyGeo.hair = hair;
  const pos = wings.attributes.position, idx = wings.index;
  for (const side of [-1, 1]) { // ala sinistra (x < 0) e destra
    const tri = [];
    for (let i = 0; i < idx.count; i += 3) {
      const cx = pos.getX(idx.getX(i)) + pos.getX(idx.getX(i + 1)) + pos.getX(idx.getX(i + 2));
      if (Math.sign(cx) === side) tri.push(idx.getX(i), idx.getX(i + 1), idx.getX(i + 2));
    }
    let root = null; // radice: il punto dell'ala più vicino al corpo
    for (const v of tri) if (!root || Math.abs(pos.getX(v)) < Math.abs(root.x)) root = V(pos.getX(v), pos.getY(v), pos.getZ(v));
    const g = wings.clone(); g.setIndex(tri); g.translate(-root.x, -root.y, -root.z);
    flyGeo[side < 0 ? 'wingL' : 'wingR'] = { geo: g, root };
  }
  const m = src.MultiMat_0.material;
  flyMat.body = new THREE.MeshStandardMaterial({ map: m.map, normalMap: m.normalMap, roughnessMap: m.roughnessMap, metalnessMap: m.metalnessMap, roughness: 1, metalness: 0.25 });
  const h = src.MultiMat_0h.material;
  flyMat.hair = new THREE.MeshStandardMaterial({ color: h.color, map: h.map, alphaTest: 0.35, side: THREE.DoubleSide, roughness: 0.5, metalness: 0.2 });
  const w = src.MultiMat_0d.material;
  flyMat.wing = new THREE.MeshStandardMaterial({ map: w.map, color: 0x6a6a6a, transparent: true, depthWrite: false, side: THREE.DoubleSide, roughness: 0.3, metalness: 0.1 }); // più scure: in movimento si vedono
}
const geo = { hit: new THREE.SphereGeometry(1, 10, 8) };
const mat = {
  flash: new THREE.MeshBasicMaterial({ color: 0xffffff }),
  flashWing: new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.5, side: THREE.DoubleSide, depthWrite: false }),
  hit: new THREE.MeshBasicMaterial({ visible: false }),
};
const KINDS = { // r: raggio della sfera colpibile, un po' più grande della mosca; land: secondi posata
  common: { hp: 1, flap: 70, scale: 1, speed: 1.8, wiggle: 1.2, r: 0.13, base: 230, vol: 0.55, land: [5, 14], body: flyMat.body },
};
// contorno rosso della mosca sotto il mirino: lo stesso corpo gonfiato lungo le normali, disegnato
// solo sul retro, così resta visibile il bordo attorno alla sagoma (spessore costante sullo schermo)
const outlineMat = new THREE.MeshBasicMaterial({ color: 0xff2020, side: THREE.BackSide, fog: false, toneMapped: false });
const outlineThick = { value: 0.005 };
outlineMat.onBeforeCompile = (sh) => {
  sh.uniforms.uThick = outlineThick;
  sh.vertexShader = 'uniform float uThick;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  transformed += normalize(normal) * uThick;');
};
const flies = [];
const targets = []; // mesh colpibili
const dropTarget = (m) => { const i = targets.indexOf(m); if (i >= 0) targets.splice(i, 1); };

function makeFlyMesh(K) { // corpo, peli e ali con i perni per il battito
  const g = new THREE.Group();
  const body = new THREE.Mesh(flyGeo.body, K.body), hair = new THREE.Mesh(flyGeo.hair, flyMat.hair);
  g.add(body, hair);
  const wings = [];
  for (const [s, wg] of [[-1, flyGeo.wingL], [1, flyGeo.wingR]]) {
    const piv = new THREE.Group(); piv.position.copy(wg.root); g.add(piv); // battito: gira attorno all'asse del corpo
    const w = new THREE.Mesh(wg.geo, flyMat.wing); piv.add(w); // apertura (y) e torsione lungo l'ala (z)
    w.rotation.order = 'YZX';
    wings.push({ piv, w, s });
  }
  return { g, body, hair, wings };
}
function makeFly(kindName, pos) {
  const K = KINDS[kindName];
  const { g, body, hair, wings } = makeFlyMesh(K);
  const hb = new THREE.Mesh(geo.hit, mat.hit); hb.scale.setScalar(K.r / K.scale); g.add(hb);
  const outline = new THREE.Mesh(flyGeo.body, outlineMat); outline.visible = false; g.add(outline);
  g.scale.setScalar(K.scale);
  g.position.copy(pos);
  const shadow = new THREE.Mesh(geoPlane, decalMat(T.shadow)); shadow.visible = false;
  scene.add(g, shadow);
  const f = {
    kind: kindName, K, g, body, hair, wings, hb, shadow, outline, hp: K.hp, state: 'fly', t: 0, vel: V(), spot: null, dest: V(),
    inside: true, via: null, landT: 0, flyT: 0, ph: [rand(0, 6), rand(0, 6), rand(0, 6)], fr: [rand(1.5, 2.6), rand(1.2, 2.2), rand(1.7, 3)], flash: 0,
    buzz: makeBuzz(K), chirpT: rand(1, 4), chirp: 0, turnT: rand(0.4, 1), turn: 0, bodyOff: BODY_UP * K.scale, wOpen: 0, wPh: rand(0, 6),
  };
  hb.userData = { owner: f };
  targets.push(hb);
  flies.push(f);
  return f;
}
function setFlash(f, on) { // colpita: lampo bianco
  f.body.material = on ? mat.flash : f.K.body;
  for (const w of f.wings) w.w.material = on ? mat.flashWing : flyMat.wing;
  f.hair.visible = !on;
}
function poseWings(f, flying, dt) {
  f.wOpen += ((flying ? 1 : 0) - f.wOpen) * (1 - Math.exp(-dt * 16)); // si aprono e si chiudono in un attimo
  f.wPh += dt * f.K.flap * (0.25 + 0.75 * f.wOpen);
  const o = f.wOpen, up = Math.sin(f.wPh), c = Math.cos(f.wPh);
  for (const w of f.wings) {
    w.piv.rotation.z = w.s * o * (0.2 + up * 0.75); // su e giù
    w.w.rotation.y = -w.s * o * (1.05 - c * 0.3); // aperta di lato, più avanti quando scende
    w.w.rotation.z = w.s * o * c * 0.35; // torsione: il bordo davanti segue il battito
  }
}
const tmp = V(), _q = new THREE.Quaternion(), _look = new THREE.Matrix4();
const _from = V();
function steer(f, dest, speed, wiggle, dt, free = 0) { // free: sotto questa distanza dalla meta niente urti (per posarsi)
  const p = f.g.position;
  _from.copy(p);
  tmp.subVectors(dest, p);
  const dist = tmp.length();
  const sp = Math.min(speed, dist * 3 + 0.15);
  tmp.multiplyScalar(sp / Math.max(dist, 1e-4));
  const w = wiggle * clamp(dist / 0.8, 0.12, 1);
  tmp.x += Math.sin(f.t * f.fr[0] * 3 + f.ph[0]) * w;
  tmp.y += Math.sin(f.t * f.fr[1] * 3 + f.ph[1]) * w * 0.6;
  tmp.z += Math.sin(f.t * f.fr[2] * 3 + f.ph[2]) * w;
  f.vel.lerp(tmp, 1 - Math.exp(-dt * 5));
  p.addScaledVector(f.vel, dt);
  if (f.inside && dist > free) collide(f, _from); // dentro casa: muri, vetri e mobili fermano il volo
  if (f.vel.lengthSq() > 0.01) { // muso nella direzione del volo
    _look.lookAt(tmp.copy(p).add(f.vel), p, UP);
    _q.setFromRotationMatrix(_look);
    f.g.quaternion.slerp(_q, 1 - Math.exp(-dt * 10));
  }
  return dist;
}
function takeOff(f) { // si stacca dalla superficie e va a posarsi altrove, in linea retta
  const spot = hopSpot(f);
  if (!spot) { f.landT = f.t + rand(2, 5); return; } // nessun posto libero: resta ancora un po'
  const n = f.spot ? f.spot.n : UP;
  f.vel.copy(n).multiplyScalar(1.1).add(V(rand(-0.4, 0.4), rand(0, 0.3), rand(-0.4, 0.4)));
  f.g.position.addScaledVector(n, 0.02);
  f.state = 'fly'; goTo(f, spot);
}
function updateFly(f, dt) {
  f.t += dt;
  const p = f.g.position, K = f.K;
  if (f.flash > 0) { f.flash -= dt; if (f.flash <= 0) setFlash(f, false); }
  let vol = 0;
  switch (f.state) {
    case 'appear': { // spunta sulla superficie, poi resta un attimo ferma
      const k = Math.min(1, f.t / 0.35), e = k - 1;
      f.g.scale.setScalar(K.scale * Math.max(0.001, 1 + 2.7 * e * e * e + 1.7 * e * e)); // piccolo rimbalzo
      poseWings(f, false, dt);
      if (k >= 1) { f.state = 'landed'; f.t = 0; f.g.scale.setScalar(K.scale); }
      break;
    }
    case 'fly': {
      f.flyT += dt;
      if (f.flyT > 7) goTo(f, hopSpot(f) || f.spot); // incastrata: cambia meta
      if (f.via) { // prima il giro largo, poi la meta
        if (steer(f, f.via, K.speed, K.wiggle, dt) < 0.3) f.via = null;
        poseWings(f, true, dt);
        vol = K.vol;
        break;
      }
      f.dest.copy(f.spot.p).addScaledVector(f.spot.n, f.bodyOff);
      const dist = steer(f, f.dest, K.speed, K.wiggle, dt, 0.35);
      if (dist < 0.4) f.g.quaternion.slerp(f.spot.q, clamp(1 - dist / 0.4, 0, 1) * 0.5);
      poseWings(f, dist > 0.15, dt);
      vol = K.vol;
      if (dist < 0.03) {
        p.copy(f.dest); f.g.quaternion.copy(f.spot.q); f.vel.set(0, 0, 0);
        f.state = 'landed'; f.t = 0;
        f.landT = rand(...K.land);
      }
      break;
    }
    case 'landed': {
      poseWings(f, false, dt);
      f.turnT -= dt;
      if (f.turnT <= 0) { f.turnT = rand(0.5, 1.4); f.turn = rand(-0.5, 0.5); }
      if (Math.abs(f.turn) > 0.01) { // piccoli scatti girandosi sul posto
        const step = Math.sign(f.turn) * Math.min(Math.abs(f.turn), dt * 6);
        f.g.quaternion.premultiply(_q.setFromAxisAngle(f.spot.n, step)); f.turn -= step;
      }
      if (f.t > f.landT) takeOff(f);
      break;
    }
    case 'fall': { // colpita: cade a spirale su quello che c'è sotto
      f.vel.y -= 9.8 * dt;
      p.addScaledVector(f.vel, dt);
      f.g.rotateZ(dt * 9); f.g.rotateX(dt * 4);
      poseWings(f, false, dt);
      const gb = groundBelow(p);
      if (p.y <= gb.y + f.bodyOff) {
        p.y = gb.y + f.bodyOff; f.state = 'dead'; f.t = 0;
        f.g.quaternion.copy(surfaceQuat(gb.n.clone().negate(), forwardFor(UP)));
        decal(V(p.x, gb.y, p.z), gb.n, T.splat, FLY_LEN * 1.3 * K.scale, 6);
        shards(V(p.x, gb.y + 0.04, p.z), 0x5c6b1c, 5, 0.8);
      }
      break;
    }
    case 'dead': { // a zampe all'aria, poi sparisce
      if (f.t > 2.4) {
        const k = Math.max(0, 1 - (f.t - 2.4) / 0.4);
        f.g.scale.setScalar(K.scale * Math.max(0.01, k));
        if (k <= 0) { removeFly(f); return; }
      }
      break;
    }
  }
  // ombra di contatto sotto le mosche posate
  const sh = f.shadow;
  sh.visible = f.state === 'landed' || f.state === 'appear';
  if (sh.visible) {
    sh.position.copy(f.spot.p).addScaledVector(f.spot.n, 0.003);
    sh.quaternion.copy(qFromUp(f.spot.n));
    sh.scale.setScalar(FLY_LEN * 0.9 * K.scale);
  }
  if (f.state === 'landed') { // posata: ogni tanto un breve ronzio, si sente solo da vicino
    if ((f.chirpT -= dt) <= 0) { f.chirpT = rand(2.5, 6); f.chirp = rand(0.25, 0.6); }
    if (f.chirp > 0) { f.chirp -= dt; vol = K.vol * 0.45; }
  }
  if (!f.buzz) f.buzz = makeBuzz(K); // i suoni si sbloccano al primo tocco
  if (f.buzz) {
    const far = f.state === 'fly'; // in volo il ronzio arriva da tutta la stanza: si capisce da dove è partita
    if (far !== f.buzz.far) { f.buzz.far = far; f.buzz.p.refDistance = far ? 1.2 : 0.6; f.buzz.p.rolloffFactor = far ? 1 : 1.6; }
    if (far) vol *= 1 + 0.6 * Math.max(0, 1 - f.flyT / 0.8); // decollo: più forte per un attimo
    setPos(f.buzz.p, p.x, p.y, p.z);
    f.buzz.g.gain.setTargetAtTime(vol * (f.buzz.synth ? 0.11 : 1), ac.currentTime, 0.05);
    if (!f.buzz.synth) f.buzz.o.playbackRate.setTargetAtTime(f.buzz.rate * (1 + Math.min(0.1, f.vel.length() * 0.03)), ac.currentTime, 0.1);
  }
}
function damageFly(f, point) {
  if (f.state === 'fall' || f.state === 'dead') return;
  f.hp -= 1;
  setFlash(f, true); f.flash = 0.07;
  hitMarker();
  shards(point, 0x9fc23a, 3, 1);
  if (f.hp > 0) { sfx.hit(); if (f.state === 'landed' || f.state === 'appear') { f.g.scale.setScalar(f.K.scale); takeOff(f); } return; }
  const wasFlying = f.state === 'fly';
  sfx.kill(f.g.position); vibrate(30);
  dropTarget(f.hb); stopBuzz(f.buzz); f.buzz = null;
  f.state = 'fall'; f.t = 0; f.inside = true;
  f.vel.multiplyScalar(0.25).add(V(0, 0.5, 0));
  if (f.spot && !wasFlying) { f.g.position.addScaledVector(f.spot.n, 0.05); f.g.scale.setScalar(f.K.scale); }
  shards(point, 0x2b2a22, 6, 1.4);
  kills++;
  const left = alive();
  popText((left ? `Presa! Ne restano ${left}` : 'Presa!') + ' · +1 moneta in palio');
}
function removeFly(f) {
  scene.remove(f.g, f.shadow); f.shadow.material.dispose();
  stopBuzz(f.buzz); dropTarget(f.hb);
  flies.splice(flies.indexOf(f), 1);
}
// ---------- dove posarsi ----------
// Ogni meta è il punto colpito da un raggio: la mosca ci arriva in linea retta, senza muri in mezzo.
// Le mosche preferiscono i posti che il giocatore non vede: vanno cercate per la casa.
const randDir = () => { const y = rand(-1, 1), a = rand(0, Math.PI * 2), c = Math.sqrt(1 - y * y); return V(Math.cos(a) * c, y, Math.sin(a) * c); };
const _up = V();
function castSpot(from, d, minD, maxD) {
  ray2.set(from, d); ray2.far = maxD;
  const h = ray2.intersectObjects(solids, false)[0];
  if (!h || h.distance < minD || h.object.userData.door) return null; // sulla porta no: si muove
  const n = hitNormal(h, d);
  ray2.set(_up.copy(h.point).addScaledVector(n, 0.1), UP); ray2.far = 8; // sotto un tetto: dentro casa
  if (!ray2.intersectObjects(solids, false)[0]) return null;
  return { p: h.point.clone(), n, q: surfaceQuat(n, forwardFor(n)) };
}
const crowded = (p, self) => flies.some((f) => f !== self && f.spot && f.spot.p.distanceToSquared(p) < 0.04);
const inSight = (p) => clearPath(camera.position, p);
function hopSpot(f, from = f.g.position, minD = 0.7, maxD = 4.5) { // un salto dalla posizione attuale
  for (let i = 0; i < 24; i++) {
    const s = castSpot(from, randDir(), minD, maxD);
    if (!s || crowded(s.p, f)) continue;
    if (i < 16 && inSight(s.p) && Math.random() < 0.75) continue; // meglio dove il giocatore non vede
    return s;
  }
  return null;
}
function hiddenSpot(minDist = 2.5, avoid = null) { // lontano e fuori vista: qualche salto a caso dagli occhi
  let best = null;
  for (let t = 0; t < 14; t++) {
    const p = camera.position.clone();
    let s = null;
    for (let k = 0, hops = 3 + (Math.random() * 5 | 0); k < hops; k++) {
      const c = castSpot(p, randDir(), 0.6, 6);
      if (c) { s = c; p.copy(c.p).addScaledVector(c.n, 0.25); }
    }
    if (!s || crowded(s.p) || (avoid && s.p.distanceTo(avoid) < 2)) continue;
    const far = s.p.distanceTo(camera.position) > minDist;
    if (far && !inSight(s.p)) return s;
    if (!best || far) best = s;
  }
  return best || pickSpot(null);
}
// un posto che il giocatore vede: un raggio dagli occhi, prima dentro l'inquadratura, poi tutt'intorno.
// Niente superfici di taglio, niente posti troppo vicini o troppo lontani.
const _vd = V();
function visibleSpot(avoid = null, minD = 1.6, maxD = 7) {
  camera.updateMatrixWorld();
  for (let i = 0; i < 96; i++) { // davanti al muro? poi tutt'intorno, poi anche più vicino
    const near = i >= 48, inView = i % 48 < 32;
    if (inView) _vd.set(rand(-0.8, 0.8), rand(-0.75, 0.75), 0.5).unproject(camera).sub(camera.position).normalize();
    else _vd.copy(randDir());
    const s = castSpot(camera.position, _vd, near ? 0.8 : minD, maxD);
    if (!s || crowded(s.p) || (avoid && s.p.distanceTo(avoid) < (near ? 1 : 2)) || -s.n.dot(_vd) < 0.3) continue;
    return s;
  }
  return hiddenSpot(minD, avoid);
}
function birthSpot(parent) { // vicino a un genitore, dove il giocatore la vede; se no in vista altrove
  const from = parent.g.position;
  for (let i = 0; i < 24; i++) {
    const s = castSpot(from, randDir(), 0.3, 2.5);
    if (s && !crowded(s.p) && inSight(s.p) && s.p.distanceTo(camera.position) > 1.2) return s;
  }
  return visibleSpot();
}
function spawnFly(kind = 'common', spot = visibleSpot()) {
  const K = KINDS[kind];
  const f = makeFly(kind, spot.p.clone().addScaledVector(spot.n, BODY_UP * K.scale));
  f.spot = spot; f.g.quaternion.copy(spot.q); f.g.scale.setScalar(0.001);
  f.state = 'appear'; f.t = 0; f.landT = rand(...K.land);
  const puff = new THREE.Sprite(new THREE.SpriteMaterial({ map: T.glow, color: 0x3a3228, transparent: true, depthWrite: false, opacity: 0.6 }));
  puff.position.copy(f.g.position); puff.scale.setScalar(0.06);
  addFx(puff, 0.4, 'puff');
  return f;
}

// ---------- menu: una mosca che vola in tondo sopra l'immagine di sfondo ----------
const menuScene = new THREE.Scene();
menuScene.environment = scene.environment;
menuScene.add(new THREE.HemisphereLight(0xf4f1ea, 0x6a5a48, 2.2));
const menuSun = new THREE.DirectionalLight(0xfff1dc, 3.2); menuSun.position.set(-3, 2.5, 0.5); // dalla vetrata, come nella foto
const menuFill = new THREE.DirectionalLight(0xdfe8ff, 1.2); menuFill.position.set(2, 0.5, 2); menuScene.add(menuFill);
menuScene.add(menuSun);
const menuCam = new THREE.PerspectiveCamera(52, 1, 0.05, 20);
const menuFly = { K: KINDS.common, wOpen: 1, wPh: 0, a: rand(0, 6), t: 0, vel: V(), buzz: null, ...makeFlyMesh(KINDS.common) };
menuScene.add(menuFly.g);
const _mp = V(), _mq = new THREE.Quaternion(), _mm = new THREE.Matrix4(), _mt = V();
function menuFlyAt(a, t, out) { // giro largo con sbandate; in coordinate di schermo, così resta sempre in vista
  const d = 1.15 + Math.cos(a) * 0.4; // distanza dalla camera: 0,75-1,55 m
  const sx = Math.sin(a) * 0.62 + Math.sin(a * 2.7 + 1) * 0.12 + Math.sin(t * 5.3) * 0.02;
  const sy = 0.12 + Math.sin(a * 1.3) * 0.3 + Math.sin(a * 3.1 + 2) * 0.08 + Math.sin(t * 6.1) * 0.015;
  const hh = Math.tan(D2R(menuCam.fov / 2)) * d;
  return out.set(sx * hh * menuCam.aspect, sy * hh, -d);
}
function updateMenu(dt) {
  const f = menuFly; f.t += dt;
  f.a += dt * (0.8 + 0.4 * Math.sin(f.t * 0.37) + 0.2 * Math.sin(f.t * 1.9)); // ora più svelta, ora più lenta
  menuFlyAt(f.a, f.t, _mp);
  f.vel.subVectors(_mp, f.g.position).divideScalar(Math.max(dt, 1e-3));
  f.g.position.copy(_mp);
  if (f.vel.lengthSq() > 1e-4) {
    _mm.lookAt(_mt.copy(_mp).add(f.vel), _mp, UP); _mq.setFromRotationMatrix(_mm);
    f.g.quaternion.slerp(_mq, 1 - Math.exp(-dt * 8));
  }
  poseWings(f, true, dt);
  if (!f.buzz) f.buzz = makeBuzz(f.K); // si sente dopo il primo tocco
  if (f.buzz) {
    setPos(f.buzz.p, _mp.x, _mp.y, _mp.z);
    f.buzz.g.gain.setTargetAtTime(f.K.vol * 0.7 * (f.buzz.synth ? 0.11 : 1), ac.currentTime, 0.1);
  }
}
function quietMenu() { if (menuFly.buzz) menuFly.buzz.g.gain.setTargetAtTime(0, ac.currentTime, 0.05); }

// ---------- partita ----------
let state = 'menu'; // menu | play | pause | over
let kills = 0, playT = 0, breedT = 0, endT = 0;
const BREED = 30; // secondi: poi ogni coppia di mosche ne fa nascere un'altra
const INFEST = 12; // mosche vive a cui la casa è infestata (partita persa)
// Monete: una per mosca abbattuta, ma si incassano solo se si libera la casa (salvate sul telefono).
let wallet = store.get('coins', 0);
const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
function drawWallet() { // monete e record nel menu
  $('#wallet').textContent = wallet;
  const best = store.get('bestTime', 0); $('#bestTime').textContent = best ? fmt(best) : '–';
}
drawWallet();
let ammo = 15, reloading = 0, cooldown = 0, firing = false, dbgHoldReload = false;
const MAG = 15; // caricatore della Beretta M9
const ui = {
  hud: $('#hud'), status: $('#status'), ring: $('#breedRing'), sec: $('#breedSec'), ammoN: $('#ammoN'), runCoins: $('#runCoins'), breed: $('#breedLbl'), count: $('#count'), sub: $('#sub'), ammo: $('#ammo'), banner: $('#banner'),
  hint: $('#hint'), gun: $('#gun'), flash: $('#flash'), cross: $('#cross'), pop: $('#pop'), door: $('#doorBtn'), doorLbl: $('#doorBtn span'),
};
ui.ammo.innerHTML = Array.from({ length: MAG }, () => '<i></i>').join('');
const pips = [...ui.ammo.children];
function drawAmmo() { pips.forEach((p, i) => p.classList.toggle('off', i >= ammo)); setText(ui.ammoN, String(ammo)); $('#reload').classList.toggle('busy', reloading > 0); }
$('#maxFlies').textContent = '/ ' + INFEST;
const setText = (el, t) => { if (el.textContent !== t) el.textContent = t; };
function drawHud() {
  const n = alive(), pair = n >= 2;
  setText(ui.count, String(n));
  setText(ui.runCoins, String(kills));
  setText(ui.sub, fmt(playT));
  const sec = Math.max(0, Math.ceil(breedT));
  setText(ui.sec, pair ? String(sec) : '–');
  setText(ui.breed, pair ? (n + Math.floor(n / 2) >= INFEST ? 'Alla prossima è infestata!' : 'alla prossima nascita') : n ? 'Da sola non si riproduce' : 'Casa libera');
  ui.ring.style.strokeDashoffset = String(100 - (pair ? clamp(breedT / BREED, 0, 1) * 100 : 100));
  ui.status.classList.toggle('low', pair && breedT < 5);
  ui.status.classList.toggle('idle', !pair);
  ui.status.classList.toggle('danger', n >= INFEST - 3);
}
let bannerT = 0;
function banner(text, sub = '', dur = 1.8) {
  ui.banner.textContent = text;
  if (sub) { const s = document.createElement('small'); s.textContent = sub; ui.banner.appendChild(s); }
  ui.banner.classList.add('on'); bannerT = dur;
}
let hintTimer = 0;
function hint(text) { ui.hint.textContent = text; ui.hint.hidden = false; clearTimeout(hintTimer); hintTimer = setTimeout(() => { ui.hint.hidden = true; }, 6000); }
function popText(t) { ui.pop.textContent = t; ui.pop.classList.remove('on'); void ui.pop.offsetWidth; ui.pop.classList.add('on'); }
let hmT = 0;
function hitMarker() { ui.cross.classList.add('hit'); hmT = 0.15; }

const alive = () => flies.filter((f) => f.state !== 'fall' && f.state !== 'dead').length;
function clearFlies() {
  for (const f of [...flies]) removeFly(f);
  targets.length = 0;
}
function newGame() {
  clearFlies();
  kills = 0; playT = 0; breedT = BREED; endT = 0; ammo = MAG; reloading = 0; cooldown = 0; firing = false;
  releaseAll(); resetPlayer();
  if (door) { door.open = false; door.a = 0; door.pivot.rotation.y = 0; }
  state = 'play';
  recenter(); camera.quaternion.identity(); // guarda avanti già ora: le prime mosche nascono in vista
  ui.hud.hidden = false;
  const a = spawnFly('common'); spawnFly('common', visibleSpot(a.spot.p)); // due, in vista ma lontane tra loro
  drawHud(); drawAmmo();
  banner('Due mosche in casa', 'Trovale prima che si moltiplichino', 2.6);
  sfx.wave();
}
function breed() { // ogni coppia fa nascere una mosca vicino a uno dei due
  const live = flies.filter((f) => f.state !== 'fall' && f.state !== 'dead').sort(() => Math.random() - 0.5);
  const born = Math.floor(live.length / 2);
  for (let i = 0; i < born; i++) spawnFly('common', birthSpot(live[i * 2 + (Math.random() < 0.5 ? 0 : 1)]));
  sfx.wave();
  banner(born === 1 ? 'È nata una mosca' : `Sono nate ${born} mosche`, `Ora sono ${alive()}`);
  if (alive() >= INFEST) gameOver(false);
}
function coinLine(text, lost) {
  const el = $('#finalCoins'); el.querySelector('span').textContent = text; el.classList.toggle('lost', lost);
}
function gameOver(win) {
  state = 'over'; releaseAll();
  for (const f of flies) if (f.buzz) f.buzz.g.gain.value = 0;
  if (win) sfx.win(); else sfx.lose();
  $('#finalScore').textContent = fmt(playT);
  $('#statKills').textContent = kills;
  const sc = $('#statCoins'); sc.textContent = win ? `+${kills}` : String(kills);
  sc.className = win ? 'gold' : kills ? 'lost' : '';
  $('#endCard').classList.toggle('win', win);
  $('#endIcon').setAttribute('href', win ? '#i-house' : '#i-bug');
  if (win) { // record: il tempo più breve per liberare la casa
    const best = store.get('bestTime', 0), rec = !best || playT < best;
    if (rec) store.set('bestTime', playT);
    $('#overTitle').textContent = 'Casa libera!';
    $('#finalInfo').textContent = rec ? 'Nuovo record!' : `Il tuo record è ${fmt(best)}`;
    wallet += kills; store.set('coins', wallet); drawWallet();
    coinLine(`Incassate: ora hai ${wallet} ${wallet === 1 ? 'moneta' : 'monete'}`, false);
  } else {
    $('#overTitle').textContent = 'Casa infestata';
    $('#finalInfo').textContent = `Le mosche sono arrivate a ${alive()}.`;
    coinLine(kills ? `${kills === 1 ? 'Moneta persa' : 'Monete perse'}: si incassano solo liberando la casa` : 'Nessuna moneta in palio', true);
  }
  $('#overOv').hidden = false;
}

function startReload() {
  if (reloading > 0 || ammo === MAG) return;
  reloading = 1.1; sfx.reload(); drawAmmo();
}
const center = new THREE.Vector2(0, 0);
let flashT = 0;
function shoot() {
  if (state !== 'play' || reloading > 0 || cooldown > 0) return;
  if (ammo <= 0) { sfx.empty(); startReload(); return; }
  ammo--; cooldown = 0.15; drawAmmo();
  sfx.shot(); vibrate(10);
  flashT = 0.05; recoil = 1; aimHold = 1.1;
  muzzleFlash.material.rotation = rand(0, 6.28); muzzleFlash.scale.setScalar(rand(0.06, 0.08));
  if (svgGun) { ui.gun.classList.remove('kick'); void ui.gun.getBoundingClientRect(); ui.gun.classList.add('kick'); ui.flash.classList.add('on'); }
  ray.setFromCamera(center, camera); ray.far = 30;
  const h = ray.intersectObjects(targets.concat(solids), false)[0];
  if (h) {
    const o = h.object.userData.owner;
    if (!o) { surfaceHit(h.point, hitNormal(h, ray.ray.direction), h.object.userData.door); sfx.impact(h.point); }
    else damageFly(o, h.point);
  }
  if (ammo === 0) startReload();
}
function placeFlash() {
  const r = ui.gun.getBoundingClientRect();
  ui.flash.style.left = (r.left + r.width * 0.66) + 'px';
  ui.flash.style.top = (r.top + r.height * 0.2) + 'px';
}

function update(dt) {
  if (door) updateDoor(dt);
  if (reloading > 0 && !dbgHoldReload) { reloading -= dt; if (reloading <= 0) { reloading = 0; ammo = MAG; drawAmmo(); } }
  cooldown -= dt;
  if (firing) shoot();

  playT += dt;
  const n = alive();
  if (n >= 2) { // il conto alla rovescia corre solo se c'è almeno una coppia
    const before = Math.ceil(breedT);
    breedT -= dt;
    if (breedT < 5 && Math.ceil(breedT) < before) sfx.tick();
    if (breedT <= 0) { breedT = BREED; breed(); if (state !== 'play') return; }
  } else if (n === 0 && (endT += dt) > 1.2) { gameOver(true); return; } // l'ultima ha finito di cadere
  drawHud();
  for (const f of [...flies]) { updateFly(f, dt); if (state !== 'play') return; }
  updateHighlight(dt);
}
// mosca sotto il mirino: contorno rosso (un attimo di tolleranza, così non sfarfalla)
let hlFly = null, hlT = 0;
function updateHighlight(dt) {
  ray.setFromCamera(center, camera); ray.far = 30;
  const h = ray.intersectObjects(targets.concat(solids), false)[0];
  const o = h && h.object.userData.owner;
  if (o) hlT = 0.12; else hlT -= dt;
  let f = o || (hlT > 0 ? hlFly : null);
  if (f && (f.state === 'fall' || f.state === 'dead' || !flies.includes(f))) f = null;
  if (f !== hlFly) { if (hlFly) hlFly.outline.visible = false; if (f) f.outline.visible = true; hlFly = f; }
  if (f) { // circa 1.6 px sullo schermo, a qualunque distanza
    const d = camera.position.distanceTo(f.g.position);
    outlineThick.value = d * 2 * Math.tan(D2R(camera.fov) / 2) / Math.max(320, window.innerHeight) * 1.6 / f.g.scale.x;
  }
}
// ---------- input ----------
// Come negli sparatutto per telefono, semplificato. Pollice sinistro: joystick che compare dove
// lo appoggi, per camminare. Pollice destro: trascina per mirare; il tasto rosso spara (tieni
// premuto per la raffica) e anche trascinandolo si mira. Col giroscopio la mira segue il telefono.
const touch = $('#touch'), stickEl = $('#stick'), knob = $('#stick i'), fireBtn = $('#fireBtn');
const pointers = new Map(); // dito -> { kind: 'stick' | 'look' | 'fire', ... }
const STICK_R = 48; // corsa del pomello (px)
let keyFire = false;
function updateFiring() { firing = keyFire || [...pointers.values()].some((p) => p.kind === 'fire'); }
function lookBy(dx, dy) {
  if (useGyro()) yawAdj -= dx * 0.005; // in su e in giù lo fa il telefono
  else { lookYaw -= dx * 0.005; lookPitch = clamp(lookPitch - dy * 0.005, -1.35, 1.35); }
}
function stickHome() {
  stickEl.classList.remove('on'); stickEl.style.left = stickEl.style.top = ''; knob.style.transform = '';
  move.x = move.y = 0;
}
function releaseAll() { pointers.clear(); keys.clear(); keyFire = false; stickHome(); fireBtn.classList.remove('on'); updateFiring(); }
touch.addEventListener('pointerdown', (e) => {
  if (state !== 'play') return;
  audio();
  try { touch.setPointerCapture(e.pointerId); } catch { /* niente */ }
  const stick = e.clientX < window.innerWidth * 0.45 && ![...pointers.values()].some((p) => p.kind === 'stick');
  pointers.set(e.pointerId, { kind: stick ? 'stick' : 'look', x: e.clientX, y: e.clientY });
  if (stick) { stickEl.style.left = e.clientX + 'px'; stickEl.style.top = e.clientY + 'px'; stickEl.classList.add('on'); }
});
fireBtn.addEventListener('pointerdown', (e) => {
  if (state !== 'play') return;
  audio();
  try { fireBtn.setPointerCapture(e.pointerId); } catch { /* niente */ }
  pointers.set(e.pointerId, { kind: 'fire', x: e.clientX, y: e.clientY });
  fireBtn.classList.add('on'); updateFiring(); shoot();
});
function movePointer(e) {
  const p = pointers.get(e.pointerId);
  if (!p || state !== 'play') return;
  if (p.kind === 'stick') { // il pomello resta nel cerchio; zona morta al centro
    let dx = e.clientX - p.x, dy = e.clientY - p.y;
    const l = Math.hypot(dx, dy);
    if (l > STICK_R) { dx *= STICK_R / l; dy *= STICK_R / l; }
    knob.style.transform = `translate(${dx}px,${dy}px)`;
    const m = Math.min(1, l / STICK_R), k = m < 0.15 ? 0 : (m - 0.15) / 0.85 / m;
    move.x = dx / STICK_R * k; move.y = -dy / STICK_R * k;
    return;
  }
  lookBy(e.clientX - p.x, e.clientY - p.y);
  p.x = e.clientX; p.y = e.clientY;
}
touch.addEventListener('pointermove', movePointer);
fireBtn.addEventListener('pointermove', movePointer);
function endPointer(e) {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  pointers.delete(e.pointerId);
  if (p.kind === 'stick') stickHome();
  if (p.kind === 'fire') fireBtn.classList.remove('on');
  updateFiring();
}
window.addEventListener('pointerup', endPointer);
window.addEventListener('pointercancel', endPointer);
$('#reload').addEventListener('click', () => { audio(); startReload(); });
ui.door.addEventListener('click', () => { audio(); toggleDoor(); });
window.addEventListener('keydown', (e) => {
  if (state !== 'play') return;
  if (e.code === 'Space') { e.preventDefault(); audio(); keyFire = true; updateFiring(); }
  else if (/^(Key[WASD]|Arrow)/.test(e.code)) { e.preventDefault(); keys.add(e.code); }
  else if (e.code === 'KeyR') startReload();
  else if (e.code === 'KeyE' && !ui.door.hidden) toggleDoor();
  else if (e.code === 'Escape' || e.code === 'KeyP') pause();
});
window.addEventListener('keyup', (e) => { keys.delete(e.code); if (e.code === 'Space') { keyFire = false; updateFiring(); } });

function bindSeg(el, get, set) {
  const btns = [...el.querySelectorAll('button')];
  const draw = () => btns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === get())));
  btns.forEach((b) => b.addEventListener('click', () => { set(b.dataset.v); saveSettings(); redrawAll(); }));
  draw();
  return draw;
}
const pickControl = (v) => { if (v === 'gyro') askGyro(); setControl(v); };
const pickGfx = (v) => { settings.gfx = v; settings.gfxChecked = true; if (state !== 'menu') applyGfx(); };
const redraw = [
  bindSeg($('#ctrlStart'), () => settings.control, pickControl),
  bindSeg($('#ctrlSet'), () => settings.control, pickControl),
  bindSeg($('#gfxStart'), () => settings.gfx, pickGfx),
  bindSeg($('#gfxSet'), () => settings.gfx, pickGfx),
];
function redrawAll() { redraw.forEach((f) => f()); }

const isIOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
if (isIOS && !standalone) $('#installNote').hidden = false;

// il primo tocco sblocca l'audio (anche nel menu, per il ronzio); ogni pulsante fa clic
document.addEventListener('pointerdown', () => audio(), true);
document.addEventListener('click', (e) => { audio(); if (e.target.closest('button') && !e.target.closest('.pad')) sfx.click(); }, true);
$('#startBtn').addEventListener('click', async () => {
  audio(); // l'audio va sbloccato dentro il tocco
  if (settings.control === 'gyro') await askGyro();
  $('#startOv').hidden = true; $('#menuArt').hidden = true;
  applyGfx(); perfT = -1; perfN = 0;
  newGame();
  setTimeout(() => {
    if (state === 'play' && settings.control === 'gyro' && !gyro) hint('Giroscopio non disponibile: mira trascinando il dito.');
  }, 1200);
});
function pause() {
  if (state !== 'play') return;
  state = 'pause'; releaseAll(); redrawAll();
  if (ac) ac.suspend().catch(() => {});
  $('#pauseOv').hidden = false;
}
function resume() { $('#pauseOv').hidden = true; state = 'play'; audio(); }
$('#pauseBtn').addEventListener('click', pause);
for (const [open, ov, close] of [['#howBtn', '#howOv', '#howClose'], ['#setBtn', '#setOv', '#setClose']]) { // schede del menu
  $(open).addEventListener('click', () => { redrawAll(); $(ov).hidden = false; });
  $(close).addEventListener('click', () => { $(ov).hidden = true; });
  $(ov).addEventListener('click', (e) => { if (e.target === $(ov)) $(ov).hidden = true; });
}
$('#resumeBtn').addEventListener('click', resume);
$('#centerBtn').addEventListener('click', () => { resetPlayer(); recenter(); resume(); }); // se resti incastrato
$('#quitBtn').addEventListener('click', () => { $('#pauseOv').hidden = true; toMenu(); });
$('#againBtn').addEventListener('click', () => { $('#overOv').hidden = true; audio(); newGame(); });
$('#menuBtn').addEventListener('click', () => { $('#overOv').hidden = true; toMenu(); });
function toMenu() {
  state = 'menu'; ui.hud.hidden = true;
  clearFlies(); resetPlayer(); menuYaw = viewYaw();
  redrawAll(); $('#startOv').hidden = false; $('#menuArt').hidden = false;
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

// ---------- ciclo ----------
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const raw = (now - last) / 1000, dt = Math.min(0.05, raw); last = now;
  updateView(dt);
  if (state === 'play') { updatePlayer(dt); update(dt); }
  updateFx(state === 'pause' ? 0 : dt);
  if (bannerT > 0) { bannerT -= dt; if (bannerT <= 0) ui.banner.classList.remove('on'); }
  if (hmT > 0) { hmT -= dt; if (hmT <= 0) ui.cross.classList.remove('hit'); }
  if (flashT > 0) { flashT -= dt; if (svgGun) placeFlash(); if (flashT <= 0) ui.flash.classList.remove('on'); }
  updateListener(state === 'menu' ? menuCam : camera);
  if (state === 'menu') { updateMenu(dt); renderer.clear(); renderer.render(menuScene, menuCam); return; }
  quietMenu();
  updateGun(state === 'pause' ? 0 : dt);
  checkPerf(raw);
  if (post && settings.gfx === 'high') {
    post.gun.enabled = !!gunModel; post.grade.uniforms.time.value = now / 1000;
    post.comp.render(dt);
    return;
  }
  renderer.clear();
  renderer.render(scene, camera);
  if (gunModel) { renderer.clearDepth(); renderer.render(gunScene, gunCam); }
}
resize();
requestAnimationFrame(frame);

if (/[?&]debug\b/.test(location.search)) {
  window.__dbg = {
    flies, player, move, floorAt, camera, door: () => door, room: () => room, toggleDoor, inRoom, scene, world, settings, solids, V, spawnFly, VM, GRIP, placeGun, vm: () => ({ arms, aimK, aimHold, gunPivot }), inSight, underRoof, hipR(r) { VM.hip.r = r; qHip.setFromEuler(new THREE.Euler(...r.map(D2R))); }, setAim(v) { aimK = v; aimHold = v ? 30 : 0; }, reload(u, hold) { reloading = 1.1 * (1 - u); dbgHoldReload = !!hold; }, shotFx(t) { flashT = t; recoil = 1; }, fx: { muzzleFlash, shotLight, gunFlashLight },
    aim(v) { const d = v.clone().sub(camera.position); lookYaw = Math.atan2(-d.x, -d.z); lookPitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); },
    look(y, p) { lookYaw = y; lookPitch = p; },
    ray, poseWings, get state() { return state; }, get breed() { return breedT; }, set breed(v) { breedT = v; }, get kills() { return kills; }, hiddenSpot,
    snd: () => ({ ready: sndReady, ctx: ac && ac.state, loaded: Object.keys(SND).length }), menuFly, get post() { return post; }, settings,
  };
}
if ('serviceWorker' in navigator && location.protocol === 'https:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
