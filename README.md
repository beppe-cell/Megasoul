# Ultima Zona

Battle royale in prima persona per browser, telefono e computer. Sedici in campo, si gioca da soli, vince l'ultimo rimasto. La morte è definitiva: da lì in poi si guarda.

Si gioca qui: https://beppe-cell.github.io/Megasoul/

## Come funziona

- Lancio dall'aereo, caduta libera, paracadute, bottino, zona che si stringe in sei fasi. Una partita dura circa cinque minuti.
- Dodici armi, quattro rarità, tre piastre di corazza. Fucili: Falco 27, Vipera 3 (raffica da tre), Airone 7 (semiautomatico con ottica), Lince 50 (precisione). Mitra e mitragliatrice: Nibbio 9, Gufo 9 (silenziato), Orso 60. Da vicino: Toro 12, Cinghiale 2 (doppietta). Pistole: Vespa 45, Ariete 44 (revolver). Riccio 40 lancia granate.
- Comandi a tocco nello stile degli sparatutto per telefono: due tasti di fuoco, corsa bloccata, mira e fuoco insieme, sparo automatico e giroscopio a scelta, tasti spostabili e ingrandibili.
- Isola di 420 × 420 m con borgo, porto, fabbrica, avamposto, fattoria, motel, villa e faro. Si entra in tutti gli edifici.
- Da soli contro quindici avversari, oppure con gli amici tramite codice stanza. I posti vuoti li prendono i bot.

## Struttura

| Percorso | Contenuto |
|---|---|
| `js/game.js` | partita: danni, bottino, zona, morti, messaggi di rete |
| `js/bots.js` | avversari: percorsi, vista, udito, scontro |
| `js/world.js`, `js/gfx.js` | mappa, luce cotta, ombre, cielo, mare, piante |
| `js/soldier.js`, `js/viewmodel.js` | soldato in terza persona, braccia e arma in prima persona |
| `js/pose.js` | scheletro: gambe e braccia a due ossa, gomiti comodi, ossa di aiuto, clip di movimento, ingombro del busto |
| `js/weapons.js` | tabella delle armi, rarità, bottino, fasi della zona |
| `js/physics.js`, `js/input.js` | movimento e collisioni; tastiera, mouse e opzioni dei comandi |
| `js/touch.js` | comandi a tocco, disposizione dei tasti e suo editor, giroscopio |
| `js/hud.js`, `js/main.js` | interfaccia, menu, stanze, ciclo di disegno |
| `js/net.js` | collegamento diretto fra i giocatori (WebRTC) |
| `tools/blender/weapons.py`, `weapons_b.py`, `weapon_parts.py` | armi: cinque di base, sette aggiunte, pezzi e materiali comuni |
| `tools/blender` | sorgenti dei modelli, della mappa, delle prese e della luce (Python con `bpy`) |
| `tools/textures` | foto delle superfici (`_h` = rilievo) da cui `tools/blender/textures.py` ricava colore, normali e ruvidità |
| `tools/node` | compressione dei modelli, della mappa e delle texture (KTX2); `icone.mjs` disegna le icone delle armi dai modelli |
| `tools/suoni` | montaggio dei suoni di spari e colpi da registrazioni libere (Free Firearm Sound Library, qubodup Impact, Thwack, Impacts/Gun SFX, tutte su opengameart.org) |

Chi crea la stanza decide danni, bottino e zona. Se esce, il ruolo passa al giocatore successivo.

## Il soldato

`tools/blender/corpo.py` parte dal corpo umano CC0 di MakeHuman e lo adatta allo scheletro del gioco. `stoffa.py` ci posa sopra la tuta simulata, `soldier.py` modella il resto del vestiario, `volto.py` i lineamenti. `rig.py` crea il modello leggero (`low`), cuoce le texture (`bake`, `fine`) e i livelli di dettaglio (`livelli`). `anim.py` riporta sullo scheletro le clip CC0 di Quaternius e Mesh2Motion e scrive `assets/models/anim.bin`.

Dalle clip vengono solo rotazioni: le ossa non si allungano e non si staccano mai. Mira, prese, ricarica e appoggio dei piedi si calcolano in `js/soldier.js`.

## Provare in locale

Serve un server qualsiasi, per esempio `python3 -m http.server`, poi si apre `http://localhost:8000`.

Parametri utili nell'indirizzo: `?solo` avvia subito una partita, `?q=0..2` sceglie la qualità, `?net=local` collega due schede dello stesso browser senza rete.

## Pubblicare

`tools/versione.sh 1.0.1` aggiorna la versione in `index.html`, poi commit e push: il sito si aggiorna da solo.
