// Percorsi dei bot con Recast/Detour (WebAssembly): la mappa delle zone calpestabili e' pronta in assets/world/strade.bin (tools/node/navmesh.mjs).
// Si carica con calma, dopo l'avvio. Se manca o non parte, i bot usano il vecchio grafo dei nodi di js/world.js.
import { prendi } from './carica.js';

const VICINO = { x: 1.4, y: 1.1, z: 1.4 }, LARGO = { x: 3.5, y: 2.6, z: 3.5 }, SOTTO = { x: .6, y: .8, z: .6 };

export class Strade {
  static async carica(url) {
    const [R, bin, zip] = await Promise.all([import('../vendor/recast.js'), prendi('vendor/recast.wasm'), prendi(url('strade.bin'))]);
    await R.init(() => R.modulo({ wasmBinary: bin })); const dati = new Uint8Array(await new Response(new Blob([zip]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
    return new Strade(R, dati);
  }
  constructor(R, dati) { this.nav = R.importNavMesh(dati).navMesh; this.F = new R.QueryFilter(); this.F.includeFlags = 1; this.F.excludeFlags = 0; this.Q = new R.NavMeshQuery(this.nav, { maxNodes: 8192, defaultQueryFilter: this.F }); }
  // il punto calpestabile piu' vicino
  presso(x, y, z, largo = true) { const p = { x, y, z }, f = this.Q.findNearestPoly(p, { filter: this.F, halfExtents: VICINO }); return f.nearestRef ? f : largo ? this.Q.findNearestPoly(p, { filter: this.F, halfExtents: LARGO }) : f; }
  // da un punto all'altro: gli angoli da toccare, [x, y, z]. null se non ci si arriva
  cerca(ax, ay, az, x, y, z) {
    const A = this.presso(ax, ay, az), B = this.presso(x, y, z), Q = this.Q; if (!A.nearestRef || !B.nearestRef) return null; const f = Q.findPath(A.nearestRef, B.nearestRef, A.nearestPoint, B.nearestPoint, { filter: this.F, maxPathPolys: 600 }), n = f.success ? f.polys.size : 0; let V = null;
    if (n) {
      const u = f.polys.get(n - 1), fine = u === B.nearestRef ? B.nearestPoint : Q.closestPointOnPoly(u, B.nearestPoint).closestPoint, meta = Math.hypot(fine.x - B.nearestPoint.x, fine.z - B.nearestPoint.z);
      // strada incompleta: va bene solo se e' tanto lunga da non starci tutta
      if (meta < 3 || n >= 600) { const s = Q.findStraightPath(A.nearestPoint, fine, f.polys, { maxStraightPathPoints: 300 }), v = s.straightPath, k = s.straightPathCount; if (s.success && k) { V = []; for (let i = 0; i < k; i++) V.push([v.get(i * 3), v.get(i * 3 + 1), v.get(i * 3 + 2)]); } v.destroy(); s.straightPathFlags.destroy(); s.straightPathRefs.destroy(); }
    }
    f.polys.destroy(); return V;
  }
  // si va dritti da qui a li' restando sul calpestabile?
  dritto(ax, ay, az, x, y, z) {
    const A = this.Q.findNearestPoly({ x: ax, y: ay, z: az }, { filter: this.F, halfExtents: SOTTO }); if (!A.nearestRef) return false; const h = this.Q.raycast(A.nearestRef, A.nearestPoint, { x, y, z }, { filter: this.F }); if (!h.success || h.t < 1) return false;
    const u = h.path[h.path.length - 1]; return !u || Math.abs(this.Q.closestPointOnPoly(u, { x, y, z }).closestPoint.y - y) < 1;       // stesso piano, non quello di sopra
  }
}
