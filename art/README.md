# Pipeline grafica MEGASOUL (Nano Banana)

Gli sprite e le texture si generano con Gemini (Nano Banana) e poi si rendono vera pixel art
con `tools/pixelize.py`. L'immagine di Gemini è solo una bozza: il file che va nel gioco è
sempre quello uscito da `pixelize.py`.

## Mood

Cupo, opprimente, frustrante. Il negozio vuole che tu fallisca.

- **Luce:** quasi tutto in ombra; neon deboli e guasti con una dominante verdastra malata.
- **Spazio:** scaffali che sovrastano e chiudono l'inquadratura, soffitti bassi, corsie che si
  ripetono senza fine.
- **Superfici:** sporche, macchiate, consumate; etichette dei prezzi sbiadite.
- **Colore:** palette scura e desaturata. Il rosso MEGA è l'unico colore forte, usato poco,
  come un segnale di pericolo.
- **Figure:** curve, sfinite, occhi vuoti. Nemici e boss incombono sul protagonista e sembrano
  troppo grandi da battere.
- **Mai:** niente di carino, accogliente o eroico.

## Cartelle

- `art/prompts/`: prompt pronti. `_style.txt` è lo stile comune, aggiunto in automatico.
- `art/raw/`: immagini originali di Gemini, con il file `.json` accanto (prompt, modello, data).
- `art/sprites/`, `art/textures/`: risultati pronti per il gioco.
- `art/palette/mega32.hex`: palette del progetto (32 colori). Ogni pixel finisce su uno di questi.
- `art/asset-manifest.json`: elenco degli asset, stato e provenienza.

## Flusso per un personaggio

1. **Seme.** Genera il personaggio di fronte: `player-seed.txt`. Rigenera finché non ti piace.
   Questo diventa il riferimento fisso.
2. **Turnaround.** Genera fronte, retro e lato destro in una riga, allegando il seme:
   `player-turnaround.txt`.
3. **Camminata.** Per ogni direzione genera 3 frame, allegando la posa di quella direzione:
   `player-walk.txt` con `--var DIRECTION=right` (o `front`, `back`).
4. **Pixelizza.** `pixelize.py` toglie lo sfondo magenta, separa le pose, le riduce a 16×24,
   le porta sulla palette e crea il lato sinistro specchiando il destro.
5. **Controlla** a grandezza reale e nel gioco (vedi "Controlli").

Rigenera sempre partendo dal seme approvato, non dall'ultima immagine: così il personaggio non
cambia faccia tra un batch e l'altro.

## Comandi

Con l'API (serve una chiave Gemini in `GEMINI_API_KEY`; ogni immagine si paga):

```bash
python tools/nanobanana.py --prompt-file art/prompts/player-seed.txt --out art/raw/player-seed.png
python tools/nanobanana.py --prompt-file art/prompts/player-turnaround.txt \
  --ref art/raw/player-seed.png --aspect 16:9 --out art/raw/player-turnaround.png
python tools/nanobanana.py --prompt-file art/prompts/boss.txt \
  --var "NAME=Madre Bilancia" \
  --var "LOOK=Huge produce manager in a green dress and stained apron, holding a hanging market scale." \
  --aspect 3:4 --out art/raw/boss-bilancia.png
```

`--dry-run` mostra il prompt completo senza inviarlo: puoi anche incollarlo nell'app Gemini e
salvare l'immagine in `art/raw/` a mano. Il modello si cambia con `--model` o con la variabile
`NANOBANANA_MODEL` (predefinito: `gemini-3.1-flash-image`).

Pixelizzare:

```bash
# sprite: una o più pose su sfondo magenta
python tools/pixelize.py art/raw/player-turnaround.png --size 16x24 \
  --names front,back,right --out art/sprites/player --preview 8
python tools/pixelize.py art/raw/player-walk-right.png --size 16x24 \
  --names 1,0,2 --prefix walk-right- --mirror "" --out art/sprites/player
python tools/pixelize.py art/raw/boss-bilancia.png --size 32x40 --no-split \
  --names idle --prefix bilancia- --out art/sprites/bosses

# texture per i blocchi della mappa 3D
python tools/pixelize.py art/raw/floor-corsie.png --mode tile --size 16x16 \
  --out art/textures/floor-corsie.png
```

Opzioni utili: `--key auto` se lo sfondo non è magenta, `--tol` per lo sfondo che resta a
macchie, `--gap` se due pose vengono unite o una posa viene spezzata, `--alpha-cut` per bordi
troppo spessi (alza) o troppo sottili (abbassa).

## Dimensioni

| Asset | Canvas | Note |
|---|---|---|
| Protagonista | 16×24 | 4 direzioni: fronte, retro, destra; sinistra = specchio |
| Nemici comuni | 24×24 | Svuotato con carrello |
| Boss | 32×40 | Boss enormi (Smistatore, Trenino) diventano modelli 3D low-poly |
| Texture blocchi | 16×16 per metro | Pavimenti, scaffali, muri: altezza = 16 px per unità |

Ancoraggio sempre in basso al centro. Nel motore: filtro nearest, niente mipmap.

## Le mappe

Nano Banana non costruisce la mappa 3D giocabile. Serve per tre cose:

1. **Texture dei blocchi** (`texture.txt`): pavimenti, facce degli scaffali, muri, banchi frigo.
   La mappa resta una griglia di blocchi 3D, come nel prototipo.
2. **Pianta dall'alto** (`area-layout.txt`): bozza di layout da cui ridisegnare la griglia.
3. **Concept di atmosfera** (`area-concept.txt`): solo riferimento per luci e colori, non va nel
   gioco.

## Controlli

```bash
python .claude/skills/create-game-assets/scripts/asset_report.py art/sprites/player/*.png \
  --expect-size 16x24 --require-alpha --max-colors 32 --json
python .claude/skills/create-game-assets/scripts/build_preview_sheet.py art/sprites/player/*.png \
  --out art/preview-player.png --columns 4 --cell-size 192
```

Il report deve finire con `"ok": true`. Poi guarda il foglio di anteprima e lo sprite nel gioco a
grandezza reale.

## Provenienza

Ogni immagine generata ha un `.json` accanto con prompt e modello. Riportali in
`art/asset-manifest.json` (`source.kind: "ai-generated"`). Su Steam il questionario sui contenuti
chiede se il gioco contiene contenuti generati con IA: rispondi da qui.
