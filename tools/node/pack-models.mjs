// Comprime i modelli per il web: texture in WebP, geometria quantizzata e codificata con meshopt.
// uso: node pack-models.mjs <cartella sorgente> <cartella uscita> [solo questi nomi, separati da virgola: falco, tp, soldier, arms...]
//      node pack-models.mjs <cartella sorgente> <cartella uscita> personaggi robot,samurai...   da <nome>_corpo e <nome>_braccia a <nome>.glb e <nome>-braccia.glb
import { NodeIO, Document } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { reorder, quantize, prune, dedup, weld, mergeDocuments, unpartition } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs';

const [src, out, only, chi] = process.argv.slice(2);
const want = (n) => !only || only.split(',').includes(n);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const WEAPONS = ['falco', 'nibbio', 'vespa', 'toro', 'lince', 'vipera', 'orso', 'airone', 'gufo', 'ariete', 'cinghiale', 'riccio'];

// l'occlusione cotta e' fisicamente giusta ma troppo cupa in gioco: la si alza sul canale rosso
async function orm(file, size) {
  const { data, info } = await sharp(file).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  for (let i = 0; i < data.length; i += info.channels) data[i] = 255 * Math.min(1, (data[i] / 255) * 1.5) ** 0.6;
  return sharp(data, { raw: info }).resize(size, size).webp({ quality: 84 }).toBuffer();
}
const webp = (file, size, q) => sharp(file).removeAlpha().resize(size, size).webp({ quality: q, smartSubsample: true }).toBuffer();

async function textures(doc, name, mat, size = 1024, ormSize = 512, norSize = size) {
  for (const t of doc.getRoot().listTextures()) t.dispose();
  const tex = async (n, buf) => doc.createTexture(n).setMimeType('image/webp').setImage(new Uint8Array(await buf));
  const o = await tex('orm', orm(`${src}/${name}_orm.png`, ormSize));
  mat.setBaseColorTexture(await tex('color', webp(`${src}/${name}_color.png`, size, 86)))
    .setNormalTexture(await tex('normal', webp(`${src}/${name}_normal.png`, norSize, 90)))
    .setMetallicRoughnessTexture(o).setOcclusionTexture(o).setMetallicFactor(1).setRoughnessFactor(1);
}

async function save(doc, name, pattern = /.*/) {
  await doc.transform(dedup(), weld(), reorder({ encoder: MeshoptEncoder }), quantize({ pattern, quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12 }), prune({ keepLeaves: true }), unpartition());
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(`${out}/${name}.glb`, doc);
  console.log(name, Math.round(fs.statSync(`${out}/${name}.glb`).size / 1024), 'KB');
}

fs.mkdirSync(out, { recursive: true });
for (const w of WEAPONS.filter(want)) {
  const doc = await io.read(`${src}/${w}.glb`);
  await textures(doc, w, doc.getRoot().listMaterials().find((m) => m.getName() === w));
  // la quantizzazione sposta i nodi al centro del pezzo: il perno vero resta scritto a parte
  for (const n of doc.getRoot().listNodes()) if (n.getMesh()) n.setExtras({ perno: n.getTranslation().map((x) => +x.toFixed(5)) });
  await save(doc, w);
}
// tutte le armi viste da fuori in un solo file
const tp = new Document();
if (want('tp')) for (const w of WEAPONS) mergeDocuments(tp, await io.read(`${src}/${w}_tp.glb`));
if (want('tp')) {
  const r = tp.getRoot(), scene = tp.createScene('tp');
  const scenes = r.listScenes().filter((s) => s !== scene);
  scenes.forEach((s, i) => {
    const g = tp.createNode(WEAPONS[i]);
    for (const n of s.listChildren()) g.addChild(n);
    scene.addChild(g);
    s.dispose();
  });
  r.setDefaultScene(scene);
  const m = r.listMaterials();
  for (const mesh of r.listMeshes()) for (const p of mesh.listPrimitives()) p.setMaterial(m[0]);
  await save(tp, 'tp');
}
for (const n of ['soldier', 'arms'].filter(want)) {
  const doc = await io.read(`${src}/${n}.glb`);
  await textures(doc, n, doc.getRoot().listMaterials()[0], ...(n === 'soldier' ? [2048, 1024] : []));
  await save(doc, n, /^(?!POSITION|JOINTS|WEIGHTS)/);   // la pelle resta in metri: niente scala nascosta nelle ossa
}
if (only === 'personaggi') for (const n of chi.split(',')) for (const [t, u, ...lati] of [['corpo', '', 1536, 512, 1024], ['braccia', '-braccia', 1024, 512]]) {
  const doc = await io.read(`${src}/${n}_${t}.glb`);
  await textures(doc, `${n}_${t}`, doc.getRoot().listMaterials()[0], ...lati);
  await save(doc, n + u, /^(?!POSITION|JOINTS|WEIGHTS)/);
}
