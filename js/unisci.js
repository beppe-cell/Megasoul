// Unisce gli oggetti di un gruppo (il piano di una casa, un'auto) in una maglia sola, con la luce presa dagli otto angoli di ogni copia.
// Gira in un filo a parte, cosi' a chi gioca non saltano fotogrammi; js/cose.js la usa anche direttamente, per le prove e se il filo non parte.
export const LIN = new Float32Array(256).map((_, i) => (i / 255) ** 2);   // la radice della luce resta radice: la media fra gli angoli si fa sui valori veri
// D: { mod: [{ lo, hi, s, b, d, c, i: [indici da vicino, da lontano] }], co: [{ p, m, t, k, at, l }], sole }; g: { a, b, lo, c: [x, y, z], s, nv, ni }
export function unisci({ mod, co, sole }, g) {
  const P = new Int16Array(g.nv * 4), N = new Int8Array(g.nv * 4), T = new Uint16Array(g.nv * 2), L = new Uint8Array(g.nv * 4), C = new Uint8Array(g.nv * 4), big = g.nv > 65535, I = g.ni.map((n) => big ? new Uint32Array(n) : new Uint16Array(n)), io = [0, 0], F = LIN, q = 32767 / g.s, base = g.lo[1], cu = new Float32Array(144), [gx, gy, gz] = g.c; let v0 = 0;
  for (let i = g.a; i < g.b; i++) {
    const { p, m, t, k, at, l } = co[i], M = mod[k], b = M.b, d = M.d, s = M.s / 65535, [l0, l1, l2] = M.lo, e0 = M.hi[0] - l0 || 1, e1 = M.hi[1] - l1 || 1, e2 = M.hi[2] - l2 || 1, sl = (j) => m[j] * m[j] + m[3 + j] * m[3 + j] + m[6 + j] * m[6 + j] || 1, s0 = sl(0), s1 = sl(1), s2 = sl(2);
    for (let j = 0; j < 144; j++) cu[j] = F[l[j]];
    for (let v = 0; v < M.c; v++) {
      const o = v * 16, w = v0 + v, f = w * 4; const lx = d.getUint16(o, true) * s, ly = d.getUint16(o + 2, true) * s, lz = d.getUint16(o + 4, true) * s, x = lx + l0, y = ly + l1, z = lz + l2;
      const X = p[0] + m[0] * x + m[1] * y + m[2] * z, Y = p[1] + m[3] * x + m[4] * y + m[5] * z, Z = p[2] + m[6] * x + m[7] * y + m[8] * z; P[f] = (X - gx) * q; P[f + 1] = (Y - gy) * q; P[f + 2] = (Z - gz) * q; P[f + 3] = Math.min(1, (Y - base) / 4) * 32767;
      // normale con la scala diversa per asse
      const a = d.getInt8(o + 8) / s0, c = d.getInt8(o + 9) / s1, r = d.getInt8(o + 10) / s2; let nx = m[0] * a + m[1] * c + m[2] * r, ny = m[3] * a + m[4] * c + m[5] * r, nz = m[6] * a + m[7] * c + m[8] * r; const n = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= n; ny *= n; nz *= n;
      N[f] = nx * 127; N[f + 1] = ny * 127; N[f + 2] = nz * 127; T[w * 2] = d.getUint16(o + 12, true); T[w * 2 + 1] = d.getUint16(o + 14, true);
      // luce: otto angoli per le tre direzioni che la normale guarda
      const fx = Math.min(1, Math.max(0, (lx / e0 - .12) / .76)), fy = Math.min(1, Math.max(0, (ly / e1 - .12) / .76)), fz = Math.min(1, Math.max(0, (lz / e2 - .12) / .76)), dx = nx > 0 ? 0 : 3, dy = ny > 0 ? 6 : 9, dz = nz > 0 ? 12 : 15, wx = nx * nx, wy = ny * ny, wz = nz * nz; let R = 0, G = 0, K = 0;
      for (let c8 = 0; c8 < 8; c8++) {      // ordine degli angoli: x, poi profondita', poi quota
        const w8 = (c8 & 1 ? fx : 1 - fx) * (c8 & 2 ? fz : 1 - fz) * (c8 & 4 ? fy : 1 - fy); if (w8 < .002) continue; const o8 = c8 * 18, a8 = w8 * wx, b8 = w8 * wy, d8 = w8 * wz;
        R += cu[o8 + dx] * a8 + cu[o8 + dy] * b8 + cu[o8 + dz] * d8; G += cu[o8 + dx + 1] * a8 + cu[o8 + dy + 1] * b8 + cu[o8 + dz + 1] * d8; K += cu[o8 + dx + 2] * a8 + cu[o8 + dy + 2] * b8 + cu[o8 + dz + 2] * d8;
      }
      const oc = .16 + .84 * b[o + 7] / 255; L[f] = Math.sqrt(R * oc) * 255; L[f + 1] = Math.sqrt(G * oc) * 255; L[f + 2] = Math.sqrt(K * oc) * 255; L[f + 3] = sole[at + v]; C[f] = t[0]; C[f + 1] = t[1]; C[f + 2] = t[2]; C[f + 3] = b[o + 6];
    }
    for (let z = 0; z < 2; z++) { const src = M.i[z], dst = I[z]; let o = io[z]; for (let j = 0; j < src.length; j++) dst[o++] = src[j] + v0; io[z] = o; }
    v0 += M.c;
  }
  return { P, N, T, L, C, I };
}

if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
  let D = null;
  self.onmessage = ({ data }) => {
    if (data.D) { D = data.D; for (const m of D.mod) m.d = new DataView(m.b.buffer, m.b.byteOffset, m.b.byteLength); D.co.forEach((o, i) => { o.l = D.luce.subarray(i * 144, i * 144 + 144); }); return; }
    const r = unisci(D, data.g); self.postMessage({ n: data.n, r }, [r.P, r.N, r.T, r.L, r.C, ...r.I].map((a) => a.buffer));
  };
}
