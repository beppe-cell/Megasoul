// Intrusi: sparatutto in realtà aumentata per telefono (web app, nessuno store).
// Fotocamera posteriore come sfondo, giroscopio per l'orientamento (3 gradi di libertà:
// il giocatore resta fermo e ruota su se stesso), pavimento virtuale all'altezza del telefono.
import * as THREE from 'three';

const $ = (s) => document.querySelector(s);
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const D2R = THREE.MathUtils.degToRad;

// ---------- impostazioni (solo comodità del singolo giocatore) ----------
const store = {
  get(k, d) { try { const v = localStorage.getItem('intrusi.' + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('intrusi.' + k, JSON.stringify(v)); } catch { /* niente */ } },
};
const settings = Object.assign({ height: 1.35, fovLong: 64, latency: 60, space: 'stanza', grid: false }, store.get('settings', {}));
const saveSettings = () => store.set('settings', settings);
const SPACE = {
  stanza: { spawn: [3.0, 4.6], grunt: [0.42, 0.62], shooterStop: 2.6, gruntStop: 1.15, orb: 2.2 },
  grande: { spawn: [6.5, 10.5], grunt: [0.8, 1.15], shooterStop: 4.8, gruntStop: 1.35, orb: 3.4 },
};

// ---------- scena ----------
const video = $('#cam');
const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setClearColor(0x000000, 0);
renderer.localClippingEnabled = true;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 1, 0.05, 80);
const hemi = new THREE.HemisphereLight(0xdfe8ff, 0x2a2233, 2.0);
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(2, 6, 3);
scene.add(hemi, sun);

const floorClip = [new THREE.Plane(new THREE.Vector3(0, 1, 0), 0)]; // niente sotto il pavimento

function radialTexture(stops) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  for (const [o, col] of stops) gr.addColorStop(o, col);
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const texShadow = radialTexture([[0, 'rgba(0,0,0,0.62)'], [0.45, 'rgba(0,0,0,0.38)'], [1, 'rgba(0,0,0,0)']]);
const texScorch = radialTexture([[0, 'rgba(10,8,12,0.75)'], [0.35, 'rgba(30,20,30,0.45)'], [1, 'rgba(0,0,0,0)']]);
const texGlow = radialTexture([[0, 'rgba(255,255,255,1)'], [0.25, 'rgba(255,255,255,0.7)'], [1, 'rgba(255,255,255,0)']]);

const geo = {
  plane: new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
  ring: new THREE.RingGeometry(0.36, 0.5, 48).rotateX(-Math.PI / 2),
  gruntBody: new THREE.CapsuleGeometry(0.3, 0.34, 6, 14),
  shooterBody: new THREE.CapsuleGeometry(0.25, 0.6, 6, 14),
  eyeG: new THREE.SphereGeometry(0.11, 18, 12),
  eyeS: new THREE.SphereGeometry(0.085, 18, 12),
  socket: new THREE.CylinderGeometry(0.15, 0.17, 0.08, 20).rotateX(Math.PI / 2),
  leg: new THREE.CapsuleGeometry(0.065, 0.32, 4, 8),
  foot: new THREE.BoxGeometry(0.13, 0.06, 0.22),
  arm: new THREE.CapsuleGeometry(0.05, 0.36, 4, 8),
  claw: new THREE.ConeGeometry(0.06, 0.16, 8).rotateX(Math.PI),
  cannon: new THREE.CylinderGeometry(0.07, 0.09, 0.42, 14).rotateX(Math.PI / 2),
  spike: new THREE.ConeGeometry(0.05, 0.2, 6),
  hitG: new THREE.CapsuleGeometry(0.4, 0.6, 2, 8),
  hitS: new THREE.CapsuleGeometry(0.36, 0.9, 2, 8),
  hitEye: new THREE.SphereGeometry(0.17, 10, 8),
  orb: new THREE.SphereGeometry(0.09, 16, 12),
  orbHit: new THREE.SphereGeometry(0.26, 10, 8),
  shard: new THREE.BoxGeometry(0.06, 0.06, 0.06),
};
const std = (o) => new THREE.MeshStandardMaterial(Object.assign({ clippingPlanes: floorClip }, o));
const mat = {
  grunt: std({ color: 0x2b2340, roughness: 0.5, metalness: 0.25 }),
  shooter: std({ color: 0x47241d, roughness: 0.45, metalness: 0.35 }),
  limb: std({ color: 0x15111d, roughness: 0.75 }),
  socket: std({ color: 0x0b0910, roughness: 0.3, metalness: 0.6 }),
  eyeG: std({ color: 0xa8fbff, emissive: 0x35e6ff, emissiveIntensity: 2.4 }),
  eyeS: std({ color: 0xffd2a0, emissive: 0xff7a1a, emissiveIntensity: 2.4 }),
  flash: new THREE.MeshBasicMaterial({ color: 0xffffff, clippingPlanes: floorClip }),
  hit: new THREE.MeshBasicMaterial({ visible: false }),
  shadow: new THREE.MeshBasicMaterial({ map: texShadow, transparent: true, depthWrite: false }),
  orb: new THREE.MeshBasicMaterial({ color: 0xffb070 }),
  orbGlow: new THREE.SpriteMaterial({ map: texGlow, color: 0xff7a1a, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }),
};

