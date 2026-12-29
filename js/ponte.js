// Ponte: i giocatori si parlano attraverso un server.
// Con CASA scritto qui sotto si usa solo il nostro server (cartella server/): niente collegamenti diretti, quindi nessuno vede l'indirizzo IP degli altri.
// Senza, fa da riserva quando due reti non si lasciano collegare (tipico di 4G/5G, Wi-Fi pubblici, router severi) e passa da server MQTT pubblici.
// In tutti e due i casi i pacchi sono cifrati da giocatore a giocatore: a ogni ingresso ognuno crea chiavi nuove, che spariscono all'uscita. Il server non le ha.
// Si usano piu' server insieme: su tutti ci si annuncia, i dati vanno sul primo dell'elenco dove l'altro si e' fatto sentire da poco.
// Quei server chiudono la porta a chi manda troppi messaggi: tutto cio' che c'e' da dire parte in un pacco solo, al massimo ogni PASSO millisecondi.
const Q = new URLSearchParams(location.search).get('casa');
export const CASA = /^ws:\/\/127\.0\.0\.1:\d+$/.test(Q || '') ? Q : '';      // per esempio 'wss://ultima-zona.nome.workers.dev'
const SERVER = [
  { u: 'wss://public.cloud.shiftr.io/', nome: 'public', chiave: 'public' },
  { u: 'wss://broker.hivemq.com:8884/mqtt' },
  { u: 'wss://broker.emqx.io:8084/mqtt' },
];
const PASSO = CASA ? 45 : 75, BATTITO = 2500, PERSO = 8500, enc = new TextEncoder(), dec = new TextDecoder(), ora = () => performance.now();
const testo = (s) => { const b = enc.encode(s); return [b.length >> 8, b.length & 255, ...b]; };
function pacchetto(tipo, testa, corpo) {
  let n = testa.length + (corpo ? corpo.length : 0); const l = [tipo]; do { let d = n % 128; n = Math.floor(n / 128); if (n) d |= 128; l.push(d); } while (n);
  const o = new Uint8Array(l.length + testa.length + (corpo ? corpo.length : 0)); o.set(l); o.set(testa, l.length); if (corpo) o.set(corpo, l.length + testa.length); return o;
}

