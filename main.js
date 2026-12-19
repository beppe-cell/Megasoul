// Intrusi: sparatutto per telefono (web app, nessuno store).
// Una cucina in 3D invasa da mosche giganti che volano e si posano su qualsiasi superficie:
// pavimento, muri, soffitto, mobili, frutta. Si mira girando il telefono (giroscopio: il
// giocatore ruota su se stesso) o trascinando il dito; si spara toccando lo schermo.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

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
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.autoClear = false; // si disegna prima la cucina, poi l'arma sopra
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x15101c);
const camera = new THREE.PerspectiveCamera(70, 1, 0.03, 40);
const EYE = 1.6; // altezza degli occhi del giocatore, fermo al centro della cucina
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
  floor: canvasTex(512, 512, (g) => { // piastrelle 30 cm, crema e cotto
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
      const [r, gg, b] = (i + j) % 2 ? [172, 94, 64] : [230, 218, 194];
      const v = rand(-7, 7);
      g.fillStyle = `rgb(${(r + v) | 0},${(gg + v) | 0},${(b + v) | 0})`;
      g.fillRect(i * 128, j * 128, 128, 128);
    }
    grain(g, 512, 512, 16);
    g.fillStyle = 'rgba(80,70,60,0.6)';
    for (let k = 0; k <= 4; k++) { g.fillRect(k * 128 - 2, 0, 4, 512); g.fillRect(0, k * 128 - 2, 512, 4); }
  }),
  plaster: canvasTex(256, 256, (g) => { g.fillStyle = '#fff'; g.fillRect(0, 0, 256, 256); grain(g, 256, 256, 14); }),
  tiles: canvasTex(256, 256, (g) => { // piastrelle diamantate 15 x 7,5 cm
    g.fillStyle = '#b8b2a6'; g.fillRect(0, 0, 256, 256);
    for (let r = 0; r < 8; r++) for (let c = -1; c < 4; c++) {
      const x = c * 64 + (r % 2) * 32, y = r * 32, v = rand(-6, 6);
      const gr = g.createLinearGradient(0, y, 0, y + 32);
      gr.addColorStop(0, `rgb(${250 + v},${249 + v},${244 + v})`); gr.addColorStop(1, `rgb(${224 + v},${223 + v},${216 + v})`);
      g.fillStyle = gr; g.fillRect(x + 2, y + 2, 60, 28);
    }
  }),
  granite: canvasTex(256, 256, (g) => {
    g.fillStyle = '#5f5c58'; g.fillRect(0, 0, 256, 256); grain(g, 256, 256, 30);
    for (let i = 0; i < 900; i++) {
      g.fillStyle = Math.random() < 0.5 ? 'rgba(20,18,16,0.6)' : 'rgba(210,205,195,0.5)';
      g.fillRect(rand(0, 256), rand(0, 256), rand(1, 3), rand(1, 3));
    }
  }),
  wood: canvasTex(512, 128, (g) => {
    g.fillStyle = '#93603a'; g.fillRect(0, 0, 512, 128);
    for (let i = 0; i < 70; i++) {
      const y = rand(0, 128), a = rand(0.06, 0.22), dark = Math.random() < 0.6;
      g.strokeStyle = dark ? `rgba(70,40,20,${a})` : `rgba(190,140,95,${a})`;
      g.lineWidth = rand(0.8, 2.6); g.beginPath();
      for (let x = 0; x <= 512; x += 16) { const yy = y + Math.sin(x / 512 * Math.PI * 4 + i) * 2.5; if (x === 0) g.moveTo(x, yy); else g.lineTo(x, yy); }
      g.stroke();
    }
    grain(g, 512, 128, 10);
  }),
  gingham: canvasTex(128, 128, (g) => {
    g.fillStyle = '#f6f1e7'; g.fillRect(0, 0, 128, 128);
    g.fillStyle = 'rgba(196,52,44,0.55)';
    for (let k = 0; k < 4; k++) { g.fillRect(k * 32, 0, 16, 128); g.fillRect(0, k * 32, 128, 16); }
  }),
  sky: canvasTex(1024, 700, (g, w, h) => { // il giardino visto dalla finestra
    const s = g.createLinearGradient(0, 0, 0, h * 0.5);
    s.addColorStop(0, '#5d9ee0'); s.addColorStop(1, '#d8ecf8');
    g.fillStyle = s; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 14; i++) {
      const x = rand(0, w), y = rand(h * 0.08, h * 0.34), r = rand(22, 52);
      g.fillStyle = 'rgba(255,255,255,0.75)';
      for (let k = 0; k < 5; k++) { g.beginPath(); g.arc(x + k * r * 0.6, y + Math.sin(k) * r * 0.2, r * rand(0.6, 1), 0, 7); g.fill(); }
    }
    const hill = (y0, amp, col, f) => {
      g.fillStyle = col; g.beginPath(); g.moveTo(0, h);
      for (let x = 0; x <= w; x += 8) g.lineTo(x, y0 - Math.sin(x * f + y0) * amp - Math.sin(x * f * 2.7) * amp * 0.4);
      g.lineTo(w, h); g.fill();
    };
    hill(h * 0.5, 18, '#9cb7a0', 0.006);
    hill(h * 0.56, 14, '#7fa36e', 0.009);
    for (let i = 0; i < 26; i++) {
      const x = rand(0, w), y = h * rand(0.57, 0.63), r = rand(14, 30);
      g.fillStyle = `rgb(${(50 + rand(0, 20)) | 0},${(92 + rand(0, 25)) | 0},${(52 + rand(0, 15)) | 0})`;
      g.beginPath(); g.arc(x, y - r, r, 0, 7); g.fill();
    }
    hill(h * 0.66, 6, '#86b25e', 0.004);
    hill(h * 0.8, 10, '#3f6e36', 0.02);
    grain(g, w, h, 6);
  }, false),
  painting: canvasTex(256, 184, (g, w, h) => { // natura morta con limoni
    g.fillStyle = '#d9a441'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#b5532f'; g.fillRect(0, h * 0.68, w, h * 0.32);
    g.fillStyle = '#2f5d8a'; g.beginPath(); g.ellipse(w * 0.32, h * 0.5, 34, 46, 0, 0, 7); g.fill();
    g.fillRect(w * 0.32 - 13, h * 0.14, 26, 30);
    for (const [x, y] of [[0.58, 0.68], [0.71, 0.72], [0.64, 0.58]]) {
      g.fillStyle = '#f4d23c'; g.beginPath(); g.ellipse(w * x, h * y, 22, 16, 0.3, 0, 7); g.fill();
      g.fillStyle = 'rgba(255,255,255,0.35)'; g.beginPath(); g.ellipse(w * x - 6, h * y - 5, 7, 4, 0.3, 0, 7); g.fill();
    }
    g.fillStyle = '#4f7a3a'; g.beginPath(); g.ellipse(w * 0.75, h * 0.55, 14, 6, -0.6, 0, 7); g.fill();
    grain(g, w, h, 18);
  }, false),
  clock: canvasTex(256, 256, (g) => {
    g.fillStyle = '#f7f3ea'; g.fillRect(0, 0, 256, 256);
    g.strokeStyle = '#222'; g.lineCap = 'round';
    for (let i = 0; i < 12; i++) {
      const a = i * Math.PI / 6, long = i % 3 === 0, r0 = long ? 82 : 94;
      g.lineWidth = long ? 9 : 5; g.beginPath();
      g.moveTo(128 + Math.sin(a) * r0, 128 - Math.cos(a) * r0); g.lineTo(128 + Math.sin(a) * 110, 128 - Math.cos(a) * 110); g.stroke();
    }
  }, false),
  shadow: radialTexture([[0, 'rgba(0,0,0,0.6)'], [0.45, 'rgba(0,0,0,0.32)'], [1, 'rgba(0,0,0,0)']]),
  scorch: radialTexture([[0, 'rgba(12,8,6,0.9)'], [0.3, 'rgba(30,20,16,0.55)'], [1, 'rgba(0,0,0,0)']]),
  splat: radialTexture([[0, 'rgba(70,90,20,0.9)'], [0.35, 'rgba(50,70,15,0.7)'], [0.6, 'rgba(35,45,10,0.35)'], [1, 'rgba(0,0,0,0)']]),
  glow: radialTexture([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,0.7)'], [1, 'rgba(255,255,255,0)']]),
};
function doorTex(upper) { // un'anta da 60 cm, stile shaker
  return canvasTex(128, 256, (g) => {
    g.fillStyle = '#4d7e78'; g.fillRect(0, 0, 128, 256);
    grain(g, 128, 256, 6);
    g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(0, 0, 3, 256); g.fillRect(125, 0, 3, 256);
    g.lineWidth = 3;
    g.strokeStyle = 'rgba(255,255,255,0.2)'; g.strokeRect(18, 18, 92, 220);
    g.strokeStyle = 'rgba(0,0,0,0.3)'; g.strokeRect(21, 21, 92, 220);
    const hy = upper ? 226 : 32;
    g.fillStyle = '#7a6331'; g.beginPath(); g.arc(64, hy + 1, 7, 0, 7); g.fill();
    g.fillStyle = '#d6b36a'; g.beginPath(); g.arc(64, hy, 6, 0, 7); g.fill();
  });
}

