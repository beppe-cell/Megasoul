// Renderer, luce comune, materiali: mondo con luce cotta, terreno, mare, cielo, oggetti in movimento.
import * as THREE from 'three';

export const SUN_DIR = (() => {            // verso il sole: sud-ovest, 38 gradi (gli stessi della cottura)
  const el = 38 * Math.PI / 180, az = 222 * Math.PI / 180;
  return new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
})();
export const SUN_COL = new THREE.Vector3(1.0, 0.86, 0.68).multiplyScalar(3.2 / Math.PI);

// uniform condivisi da tutti i materiali
export const U = {
  uSunDir: { value: SUN_DIR }, uSunCol: { value: SUN_COL }, uTime: { value: 0 },
  uFog: { value: new THREE.Vector4(0.62, 0.71, 0.82, 0.00125) }, uFogSun: { value: new THREE.Vector3(1.10, 0.90, 0.66) },
  uExpo: { value: 1.12 }, uShadow: { value: null }, uShadowM: { value: new THREE.Matrix4() }, uShadowOn: { value: 0 },
  uSky: { value: null }, uZone: { value: new THREE.Vector4(0, 0, 9999, 0) },
};

// Chiusura comune: nebbia, esposizione, curva filmica, tinta finale.
export const FINISH = /* glsl */`
uniform vec4 uFog; uniform vec3 uFogSun; uniform float uExpo; uniform vec3 uSunDir;
vec3 fogged(vec3 c, vec3 wp) {
  vec3 v = wp - cameraPosition; float d = length(v); v /= d;
  float f = 1.0 - exp(-pow(d * uFog.w * mix(1.0, .62, smoothstep(30.0, 150.0, cameraPosition.y)), 1.4));   // dall'alto l'aria e' piu' limpida
  float s = pow(max(dot(v, uSunDir), 0.0), 5.0);
  return mix(c, mix(uFog.rgb, uFogSun, s * .7), f);
}
vec3 tone(vec3 c) {
  c *= uExpo;
  c = clamp((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14), 0.0, 1.0);
  c = pow(c, vec3(1.0 / 2.2));
  float l = dot(c, vec3(.30, .59, .11));
  c = mix(vec3(l), c, 1.10);                                   // un filo di saturazione
  c += (vec3(.010, .006, -.010) * l - vec3(.006, -.002, -.010) * (1.0 - l)); // alte luci calde, ombre fredde
  return c;
}`;

const SHADOW = /* glsl */`
uniform highp sampler2D uShadow; uniform mat4 uShadowM; uniform float uShadowOn;
float dynShadow(vec3 wp) {
  if (uShadowOn < .5) return 1.0;
  vec3 p = (uShadowM * vec4(wp, 1.0)).xyz;
  if (any(lessThan(p, vec3(0.0))) || any(greaterThan(p, vec3(1.0)))) return 1.0;
  float z = p.z - .0022, s = 0.0; vec2 e = vec2(1.0 / 1024.0);
  s += step(z, texture(uShadow, p.xy + e * vec2(-.6, -.6)).r); s += step(z, texture(uShadow, p.xy + e * vec2(.8, -.4)).r);
  s += step(z, texture(uShadow, p.xy + e * vec2(-.4, .8)).r);  s += step(z, texture(uShadow, p.xy + e * vec2(.6, .6)).r);
  vec2 b = smoothstep(vec2(0.0), vec2(.08), p.xy) * smoothstep(vec2(0.0), vec2(.08), 1.0 - p.xy);
  return mix(1.0, s * .25, b.x * b.y);
}`;

// Bordo della zona sicura disegnato sulle superfici che attraversa.
const ZONE = /* glsl */`
uniform vec4 uZone;
vec3 zoneGlow(vec3 c, vec3 wp) {
  float d = abs(distance(wp.xz, uZone.xy) - uZone.z);
  return c + vec3(.95, .32, .10) * exp(-d * 2.2) * uZone.w;
}`;