// griglia di calibrazione: deve restare incollata al pavimento reale mentre ruoti
const calib = new THREE.Group();
{
  const grid = new THREE.GridHelper(16, 16, 0x35e6ff, 0x35e6ff);
  grid.material.transparent = true; grid.material.opacity = 0.35; grid.position.y = 0.002;
  calib.add(grid);
  for (const r of [1, 2, 3]) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(r - 0.02, r + 0.02, 96).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0xff7a1a, transparent: true, opacity: 0.8, depthWrite: false }));
    ring.position.y = 0.004; calib.add(ring);
  }
}
scene.add(calib);

// ---------- orientamento dal giroscopio, con ritardo pari a quello della fotocamera ----------
const samples = []; // { t, q }
let gyro = false;
const zee = new THREE.Vector3(0, 0, 1);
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
  const q = new THREE.Quaternion();
  eul.set(D2R(e.beta), D2R(e.alpha), -D2R(e.gamma), 'YXZ');
  q.setFromEuler(eul).multiply(qx).multiply(qz.setFromAxisAngle(zee, -screenAngle()));
  samples.push({ t: performance.now(), q });
  if (samples.length > 90) samples.shift();
});
function orientationAt(t, out) {
  const n = samples.length;
  if (!n) return;
  if (t >= samples[n - 1].t) { out.copy(samples[n - 1].q); return; }
  for (let i = n - 1; i > 0; i--) {
    const a = samples[i - 1], b = samples[i];
    if (a.t <= t) { out.slerpQuaternions(a.q, b.q, (t - a.t) / Math.max(1, b.t - a.t)); return; }
  }
  out.copy(samples[0].q);
}
// senza giroscopio (computer, permesso negato): trascina per guardare
let lookYaw = 0, lookPitch = 0;
const lookEuler = new THREE.Euler(0, 0, 0, 'YXZ');

// ---------- fotocamera ----------
let camOk = false;
async function openCamera() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return false;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
    });
    video.srcObject = stream;
    video.hidden = false;
    await video.play().catch(() => {});
    return true;
  } catch { return false; }
}
video.addEventListener('loadedmetadata', resize);
video.addEventListener('resize', resize);

// campo visivo dello schermo = campo visivo della fotocamera ritagliato da object-fit: cover
function resize() {
  const W = window.innerWidth, H = window.innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  if (camOk && video.videoWidth) {
    const vw = video.videoWidth, vh = video.videoHeight;
    const f = (Math.max(vw, vh) / 2) / Math.tan(D2R(settings.fovLong) / 2);
    const s = Math.max(W / vw, H / vh);
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan((H / 2) / (f * s)));
  } else {
    camera.fov = W > H ? 50 : 68;
  }
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

// stima della luce: i nemici prendono la luminosità della stanza
const lightCanvas = document.createElement('canvas'); lightCanvas.width = lightCanvas.height = 12;
const lightCtx = lightCanvas.getContext('2d', { willReadFrequently: true });
let lightT = 0;
function estimateLight() {
  if (!camOk || !video.videoWidth) return;
  try {
    lightCtx.drawImage(video, 0, 0, 12, 12);
    const d = lightCtx.getImageData(0, 0, 12, 12).data;
    let r = 0, g = 0, b = 0;
    for (let i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2]; }
    const n = d.length / 4; r /= n * 255; g /= n * 255; b /= n * 255;
    const lum = 0.3 * r + 0.59 * g + 0.11 * b;
    const m = Math.max(r, g, b, 0.01);
    hemi.color.setRGB(0.6 + 0.4 * r / m, 0.6 + 0.4 * g / m, 0.6 + 0.4 * b / m);
    hemi.intensity = THREE.MathUtils.lerp(hemi.intensity, 0.7 + 2.6 * lum, 0.3);
    sun.intensity = THREE.MathUtils.lerp(sun.intensity, 0.4 + 2.0 * lum, 0.3);
  } catch { /* fotogramma non pronto */ }
}

