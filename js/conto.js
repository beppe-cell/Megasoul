// Account: un nickname e una coppia di chiavi creata sul telefono. Niente email, niente password, niente da consegnare a un server.
// La sigla (#K7Q2P) nasce dalla chiave pubblica: due persone possono scegliere lo stesso nickname, ma non avere la stessa sigla.
// Entrando in una stanza si firma nome, stanza e collegamento: gli altri controllano la firma, quindi nessuno puo' presentarsi con la sigla di un altro.
const S = crypto.subtle, enc = new TextEncoder(), AL = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', ALG = { name: 'ECDSA', namedCurve: 'P-256' }, FIR = { name: 'ECDSA', hash: 'SHA-256' };
const b64 = (b) => btoa(String.fromCharCode(...new Uint8Array(b))), un64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0)), testo = (code, id, nome) => enc.encode(JSON.stringify(['ultima-zona', code, id, nome]));
const siglaDi = async (pub) => [...new Uint8Array(await S.digest('SHA-256', pub))].slice(0, 5).map((x) => AL[x & 31]).join('');
export const nomeSano = (t) => String(t || '').normalize('NFC').replace(/[^\p{L}\p{N}_ -]/gu, '').replace(/\s+/g, ' ').trim().slice(0, 12);

const archivio = () => new Promise((k, no) => { const r = indexedDB.open('uz-conto', 1); r.onupgradeneeded = () => r.result.createObjectStore('chiavi'); r.onsuccess = () => k(r.result); r.onerror = () => no(r.error); });
const chiedi = (r) => new Promise((k, no) => { r.onsuccess = () => k(r.result); r.onerror = () => no(r.error); });
// la chiave segreta non si puo' leggere nemmeno da qui: resta chiusa nel browser. Senza archivio (navigazione privata) l'account dura finche' la pagina e' aperta
let mio = null;
export function conto() {
  return mio ||= (async () => {
    let c = null, db = null; try { db = await archivio(); c = await chiedi(db.transaction('chiavi').objectStore('chiavi').get('io')); } catch (e) { console.warn('conto', e); }
    if (!c) { c = await S.generateKey(ALG, false, ['sign', 'verify']); try { await chiedi(db.transaction('chiavi', 'readwrite').objectStore('chiavi').put(c, 'io')); if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {}); } catch (e) { console.warn('conto', e); } }
    const pub = await S.exportKey('raw', c.publicKey); return { sigla: await siglaDi(pub), k: b64(pub), firma: async (code, id, nome) => b64(await S.sign(FIR, c.privateKey, testo(code, id, nome))) };
  })();
}
// la sigla di chi si presenta, oppure '' se la firma non torna
export async function controlla(k, f, code, id, nome) {
  try { if (typeof k !== 'string' || typeof f !== 'string' || k.length > 100 || f.length > 100) return ''; const pub = un64(k), c = await S.importKey('raw', pub, ALG, false, ['verify']); return await S.verify(FIR, c, un64(f), testo(code, id, nome)) ? await siglaDi(pub) : ''; } catch (e) { return ''; }
}
