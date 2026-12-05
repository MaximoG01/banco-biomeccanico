# Cose da fare

Stato: ⏳ in corso · 🔜 prossima · 📋 in coda · ⏸ sospesa · ✅ fatta (le fatte si spostano nel laboratorio, `lab.html`).
Il codice tra parentesi è il nodo del laboratorio.

## Strategia per scopo (copertura al 5/12; scopi in METODO.md)
| Scopo | Stato | Ipotesi che lo sbloccano |
|---|---|---|
| S2 Fibre e fisiologia dai dati | quasi tutto da fare | B6 fibre nascoste, D1–D4 corpo, A6 sprint |
| S4 Profilo del soggetto dalla potenza | parziale (B4, C2 verificate) | B6, A6, D4 |
| S6 Curva di potenza | buona (B2, C2 nella pagina) | A6 sprint a 40 muscoli |
| S5 Rendimento a cadenze e assetti | debole: cadenza ottimale e pedivella sbagliate | A6e, A6f, A6g, B7 |
| S1 Bike fit e muscoli | debole: verso dei muscoli solido, ampiezze incerte | A5, A6g, A7 |
| S3 Ponte biomeccanica–fisiologia | da fare | B7 (servono dati Queensland) |
| S7 Scienza | ogni nodo con criterio di confutazione | — |
Ordine proposto (Jean può cambiarlo): S2/S4/S6 (servono alla pagina e ai dati che il ciclista ha) → S5 → S1 → S3.

## Priorità (Jean, 5/12: parte online su potenze, curva di potenza e fisiologia; la biomeccanica a 40 muscoli deve arrivare alle stesse o migliori conclusioni del vecchio modello)
1. ⏳ **Sprint a 40 muscoli: coordinazione reale** (A6g). Ogni muscolo mantiene i tempi di accensione di Moco (144 simulazioni di Clancy, 60–120 rpm) e alza solo l'ampiezza; verificare pedivella (massimo a 145–170 mm), cadenza ottimale (120–130 rpm), livello.
2. 🔜 **Fibre come variabile nascosta** (B6): proprietà delle fibre con fonte (rapporto di velocità tipo II/tipo I su fibre umane, ancorato alla media di OpenSim); stima bayesiana dalle prestazioni; nella pagina come intervallo. Togliere i cursori di fibre e mitocondri.
3. 📋 **Sesso e % di grasso nella pagina** (D4): grasso facoltativo (Deurenberg se manca), massa muscolare delle gambe da Lee e Janssen; percentili GoldenCheetah dichiarati "solo uomini".
4. 📋 **Sprint a 40 muscoli nella pagina** al posto del vecchio modello, quando A6 passa la validazione.
5. 📋 **Cadenza preferita** da biomeccanica e fibre, verificata sulle 144 simulazioni di Clancy e sugli studi.
6. 📋 **Grafo causale nella pagina** che regge il calcolo (nodi e frecce con fonte).
7. 📋 **Ponte A→B** (B7): studi con sella cambiata e VO₂ misurato (Queensland: Jean lo scarica dal browser, espace.library.uq.edu.au/view/UQ:6413ffe; Price e Donne 1997).

## Sospese
- ⏸ **Moco**: sella ±10/−20, carico ×1,5/×2 su P06 (coda in `dati/moco/completo/coda.json`; ripresa con `banco_moco_avvio_automatico.cmd` nella cartella Esecuzione automatica). Il +20 resta provvisorio (A5).
- ⏸ **Moco predittivo** (A7).

## Domande aperte per Jean
- 7 file anomali di Zenodo (A229, A519 formato diverso; A539 VO₂max 6,2; A218, A3005 VO₂max mancante; A3057, A516 %VO₂max mancante): come trattarli?
- Preset "Pro da grandi giri"?