// ---------- audio sintetizzato ----------
let ac = null, noiseBuf = null;
function audio() {
  if (!ac) {
    try {
      ac = new (window.AudioContext || window.webkitAudioContext)();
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
  o.connect(g).connect(ac.destination); o.start(t); o.stop(t + dur + 0.02);
}
function burst(dur, f0, f1, vol) {
  if (!ac) return;
  const t = ac.currentTime;
  const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain();
  s.buffer = noiseBuf; f.type = 'lowpass';
  f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
  s.connect(f).connect(g).connect(ac.destination); s.start(t); s.stop(t + dur + 0.02);
}
const sfx = {
  shot() { burst(0.14, 4200, 260, 0.45); tone(220, 55, 0.1, 'square', 0.18); },
  hit() { tone(900, 500, 0.06, 'triangle', 0.18); },
  crit() { tone(1400, 900, 0.08, 'triangle', 0.22); },
  kill() { tone(520, 70, 0.35, 'sawtooth', 0.16); burst(0.3, 1800, 120, 0.25); },
  hurt() { tone(140, 60, 0.3, 'sawtooth', 0.28); },
  spawn() { tone(80, 260, 0.5, 'sine', 0.1); },
  orb() { tone(300, 600, 0.18, 'sine', 0.08); },
  empty() { tone(1600, 1500, 0.03, 'square', 0.08); },
  reload() { tone(400, 700, 0.08, 'square', 0.08); tone(700, 1000, 0.08, 'square', 0.08, 0.5); },
  wave() { tone(330, 330, 0.16, 'triangle', 0.16); tone(495, 495, 0.22, 'triangle', 0.16, 0.18); },
};
const buzz = (ms) => { try { navigator.vibrate && navigator.vibrate(ms); } catch { /* iOS non vibra */ } };

// ---------- effetti ----------
const fx = []; // { obj, life, max, kind, v }
function addFx(obj, life, kind, v) { scene.add(obj); fx.push({ obj, life, max: life, kind, v }); }
function floorHit(p) {
  const sc = new THREE.Mesh(geo.plane, new THREE.MeshBasicMaterial({ map: texScorch, transparent: true, depthWrite: false }));
  sc.position.set(p.x, 0.006, p.z); sc.scale.setScalar(0.35);
  addFx(sc, 2.5, 'fade');
  const puff = new THREE.Sprite(new THREE.SpriteMaterial({ map: texGlow, color: 0xcfd8e6, transparent: true, depthWrite: false, opacity: 0.6 }));
  puff.position.set(p.x, 0.08, p.z); puff.scale.setScalar(0.15);
  addFx(puff, 0.4, 'puff');
  shards(p, 0x9aa3b5, 5, 1.6);
}
const shardMats = {};
function shards(p, color, n, power) {
  const m = shardMats[color] || (shardMats[color] = std({ color, emissive: color, emissiveIntensity: 0.35 }));
  for (let i = 0; i < n; i++) {
    const s = new THREE.Mesh(geo.shard, m);
    s.position.copy(p);
    s.scale.setScalar(rand(0.6, 1.4));
    addFx(s, rand(0.7, 1.3), 'shard', new THREE.Vector3(rand(-1, 1) * power, rand(0.8, 2) * power, rand(-1, 1) * power));
  }
}
function portal(x, z, color) {
  const r = new THREE.Mesh(geo.ring, new THREE.MeshBasicMaterial({ color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  r.position.set(x, 0.008, z);
  addFx(r, 1.0, 'portal');
}
function updateFx(dt) {
  for (let i = fx.length - 1; i >= 0; i--) {
    const f = fx[i]; f.life -= dt;
    const k = Math.max(0, f.life / f.max);
    if (f.kind === 'fade') f.obj.material.opacity = Math.min(1, k * 2);
    else if (f.kind === 'puff') { f.obj.scale.setScalar(0.15 + (1 - k) * 0.5); f.obj.material.opacity = 0.6 * k; }
    else if (f.kind === 'portal') { f.obj.scale.setScalar(0.6 + (1 - k) * 1.4); f.obj.material.opacity = k; }
    else if (f.kind === 'shard') {
      f.v.y -= 9.8 * dt; f.obj.position.addScaledVector(f.v, dt);
      f.obj.rotation.x += 8 * dt; f.obj.rotation.y += 6 * dt;
      if (f.obj.position.y < 0.03) { f.obj.position.y = 0.03; f.v.y *= -0.35; f.v.x *= 0.6; f.v.z *= 0.6; }
      if (k < 0.3) f.obj.scale.setScalar(k / 0.3);
    }
    if (f.life <= 0) {
      scene.remove(f.obj);
      if (f.kind !== 'shard' && f.obj.material) f.obj.material.dispose();
      fx.splice(i, 1);
    }
  }
}

// ---------- nemici ----------
const enemies = [];
const orbs = [];
const targets = []; // mesh colpibili
const addTarget = (m) => targets.push(m);
const dropTarget = (m) => { const i = targets.indexOf(m); if (i >= 0) targets.splice(i, 1); };

function makeEnemy(kind, x, z) {
  const sh = kind === 'shooter';
  const g = new THREE.Group();
  const body = new THREE.Group(); g.add(body);
  const parts = [];
  const add = (m, parent = body) => { parent.add(m); if (m.material !== mat.hit) parts.push(m); return m; };
  const bodyMat = sh ? mat.shooter : mat.grunt;
  const torsoY = sh ? 1.02 : 0.8;
  const torso = add(new THREE.Mesh(sh ? geo.shooterBody : geo.gruntBody, bodyMat));
  torso.position.y = torsoY;
  const sock = add(new THREE.Mesh(geo.socket, mat.socket));
  sock.position.set(0, torsoY + (sh ? 0.26 : 0.1), sh ? 0.21 : 0.26);
  const eye = add(new THREE.Mesh(sh ? geo.eyeS : geo.eyeG, sh ? mat.eyeS : mat.eyeG));
  eye.position.set(0, sock.position.y, sock.position.z + 0.03);
  for (const s of [-1, 1]) { // spine sul dorso
    const sp = add(new THREE.Mesh(geo.spike, mat.limb));
    sp.position.set(0.12 * s, torsoY + (sh ? 0.5 : 0.38), -0.05); sp.rotation.z = -0.35 * s;
  }
  const legs = [], arms = [];
  for (const s of [-1, 1]) {
    const hip = new THREE.Group(); hip.position.set(0.15 * s, 0.5, 0); body.add(hip);
    const leg = add(new THREE.Mesh(geo.leg, mat.limb), hip); leg.position.y = -0.22;
    const foot = add(new THREE.Mesh(geo.foot, mat.limb), hip); foot.position.set(0, -0.45, 0.04);
    legs.push(hip);
    const sho = new THREE.Group(); sho.position.set((sh ? 0.3 : 0.34) * s, torsoY + (sh ? 0.18 : 0.08), 0.02); body.add(sho);
    if (sh && s > 0) {
      const can = add(new THREE.Mesh(geo.cannon, mat.socket), sho); can.position.set(0.02, -0.08, 0.2);
      const tip = add(new THREE.Mesh(geo.eyeS, mat.eyeS), sho); tip.position.set(0.02, -0.08, 0.42); tip.scale.setScalar(0.7);
    } else {
      const arm = add(new THREE.Mesh(geo.arm, mat.limb), sho); arm.position.set(0.04 * s, -0.2, 0.06); arm.rotation.z = 0.2 * s;
      const claw = add(new THREE.Mesh(geo.claw, mat.limb), sho); claw.position.set(0.08 * s, -0.46, 0.1);
    }
    arms.push(sho);
  }
  const shadow = new THREE.Mesh(geo.plane, mat.shadow.clone()); shadow.scale.set(1.15, 1, 1.15); shadow.position.y = 0.003;
  const hb = new THREE.Mesh(sh ? geo.hitS : geo.hitG, mat.hit); hb.position.y = sh ? 0.85 : 0.7; body.add(hb);
  const he = new THREE.Mesh(geo.hitEye, mat.hit); he.position.copy(eye.position); body.add(he);
  g.position.set(x, 0, z);
  shadow.position.x = x; shadow.position.z = z;
  scene.add(g, shadow);
  const sp = SPACE[settings.space];
  const e = {
    kind, g, body, parts, legs, arms, eye, shadow, hb, he,
    hp: sh ? 3 : 2, state: 'spawn', t: 0, atk: 0, flash: 0, phase: Math.random() * 6,
    speed: rand(...sp.grunt) * (sh ? 0.8 : 1) * (1 + 0.04 * (wave - 1)),
    stop: sh ? sp.shooterStop * rand(0.9, 1.15) : sp.gruntStop,
  };
  hb.userData = { owner: e }; he.userData = { owner: e, crit: true };
  addTarget(hb); addTarget(he);
  enemies.push(e);
  portal(x, z, sh ? 0xff7a1a : 0x35e6ff);
  sfx.spawn();
  return e;
}
function setFlash(e, on) { for (const m of e.parts) { if (on) { m.userData.m = m.material; m.material = mat.flash; } else if (m.userData.m) m.material = m.userData.m; } }
function damageEnemy(e, dmg, point, crit) {
  if (e.state === 'dying') return;
  e.hp -= dmg;
  setFlash(e, true); e.flash = 0.07;
  hitMarker(crit);
  shards(point, crit ? 0xff7a1a : 0x35e6ff, crit ? 6 : 3, 1.2);
  if (e.hp <= 0) {
    e.state = 'dying'; e.t = 0;
    dropTarget(e.hb); dropTarget(e.he);
    const pts = (e.kind === 'shooter' ? 150 : 100) + (crit ? 50 : 0);
    addScore(pts);
    sfx.kill(); buzz(30);
    const c = e.g.position.clone(); c.y = 0.8;
    shards(c, e.kind === 'shooter' ? 0x7a3b2c : 0x3d3358, 14, 2.2);
    shards(c, e.kind === 'shooter' ? 0xff7a1a : 0x35e6ff, 6, 2.6);
  } else { crit ? sfx.crit() : sfx.hit(); }
}
function removeEnemy(e) {
  scene.remove(e.g, e.shadow);
  e.shadow.material.dispose();
  enemies.splice(enemies.indexOf(e), 1);
}
function fireOrb(e) {
  const m = new THREE.Mesh(geo.orb, mat.orb);
  const glow = new THREE.Sprite(mat.orbGlow); glow.scale.setScalar(0.55); m.add(glow);
  const hit = new THREE.Mesh(geo.orbHit, mat.hit); m.add(hit);
  const start = new THREE.Vector3(0.32, 0.94, 0.42).applyMatrix4(e.g.matrixWorld);
  m.position.copy(start);
  scene.add(m);
  const o = { type: 'orb', m, hit, life: 8 };
  hit.userData = { owner: o };
  addTarget(hit); orbs.push(o);
  sfx.orb();
}
function killOrb(o, burstFx) {
  scene.remove(o.m); dropTarget(o.hit);
  orbs.splice(orbs.indexOf(o), 1);
  if (burstFx) { shards(o.m.position, 0xff7a1a, 6, 1.4); sfx.hit(); hitMarker(false); addScore(20); }
}

// ---------- partita ----------
let state = 'menu'; // menu | play | pause | over
let hp = 100, score = 0, wave = 1, toSpawn = 0, shootersLeft = 0, spawnT = 0, nextWaveT = 0;
let ammo = 12, reloading = 0, cooldown = 0, firing = false;
const MAG = 12;
const ui = {
  hud: $('#hud'), hpbar: $('#hpbar'), score: $('#score'), wave: $('#wave'), ammo: $('#ammo'), banner: $('#banner'),
  hint: $('#hint'), vig: $('#vig'), gun: $('#gun'), flash: $('#flash'), cross: $('#cross'), arrows: $('#arrows'),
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
let hmT = 0;
function hitMarker(crit) { ui.cross.classList.add('hit'); ui.cross.classList.toggle('crit', !!crit); hmT = 0.15; }
function hurt(n) {
  hp -= n; drawHud(); sfx.hurt(); buzz(80);
  ui.vig.classList.add('on'); requestAnimationFrame(() => requestAnimationFrame(() => ui.vig.classList.remove('on')));
  if (hp <= 0) gameOver();
}

function cameraYaw() {
  const v = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
  return Math.atan2(v.x, -v.z);
}
function startWave(n) {
  wave = n;
  toSpawn = 3 + n * 2;
  shootersLeft = n < 2 ? 0 : Math.min(toSpawn - 2, Math.floor(n / 2) + (n > 3 ? 1 : 0));
  spawnT = 1.6;
  drawHud();
  banner('Ondata ' + n, n === 1 ? 'Arrivano dal pavimento' : (shootersLeft ? 'Attento ai tiratori arancioni' : ''));
  sfx.wave();
}
function spawnOne() {
  const sp = SPACE[settings.space];
  const spread = wave <= 2 ? D2R(55) : wave <= 4 ? D2R(110) : Math.PI;
  let best = null;
  for (let tries = 0; tries < 8; tries++) { // non sopra un altro nemico
    const a = cameraYaw() + rand(-spread, spread), d = rand(...sp.spawn);
    const x = Math.sin(a) * d, z = -Math.cos(a) * d;
    if (enemies.every((e) => Math.hypot(e.g.position.x - x, e.g.position.z - z) > 1.1)) { best = [x, z]; break; }
    best = [x, z];
  }
  const sh = shootersLeft > 0 && Math.random() < shootersLeft / toSpawn;
  if (sh) shootersLeft--;
  toSpawn--;
  makeEnemy(sh ? 'shooter' : 'grunt', best[0], best[1]);
}
function newGame() {
  for (const e of [...enemies]) removeEnemy(e);
  for (const o of [...orbs]) killOrb(o, false);
  targets.length = 0;
  hp = 100; score = 0; ammo = MAG; reloading = 0; cooldown = 0; firing = false; nextWaveT = 0;
  state = 'play';
  ui.hud.hidden = false;
  startWave(1);
}
function gameOver() {
  state = 'over'; firing = false;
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
const ray = new THREE.Raycaster();
function shoot() {
  if (state !== 'play' || reloading > 0 || cooldown > 0) return;
  if (ammo <= 0) { sfx.empty(); startReload(); return; }
  ammo--; cooldown = 0.15; drawAmmo();
  sfx.shot(); buzz(10);
  ui.gun.classList.remove('kick'); void ui.gun.getBoundingClientRect(); ui.gun.classList.add('kick');
  ui.flash.classList.add('on'); flashT = 0.05;
  ray.setFromCamera(center, camera);
  const hits = ray.intersectObjects(targets, false);
  if (hits.length) {
    const h = hits[0], o = h.object.userData.owner;
    if (o.type === 'orb') killOrb(o, true);
    else damageEnemy(o, h.object.userData.crit ? 2 : 1, h.point, h.object.userData.crit);
  } else {
    const d = ray.ray.direction;
    if (d.y < -0.03) {
      const t = -ray.ray.origin.y / d.y;
      if (t < 30) floorHit(ray.ray.origin.clone().addScaledVector(d, t));
    }
  }
  if (ammo === 0) startReload();
}
let flashT = 0;
function placeFlash() { // punta dell'arma disegnata
  const r = ui.gun.getBoundingClientRect();
  ui.flash.style.left = (r.left + r.width * 0.66) + 'px';
  ui.flash.style.top = (r.top + r.height * 0.2) + 'px';
}

function update(dt) {
  if (reloading > 0) { reloading -= dt; if (reloading <= 0) { reloading = 0; ammo = MAG; drawAmmo(); } }
  cooldown -= dt;
  if (firing && gyro) shoot();

  if (toSpawn > 0) {
    spawnT -= dt;
    if (spawnT <= 0) { spawnOne(); spawnT = Math.max(0.6, 2.3 - wave * 0.17) * rand(0.7, 1.3); }
  } else if (!enemies.length && !orbs.length) {
    if (nextWaveT <= 0) { nextWaveT = 2.6; hp = Math.min(100, hp + 15); addScore(wave * 100); drawHud(); banner('Ondata superata', `+${wave * 100} · vita +15`); }
    nextWaveT -= dt;
    if (nextWaveT <= 0) { nextWaveT = 0; startWave(wave + 1); }
  }

  const sp = SPACE[settings.space];
  for (const e of [...enemies]) {
    e.t += dt; e.phase += dt;
    if (e.flash > 0) { e.flash -= dt; if (e.flash <= 0) setFlash(e, false); }
    const p = e.g.position;
    const dist = Math.hypot(p.x, p.z);
    if (e.state === 'spawn') {
      const k = Math.min(1, e.t / 0.8);
      e.body.position.y = -1.6 * Math.pow(1 - k, 2);
      e.shadow.material.opacity = k;
      if (k >= 1) e.state = 'walk';
    } else if (e.state === 'walk') {
      if (dist <= e.stop) { e.state = 'attack'; e.atk = e.kind === 'shooter' ? rand(0.4, 1.2) : 0.4; }
      else {
        let mx = -p.x / dist, mz = -p.z / dist;
        for (const o of enemies) { // non ammucchiarsi
          if (o === e) continue;
          const dx = p.x - o.g.position.x, dz = p.z - o.g.position.z, dd = Math.hypot(dx, dz);
          if (dd < 0.8 && dd > 0.001) { mx += dx / dd * 0.8; mz += dz / dd * 0.8; }
        }
        const ml = Math.hypot(mx, mz) || 1;
        p.x += mx / ml * e.speed * dt; p.z += mz / ml * e.speed * dt;
        const sw = Math.sin(e.phase * (6 + e.speed * 4));
        e.legs[0].rotation.x = sw * 0.6; e.legs[1].rotation.x = -sw * 0.6;
        e.arms[0].rotation.x = -sw * 0.4; e.arms[1].rotation.x = e.kind === 'shooter' ? -0.2 : sw * 0.4;
        e.body.position.y = Math.abs(sw) * 0.04;
        e.body.rotation.z = sw * 0.04;
      }
    } else if (e.state === 'attack') {
      e.legs[0].rotation.x *= 0.85; e.legs[1].rotation.x *= 0.85;
      e.body.position.y = Math.sin(e.phase * 3) * 0.02;
      e.atk -= dt;
      if (e.kind === 'shooter') {
        e.arms[1].rotation.x = -0.25 - Math.max(0, 0.4 - e.atk) * 0.6;
        if (e.atk <= 0) { fireOrb(e); e.atk = rand(2.0, 3.0) - Math.min(0.8, wave * 0.06); }
      } else {
        const wind = Math.max(0, 0.4 - e.atk) / 0.4;
        e.arms[0].rotation.x = e.arms[1].rotation.x = -2.2 * wind;
        e.body.rotation.x = 0.25 * wind;
        if (e.atk <= 0) { hurt(8); e.atk = 1.1; e.arms[0].rotation.x = e.arms[1].rotation.x = 0.6; e.body.rotation.x = -0.1; }
      }
      if (dist > e.stop + 0.3) e.state = 'walk';
    } else if (e.state === 'dying') {
      const k = Math.min(1, e.t / 0.6);
      e.body.position.y = -1.7 * k * k;
      e.body.rotation.z = 0.5 * k;
      e.shadow.material.opacity = 1 - k;
      if (k >= 1) { removeEnemy(e); continue; }
    }
    e.g.lookAt(0, p.y, 0);
    e.shadow.position.set(p.x, 0.003, p.z);
  }

  const target = new THREE.Vector3(0, settings.height - 0.08, 0);
  for (const o of [...orbs]) {
    o.life -= dt;
    const d = target.clone().sub(o.m.position);
    const len = d.length();
    if (len < 0.35) { killOrb(o, false); hurt(14); continue; }
    if (o.life <= 0) { killOrb(o, false); continue; }
    o.m.position.addScaledVector(d.divideScalar(len), sp.orb * dt);
  }
}

// ---------- frecce per i nemici fuori schermo ----------
const arrowPool = [];
const tmpV = new THREE.Vector3();
function updateArrows() {
  const W = window.innerWidth, H = window.innerHeight;
  let n = 0;
  if (state === 'play' || state === 'pause') {
    for (const e of enemies) {
      if (e.state === 'dying') continue;
      tmpV.set(e.g.position.x, 0.8, e.g.position.z).applyMatrix4(camera.matrixWorldInverse); // spazio camera
      const proj = tmpV.clone().applyMatrix4(camera.projectionMatrix);
      const visible = tmpV.z < 0 && Math.abs(proj.x) < 0.95 && Math.abs(proj.y) < 0.95;
      if (visible) continue;
      let ax = tmpV.x, ay = tmpV.y;
      if (tmpV.z > 0 && Math.abs(ax) < 0.2) ax = ax >= 0 ? 0.2 : -0.2; // dietro: indica il lato
      const ang = Math.atan2(ay, ax);
      const rx = W / 2 - 30, ry = H / 2 - 90;
      const c = Math.cos(ang), s = Math.sin(ang);
      const k = Math.min(rx / Math.max(1e-3, Math.abs(c)), ry / Math.max(1e-3, Math.abs(s)));
      let el = arrowPool[n];
      if (!el) { el = document.createElement('i'); ui.arrows.appendChild(el); arrowPool.push(el); }
      el.hidden = false;
      el.className = e.kind === 'shooter' ? 'sh' : '';
      el.style.transform = `translate(${W / 2 + c * k}px,${H / 2 - s * k}px) rotate(${-ang}rad)`;
      n++;
    }
  }
  for (let i = n; i < arrowPool.length; i++) arrowPool[i].hidden = true;
}

// ---------- input ----------
const touch = $('#touch');
let drag = null;
touch.addEventListener('pointerdown', (e) => {
  if (state !== 'play') return;
  audio();
  if (gyro) { firing = true; shoot(); return; }
  drag = { x: e.clientX, y: e.clientY, moved: 0 };
  try { touch.setPointerCapture(e.pointerId); } catch { /* niente */ }
});
touch.addEventListener('pointermove', (e) => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
  lookYaw -= dx * 0.005; lookPitch = clamp(lookPitch - dy * 0.005, -1.3, 1.1);
});
const release = () => { firing = false; if (drag) { if (drag.moved < 10) shoot(); drag = null; } };
window.addEventListener('pointerup', release);
window.addEventListener('pointercancel', () => { firing = false; drag = null; });
$('#reload').addEventListener('click', () => { audio(); startReload(); });

function bindSeg(el, get, set) {
  const btns = [...el.querySelectorAll('button')];
  const draw = () => btns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === get())));
  btns.forEach((b) => b.addEventListener('click', () => { set(b.dataset.v); saveSettings(); draw(); }));
  draw();
  return draw;
}
function bindRange(id, key, fmt) {
  const el = $('#' + id), out = $('#' + id + 'Out');
  const draw = () => { el.value = settings[key]; out.textContent = fmt(settings[key]); };
  el.addEventListener('input', () => { settings[key] = parseFloat(el.value); out.textContent = fmt(settings[key]); saveSettings(); resize(); });
  draw();
  return draw;
}
const fmtM = (v) => v.toFixed(2).replace('.', ',') + ' m';
const redraw = [
  bindRange('hStart', 'height', fmtM),
  bindRange('hSet', 'height', fmtM),
  bindRange('fovSet', 'fovLong', (v) => v + '°'),
  bindRange('latSet', 'latency', (v) => v + ' ms'),
  bindSeg($('#spaceStart'), () => settings.space, (v) => { settings.space = v; }),
  bindSeg($('#spaceSet'), () => settings.space, (v) => { settings.space = v; }),
  bindSeg($('#gridSet'), () => (settings.grid ? 'on' : 'off'), (v) => { settings.grid = v === 'on'; }),
];
const redrawAll = () => redraw.forEach((f) => f());

const isIOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
if (isIOS && !standalone) $('#installNote').hidden = false;

$('#startBtn').addEventListener('click', async () => {
  audio(); // l'audio va sbloccato dentro il tocco
  const err = $('#startErr');
  err.hidden = true;
  if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
    try { await DeviceOrientationEvent.requestPermission(); } catch { /* negato: si trascina */ }
  }
  if (!window.isSecureContext) { err.textContent = 'Serve un indirizzo https:// per usare fotocamera e giroscopio.'; err.hidden = false; }
  camOk = await openCamera();
  resize();
  $('#bg').hidden = camOk;
  $('#startOv').hidden = true;
  newGame();
  setTimeout(() => {
    if (state !== 'play') return;
    const msg = !gyro ? 'Giroscopio non disponibile: trascina per guardare, tocca per sparare.'
      : !camOk ? 'Fotocamera non disponibile: si gioca senza immagine reale.' : '';
    if (msg) { ui.hint.textContent = msg; ui.hint.hidden = false; setTimeout(() => { ui.hint.hidden = true; }, 6000); }
  }, 1500);
});
function pause() {
  if (state !== 'play') return;
  state = 'pause'; firing = false; redrawAll();
  $('#pauseOv').hidden = false;
}
$('#pauseBtn').addEventListener('click', pause);
$('#resumeBtn').addEventListener('click', () => { $('#pauseOv').hidden = true; state = 'play'; audio(); });
$('#quitBtn').addEventListener('click', () => { $('#pauseOv').hidden = true; toMenu(); });
$('#againBtn').addEventListener('click', () => { $('#overOv').hidden = true; audio(); newGame(); });
$('#menuBtn').addEventListener('click', () => { $('#overOv').hidden = true; toMenu(); });
function toMenu() {
  state = 'menu'; ui.hud.hidden = true;
  for (const e of [...enemies]) removeEnemy(e);
  for (const o of [...orbs]) killOrb(o, false);
  redrawAll(); $('#startOv').hidden = false;
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

// ---------- ciclo ----------
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (gyro) orientationAt(now - settings.latency, camera.quaternion);
  else camera.quaternion.setFromEuler(lookEuler.set(lookPitch, lookYaw, 0, 'YXZ'));
  camera.position.set(0, settings.height, 0);
  camera.updateMatrixWorld();
  calib.visible = settings.grid || (!camOk && state !== 'menu');
  if (state === 'play') update(dt);
  updateFx(state === 'pause' ? 0 : dt);
  if (bannerT > 0) { bannerT -= dt; if (bannerT <= 0) ui.banner.classList.remove('on'); }
  if (hmT > 0) { hmT -= dt; if (hmT <= 0) ui.cross.classList.remove('hit'); }
  if (flashT > 0) { flashT -= dt; placeFlash(); if (flashT <= 0) ui.flash.classList.remove('on'); }
  lightT -= dt; if (lightT <= 0) { lightT = 0.25; estimateLight(); }
  updateArrows();
  renderer.render(scene, camera);
}
resize();
requestAnimationFrame(frame);

if (/[?&]debug\b/.test(location.search)) window.__dbg = { enemies, orbs, camera, settings, get state() { return state; }, get hp() { return hp; } };

if ('serviceWorker' in navigator && location.protocol === 'https:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}
