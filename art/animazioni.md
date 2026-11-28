# Animazioni del protagonista

Obiettivo: animazioni con tanti frame, fluide ed elastiche. Sono rapide e reattive, con
anticipazione, squash and stretch, e capelli e stoffa che seguono il corpo con un frame di ritardo.

- **Canvas:** 32×48, personaggio alto 46 px, ancoraggio in basso al centro.
- **Velocità base:** 12 fps. Gli attacchi tengono il frame d'impatto per 2-3 tick.
- **Direzioni:** fronte, retro, destra. La sinistra è lo specchio della destra.
- **Nel motore** si aggiungono sopra squash and stretch, bob e flash bianco al colpo (skill
  `game-feel`). Così anche 6 frame sembrano 12.

## Elenco

| Animazione | Frame | Direzioni | Chiavi (da generare per prime) | Note |
|---|---|---|---|---|
| idle | 6 | 3 | 1 dritto, 4 più accasciato | respiro: petto e testa salgono di 1 px, loop |
| walk | 8 | 3 | 1 contatto dx, 3 passaggio, 5 contatto sx, 7 passaggio | 2, 4, 6, 8 sono in-between |
| run | 8 | 3 | 1 spinta dx, 3 volo, 5 spinta sx, 7 volo | busto in avanti, consuma Straordinari |
| roll | 8 | 3 | 1 accovacciato, 3 lancio, 5 rotolato, 8 rialzato | invulnerabile dal 2 al 6 |
| attacco leggero (taglierino) | 7 | 3 | 1 anticipazione, 3 colpo, 5 recupero | 3 = frame smear |
| attacco pesante (transpallet) | 10 | 3 | 1 carica, 4 apice, 6 impatto, 9 recupero | recupero lungo, punibile |
| colpito | 4 | 3 | 1 impatto, 3 barcollo | flash bianco nel motore |
| morte | 10 | 2 (fronte, destra) | 1 colpo, 4 ginocchia, 7 a terra, 10 fermo | poi "TURNO TERMINATO" |
| caffè (estus) | 10 | 1 (fronte) | 1 prende il bicchiere, 5 beve, 9 abbassa | lento apposta |
| timbra | 8 | 1 (retro) | 1 badge alzato, 4 strisciata, 7 abbassa | animazione del falò |

Totale: circa 190 frame, circa 100 chiamate a Nano Banana contando i rifacimenti.

## Come generarle

1. **Pose di direzione.** Pixelizza il turnaround e controlla che le tre pose siano alte uguali.
   Annota la scala stampata (`scale: N source px per game px`).
2. **Chiavi.** Per ogni animazione e direzione genera le chiavi in una riga (`anim-keys.txt`),
   allegando il seme e la posa di quella direzione.
3. **In-between.** Per ogni coppia di chiavi vicine genera i frame intermedi
   (`anim-inbetween.txt`), allegando le due chiavi.
4. **Pixelizza con la stessa scala** (`--px`) tutte le strisce dello stesso personaggio,
   altrimenti il personaggio cambia altezza tra un'animazione e l'altra.
5. **Monta e controlla.** `--strip` crea la striscia finale da importare nel motore. Guardala
   in movimento: frame che "saltano" si rigenerano partendo dalle chiavi, non dall'ultimo output.

Nano Banana sbaglia spesso la coerenza tra frame: colori, spessore del contorno, dettagli
della divisa. Il passaggio sulla palette ne corregge una parte; il resto va ritoccato a mano
in un editor pixel (Aseprite o LibreSprite) sui frame che tremano.

## Esempio: camminata a destra

```bash
python tools/nanobanana.py --prompt-file art/prompts/anim-keys.txt \
  --ref art/raw/player-seed.jpg --ref art/sprites/player/right@8x.png --aspect 16:9 \
  --var ACTION=walk --var DIRECTION=right --var N=4 \
  --var "FRAMES=contact with right foot forward, passing pose, contact with left foot forward, passing pose" \
  --out art/raw/walk-right-keys.png
python tools/nanobanana.py --prompt-file art/prompts/anim-inbetween.txt \
  --ref art/raw/walk-right-k1.png --ref art/raw/walk-right-k2.png --aspect 16:9 \
  --var ACTION=walk --var DIRECTION=right --var N=1 --out art/raw/walk-right-ib12.png
python tools/pixelize.py art/raw/walk-right-all.png --size 32x48 --px 14.87 \
  --names 1,2,3,4,5,6,7,8 --prefix walk-right- --mirror "" \
  --strip art/sprites/player/walk-right.png --out art/sprites/player/frames
```
