# Moveset per classe d'arma

Quattro classi, ognuna con lo stesso schema souls: **leggero** (R1, combo di 3 colpi), **pesante**
(R2), **pesante caricato** (R2 tenuto: stesse pose, carica più lunga) e una mossa speciale.
Ogni colpo ha 4 pose chiave: **preparazione** (anticipazione), **colpo** (estensione massima, la
posa del danno), **slancio** (follow-through) e **ritorno** alla guardia. A 12 fps le pose chiave
diventano 5-8 frame con gli in-between di `tools/animkit.py`.

Animazioni: manichino `tools/rig.py pose` (pose in `art/anims/moveset-<classe>.json`), due fogli da
8 celle larghe per classe, poi Gemini disegna il personaggio vero sulle pose. Vista di profilo
prima; fronte e spalle dopo l'approvazione.

Numeri provvisori (da tarare nel prototipo).

## Mani libere

Veloce, poco danno, poco consumo. Il pugno sinistro (mano vicina nella vista a destra) apre.

| Mossa | Tasto | Pose | Durata | Stamina | Danno | Note |
|---|---|---|---|---|---|---|
| Jab | R1 (1) | guardia, carica, jab sinistro, ritorno | 420 ms | 10 | 6 | il più rapido del gioco |
| Diretto | R1 (2) | rotazione, diretto destro, slancio, ritorno | 520 ms | 12 | 9 | il busto ruota, passo avanti |
| Montante | R1 (3) | piegamento, salita, montante sinistro in alto, ritorno | 600 ms | 14 | 12 | rompe la guardia leggera |
| Spallata | R2 | raccolta, slancio, impatto di spalla, ritorno | 800 ms | 24 | 16 | spinta, sbilancia (poise 25) |

## Armi leggere (taglierino, forbici)

Mano destra (mano lontana nella vista a destra). Colpi di taglio e affondi, scaling Scaffalatura.

| Mossa | Tasto | Pose | Durata | Stamina | Danno | Note |
|---|---|---|---|---|---|---|
| Fendente | R1 (1) | carica alta, taglio diagonale, slancio basso, ritorno | 480 ms | 12 | 11 | dall'alto a destra in basso a sinistra |
| Rovescio | R1 (2) | carica bassa, taglio di ritorno, slancio alto, ritorno | 480 ms | 12 | 11 | collegato al fendente |
| Affondo | R1 (3) | arretra, affondo lungo, tenuta, ritorno | 560 ms | 14 | 14 | portata +40% |
| Pugnalata | R2 | carica sopra la testa, salto corto, pugnalata dall'alto, ritorno | 900 ms | 26 | 26 | perfora la guardia |

## Armi pesanti (manico del transpallet)

A due mani, lentissimo, enorme danno e portata, scaling Sollevamento. Il corpo segue l'arma:
peso sulle gambe, busto che ruota, recupero lungo (punibile).

| Mossa | Tasto | Pose | Durata | Stamina | Danno | Note |
|---|---|---|---|---|---|---|
| Spazzata | R1 (1) | carica sul fianco, spazzata orizzontale, slancio oltre, ritorno | 1000 ms | 26 | 30 | arco largo davanti |
| Ariete | R1 (2) | carica indietro, affondo con l'arma orizzontale, slancio | 900 ms | 24 | 28 | spinge indietro il bersaglio |
| Schianto | R2 | sollevamento sopra la testa, caduta, schianto a terra, estrazione | 1500 ms | 38 | 52 | onda d'urto corta, rompe la poise |
| Colpo dalla spalla | R1 dopo la capriola | arma sulla spalla, colpo diagonale in basso, slancio | 1100 ms | 28 | 34 | rompe la guardia |

## Scudi (coperchio di cassetta)

Lo scudo nella sinistra (mano vicina nella vista a destra), arma o pugno nella destra.

| Mossa | Tasto | Pose | Durata | Stamina | Note |
|---|---|---|---|---|---|
| Guardia | L1 tenuto | alza lo scudo, tenuta, (impatto), abbassa | finché tenuto | 0 + danno parato | para 70% |
| Impatto parato | colpo in guardia | scudo spinto indietro, piedi strisciano, recupero | 400 ms | in base al colpo | |
| Colpo di scudo | L1 + R1 | carica, colpo frontale con lo scudo, slancio, ritorno | 600 ms | 16 | 8 danno, sbilancia |
| Parata (parry) | L2 | scudo indietro, colpo laterale secco, apertura, ritorno | 500 ms | 18 | finestra 160 ms, poi critico x2,5 |
| Guardia rotta | stamina a 0 in guardia | scudo sbalzato in alto, barcolla indietro, recupero | 1200 ms | - | vulnerabile, critico subito x2 |

Nota: "spazzata di ritorno" e "leva" sono state tolte (finivano con l'arma dietro la testa e
sembravano andare all'indietro); al loro posto "ariete" e "colpo dalla spalla".

## Parata perfetta (prototipo)

Con uno scudo equipaggiato: alzare la guardia (fronte rivolto al colpo) meno di 0,2 s prima che il
colpo arrivi. Nessun danno, +12 Straordinari, il nemico barcolla 1,6 s e il primo colpo in quel
tempo è un critico (x2,5, rompe la poise). Ricarica 0,6 s tra due alzate di guardia, così non si
può martellare il tasto. Segnale: il cerchio rosso a terra pieno. Più tardi la guardia funziona
come una parata normale (70%).