// ---------- materiali ----------
const std = (o) => new THREE.MeshStandardMaterial(o);
const M = {
  floor: std({ map: T.floor, roughness: 0.45 }),
  wall: std({ map: T.plaster, color: 0xeee2c2, roughness: 0.95 }),
  ceil: std({ map: T.plaster, color: 0xf6f2ea, roughness: 1 }),
  tiles: std({ map: T.tiles, roughness: 0.2 }),
  cab: std({ color: 0x4d7e78, roughness: 0.6 }),
  granite: std({ map: T.granite, roughness: 0.3 }),
  wood: std({ map: T.wood, roughness: 0.55 }),
  white: std({ color: 0xf2efe8, roughness: 0.35 }),
  trim: std({ color: 0xf4f1ea, roughness: 0.5 }),
  steel: std({ color: 0xc4c9cf, roughness: 0.25, metalness: 0.85 }),
  dark: std({ color: 0x1d1c20, roughness: 0.5 }),
  ovenGlass: std({ color: 0x141218, roughness: 0.08, metalness: 0.3 }),
  brass: std({ color: 0xd2a855, roughness: 0.3, metalness: 0.9 }),
  chair: std({ color: 0xb8462f, roughness: 0.5 }),
  door: std({ color: 0x3e5b74, roughness: 0.55 }),
  bin: std({ color: 0xb7bcc2, roughness: 0.35, metalness: 0.8, side: THREE.DoubleSide }),
  binIn: std({ color: 0x2c2620, roughness: 1 }),
  bowl: std({ color: 0x3f6fa8, roughness: 0.25, side: THREE.DoubleSide }),
  curtain: std({ map: T.gingham, roughness: 0.9, side: THREE.DoubleSide }),
  glass: std({ color: 0xcfe8ff, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide }),
  sky: new THREE.MeshBasicMaterial({ map: T.sky, toneMapped: false }),
  painting: std({ map: T.painting, roughness: 0.8 }),
  clock: std({ map: T.clock, roughness: 0.4 }),
  shade: std({ color: 0x2d4d48, roughness: 0.45, side: THREE.DoubleSide }),
  bulb: new THREE.MeshBasicMaterial({ color: 0xfff1c9, toneMapped: false }),
  pot: std({ color: 0xb4643c, roughness: 0.8 }),
  leaf: std({ color: 0x4f8a3c, roughness: 0.7 }),
};

