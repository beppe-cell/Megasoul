# Intrusi

Sparatutto in realtà aumentata per telefono, come web app (PWA): nessuno store, nessun costo.
La fotocamera posteriore fa da sfondo, il giroscopio orienta la visuale e i nemici escono dal
pavimento intorno al giocatore. Funziona su iPhone (Safari) e Android (Chrome).

## Come si gioca

- Resta fermo in un punto libero e ruota su te stesso: il gioco segue la rotazione del telefono,
  non gli spostamenti (sul web l'iPhone non dà il tracciamento della posizione).
- Mira col centro dello schermo, tocca per sparare, tieni premuto per la raffica.
- Grigi: corrono verso di te e colpiscono da vicino. Arancioni: si fermano e sparano sfere che puoi abbattere.
- Colpo nell'occhio: doppio danno. Le frecce ai bordi indicano i nemici fuori schermo.

## Calibrazione (menu Pausa)

- **Altezza del telefono**: distanza dal pavimento; se sbagliata i nemici sembrano galleggiare o affondare.
- **Campo visivo**: se i nemici scivolano quando ti giri, cambia questo valore finché la griglia resta ferma.
- **Ritardo dell'immagine**: compensa il ritardo della fotocamera (i nemici "anticipano" la rotazione).
- **Griglia sul pavimento**: accendila per controllare che resti incollata al pavimento reale.

## Pubblicare (serve https)

Fotocamera e giroscopio funzionano solo su https. Gratis:

- **GitHub Pages**: Settings → Pages → Deploy from a branch → scegli il branch e la cartella `/ (root)`.
  Indirizzo: `https://<utente>.github.io/<repo>/`.
- **Netlify Drop**: trascina la cartella del progetto su app.netlify.com/drop.

Su iPhone: apri il link in Safari → Condividi → Aggiungi alla schermata Home, per averlo a schermo
intero e offline.

## File

- `index.html`: interfaccia e stile. `main.js`: gioco (Three.js). `sw.js`: offline.
- `vendor/three.module.min.js`: Three.js r160 (licenza MIT, `vendor/three.LICENSE`).
- Prova sul computer: `python3 -m http.server` e apri `http://localhost:8000/?debug`
  (senza giroscopio si trascina per guardare).
