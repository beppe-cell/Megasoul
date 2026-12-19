# Intrusi

Sparatutto per telefono, come web app (PWA): nessuno store, nessun costo.
Mosche giganti invadono una cucina in 3D: entrano dalla finestra, escono dalla pattumiera e si
posano dappertutto, su pavimento, muri, soffitto, mobili e frutta. Funziona su iPhone (Safari),
Android (Chrome) e computer.

## Come si gioca

- Sei al centro della cucina. Mira col centro dello schermo e tocca per sparare; tieni premuto
  per la raffica.
- **Comandi: Giroscopio** (predefinito): giri il telefono come se guardassi intorno a te. Da
  seduto, trascina il dito di lato per voltarti.
- **Comandi: Dito**: trascina per guardare, tocca per sparare, tieni premuto fermo per la raffica.
- Sul computer: trascina col mouse, clic o barra spaziatrice per sparare, R ricarica, Esc pausa.
- Mosca nera: 2 colpi. Moscone verde: 4 colpi, da posato sputa gocce d'acido (abbattile al volo).
  Moscerini: arrivano a sciami, un colpo basta.
- Le mosche posate prima o poi si lanciano sulla tua faccia. Colpite in volo valgono 50 punti in
  più. Le frecce ai bordi indicano le mosche fuori schermo (rosse: in picchiata su di te).
- In pausa, "Riprendi guardando la finestra" rimette la finestra davanti a te.
- Arma: pistola Beretta M9, caricatore da 15 colpi (ricarica automatica a vuoto o col tasto).

## Pubblicare (serve https)

Il giroscopio su iPhone funziona solo su https. Gratis:

- **GitHub Pages**: Settings → Pages → Deploy from a branch → scegli il branch e la cartella `/ (root)`.
  Indirizzo: `https://<utente>.github.io/<repo>/`.
- **Netlify Drop**: trascina la cartella del progetto su app.netlify.com/drop.

Su iPhone: apri il link in Safari → Condividi → Aggiungi alla schermata Home, per averlo a schermo
intero e offline.

## Asset

- `assets/weapons/m9.glb`: Beretta M9, convertita dal modello OBJ fornito (texture PBR ridotte a 1024,
  occlusione/ruvidità/metallo in un'unica texture). Origine sull'impugnatura, misure reali in metri,
  canna verso -Z. Posa a schermo regolabile in `GUN` dentro `main.js`.

## File

- `index.html`: interfaccia e stile. `main.js`: gioco (Three.js; cucina, texture e suoni sono
  generati nel codice, nessuna immagine da scaricare). `sw.js`: offline.
- `vendor/three.module.min.js`, `vendor/addons/` (GLTFLoader): Three.js r160 (licenza MIT, `vendor/three.LICENSE`).
- Prova sul computer: `python3 -m http.server` e apri `http://localhost:8000/?debug`.