export function worldMaterial(tex, nrm, lmI, lmD, imax, q) {
  return new THREE.ShaderMaterial({
    defines: q.normals ? { NRM: 1 } : {},
    uniforms: { ...U, uTex: { value: tex }, uNrm: { value: nrm }, uLmI: { value: lmI }, uLmD: { value: lmD }, uImax: { value: imax } },
    vertexShader: /* glsl */`
      attribute vec4 aTan; attribute vec2 aLm; attribute vec4 aCol;
      varying vec2 vUv, vLm; varying vec3 vW, vN, vT, vB; varying vec3 vCol; flat varying float vLay;
      void main() {
        vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
        vN = normal; vT = aTan.xyz; vB = cross(normal, aTan.xyz) * sign(aTan.w);
        vUv = uv / 512.0; vLm = aLm; vCol = aCol.rgb * 1.25; vLay = floor(aCol.a * 255.0 + .5);
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      precision highp sampler2DArray;
      uniform sampler2DArray uTex, uNrm; uniform sampler2D uLmI, uLmD; uniform float uImax; uniform vec3 uSunCol;
      varying vec2 vUv, vLm; varying vec3 vW, vN, vT, vB; varying vec3 vCol; flat varying float vLay;
      ${FINISH}${SHADOW}${ZONE}
      void main() {
        vec3 alb = texture(uTex, vec3(vUv, vLay)).rgb * vCol;
        vec3 ind = texture(uLmI, vLm).rgb; ind = ind * ind * uImax;
        float dir = texture(uLmD, vLm).r;
        vec3 N = normalize(vN); float k = 1.0, spec = 0.0;
        #ifdef NRM
          vec3 t = texture(uNrm, vec3(vUv, vLay)).rgb;
          vec2 b = t.xy * 2.0 - 1.0;
          vec3 n = normalize(N + (vT * b.x - vB * b.y) * 1.15);
          float g = max(dot(N, uSunDir), .12), h = max(dot(n, uSunDir), 0.0);
          k = min(h / g, 1.8);
          // sulla parte in ombra il rilievo si legge dalla luce del cielo
          ind *= 1.0 + dot(n - N, vec3(.25, .85, .1)) * .9;
          vec3 V = normalize(cameraPosition - vW), H = normalize(V + uSunDir);
          float r = clamp(t.z, .12, 1.0), a = r * r; float nh = max(dot(n, H), 0.0);
          float d = nh * nh * (a * a - 1.0) + 1.0;
          spec = min(a * a / (d * d * 3.14) * .05, 1.6) * step(.02, dir);
        #endif
        float sh = dir > .01 ? dynShadow(vW) : 1.0;
        vec3 c = alb * (ind + uSunCol * dir * k * sh) + uSunCol * spec * dir * sh;
        gl_FragColor = vec4(tone(fogged(zoneGlow(c, vW), vW)), 1.0);
      }`,
  });
}

