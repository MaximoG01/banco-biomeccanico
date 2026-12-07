# Metodo di lavoro (per Jean e per Claude)

Deciso con Jean il 5/12/2026: la chat è riduttiva. Il lavoro vive nei file del progetto e nella pagina **Laboratorio** (`lab.html`).

## Dove sta cosa
| File | Contenuto | Chi lo aggiorna |
|---|---|---|
| `SPECS.md` | specifiche: scopo, principi, modelli A e B, regole sui dati | Jean decide, Claude scrive |
| `OBIETTIVI.md` | tutti gli obiettivi, anche quelli non ancora fattibili | Jean |
| `ARCHITETTURA.md` | modelli, flusso dei dati, file e script | Claude, a ogni cambio di struttura |
| `TASKS.md` | cose da fare, con stato e priorità | Claude a ogni sessione; Jean riordina le priorità |
| `DESIGN.md` | pagine: simulatore, teoria, laboratorio | Claude |
| `lab/ipotesi.json` → `lab.html` | albero delle ipotesi: domanda, esito, numeri, fonti, script, dati, decisione | Claude, **a ogni esperimento** |
| `CLAUDE.md` | istruzioni per Claude Code e stato corrente (breve) | Claude, a fine sessione |

## Perché facciamo ipotesi (Jean, 5/12)
Ogni ipotesi serve a uno o più **scopi** e lo dichiara. Gli scopi sono in `lab/ipotesi.json` (`scopi`) e in cima alla pagina Laboratorio:
- **S1** Bike fit: come si comportano i muscoli quando cambia l'assetto.
- **S2** Stimare fibre e variabili fisiologiche dai dati di partenza.
- **S3** Teoria che colleghi biomeccanica e fisiologia.
- **S4** Ipotesi sulle caratteristiche del soggetto dai dati di potenza.
- **S5** Rendimento alle varie cadenze e ai vari assetti.
- **S6** Prestazione e allenamento: curva di potenza e potenziale.
- **S7** Scienza: verificare o confutare ipotesi pubblicabili.

Ogni nodo ha: `scopi` (a cosa serve), `perche` (che decisione cambia se regge o cade), `confuta` (il risultato che la confuterebbe, scritto **prima** del calcolo). Un'ipotesi senza scopo non si verifica; un'ipotesi senza criterio di confutazione non si dichiara verificata.
**Strategia**: si lavora prima sulle ipotesi che sbloccano lo scopo più importante per Jean (ordine in `TASKS.md`); la pagina Laboratorio mostra per ogni scopo quante ipotesi sono verificate, aperte, da fare o scartate, così si vede dove manca il lavoro.

## Che cosa cerchiamo: la scheda del test (Jean, 5/12: "se non sappiamo che cerchiamo, che test è?")
Prima di ogni calcolo il nodo deve dire, in quattro righe:
1. **Grandezza**: che cosa si cerca (es. la cadenza di massima potenza, NON "la cadenza ottimale" in generale).
2. **Criterio**: che cosa si massimizza o minimizza (potenza massima; consumo di O₂ minimo; sforzo muscolare minimo; scelta libera del ciclista).
3. **Dato di confronto**: lo studio o il dataset con il valore misurato e la sua incertezza.
4. **Confutazione**: lo scarto oltre il quale l'ipotesi è respinta.
Non si mescolano criteri: per esempio la coordinazione di Moco nasce dal minimo sforzo a carico moderato e non si usa per prevedere la potenza massima senza dichiararlo (errore di metodo trovato nella prova A6g).
Le cadenze "ottimali" sono almeno quattro e diverse tra loro: massima potenza (120–130 rpm), massima economia (60–80 rpm, sale con potenza e durata), minimo sforzo muscolare (~90 rpm), cadenza scelta liberamente (~80–90 rpm).

## Ciclo di ogni esperimento
1. **Domanda** scritta come nodo in `lab/ipotesi.json` (stato `da_fare` o `aperta`), con il padre giusto nell'albero.
2. **Prima di calcolare**: in una riga cosa si fa e cosa si aspetta; se c'è un criterio di successo, si scrive prima (test fissati prima).
3. **Script** in `test/`, risultati in un file `.json` accanto; i dati scaricati restano in `dati/` (fuori da git) e si leggono con `python -I`.
4. **Esito** nel nodo: `verificata`, `stimata`, `scartata` o `errore`, con i numeri e le fonti (DOI). Le ipotesi scartate **restano** nell'albero con il motivo.
5. **Decisione**: se l'esito cambia la pagina, si scrive nel nodo e si mette `"pagina": true`.
6. **Pubblicazione**: test della pagina (`test/ui_test.py`) e dei modelli; se passano si pubblica (per ora senza chiedere conferma, decisione di Jean del 2/12) e si riferisce.

## Regole scientifiche
- **Solo valori con fonte** (Jean 5/12): ogni costante ha una fonte verificata (PubMed, dataset, modello OpenSim) oppure è dichiarata come prova e non entra nel calcolo predefinito.
- **Copiare OpenSim/Moco** dove arriva; il nostro modello solo dove OpenSim non arriva.
- **Variabili nascoste** (es. % di fibre lente): sono nodi del grafo con distribuzione di popolazione, causano effetti e si stimano all'indietro dai dati; si mostrano come intervalli, mai come dati certi.
- **Una costante tarata alla volta**, verificata lasciando fuori uno studio o un ciclista; mai tarare per inseguire un dato di validazione.
- **Errori ≠ ipotesi**: gli errori si correggono e si rifà il calcolo (nodo `errore`); le ipotesi si dichiarano e si verificano con dati.
- **Dati anomali**: si segnalano e si chiede a Jean, non si scartano.
- **Grafo causale**: le frecce si scrivono dai meccanismi prima di guardare i risultati; DoWhy solo dove i dati bastano.

## Protocollo Moco (dal 3/12, invariato)
Codice Moco congelato salvo test "ritrova Clancy" (costo entro 0,01%) e controlli automatici dopo il primo blocco (`test/moco_controlli.py`). FERMA solo prima di spegnere o riavviare.

## Lancio di un test Moco (Jean, 6/12: "ogni volta che parte il test con Moco si deve illustrare obiettivo, input e riferimenti")
Si usa lo **Studio Moco** (icona sul desktop; `moco/studio_server.py`, `moco/studio.html`, motore `test/moco_studio.py`). Prima di ogni lancio:
1. scheda dell'esperimento completa (obiettivo e nodo del laboratorio, input e ipotesi del modello, riferimenti con DOI, verifiche con soglie, confutazione) — SPECS §4 "Regola di lancio Moco";
2. **Controlla** superato (verde) sull'esperimento così com'è: se si cambia qualcosa, si ricontrolla;
3. la scheda si riferisce a Jean in chat prima del lancio.

## Agenti
Claude lavora da solo nella sessione; agenti separati solo se Jean lo chiede (es. revisione del codice, ricerche bibliografiche lunghe). Ogni agente riceve il nodo del laboratorio su cui lavora e restituisce numeri e fonti da scrivere nel nodo.