// un server: un solo collegamento per tutte le stanze aperte, si riapre da solo finche' serve
class Server {
  constructor(o, i) { Object.assign(this, o); this.i = i; this.arg = new Map(); this.ok = false; this.prove = 0; this.buf = new Uint8Array(0); }
  prendi(t, f) { this.arg.set(t, f); clearTimeout(this.fine); if (this.ok) this.iscrivi(t); else this.apri(); }
  lascia(t) { this.arg.delete(t); if (this.ok) this.manda(pacchetto(0xA2, [0, 2, ...testo(t)])); if (!this.arg.size) { clearTimeout(this.fine); this.fine = setTimeout(() => { if (!this.arg.size) this.chiudi(); }, 20000); } }
  iscrivi(t) { this.manda(pacchetto(0x82, [0, 1, ...testo(t), 0])); }
  manda(b) { try { if (this.w && this.w.readyState === 1) this.w.send(b); } catch (e) { /* si riapre */ } }
  pubblica(t, b) { if (this.ok) this.manda(pacchetto(0x30, testo(t), b)); }
  apri() {
    if (this.w || !this.arg.size) return; clearTimeout(this.riT); let w; try { w = new WebSocket(this.u, 'mqtt'); } catch (e) { this.riprova(); return; } this.w = w; w.binaryType = 'arraybuffer'; this.buf = new Uint8Array(0);
    const lim = setTimeout(() => { if (this.w === w && !this.ok) this.caduto(w); }, 12000);
    w.onopen = () => this.manda(pacchetto(0x10, [...testo('MQTT'), 4, this.nome ? 0xC2 : 2, 0, 30, ...testo('uz' + Math.random().toString(36).slice(2, 14)), ...(this.nome ? [...testo(this.nome), ...testo(this.chiave)] : [])]));
    w.onmessage = (e) => { if (this.w === w) { this.sentito = ora(); this.leggi(new Uint8Array(e.data), () => clearTimeout(lim), w); } }; w.onclose = w.onerror = () => { clearTimeout(lim); this.caduto(w); };
  }
  caduto(w) { if (this.w !== w) return; this.chiudi(); this.riprova(); }
  chiudi() { const w = this.w; this.w = null; this.ok = false; clearInterval(this.ping); if (w) { w.onclose = w.onerror = w.onmessage = w.onopen = null; try { w.close(); } catch (e) { /* gia' chiuso */ } } }
  riprova() { clearTimeout(this.riT); if (this.arg.size) this.riT = setTimeout(() => this.apri(), Math.min(20000, 700 * 2 ** this.prove++)); }
  // un messaggio WebSocket puo' portare mezzo pacchetto o piu' di uno
  leggi(a, pronto, w) {
    if (this.buf.length) { const q = new Uint8Array(this.buf.length + a.length); q.set(this.buf); q.set(a, this.buf.length); a = q; } let o = 0;
    while (o < a.length) {
      let p = o + 1, n = 0, k = 1, d = 128; while (p < a.length && d & 128 && k < 3e8) { d = a[p++]; n += (d & 127) * k; k *= 128; } if (d & 128 || p + n > a.length) break; const t = a[o] >> 4, c = a.subarray(p, p + n); o = p + n;
      if (t === 2) { pronto(); if (c[1]) { this.prove = 6; this.caduto(w); return; } this.ok = true; this.prove = 0; for (const g of this.arg.keys()) this.iscrivi(g); this.ping = setInterval(() => { if (ora() - this.sentito > 40000) this.caduto(w); else this.manda(new Uint8Array([0xC0, 0])); }, 12000); }
      else if (t === 9) { for (const f of this.arg.values()) f(null, this.i); }
      else if (t === 3) { const l = c[0] << 8 | c[1], f = this.arg.get(dec.decode(c.subarray(2, 2 + l))); if (f) f(c.slice(2 + l), this.i); }
    }
    this.buf = a.slice(o);
  }
}
// il nostro server: un collegamento per stanza, i pacchi viaggiano senza altra busta
class Casa {
  constructor(tipo) { this.i = 0; this.tipo = tipo; this.ok = false; this.prove = 0; this.arg = new Map(); }
  prendi(t, f) { this.arg.set(t, f); this.t = t; this.f = f; aperte.add(this); this.apri(); }
  lascia() { this.arg.clear(); aperte.delete(this); clearTimeout(this.riT); this.chiudi(); }
  pubblica(t, b) { if (this.ok) try { this.w.send(b); } catch (e) { /* si riapre */ } }
  apri() {
    if (this.w || !this.arg.size) return; clearTimeout(this.riT); let w; try { w = new WebSocket(`${CASA}/${this.tipo}/${this.t}`); } catch (e) { this.riprova(); return; } this.w = w; w.binaryType = 'arraybuffer';
    const lim = setTimeout(() => { if (!this.ok) this.caduto(w); }, 10000);
    w.onopen = () => { clearTimeout(lim); this.ok = true; this.nato = this.sentito = ora(); this.ping = setInterval(() => { if (ora() - this.sentito > 25000) this.caduto(w); else w.send('p'); }, 10000); this.f(null, 0); };
    w.onmessage = (e) => { this.sentito = ora(); if (typeof e.data !== 'string') { this.prove = 0; this.f(new Uint8Array(e.data), 0); } }; w.onclose = w.onerror = () => { clearTimeout(lim); this.caduto(w); };
  }
}
for (const k of ['caduto', 'chiudi', 'riprova']) Casa.prototype[k] = Server.prototype[k];
const aperte = new Set(), server = CASA ? [] : SERVER.map((s, i) => new Server(s, i)), vive = () => CASA ? [...aperte] : server;
addEventListener('online', () => { for (const s of vive()) { s.prove = 0; s.apri(); } }); document.addEventListener('visibilitychange', () => { if (!document.hidden) for (const s of vive()) { s.prove = 0; if (s.w && ora() - s.sentito > 15000) s.caduto(s.w); s.apri(); } });

const b64 = (b) => btoa(String.fromCharCode(...new Uint8Array(b))), un64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0)), S = crypto.subtle, aes = (b) => S.importKey('raw', b, 'AES-GCM', false, ['encrypt', 'decrypt']);
const chiudi = async (k, b) => { const iv = crypto.getRandomValues(new Uint8Array(12)), c = new Uint8Array(await S.encrypt({ name: 'AES-GCM', iv }, k, b)), p = new Uint8Array(12 + c.length); p.set(iv); p.set(c, 12); return p; }, apriB = async (k, p) => new Uint8Array(await S.decrypt({ name: 'AES-GCM', iv: p.subarray(0, 12) }, k, p.subarray(12)));

