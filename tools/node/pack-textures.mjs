// Texture della mappa per il gioco.
// uso: node pack-textures.mjs <cartella di textures.py> <assets/world> [parte/parti] [cose]
//   cose: atlante di mobili e auto (modelli.py), con alfa, in <assets/world>/cose; niente normali
//   colore: un KTX2 per strato (ETC1S, 1024 px, livelli gia' pronti), resta compresso anche in memoria video
//   normali: striscia WebP da 512 px per strato
import fs from 'fs';
import sharp from 'sharp';
import { encodeToKTX2 } from 'ktx2-encoder';

const [src, out, part = '0/1', cose] = process.argv.slice(2), [k, n] = part.split('/').map(Number);
const names = fs.readdirSync(src).filter((f) => /^c\d\d\.png$/.test(f)).sort();
const dir = `${out}/${cose ? 'cose' : 'tex'}`; fs.mkdirSync(dir, { recursive: true });
console.log = () => {};
const decode = async (b) => {
  const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { width: info.width, height: info.height, data: new Uint8Array(data) };
};
for (let i = k; i < names.length; i += n) {
  const r = await encodeToKTX2(new Uint8Array(fs.readFileSync(`${src}/${names[i]}`)), {
    isUASTC: false, qualityLevel: cose ? 200 : 235, compressionLevel: 3, generateMipmap: true, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, imageDecoder: decode });
  fs.writeFileSync(`${dir}/${names[i].slice(1, 3)}.ktx2`, r);
  process.stderr.write(`${names[i]} ${r.length >> 10} KB\n`);
}
if (k === 0 && !cose) {
  const s = 512, t = await Promise.all(names.map((f) => sharp(`${src}/n${f.slice(1)}`).removeAlpha().resize(s, s, { kernel: 'mitchell' }).raw().toBuffer()));
  const b = await sharp(Buffer.concat(t), { raw: { width: s, height: s * t.length, channels: 3 } }).webp({ quality: 86, effort: 6, smartSubsample: true }).toBuffer();
  fs.writeFileSync(`${out}/world_n.webp`, b); process.stderr.write(`world_n ${b.length >> 10} KB\n`);
}
