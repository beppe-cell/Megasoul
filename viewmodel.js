// Braccia in prima persona agganciate alla pistola.
// IK analitica a due ossa (spalla -> gomito -> polso) per ogni braccio, polso orientato
// sull'impugnatura, dita piegate a mano. Lo scheletro del modello: ossa lungo +Y locale,
// palmo verso +X (destra) o -X (sinistra), mignolo verso +Z.
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const D = THREE.MathUtils.degToRad;
const _a = V(), _b = V(), _c = V(), _d = V(), _e = V();
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _q4 = new THREE.Quaternion(), _q5 = new THREE.Quaternion();
const _m = new THREE.Matrix4();

// orienta l'osso nel mondo: world = q * world
function rotateWorld(bone, q) {
  bone.parent.getWorldQuaternion(_q2);
  bone.getWorldQuaternion(_q3);
  bone.quaternion.copy(_q2.invert().multiply(q).multiply(_q3));
  bone.updateMatrixWorld(true);
}
function setWorldQuat(bone, q) {
  bone.parent.getWorldQuaternion(_q2);
  bone.quaternion.copy(_q2.invert().multiply(q));
  bone.updateMatrixWorld(true);
}

// orientamento della mano: palmo (n) e direzione delle dita (f), in coordinate del riferimento
export function handFrame(side, n, f) {
  const N = V(...n).normalize(), F = V(...f);
  F.addScaledVector(N, -F.dot(N)).normalize();
  const X = side === 'R' ? N.clone() : N.clone().negate();
  const Z = X.clone().cross(F);
  return new THREE.Quaternion().setFromRotationMatrix(_m.makeBasis(X, F, Z));
}

