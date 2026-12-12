# Animazioni del protagonista

Obiettivo: animazioni con tanti frame, fluide ed elastiche. Sono rapide e reattive, con
anticipazione, squash and stretch, e capelli e stoffa che seguono il corpo con un frame di ritardo.

- **Riferimento:** `art/raw/player-seed.jpg`, lo sprite approvato. Tutti i frame si generano in
  Gemini partendo da lui, con la stessa qualità e la stessa dimensione dei pixel.
- **Risoluzione nativa:** quella del seme. Gemini l'ha disegnato con pixel da circa 5,9 px
  dell'immagine; ridotto alla sua griglia vera il personaggio è 48×115 px. Nessun rimpicciolimento.
- **Canvas:** 64×128 per idle, camminata e colpito; 128×128 per attacchi, schivata e morte.
  Ancoraggio in basso al centro.
- **Palette:** `art/palette/player.hex`, 63 colori estratti dal seme (64 con la trasparenza). Ogni frame viene portato su
  questi colori, così le animazioni non cambiano tinta tra un frame e l'altro.
- **Velocità base:** 12 fps. Gli attacchi tengono il frame d'impatto per 2-3 tick.
- **Direzioni:** solo vista laterale (destra); la sinistra è lo specchio. Il gioco è un 2D a
  scorrimento: le viste di fronte e di spalle descritte più sotto sono archiviate, non servono più.
- **Nel motore** si aggiungono sopra squash and stretch, bob e flash bianco al colpo (skill
  `game-feel`).

## Elenco

| Animazione | Frame | Chiavi (da generare per prime) | Note |
|---|---|---|---|
| idle | 6 | 1 dritto, 4 più accasciato | respiro: petto e testa salgono di 1 px, loop |
| walk | 8 | 1 contatto dx, 3 passaggio, 5 contatto sx, 7 passaggio | 2, 4, 6, 8 sono in-between |
| run | 8 | 1 spinta dx, 3 volo, 5 spinta sx, 7 volo | busto in avanti, consuma Straordinari |
| roll | 8 | 1 accovacciato, 3 lancio, 5 rotolato, 8 rialzato | invulnerabile dal 2 al 6 |
| salto | 12 | 1 caricamento, 3 stacco, 5 salita, 7 apice, 9 caduta, 11 atterraggio | 1-3 stacco, 4-6 salita, 7-8 apice, 9-10 caduta (loop), 11-12 atterraggio |
| scala a pioli | 6 | 1 mano dx su, 4 mano sx su | loop; vista di spalle laterale sulla scala |
| attacco leggero (taglierino) | 7 | 1 anticipazione, 3 colpo, 5 recupero | 3 = frame smear |
| attacco pesante (transpallet) | 10 | 1 carica, 4 apice, 6 impatto, 9 recupero | recupero lungo, punibile |
| attacco in salto | 6 | 1 caricamento, 3 colpo verso il basso, 5 recupero | anche colpo in picchiata |
| colpito | 4 | 1 impatto, 3 barcollo | flash bianco nel motore |
| morte | 10 | 1 colpo, 4 ginocchia, 7 a terra, 10 fermo | poi "TURNO TERMINATO" |
| caffè (estus) | 10 | 1 prende il bicchiere, 5 beve, 9 abbassa | lento apposta |
| timbra | 8 | 1 badge alzato, 4 strisciata, 7 abbassa | animazione del falò, di profilo |

Totale: circa 100 frame, tutti di profilo.

## Come generarle in Gemini

1. **Turnaround.** Allega `art/raw/player-seed.jpg` e usa `art/prompts/player-turnaround.txt`
   (con lo stile di `_style.txt` in testa). Salva in `art/raw/player-turnaround.png`.
2. **Chiavi.** Per ogni animazione e direzione: allega il seme e la posa di quella direzione,
   usa `anim-keys.txt` sostituendo `{ACTION}`, `{DIRECTION}`, `{N}` e `{FRAMES}`.
3. **In-between.** Per ogni coppia di chiavi vicine: allega le due chiavi, usa
   `anim-inbetween.txt`.
4. **Salva** le immagini in `art/raw/` con nomi chiari, per esempio `walk-right-keys.png`,
   `walk-right-ib12.png`. Se puoi, scarica in PNG: il JPEG aggiunge rumore sui bordi.
5. **Converti** ogni immagine alla sua griglia nativa, con la palette del seme e il controllo
   dell'altezza:

```bash
python tools/pixelize.py art/raw/walk-right-keys.png --grid auto --size 64x128 \
  --palette art/palette/player.hex --expect-height 115 \
  --names 1,3,5,7 --prefix walk-right- --mirror "" --out art/sprites/player/frames
```

Se compare `warning: pose ... is N px tall, expected about 115`, Gemini ha cambiato la dimensione
dei pixel in quella generazione: rigenerala, oppure forza la scala con `--px`. Quando tutti gli
8 frame ci sono, monta la striscia per il motore:

```bash
python tools/pixelize.py art/raw/walk-right-all.png --grid auto --size 64x128 \
  --palette art/palette/player.hex --names 1,2,3,4,5,6,7,8 --prefix walk-right- \
  --mirror "" --strip art/sprites/player/walk-right.png --out art/sprites/player/frames
```

