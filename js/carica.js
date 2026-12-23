// File indispensabili: su rete mobile una richiesta su sessanta puo' cadere, anche a meta'. Si riprova prima di arrendersi.
export async function prendi(u, tipo = 'arrayBuffer') {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(u, i ? { cache: 'reload' } : undefined);
      if (!r.ok) throw new Error('errore ' + r.status);
      return await r[tipo]();
    } catch (e) {
      if (i === 3) throw new Error(`${u.split('?')[0].split('/').pop()}: ${e.message}`);
      await new Promise((ok) => setTimeout(ok, 500 * 3 ** i));
    }
  }
}
