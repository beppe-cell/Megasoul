// Intrusi: sparatutto per telefono (web app, nessuno store).
// Una casa su due piani invasa da mosche giganti che volano e si posano su qualsiasi superficie:
// pavimento, muri, soffitto, vetri, mobili. Si mira girando il telefono (giroscopio: il
// giocatore ruota su se stesso) o trascinando il dito; si spara toccando lo schermo.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';

const $ = (s) => document.querySelector(s);
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const D2R = THREE.MathUtils.degToRad;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);

// ---------- impostazioni (solo comodità del singolo giocatore) ----------
const store = {
  get(k, d) { try { const v = localStorage.getItem('intrusi.' + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('intrusi.' + k, JSON.stringify(v)); } catch { /* niente */ } },
};
const settings = Object.assign({ control: 'gyro' }, store.get('settings', {}));
if (settings.control !== 'gyro' && settings.control !== 'touch') settings.control = 'gyro';
const saveSettings = () => store.set('settings', settings);

// ---------- motore ----------
const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.autoClear = false; // si disegna prima la casa, poi l'arma sopra
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x15101c);
const camera = new THREE.PerspectiveCamera(70, 1, 0.03, 40);
const EYE = 1.6; // altezza degli occhi del giocatore, fermo al centro del soggiorno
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
  land: canvasTex(2048, 512, (g, w, h) => { // panorama attorno alla casa (si ripete 3 volte): cielo, colline, alberi, prato
    const hz = h * 0.66; // orizzonte all'altezza degli occhi
    const s = g.createLinearGradient(0, 0, 0, hz);
    s.addColorStop(0, '#6ea6dc'); s.addColorStop(1, '#dcecf7');
    g.fillStyle = s; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 18; i++) {
      const x = rand(0, w), y = rand(h * 0.08, h * 0.4), r = rand(16, 40);
      g.fillStyle = 'rgba(255,255,255,0.7)';
      for (let k = 0; k < 5; k++) { g.beginPath(); g.arc(x + k * r * 0.6, y + Math.sin(k) * r * 0.2, r * rand(0.6, 1), 0, 7); g.fill(); }
    }
    const hill = (y0, amp, col, f) => { // f: numero intero di onde, così il bordo destro combacia col sinistro
      g.fillStyle = col; g.beginPath(); g.moveTo(0, h);
      for (let x = 0; x <= w; x += 8) { const a = x / w * Math.PI * 2; g.lineTo(x, y0 - Math.sin(a * f + y0) * amp - Math.sin(a * f * 3) * amp * 0.4); }
      g.lineTo(w, h); g.fill();
    };
    hill(hz - 26, 16, '#a9c2b4', 3);
    hill(hz - 12, 12, '#88a97a', 5);
    for (let i = 0; i < 70; i++) { // alberi lontani
      const x = rand(0, w), y = hz + rand(-4, 6), r = rand(8, 20);
      g.fillStyle = `rgb(${(48 + rand(0, 22)) | 0},${(88 + rand(0, 28)) | 0},${(50 + rand(0, 16)) | 0})`;
      for (const dx of [0, -w, w]) { g.beginPath(); g.arc(x + dx, y - r, r, 0, 7); g.fill(); }
    }
    g.fillStyle = '#7da55a'; g.fillRect(0, hz + 4, w, h - hz - 4);
    hill(h * 0.86, 5, '#6f9a4e', 7);
    grain(g, w, h, 6);
  }, false),
  shadow: radialTexture([[0, 'rgba(0,0,0,0.6)'], [0.45, 'rgba(0,0,0,0.32)'], [1, 'rgba(0,0,0,0)']]),
  scorch: radialTexture([[0, 'rgba(12,8,6,0.9)'], [0.3, 'rgba(30,20,16,0.55)'], [1, 'rgba(0,0,0,0)']]),
  splat: radialTexture([[0, 'rgba(70,90,20,0.9)'], [0.35, 'rgba(50,70,15,0.7)'], [0.6, 'rgba(35,45,10,0.35)'], [1, 'rgba(0,0,0,0)']]),
  glow: radialTexture([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,0.7)'], [1, 'rgba(255,255,255,0)']]),
  grass: canvasTex(256, 256, (g, w, h) => { // prato, ripetuto ogni 2 m
    g.fillStyle = '#7aa358'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 900; i++) {
      g.fillStyle = `rgba(${(60 + rand(0, 50)) | 0},${(110 + rand(0, 50)) | 0},${(40 + rand(0, 30)) | 0},0.5)`;
      g.fillRect(rand(0, w), rand(0, h), rand(1, 3), rand(3, 8));
    }
    grain(g, w, h, 14);
  }),
};
T.land.wrapS = THREE.RepeatWrapping; T.land.repeat.x = 3;
const std = (o) => new THREE.MeshStandardMaterial(o);

