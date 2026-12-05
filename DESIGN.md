# Design delle pagine

Stile comune: bianco pieno (scuro di notte), inchiostro #15191f, rosa #e5007d come unico accento; Barlow Condensed per i titoli, Barlow per il testo; numeri con la virgola; niente marchi né loghi reali.

## Simulatore (`index.html`) — la pagina pubblica
- In alto: figura del ciclista che pedala (2D o 3D) e le letture principali (soglia in W/kg e W, sprint, efficienza, VO₂max, frazione).
- Sotto: i tuoi watt e la calibrazione sui file; bike fit con confronto A/B; pedalata alla soglia; consumo di O₂ → soglia (modello B); curva di potenza con la tua fatica; allenamento e potenziale; muscoli copiati da OpenSim.
- Ogni numero stimato ha accanto l'incertezza o la fonte; le stime non validate sono etichettate.
- 4 lingue (i18n.js): ogni testo nuovo in italiano va aggiunto lì.

## Teoria (`teoria*.html`)
Breve, in 6 parti; si genera con `python -I test/teoria_build.py .` (non si modifica a mano).

## Laboratorio (`lab.html`) — il "backlab"
- Per verificare dati, tabelle, ipotesi buone e scartate.
- Albero delle ipotesi (da `lab/ipotesi.json`) a sinistra, scheda del nodo a destra: stato, domanda, esito, numeri, decisione, fonti (DOI), script e dati (link a GitHub, anteprima del JSON).
- Filtri per stato (verificata, stimata, in corso, da fare, scartata, errore corretto) e ricerca; ogni nodo ha un indirizzo (`lab.html#B2`).
- Solo italiano; nessun dato degli utenti.
- Prossimo: vista "grafo causale" (stessi nodi, frecce causali) e grafici dei risultati principali (sprint-cadenza, efficienza-potenza).