Genera sempre partendo dal seme e dalle chiavi approvate, mai dall'ultimo output: così il
personaggio non cambia faccia. I frame che tremano si ritoccano a mano in un editor pixel
(Aseprite o LibreSprite).

## Lezioni dalla camminata a destra

- Gemini disegna al massimo 4 personaggi per immagine alla dimensione dei pixel del seme. Le
  animazioni da 8 frame si fanno in due immagini da 4.
- Allegando un'immagine, Gemini tende a ricopiarla. Allegare il seme frontale ha prodotto frame
  girati verso la camera; chiedere "le braccia opposte" ha restituito copie identiche.
- Di profilo le due metà del passo differiscono quasi solo per le braccia. La seconda metà si
  compone con `tools/armswap.py`: frame 5 = busto del 4 + gambe dell'1, frame 8 = busto dell'1 +
  gambe del 4, frame 6 e 7 = frame 2 e 3 (il braccio passa verticale in entrambe le metà).
- Le immagini di riferimento devono restare alla scala originale: un riferimento ingrandito fa
  disegnare a Gemini un personaggio più grande.

## Camminata frontale

- Frame 1-4 da Gemini (un solo prompt lungo con prompt negativo, seme allegato alla scala
  originale, chat nuova). Il frame 2 scende di 7 px: è lo squash, la testa resta della stessa
  misura.
- Frame 5-8 con `tools/legmirror.py`: specchia solo pantaloni e scarpe sotto la maglia, attorno
  al centro della vita. Busto, mani e taglierino restano dove sono.

## Tempi della camminata

Calcolati da `tools/walktiming.py` sui frame disegnati; risultato in
`art/sprites/player/animations.json`.

- **Passo:** 520 ms (circa 115 passi al minuto, camminata stanca); ciclo completo 1040 ms.
- **Durata dei frame:** contatto 152 ms, giù 151, passaggio 130, su 87, poi di nuovo per
  l'altra gamba. Il frame "giù" resta a lungo: il peso cade sulla gamba.
- **Root motion:** mentre ogni frame è visibile il personaggio avanza di 12, 8, 8, 4 px
  (= di quanto arretra il piede a terra nel disegno), quindi il piede non scivola sul pavimento.
  Falcata 32 px per passo; velocità media 0,8 unità/s (circa 0,95 m/s).
- **Fronte e spalle** usano gli stessi tempi del profilo, così l'andatura è identica in ogni
  direzione.
- **Godot:** `speed_fps` 10 e `frame_duration` per frame (1,52 · 1,51 · 1,30 · 0,87).
- Anteprime: `art/preview-walk-{right,front,back}.gif` sul posto, e
  `art/preview-walk-right-floor.gif` che attraversa un pavimento per controllare che il piede
  non scivoli.

## Camminata di spalle, versione 2

