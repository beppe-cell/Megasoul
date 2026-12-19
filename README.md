# Intrusi

Sparatutto per telefono, come web app (PWA): nessuno store, nessun costo.
Mosche giganti invadono una casa su due piani in 3D: entrano dalla finestra aperta, scendono dal
soppalco, arrivano dalla cucina e si posano dappertutto, su pavimento, muri, vetri, soffitto e mobili. Funziona su iPhone (Safari),
Android (Chrome) e computer.

## Come si gioca

- Sei al centro del soggiorno a doppia altezza, davanti alla vetrata. Mira col centro dello schermo
  e tocca per sparare; tieni premuto per la raffica.
- **Comandi: Giroscopio** (predefinito): giri il telefono come se guardassi intorno a te. Da
  seduto, trascina il dito di lato per voltarti.
- **Comandi: Dito**: trascina per guardare, tocca per sparare, tieni premuto fermo per la raffica.
- Sul computer: trascina col mouse, clic o barra spaziatrice per sparare, R ricarica, Esc pausa.
- Mosca nera: 2 colpi. Moscone verde: 4 colpi, da posato sputa gocce d'acido (abbattile al volo).
  Moscerini: arrivano a sciami, un colpo basta.
- Le mosche posate prima o poi si lanciano sulla tua faccia. Colpite in volo valgono 50 punti in
  più. Le frecce ai bordi indicano le mosche fuori schermo (rosse: in picchiata su di te).
- Ondata 1: entrano dall'anta aperta della vetrata. Dall'ondata 2 anche dal soppalco (alle tue
  spalle, in alto), dalla 3 anche dalla cucina.
- In pausa, "Riprendi guardando la finestra" rimette la vetrata davanti a te.
- Arma: pistola Beretta M9, caricatore da 15 colpi (ricarica automatica a vuoto o col tasto).

## Pubblicare (serve https)

Il giroscopio su iPhone funziona solo su https. Gratis:

- **GitHub Pages**: Settings → Pages → Deploy from a branch → scegli il branch e la cartella `/ (root)`.
  Indirizzo: `https://<utente>.github.io/<repo>/`.
- **Netlify Drop**: trascina la cartella del progetto su app.netlify.com/drop.

Su iPhone: apri il link in Safari → Condividi → Aggiungi alla schermata Home, per averlo a schermo
intero e offline.

## Asset

- `assets/maps/duplex.glb`: **"Duplex"** di **SrMonteiro** (https://sketchfab.com/crispimrafael),
  da https://sketchfab.com/3d-models/duplex-70ab4f4164b54afbad87f174f8b285c1, licenza
  **CC BY 4.0** (http://creativecommons.org/licenses/by/4.0/). File originale invariato; nel gioco
  un'anta della vetrata è aperta (fatta scorrere dietro quella accanto), i vetri sono più chiari e
  attorno alla casa ci sono prato e panorama. Le luci sono già dipinte nella texture: la casa si
  disegna senza illuminazione. Il giocatore sta nel punto `ORIGIN` di `main.js` (coordinate del
  modello); le mosche urtano tutte le superfici grazie a un BVH (three-mesh-bvh).
- `assets/weapons/m9.glb`: Beretta M9, convertita dal modello OBJ fornito (texture PBR ridotte a 1024,
  occlusione/ruvidità/metallo in un'unica texture). Origine sull'impugnatura, misure reali in metri,
  canna verso -Z. Posa a schermo regolabile in `GUN` dentro `main.js`.

## File

- `index.html`: interfaccia e stile. `main.js`: gioco (Three.js; mosche, panorama ed effetti sono
  generati nel codice, suoni sintetizzati). `sw.js`: offline.
- `vendor/three.module.min.js`, `vendor/addons/` (GLTFLoader, BufferGeometryUtils): Three.js r160
  (licenza MIT, `vendor/three.LICENSE`).
- `vendor/three-mesh-bvh.module.js`: three-mesh-bvh 0.7.8 (licenza MIT, `vendor/three-mesh-bvh.LICENSE`).
- Prova sul computer: `python3 -m http.server` e apri `http://localhost:8000/?debug`.