export function terrainMaterial(tex, nrm, splat, lmI, lmD, imax, L, half, q) {
  return new THREE.ShaderMaterial({
    defines: { ...(q.normals ? { NRM: 1 } : {}), GRASS: L.grass, DIRT: L.dirt, ASPH: L.asphalt, COBB: L.cobble, SAND: L.sand, ROCK: L.rock },
    uniforms: { ...U, uTex: { value: tex }, uNrm: { value: nrm }, uSplat: { value: splat }, uLmI: { value: lmI }, uLmD: { value: lmD }, uImax: { value: imax }, uHalf: { value: half } },
    vertexShader: /* glsl */`
      varying vec3 vW, vN; void main() { vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      precision highp sampler2DArray;
      uniform sampler2DArray uTex, uNrm; uniform sampler2D uSplat, uLmI, uLmD; uniform float uImax, uHalf; uniform vec3 uSunCol;
      varying vec3 vW, vN;
      ${FINISH}${SHADOW}${ZONE}
      vec3 alb; vec3 nr; vec2 dx, dy; float far;
      float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
      void lay(int l, float s, float w) {
        if (w < .02) return;
        vec2 u = vW.xz / s;
        // da lontano la trama sfuma nel colore medio: niente ripetizioni a scacchiera
        vec3 c = textureGrad(uTex, vec3(u, float(l)), dx / s, dy / s).rgb;
        alb += mix(c, textureLod(uTex, vec3(u, float(l)), 8.0).rgb, far) * w;
        #ifdef NRM
          vec3 t = textureGrad(uNrm, vec3(u, float(l)), dx / s, dy / s).rgb;
          nr += vec3(t.xy * 2.0 - 1.0, t.z) * w;
        #endif
      }
      void main() {
        dx = dFdx(vW.xz); dy = dFdy(vW.xz); far = smoothstep(18.0, 120.0, distance(vW, cameraPosition)) * .8;
        vec2 q = vW.xz / (2.0 * uHalf) + .5;
        vec3 N = normalize(vN);
        vec3 s = texture(uSplat, q).rgb;
        float slope = 1.0 - N.y;
        float rock = smoothstep(.13, .26, slope) * (1.0 - s.g) * (1.0 - s.b);
        float sand = (1.0 - smoothstep(1.1, 2.3, vW.y)) * (1.0 - rock);
        float hard = max(s.g, s.b);
        float w1 = s.r * (1.0 - hard) * (1.0 - sand) * (1.0 - rock);
        float wg = max(0.0, 1.0 - hard - w1 - rock - sand * (1.0 - hard));
        alb = vec3(0.0); nr = vec3(0.0);
        lay(GRASS, 4.0, wg); lay(DIRT, 2.7, w1); lay(ASPH, 2.3, s.g); lay(COBB, 2.4, s.b); lay(SAND, 4.0, sand * (1.0 - hard)); lay(ROCK, 5.0, rock);
        float tw = wg + w1 + s.g + s.b + sand * (1.0 - hard) + rock;
        alb /= tw; nr /= tw;
        // chiazze larghe: rompono la ripetizione dell'erba
        float m = vn(vW.xz * .055) * .64 + vn(vW.zx * .19 + 7.3) * .36;
        float dry = smoothstep(.52, .76, m) * wg / tw;
        alb *= mix(vec3(1.0), vec3(1.38, 1.12, .92), dry) * mix(1.0, .66 + m * .62, (wg + w1 * .6) / tw);
        // riga di mezzeria consumata non serve: la strada e' vecchia
        vec3 ind = texture(uLmI, q).rgb; ind = ind * ind * uImax;
        float dir = texture(uLmD, q).r, k = 1.0;
        #ifdef NRM
          vec3 n = normalize(N + vec3(nr.x, 0.0, -nr.y) * 1.1);
          k = min(max(dot(n, uSunDir), 0.0) / max(dot(N, uSunDir), .15), 1.8);
          ind *= 1.0 + dot(n - N, vec3(.25, .85, .1)) * .8;
        #endif
        float wet = 1.0 - smoothstep(.15, .75, vW.y);
        alb *= mix(1.0, .55, wet);
        vec3 c = alb * (ind + uSunCol * dir * k * (dir > .01 ? dynShadow(vW) : 1.0));
        gl_FragColor = vec4(tone(fogged(zoneGlow(c, vW), vW)), 1.0);
      }`,
  });
}

