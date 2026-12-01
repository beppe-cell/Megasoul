# Zona 1 · Spogliatoio e Area Pausa (spawn)

Punto Vendita n.999 "Periferia Est", retro del Magazzino. È la prima stanza del gioco: il
giocatore si sveglia qui, impara i comandi e trova il primo Timbracartellino. Uscita: la porta
tagliafuoco verso il Magazzino (tutorial boss Il Carrellista).

## Idea

Non è una stanza di riposo: è il posto dove l'azienda tiene i dipendenti tra un turno e l'altro.
Niente finestre, aria ferma, una sola luce al neon che sfarfalla. Gli armadietti sono troppi
per un negozio così piccolo, quasi tutti chiusi col lucchetto, con matricole che nessuno ricorda.
Il caffè della macchinetta è l'unica cosa calda dell'edificio e ha un colore sbagliato.

- **Ora sul display:** 23:59 del 27/11/1999, come tutti i Timbracartellino.
- **Rosso MEGA:** solo sulla porta tagliafuoco (la strada avanti) e sul display del
  Timbracartellino quando è spento. Tutto il resto è grigio, verde malato, marrone.

## Pianta (1 cella = 1 unità; il protagonista è alto 1,5)

17 × 7 celle, nord in alto. Gli oggetti a parete (T, B) stanno sui muri nord: la camera guarda
a nord, quindi i muri sud si vedono da dietro e quelli laterali di taglio. L'armadietto 0000 (K)
è sul muro ovest e si apre verso est, la direzione in cui cade il giocatore. Il Magazzino è a est.

```
       x 0         1
         0123456789012345
   z 0   ################
     1   #.AAAAA#LL#cTB.M#
     2   #KS....#..#.....#
     3   #.PPPP.d..d..tt.#
     4   #......#..#..tt.D   -> Magazzino
     5   #AAAAAA#..#....s#
     6   ################
```

| Segno | Cosa | Note |
|---|---|---|
| `#` | muro | alto 3 unità, piastrelle in basso e intonaco sopra |
| `A` | armadietti | blocco 1 × 1 alto 2; due file nello spogliatoio |
| `K` | armadietto 0000 | da qui cade fuori il giocatore; poi resta aperto |
| `P` | panca | blocco basso (0,4), legno scuro |
| `S` | spawn | punto dove il giocatore cade a terra uscendo da K |
| `d` | porta interna | vano senza porta, stipiti scrostati |
| `L` | lavandini | due lavandini rotti con specchio annerito |
| `B` | bacheca | circolari e post-it: i primi messaggi del tutorial |
| `c` | sedie impilate | angolo buio, qui sta il primo nemico |
| `M` | macchinetta del caffè | unica luce viva della stanza, verde |
| `t` | tavolo in formica | 2 × 2, sedie di plastica rovesciate |
| `T` | Timbracartellino | primo punto di riposo |
| `s` | sedia del Collega | il nemico seduto che si alza |
| `D` | porta tagliafuoco | rossa, maniglione antipanico, luce rossa sopra |

## Prototipo

Il Collega è nel prototipo: dorme sulla sedia `s`, si sveglia entro 2 celle o se colpito,
insegue a 0,7 unità/s, schianta la sedia a 1120 ms (34 danni, raggio 1,5 davanti a sé), 70 PV;
non barcolla mentre attacca o si alza. Il giocatore ha 100 PV; morto, riparte dallo spawn o dal
Timbracartellino timbrato e il Collega torna a dormire.

## Percorso (circa 2 minuti)

1. **Risveglio (K → S):** schermata nera, solo il ronzio del neon e colpi dall'interno di un
   armadietto. L'anta dello 0000 si spalanca, il giocatore cade fuori in avanti, a faccia in giù sul linoleum,
   resta a terra un attimo e si rialza. Il gioco parte da lì. Comandi: muoversi.
   Nessuno sa da quanto era chiuso dentro: il lucchetto è dalla parte di fuori.
2. **Cartellino (S):** è caduto a terra con lui. Raccoglierlo insegna a interagire. Post-it
   nell'anta aperta: "Se lo stai leggendo hai ancora il turno."
3. **Corridoio (L, B):** gli specchi non riflettono niente. La bacheca spiega schivata e attacco
   con circolari aziendali ("Circolare 12: è vietato fermarsi nei corridoi").
