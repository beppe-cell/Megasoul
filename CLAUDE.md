# MEGASOUL

Souls-like set in **MEGA**, an Italian hypermarket chain. The player is an employee
(Matricola 0000) at the worst store in the chain and climbs the corporate ladder to kill the
CEO. Tone: Italian job-insecurity satire told as dark fantasy. Visual mood: bleak, oppressive,
frustrating; low-key fluorescent lighting, towering shelves, desaturated palette, MEGA red as
the only strong colour. In-game text is in Italian.

## Tech

- Target engine: **Godot 4**, GDScript. No `project.godot` yet.
- `prototipo/`: single-file three.js r128 web prototypes (CDN, no build). Not the real game.
- Visual style: pixel-art billboard sprites at the native resolution of the approved Gemini seed
  (player 48×115 px in a 64×128 canvas, 1 px ≈ 1/77 world unit, player 1.5 units tall; bosses at
  the same pixel size; the prototype still uses the old 16×24) on a low-res 3D map (render height = sprite pixels in view, 77 per unit, so 1 sprite px >= 1 render px; nearest upscale). Fixed camera pitch ~55°,
  rotation only in 90° steps, so sprites need 4 directions (front, back, side mirrored).
  Blob shadows and ground telegraphs keep hit depth readable.
- Gamedev skills live in `.claude/skills/` (subset of awesome-gamedev-agent-skills, Apache-2.0,
  see `.claude/third_party/`). Start gamedev tasks with the `router` skill.

## Art pipeline (Gemini Nano Banana)

- Sprites, textures and map references are generated with Gemini image models (Nano Banana),
  then normalized. Read `art/README.md` and the `create-game-assets` skill before art work.
- `tools/nanobanana.py`: generateContent call, prepends `art/prompts/_style.txt`, writes a
  `.json` provenance sidecar. Billed per image: ask the user before batches.
- `tools/pixelize.py`: magenta background removal, pose split, mode-filter downsample, snap to
  `art/palette/mega32.hex`, bottom-centre anchor. Generated images are drafts; only its output ships.
- The playable 3D map is built from grid blocks; Nano Banana provides block textures, top-down
  layout sketches and mood concepts, never the map itself.

- Animation: many fluid, elastic frames (anticipation, squash and stretch, follow-through) at
  12 fps; ~190 player frames, plan in `art/animazioni.md`. Approved player seed:
  `art/raw/player-seed.jpg`; keep its quality: never downscale it, only snap to its own pixel
  grid (`pixelize.py --grid auto`) and its palette `art/palette/player.hex`. The user makes the
  animation frames in Gemini; Claude converts and checks them.

- To make or fix any animation (player, enemies, bosses) use the project skill
  `sprite-animation` and `tools/animkit.py` (import / inspect / build from a JSON recipe in
  `art/anims/`). Rules: weapon always in the right hand, arms oppose legs, one leg drives each
  step, in-betweens with arms leading, no head jumps.

## Structure (three acts)

1. **Punto Vendita n.999 "Periferia Est"**: Magazzino (tutorial boss Il Carrellista), four
   Responsabili di Reparto in any order (Madre Bilancia / Ortofrutta, Il Macellaio dal
   Grembiule Bianco / Macelleria, Il Demo / Elettronica, Megamico / Giocattoli). Their four
   Firme unlock Le Capocassa Gemelle, then Il Facente Funzione (Vice Direttore), then Il
   Direttore Sempre Presente. Exit: supply truck to Act II.
2. **Centro Logistico "Hub Nord"**: Caposquadra del Turno di Notte, Lo Smistatore
   (environmental boss), Responsabile Qualità (optional, Cella −25°), Responsabile Trasporti,
   Direttore della Logistica "Il Just-in-Time". Exit: cash-transport van.
3. **Sede Centrale**: Direttrice Marketing, Responsabile del Personale, Consulente Legale,
   Direttore Finanziario, Archivio (optional), final boss **Commendatore Augusto Mega**,
   Amministratore Delegato (3 phases).

Endings: Promozione (take his place, cycle continues), Sciopero Generale, Dimissioni (secret).
Twist: every CEO was an employee who reached the top.

## Souls mapping

Souls → Punti Fedeltà · bonfire → Timbracartellino · Estus → caffè della macchinetta ·
hollowing → Stanchezza · messages → post-it · invasions → Ispettori Aziendali · NG+ → Nuovo
Anno Fiscale. Stats: Vigore, Straordinari (stamina), Sollevamento, Scaffalatura, Formazione,
Fedeltà.
