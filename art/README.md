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

1. **Seme.** Il protagonista ha già il seme approvato: `art/raw/player-seed.jpg`. La sua palette
   (`art/palette/player.hex`) e la sua risoluzione valgono per tutti i suoi frame. Per un nuovo
   personaggio parti da `player-seed.txt` e crea la sua palette con `--make-palette 63`.
2. **Turnaround.** Genera fronte, retro e lato destro in una riga, allegando il seme:
   `player-turnaround.txt`.
3. **Animazioni.** Chiavi e in-between, come descritto in `art/animazioni.md`.
4. **Pixelizza.** `pixelize.py` toglie lo sfondo magenta, separa le pose,
   la riduce alla sua griglia di pixel vera senza rimpicciolirla (`--grid auto`), la porta
   sulla palette del seme e crea il lato sinistro specchiando il destro.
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
python tools/pixelize.py art/raw/player-turnaround.png --grid auto --size 64x128 \
  --palette art/palette/player.hex --expect-height 115 \
  --names front,back,right --out art/sprites/player --preview 6
python tools/pixelize.py art/raw/boss-bilancia.png --grid auto --size 192x192 --no-split \
  --names idle --prefix bilancia- --out art/sprites/bosses

# texture di una tile della mappa
python tools/pixelize.py art/raw/floor-corsie.png --mode tile --size 64x64 \
  --out art/textures/floor-corsie.png
```

Opzioni utili: `--key auto` se lo sfondo non è magenta, `--tol` per lo sfondo che resta a
macchie, `--gap` se due pose vengono unite o una posa viene spezzata, `--alpha-cut` per bordi
troppo spessi (alza) o troppo sottili (abbassa).

## Dimensioni

| Asset | Canvas | Note |
|---|---|---|
| Protagonista | 64×128 (128×128 per mosse larghe) | risoluzione nativa del seme: 48×115; solo vista laterale, sinistra = specchio; ~100 frame |
| Nemici comuni | 128×128 | stessa dimensione dei pixel del protagonista |
| Boss | 128×192 e oltre | 1,5-2,5 volte il protagonista; i boss enormi si dividono in più sprite |
| Tile e sfondi | da fissare | stessa dimensione dei pixel dei personaggi; sfondi a più piani per la parallasse |

Ancoraggio sempre in basso al centro. Nel motore: filtro nearest, niente mipmap.

## Le mappe

Il gioco è un 2D a scorrimento laterale con salto e piattaforme; ogni atto è un mondo unico
interconnesso (scorciatoie, ritorni, Timbracartellino che collegano le zone). La mappa giocabile è
una tile map costruita in Godot (`TileMapLayer`). Nano Banana non la costruisce: serve per

1. **Tile** (`texture.txt`, `prop-face.txt`): pavimenti, scaffali, muri, banchi frigo visti di lato.
2. **Sfondi a più piani** per la parallasse: corsie lontane, neon, soffitto del magazzino.
3. **Bozze di layout in sezione laterale** da cui ridisegnare la mappa (le piante dall'alto in
   `art/aree/` restano come riferimento della zona).
4. **Concept di atmosfera**: solo riferimento per luci e colori, non va nel gioco.

## Controlli

```bash
python .claude/skills/create-game-assets/scripts/asset_report.py art/sprites/player/*.png \
  --expect-size 64x128 --require-alpha --max-colors 64 --json
python .claude/skills/create-game-assets/scripts/build_preview_sheet.py art/sprites/player/*.png \
  --out art/preview-player.png --columns 4 --cell-size 192
```

Il report deve finire con `"ok": true`. Poi guarda il foglio di anteprima e lo sprite nel gioco a
grandezza reale.

## Provenienza

Ogni immagine generata ha un `.json` accanto con prompt e modello. Riportali in
`art/asset-manifest.json` (`source.kind: "ai-generated"`). Su Steam il questionario sui contenuti
chiede se il gioco contiene contenuti generati con IA: rispondi da qui.

Schede delle zone (pianta, percorso, luci, prompt): `art/aree/`.

Prototipo 3D della zona 1 (archivio, piano precedente): `prototipo/zona1-spogliatoio.html`. Va servito dalla
radice del repo (`python3 -m http.server`, poi `/prototipo/zona1-spogliatoio.html`): aperto come
file il browser blocca le texture. Palette delle texture della zona: `art/palette/pausa.hex`.

## Modello 3D del protagonista (archivio)

Del piano 3D precedente: non serve al gioco 2D, resta solo come riferimento per le pose.


- `art/3d/player/player-paint.glb`: modello Meshy dipinto (sorgente).
- `art/3d/player/player-apose.blend`: il modello rimodellato in A-pose (arti staccati dal busto, ascelle
  vere, mani con dita separate). Braccia e gambe sono identiche e speculari: la metà destra è specchiata.
  60k triangoli, texture 4096 (`player-apose-player-color.png`, `-normal.png`), taglierino a parte
  (`Cutter`). Si rigenera con `tools/remodel.py` (`pose`, `build`, `bake`; vedi il docstring).
- `art/3d/player/player-apose-rig.blend` / `.glb`: il rig. Si rigenera con
  `/opt/bpyenv/bin/python tools/rigapose.py art/3d/player/player-apose.blend art/3d/player/player-apose-rig`.
  - Anatomia: le proporzioni della mesh non cambiano. I perni sono misurati sulle sezioni della mesh
    (spalla sull'asse del braccio, gomito un po' dietro il centro, ginocchio un po' davanti, polso al
    centro); lato sinistro specchiato dal destro, quindi lunghezze e pesi identici.
  - Ossa di deformazione con i nomi di Godot 4 (`SkeletonProfileHumanoid`): l'importer le mappa da solo.
    In più: ossa di torsione (braccio, avambraccio, coscia), aiuti di gomito e ginocchio, `RightWeapon`.
    Il taglierino è figlio di `RightWeapon`, in presa di forza (la posa `impugnatura cutter` chiude le dita).
  - Nel `.blend`: gambe IK con piede inverso e poli del ginocchio, braccia IK/FK (proprietà `ik_arm_L/R`,
    `ik_leg_L/R`), limiti di rotazione umani (gomiti e ginocchia solo in un verso, dita verso il palmo,
    polso, colonna, collo), IK senza allungamento.
  - Il `.glb` contiene scheletro, pelle (massimo 4 influenze), taglierino e l'azione di prova `ROM`.
- Controllo: `/opt/bpyenv/bin/python tools/rigcheck.py -- RIG.blend OUT.png` disegna le 15 pose di prova
  (`render-apose-rom.png`; `--bones --clay` per lo scheletro, `render-apose-bones.png`;
  `--track RightHand --zoom 0,0.2` per inquadrare un osso).
- Limiti noti: col braccio alzato oltre l'orizzontale o portato avanti la spalla fa qualche piega sul
  pettorale e sul fianco; il colletto della maglia è semplificato dal remesh.