4. **Area Pausa:** la macchinetta del caffè riempie i caffè (l'Estus). Nell'angolo `c` c'è un
   **Collega in Pausa Perpetua**: seduto, non attacca finché non lo colpisci o lo superi. È il
   primo combattimento: lento, telegrafa tutto.
5. **Timbracartellino (T):** si attiva solo con il cartellino preso al punto 2. Primo punto di
   riposo, salva lo spawn.
6. **Porta tagliafuoco (D):** si apre con il maniglione. Oltre, il buio del Magazzino e il
   clacson lontano del muletto (Il Carrellista).

## Luci

| Luce | Dove | Colore | Note |
|---|---|---|---|
| Neon a soffitto | spogliatoio, (3, 3) | bianco-verde `#c8d8b0` | sfarfalla, spento 30% del tempo |
| Neon a soffitto | area pausa, (13, 3) | bianco-verde `#c8d8b0` | metà tubo bruciato, luce debole |
| Macchinetta | (15, 1) | verde `#7fdc8a` | piccola luce puntiforme, raggio 3 |
| Timbracartellino | (12, 1) | verde `#5fd38a` | display; rosso se non attivato |
| Allarme | sopra D | rosso `#c8262a` | pulsa lento, unica luce rossa |

Corridoio senza luce propria: lo attraversa solo il riflesso delle due stanze.

## Asset da generare (Gemini)

Ogni prompt va preceduto dal blocco stile `art/prompts/_style.txt` (con `tools/nanobanana.py`
succede da solo; nell'app Gemini va incollato prima). Salvare in `art/raw/` con il nome indicato.

### 1. Concept di atmosfera (`area-concept.txt`) → `art/raw/concept-pausa.png`, 16:9

```
SUBJECT: mood key art of the "staff locker room and break room" area of the MEGA hypermarket.
A cramped, windowless staff area behind the warehouse. On the left a locker room: two rows of
tall dented grey steel lockers with small padlocks, the corner locker burst open with its door
hanging off one hinge and its padlock still locked on the outside, a long dark wooden
bench in the middle, one flickering fluorescent tube. In the middle a narrow service corridor
with two cracked sinks under blackened mirrors and a cork notice board covered in yellowed blank
memos and sticky notes. On the right a break room: a humming coffee vending machine that glows
sickly green and is the brightest thing in the image, a stained formica table with knocked-over
plastic chairs, a stack of chairs in a dark corner with a slumped exhausted worker sitting on
one, a wall-mounted time clock with a tiny green display. At the far right end a heavy red fire
door with a push bar under a dim pulsing red alarm light: the only strong colour.
Floor of worn brown-beige linoleum tiles; walls of cracked off-white ceramic tiles up to the
waist, grey-green painted plaster above, water stains, low ceiling with ceiling panels missing.
VIEW: wide establishing shot from a high three-quarter angle (camera about 55 degrees above),
like a diorama cut open with no ceiling, with a tiny employee figure lying on the floor in front
of the open locker for scale.
PURPOSE: reference only for lighting, colour and set dressing; it is not used in the game.
No text, no shop signs with letters, no logos.
```

### 2. Texture ripetibili (`texture.txt`), 1:1, 64 × 64

| File | {SURFACE} |
|---|---|
| `floor-pausa` | worn brown-beige linoleum floor, square tiles 4 by 4, scuffs, cigarette burns, dark grime in the seams |
| `wall-pausa` | institutional wall: cracked off-white ceramic tiles on the lower half with a dark grime line, grey-green painted plaster on the upper half with water stains |
| `wood-bench` | top of an old dark wooden bench, three long planks, scratched, worn pale where people sit |
| `formica-table` | stained pale yellow-grey formica table top with coffee rings and cigarette burns, chipped edge |
| `ceiling-panel` | dirty off-white suspended ceiling panels, one missing showing dark cables, water stains |

Prompt da incollare (dopo lo stile), sostituendo `{SURFACE}`:

```
SUBJECT: one square, seamlessly tiling texture of {SURFACE}.
VIEW: perfectly flat orthographic, straight on, no perspective, no vanishing point, even lighting.
TECHNICAL OUTPUT: the texture fills the whole square edge to edge, left edge continues into right
edge and top into bottom. Large pixels: the whole square is exactly 64 pixels across.
No objects on top, no borders, no text, no labels, no brand names.
```

### 3. Facce degli oggetti (`prop-face.txt`)

| File | {OBJECT} | {LOOK} | {W}×{H} | Formato |
|---|---|---|---|---|
| `lockers` | a single tall grey steel staff locker | dented door with vent slits at the top, a small padlock, a faded red stripe along the top edge, grime at the bottom | 64×128 | 1:2 |
| `locker-open` | a single tall grey steel staff locker with its door hanging open | inside: dark, a hook, a hanging empty work vest, a sticky note on the inside of the door | 64×128 | 1:2 |
| `coffee-machine` | an old coffee vending machine | dark grey metal body, a small glowing sickly green panel and buttons, a dark cup slot, scratched, a dent kicked into the bottom | 64×128 | 1:2 |
| `time-clock` | a wall-mounted employee time clock | grey plastic box, a card slot on top, a small green digital display with blurred unreadable digits, a card rack beside it with empty slots | 64×64 | 1:1 |
| `notice-board` | a cork notice board | covered in overlapping yellowed blank memos and small yellow sticky notes, pins, torn corners, dirty aluminium frame | 128×64 | 2:1 |
| `fire-door` | a heavy steel fire door | MEGA red paint chipped down to grey metal, a horizontal push bar, a small wired glass window that is black, kick marks | 64×128 | 1:2 |
| `sinks` | a cracked white ceramic sink under a mirror | the mirror is blackened and shows no reflection, rust stains under the tap | 64×128 | 1:2 |

Prompt da incollare (dopo lo stile), sostituendo i campi:

```
SUBJECT: the flat front face of {OBJECT}, used as the texture of one face of a block in a 3D
grid map. {LOOK}
VIEW: perfectly flat orthographic, straight on, no perspective, no side faces, no floor, no
shadow cast outside the object, even lighting from the front.
TECHNICAL OUTPUT: the object fills the whole canvas edge to edge, its outline touches all four
sides. Large pixels: the canvas is exactly {W} pixels wide and {H} pixels tall.
No background, no text, no letters, no numbers, no logos, no brand names, no labels.
```

### 4. Animazione del risveglio (protagonista)

`wake-locker`, verso destra, 128×128 (posa larga): caduta in avanti fuori dall'armadietto,
impatto a faccia in giù, pausa a terra, carponi, in ginocchio, in piedi. Prompt:
`art/prompts/anim-wake.txt` (3 fogli, 10 pose). Si genera con la skill
`sprite-animation` come le altre; va aggiunta al piano in `art/animazioni.md`.

### 5. Nemico: Collega in Pausa Perpetua

Dipendente di mezza età che si è seduto per la pausa anni fa e non si è più alzato. Polo MEGA
sbiadita e cardigan marrone, ciabatte, bicchierino del caffè schiacciato nella mano sinistra
(non lo lascia mai), trascina con la destra una sedia di plastica: è la sua arma.

- Comportamento: seduto e addormentato sulla sedia `s`; si sveglia se lo colpisci o se gli passi
  a meno di 2 celle. Lento, telegrafa tutto: alza la sedia sopra la testa (0,8 s), la sbatte a
  terra davanti a sé. Punto debole: dopo lo schianto resta piegato 1,5 s.
- Sprite: circa 125 px, stessa dimensione dei pixel del protagonista.
- Prompt: `art/prompts/enemy-collega.txt` (seme, turnaround; animazioni dopo il seme approvato:
  seduto che dorme, si alza, cammina trascinando la sedia, attacco con la sedia, colpito, morte).

## Conversione

```bash
python tools/pixelize.py art/raw/floor-pausa.png --mode tile --size 64x64 --out art/textures/floor-pausa.png
python tools/pixelize.py art/raw/lockers.png --mode tile --size 64x128 --out art/textures/lockers.png
```

Poi la stanza si costruisce a blocchi nel prototipo (`prototipo/`) con queste texture.

## Regole di combattimento (prototipo, da portare in Godot)

| Cosa | Valore |
|---|---|
| Straordinari (stamina) | 100; +45/s dopo 0,5 s; colpo 16, colpo con l'altra mano 14, pesante 30, capriola 22, corsa 12/s |
| Impegno | ci si muove (1,1 u/s) solo nella carica; dall'impatto alla fine del colpo si resta fermi; il recupero si annulla solo con la capriola |
| Buffer comandi | 0,3 s (colpo, capriola, caffè) |
| Capriola | 560 ms, 2,1 u, invulnerabile 40-340 ms, poi 0,16 s senza attaccare |
| Equilibrio Collega | 30, +12/s dopo 1 s; dimezzato il danno all'equilibrio mentre attacca; barcolla solo a 0 |
| Punizione | dopo lo schianto danno x1,5; alle spalle (fuori dall'attacco) critico x2,5 + barcollamento |
| Avviso | cerchio rosso a terra dove cadrà la sedia, da 0,35 s all'impatto (1,12 s) |
| Caffè | 3; 1 s fermo, +45 PV a 0,55 s (perso se colpito prima) |
| Busta paga | morendo i Punti Fedeltà restano a terra; si riprendono con F; morendo di nuovo si perdono |
| Timbracartellino | riposo: vita, caffè e stamina pieni, il Collega torna al suo posto |
| Aggancio | automatico: nemico sveglio entro 5 u (si sgancia oltre 8 o alla sua morte); si guarda sempre il bersaglio, colpi verso di lui, camera tra i due |
| Colpo subito | arretramento 0,3 u, hit-stop 80 ms, scossa camera, barra gialla che scende lenta |

## Testi e zaino

Le interazioni mostrano solo un avviso breve in alto (titolo + al massimo una riga, 2,6 s).
I testi lunghi stanno nello **zaino** (I / 🎒): ogni oggetto raccolto ha STORIA (trama) e
IN GIOCO (cosa fa, numeri). Oggetti della zona: Taglierino, Caffè della macchinetta (dosi),
Cartellino (oggetto chiave), Circolare n.12 (documento, dalla bacheca). Lo zaino mette il gioco
in pausa.

- Parata perfetta: guardia alzata entro 0,2 s prima dell'impatto della sedia (cerchio rosso pieno):
  danno 0, +12 stamina, il Collega barcolla 1,6 s, il colpo seguente è critico x2,5.
