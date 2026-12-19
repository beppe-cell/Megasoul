# Intrusi

Sparatutto per telefono, come web app (PWA): nessuno store, nessun costo.
Mosche giganti invadono una casa su due piani in 3D: spuntano all'improvviso su qualsiasi superficie
(pavimento, muri, vetri, soffitto, mobili), poi si alzano in volo e si posano altrove. Funziona su
iPhone (Safari), Android (Chrome) e computer.

## Come si gioca

- Comandi da sparatutto per telefono, semplificati:
  - **pollice sinistro**: joystick per camminare (compare dove appoggi il dito); le scale si salgono
    da sole, si arriva anche al soppalco;
  - **pollice destro**: trascina per mirare;
  - **tasto rosso**: spara, tieni premuto per la raffica; trascinandolo continui a mirare;
  - **tasto ricarica** sopra il tasto rosso (a vuoto ricarica da sola).
- **Mira: Dito + giroscopio** (facoltativo): la mira segue anche i movimenti del telefono.
- Sul computer: WASD o frecce per camminare, trascina col mouse sulla metà destra per mirare,
  barra spaziatrice per sparare, R ricarica, Esc pausa.
- Le mosche non ti attaccano, ma ogni ondata ha un **tempo**: se scade prima che le abbia
  abbattute tutte, la partita finisce. Il tempo avanzato vale 10 punti al secondo.
- Mosca nera: 2 colpi. Moscone verde metallizzato: 4 colpi. Moscerini: a sciami, un colpo basta.
- Colpite in volo valgono 50 punti in più. Le frecce ai bordi indicano le mosche fuori schermo.
- In pausa, "Riprendi dal centro del soggiorno" ti riporta al punto di partenza (se resti incastrato).
- Arma: pistola Beretta M9, caricatore da 15 colpi.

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
  i vetri sono più chiari e attorno alla casa ci sono prato e panorama. Le luci sono già dipinte
  nella texture: la casa si disegna senza illuminazione. Il giocatore parte dal punto `ORIGIN` di
  `main.js` (coordinate del modello); giocatore e mosche urtano tutte le superfici grazie a un BVH
  (three-mesh-bvh).
- `assets/enemies/housefly.glb`: **"Housefly"** di **schmoldt.art**, da
  https://sketchfab.com/3d-models/housefly-5fe7cbd25f9a446d8bae005893d010dd, licenza **CC BY 4.0**.
  Modifiche: tolta la base d'esposizione, tenuti solo posizione/normali/UV, texture ridotte a 512
  px (ali e peli a colori quantizzati), tolte le estensioni di trasparenza e riflesso. Nel gioco le
  ali sono divise in sinistra e destra e animate (battito, apertura, torsione), le ali sono più
  scure, e due varianti hanno colori diversi (moscone verde metallizzato, moscerino chiaro).
- `assets/weapons/m9.glb`: Beretta M9, convertita dal modello OBJ fornito (texture PBR ridotte a 1024,
  occlusione/ruvidità/metallo in un'unica texture). Origine sull'impugnatura, misure reali in metri,
  canna verso -Z. Posa a schermo regolabile in `GUN` dentro `main.js`.

## File

- `index.html`: interfaccia e stile. `main.js`: gioco (Three.js; panorama ed effetti sono generati
  nel codice, suoni sintetizzati). `sw.js`: offline.
- `vendor/three.module.min.js`, `vendor/addons/` (GLTFLoader, BufferGeometryUtils): Three.js r160
  (licenza MIT, `vendor/three.LICENSE`).
- `vendor/three-mesh-bvh.module.js`: three-mesh-bvh 0.7.8 (licenza MIT, `vendor/three-mesh-bvh.LICENSE`).
- Prova sul computer: `python3 -m http.server` e apri `http://localhost:8000/?debug`.