export function seaMaterial(hm, half) {
  return new THREE.ShaderMaterial({
    uniforms: { ...U, uH: { value: hm }, uHalf: { value: half } },
    vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: /* glsl */`
      uniform sampler2D uH; uniform float uHalf, uTime; uniform samplerCube uSky; uniform vec3 uSunCol; varying vec3 vW;
      ${FINISH}
      vec2 wv(vec2 p, vec2 d, float f, float s) { return d * cos(dot(p, d) * f + uTime * s); }
      void main() {
        vec2 p = vW.xz; float dist = distance(cameraPosition, vW);
        vec2 g = wv(p, vec2(.8, .6), .55, 1.1) * .05 + wv(p, vec2(-.3, .95), .9, 1.5) * .045 + wv(p, vec2(.95, -.3), 1.7, 2.1) * .035
               + wv(p, vec2(-.7, -.7), 3.1, 2.7) * .03 + wv(p, vec2(.1, 1.0), 5.3, 3.4) * .022;
        vec3 n = normalize(vec3(-g.x, 1.0, -g.y) * vec3(1.0, 1.0 + dist * .012, 1.0));
        vec3 V = normalize(cameraPosition - vW);
        vec2 q = p / (2.0 * uHalf) + .5;
        float h = (all(greaterThan(q, vec2(0.0))) && all(lessThan(q, vec2(1.0)))) ? texture(uH, q).r : -6.0;
        float dep = max(-h, 0.0);
        float f = .02 + .98 * pow(1.0 - max(dot(n, V), 0.0), 5.0);
        vec3 R = reflect(-V, n); R.y = abs(R.y);
        vec3 sky = textureLod(uSky, R, 1.5).rgb;
        vec3 deep = mix(vec3(.10, .34, .34), vec3(.012, .085, .13), 1.0 - exp(-dep * .55));
        vec3 c = mix(deep, sky, min(f, .85));
        c += uSunCol * pow(max(dot(R, uSunDir), 0.0), 420.0) * 9.0;
        float foam = 1.0 - smoothstep(.0, .55, dep + sin(uTime * .9 + p.x * .22) * .16 + sin(p.x * 1.9 + p.y * 1.3 + uTime) * .05);
        c = mix(c, vec3(.85, .88, .88), foam * .75);
        gl_FragColor = vec4(tone(fogged(c, vW)), mix(.72, 1.0, smoothstep(.0, 1.6, dep) ) );
      }`,
    transparent: true,
  });
}

const SKYF = /* glsl */`
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float a = .5, s = 0.0; for (int i = 0; i < 6; i++) { s += a * vn(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.1; a *= .5; } return s; }
vec3 skyCol(vec3 d, vec3 sd, float disc) {
  float y = max(d.y, 0.0);
  vec3 c = mix(vec3(.93, .86, .76), vec3(.70, .79, .90), smoothstep(0.0, .13, y));
  c = mix(c, vec3(.34, .53, .87), smoothstep(.10, .48, y)); c = mix(c, vec3(.17, .34, .74), smoothstep(.42, 1.0, y));
  float s = max(dot(d, sd), 0.0);
  c += vec3(1.0, .70, .40) * (pow(s, 6.0) * .22 + pow(s, 60.0) * .5);
  if (d.y > .015) {
    vec2 p = d.xz / (d.y + .16) * 1.15;
    float n = fbm(p + vec2(3.7, 1.2)), m = fbm(p * .45 + 9.0);
    float cl = smoothstep(.52, .86, n + (m - .5) * .55);
    float l = fbm(p + sd.xz * .22 + vec2(3.7, 1.2));
    vec3 cc = mix(vec3(1.10, 1.00, .90), vec3(.62, .67, .76), smoothstep(.42, .80, l)) + vec3(1.0, .72, .42) * pow(s, 8.0) * .5;
    c = mix(c, cc, cl * smoothstep(.02, .16, d.y) * .88);
  }
  if (d.y < 0.0) c = mix(c, vec3(.34, .36, .33), 1.0 - smoothstep(-.08, 0.0, d.y));
  c += disc * vec3(40.0, 32.0, 22.0) * smoothstep(.99985, .99997, dot(d, sd));
  return c;
}`;

export function makeSky(renderer) {
  const g = new THREE.SphereGeometry(1, 48, 24);
  const mk = (disc) => new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { ...U },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `uniform vec3 uSunDir; varying vec3 vD; ${SKYF} void main() { gl_FragColor = vec4(skyCol(normalize(vD), uSunDir, ${disc}), 1.0); }`,
  });
  // il cielo si disegna una volta in una mappa cubica: poi e' una sola lettura di texture
  const rt = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const s = new THREE.Scene(), m = new THREE.Mesh(g, mk('0.0')); m.frustumCulled = false; s.add(m);
  const cc = new THREE.CubeCamera(.1, 10, rt); cc.update(renderer, s);
  U.uSky.value = rt.texture;
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { ...U },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */`uniform samplerCube uSky; varying vec3 vD; ${FINISH}
      void main() { vec3 d = normalize(vD); vec3 c = textureLod(uSky, d, 0.0).rgb;
        float s = dot(d, uSunDir); c += vec3(30.0, 25.0, 17.0) * smoothstep(.99980, .99995, s) + vec3(1.0, .75, .45) * pow(max(s, 0.0), 900.0) * 1.5;
        c = mix(c, uFog.rgb, (1.0 - smoothstep(.0, .10, d.y)) * .75);
        gl_FragColor = vec4(tone(c), 1.0); }`,
  });
  const sky = new THREE.Mesh(g, mat); sky.frustumCulled = false; sky.renderOrder = 10;   // per ultimo tra gli opachi: niente pixel sprecati
  return sky;
}