// ---------- la casa ----------
// Modello "Duplex" di SrMonteiro (sketchfab.com/crispimrafael), licenza CC-BY 4.0.
// Luci e ombre sono già dipinte nella texture: si disegna senza illuminazione.
// Il giocatore sta fermo al centro del soggiorno a doppia altezza, davanti alla vetrata.
const ORIGIN = V(32.85, 0, -17.1); // punto del modello (metri) dove sta il giocatore
const H = (x, y, z) => V(x - ORIGIN.x, y, z - ORIGIN.z); // coordinate del modello -> mondo
const OPEN = { x0: 32.26, x1: 33.43, y0: 1.15, y1: 2.75, z: -19.15 }; // anta aperta della vetrata: da qui entrano le mosche
const world = new THREE.Group(); scene.add(world);
const solids = []; // superfici su cui le mosche si posano e che fermano i colpi (una sola mesh con BVH)
let collider = null;
{
  const btn = $('#startBtn'), label = btn.textContent;
  btn.disabled = true; btn.textContent = 'Carico la casa…';
  const gltf = await new GLTFLoader().loadAsync('assets/maps/duplex.glb').catch(() => null);
  if (!gltf) {
    btn.disabled = false; btn.textContent = 'Casa non caricata: riprova';
    btn.addEventListener('click', () => location.reload());
    throw new Error('assets/maps/duplex.glb non caricato');
  }
  btn.disabled = false; btn.textContent = label;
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
    const name = o.material.name;
    o.material = glass; o.renderOrder = 2;
    if (name !== 'vidro_ext' || !o.geometry.index) return;
    // apre un'anta della vetrata davanti al giocatore: toglie i suoi triangoli...
    const pos = o.geometry.attributes.position, idx = o.geometry.index, keep = [], p = V();
    const inOpen = (i) => { p.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      return Math.abs(p.z - OPEN.z) < 0.03 && p.x > OPEN.x0 - 0.02 && p.x < OPEN.x1 + 0.02 && p.y > OPEN.y0 - 0.02 && p.y < OPEN.y1 + 0.02; };
    for (let i = 0; i < idx.count; i += 3) {
      const a = idx.getX(i), b = idx.getX(i + 1), c = idx.getX(i + 2);
      if (!(inOpen(a) && inOpen(b) && inOpen(c))) keep.push(a, b, c);
    }
    o.geometry = o.geometry.clone(); o.geometry.setIndex(keep);
  });
  { // ...e la fa scorrere dietro quella accanto, con il suo telaio
    const w = OPEN.x1 - OPEN.x0, h = OPEN.y1 - OPEN.y0, sash = new THREE.Group();
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(w, h), glass); pane.renderOrder = 2; sash.add(pane);
    const frame = new THREE.MeshStandardMaterial({ color: 0x1b1c1e, roughness: 0.4, metalness: 0.6 });
    for (const [sx, sy, x, y] of [[w, 0.035, 0, h / 2], [w, 0.035, 0, -h / 2], [0.035, h, w / 2, 0], [0.035, h, -w / 2, 0]]) {
      const b = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, 0.03), frame); b.position.set(x, y, 0); sash.add(b);
    }
    sash.position.set(OPEN.x0 - w + 0.06, (OPEN.y0 + OPEN.y1) / 2, OPEN.z + 0.05);
    house.add(sash); meshes.push(pane);
  }
  house.position.set(-ORIGIN.x, 0, -ORIGIN.z);
  world.add(house); house.updateMatrixWorld(true);
  // tutte le superfici in un'unica mesh invisibile con BVH: atterraggi, colpi e urti costano poco
  const geos = meshes.map((o) => {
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
{ // fuori: panorama e prato, si vedono dalla vetrata
  const pano = new THREE.Mesh(new THREE.CylinderGeometry(30, 30, 14, 64, 1, true),
    new THREE.MeshBasicMaterial({ map: T.land, side: THREE.BackSide, toneMapped: false }));
  pano.position.y = 1.6 - 14 * 0.34 + 7; // orizzonte del disegno all'altezza degli occhi
  // anello e non disco: un vertice proprio sotto il giocatore rovina la profondità su alcune schede grafiche
  const lawn = new THREE.Mesh(new THREE.RingGeometry(3.2, 30, 64, 6).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: T.grass, toneMapped: false }));
  T.grass.repeat.set(30, 30);
  lawn.position.y = -0.04;
  world.add(pano, lawn);
  scene.background = new THREE.Color(0x6ea6dc);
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
let gunModel = null, svgGun = false;
new GLTFLoader().load('assets/weapons/m9.glb', (g) => {
  gunModel = g.scene;
  gunPivot.add(gunModel);
}, undefined, () => { svgGun = true; $('#gun').hidden = false; }); // senza modello resta la pistola disegnata
const gunRest = V();
// posa a riposo: punto dello schermo dove sta l'impugnatura (-1..1), grandezza, rotazioni
const GUN = { ax: 0.45, ay: -0.68, size: 0.3, rx: 0.02, ry: 0.5, rz: 0.16, fovK: 0.62 }; // fovK: campo visivo dell'arma rispetto alla casa
function placeGun() { // stessa grandezza a schermo in verticale e in orizzontale
  gunCam.aspect = camera.aspect; gunCam.fov = camera.fov * GUN.fovK; gunCam.updateProjectionMatrix();
  const th = Math.tan(D2R(gunCam.fov) / 2), d = GUN.size / th;
  gunRest.set(GUN.ax * th * gunCam.aspect * d, GUN.ay * th * d, -d);
}
let recoil = 0, swayY = 0, swayP = 0, bobT = 0;
const prevQ = new THREE.Quaternion(), _dq = new THREE.Quaternion(), _de = new THREE.Euler(0, 0, 0, 'YXZ');
function updateGun(dt) {
  if (dt > 0) { // ritardo dell'arma quando ti giri
    _dq.copy(prevQ).invert().multiply(camera.quaternion); _de.setFromQuaternion(_dq, 'YXZ');
    const k = 1 - Math.exp(-dt * 10);
    swayY += (clamp(_de.y / dt, -6, 6) - swayY) * k; swayP += (clamp(_de.x / dt, -6, 6) - swayP) * k;
  }
  prevQ.copy(camera.quaternion);
  recoil *= Math.exp(-dt * 11); bobT += dt;
  const rl = reloading > 0 ? Math.sin((1 - reloading / 1.1) * Math.PI) : 0; // giù e di lato, poi su
  gunPivot.position.set(gunRest.x + swayY * 0.006, gunRest.y - swayP * 0.004 + Math.sin(bobT * 1.6) * 0.002 - rl * 0.06 + recoil * 0.012, gunRest.z + recoil * 0.05);
  gunPivot.rotation.set(GUN.rx + recoil * 0.35 + rl * 0.35 - swayP * 0.02, GUN.ry - swayY * 0.03, GUN.rz + rl * 0.7);
  viewRoot.position.copy(camera.position); viewRoot.quaternion.copy(camera.quaternion);
  gunCam.position.copy(camera.position); gunCam.quaternion.copy(camera.quaternion);
  const f = clamp(flashT / 0.05, 0, 1);
  muzzleFlash.visible = f > 0;
  gunFlashLight.intensity = f * 0.08; shotLight.intensity = f * 1.0;
  if (f > 0) shotLight.position.copy(camera.localToWorld(V(gunRest.x, gunRest.y + 0.08, gunRest.z - 0.2)));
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

function resize() {
  const W = window.innerWidth, H = window.innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  const hf = D2R(62); // campo orizzontale voluto, verticale tra 50 e 85 gradi
  camera.fov = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hf / 2) / camera.aspect)), 50, 85);
  camera.updateProjectionMatrix();
  placeGun();
}
window.addEventListener('resize', resize);

