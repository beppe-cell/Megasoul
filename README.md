# Fly Killer

Sparatutto per telefono, come web app (PWA): nessuno store, nessun costo.
In una casa su due piani in 3D si nascondono delle mosche: si posano su qualsiasi superficie
(pavimento, muri, vetri, soffitto, mobili) e si moltiplicano. Funziona su
iPhone (Safari), Android (Chrome) e computer.

## Come si gioca

- Comandi da sparatutto per telefono, semplificati:
  - **pollice sinistro**: joystick per camminare (compare dove appoggi il dito); le scale si salgono
    da sole, si arriva anche al soppalco;
  - **pollice destro**: trascina per mirare;
  - **tasto rosso**: spara, tieni premuto per la raffica; trascinandolo continui a mirare;
  - **tasto ricarica** sopra il tasto rosso (a vuoto ricarica da sola);
  - **tasto Apri / Chiudi**: compare vicino alla porta di legno del soggiorno (parete ovest, vicino
    all'angolo); la porta gira sui cardini verso una camera da letto con scrivania e PC, e dalla sua
    finestra si vede lo stesso paesaggio. Le mosche possono entrarci solo a porta aperta; se la
    chiudi con una mosca dentro, la senti ronzare dietro la porta.
- **Mira: Dito + giroscopio** (facoltativo): la mira segue anche i movimenti del telefono.
- Sul computer: WASD o frecce per camminare, trascina col mouse sulla metà destra per mirare,
  barra spaziatrice per sparare, R ricarica, E apre/chiude la porta (da vicino), Esc pausa.
- All'inizio in casa ci sono **due mosche**, posate in punti a caso lontani da te e fuori vista.
  Ogni **30 secondi** ogni coppia di mosche vive ne fa nascere un'altra, vicino a uno dei due
  genitori se da lì la vedi, altrimenti altrove in vista (2, 3, 4, 6, 9...). Una mosca rimasta
  sola non si riproduce. Le mosche nascono sempre su superfici che il giocatore vede.
- Vinci quando le hai abbattute tutte (record: il tempo più breve). Perdi se arrivano a **12**.
- Ogni mosca abbattuta vale **una moneta**, ma resta "in palio": le monete si incassano solo se
  liberi la casa. Se perdi o esci dalla partita sono perse. Il totale resta salvato sul telefono.
- Le mosche non attaccano: stanno posate per qualche secondo, poi volano altrove, preferendo i
  posti che non vedi. Quando decollano il ronzio 3D si sente da tutta la stanza (più forte al
  decollo), così capisci da dove sono partite; da posate ronzano a tratti, solo da vicino.
  Basta un colpo. Con il mirino sopra una mosca, la mosca prende un contorno rosso.
- **Grafica** (Impostazioni e pausa): Alta aggiunge occlusione ambientale, bagliore, curva filmica,
  vignettatura e pulviscolo nella luce; Bassa disegna senza passaggi. Se nei primi secondi della prima
  partita il telefono va sotto i 38 fotogrammi al secondo, passa da sola a Bassa.
- In pausa, "Riprendi dal centro del soggiorno" ti riporta al punto di partenza (se resti incastrato).
- Arma: pistola Beretta M9, caricatore da 15 colpi, impugnata a due mani. A riposo è bassa sulla
  destra; va in mira (al centro, mirino allineato) solo mentre spari e torna giù poco dopo l'ultimo colpo.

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
  i vetri sono più chiari e attorno alla casa ci sono prato e panorama (vedi `assets/env/`). Le luci sono già dipinte
  nella texture: la casa si disegna senza illuminazione. Il giocatore parte dal punto `ORIGIN` di
  `main.js` (coordinate del modello); giocatore e mosche urtano tutte le superfici grazie a un BVH
  (three-mesh-bvh).
- `assets/maps/cozyroom.glb`: camera da letto **"Cozy Room"** (OBJ esportato da Blender, dato dall'autore
  del gioco con alcune texture; fonte e licenza del modello: da indicare). Convertita per il gioco: metri,
  una mesh per materiale, tolte la porta originale, la luna fuori dalla finestra e la parete della porta
  (la ricostruisce il gioco con il vano della porta di casa); texture di pavimento, tappeto e legno
  ritagliate sulle loro isole UV, maschera del filtro come trasparenza, colore dei muri dalla sua
  texture; gli altri colori (il file .mtl non c'era) sono scelti a mano. A differenza della casa è
  illuminata in tempo reale (luce della stanza più luci della scena). La porta di casa è la porta di
  legno sulla parete ovest del soggiorno: il gioco ne stacca i triangoli dalla mesh della casa e la fa
  girare sui cardini; lato stanza ha il legno dell'armadio e il pomello del modello.
- `assets/enemies/housefly.glb`: **"Housefly"** di **schmoldt.art**, da
  https://sketchfab.com/3d-models/housefly-5fe7cbd25f9a446d8bae005893d010dd, licenza **CC BY 4.0**.
  Modifiche: tolta la base d'esposizione, tenuti solo posizione/normali/UV, texture ridotte a 512
  px (ali e peli a colori quantizzati), tolte le estensioni di trasparenza e riflesso. Nel gioco le
  ali sono divise in sinistra e destra e animate (battito, apertura, torsione) e sono più scure;
  la mosca è lunga 15 cm.
- `assets/env/panorama.jpg` e `assets/env/grass.jpg`: paesaggio attorno alla casa ed erba del prato,
  generati con Gemini (Google) per questo gioco. Nel panorama il cielo in alto sfuma in un colore
  unico; nel gioco la foto copre mezzo giro su un cilindro e si ripete specchiata. L'erba è resa
  ripetibile e schiarita come il prato della foto.
- `assets/sfx/`: effetti sonori, tutti **CC0** (pubblico dominio), tagliati, normalizzati e
  convertiti in mp3 mono per il gioco. Da Freesound (https://freesound.org/s/<numero>/):
  - `shot.mp3`: 402789 "Small pistol gunshot indoors" (acidsnowflake);
  - `casing.mp3`: 210102 "Brass bullet shell casing drop onto concrete" (GrayJoy);
  - `reload.mp3`: 580869 "Beretta pistol reload" (Physon712), accorciata a 1,3 s;
  - `dryfire.mp3`: 119168 "handgun-dryfire" (davdud101);
  - `impact.mp3`: 778028 "Small_Bullet_Very_Soft_Hit_07" (BlondPanda);
  - `splat.mp3`: 515621 "Splat/Squish 4" (mrickey13);
  - `steps_wood.mp3`: 426620 "Footsteps on Wood Floor" (mrh4hn), 6 passi;
  - `steps_grass.mp3`: 521587 "Hiking Boot Footsteps on Grass" (Fission9), 6 passi;
  - `buzz.mp3`: 352057 "Single House Fly" (Kinoton), 2,5 s in loop;
  - `breed.mp3`: 709277 "Swarm of insects" (professionalaudioprofessional);
  - `win.mp3`, `lose.mp3`: 626259 "You've succeeded" e 626260 "You failed" (Rolly-SFX).
  `tick.mp3` e `click.mp3`: "Interface Sounds" di Kenney (www.kenney.nl, CC0), via OpenGameArt.
- `assets/ui/menu-portrait.jpg`, `assets/ui/menu-landscape.jpg` e le icone in `icons/`: generate con
  Gemini (Google) per questo gioco.
- `assets/weapons/m9.glb`: Beretta M9, convertita dal modello OBJ fornito (texture PBR ridotte a 1024,
  occlusione/ruvidità/metallo in un'unica texture). Origine sull'impugnatura, misure reali in metri,
  canna verso -Z. Pose a schermo (riposo, mira, ricarica) e presa delle mani in `VM` e `GRIP` dentro
  `main.js`.
- `assets/weapons/arms.glb`: **"FREE GameReady [FPS Female Arms]"** di **BAMEN**
  (https://sketchfab.com/bamenwo05), da
  https://sketchfab.com/3d-models/free-gameready-fps-female-arms-007f5dd998ad4376943ed6fb3dfa2e15,
  licenza **CC BY 4.0** (http://creativecommons.org/licenses/by/4.0/). Modifiche: tolte tangenti e UV
  secondarie, texture ridotte e in JPEG. Nel gioco (`viewmodel.js`) le braccia sono mosse in cinematica
  inversa con un osso di torsione aggiunto all'avambraccio, così polsi e gomiti restano in pose naturali.

## File

- `index.html`: interfaccia e stile. `main.js`: gioco (Three.js; effetti visivi generati nel codice,
  suoni registrati con riserva sintetizzata se non si caricano). `viewmodel.js`: braccia in prima
  persona (presa delle dita, cinematica inversa). `sw.js`: offline.
- `vendor/three.module.min.js`, `vendor/addons/` (GLTFLoader, BufferGeometryUtils, post-produzione: EffectComposer, bagliore, FXAA): Three.js r160
  (licenza MIT, `vendor/three.LICENSE`).
- `vendor/three-mesh-bvh.module.js`: three-mesh-bvh 0.7.8 (licenza MIT, `vendor/three-mesh-bvh.LICENSE`).
- `vendor/n8ao.module.js`: N8AO 1.9.4, occlusione ambientale (licenza CC0, `vendor/n8ao.LICENSE`); import adattati alla importmap.
- Prova sul computer: `python3 -m http.server` e apri `http://localhost:8000/?debug`.