// ---------- la cucina ----------
const R = { x: 3, z: 3.5, h: 2.8 }; // mezza larghezza, mezza profondità, altezza
const WIN = { x0: -0.75, x1: 0.75, y0: 1.05, y1: 2.15 }; // finestra nel muro davanti (z = -R.z)
const BIN = V(-2.45, 0, 2.95); // pattumiera: da qui escono le mosche
const world = new THREE.Group();
scene.add(world);
const solids = []; // superfici su cui le mosche si posano e che fermano i colpi
const blockers = []; // mobili che le mosche aggirano in volo
function put(mesh, { solid = true, block = false, cast = true, receive = true } = {}) {
  mesh.castShadow = cast; mesh.receiveShadow = receive;
  world.add(mesh);
  if (solid) solids.push(mesh);
  if (block) blockers.push(mesh);
  return mesh;
}
function boxX(x0, x1, y0, y1, z0, z1, material, opts) { // scatola dagli estremi
  const m = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), material);
  m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return put(m, opts);
}
function quad(w, h, material, tile, opts, off = [0, 0]) { // rettangolo con le texture in metri
  const geom = new THREE.PlaneGeometry(w, h);
  const uv = geom.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * w + off[0]) / tile[0], (uv.getY(i) * h + off[1]) / tile[1]);
  return put(new THREE.Mesh(geom, material), opts);
}
function cyl(rt, rb, h, x, y, z, material, opts, seg = 24, open = false) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg, 1, open), material);
  m.position.set(x, y, z);
  return put(m, opts);
}
function ball(r, x, y, z, material, opts, sy = 1) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), material);
  m.position.set(x, y, z); m.scale.y = sy;
  return put(m, opts);
}
const flat = { cast: false };
const deco = { solid: false };
const wallB = { block: true, cast: false }; // mobili a muro: niente ombre proiettate, meno lavoro per il telefono
const decoF = { solid: false, cast: false };