// una stanza sul ponte. o: { id, entra(id), esce(id), dato(ns, d, da), veloce(buffer, da) }
// Due tipi di pacco. 0, il saluto, chiuso con una chiave che nasce dal codice: porta solo la chiave pubblica e la sigla di chi arriva. 1, tutto il resto, chiuso con la chiave
// di chi manda: ognuno la crea entrando e la consegna agli altri uno per uno, dentro una busta che solo loro possono aprire (ECDH P-256). Chi conosce il codice ma ascolta soltanto non legge niente.
export async function ponte(app, code, o) {
  const h = new Uint8Array(await S.digest('SHA-256', enc.encode(`${app}/${code}/argomento`))), esa = [...h.slice(0, 16)].map((x) => x.toString(16).padStart(2, '0')).join(''), arg = CASA ? esa : 'uz/' + esa, server_ = CASA ? [new Casa(code === 'piazza' ? 'p' : 'r')] : server;
  const K = await aes(await S.digest('SHA-256', enc.encode(`${app}/${code}/chiave`))), coppia = await S.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, false, ['deriveBits']), pub = b64(await S.exportKey('raw', coppia.publicKey)), mia = crypto.getRandomValues(new Uint8Array(32)), MIA = await aes(mia), sigla = crypto.getRandomValues(new Uint8Array(8)), SG = b64(sigla);
  const pari = new Map(), sigle = new Map(); let msg = [], vel = [], pos = null, ult = -1e9, timer = 0, chiuso = false, fuori = Promise.resolve(), dentro = Promise.resolve(), num = 0;
  const parti = (f, quali) => { fuori = fuori.then(async () => { const p = await f(); if (p) for (const i of quali) server_[i].pubblica(arg, p); }).catch((e) => console.warn('ponte', e)); }, tutti = () => server_.map((s) => s.i);
  // pacco: [1][sigla][cifrato: 4 byte di lunghezza, testo JSON, pacchetti veloci in fila]
  const spedisci = (t, veloci, quali) => { const j = enc.encode(JSON.stringify({ ...t, n: ++num, v: veloci.map(([b, a]) => [b.byteLength, a]) })), tot = new Uint8Array(4 + j.length + veloci.reduce((s, [b]) => s + b.byteLength, 0)); new DataView(tot.buffer).setUint32(0, j.length); tot.set(j, 4); let q = 4 + j.length; for (const [b] of veloci) { tot.set(new Uint8Array(b), q); q += b.byteLength; }
    parti(async () => { const c = await chiudi(MIA, tot), p = new Uint8Array(9 + c.length); p[0] = 1; p.set(sigla, 1); p.set(c, 9); return p; }, quali); };
  // saluto: chi sono, di chi ho gia' la chiave (h), e la mia chiave per chi ancora non ce l'ha (w)
  const ciao = () => { if (!chiuso) parti(async () => { const w = {}, ho = []; for (const [id, p] of pari) { if (p.k) ho.push(id); if (!p.sa) w[id] = b64(await chiudi(p.busta, mia)); } const c = await chiudi(K, enc.encode(JSON.stringify({ f: o.id, k: pub, g: SG, h: ho, w }))), p = new Uint8Array(1 + c.length); p.set(c, 1); return p; }, tutti()); };
  // il primo server dove l'altro si e' sentito da poco
  const strada = (p) => { for (const s of server_) if (s.ok && ora() - (p.s[s.i] ?? -1e9) < BATTITO * 2.4) return s.i; return -1; };
  const vuota = () => { clearTimeout(timer); timer = 0; if (pos) { if (!server_.some((s) => s.ok && s.w.bufferedAmount > 16000)) vel.push(pos); pos = null; } if (!msg.length && !vel.length) return; ult = ora(); const q = new Set(); for (const p of pari.values()) if (p.su) { const s = strada(p); if (s >= 0) q.add(s); }
    if (!q.size && pari.size && msg.length && msg.length < 400) { vel = []; timer = setTimeout(vuota, 300); return; }      // nessun server aperto in questo momento: i messaggi sicuri aspettano
    if (q.size) spedisci({ m: msg }, vel, q); msg = []; vel = []; }, presto = () => { if (!timer) timer = setTimeout(vuota, Math.max(0, ult + PASSO - ora())); };
  const via = (id) => { const p = pari.get(id); if (!p) return; pari.delete(id); sigle.delete(p.g); if (p.su) o.esce(id); }, su = (id, p) => { if (!p.su) { p.su = true; o.entra(id); } };
  const saluto = async (b, i) => {
    let t; try { t = JSON.parse(dec.decode(await apriB(K, b.subarray(1)))); } catch (e) { return; } const da = t && t.f; if (chiuso || typeof da !== 'string' || da === o.id || da.length > 80 || typeof t.k !== 'string' || typeof t.g !== 'string' || t.k.length > 100 || t.g.length !== 12) return;
    let p = pari.get(da), rispondi = false; if (p && (p.pub !== t.k || p.g !== t.g)) return;      // il primo che si presenta con un nome lo tiene: nessuno puo' prenderne il posto
    if (!p) { if (pari.size > 300 || sigle.has(t.g) || t.g === SG) return; const bit = new Uint8Array(await S.deriveBits({ name: 'ECDH', public: await S.importKey('raw', un64(t.k), { name: 'ECDH', namedCurve: 'P-256' }, false, []) }, coppia.privateKey, 256)), lato = enc.encode([o.id + pub, da + t.k].sort().join('|') + code), x = new Uint8Array(bit.length + lato.length); x.set(bit); x.set(lato, bit.length); p = { s: {}, n: new Set(), pub: t.k, g: t.g, busta: await aes(await S.digest('SHA-256', x)), k: null, sa: false, su: false }; pari.set(da, p); sigle.set(t.g, da); rispondi = true; }
    p.t = p.s[i] = ora(); const w = t.w && typeof t.w === 'object' && t.w[o.id]; if (!p.k && typeof w === 'string') try { p.k = await aes(await apriB(p.busta, un64(w))); rispondi = true; } catch (e) { return; }
    const sa = Array.isArray(t.h) && t.h.includes(o.id); if (!sa) rispondi = true; p.sa = sa; if (rispondi && !(ora() - p.ri < 250 && !w)) { p.ri = ora(); ciao(); } if (p.k && p.sa) su(da, p);
  };
  const dati = async (b, i) => {
    const da = sigle.get(b64(b.subarray(1, 9))), p = pari.get(da); if (!p || !p.k) return; let a; try { a = await apriB(p.k, b.subarray(9)); } catch (e) { return; } if (chiuso || pari.get(da) !== p) return; const n = new DataView(a.buffer).getUint32(0); let t; try { t = JSON.parse(dec.decode(a.subarray(4, 4 + n))); } catch (e) { return; }
    p.t = p.s[i] = ora(); if (!t || p.n.has(t.n)) return; p.n.add(t.n); if (p.n.size > 200) p.n.delete(p.n.values().next().value); if (t.x) { via(da); return; } su(da, p);      // lo stesso pacco arrivato da due server vale una volta
    const mio = (x) => !x || x === o.id || Array.isArray(x) && x.includes(o.id); if (Array.isArray(t.m)) for (const x of t.m) if (Array.isArray(x) && typeof x[0] === 'string' && mio(x[2])) o.dato(x[0], x[1], da);
    let q = 4 + n; if (Array.isArray(t.v)) for (const [l, a_] of t.v) { if (!(l > 0) || q + l > a.length) break; if (mio(a_)) o.veloce(a.slice(q, q + l).buffer, da); q += l; }
  };
  const arriva = (b, i) => { if (!b) { ciao(); return; } if (b.length < 30) return; dentro = dentro.then(() => b[0] === 0 ? saluto(b, i) : b[0] === 1 ? dati(b, i) : 0).catch((e) => console.warn('ponte', e)); };
  for (const s of server_) s.prendi(arg, arriva);
  let g = 0; const giro = setInterval(() => { const n = ora(); if (++g % 5 === 0) ciao(); for (const [id, p] of pari) if (n - p.t > PERSO) via(id); }, BATTITO / 5);
  return {
    ha: (id) => !!(pari.get(id) && pari.get(id).su), aperto: () => server_.some((s) => s.ok),
    // l'altro e' sparito dalla strada diretta: qui ha pochi secondi per farsi sentire
    dubbio(id) { const p = pari.get(id); if (p) p.t = Math.min(p.t, ora() - PERSO + BATTITO * 1.5); },
    manda(ns, d, a) { msg.push(a ? [ns, d, a] : [ns, d]); if (ns === 'via') vuota(); else presto(); },
    veloce(b, a) { if (new Uint8Array(b, 0, 1)[0] === 1 && !a) pos = [b, 0]; else if (vel.length < 40) vel.push([b, a || 0]); presto(); },      // delle posizioni conta solo l'ultima
    chiudi() { if (chiuso) return; vuota(); spedisci({ x: 1 }, [], tutti()); chiuso = true; clearInterval(giro); fuori.then(() => { for (const s of server_) if (s.arg.get(arg) === arriva) s.lascia(arg); }); },
  };
}
