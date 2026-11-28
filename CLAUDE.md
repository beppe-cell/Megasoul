# MEGASOUL

Souls-like set in **MEGA**, an Italian hypermarket chain. The player is an employee
(Matricola 0000) at the worst store in the chain and climbs the corporate ladder to kill the
CEO. Tone: Italian job-insecurity satire told as dark fantasy. In-game text is in Italian.

## Tech

- Target engine: **Godot 4**, GDScript. No `project.godot` yet.
- `prototipo/`: single-file three.js r128 web prototypes (CDN, no build). Not the real game.
- Visual style: pixel-art billboard sprites (16×24 player, 32×40 bosses, 1 px = 1/16 world
  unit) on a low-res 3D map (~290 px tall render, nearest upscale). Fixed camera pitch ~55°,
  rotation only in 90° steps, so sprites need 4 directions (front, back, side mirrored).
  Blob shadows and ground telegraphs keep hit depth readable.
- Gamedev skills live in `.claude/skills/` (subset of awesome-gamedev-agent-skills, Apache-2.0,
  see `.claude/third_party/`). Start gamedev tasks with the `router` skill.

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
