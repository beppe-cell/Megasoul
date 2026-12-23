// Riordina, codifica con meshopt e concatena i dati grezzi del mondo in un solo file.
// uso: node pack-world.mjs <cartella raw> <uscita world.bin>
import fs from 'node:fs';
import { MeshoptEncoder } from 'meshoptimizer';
const [raw, out] = process.argv.slice(2);
await MeshoptEncoder.ready;
const man = JSON.parse(fs.readFileSync(`${raw}/manifest.json`));
const rd = (n) => { const b = fs.readFileSync(`${raw}/${n}.bin`); return new Uint8Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const parts = [], dir = {};
let off = 0;
const add = (n, bytes, meta) => { dir[n] = [off, bytes.length, ...meta]; parts.push(bytes); const p = (4 - (bytes.length % 4)) % 4; if (p) parts.push(new Uint8Array(p)); off += bytes.length + p; };
const pad4 = (a, count, stride) => { if (stride % 4 === 0) return [a, stride]; const s = stride + 4 - (stride % 4), r = new Uint8Array(count * s); for (let i = 0; i < count; i++) r.set(a.subarray(i * stride, i * stride + stride), i * s); return [r, s]; };
function mesh(vn, inn) {
  const [count, stride] = man.bufs[vn];
  let v = rd(vn); const i = new Uint32Array(rd(inn).buffer);
  const [remap, unique] = MeshoptEncoder.reorderMesh(i, true, true);
  const r = new Uint8Array(unique * stride);
  for (let k = 0; k < count; k++) if (remap[k] !== 0xffffffff) r.set(v.subarray(k * stride, k * stride + stride), remap[k] * stride);
  add(vn, MeshoptEncoder.encodeVertexBuffer(r, unique, stride), ['v', unique, stride]);
  add(inn, MeshoptEncoder.encodeIndexBuffer(new Uint8Array(i.buffer), i.length, 4), ['i', i.length, 4]);
}
for (const c of man.chunks) mesh(c.v, c.i);
for (const k of man.plants) mesh(`pv${k}`, `pi${k}`);
// collisione: l'ordine dei triangoli deve restare legato allo strato
{ const [n, s] = man.bufs.cp; add('cp', MeshoptEncoder.encodeVertexBuffer(rd('cp'), n, s), ['v', n, s]);
  const i = rd('ci'); add('ci', MeshoptEncoder.encodeIndexSequence(i, i.length / 4, 4), ['s', i.length / 4, 4]); }
for (const n of ['cl', 'hm', 'tr', 'nn', 'ns', 'nt', 'lo', 'gl']) add(n, rd(n), ['r', man.bufs[n][0], man.bufs[n][1]]);
// mobili e auto: l'ordine dei vertici non si tocca, la visibilita' del sole lo segue
for (let k = 0; k < man.cose.mod.length; k++) { const [n, s] = man.bufs[`mv${k}`]; add(`mv${k}`, MeshoptEncoder.encodeVertexBuffer(rd(`mv${k}`), n, s), ['v', n, s]); for (const l of ['ma', 'mb']) { const i = rd(l + k); add(l + k, MeshoptEncoder.encodeIndexBuffer(i, i.length / 4, 4), ['i', i.length / 4, 4]); } }
for (const n of ['ci_', 'cl_']) { const [c, s] = man.bufs[n]; add(n, MeshoptEncoder.encodeVertexBuffer(rd(n), c, s), ['v', c, s]); }
{ const a = rd('cs_'), n = Math.ceil(a.length / 4), r = new Uint8Array(n * 4); r.set(a); add('cs_', MeshoptEncoder.encodeVertexBuffer(r, n, 4), ['v', n, 4]); }
delete man.bufs; man.dir = dir;
const head = Buffer.from(JSON.stringify(man)); const hp = (4 - (head.length % 4)) % 4;
const h = Buffer.alloc(8); h.writeUInt32LE(0x31575a55, 0); h.writeUInt32LE(head.length + hp, 4);
fs.writeFileSync(out, Buffer.concat([h, head, Buffer.alloc(hp, 32), ...parts]));
const sz = (p) => Math.round(Object.entries(dir).filter(([k]) => p.test(k)).reduce((a, [, v]) => a + v[1], 0) / 1024);
console.log('world.bin', Math.round(fs.statSync(out).size / 1024), 'KB; vertici', sz(/^v\d/), 'indici', sz(/^i\d/), 'collisione', sz(/^c[pil]$/), 'piante', sz(/^p/), 'nav', sz(/^n/), 'modelli', sz(/^m[vab]\d/), 'copie', sz(/^ci_/), 'luce', sz(/^cl_/), 'sole', sz(/^cs_/));