function frontMat(units, upper) {
  const t = doorTex(upper); t.repeat.set(units, 1);
  const f = std({ map: t, roughness: 0.6 });
  return [M.cab, M.cab, M.cab, M.cab, f, M.cab];
}
let clockHands = null;
function buildKitchen() {
  // pavimento, soffitto, muri
  quad(2 * R.x, 2 * R.z, M.floor, [1.2, 1.2], flat).rotation.x = -Math.PI / 2;
  const ceil = quad(2 * R.x, 2 * R.z, M.ceil, [2, 2], flat); ceil.rotation.x = Math.PI / 2; ceil.position.y = R.h;
  const back = quad(2 * R.x, R.h, M.wall, [1.5, 1.5], flat); back.rotation.y = Math.PI; back.position.set(0, R.h / 2, R.z);
  const left = quad(2 * R.z, R.h, M.wall, [1.5, 1.5], flat); left.rotation.y = Math.PI / 2; left.position.set(-R.x, R.h / 2, 0);
  const right = quad(2 * R.z, R.h, M.wall, [1.5, 1.5], flat); right.rotation.y = -Math.PI / 2; right.position.set(R.x, R.h / 2, 0);
  const front = (x0, x1, y0, y1) => quad(x1 - x0, y1 - y0, M.wall, [1.5, 1.5], flat, [x0, y0]).position.set((x0 + x1) / 2, (y0 + y1) / 2, -R.z);
  front(-R.x, WIN.x0, 0, R.h); front(WIN.x1, R.x, 0, R.h); front(WIN.x0, WIN.x1, 0, WIN.y0); front(WIN.x0, WIN.x1, WIN.y1, R.h);

  // finestra aperta sul giardino
  const zi = -R.z + 0.02, zo = -R.z - 0.16;
  boxX(WIN.x0, WIN.x0 + 0.05, WIN.y0, WIN.y1, zo, zi, M.trim, flat);
  boxX(WIN.x1 - 0.05, WIN.x1, WIN.y0, WIN.y1, zo, zi, M.trim, flat);
  boxX(WIN.x0, WIN.x1, WIN.y1 - 0.05, WIN.y1, zo, zi, M.trim, flat);
  boxX(WIN.x0 - 0.08, WIN.x1 + 0.08, WIN.y0 - 0.04, WIN.y0, zo, -R.z + 0.07, M.trim, flat); // davanzale
  boxX(WIN.x0 - 0.07, WIN.x0, WIN.y0 - 0.04, WIN.y1 + 0.07, -R.z, -R.z + 0.02, M.trim, flat);
  boxX(WIN.x1, WIN.x1 + 0.07, WIN.y0 - 0.04, WIN.y1 + 0.07, -R.z, -R.z + 0.02, M.trim, flat);
  boxX(WIN.x0, WIN.x1, WIN.y1, WIN.y1 + 0.07, -R.z, -R.z + 0.02, M.trim, flat);
  const sw = (WIN.x1 - WIN.x0 - 0.1) / 2, sh = WIN.y1 - WIN.y0 - 0.06;
  for (const s of [-1, 1]) { // due ante aperte verso l'esterno
    const g = new THREE.Group();
    g.position.set(s < 0 ? WIN.x0 + 0.05 : WIN.x1 - 0.05, WIN.y0 + 0.01, -R.z - 0.12);
    g.rotation.y = s < 0 ? D2R(68) : D2R(-68);
    const bar = (w, h, x, y) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.04), M.trim); m.position.set(x, y, 0); g.add(m); };
    const d = -s;
    bar(0.04, sh, d * 0.02, sh / 2); bar(0.04, sh, d * (sw - 0.02), sh / 2);
    bar(sw, 0.04, d * sw / 2, 0.02); bar(sw, 0.04, d * sw / 2, sh - 0.02); bar(sw, 0.03, d * sw / 2, sh / 2);
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh), M.glass); gl.position.set(d * sw / 2, sh / 2, 0); g.add(gl);
    world.add(g);
  }
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(5, 3.4), M.sky); sky.position.set(0, 1.6, -7.5); world.add(sky);
  for (const s of [-1, 1]) { // tende a quadretti
    const geom = new THREE.PlaneGeometry(0.34, 1.3, 18, 1);
    const p = geom.attributes.position, uv = geom.attributes.uv;
    for (let i = 0; i < p.count; i++) { p.setZ(i, 0.025 + Math.sin(p.getX(i) / 0.34 * Math.PI * 2 * 3) * 0.022); uv.setXY(i, uv.getX(i) * 1.6, uv.getY(i) * 6); }
    geom.computeVertexNormals();
    const c = put(new THREE.Mesh(geom, M.curtain));
    c.position.set(s * (WIN.x1 + 0.03), 1.66, -R.z + 0.05);
  }
  const rod = cyl(0.012, 0.012, 1.9, 0, 2.34, -R.z + 0.06, M.brass, decoF); rod.rotation.z = Math.PI / 2;

  // mobili bassi, piano, lavello, forno
  boxX(-2.25, R.x, 0, 0.09, -R.z, -2.95, M.dark, { block: true, cast: false });
  boxX(-2.25, R.x, 0.09, 0.88, -R.z, -2.9, frontMat(9, false), wallB);
  boxX(-2.28, R.x, 0.88, 0.92, -R.z, -2.86, M.granite, wallB);
  const sink = quad(0.8, 0.42, std({ color: 0x8d949b, roughness: 0.3, metalness: 0.7 }), [1, 1], flat);
  sink.rotation.x = -Math.PI / 2; sink.position.set(0, 0.922, -3.17);
  cyl(0.018, 0.018, 0.3, 0, 1.07, -3.42, M.steel, decoF);
  const spout = cyl(0.016, 0.016, 0.2, 0, 1.21, -3.33, M.steel, decoF); spout.rotation.x = Math.PI / 2;
  boxX(1.48, 2.08, 0.16, 0.74, -2.9, -2.885, M.ovenGlass, decoF);
  boxX(1.56, 2.0, 0.66, 0.68, -2.885, -2.86, M.steel, decoF);
  for (const [x, z] of [[1.62, -3.32], [1.94, -3.32], [1.62, -3.05], [1.94, -3.05]]) {
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.075, 0.012, 8, 28), M.dark);
    r.rotation.x = Math.PI / 2; r.position.set(x, 0.925, z); put(r, decoF);
  }
  // pensili
  boxX(-2.25, -1.0, 1.5, 2.25, -R.z, -3.15, frontMat(2, true), wallB);
  boxX(1.0, R.x, 1.5, 2.25, -R.z, -3.15, frontMat(3, true), wallB);
  // rivestimento di piastrelle
  const zt = -R.z + 0.003;
  quad(1.43, 0.58, M.tiles, [0.6, 0.6], flat, [-2.25, 0.92]).position.set(-1.535, 1.21, zt);
  quad(2.18, 0.58, M.tiles, [0.6, 0.6], flat, [0.82, 0.92]).position.set(1.91, 1.21, zt);
  quad(1.64, 0.09, M.tiles, [0.6, 0.6], flat, [-0.82, 0.92]).position.set(0, 0.965, zt);

  // frigorifero
  boxX(-R.x, -2.3, 0, 1.95, -R.z, -2.82, M.white, wallB);
  boxX(-2.97, -2.33, 1.28, 1.295, -2.825, -2.815, M.dark, { solid: false, cast: false });
  boxX(-2.42, -2.39, 1.38, 1.78, -2.82, -2.78, M.steel, decoF);
  boxX(-2.42, -2.39, 0.85, 1.2, -2.82, -2.78, M.steel, decoF);
  [0xe74c3c, 0xf1c40f, 0x3498db].forEach((c, i) => boxX(-2.85 + i * 0.12, -2.79 + i * 0.12, 1.5 + (i % 2) * 0.1, 1.56 + (i % 2) * 0.1,
    -2.82, -2.81, std({ color: c, roughness: 0.4 }), decoF));

  // tavolo con la frutta e due sedie
  boxX(0.8, 2.2, 0.72, 0.76, 1.05, 1.95, M.wood, { block: true });
  for (const [x, z] of [[0.85, 1.1], [2.15, 1.1], [0.85, 1.9], [2.15, 1.9]]) boxX(x - 0.025, x + 0.025, 0, 0.72, z - 0.025, z + 0.025, M.wood);
  const bowl = new THREE.Mesh(new THREE.SphereGeometry(0.17, 28, 12, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), M.bowl);
  bowl.scale.y = 0.5; bowl.position.set(1.5, 0.845, 1.5); put(bowl);
  ball(0.06, 1.45, 0.86, 1.46, std({ color: 0xf08a24, roughness: 0.55 }));
  ball(0.058, 1.57, 0.86, 1.53, std({ color: 0xb8322a, roughness: 0.35 }));
  ball(0.055, 1.49, 0.9, 1.57, std({ color: 0xf2d43a, roughness: 0.45 }), {}, 0.8);
  ball(0.05, 1.56, 0.88, 1.42, std({ color: 0x8bc34a, roughness: 0.35 }));
  const chair = (cx, cz, backDir) => {
    boxX(cx - 0.21, cx + 0.21, 0.43, 0.47, cz - 0.21, cz + 0.21, M.chair, { block: true });
    for (const dx of [-0.18, 0.18]) for (const dz of [-0.18, 0.18]) boxX(cx + dx - 0.018, cx + dx + 0.018, 0, 0.43, cz + dz - 0.018, cz + dz + 0.018, M.chair);
    const bz = cz + backDir * 0.195;
    for (const dx of [-0.18, 0.18]) boxX(cx + dx - 0.018, cx + dx + 0.018, 0.47, 0.92, bz - 0.018, bz + 0.018, M.chair);
    boxX(cx - 0.21, cx + 0.21, 0.8, 0.92, bz - 0.016, bz + 0.016, M.chair, { block: true });
  };
  chair(1.5, 0.72, -1); chair(1.5, 2.28, 1);

  // pattumiera col coperchio aperto
  cyl(0.22, 0.19, 0.56, BIN.x, 0.28, BIN.z, M.bin, {}, 28, true);
  const junk = new THREE.Mesh(new THREE.CircleGeometry(0.2, 24), M.binIn); junk.rotation.x = -Math.PI / 2; junk.position.set(BIN.x, 0.3, BIN.z); put(junk, flat);
  const lidG = new THREE.Group(); lidG.position.set(BIN.x, 0.57, BIN.z + 0.22); lidG.rotation.x = 1.75; world.add(lidG);
  const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.235, 0.235, 0.025, 28), M.bin); lid.position.set(0, 0, -0.22); lid.castShadow = true; lidG.add(lid); solids.push(lid);

  // porta e battiscopa
  boxX(R.x - 0.035, R.x, 0, 2.05, 1.7, 2.6, M.door, flat);
  boxX(R.x - 0.045, R.x - 0.035, 1.12, 1.9, 1.82, 2.48, M.door, flat);
  boxX(R.x - 0.045, R.x - 0.035, 0.15, 0.95, 1.82, 2.48, M.door, flat);
  ball(0.035, R.x - 0.08, 1.0, 1.8, M.brass, decoF);
  boxX(R.x - 0.02, R.x, 0, 2.13, 1.62, 1.7, M.trim, flat); boxX(R.x - 0.02, R.x, 0, 2.13, 2.6, 2.68, M.trim, flat);
  boxX(R.x - 0.02, R.x, 2.05, 2.13, 1.7, 2.6, M.trim, flat);
  boxX(-R.x, R.x, 0, 0.09, R.z - 0.015, R.z, M.trim, flat);
  boxX(-R.x, -R.x + 0.015, 0, 0.09, -2.82, R.z, M.trim, flat);
  boxX(R.x - 0.015, R.x, 0, 0.09, -2.9, 1.62, M.trim, flat); boxX(R.x - 0.015, R.x, 0, 0.09, 2.68, R.z, M.trim, flat);

  // orologio, mensola con barattoli, quadro
  const face = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.04, 40), [M.dark, M.dark, M.clock]);
  face.rotation.x = Math.PI / 2; face.position.set(-0.6, 2.05, R.z - 0.02); put(face, flat);
  clockHands = [];
  for (const [len, wid] of [[0.1, 0.014], [0.15, 0.01], [0.16, 0.004]]) {
    const geom = new THREE.BoxGeometry(wid, len, 0.004); geom.translate(0, len / 2 - 0.02, 0);
    const h = new THREE.Mesh(geom, len > 0.155 ? std({ color: 0xc0392b }) : M.dark);
    h.position.set(-0.6, 2.05, R.z - 0.045 - clockHands.length * 0.004); world.add(h); clockHands.push(h);
  }
  boxX(0.6, 1.8, 1.5, 1.53, R.z - 0.22, R.z, M.wood, wallB);
  [[0.8, 0xc98a3a], [1.0, 0x7aa35a], [1.2, 0xd9c7a0]].forEach(([x, c]) => {
    cyl(0.055, 0.055, 0.16, x, 1.61, R.z - 0.11, std({ color: c, roughness: 0.25 }), flat);
    cyl(0.058, 0.058, 0.025, x, 1.7, R.z - 0.11, M.brass, flat);
  });
  cyl(0.07, 0.055, 0.12, 1.55, 1.59, R.z - 0.11, M.pot, flat);
  ball(0.11, 1.55, 1.72, R.z - 0.11, M.leaf, flat, 0.8);
  boxX(-R.x, -R.x + 0.03, 1.25, 1.85, 0.1, 0.9, M.wood, flat);
  const pic = quad(0.7, 0.5, M.painting, [0.7, 0.5], flat); pic.rotation.y = Math.PI / 2; pic.position.set(-R.x + 0.032, 1.55, 0.5);

  // lampadario: unica luce che fa ombre
  cyl(0.006, 0.006, 0.3, 0, 2.65, 0, M.dark, { solid: false, cast: false });
  cyl(0.03, 0.26, 0.2, 0, 2.42, 0, M.shade, { solid: false, cast: false }, 32, true);
  ball(0.05, 0, 2.36, 0, M.bulb, { solid: false, cast: false });
}
buildKitchen();