La prima versione tremava: Gemini alzava un piede diverso a ogni frame e il taglierino cambiava
angolo. Il prompt della v2 chiede un solo passo della stessa gamba (l'altra resta piantata) e le
braccia identiche in tutti i frame; i frame 5-8 vengono da `tools/legmirror.py`.

## Ordine dei frame (correzione)

Ogni passo deve andare: contatto (piede davanti che tocca), giù (peso sulla gamba), sollevamento
del piede dietro, passaggio, poi contatto dell'altro piede.

- **Spalle:** Gemini aveva messo i frame come sollevamento, giù, passaggio, contatto. Riordinati
  in contatto sinistro, giù, sollevamento destro, passaggio destro, contatto destro, giù,
  sollevamento sinistro, passaggio sinistro.
- **Fronte:** il frame 4 di Gemini era già il contatto dell'altro piede, quindi con lo specchio
  c'erano due contatti di fila. Ora il ciclo è di 6 frame (3 per passo): contatto, sollevamento,
  passaggio. Stessa durata del passo (520 ms: 160, 190, 170 ms) e stessa velocità.

## Idle

- 4 frame da Gemini per direzione (espira, inspira, respiro pieno, ciondolo della testa),
  allineati sui piedi (`pixelize.py --align feet`).
- `tools/idlebuild.py` blocca le gambe: sotto l'orlo della maglia ogni frame prende le gambe del
  frame 1, mani e taglierino restano quelli del frame. Così i piedi non scivolano.
- Ciclo 1, 2, 3, 2, 1, 4 con durate 400, 300, 500, 300, 350, 550 ms: un respiro lento di 2,4 s,
  il respiro pieno trattenuto e la testa che ciondola tenuta più a lungo. Sinistra = specchio
  della destra.

## Corsa

- Profilo: scelta la prima delle due versioni di Gemini (nella seconda due pose si toccavano e
  non si separavano). Nel frame 4 il taglierino era sparito: ridisegnato a mano nel pugno. Frame
  5-8 con `armswap.compose`: 5 = busto del 4 + gambe dell'1, 6 = frame 2, 7 = busto dell'1 +
  gambe del 3, 8 = busto dell'1 + gambe del 4.
- Spalle: Gemini aveva messo il taglierino a sinistra. Immagine specchiata prima della
  conversione (e ordine dei frame invertito di conseguenza).
- Fronte e spalle: frame 5-8 con `tools/legmirror.py`; un ritocco a mano sul frame 7 frontale.
- Canvas 96×128 (la corsa è più larga), linea del terreno comune (`pixelize.py --baseline
  common`) così il frame di volo resta sollevato.
- Tempi (`tools/runtiming.py`): passo 330 ms (circa 180 passi al minuto, corsa sfinita), frame
  80, 90, 80, 80 ms; avanzamento 10, 12, 10, 8 px per frame; circa 1,6 unità/s (1,85 m/s).

## Corsa, versione 2

Correzioni dopo la prima prova (andava a scatti, durava poco, le braccia non si alternavano):

- **Tempi:** passo 420 ms invece di 330 (circa 143 passi al minuto), frame 110, 120, 100, 90 ms;
  ciclo 0,84 s. Velocità circa 1,24 unità/s.
- **Scatto in basso:** nel frame "giù" Gemini abbassava il corpo di 10-11 px. Le cosce del
  frame vengono allungate ripetendo una riga dei pantaloni, così l'abbassamento è di 4 px.
- **Braccia:** fronte e spalle ora alternano le braccia nel secondo passo (frame 5 = busto del 3
  sulle gambe specchiate dell'1, frame 7 = busto dell'1 sulle gambe specchiate del 3).
- Tutto in `tools/runbuild.py`, che parte dai 4 frame puliti in `frames/src/`.
- **Spalle, braccia:** Gemini teneva il braccio sinistro sempre piegato. `tools/backarms.py`
  (chiamato da `runbuild.py`) nei frame pari specchia le braccia attorno al centro della testa:
  il sinistro si distende e il destro si piega; il taglierino resta nascosto davanti al corpo in
  quei frame, ricostruisce il bordo della maglia che il braccio copriva e toglie i resti di contorno.

## Corsa di profilo, versione 3 (16 frame)

- Base: foglio A di Gemini (contatto, giù, passaggio, volo della gamba vicina).
- Taglierino sempre nella mano destra (quella vicina, di profilo verso destra): nel frame di volo
  Gemini l'aveva tolto, ridisegnato nel pugno. Mano sinistra sempre vuota.
- Frame 5-8: stesse sagome delle gambe, braccia della fase opposta.
- Intermedi: tra due frame chiave, busto del primo (allineato in vita) sulle gambe del secondo;
  le braccia seguono le gambe con mezzo frame di ritardo. Frame quasi identici eliminati.
- 16 frame per ciclo da 52 ms (ciclo 0,84 s), avanzamento costante 5 px per frame.
- Tutto in `tools/runside.py`.
- Correzione scatti: negli intermedi la testa ora sta a metà altezza tra i due frame vicini (prima
  l'allineamento in vita la faceva saltare fino a 19 px); i piedi restano dove li ha il frame
  successivo. Altezza della testa nel ciclo: 12, 16, 19, 16, 12, 10, 9, 10 (due volte). Tenuti
  tutti i 16 frame, senza eliminare doppioni, per un loop regolare.

## Corsa di fronte e di spalle, versione 3 (16 frame)

`tools/runfb.py`, stesso metodo del profilo:
- taglierino sempre nella mano destra (a sinistra nell'immagine di fronte, a destra di spalle),
  mano sinistra vuota; di spalle ridisegnato dove Gemini l'aveva perso;
- braccia sempre in opposizione alle gambe: chiave 1 taglierino indietro, 2 passaggio, 3-4
  taglierino avanti; nel secondo passo (gambe specchiate) 5 avanti, 6 passaggio, 7-8 indietro;
- di spalle il braccio sinistro di Gemini era sempre piegato: nella chiave 3 le braccia vengono
  scambiate specchiando quello che sta ai lati del busto (la schiena resta com'è, le macchie non
  si invertono), dopo aver tolto il taglierino dal braccio lungo;
- un intermedio dopo ogni chiave, testa a metà altezza, mano e taglierino incollati interi.
- Gambe più veloci delle braccia (segnalato): negli intermedi le gambe cambiavano un frame prima
  delle braccia. Ora l'intermedio prende le braccia del frame successivo e le gambe del
  precedente: le braccia guidano, le gambe seguono. Il busto resta entro 3 px dalla vita delle
  gambe, così la giunzione non si apre.
- Spalle, ordine delle gambe: nei 4 frame di Gemini il piede che scalcia all'indietro cambiava a
  ogni frame (sinistro, destro, sinistro). Ora i frame sono raggruppati per gamba: passo A =
  chiave 1 (destro avanti), chiave 2 (sinistro scalcia), chiave 4 (volo, sinistro ancora su);
  passo B = le stesse con le gambe specchiate. Ciclo di 12 frame da 70 ms (0,84 s).

## Animazioni verso sinistra

Rivolto a sinistra, la mano vicina è la sinistra e resta vuota; il taglierino (mano destra) è
nascosto dal corpo. Le strisce `*-left.png` di camminata, corsa e idle sono quelle verso destra
specchiate e senza taglierino (`tools/unarm.py`; per la corsa direttamente dalla ricetta con
`remove_prop`). Il taglierino viene riconosciuto come i pezzi rossi piccoli vicino alla mano o
sotto l'orlo della maglia, più la lama chiara sottile e il suo contorno; dove il manico tocca la
maglia (corsa, frame 8 e 9) un riquadro indicato a mano.

## Pulizia finale

`tools/spriteclean.py` passa su tutte le strisce, i frame e le anteprime: toglie i puntini staccati,
chiude buchi e fessure di 1-2 px e le aperture in vita tra maglia e pantaloni, toglie le punte
scure che sporgono dal contorno e mette il contorno scuro su ogni bordo (i bordi tagliati da
montaggi e rimozione del taglierino restavano senza). `animkit build` e `unarm.py` lo applicano
da soli. In `unarm.py` i pezzi rossi dentro la sagoma del busto sono sempre maglia (prima un
pezzo di maglia tagliato dal braccio veniva scambiato per il manico).

## Sinistra, versione 2 (senza riconoscimento automatico)

Il riconoscimento automatico del taglierino lasciava sagome e toglieva pezzi di maglia. Ora:
- corsa verso sinistra = ricetta `art/anims/run_left.json`: stessi frame di Gemini della corsa a
  destra, taglierino tolto dai 3 frame sorgente con capsule messe a mano, nessun taglierino
  ridisegnato, tutto specchiato; i 16 frame escono già puliti;
- camminata e idle verso sinistra = `tools/unarm.py` con le capsule per frame in
  `art/anims/propmasks.json`;
- dentro la capsula si toglie il rosso scuro, il nero-marrone del corpo del taglierino e la lama
  chiara (non la mano); quello che copriva viene ricostruito dalla stoffa vicina, mai dalla pelle;
  sotto la mano si richiude il pugno con il contorno.
- `spriteclean.py` chiude anche fessure orizzontali di 1 px e piccole tacche.

## Corsa, versione 3 (niente scatti, fondo schiena intero)

- Le corse a 16 frame andavano a scatti: gli intermedi cambiavano solo le braccia, le gambe
  restavano ferme 2 frame e poi saltavano. Ora ogni frame è una posa chiave:
  laterale e frontale 8 frame × 105 ms, di spalle 6 frame × 140 ms
  (`"inbetweens": "none"`, `root_motion_px` 10).
- Frame bassi (down): op `soften_dip` con `ref: s1` ripete una riga delle gambe così la testa
  scende al massimo 4 px. Laterale: riga 5 px sotto la vita; frontale e di spalle:
  `"row_offset": 22` (sotto le mani, si allungano gli stinchi e non le cosce).
- Fondo schiena mancante: i tagli di pulizia in `runside.tween` (inviluppo, residui scuri,
  zona dietro i fianchi) mangiavano il sedere. Con `"cut_below_waist": 10` la cucitura sta
  sotto i fianchi, quei tagli sono saltati e `fill_back_dents` riempie le tacche del dorso.
- Di spalle ci sono solo 4 pose Gemini: resta più grezza; per migliorarla servono più pose.
- Frame 8 della corsa laterale: la coscia davanti era tagliata al ginocchio, perché tra vita e
  cucitura le gambe venivano dal frame del busto. Ora `runside.tween` aggiunge in quella fascia
  i pantaloni del frame delle gambe, solo sul lato davanti (dietro c'è ancora il manico).
- Capsule `"erase"` in `propmask`: svuotano la zona alla fine, dopo il riempimento dalla stoffa
  (che a volte ricostruiva il manico come blocco scuro). Usata in `run_left` sorgente 1, dietro
  il fianco.

## Risveglio (wake_right), una sola volta, nessun loop

- Fogli Gemini `art/raw/wake-right-A/B/C.jpg` (3 + 3 + 4 pose). Il foglio C aveva una linea di
  terra: tolta in `wake-right-C-noline.png`. Il foglio A è disegnato con pixel più grossi
  (89 px invece di 115): importato con `--grid 5`, gli altri con `--grid auto`.
- Ricetta `art/anims/wake_right.json`, canvas 192×128. Op nuove in `animkit`:
  `shift` (dx, dy) per tenere ferme le punte dei piedi da un frame all'altro (frame 1-8);
  `remove_badge` per il cartellino bianco sul petto (vietato di lato).
  La posa finale è centrata come l'idle, così si passa all'idle senza scatti.
- Tempi frame per frame con `durations_ms` (caduta veloce, 1 s a terra, rialzata lenta):
  90, 80, 140, 1000, 260, 350, 300, 220, 260, 400.
- Intermedi (15 frame in tutto): op `rotate` di `animkit` (angolo in gradi in senso orario,
  perno, riquadro facoltativo). Ruota a 4× con nearest e torna giù a maggioranza: pixel sulla
  griglia, palette intatta. t12 ruota k1 sul piede dietro; t23 ruota k2 verso terra; t45 ruota
  solo busto e testa di k5 sull'anca, con le mani ferme a terra; t67 e t89 ruotano la parte sopra
  l'anca di k7 e k9 in avanti. Tempi: 70, 60, 60, 60, 140, 900, 180, 200, 300, 160, 240, 200,
  160, 220, 400 ms.
- Correzione intermedi: un riquadro dritto tagliava anca e braccio (gradino sulla coscia in t45,
  braccio col taglierino spezzato in t67). Ora `rotate` ha `keep_legs`: in quel riquadro restano
  fermi solo pantaloni, scarpe e contorno; tutto il resto (busto, anca, braccio intero con mano e
  taglierino) ruota insieme, e i buchi lasciati sulla gamba si richiudono dalla stoffa vicina.

## Collega in Pausa Perpetua (primo nemico), vista laterale destra

- Fogli Gemini da 2 pose (con la sedia il nemico è largo ~125 px: in un 16:9 ne entrano 2).
- Gemini cambia scala tra un foglio e l'altro: seduto disegnato alto come in piedi, attacco
  più piccolo del 20%. Si misura (larghezza della testa, altezza da seduto) e si importa quel
  foglio con `--grid` diverso: seduto 7.16 (e 6.3 per il mezzo in piedi), attacco 4.6, schianto
  4.9; camminata, colpito e morte con `--grid auto`.
- Lo schianto aveva una riga bianca sul bordo destro: tolta in `collega-anim-7b-slam-clean.png`.
- Ricette `art/anims/collega_*.json` (nuova chiave `anim_json`: le animazioni del nemico vanno in
  `art/sprites/collega/animations.json`; `max_colors` 66 per palette 64 + contorno).
  Posizione dei frame: busto fermo per camminata e colpito, punta del piede ferma per dorme /
  si alza / morte, tallone dietro per l'attacco.
- Tempi: dorme 1100/1300; si alza 250/380/320/380; cammina 8 × 150; attacco carica 320, sedia
  alzata 800 (telegrafo), schianto 110, a terra 1500 (finestra per colpirlo); colpito 130/260;
  morte 320/2200.
- Vista sinistra: fogli `art/raw/collega-left-*` (anche PNG più grandi: `--grid auto` li
  riporta alla stessa scala; misura con la larghezza della testa, ~25 px). Riscalati: si alza
  parte 1 (`--grid 7.5`) e camminata 3 (`--grid 6.37`). Il secondo frame del colpito è uscito
  di fronte: sostituito con la posa in piedi di "si alza". Ricette scritte da
  `tools/collega_recipes.py left` (punta del piede = pixel più a sinistra quando guarda a
  sinistra). Il quarto foglio della camminata (più dritto e più scuro) è sostituito dal quinto.
- Intermedi automatici (`"auto_tweens": true`, `"tween_ms"`): tra due pose in cui la testa salta
  più di 8 px o il busto gira più di 8°, `animkit` aggiunge un frame: parte dalla posa con l'anca
  più alta, gira tutto quello che sta sopra la linea dell'anca a metà strada (max 12°) e lo
  abbassa a metà (max 6 px). Le gambe sotto l'anca non si muovono; i pezzetti staccati
  (< 40 px) si buttano. Collega: si alza 4→7 frame, attacco 4→7, colpito e morte 2→3.
  Riconoscere le gambe dal colore spezzava sedia e ombre: per gli intermedi si taglia
  all'altezza dell'anca.
- Collega, correzioni: si alza più veloce (150/200/170/240 ms + intermedi da 60, circa 0,9 s).
  Attacco verso destra: l'ultima posa di Gemini aveva la sedia dietro di lui; ora dopo lo
  schianto resta sulla stessa posa (600 ms) e poi si raddrizza un poco (op `bend`, 900 ms).
  L'attacco verso destra è spostato a sinistra nel canvas (`cx` 104) perché lo schianto in
  avanti non esca dal bordo.
- Stessa tempistica in tutte le viste: `tools/animtiming.py` controlla che ogni vista di
  un'animazione abbia lo stesso ciclo. Collega attacco sinistra allineato alla destra (impatto a
  1240 ms, ripresa da 1840 ms, 2740 ms in tutto). Nel prototipo camminata e corsa usano i tempi
  di `animations.json`; la corsa è accelerata con un solo fattore (640 ms a ciclo in ogni vista).

## Stessa scala in tutte le animazioni (misura sulla testa)

- L'altezza non serve per confrontare la scala: da seduto Gemini allunga il busto, piegato o
  curvo l'altezza cambia. Si misura la testa (`tools/headsize.py`: larghezza e altezza della
  macchia in cima allo sprite, colori dei vestiti esclusi). Collega: testa ~30 px in tutte le
  pose; reimportati con la `--grid` che la porta a 30: seduto e si alza destra (auto), seduto
  sinistra 5.8, si alza sinistra 6.5 / 5.85, schianto e ripresa sinistra 5.26, colpito 2 e
  morte 2 destra 5.16.
- Protagonista: testa 39-41 px in idle, camminata, corsa e risveglio (stessa scala). Il
  risveglio ora finisce sul primo frame dell'idle, così il passaggio all'idle è identico.
- Gli intermedi automatici prendono il tempo dal frame chiave prima di loro: la durata totale è
  la somma dei frame chiave, uguale in ogni vista.
- Collega di fronte: Gemini ha messo la sedia a destra nell'immagine (mano sinistra) in tutti i
  fogli da camminata in poi: specchiati (`collega-front-*-m.png`, bordi chiari ripuliti). Uno
  specchio inverte l'ordine delle pose del foglio: "-m-b" è la prima posa. Testa ~30 px senza
  ritocchi. Ricette con `tools/collega_recipes.py front` (frame messi per busto; dopo lo schianto
  la stessa posa tenuta e raddrizzata, come a destra). Il quinto foglio della camminata è di
  scorta. `rotate` ora richiude la fessura che la rotazione apre sulla linea del taglio.
- Fronte, revisione: i fogli di camminata, attacco, colpito e morte che Gemini ha fatto sono di
  tre quarti (cammina di lato), non di fronte: non vanno, si rifanno con il prompt rinforzato
  ("chest and face point at the viewer ... comes straight DOWN the screen"). Si alza di fronte:
  ora i frame sono messi sul centro dei piedi (la sedia non scivola) e senza intermedi
  automatici (la rotazione sull'anca di fronte inclina il corpo di lato).
- Seme frontale: `art/raw/collega-front-seed.jpg` (versione A del prompt, specchiato per la mano della sedia; testa 33 px, alto 121). Riferimento per tutti i fogli di fronte.
- Fronte, camminata: 7 pose Gemini (fogli walk2-1/2 per il passo della gamba a destra nell'immagine, walk-L1 e walk-R1 per le gambe sollevate); niente gambe specchiate (tools/frontlegs.py resta come bozza, rompe le gambe). 175/170 ms, 1200 ms come le altre viste.
- Fronte, camminata completa: 8 pose (R contatto, R giù, L su, L in alto, L contatto, L giù, R su, R in alto), 150 ms, testa centrata. L3 = atterraggio della gamba a sinistra nell'immagine.
- Fronte, camminata: tolto fw-s2-a (piede a sinistra nell'immagine avanti subito dopo il contatto del destro). 7 pose, contatto destro tenuto 200 ms.
- Fronte, camminata: tutte e 8 le pose dallo stesso gruppo di fogli del seme frontale (R3 = contatto e discesa della gamba a destra nell'immagine, da walk-L3-alt).

## Flusso ottimizzato (dopo la camminata frontale del Collega)

- `tools/animprompt.py <char> walk <view>`: prompt con ogni arto per lato dell'immagine, quanto si
  muove in pixel e rispetto a cosa; riferimento della vista giusta da `art/chars/<char>.json`.
- `tools/sheetcheck.py <char> <view> frames...`: scala (testa), mano del prop, doppioni, fase di
  ogni frame dai piedi, ordine del ciclo e pose mancanti. Ha trovato fw-R3-b (era la discesa della
  gamba sinistra, come L3-b): tolto, contatto destro tenuto 300 ms.
- Regole: riferimento già nella vista giusta; un foglio = mezzo passo di una gamba; si rigenera
  solo ciò che manca.
- Collega di spalle, camminata (test del nuovo flusso): dei 4 fogli, 1 e 3 erano di tre quarti e
  2 aveva la mano del caffè vuota; il foglio da 8 pose (g4) era coerente. Disegnato più piccolo:
  `--grid 2.7` per portare la testa a 29 px come il riferimento. Tolto il doppione r2-b: 7 pose,
  1200 ms, testa centrata. Limite di sheetcheck: di spalle il piede sollevato mostra la suola
  sopra l'altro piede e non viene letto come sollevato (fasi da controllare a occhio).
- Fronte, attacco rifatto: carica, sedia alzata, sedia che scende di lato (60 ms), sedia spinta verso la camera (impatto a 1120 ms), ripresa = posa della carica. Fogli importati a --grid 5.4 / 5.7 (testa 32-34 px). sheetcheck sbaglia la testa quando il braccio alzato la tocca: guardare il frame.
- Fronte, attacco: aggiunte le pose lift (sedia dritta sopra la testa) e rest (accovacciato con la sedia dritta accanto, ripresa). Intermedi automatici anche di fronte/spalle con `tween_turn: 0`: solo salita/discesa del corpo (max 10 px), niente rotazione laterale. Non creano movimento del braccio: per quello servono pose Gemini.
- Tempi approvati Collega: si alza 940 ms (era sceso a 760 quando gli intermedi hanno iniziato a prendere tempo dai frame chiave: ripristinato in tutte le viste), cammina 1200, attacco 2620 (impatto 1120), colpito 390, morte 2520, dorme 2400.
- Collega di spalle, tutte le animazioni. Scala misurata sulla LARGHEZZA DELLE SPALLE (cardigan,
  64 px come il riferimento): di spalle la testa misurata non è affidabile (capelli grigi). Fogli
  reimportati a --grid nativo*larghezza/64 (4.4-5.7); camminata 3.04 (era più grande). Carica
  specchiata (Gemini aveva invertito le mani). Attacco: carica, sedia alzata, discesa, spinta in
  avanti (impatto 1120 ms), schianto tenuto come ripresa. Frame messi sul centro dei piedi.
- Tentativo di intermedi automatici "prop" (sedia spostata e ruotata a metà strada tra due pose):
  scartato, il riconoscimento dei pixel chiari prende anche la testa calva e spezza la sedia.
  Per gli archi del braccio servono pose Gemini intermedie (prompt 8c e 9b in
  collega-back-anims.txt).
- Spalle, attacco a 9 pose Gemini: carica, solleva 1/2 e 2/2 (8c), alzata, discesa di lato, spinta (impatto 1120), sedia giù (9b), schianto, riposo accanto alla sedia dritta (da 1720). Fogli doppi ignorati; 8b già usato. Niente intermedi automatici.
- CORREZIONE: la scala misurata sulle spalle era sbagliata (il braccio alzato le allarga) e
  ingrandiva i fogli. Misurata sulla testa (larghezza 8-16 px sotto la cima, 28-30 px) i fogli
  di spalle sono già giusti a `--grid auto`: tutti reimportati così (solo la camminata resta a
  3.04). Attacco di spalle: piedi fermi entro 2 px, testa costante.

## Armi

Il taglierino è l'arma iniziale. `art/weapons.json`: classi (corta, lunga, pesante) con moveset
e tempi propri; ogni classe si anima una volta con la sua arma di riferimento, le altre armi
della stessa classe riusano le animazioni: corpo senza arma ("-bare") + sprite dell'arma sul
punto della mano di ogni frame (`art/anims/weapon_anchors.json`, `tools/weaponrig.py`).
- Protagonista senza arma (`art/sprites/player/bare/`): viste laterali fatte (specchio delle
  sinistre). Fronte, spalle e risveglio: la rimozione automatica toglie anche la maglia (stesso
  rosso del taglierino), quindi si rigenerano i fogli sorgente senza taglierino con Gemini
  (`art/raw/bare/<foglio>`) e si ricostruiscono con le stesse ricette.
- Fogli Gemini del protagonista senza taglierino ricevuti (`art/raw/bare/`, importati in
  `frames/src/bare/`, scala uguale agli originali: testa 33-36 px). Da ricostruire fronte/spalle.
  Prompt attacchi, colpito e morte SENZA arma: `art/prompts/player-combat-bare-right.txt`.

- Combattimento protagonista (destra): fotogrammi allineati sul torso (media x della maglia rossa
  a x=100), non sul piede dietro: col piede il corpo tremava di 10-15 px tra pose e tra attacchi
  concatenati. Solo l'heavy avanza (affondo +10 px). Anteprima combo = atk1 off1 atk2 off2 heavy;
  colpito e morte hanno anteprime a parte.
- Pugno col braccio DIETRO (vista laterale): Gemini lo disegna sempre col braccio vicino, anche
  con prompt near/far. Soluzione: `tools/fararm.py` prende il braccio del pugno da un frame
  "braccio vicino", lo scurisce e lo incolla DIETRO il busto della posa di guardia (atk1-b-b):
  spalla nascosta, braccio vicino in guardia. Stesso corpo in tutti i frame = niente vibrazione.
- Uniformità: tutti i fogli importati alla stessa scala della testa (riga testa 39-40 px come
  idle-right; atk a --grid 6.10, heavy/hit/death a 5.24). Ogni mossa della combo parte e finisce
  sulla stessa guardia; niente tween automatici sulle mosse della combo (aggiungevano tremolio);
  niente pose quasi uguali in fila (due frame di allungo leggermente diversi = vibrazione).
- Braccio dietro, soluzione buona: il montaggio di fararm.py come GUIDA DI POSA (unico allegato)
  + prompt "ridisegna pulito, il braccio che colpisce è il lontano, busto girato un po' verso chi
  guarda". Gemini rispetta la guida: off-cross e off-hook ok (grid auto 5.28, testa 39).
  Allineamento sul busto: solo le righe della pancia (la manica del pugno spostava la media).
- Combo: ogni mossa FINISCE sulla guardia comune ma NON ci comincia (la mossa prima finisce già
  lì): una guardia in testa ripeteva il frame precedente, fermo, poi scatto. atk2 parte dalla
  guardia a pugni alti (off-cross-a).
- Recupero: il pugno col braccio dietro torna indietro con la SUA posa di carica (off-cross-a /
  off-hook-a), non con la guardia del braccio davanti. atk2 parte dalla carica del braccio
  davanti (atk1-a-a).
- Armi: taglierino disegnato a parte da Gemini (8 rotazioni laterali + 6 viste fronte/retro),
  scalato a ~22 px, in art/weapons/taglierino/<dir>.png. tools/holdweapon.py lo mette nel pugno
  destro (manico al centro del pugno, dita ridisegnate sopra) dai punti in
  art/anims/weapon_anchors.json [x, y, dir]. Con l'arma attacca solo la mano armata
  (atk1, atk2, heavy); off1/off2 solo a mani nude.
- Impugnatura: presa a martello. La lama esce dal lato del pollice a 45-90 gradi dall'avambraccio
  (mai lungo l'avambraccio: il manico finirebbe dentro il braccio), il fondo del manico esce dal
  lato del mignolo. Il pugno (fine del braccio nella direzione dell'avambraccio) e l'avambraccio
  dietro il pugno si ridisegnano SOPRA il taglierino, col loro contorno: il manico passa dentro
  la mano. Ancore: [x, y, direzione lama, direzione avambraccio].
- Vista sinistra degli attacchi: la destra specchiata (tools/mirroranims.py: strip, voce in
  animations.json, ancore dell'arma specchiate), poi tools/holdweapon.py rimette l'arma.
- Vista sinistra: DECISO di tenerla specchiata con l'arma nella mano che colpisce (braccio
  vicino), anche se anatomicamente è la sinistra. L'opzione "far" di holdweapon resta per casi
  futuri. Heavy destra:
  arma nel braccio vicino anche nel primo frame (braccio teso avanti), non in quello alzato.
- Combattimento FRONTE (senza arma): 5 fogli Gemini (atk1, off, heavy, hit, death), griglie
  diverse per foglio (atk1 5.76, off 4.97, heavy 4.83, hit 5.1, death 4.35) per avere la stessa
  scala; atk1 specchiato (Gemini aveva colpito col braccio a destra dell'immagine); scritte del
  foglio della morte tagliate. Frame sui piedi (x=96). atk2 senza foglio: riusa le pose di atk1.
- Fronte: tutti i colpi della combo vanno dallo STESSO lato dell'immagine (sinistra, lato del
  braccio destro): anche il foglio off è specchiato. Anteprime colpito e morte separate.
- Combattimento RETRO (senza arma): 6 fogli; off con carica e gancio sul braccio sinistro
  dell'immagine -> quei frame specchiati (tutti i colpi col braccio a destra). Scala: auto, tranne
  hit (5.6). Tolto il pugno laterale (atk2-0): atk2 usa il pugno in avanti di atk1. Morte senza tween automatici (facevano salire e scendere la posa in ginocchio).
- Taglierino in tutte le viste: attacchi (atk1, atk2, heavy) fronte/retro e colpito/morte in
  tutte e 4 le viste (art/sprites/player/armed/taglierino/). Mano: destra = braccio vicino
  (destra), braccio a sinistra dell'immagine (fronte), a destra dell'immagine (retro). Mani
  nascoste dal corpo o personaggio a terra: ancora null (niente arma). Lama verso chi guarda
  ("toward"/"away") sparisce dietro il pugno: meglio una diagonale (dl/dr).
- Collega: attacco da dietro (6 pose) e da sinistra (carica e alzata) erano più piccoli del
  resto (larghezza giacca / testa): ingranditi 1,10-1,15 sui sorgenti (originali in
  frames/src/orig-small/). Controllare SEMPRE la scala di ogni posa contro la camminata.
- Prototipo: texture del Collega precaricate (caricate al primo uso il frame restava vuoto =
  Collega invisibile). Il movimento interrompe l'attacco. Capriola: Spazio/K, 560 ms, 2,1 unità,
  invulnerabile 60-400 ms; per ora usa la corsa schiacciata, prompt in player-roll-bare.txt.
- Attacco in movimento: mentre colpisce si muove (1,1 u/s in ogni direzione, l'animazione
  del colpo resta), passo in avanti di ~0,23 unità nei primi 260 ms di ogni colpo; ogni colpo
  della combo si gira verso la direzione premuta.
- Colpo sul nemico: hit-stop 60 ms, vibrazione laterale 0,18 s, lampo rosso; ogni colpo lo fa
  barcollare (anche a metà attacco) e lo stordisce 0,75 s, poi 0,5 s senza attaccare.
- Capriola: 3 fogli (destra, fronte, retro), sinistra specchiata. Gemini li ha disegnati più
  piccoli: importati a --grid 4.56 / 5.17 / 4.34 per avere la testa come l'idle. 100/130/130/200
  ms = 560 ms; frame centrati sul corpo (lo spostamento lo fa il gioco).
- Nemici nel prototipo: la vista si calcola ogni frame dalla direzione in cui guardano NEL MONDO
  (col.fd) e dall'angolo della camera, anche da addormentati, storditi o morti; cambiando vista
  l'animazione mantiene il punto in cui era (tempo trascorso), la morte resta sull'ultima posa.
- Fogli guida (Gemini free 1K, celle a 3x): funzionano SOLO se ogni cella vuota ha due pose vere
  accanto (le copia in scala). Con 14 celle vuote su 16 Gemini ha rimpicciolito una fila intera
  (testa 33 invece di 39) e inventato pose: inutilizzabile. Gli intermedi vanno chiesti con la
  distanza dei piedi in pixel per cella (media dei vicini) e braccia "come i vicini".
- Camminata standard = 12 frame, 6 per gamba (riferimento art/reference/walk-cycle-12-saint11.gif):
  contatto, giù, giù+ (il più basso, braccia più larghe), preparazione al passaggio (testa in
  ritardo di un frame), passaggio, su (il più alto). Braccia sempre opposte alle gambe; la gamba a
  terra va sempre indietro. Le vecchie camminate a 8 = frame 1, 4, 5, 6 di ogni gamba
  (contatto, preparazione, passaggio, su): mancano giù e giù+.
- ERRORE nelle vecchie camminate laterali a 8: i frame di passaggio (K1, K2) erano IDENTICI nei
  due passi (K5, K6), quindi in un passo la gamba cambiava identità dal contatto al passaggio.
  Nel foglio a 12 il secondo passo usa solo contatto e su veri; passaggi e giù li ridisegna Gemini
  con le gambe scambiate (gamba A / gamba B definite nel prompt).
- Camminata laterale a 12 (6 per gamba) RIUSCITA: foglio guida con SOLO il frame di contatto +
  linee tratteggiate testa/piedi in ogni fila + lo schema di riferimento come secondo allegato.
  Scala costante (testa 37-39). Frame allineati sul busto, larghi 80. Taglierino: mano seguita
  frame per frame (la mano più vicina alla posizione precedente), indietro nel passo A, avanti nel B.
- Camminata a 12 riordinata con la gamba in secondo piano (pantaloni scuri-violacei, classe
  colore b-r<7 lisciata): Gemini aveva fatto 10 frame su 12 col passo della stessa gamba. Ordine
  Williams: passo A = 1 contatto, 2 giù, 3 giù+, 4 preparazione, 5 passaggio, 11 su; passo B =
  12 contatto + gli stessi 2-5 e 11 con i colori delle gambe SCAMBIATI (chi è in secondo piano).
  Le braccia nel passo B restano quelle del passo A (da rifare con le pose chiave).