// Oggetti in movimento: soldati, armi, casse. Sole con ombra propria + luce ambiente presa dalle sonde + riflesso del cielo.
export function litMaterial(o = {}) {
  const d = {};
  if (o.map) d.MAPS = 1;
  if (o.vertexColors) d.VCOL = 1;
  if (o.tint) d.TINT = 1;
  if (o.glass) d.GLASS = 1;
  if (o.fp) d.FP = 1;
  const m = new THREE.ShaderMaterial({
    defines: d, transparent: !!o.glass, depthWrite: !o.glass, side: o.side ?? THREE.FrontSide,
    uniforms: {
      ...U, uMap: { value: o.map || null }, uNor: { value: o.normalMap || null }, uOrm: { value: o.orm || null },
      uUp: { value: new THREE.Vector3(.5, .55, .65) }, uDn: { value: new THREE.Vector3(.25, .22, .2) }, uSun: { value: 1 },
      uSuit: { value: new THREE.Vector3(.36, .40, .24) }, uVest: { value: new THREE.Vector3(.62, .50, .33) }, uColor: { value: new THREE.Color(o.color ?? 0xffffff) },
      uRM: { value: new THREE.Vector2(o.roughness ?? .6, o.metalness ?? 0) }, uGlow: { value: new THREE.Vector3() }, uHurt: { value: 0 },
    },
    vertexShader: /* glsl */`
      #include <common>
      #include <skinning_pars_vertex>
      varying vec2 vUv; varying vec3 vW, vN, vC;
      #ifdef VCOL
        attribute vec4 color;
      #endif
      void main() {
        #include <beginnormal_vertex>
        #include <skinbase_vertex>
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vUv = uv; vC = vec3(1.0);
        #ifdef VCOL
          vC = color.rgb;
        #endif
        vec4 w = modelMatrix * vec4(transformed, 1.0); vW = w.xyz;
        vN = normalize(mat3(modelMatrix) * objectNormal);
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap, uNor, uOrm; uniform samplerCube uSky; uniform vec3 uUp, uDn, uSunCol, uSuit, uVest, uColor, uGlow; uniform float uSun, uHurt; uniform vec2 uRM;
      varying vec2 vUv; varying vec3 vW, vN, vC;
      ${FINISH}
      void main() {
        vec3 N = normalize(vN), V = normalize(cameraPosition - vW);
        if (!gl_FrontFacing) N = -N;
        vec3 alb = uColor * vC; float ro = uRM.x, me = uRM.y, ao = 1.0;
        #ifdef MAPS
          alb = texture2D(uMap, vUv).rgb * uColor;
          vec3 o = texture2D(uOrm, vUv).rgb; ao = o.r; ro = o.g; me = o.b;
          vec3 t = texture2D(uNor, vUv).xyz * 2.0 - 1.0;
          vec3 q0 = dFdx(vW), q1 = dFdy(vW); vec2 s0 = dFdx(vUv), s1 = dFdy(vUv);
          vec3 a1 = cross(q1, N), a0 = cross(N, q0);
          vec3 T = a1 * s0.x + a0 * s1.x, B = a1 * s0.y + a0 * s1.y;
          float dm = max(dot(T, T), dot(B, B)); float sc = dm == 0.0 ? 0.0 : inversesqrt(dm);
          N = normalize(T * (t.x * sc) - B * (t.y * sc) + N * t.z);
        #endif
        #ifdef TINT
          // il canale blu dice quale stoffa e': 0 niente, 1/3 tuta, 2/3 giubbotto, 1 lente
          float k = me * 3.0; me = 0.0;
          alb *= mix(vec3(1.0), uSuit * 2.0, max(0.0, 1.0 - abs(k - 1.0) * 2.0)) * mix(vec3(1.0), uVest * 1.7, max(0.0, 1.0 - abs(k - 2.0) * 2.0));
          if (k > 2.6) { ro = .08; me = .6; }
        #endif
        float nl = max(dot(N, uSunDir), 0.0), nv = max(dot(N, V), 1e-3);
        vec3 H = normalize(V + uSunDir); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
        float a = max(ro * ro, .012), a2 = a * a, dn = nh * nh * (a2 - 1.0) + 1.0;
        vec3 F0 = mix(vec3(.04), alb, me), F = F0 + (1.0 - F0) * pow(1.0 - vh, 5.0);
        float gk = a * .5; float G = 1.0 / ((nl * (1.0 - gk) + gk) * (nv * (1.0 - gk) + gk) * 4.0);
        vec3 sp = F * min(a2 / (3.14159 * dn * dn) * G, 24.0);
        vec3 amb = mix(uDn, uUp, N.y * .5 + .5);
        vec3 c = alb * (1.0 - me) * (amb * ao + uSunCol * nl * uSun) + sp * uSunCol * 3.14159 * nl * uSun * .8;
        vec3 R = reflect(-V, N);
        vec3 env = textureLod(uSky, R, ro * 7.0).rgb;
        float occ = clamp(dot(mix(uDn, uUp, R.y * .5 + .5), vec3(.33)) / .55, 0.0, 1.3);
        vec3 Fe = F0 + (max(vec3(1.0 - ro), F0) - F0) * pow(1.0 - nv, 5.0);
        c += env * Fe * occ * mix(ao, 1.0, .2);
        float al = 1.0;
        #ifdef GLASS
          al = clamp(.10 + dot(Fe, vec3(.6)) + dot(sp, vec3(.2)), 0.0, 1.0); c = env * occ * .9 + sp * uSunCol * uSun;
        #endif
        c += uGlow; c = mix(c, vec3(1.0, .12, .05), uHurt);
        #ifndef FP
          c = fogged(c, vW);
        #endif
        gl_FragColor = vec4(tone(c), al);
      }`,
  });
  return m;
}