const hemi = new THREE.HemisphereLight(0xfff3e0, 0xd9cab2, 0.45);
const lamp = new THREE.PointLight(0xffdcaa, 7, 0, 2);
lamp.position.set(0, 2.3, 0);
lamp.castShadow = true;
lamp.shadow.mapSize.set(1024, 1024);
lamp.shadow.bias = -0.002;
lamp.shadow.normalBias = 0.01;
lamp.shadow.camera.near = 0.05; lamp.shadow.camera.far = 10;
const sun = new THREE.DirectionalLight(0xe6f1ff, 1.2);
sun.position.set(0.5, 4, -8); sun.target.position.set(0, 0.6, 2);
world.add(hemi, lamp, sun, sun.target);
// luce riflessa: la cucina stessa, fotografata una volta all'altezza degli occhi
world.position.y = -EYE; world.updateMatrixWorld(true);
{
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(scene, 0.04).texture;
  pmrem.dispose();
}
world.position.y = 0; world.updateMatrixWorld(true);
// ---------- arma in prima persona ----------
// Scena a parte disegnata sopra la cucina (non entra nei muri), con le stesse luci e riflessi.
const gunScene = new THREE.Scene();
gunScene.environment = scene.environment;
const gunCam = new THREE.PerspectiveCamera(60, 1, 0.01, 5);
const viewRoot = new THREE.Group(); // segue la testa del giocatore
const gunPivot = new THREE.Group(); // posa a riposo + rinculo + ricarica + oscillazione
viewRoot.add(gunPivot); gunScene.add(viewRoot);
gunScene.add(new THREE.HemisphereLight(0xfff3e0, 0xd9cab2, 0.45));
{
  const l = new THREE.PointLight(0xffdcaa, 7, 0, 2); l.position.copy(lamp.position); gunScene.add(l);
  const d = new THREE.DirectionalLight(0xe6f1ff, 1.2); d.position.copy(sun.position); d.target.position.copy(sun.target.position);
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
const shotLight = new THREE.PointLight(0xffb060, 0, 6, 2); scene.add(shotLight); // il lampo illumina la cucina
let gunModel = null, svgGun = false;
new GLTFLoader().load('assets/weapons/m9.glb', (g) => {
  gunModel = g.scene;
  gunPivot.add(gunModel);
}, undefined, () => { svgGun = true; $('#gun').hidden = false; }); // senza modello resta la pistola disegnata
const gunRest = V();
// posa a riposo: punto dello schermo dove sta l'impugnatura (-1..1), grandezza, rotazioni
const GUN = { ax: 0.45, ay: -0.68, size: 0.3, rx: 0.02, ry: 0.5, rz: 0.16, fovK: 0.62 }; // fovK: campo visivo dell'arma rispetto alla cucina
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

const avoid = blockers.map((m) => {
  const b = new THREE.Box3().setFromObject(m).expandByScalar(0.04);
  if (b.min.y < 0.1) b.min.y = -5; // mai spinte sotto il pavimento
  return b;
});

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
    ray2.set(eye, d); ray2.far = 12;
    const h = ray2.intersectObjects(solids, false)[0];
    if (!h || h.distance < 1.1) continue;
    if (flies.some((f) => f !== self && f.spot && f.spot.p.distanceToSquared(h.point) < 0.09)) continue;
    const n = hitNormal(h, d);
    return { p: h.point.clone(), n, q: surfaceQuat(n, forwardFor(n)) };
  }
  const a = viewYaw() + rand(-0.6, 0.6), dist = rand(1.5, 2.5);
  return { p: V(-Math.sin(a) * dist, 0, -Math.cos(a) * dist), n: UP.clone(), q: surfaceQuat(UP, forwardFor(UP)) };
}
function airPoint() {
  const a = viewYaw() + rand(-Math.PI * 0.75, Math.PI * 0.75), d = rand(1.3, 2.6);
  return V(-Math.sin(a) * d, rand(0.9, 2.2), -Math.cos(a) * d);
}
function groundBelow(p) { // dove cade una mosca colpita
  ray2.set(V(p.x, p.y + 0.02, p.z), V(0, -1, 0)); ray2.far = 4;
  const h = ray2.intersectObjects(solids, false)[0];
  return h ? { y: h.point.y, n: hitNormal(h, V(0, -1, 0)) } : { y: 0, n: UP.clone() };
}
const inRoom = (p) => Math.abs(p.x) < R.x - 0.06 && Math.abs(p.z) < R.z - 0.06 && p.y > 0.05 && p.y < R.h - 0.05;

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
    inside: true, landT: 0, flyT: 0, ph: [rand(0, 6), rand(0, 6), rand(0, 6)], fr: [rand(1.5, 2.6), rand(1.2, 2.2), rand(1.7, 3)], flash: 0,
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
function steer(f, dest, speed, wiggle, dt) {
  const p = f.g.position;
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
  if (f.inside) { // dentro la stanza, attorno ai mobili
    p.x = clamp(p.x, -R.x + 0.05, R.x - 0.05); p.y = clamp(p.y, 0.05, R.h - 0.05); p.z = clamp(p.z, -R.z + 0.05, R.z - 0.05);
    for (const b of avoid) {
      if (!b.containsPoint(p)) continue;
      const d = [p.x - b.min.x, b.max.x - p.x, p.y - b.min.y, b.max.y - p.y, p.z - b.min.z, b.max.z - p.z];
      const k = d.indexOf(Math.min(...d));
      if (k === 0) p.x = b.min.x; else if (k === 1) p.x = b.max.x; else if (k === 2) p.y = b.min.y;
      else if (k === 3) p.y = b.max.y; else if (k === 4) p.z = b.min.z; else p.z = b.max.z;
    }
  }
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
  } else { f.state = 'fly'; f.flyT = 0; f.spot = pickSpot(f); }
}
function updateFly(f, dt) {
  f.t += dt;
  const p = f.g.position, K = f.K;
  if (f.flash > 0) { f.flash -= dt; if (f.flash <= 0) setFlash(f, false); }
  let vol = 0;
  switch (f.state) {
    case 'enter': { // entra dalla finestra o esce dalla pattumiera
      const dist = steer(f, f.entry, K.speed, K.wiggle * 0.3, dt);
      poseWings(f, true, f.t); poseLegs(f, 'fly', f.t);
      vol = K.vol;
      if (!f.inside && inRoom(p)) f.inside = true;
      if (dist < 0.2) { f.state = 'fly'; f.inside = true; f.flyT = 0; }
      break;
    }
    case 'fly': {
      f.flyT += dt;
      if (f.flyT > 7) { f.spot = pickSpot(f); f.flyT = 0; } // incastrata: cambia meta
      f.dest.copy(f.spot.p).addScaledVector(f.spot.n, f.bodyOff);
      const dist = steer(f, f.dest, K.speed, K.wiggle, dt);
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
      if (dist < 0.25) { f.state = 'fly'; f.flyT = 0; f.spot = pickSpot(f); }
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
  // ombra di contatto sotto le mosche posate (quella in volo la fa il lampadario)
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
function spawnFly(kind, fromBin, i = 0) {
  let start, entry;
  if (fromBin) {
    start = V(BIN.x + rand(-0.08, 0.08), 0.36 + i * 0.03, BIN.z + rand(-0.08, 0.08));
    entry = V(BIN.x + rand(0.1, 0.5), rand(1.0, 1.5), BIN.z - rand(0.3, 0.7));
  } else {
    start = V(rand(-0.4, 0.4), rand(1.35, 1.85), -R.z - rand(0.5, 0.9));
    entry = V(start.x * 0.8 + rand(-0.15, 0.15), start.y + rand(-0.15, 0.15), -R.z + rand(0.6, 1.0));
  }
  const f = makeFly(kind, start);
  f.state = 'enter'; f.entry = entry; f.inside = fromBin; f.spot = pickSpot(f);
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
  banner('Ondata ' + n, n === 1 ? 'Entrano dalla finestra' : n === 2 ? 'Anche dalla pattumiera' : big ? 'Mosconi verdi: sputano acido' : swarms ? 'Sciame di moscerini' : '');
  sfx.wave();
}
const alive = () => flies.filter((f) => f.state !== 'fall' && f.state !== 'dead').length;
function spawnOne() {
  const what = queue.shift();
  const fromBin = wave >= 2 && Math.random() < (what === 'swarm' ? 0.8 : 0.35);
  if (what === 'swarm') for (let i = 0; i < 5; i++) spawnFly('tiny', fromBin, i);
  else spawnFly(what, fromBin);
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
function ambient(dt) { // nel menu qualche mosca gira per la cucina
  ambT -= dt;
  if (ambT <= 0 && alive() < 3) { ambT = rand(1.5, 3); spawnFly('common', false); }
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
  const d = new Date(), sec = d.getSeconds() + d.getMilliseconds() / 1000, min = d.getMinutes() + sec / 60;
  clockHands[0].rotation.z = ((d.getHours() % 12) + min / 60) / 12 * Math.PI * 2;
  clockHands[1].rotation.z = min / 60 * Math.PI * 2;
  clockHands[2].rotation.z = Math.floor(sec) / 60 * Math.PI * 2;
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
    flies, orbs, camera, settings, solids, V, spawnFly, GUN, placeGun, shotFx(t) { flashT = t; recoil = 1; }, fx: { muzzleFlash, shotLight, gunFlashLight },
    aim(v) { const d = v.clone().sub(camera.position); lookYaw = Math.atan2(-d.x, -d.z); lookPitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); },
    look(y, p) { lookYaw = y; lookPitch = p; },
    get state() { return state; }, get hp() { return hp; }, get score() { return score; },
  };
}
if ('serviceWorker' in navigator && location.protocol === 'https:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
