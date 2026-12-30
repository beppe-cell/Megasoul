# Ultima Zona

Battle royale in prima persona per browser, telefono e computer. Sedici in campo, si gioca da soli, vince l'ultimo rimasto. La morte è definitiva: da lì in poi si guarda.

Si gioca qui: https://beppe-cell.github.io/Megasoul/

## Come funziona

- Lancio dall'aereo, caduta libera, paracadute, bottino, zona che si stringe in sei fasi. Una partita dura circa cinque minuti.
- Dodici armi, quattro rarità, tre piastre di corazza. Fucili: Falco 27, Vipera 3 (raffica da tre), Airone 7 (semiautomatico con ottica), Lince 50 (precisione). Mitra e mitragliatrice: Nibbio 9, Gufo 9 (silenziato), Orso 60. Da vicino: Toro 12, Cinghiale 2 (doppietta). Pistole: Vespa 45, Ariete 44 (revolver). Riccio 40 lancia granate.
- Comandi a tocco nello stile degli sparatutto per telefono: due tasti di fuoco, corsa con la levetta al bordo del cerchio, mira e fuoco insieme, sparo automatico e giroscopio a scelta, tasti spostabili e ingrandibili.
- Mira: alzandola la visuale si stringe, e tenendola ancora un po'; la sensibilità scende insieme all'ingrandimento, uguale per ogni arma. Al tocco un aiuto rallenta il dito sul nemico e lo accompagna quando si sposta.
- Davanti a una finestra il tasto Salto si accende: si scavalca il davanzale, da dentro a fuori e viceversa, anche dai piani alti.
- Tasto riparo, che compare solo quando ce n'è uno a un passo: vicino a uno spigolo, uno stipite, un muretto o una cassa ci si mette a ridosso; mirando o sparando ci si sporge di lato o ci si alza sopra, poi si torna nascosti. Vale per ogni angolo della mappa, senza punti prestabiliti.
- Negozio: personaggi interi, divise, copricapi, maschere, oggetti da schiena, vernici per ogni arma, ciondoli e paracadute, provati dal vero prima dell'acquisto. Si paga con le monete guadagnate giocando; cambia solo l'aspetto, mai la forza.
- Emote: ventinove fra saluti e balli, ognuna con la sua musica e molte con un effetto. Se ne portano sei su una ruota (tasto con l'omino e la nota, accanto alla pausa, oppure `B`); mentre si balla ci si vede da fuori. Chi vince fa la prima della sua ruota.
- Isola di 420 × 420 m con borgo, porto, fabbrica, avamposto, fattoria, motel, villa e faro. Fra l'uno e l'altro le contrade: trulli, mulino a vento, cantiere con la gru, segheria, officina, masseria, serre, acquedotto, capanni dei pescatori, torre d'avvistamento, cappella, vigna e tre casematte. Si entra in tutti gli edifici.
- Due modalità: tutti contro tutti e coop, dove le persone sono una squadra sola contro squadre di bot; chi cade si può rialzare finché un compagno resta in piedi.
- Lobby: prima del via tutti vedono ritratto e nome delle persone presenti. "Gioca" cerca altri giocatori finché si è soli, "Crea stanza" è per gli amici con un codice. I bot entrano solo quando la partita parte e riempiono i posti rimasti, fino a sedici.

## Struttura

### Percorsi dei bot

I bot si muovono con [Recast Navigation](https://github.com/recastnavigation/recastnavigation), nella versione WebAssembly
[recast-navigation-js](https://github.com/isaac-mason/recast-navigation-js) (`vendor/recast.js`, `vendor/recast.wasm`).
`tools/node/navmesh.mjs` ricava le zone calpestabili dalla collisione del gioco e scrive `assets/world/strade.bin`: **va rifatto
ogni volta che cambia `world.bin`**. `js/strada.js` lo carica dopo l'avvio e cerca i percorsi. Il grafo dei nodi resta come
riserva: se il file manca o la libreria non parte, e per chi si incastra.

### Vegetazione procedurale e colori

`js/campo.js` disegna tre tipi di pianta con una chiamata ciascuno. Non esiste un elenco delle piante: ogni istanza è una casella di una griglia
fissa sul mondo e lo shader ne ricava posto, misura e colore dal numero della casella, dal tipo di suolo, dalla pendenza e dalla mappa degli
ingombri (`js/sole.js`, venti centimetri a punto), che la tiene fuori da muri, auto e oggetti. La distanza sta in `campo` dentro le qualità di
`js/main.js` e si accorcia da sola, insieme alla risoluzione, se il telefono fatica. Con la qualità Bassa il campo e la correzione del colore non ci sono.

Gli aspetti dei colori sono in `ASPETTI` di `js/colori.js`: `partita`, e `spento` verso cui si scivola fuori dalla zona, a terra o con poca vita.
Menu e negozio non vengono corretti.

### Passo dei personaggi

In `js/soldier.js`. `APPOGGI` dice, per ogni clip, in quale parte del ciclo ciascun piede è a terra: **va aggiornato se cambia
`anim.bin`**. Durante l'appoggio `aggancia` tiene la punta del piede ferma sullo stesso punto del mondo; lo scarto rispetto alla
clip si smaltisce mentre il piede è in aria. Da fermi il piede rimasto indietro fa un passetto, uno per volta. `tallone` alza il
tallone quando la gamba non arriva più al piede dietro. `BACINO` regola giro, cedimento del fianco, spostamento del peso e
rotazione contraria delle spalle per ogni andatura. Il rumore dei passi degli altri parte quando il piede tocca (`passi`).
`inerzia` limita l'accelerazione del piede in aria (`SPINTA`): partenze e inversioni non fanno più scattare il ginocchio.
Da fermi `parti` sceglie la fase del ciclo più vicina a come sono messi i piedi in quel momento.

### Terreno

Il materiale (`terrainMaterial` in `js/gfx.js`) riscrive per WebGL2 alcune tecniche di
[Terrain3D](https://github.com/TokisanGames/Terrain3D) (MIT, © Cory Petkovsek, Roope Palmroos e collaboratori), che essendo
un'estensione di Godot non può girare nel browser: fusione delle superfici per altezza, ritagli girati contro la ripetizione,
doppia scala da lontano, roccia automatica sui pendii, variazione larga del colore. `CHIAZZE` decide dove l'erba è secca o
manca, e vale anche per i ciuffi di `js/prato.js`. Altezze, luce cotta e percorsi non cambiano.

| Percorso | Contenuto |
|---|---|
| `js/game.js` | partita: danni, bottino, zona, morti, messaggi di rete |
| `js/conto.js` | account: nickname, chiavi sul telefono, sigla e controllo della firma |
| `js/ponte.js` | rete attraverso un server, cifrata da giocatore a giocatore |
| `js/bots.js` | avversari: percorsi, vista, udito, ricerca, ripari, mira con ritardo ed errore |
| `js/finestra.js` | finestre: le riconosce con i raggi e ci fa passare il corpo |
| `js/riparo.js` | ripari: trova spigoli e muretti con i raggi, muove chi ci sta a ridosso (giocatore e bot) |
| `js/world.js`, `js/gfx.js` | mappa, luce cotta, ombre, foschia, nuvole, pozzanghere, cielo, mare, piante |
| `js/visto.js` | che cosa si vede da ogni casella della mappa: ciò che i muri nascondono non si disegna |
| `js/faro.js` | la lanterna in cima al faro |
| `js/cose.js` | mobili, oggetti e auto: un gruppo per piano, preparato quando ci si avvicina |
| `js/unisci.js` | unisce i mobili di un piano in una maglia sola, in un filo a parte |
| `js/scalda.js`, `js/comparse.js` | contro i fermi in partita: prova generale di tutti gli effetti durante il caricamento, poi texture e maglie nuove una per fotogramma |
| `js/immagini.js` | filo a parte che decomprime le texture di armi, personaggi e skin |
| `js/prato.js` | erba, foglie, sassi e detriti attorno al giocatore |
| `js/campo.js` | erba lontana, ciuffi con spighe e cespi: istanze procedurali, calcolate per intero nello shader |
| `js/colori.js` | correzione del colore: tabelle 3D calcolate all'avvio, applicate nell'ultimo passo da `js/bagliore.js` |
| `js/bagliore.js` | alone delle luci forti, unione della luce volumetrica, ingrandimento nitido fino ai punti dello schermo |
| `js/sole.js` | luce volumetrica: mappa del sole su tutto il mondo e cammino nell'aria, più pulviscolo in casa e sotto gli alberi |
| `js/soldier.js`, `js/viewmodel.js` | soldato in terza persona, braccia e arma in prima persona |
| `js/pose.js` | scheletro: gambe e braccia a due ossa, gomiti comodi, ossa di aiuto, clip di movimento, ingombro del busto |
| `js/weapons.js` | tabella delle armi, rarità, bottino, fasi della zona |
| `js/physics.js`, `js/input.js` | movimento e collisioni; tastiera, mouse e opzioni dei comandi |
| `js/touch.js` | comandi a tocco, disposizione dei tasti e suo editor, giroscopio |
| `js/hud.js`, `js/main.js` | interfaccia, menu, stanze, ciclo di disegno |
| `css/menu.css`, `js/palco.js` | aspetto di menu, negozio e pannelli: il cerchio della zona su campi di colore, col personaggio che ne esce; pedana del negozio |
| `js/skin.js`, `js/negozio.js` | catalogo e montaggio di divise, vernici e accessori; monete, acquisti, schermata del negozio |
| `js/emote.js`, `js/ruota.js` | clip delle emote, oggetti di scena, effetti (cuori, lacrime, coriandoli, aura); ruota per sceglierle in partita |
| `js/musica.js` | musiche delle emote, calcolate nota per nota al momento: nessun file audio |
| `sw.js` | toglie il service worker di un gioco precedente dai telefoni che lo hanno ancora: non va cancellato |
| `js/carica.js` | file indispensabili con nuovi tentativi se la rete cade; il controllo della versione sta in `index.html` |
| `js/net.js` | messaggi fra i giocatori, veloci e sicuri; canale di prova fra schede dello stesso browser |
| `tools/blender/weapons.py`, `weapons_b.py`, `weapon_parts.py` | armi: cinque di base, sette aggiunte, pezzi e materiali comuni |
| `tools/blender` | sorgenti dei modelli, della mappa, delle prese e della luce (Python con `bpy`) |
| `tools/blender/strutture.py` | strutture delle contrade: mulino, trulli, cantiere e gru, segheria, officina, serre, cappella, torre, casematte, capanni, acquedotto |
| `tools/blender/buchi.py` | controllo: superfici viste da dietro, attraverso cui nel gioco si vedrebbe fuori |
| `tools/blender/decor.py`, `insegne.py` | spessore delle facciate, balconi, cavi, antenne; cartelli e manifesti |
| `tools/blender/modelli.py`, `arredo.py` | mobili e auto: importazione e atlante delle texture; disposizione nelle stanze |
| `tools/textures` | foto delle superfici (`_h` = rilievo) da cui `tools/blender/textures.py` ricava colore, normali e ruvidità |
| `tools/blender/ripari.py` | ripari sparsi: sacchi, blocchi, cataste, balle, tubi, muretti, messi dove si resterebbe allo scoperto |
| `tools/textures/disegni.py`, `disegni_foto.py` | disegni delle skin: calcolati, oppure ricavati da un'immagine quadrata (riquadro che si ripete, luce, parti che brillano) |
| `tools/blender/personaggi.py`, `pg_<nome>.py` | personaggi interi del negozio: officina comune (scultura, modello leggero, pesi, cottura) e una scheda per personaggio |
| `tools/blender/accessori.py` | cappelli, maschere, oggetti da schiena e ciondoli e oggetti di scena delle emote, tutti in `assets/ui/skin/accessori.bin` |
| `tools/blender/emote.py`, `gesti.py`, `ingombro.py` | emote: clip libere portate sul nostro scheletro (Mesh2Motion e Quaternius, CC0), coreografie nostre, braccia tenute fuori da tutti i corpi del gioco |
| `tools/node` | compressione dei modelli, della mappa e delle texture (KTX2); `icone.mjs` disegna le icone delle armi dai modelli; `cammina.mjs` prova ogni tratto dei percorsi col corpo del gioco; `negozio.mjs` misura il soldato per gli accessori e disegna le icone e le figure alte del negozio; le quote del terreno che stampa servono a `tools/textures/curve.py` per le curve di livello dei fondi |
| `tools/node/ripulisci.mjs`, `visibili.mjs` | dopo `pack-world.mjs`, in quest'ordine: il primo toglie da `world.bin` facce sepolte e doppie e chiude le giunture, il secondo prepara `assets/world/visto.bin`. `visibili.mjs` va rifatto ogni volta che cambia la mappa |
| `tools/suoni` | montaggio dei suoni di spari e colpi da registrazioni libere (Free Firearm Sound Library, qubodup Impact, Thwack, Impacts/Gun SFX, tutte su opengameart.org) |

I telefoni non si collegano mai fra loro: i messaggi passano da server MQTT pubblici, con ripiego da uno all'altro.

### Dati dei giocatori

- I pacchi del ponte sono cifrati da giocatore a giocatore (ECDH P-256, AES-GCM) con chiavi nuove a ogni ingresso: il server non le ha.
- I giocatori non vedono l'indirizzo IP degli altri. Lo vedono, come per ogni sito, i gestori dei server.
- L'argomento e la chiave della stanza nascono dal codice con PBKDF2, per rendere costoso indovinarlo.
- Il numero che serve a rientrare al proprio posto cambia da una stanza all'altra. Agli altri arrivano solo nickname, sigla, aspetto e azioni di gioco.
- L'account è un nickname più una sigla (`#K7Q2P`) che nasce da una chiave creata sul telefono: niente email né password. La sigla resta la stessa in ogni stanza, così ci si riconosce; chi si presenta con una firma sbagliata compare come "Sconosciuto". Cancellando i dati del browser, o cambiando telefono, la sigla cambia.

Chi ospita decide danni, bottino e zona. Se esce o il suo telefono si blocca, il ruolo passa al giocatore successivo; chi perde la connessione può rientrare al proprio posto. La lista dei posti nasce in `makeRoster` (`js/game.js`), la lobby è in `js/main.js`, i ritratti in `js/volti.js`.

## I bot

Usano lo stesso corpo e le stesse armi del giocatore: urti, inerzia, scivolate, dispersione, colpi veri lungo la linea di mira. Ognuno ha un carattere (bravura, aggressività, cautela, nervosismo, curiosità) e sbaglia come una persona:

- vede solo dove guarda, si accorge di qualcuno dopo un po', nei cespugli spesso non lo nota;
- sente spari e passi in modo impreciso e si gira verso il punto sbagliato;
- la mira insegue il bersaglio in ritardo e con la mano incerta: a 20 m va a segno circa un colpo su cinque, la metà se ti muovi di lato;
- ricorda l'ultima direzione che ha visto, non dove sei davvero; va a cercarti, si ripara dietro gli angoli, si sporge, scappa quando è messo male.

## Skin e accessori

Un disegno è un riquadro ripetibile di 512-768 punti in `assets/ui/skin`: lo shader lo stende da tre lati sul corpo a riposo e lo mette solo su stoffa o metallo verniciato, così pelle, stivali, gomma e lenti restano come sono. Il canale alfa dice quanto brilla (0,4 niente, 1 tutto). Per aggiungerne uno basta il file più una riga in `DIVISE` o `VERNICI` di `js/skin.js`, poi `node tools/node/negozio.mjs icone sw nome`.

Ogni schermata mette il cerchio dove vuole con `--cx`, `--cy` e `--cr` in `css/menu.css` e sceglie il colore fuori con `--campo`: `js/palco.js` legge il segnaposto `.zc` e ci porta il cerchio vero, col mondo dentro. In partita lo stesso cerchio è un foro sul gioco.

Gli accessori sono pezzi rigidi appesi a testa, busto o arma, colorati per vertice. Dopo una modifica: `node tools/node/negozio.mjs misure soldato.json`, `python tools/blender/accessori.py soldato.json assets/ui/skin/accessori.bin`, poi le icone.

I personaggi (`PERSONAGGI` in `js/skin.js`) prendono il posto del soldato con tutto quello che indossa; ciondolo, vernici e paracadute restano. Usano lo stesso scheletro, le stesse animazioni e la stessa sagoma per i colpi, quindi cambia solo l'aspetto. Ognuno ha due file in `assets/models/personaggi`: `<nome>.glb` (corpo, tre livelli di dettaglio) e `<nome>-braccia.glb` (prima persona, solo per chi lo indossa). Si scaricano quando servono: finché non arrivano si vede il soldato. In una partita i bot usano al massimo due personaggi diversi, per non riempire la memoria dei telefoni. Nella texture `orm` il canale blu porta il metallo fino a 0,8 e la luce propria da 0,9 in su.

Per aggiungerne uno: `pg_<nome>.py` con la lista `capi()`, poi `personaggi.py scolpi`, `leggero`, `cuoci`, `unisci` (per `corpo` e per `braccia`), `node tools/node/pack-models.mjs <lavoro> assets/models/personaggi personaggi <nome>`, la riga nel catalogo e `node tools/node/negozio.mjs icone u <nome>`.

## Emote

Il catalogo è `EMOTE` in `js/skin.js`: nome, prezzo, musica (`m`), effetto (`fx`), spazio richiesto (`r`, `h`), se si sta a terra (`terra`) o sospesi (`su`). L'ordine conta, perché in rete viaggia il numero: le nuove vanno in fondo.

Per aggiungerne una: la clip in `CLIPS` di `tools/blender/emote.py` (da un `.glb`) oppure una funzione in `gesti.py`, poi:

1. `node tools/node/negozio.mjs ingombro corpi.json`, solo se sono cambiati soldato o personaggi;
2. `python tools/blender/emote.py <cartella dei .glb> corpi.json assets/models/emote.bin`, che stampa anche quanto le mani entrano in ogni corpo;
3. la riga nel catalogo, un brano in `js/musica.js` e l'istante della foto in `tools/node/negozio.mjs`;
4. `node tools/node/negozio.mjs icone e <nome>`.

I movimenti a ciclo e i loro brani durano un numero intero di battute, così restano a tempo. Un'emote si interrompe appena ci si muove, si spara o si viene colpiti.

Ciò che indossano gli altri arriva dalla rete e passa da `pulisci()`, che scarta ogni valore fuori catalogo.

## Mobili e auto

`tools/blender/modelli.py` prende modelli liberi scaricati a parte, li porta a misura, toglie i marchi e ne riunisce le texture in 14 fogli. `tools/node/semplifica.mjs` ne ricava due livelli di dettaglio e misura quanto si scostano dall'originale. `arredo.py` li mette al posto degli ingombri di `houses.py`, che restano, invisibili, per urti e percorsi.

- Auto: Hatchback, SUV, Pickup e Truck Box di OpenRobotics ([Gazebo Fuel](https://app.gazebosim.org/fuel/models)), [UAZ-452](https://opengameart.org/content/uaz-452-utility-van-lowpoly) (OpenGameArt), [Covered Car](https://polyhaven.com/a/covered_car) (Poly Haven).
- Mobili e oggetti: [Poly Haven](https://polyhaven.com/models). Letti a castello, tende, tappeti, libri, barattoli e scatole sono fatti dallo script.

La luce dei mobili viene cotta in otto punti e sei direzioni per ogni copia (`bakeworld.py . bake I1|I2 cose`), con l'ombra propria del modello (`AO cose`) e la visibilità del sole punto per punto (`D cose`).

## Il soldato

`tools/blender/corpo.py` parte dal corpo umano CC0 di MakeHuman e lo adatta allo scheletro del gioco. `stoffa.py` ci posa sopra la tuta simulata, `soldier.py` modella il resto del vestiario, `volto.py` i lineamenti. `rig.py` crea il modello leggero (`low`), cuoce le texture (`bake`, `fine`) e i livelli di dettaglio (`livelli`). `anim.py` riporta sullo scheletro le clip CC0 di Quaternius e Mesh2Motion e scrive `assets/models/anim.bin`.

Dalle clip vengono solo rotazioni: le ossa non si allungano e non si staccano mai. Mira, prese, ricarica e appoggio dei piedi si calcolano in `js/soldier.js`.

## Provare in locale

Serve un server qualsiasi, per esempio `python3 -m http.server`, poi si apre `http://localhost:8000`.

Parametri utili nell'indirizzo: `?solo` avvia subito una partita, `?q=0..2` sceglie la qualità, `?net=local` collega due schede dello stesso browser senza rete.

## Pubblicare

`tools/versione.sh 1.0.1` aggiorna la versione in `index.html`, poi commit e push: il sito si aggiorna da solo.