export function makeRenderer(canvas, q) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: q.aa, powerPreference: 'high-performance', stencil: false });
  r.outputColorSpace = THREE.LinearSRGBColorSpace;   // la curva e la gamma sono gia' negli shader
  r.toneMapping = THREE.NoToneMapping;
  r.autoClear = false;
  r.info.autoReset = false;
  return r;
}

// Ombra in tempo reale dei soli personaggi, attorno al punto di vista.
export class DynShadow {
  constructor() {
    const s = 1024;
    this.rt = new THREE.WebGLRenderTarget(s, s, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.rt.depthTexture = new THREE.DepthTexture(s, s, THREE.UnsignedIntType);
    this.cam = new THREE.OrthographicCamera(-22, 22, 22, -22, 1, 90);
    this.cam.layers.set(1);
    this.mat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
    U.uShadow.value = this.rt.depthTexture;
    this.b = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  }
  render(renderer, scene, p) {
    const c = this.cam, t = 44 / 1024;
    c.position.copy(p).addScaledVector(SUN_DIR, 45); c.up.set(0, 1, 0); c.lookAt(p); c.updateMatrixWorld();
    // aggancio al texel: l'ombra non trema quando ci si muove
    const x = c.position.clone().applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(c.quaternion).invert());
    const dx = Math.round(x.x / t) * t - x.x, dy = Math.round(x.y / t) * t - x.y;
    c.translateX(dx); c.translateY(dy); c.updateMatrixWorld();
    U.uShadowM.value.copy(this.b).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse.copy(c.matrixWorld).invert());
    const o = scene.overrideMaterial; scene.overrideMaterial = this.mat;
    renderer.setRenderTarget(this.rt); renderer.clear(); renderer.render(scene, c); renderer.setRenderTarget(null);
    scene.overrideMaterial = o; U.uShadowOn.value = 1;
  }
}