// ---------- audio sintetizzato, ronzio posizionato in 3D ----------
let ac = null, master = null, noiseBuf = null;
function audio() {
  if (!ac) {
    try {
      ac = new (window.AudioContext || window.webkitAudioContext)();
      master = ac.createGain(); master.connect(ac.destination);
      noiseBuf = ac.createBuffer(1, ac.sampleRate * 0.5, ac.sampleRate);
      const ch = noiseBuf.getChannelData(0);
      for (let i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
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
const sfx = {
  shot() { burst(0.14, 4200, 260, 0.45); tone(220, 55, 0.1, 'square', 0.18); },
  hit() { tone(900, 500, 0.06, 'triangle', 0.18); },
  kill() { burst(0.22, 2500, 200, 0.35); tone(300, 60, 0.25, 'sawtooth', 0.12); },
  bite() { tone(1800, 900, 0.12, 'sawtooth', 0.15); tone(140, 60, 0.25, 'sawtooth', 0.25); },
  spit() { burst(0.2, 1500, 400, 0.2); },
  empty() { tone(1600, 1500, 0.03, 'square', 0.08); },
  reload() { tone(400, 700, 0.08, 'square', 0.08); tone(700, 1000, 0.08, 'square', 0.08, 0.5); },
  wave() { tone(330, 330, 0.16, 'triangle', 0.16); tone(495, 495, 0.22, 'triangle', 0.16, 0.18); },
};
const vibrate = (ms) => { try { navigator.vibrate && navigator.vibrate(ms); } catch { /* iOS non vibra */ } };
function setPos(node, x, y, z) {
  if (node.positionX) { node.positionX.value = x; node.positionY.value = y; node.positionZ.value = z; }
  else if (node.setPosition) node.setPosition(x, y, z);
}
function makeBuzz(K) {
  if (!ac) return null;
  try {
    const o = ac.createOscillator(); o.type = 'sawtooth'; o.frequency.value = K.base * rand(0.92, 1.08);
    const lfo = ac.createOscillator(); lfo.frequency.value = rand(5, 11);
    const lg = ac.createGain(); lg.gain.value = K.base * 0.07;
    lfo.connect(lg).connect(o.frequency);
    const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = K.base * 3; f.Q.value = 1.1;
    const g = ac.createGain(); g.gain.value = 0;
    const p = ac.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 0.5; p.rolloffFactor = 1.3;
    o.connect(f).connect(g).connect(p).connect(master);
    o.start(); lfo.start();
    return { o, lfo, g, p };
  } catch { return null; }
}
function stopBuzz(b) { if (!b) return; try { b.o.stop(); b.lfo.stop(); b.p.disconnect(); } catch { /* già fermo */ } }
const fwd = V(), upv = V();
function updateListener() {
  if (!ac) return;
  const L = ac.listener;
  fwd.set(0, 0, -1).applyQuaternion(camera.quaternion); upv.set(0, 1, 0).applyQuaternion(camera.quaternion);
  if (L.forwardX) {
    L.forwardX.value = fwd.x; L.forwardY.value = fwd.y; L.forwardZ.value = fwd.z;
    L.upX.value = upv.x; L.upY.value = upv.y; L.upZ.value = upv.z;
  } else if (L.setOrientation) L.setOrientation(fwd.x, fwd.y, fwd.z, upv.x, upv.y, upv.z);
  setPos(L, 0, EYE, 0);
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
  const spread = state !== 'play' || wave <= 2 ? D2R(75) : D2R(170);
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
function airPoint() { // un punto in aria attorno al giocatore, lontano dai muri
  for (let i = 0; i < 10; i++) {
    const a = viewYaw() + rand(-Math.PI * 0.75, Math.PI * 0.75), d = V(-Math.sin(a), rand(-0.35, 0.45), -Math.cos(a)).normalize();
    ray2.set(camera.position, d); ray2.far = 3;
    const h = ray2.intersectObjects(solids, false)[0];
    const dist = Math.min(rand(1.3, 2.4), h ? h.distance - 0.45 : 9);
    const q = camera.position.clone().addScaledVector(d, dist);
    if (dist > 0.8 && inHouse(q)) return q; // non fuori dall'anta aperta
  }
  return V(rand(-0.5, 0.5), EYE + 0.6, rand(-0.5, 0.5));
}
// la strada è libera da a a b?
const _seg = V();
function clearPath(a, b) {
  _seg.subVectors(b, a); const len = _seg.length();
  if (len < 0.2) return true;
  ray2.set(a, _seg.divideScalar(len)); ray2.far = len - 0.1;
  return !ray2.intersectObjects(solids, false)[0];
}
// nuova meta; se un muro è in mezzo passa prima vicino al giocatore, da cui si vede tutto
function goTo(f, spot) {
  f.spot = spot; f.flyT = 0; f.via = null;
  const dest = tmp.copy(spot.p).addScaledVector(spot.n, f.bodyOff);
  if (!clearPath(f.g.position, dest)) {
    const d = V(dest.x, 0, dest.z).normalize();
    f.via = V(d.x * 0.7 + rand(-0.15, 0.15), EYE + rand(-0.25, 0.35), d.z * 0.7 + rand(-0.15, 0.15));
  }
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
const inHouse = (p) => p.z > OPEN.z - ORIGIN.z + 0.25; // passata la vetrata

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
function surfaceHit(p, n) {
  decal(p, n, T.scorch, 0.12, 3);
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
function updateFx(dt) {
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
const wingGeo = new THREE.CircleGeometry(0.075, 20);
wingGeo.scale(0.42, 1, 1); wingGeo.rotateX(-Math.PI / 2); wingGeo.translate(0, 0, -0.068); // radice nell'origine, verso dietro
const geo = {
  thorax: new THREE.SphereGeometry(0.05, 16, 12),
  abdomen: new THREE.SphereGeometry(0.06, 18, 14),
  head: new THREE.SphereGeometry(0.036, 14, 10),
  eye: new THREE.SphereGeometry(0.03, 14, 10),
  leg: new THREE.CylinderGeometry(0.0055, 0.004, 0.075, 5).translate(0, -0.0375, 0),
  hit: new THREE.SphereGeometry(1, 10, 8),
  orb: new THREE.SphereGeometry(0.06, 14, 10),
  orbHit: new THREE.SphereGeometry(0.22, 10, 8),
};
const mat = {
  wing: std({ color: 0xd8e4f2, transparent: true, opacity: 0.38, side: THREE.DoubleSide, depthWrite: false, metalness: 0.2, roughness: 0.15 }),
  leg: std({ color: 0x0c0b0e, roughness: 0.6 }),
  flash: new THREE.MeshBasicMaterial({ color: 0xffffff }),
  hit: new THREE.MeshBasicMaterial({ visible: false }),
  orb: new THREE.MeshBasicMaterial({ color: 0xc8ff6a }),
  orbGlow: new THREE.SpriteMaterial({ map: T.glow, color: 0x7dff3a, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }),
};
const KINDS = {
  common: { hp: 2, scale: 1, speed: 1.5, wiggle: 1.3, dive: 0.35, bite: 8, pts: 100, r: 0.2, base: 190, vol: 0.06, land: [1.6, 3.6],
    body: std({ color: 0x16161b, roughness: 0.35, metalness: 0.35 }), thorax: std({ color: 0x3d3c44, roughness: 0.6 }),
    eye: std({ color: 0x8a1a0c, roughness: 0.2, emissive: 0x3a0500 }) },
  big: { hp: 4, scale: 1.45, speed: 1.05, wiggle: 0.8, dive: 0.12, bite: 12, pts: 200, r: 0.28, base: 120, vol: 0.08, land: [3.0, 5.0],
    body: std({ color: 0x1f7a44, roughness: 0.22, metalness: 0.85 }), thorax: std({ color: 0x2b9461, roughness: 0.3, metalness: 0.8 }),
    eye: std({ color: 0x9a2a12, roughness: 0.2, emissive: 0x3a0800 }) },
  tiny: { hp: 1, scale: 0.55, speed: 2.2, wiggle: 2.0, dive: 0.6, bite: 4, pts: 60, r: 0.15, base: 330, vol: 0.035, land: [0.8, 2.0],
    body: std({ color: 0x2b2520, roughness: 0.5 }), thorax: std({ color: 0x4a4036, roughness: 0.6 }),
    eye: std({ color: 0x9a3c12, roughness: 0.3, emissive: 0x2a0a00 }) },
};
const flies = [];
const orbs = [];
const targets = []; // mesh colpibili
const dropTarget = (m) => { const i = targets.indexOf(m); if (i >= 0) targets.splice(i, 1); };
const FLYING = new Set(['enter', 'fly', 'dive', 'retreat']);

function makeFly(kindName, pos) {
  const K = KINDS[kindName];
  const g = new THREE.Group();
  const parts = [];
  const add = (geom, material, parent, x, y, z, sx = 1, sy = 1, sz = 1) => {
    const m = new THREE.Mesh(geom, material); m.position.set(x, y, z); m.scale.set(sx, sy, sz); m.castShadow = true;
    parent.add(m); parts.push(m); return m;
  };
  add(geo.thorax, K.thorax, g, 0, 0, 0, 1, 0.85, 1.1);
  add(geo.abdomen, K.body, g, 0, -0.005, -0.1, 0.95, 0.72, 1.45);
  add(geo.head, K.body, g, 0, 0.004, 0.066);
  for (const s of [-1, 1]) add(geo.eye, K.eye, g, 0.026 * s, 0.014, 0.08, 0.9, 1.1, 1);
  const wings = [], legs = [];
  for (const s of [-1, 1]) {
    const piv = new THREE.Group(); piv.position.set(0.018 * s, 0.04, -0.005); g.add(piv);
    const w = new THREE.Mesh(wingGeo, mat.wing); w.rotation.y = -s * 0.9; piv.add(w);
    wings.push({ piv, w, s });
    for (const z of [0.026, 0, -0.026]) {
      const lp = new THREE.Group(); lp.position.set(0.024 * s, -0.012, z); g.add(lp);
      add(geo.leg, mat.leg, lp, 0, 0, 0);
      legs.push({ lp, s, z });
    }
  }
  const hb = new THREE.Mesh(geo.hit, mat.hit); hb.scale.setScalar(K.r / K.scale); g.add(hb);
  g.scale.setScalar(K.scale);
  g.position.copy(pos);
  const shadow = new THREE.Mesh(geoPlane, decalMat(T.shadow)); shadow.visible = false;
  scene.add(g, shadow);
  const f = {
    kind: kindName, K, g, parts, wings, legs, hb, shadow, hp: K.hp, state: 'fly', t: 0, vel: V(), spot: null, dest: V(), entry: null,
    inside: true, via: null, landT: 0, flyT: 0, ph: [rand(0, 6), rand(0, 6), rand(0, 6)], fr: [rand(1.5, 2.6), rand(1.2, 2.2), rand(1.7, 3)], flash: 0,
    buzz: makeBuzz(K), spits: 0, turnT: rand(0.4, 1), turn: 0, bodyOff: 0.052 * K.scale, diveT: 0,
  };
  hb.userData = { owner: f };
  targets.push(hb);
  flies.push(f);
  return f;
}
function setFlash(f, on) { for (const m of f.parts) { if (on) { if (!m.userData.m) m.userData.m = m.material; m.material = mat.flash; } else if (m.userData.m) m.material = m.userData.m; } }
function poseWings(f, flying, t) {
  for (const w of f.wings) {
    if (flying) { w.w.rotation.y = -w.s * 0.95; w.piv.rotation.z = w.s * (0.25 + Math.sin(t * 58) * 0.85); }
    else { w.w.rotation.y = -w.s * 0.22; w.piv.rotation.z = w.s * 0.06; }
  }
}
function poseLegs(f, mode, t) {
  for (const l of f.legs) {
    if (mode === 'fly') { l.lp.rotation.z = l.s * 0.35; l.lp.rotation.x = l.z > 0 ? -0.5 : 0.5; }
    else if (mode === 'dead') { l.lp.rotation.z = l.s * (0.5 + Math.sin(t * 25 + l.z * 90) * 0.4 * Math.max(0, 1 - t / 2)); l.lp.rotation.x = 0; }
    else { // posata: le zampe davanti si strofinano ogni tanto
      l.lp.rotation.z = l.s * 0.8;
      l.lp.rotation.x = l.z > 0 ? -0.45 + (Math.sin(t * 14) > 0.3 ? Math.sin(t * 22) * 0.35 : 0) : l.z < 0 ? 0.45 : 0;
    }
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
function takeOff(f, next) {
  const n = f.spot ? f.spot.n : UP;
  f.vel.copy(n).multiplyScalar(1.1).add(V(rand(-0.4, 0.4), rand(0, 0.3), rand(-0.4, 0.4)));
  f.g.position.addScaledVector(n, 0.02);
  if (next === 'dive') {
    f.state = 'dive'; f.diveT = 0;
    f.dest.set(rand(-0.12, 0.12), EYE + rand(-0.1, 0.05), rand(-0.12, 0.12));
  } else { f.state = 'fly'; goTo(f, pickSpot(f)); }
}
function updateFly(f, dt) {
  f.t += dt;
  const p = f.g.position, K = f.K;
  if (f.flash > 0) { f.flash -= dt; if (f.flash <= 0) setFlash(f, false); }
  let vol = 0;
  switch (f.state) {
    case 'enter': { // entra dalla finestra aperta, scende dal soppalco o arriva dalla cucina
      const dist = steer(f, f.entry, K.speed, K.wiggle * 0.3, dt);
      poseWings(f, true, f.t); poseLegs(f, 'fly', f.t);
      vol = K.vol;
      if (!f.inside && inHouse(p)) f.inside = true;
      if (dist < 0.2) { f.state = 'fly'; f.inside = true; goTo(f, f.spot); }
      break;
    }
    case 'fly': {
      f.flyT += dt;
      if (f.flyT > 7) goTo(f, pickSpot(f)); // incastrata: cambia meta
      if (f.via) { // prima il giro largo, poi la meta
        if (steer(f, f.via, K.speed, K.wiggle, dt) < 0.3) f.via = null;
        poseWings(f, true, f.t); poseLegs(f, 'fly', f.t);
        vol = K.vol;
        break;
      }
      f.dest.copy(f.spot.p).addScaledVector(f.spot.n, f.bodyOff);
      const dist = steer(f, f.dest, K.speed, K.wiggle, dt, 0.35);
      if (dist < 0.4) f.g.quaternion.slerp(f.spot.q, clamp(1 - dist / 0.4, 0, 1) * 0.5);
      poseWings(f, true, f.t); poseLegs(f, dist < 0.4 ? 'land' : 'fly', f.t);
      vol = K.vol;
      if (dist < 0.03) {
        p.copy(f.dest); f.g.quaternion.copy(f.spot.q); f.vel.set(0, 0, 0);
        f.state = 'landed'; f.t = 0; f.spits = 0;
        f.landT = rand(...K.land);
      }
      break;
    }
    case 'landed': {
      poseWings(f, false, f.t); poseLegs(f, 'land', f.t);
      f.turnT -= dt;
      if (f.turnT <= 0) { f.turnT = rand(0.5, 1.4); f.turn = rand(-0.5, 0.5); }
      if (Math.abs(f.turn) > 0.01) { // piccoli scatti girandosi sul posto
        const step = Math.sign(f.turn) * Math.min(Math.abs(f.turn), dt * 6);
        f.g.quaternion.premultiply(_q.setFromAxisAngle(f.spot.n, step)); f.turn -= step;
      }
      if (state === 'play' && f.kind === 'big' && f.spits < 2 && f.t > 0.9 + f.spits * 1.5) { spit(f); f.spits++; }
      if (f.t > f.landT) takeOff(f, state === 'play' && Math.random() < K.dive + wave * 0.02 ? 'dive' : 'fly');
      break;
    }
    case 'dive': { // all'attacco: punta alla faccia del giocatore
      f.diveT += dt;
      const dist = steer(f, f.dest, K.speed * 1.9, K.wiggle * 0.35, dt);
      poseWings(f, true, f.t); poseLegs(f, 'fly', f.t);
      vol = K.vol * 1.6;
      if (dist < 0.2 || f.diveT > 5 || state !== 'play') {
        if (dist < 0.2 && state === 'play') { hurt(K.bite); sfx.bite(); }
        f.state = 'retreat'; f.dest.copy(airPoint());
      }
      break;
    }
    case 'retreat': {
      const dist = steer(f, f.dest, K.speed * 1.2, K.wiggle, dt);
      poseWings(f, true, f.t); poseLegs(f, 'fly', f.t);
      vol = K.vol;
      if (dist < 0.25) { f.state = 'fly'; goTo(f, pickSpot(f)); }
      break;
    }
    case 'fall': { // colpita: cade a spirale su quello che c'è sotto
      f.vel.y -= 9.8 * dt;
      p.addScaledVector(f.vel, dt);
      f.g.rotateZ(dt * 9); f.g.rotateX(dt * 4);
      poseWings(f, false, f.t); poseLegs(f, 'dead', f.t);
      const gb = groundBelow(p);
      if (p.y <= gb.y + f.bodyOff) {
        p.y = gb.y + f.bodyOff; f.state = 'dead'; f.t = 0;
        f.g.quaternion.copy(surfaceQuat(gb.n.clone().negate(), forwardFor(UP)));
        decal(V(p.x, gb.y, p.z), gb.n, T.splat, 0.35 * K.scale, 6);
        shards(V(p.x, gb.y + 0.04, p.z), 0x5c6b1c, 5, 0.8);
      }
      break;
    }
    case 'dead': { // a zampe all'aria, poi sparisce
      poseLegs(f, 'dead', f.t);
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
  sh.visible = f.state === 'landed';
  if (sh.visible) {
    sh.position.copy(f.spot.p).addScaledVector(f.spot.n, 0.003);
    sh.quaternion.copy(qFromUp(f.spot.n));
    sh.scale.setScalar(0.26 * K.scale);
  }
  if (f.buzz) {
    setPos(f.buzz.p, p.x, p.y, p.z);
    f.buzz.g.gain.setTargetAtTime(vol, ac.currentTime, 0.05);
  }
}
function damageFly(f, point) {
  if (f.state === 'fall' || f.state === 'dead') return;
  f.hp -= 1;
  setFlash(f, true); f.flash = 0.07;
  hitMarker();
  shards(point, 0x9fc23a, 3, 1);
  if (f.hp > 0) { sfx.hit(); if (f.state === 'landed') takeOff(f, 'fly'); return; }
  const wasFlying = FLYING.has(f.state);
  const pts = f.K.pts + (wasFlying ? 50 : 0);
  addScore(pts); popText(wasFlying ? `+${pts} in volo` : `+${pts}`);
  sfx.kill(); vibrate(30);
  dropTarget(f.hb); stopBuzz(f.buzz); f.buzz = null;
  f.state = 'fall'; f.t = 0; f.inside = true;
  f.vel.multiplyScalar(0.25).add(V(0, 0.5, 0));
  if (f.spot && !wasFlying) f.g.position.addScaledVector(f.spot.n, 0.05);
  shards(point, 0x2b2a22, 6, 1.4);
}
function removeFly(f) {
  scene.remove(f.g, f.shadow); f.shadow.material.dispose();
  stopBuzz(f.buzz); dropTarget(f.hb);
  flies.splice(flies.indexOf(f), 1);
}
function spit(f) { // il moscone sputa una goccia d'acido verso il giocatore
  const m = new THREE.Mesh(geo.orb, mat.orb);
  const glow = new THREE.Sprite(mat.orbGlow); glow.scale.setScalar(0.4); m.add(glow);
  const hit = new THREE.Mesh(geo.orbHit, mat.hit); m.add(hit);
  f.g.updateMatrixWorld();
  m.position.copy(f.g.localToWorld(V(0, 0, 0.1)));
  scene.add(m);
  const o = { type: 'orb', m, hit, life: 9 };
  hit.userData = { owner: o };
  targets.push(hit); orbs.push(o);
  sfx.spit();
}
function killOrb(o, burstFx) {
  scene.remove(o.m); dropTarget(o.hit);
  orbs.splice(orbs.indexOf(o), 1);
  if (burstFx) { shards(o.m.position, 0x9fe03a, 6, 1.2); sfx.hit(); hitMarker(); addScore(20); popText('+20'); }
}
// da dove arrivano (coordinate del modello): partenza e primo punto in casa
const SOURCES = {
  window: (i) => { // da fuori, attraverso l'anta aperta
    const x = rand(OPEN.x0 + 0.25, OPEN.x1 - 0.25), y = rand(OPEN.y0 + 0.4, OPEN.y1 - 0.35);
    return [H(x, y + i * 0.03, OPEN.z - rand(0.6, 1.0)), H(x + rand(-0.15, 0.15), y + rand(-0.1, 0.1), OPEN.z + rand(0.7, 1.1))];
  },
  upstairs: (i) => [H(rand(31.6, 33.4), rand(3.95, 4.25) + i * 0.03, rand(-13.6, -13.1)), H(rand(32.2, 33.6), rand(4.1, 4.5), rand(-16.4, -17.0))],
  kitchen: (i) => [H(rand(32.2, 33.4), rand(0.95, 1.3) + i * 0.03, rand(-13.6, -13.2)), H(rand(32.3, 33.3), rand(1.1, 1.5), rand(-15.9, -16.3))],
};
function spawnFly(kind, from = 'window', i = 0) {
  const [start, entry] = SOURCES[from](i);
  const f = makeFly(kind, start);
  f.state = 'enter'; f.entry = entry; f.inside = from !== 'window'; f.spot = pickSpot(f);
  return f;
}

// ---------- partita ----------
let state = 'menu'; // menu | play | pause | over
let hp = 100, score = 0, wave = 1, queue = [], spawnT = 0, nextWaveT = 0, ambT = 0;
let ammo = 15, reloading = 0, cooldown = 0, firing = false;
const MAG = 15; // caricatore della Beretta M9
const ui = {
  hud: $('#hud'), hpbar: $('#hpbar'), score: $('#score'), wave: $('#wave'), ammo: $('#ammo'), banner: $('#banner'),
  hint: $('#hint'), vig: $('#vig'), gun: $('#gun'), flash: $('#flash'), cross: $('#cross'), arrows: $('#arrows'), pop: $('#pop'),
};
ui.ammo.innerHTML = Array.from({ length: MAG }, () => '<i></i>').join('');
const pips = [...ui.ammo.children];
function drawAmmo() { pips.forEach((p, i) => p.classList.toggle('off', i >= ammo)); $('#reload').textContent = reloading > 0 ? 'Ricarico…' : 'Ricarica'; }
function drawHud() { ui.hpbar.style.width = Math.max(0, hp) + '%'; ui.score.textContent = score; ui.wave.textContent = 'Ondata ' + wave; drawAmmo(); }
function addScore(n) { score += n; ui.score.textContent = score; }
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
function hurt(n) {
  hp -= n; drawHud(); vibrate(80);
  ui.vig.classList.add('on'); requestAnimationFrame(() => requestAnimationFrame(() => ui.vig.classList.remove('on')));
  if (hp <= 0) gameOver();
}

function startWave(n) {
  wave = n;
  const common = 3 + Math.round(n * 1.5);
  const big = n >= 3 ? Math.floor((n - 1) / 2) : 0;
  const swarms = n >= 4 ? Math.floor((n - 2) / 2) : 0;
  queue = [...Array(common).fill('common'), ...Array(big).fill('big'), ...Array(swarms).fill('swarm')].sort(() => Math.random() - 0.5);
  spawnT = 1.4;
  drawHud();
  banner('Ondata ' + n, n === 1 ? 'Entrano dalla finestra' : n === 2 ? 'Anche dal soppalco, alle tue spalle' : n === 3 ? 'E dalla cucina' : big ? 'Mosconi verdi: sputano acido' : swarms ? 'Sciame di moscerini' : '');
  sfx.wave();
}
const alive = () => flies.filter((f) => f.state !== 'fall' && f.state !== 'dead').length;
function spawnOne() {
  const what = queue.shift();
  const inside = wave >= 2 && Math.random() < (what === 'swarm' ? 0.8 : 0.4);
  const from = !inside ? 'window' : wave >= 3 && Math.random() < 0.5 ? 'kitchen' : 'upstairs';
  if (what === 'swarm') for (let i = 0; i < 5; i++) spawnFly('tiny', from, i);
  else spawnFly(what, from);
}
function clearFlies() {
  for (const f of [...flies]) removeFly(f);
  for (const o of [...orbs]) killOrb(o, false);
  targets.length = 0;
}
function newGame() {
  clearFlies();
  hp = 100; score = 0; ammo = MAG; reloading = 0; cooldown = 0; firing = false; nextWaveT = 0;
  pointers.clear();
  state = 'play';
  recenter();
  ui.hud.hidden = false;
  startWave(1);
}
function gameOver() {
  state = 'over'; firing = false; pointers.clear();
  for (const f of flies) if (f.buzz) f.buzz.g.gain.value = 0;
  const best = Math.max(score, store.get('best', 0)); store.set('best', best);
  $('#finalScore').textContent = score;
  $('#finalInfo').textContent = `Ondata ${wave} · record ${best}`;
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
  flashT = 0.05; recoil = 1;
  muzzleFlash.material.rotation = rand(0, 6.28); muzzleFlash.scale.setScalar(rand(0.06, 0.08));
  if (svgGun) { ui.gun.classList.remove('kick'); void ui.gun.getBoundingClientRect(); ui.gun.classList.add('kick'); ui.flash.classList.add('on'); }
  ray.setFromCamera(center, camera); ray.far = 30;
  const h = ray.intersectObjects(targets.concat(solids), false)[0];
  if (h) {
    const o = h.object.userData.owner;
    if (!o) surfaceHit(h.point, hitNormal(h, ray.ray.direction));
    else if (o.type === 'orb') killOrb(o, true);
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
  if (reloading > 0) { reloading -= dt; if (reloading <= 0) { reloading = 0; ammo = MAG; drawAmmo(); } }
  cooldown -= dt;
  const now = performance.now();
  for (const p of pointers.values()) { // col dito: tieni premuto fermo per la raffica
    if (!p.fire && !useGyro() && p.moved < 10 && now - p.t > 260) { p.fire = true; p.fired = true; updateFiring(); }
  }
  if (firing) shoot();

  if (queue.length) {
    spawnT -= dt;
    if (spawnT <= 0 && alive() < 7 + wave) { spawnOne(); spawnT = Math.max(0.7, 2.4 - wave * 0.16) * rand(0.7, 1.3); }
  } else if (!alive() && !orbs.length) {
    if (nextWaveT <= 0) { nextWaveT = 2.6; hp = Math.min(100, hp + 15); addScore(wave * 100); drawHud(); banner('Ondata superata', `+${wave * 100} · vita +15`); }
    nextWaveT -= dt;
    if (nextWaveT <= 0) { nextWaveT = 0; startWave(wave + 1); }
  }
  for (const f of [...flies]) { updateFly(f, dt); if (state !== 'play') return; }

  const target = V(0, EYE - 0.08, 0);
  for (const o of [...orbs]) {
    o.life -= dt;
    const d = target.clone().sub(o.m.position);
    const len = d.length();
    if (len < 0.3) { killOrb(o, false); hurt(12); sfx.bite(); continue; }
    if (o.life <= 0) { killOrb(o, false); continue; }
    o.m.position.addScaledVector(d.divideScalar(len), 2.0 * dt);
  }
}
function ambient(dt) { // nel menu qualche mosca gira per la casa
  ambT -= dt;
  if (ambT <= 0 && alive() < 3) { ambT = rand(1.5, 3); spawnFly('common'); }
  for (const f of [...flies]) updateFly(f, dt);
}

// ---------- frecce per le mosche fuori schermo ----------
const arrowPool = [];
const tmpA = V();
function updateArrows() {
  const W = window.innerWidth, H = window.innerHeight;
  let n = 0;
  if (state === 'play' || state === 'pause') {
    for (const f of flies) {
      if (f.state === 'fall' || f.state === 'dead') continue;
      tmpA.copy(f.g.position).applyMatrix4(camera.matrixWorldInverse);
      const proj = tmpA.clone().applyMatrix4(camera.projectionMatrix);
      if (tmpA.z < 0 && Math.abs(proj.x) < 0.95 && Math.abs(proj.y) < 0.95) continue;
      let ax = tmpA.x;
      const ay = tmpA.y;
      if (tmpA.z > 0 && Math.abs(ax) < 0.2) ax = ax >= 0 ? 0.2 : -0.2;
      const ang = Math.atan2(ay, ax);
      const rx = W / 2 - 30, ry = H / 2 - 90;
      const c = Math.cos(ang), s = Math.sin(ang);
      const k = Math.min(rx / Math.max(1e-3, Math.abs(c)), ry / Math.max(1e-3, Math.abs(s)));
      let el = arrowPool[n];
      if (!el) { el = document.createElement('i'); ui.arrows.appendChild(el); arrowPool.push(el); }
      el.hidden = false;
      el.className = f.state === 'dive' ? 'dv' : f.kind === 'big' ? 'sh' : '';
      el.style.transform = `translate(${W / 2 + c * k}px,${H / 2 - s * k}px) rotate(${-ang}rad)`;
      n++;
    }
  }
  for (let i = n; i < arrowPool.length; i++) arrowPool[i].hidden = true;
}

// ---------- input ----------
// Giroscopio: tocca per sparare (tieni premuto per la raffica), trascina in orizzontale per girarti.
// Dito: trascina per guardare, tocca per sparare, tieni premuto fermo per la raffica.
const touch = $('#touch');
const pointers = new Map();
let keyFire = false;
function updateFiring() { firing = keyFire || [...pointers.values()].some((p) => p.fire); }
touch.addEventListener('pointerdown', (e) => {
  if (state !== 'play') return;
  audio();
  const p = { x: e.clientX, y: e.clientY, moved: 0, t: performance.now(), fire: false, fired: false };
  pointers.set(e.pointerId, p);
  try { touch.setPointerCapture(e.pointerId); } catch { /* niente */ }
  if (useGyro()) { p.fire = p.fired = true; updateFiring(); shoot(); }
});
touch.addEventListener('pointermove', (e) => {
  const p = pointers.get(e.pointerId);
  if (!p || state !== 'play') return;
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  p.x = e.clientX; p.y = e.clientY; p.moved += Math.abs(dx) + Math.abs(dy);
  if (p.moved > 14 && p.fire) { p.fire = false; updateFiring(); } // è un trascinamento, non un colpo
  if (useGyro()) yawAdj -= dx * 0.005;
  else { lookYaw -= dx * 0.005; lookPitch = clamp(lookPitch - dy * 0.005, -1.35, 1.35); }
});
function endPointer(e) {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  pointers.delete(e.pointerId);
  if (e.type === 'pointerup' && !p.fired && p.moved < 10) shoot();
  updateFiring();
}
window.addEventListener('pointerup', endPointer);
window.addEventListener('pointercancel', endPointer);
$('#reload').addEventListener('click', () => { audio(); startReload(); });
window.addEventListener('keydown', (e) => {
  if (state !== 'play') return;
  if (e.code === 'Space') { e.preventDefault(); audio(); keyFire = true; updateFiring(); }
  else if (e.code === 'KeyR') startReload();
  else if (e.code === 'Escape' || e.code === 'KeyP') pause();
});
window.addEventListener('keyup', (e) => { if (e.code === 'Space') { keyFire = false; updateFiring(); } });

function bindSeg(el, get, set) {
  const btns = [...el.querySelectorAll('button')];
  const draw = () => btns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === get())));
  btns.forEach((b) => b.addEventListener('click', () => { set(b.dataset.v); saveSettings(); redrawAll(); }));
  draw();
  return draw;
}
const pickControl = (v) => { if (v === 'gyro') askGyro(); setControl(v); };
const redraw = [
  bindSeg($('#ctrlStart'), () => settings.control, pickControl),
  bindSeg($('#ctrlSet'), () => settings.control, pickControl),
];
function redrawAll() { redraw.forEach((f) => f()); }

const isIOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
if (isIOS && !standalone) $('#installNote').hidden = false;

$('#startBtn').addEventListener('click', async () => {
  audio(); // l'audio va sbloccato dentro il tocco
  if (settings.control === 'gyro') await askGyro();
  $('#startOv').hidden = true;
  newGame();
  setTimeout(() => {
    if (state === 'play' && settings.control === 'gyro' && !gyro) hint('Giroscopio non disponibile: trascina per guardare, tocca per sparare.');
  }, 1200);
});
function pause() {
  if (state !== 'play') return;
  state = 'pause'; keyFire = false; pointers.clear(); updateFiring(); redrawAll();
  if (ac) ac.suspend().catch(() => {});
  $('#pauseOv').hidden = false;
}
function resume() { $('#pauseOv').hidden = true; state = 'play'; audio(); }
$('#pauseBtn').addEventListener('click', pause);
$('#resumeBtn').addEventListener('click', resume);
$('#centerBtn').addEventListener('click', () => { recenter(); resume(); });
$('#quitBtn').addEventListener('click', () => { $('#pauseOv').hidden = true; toMenu(); });
$('#againBtn').addEventListener('click', () => { $('#overOv').hidden = true; audio(); newGame(); });
$('#menuBtn').addEventListener('click', () => { $('#overOv').hidden = true; toMenu(); });
function toMenu() {
  state = 'menu'; ui.hud.hidden = true;
  clearFlies(); menuYaw = viewYaw();
  redrawAll(); $('#startOv').hidden = false;
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

// ---------- ciclo ----------
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  updateView(dt);
  if (state === 'play') update(dt);
  else if (state === 'menu') ambient(dt);
  updateFx(state === 'pause' ? 0 : dt);
  if (bannerT > 0) { bannerT -= dt; if (bannerT <= 0) ui.banner.classList.remove('on'); }
  if (hmT > 0) { hmT -= dt; if (hmT <= 0) ui.cross.classList.remove('hit'); }
  if (flashT > 0) { flashT -= dt; if (svgGun) placeFlash(); if (flashT <= 0) ui.flash.classList.remove('on'); }
  updateListener();
  updateArrows();
  updateGun(state === 'pause' ? 0 : dt);
  renderer.clear();
  renderer.render(scene, camera);
  if (gunModel && state !== 'menu') { renderer.clearDepth(); renderer.render(gunScene, gunCam); }
}
resize();
requestAnimationFrame(frame);

if (/[?&]debug\b/.test(location.search)) {
  window.__dbg = {
    flies, orbs, camera, scene, world, settings, solids, V, spawnFly, GUN, placeGun, shotFx(t) { flashT = t; recoil = 1; }, fx: { muzzleFlash, shotLight, gunFlashLight },
    aim(v) { const d = v.clone().sub(camera.position); lookYaw = Math.atan2(-d.x, -d.z); lookPitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); },
    look(y, p) { lookYaw = y; lookPitch = p; },
    get state() { return state; }, get hp() { return hp; }, get score() { return score; },
  };
}
if ('serviceWorker' in navigator && location.protocol === 'https:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
