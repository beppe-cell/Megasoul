# Equipaggiamento, inventario e livelli

Sistema souls adattato a MEGA. Implementato nel prototipo `prototipo/zona1-spogliatoio.html`
(numeri provvisori), da portare in Godot.

## Slot

| Slot | Quanti | Note |
|---|---|---|
| Mano destra | 2 | X / ⇄ alterna le due armi; slot vuoto = mani nude (combo a due mani) |
| Mano sinistra | 1 | scudo: U, tasto destro o 🛡 (tieni premuto) per parare |
| Vestiario | Testa, Busto, Mani, Gambe | difesa % e peso |
| Spille aziendali (talismani) | 2 | effetti passivi |

Con l'arma attacca solo la mano destra; le armi di una classe usano le animazioni della classe
(armi corte = animazioni del taglierino, finché non hanno i loro sprite).

## Oggetti della Zona 1

| Oggetto | Tipo | Dove | Effetto |
|---|---|---|---|
| Taglierino | arma corta | iniziale | 11/12/26, Scaffalatura C, req. Sol 6 Sca 8 |
| Forbici per etichette | arma corta | corridoio | 9/10/20, Scaffalatura B, req. Sca 11 (senza sprite: usa il taglierino) |
| Coperchio di cassetta | scudo | area pausa | para 70%, stabilità 35 |
| Cappellino MEGA | testa | spogliatoio | difesa 2% |
| Gilet catarifrangente | busto | spogliatoio | difesa 7% |
| Guanti da magazzino | mani | lavandini | difesa 3% |
| Scarpe antinfortunistiche | gambe | armadietto 0000 | difesa 5% |
| Spilla "Dipendente del mese" | spilla | bacheca | +20% Punti Fedeltà |
| Spilla "25 anni di servizio" | spilla | il Collega, alla morte | +20 Straordinari |
| Spilla "Zero infortuni" | spilla | vicino alla porta tagliafuoco | -10% danno subito |

Ogni oggetto ha nello zaino STORIA (trama) e IN GIOCO (numeri). Requisito mancante: danno dimezzato.

## Statistiche

Livello = somma statistiche - 59 (tutte a 10 = livello 1).

| Statistica | Effetto |
|---|---|
| Vigore | vita = 60 + 4 x Vig |
| Straordinari | stamina = 70 + 3 x Str; recupero 40 + 0,8 x Str al secondo |
| Sollevamento | carico massimo 12 + 1,2 x Sol; scaling armi pesanti |
| Scaffalatura | scaling armi corte e veloci |
| Formazione | cura del caffè 40 + 3 x (For - 10) |
| Fedeltà | Punti Fedeltà ottenuti +2% per punto sopra 10 |

Scaling: S 5%, A 4%, B 3%, C 2%, D 1,2%, E 0,6% del danno base per punto sopra 10.

## Carico e capriola

Carico = peso equipaggiato / carico massimo. Fino al 30%: capriola leggera (560 ms, 2,1 u);
fino al 70%: media (640 ms, 1,8 u); oltre: pesante (900 ms, 1,0 u, poca invulnerabilità).

## Colloquio di valutazione (livelli)

Al Timbracartellino, dopo la prima timbratura: riposo + Colloquio di valutazione. Si alzano le
statistiche pagando Punti Fedeltà; costo del livello L→L+1 = 60 + 12L + 1,6L² (livello 1: 74).