export function makeArms(gltf, { handLen = 0.18 } = {}) {
  const root = gltf.scene;
  const all = []; root.traverse((o) => { if (o.isBone) all.push(o); if (o.isSkinnedMesh) { o.frustumCulled = false; o.castShadow = false; } });
  const bone = (n) => all.find((o) => o.name.startsWith(n));
  // pose del modello: dita chiuse a pugno, utili come riferimento per i pollici
  const bind = new Map(all.map((b) => [b, b.quaternion.clone()]));
  const poses = {};
  const mixer = new THREE.AnimationMixer(root);
  for (const clip of gltf.animations) {
    mixer.stopAllAction(); mixer.clipAction(clip).play(); mixer.update(0);
    poses[clip.name] = new Map(all.map((b) => [b, b.quaternion.clone()]));
  }
  mixer.stopAllAction(); mixer.uncacheRoot(root);
  for (const [b, q] of bind) b.quaternion.copy(q);
  root.updateMatrixWorld(true);
  // scala reale: polso -> punta del medio = handLen metri
  const len = bone('HandR').getWorldPosition(V()).distanceTo(bone('Finger_34R_end').getWorldPosition(V()));
  root.scale.multiplyScalar(handLen / len);
  root.updateMatrixWorld(true);

  // osso di torsione sull'avambraccio: la pronazione si distribuisce lungo l'avambraccio
  // (come radio e ulna) invece di attorcigliare il polso o il gomito
  const twists = {};
  for (const s of ['R', 'L']) {
    const lo = bone('Forearm' + s), t = new THREE.Bone(); t.name = 'Twist' + s;
    lo.add(t); twists[s] = t;
  }
  root.updateMatrixWorld(true);
  root.traverse((m) => {
    if (!m.isSkinnedMesh) return;
    const sk = m.skeleton, bones = sk.bones.slice(), inv = sk.boneInverses.slice();
    const idx = m.geometry.attributes.skinIndex, wt = m.geometry.attributes.skinWeight, pos = m.geometry.attributes.position;
    for (const s of ['R', 'L']) {
      const lo = bone('Forearm' + s), hand = bone('Hand' + s), fi = bones.indexOf(lo);
      if (fi < 0) continue;
      const ti = bones.length; bones.push(twists[s]); inv.push(inv[fi].clone());
      const L = hand.position.y; // lunghezza dell'avambraccio nello spazio dell'osso
      const v = V();
      for (let i = 0; i < pos.count; i++) {
        let slot = -1, w = 0;
        for (let k = 0; k < 4; k++) if (idx.getComponent(i, k) === fi && wt.getComponent(i, k) > 0) { slot = k; w = wt.getComponent(i, k); }
        if (slot < 0) continue;
        v.fromBufferAttribute(pos, i).applyMatrix4(m.bindMatrix).applyMatrix4(inv[fi]);
        const u = THREE.MathUtils.clamp(v.y / L, 0, 1), k2 = u * u * (3 - 2 * u); // 0 al gomito, 1 al polso
        if (k2 <= 0.01) continue;
        let free = -1, minW = Infinity, minK = -1;
        for (let k = 0; k < 4; k++) { const ww = wt.getComponent(i, k); if (ww === 0 && free < 0) free = k; if (k !== slot && ww < minW) { minW = ww; minK = k; } }
        if (free < 0) { free = minK; wt.setComponent(i, slot, w + minW); w += minW; } // quarto peso piccolo: va all'avambraccio
        wt.setComponent(i, slot, w * (1 - k2)); idx.setComponent(i, free, ti); wt.setComponent(i, free, w * k2);
      }
    }
    idx.needsUpdate = true; wt.needsUpdate = true;
    m.bind(new THREE.Skeleton(bones, inv), m.bindMatrix);
  });

  const arms = {};
  for (const s of ['R', 'L']) {
    const up = bone('Shoulder_2' + s), lo = bone('Forearm' + s), hand = bone('Hand' + s);
    const fingers = [1, 2, 3, 4, 5].map((i) => [1, 2, 3, 4].map((j) => bone(`Finger_${i}${j}${s}`)).filter(Boolean));
    const la = up.getWorldPosition(V()).distanceTo(lo.getWorldPosition(V()));
    const lb = lo.getWorldPosition(V()).distanceTo(hand.getWorldPosition(V()));
    // direzione naturale dell'avambraccio vista dalla mano (polso dritto nella posa del modello)
    const rest = V(0, 1, 0).applyQuaternion(bind.get(hand).clone().invert());
    // cerniera del gomito vista dall'avambraccio (posa del modello: gomito leggermente piegato)
    const uY = V(0, 1, 0).applyQuaternion(up.getWorldQuaternion(new THREE.Quaternion()));
    const fQ = lo.getWorldQuaternion(new THREE.Quaternion()), fY = V(0, 1, 0).applyQuaternion(fQ);
    const hinge = V().crossVectors(uY, fY).normalize().applyQuaternion(fQ.clone().invert());
    hinge.y = 0; hinge.normalize();
    const elbow0 = uY.angleTo(fY); // piega del gomito nella posa del modello
    const clav = up.parent; // clavicola: si sposta insieme alla spalla
    arms[s] = { s, up, lo, hand, twist: twists[s], fingers, la, lb, rest, hinge, elbow0, clav, clav0: clav.position.clone(), sign: s === 'R' ? -1 : 1, wrist: {} };
  }
  const fist = poses['Fists Pose'];

  // dita: angoli (gradi) per falange [metacarpo, prossimale, media, distale] di mignolo..indice;
  // pollice: miscela tra posa di riposo e pugno + piega extra
  function curl(arm, spec) {
    for (let i = 0; i < 4; i++) {
      const segs = arm.fingers[i], ang = spec.f[i];
      segs.forEach((b, j) => {
        b.quaternion.copy(bind.get(b));
        const a = ang[j] || 0;
        if (a) b.quaternion.multiply(_q.setFromAxisAngle(_a.set(0, 0, arm.sign), D(a)));
        const spread = spec.spread && j === 1 ? spec.spread[i] : 0; // apertura laterale
        if (spread) b.quaternion.multiply(_q.setFromAxisAngle(_a.set(arm.sign, 0, 0), D(spread)));
      });
    }
    arm.fingers[4].forEach((b, j) => {
      b.quaternion.copy(bind.get(b)).slerp(fist.get(b), spec.thumb[j] ?? 0);
      const extra = spec.thumbBend?.[j];
      if (extra) b.quaternion.multiply(_q.setFromAxisAngle(_a.set(0, 0, arm.sign), D(extra)));
      const tw = spec.thumbTwist?.[j];
      if (tw) b.quaternion.multiply(_q.setFromAxisAngle(_a.set(arm.sign, 0, 0), D(tw)));
    });
  }

  // IK a due ossa. La mano va in T (mondo) orientata come Q; la spalla in S (mondo, fuori schermo:
  // la clavicola si sposta con lei). Il gomito ruota attorno all'asse spalla-polso (swivel) per tenere
  // il polso anatomico: flessione verso palmo/dorso tollerata più della deviazione verso pollice/mignolo,
  // e la pronazione va all'osso di torsione, non al polso.
  const FLEX = 45, DEV = 20, TWIST = 70; // gradi oltre i quali il polso sembra slogato
  const _E = V(), _fd = V(), _side = V(), _bi = new THREE.Quaternion(), _rf = new THREE.Quaternion();
  const _Lm = new THREE.Matrix4(), _Wm = new THREE.Matrix4(), _y = V(0, 1, 0);
  function wristOf(arm, S, E, W, Q) { // [flessione, deviazione, torsione] in gradi
    _q.copy(Q).invert();
    _fd.subVectors(W, E).normalize().applyQuaternion(_q);
    const px = arm.sign < 0 ? 1 : -1, r = arm.rest;
    const fl = THREE.MathUtils.radToDeg(Math.atan2(px * _fd.x, _fd.y) - Math.atan2(px * r.x, r.y));
    const dv = THREE.MathUtils.radToDeg(Math.atan2(_fd.z, _fd.y) - Math.atan2(r.z, r.y));
    // torsione: avambraccio orientato dalla cerniera del gomito
    const yf = _b.subVectors(W, E).normalize(), hw = _c.subVectors(E, S).cross(yf).normalize();
    _Wm.makeBasis(yf, hw, _d.crossVectors(yf, hw));
    _Lm.makeBasis(_y, arm.hinge, _e.crossVectors(_y, arm.hinge)).transpose();
    _rf.setFromRotationMatrix(_Wm.multiply(_Lm)).invert().multiply(Q).multiply(_bi.copy(bind.get(arm.hand)).invert());
    const t = 2 * Math.atan2(_rf.y, _rf.w);
    return [fl, dv, THREE.MathUtils.radToDeg(Math.atan2(Math.sin(t), Math.cos(t)))];
  }
  const wristCost = ([fl, dv, tw]) => (fl / FLEX) ** 2 + (dv / DEV) ** 2 + (tw / TWIST) ** 2;
  function elbowAt(out, S, dir, pole, side, x, h, a) {
    return out.copy(S).addScaledVector(dir, x).addScaledVector(pole, h * Math.cos(a)).addScaledVector(side, h * Math.sin(a));
  }
  function solve(arm, T, Q, P, Sw, swivel = 90) {
    const { up, lo, hand, la, lb, twist, clav } = arm;
    up.quaternion.copy(bind.get(up)); lo.quaternion.copy(bind.get(lo)); twist.quaternion.identity();
    clav.position.copy(arm.clav0); clav.updateMatrixWorld(true);
    if (Sw) { // sposta la spalla
      const s0 = up.getWorldPosition(V());
      clav.position.copy(clav.parent.worldToLocal(clav.getWorldPosition(V()).add(s0.negate().add(Sw))));
      clav.updateMatrixWorld(true);
    }
    const S = up.getWorldPosition(V());
    const dir = V().subVectors(T, S); let d = dir.length(); dir.divideScalar(d || 1);
    d = THREE.MathUtils.clamp(d, Math.abs(la - lb) + 1e-4, (la + lb) * 0.999);
    const x = (la * la - lb * lb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, la * la - x * x));
    const pole = V().subVectors(P, S); pole.addScaledVector(dir, -pole.dot(dir)).normalize();
    _side.crossVectors(dir, pole);
    const W = V().copy(S).addScaledVector(dir, d); // polso raggiungibile
    let best = Infinity, bt = 0;
    for (let a = -swivel; a <= swivel; a += 5) {
      elbowAt(_E, S, dir, pole, _side, x, h, D(a));
      const c = wristCost(wristOf(arm, S, _E, W, Q)) + (a / 70) ** 2; // gomito non troppo lontano dal suo verso
      if (c < best) { best = c; bt = D(a); }
    }
    const E = elbowAt(V(), S, dir, pole, _side, x, h, bt);
    // braccio: punta il gomito
    const cur = V().subVectors(lo.getWorldPosition(V()), S).normalize();
    const want = V().subVectors(E, S).normalize();
    rotateWorld(up, _q.setFromUnitVectors(cur, want));
    // torsione del braccio: l'avambraccio piega sulla sua cerniera, nel piano spalla-gomito-polso
    const fa = V().subVectors(hand.getWorldPosition(V()), E); fa.addScaledVector(want, -fa.dot(want));
    const fw = V().subVectors(W, E); fw.addScaledVector(want, -fw.dot(want));
    if (fa.lengthSq() > 1e-10 && fw.lengthSq() > 1e-10) {
      fa.normalize(); fw.normalize();
      rotateWorld(up, _q.setFromAxisAngle(want, Math.atan2(V().crossVectors(fa, fw).dot(want), fa.dot(fw))));
    }
    // avambraccio: punta il polso
    const cf = V().subVectors(hand.getWorldPosition(V()), lo.getWorldPosition(V())).normalize();
    rotateWorld(lo, _q.setFromUnitVectors(cf, V().subVectors(W, E).normalize()));
    // pronazione all'osso di torsione
    lo.getWorldQuaternion(_q3);
    const M = _q3.invert().multiply(Q).multiply(_q2.copy(bind.get(hand)).invert());
    const tw = 2 * Math.atan2(M.y, M.w);
    twist.quaternion.setFromAxisAngle(_a.set(0, 1, 0), tw); twist.updateMatrixWorld(true);
    setWorldQuat(hand, Q);
    const [fl, dv] = wristOf(arm, S, E, W, Q);
    arm.wrist.flex = Math.round(fl); arm.wrist.dev = Math.round(dv);
    arm.wrist.twist = Math.round(THREE.MathUtils.radToDeg(Math.atan2(Math.sin(tw), Math.cos(tw))));
    arm.wrist.swivel = Math.round(THREE.MathUtils.radToDeg(bt)); arm.wrist.cost = +best.toFixed(2);
  }
  // spalla migliore (vicina a Sn) per una presa: usata una volta per posa, poi interpolata
  function bestShoulder(arm, T, Q, P, Sn, range = 0.12, step = 0.03) {
    const S = V(), out = Sn.clone(); let best = Infinity;
    for (let it = 0; it < 2; it++) {
      const c0 = out.clone(), r = it ? step : range, st = it ? step / 3 : step;
      for (let dx = -r; dx <= r + 1e-9; dx += st) for (let dy = -r; dy <= r + 1e-9; dy += st) for (let dz = -r; dz <= r + 1e-9; dz += st) {
        S.set(c0.x + dx, c0.y + dy, c0.z + dz);
        solve(arm, T, Q, P, S);
        const c = arm.wrist.cost + S.distanceToSquared(Sn) / 0.06 ** 2;
        if (c < best) { best = c; out.copy(S); }
      }
    }
    solve(arm, T, Q, P, out);
    return out;
  }
  return { root, arms, bones: all, bind, poses, curl, solve, bestShoulder, bone };
}
