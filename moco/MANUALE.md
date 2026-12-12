# Laboratorio Moco: manuale operativo

Versione 8/12/2026. Questo manuale vale per ogni prova con Moco (OpenSim) del banco biomeccanico.
Se una regola qui sotto non è stata rispettata, la prova non conta.

## 1. A cosa serve

Vogliamo un modello che **preveda** come pedala un ciclista quando si cambia qualcosa della bici: sella, pedivella, cadenza o carico.
Lo costruiamo copiando il lavoro di Clancy 2023 (Sci Rep, doi 10.1038/s41598-023-47945-5): 16 ciclisti misurati e modelli OpenSim scalati su ciascuno.

| | Cosa si dà a Moco | Cosa calcola Moco | Stato |
|---|---|---|---|
| **Inverso** (quello di Clancy) | movimento **e** forze ai pedali misurati | solo i muscoli | rifatto: ritrova Clancy (costo +0,0004%, attivazioni r 0,999) |
| **Predittivo** (il nostro obiettivo) | modello, bici, freno, criterio | movimento, forze ai pedali **e** muscoli | non converge ancora |

Il predittivo va prima **validato** su P06 nella sua posizione misurata, con tre verifiche fissate prima del calcolo:
- **V1 angoli:** anca e ginocchio entro 5°, caviglia entro 8°;
- **V2 coppia sulla pedivella:** forma con r ≥ 0,8;
- **V3 attivazioni contro Clancy:** r mediana ≥ 0,7.

Solo dopo la validazione si fanno gli esperimenti di assetto.

## 2. Le parole che servono

**Il problema da risolvere:**
- **Modello:** scheletro con 13 segmenti, bacino e gambe. Il busto e le braccia non ci sono: il loro peso è nel bacino (47 kg). I muscoli sono 40 per gamba.
- **Pedivella e aggancio:** la pedivella l'abbiamo aggiunta noi, ricostruita dai pedali misurati (raggio 177 mm). Il piede è agganciato a un punto della pedivella, il centro del perno, e attorno a quel punto può ruotare liberamente.
- **Anello chiuso:** bacino → gamba → piede → pedale → pedivella → altro pedale → altra gamba → bacino. Nel predittivo l'anello deve chiudersi esattamente; nell'inverso di Clancy no.
- **Vincolo:** un'equazione che deve valere sempre, per esempio "il piede sta sul pedale". La forza che serve a rispettarlo si chiama **moltiplicatore**: per il pedale è la forza sul pedale, per il bacino è la forza di sella e busto.
- **Riserve:** piccole coppie "di riempimento" sulle articolazioni, come in Clancy. Devono restare piccole: se lavorano molto, il modello non riesce a fare il movimento con i muscoli.
- **Criterio J2:** quello che Moco minimizza. È lo sforzo dei muscoli (eccitazioni al quadrato, peso 2) più il carico del ginocchio (peso 0,001), come Clancy.
- **Intervalli o griglia:** in quanti pezzi si divide un giro. Con 68 intervalli c'è un punto ogni 10 ms, come Clancy; con 20, uno ogni 34 ms.

**I numeri del registro di Ipopt** (il risolutore). Ogni riga è un'**iterazione**, cioè un passo di correzione:

| Colonna | Cosa vuol dire | Valore buono |
|---|---|---|
| `objective` (costo) | quanto vale il criterio | stabile, nell'ordine di 10 per giro |
| `inf_pr` (violazione) | di quanto le equazioni non sono rispettate | deve scendere sotto 0,001 |
| `inf_du` (errore duale) | quanto la soluzione è lontana dal minimo | deve scendere sotto 0,001 |
| `lg(mu)` (barriera) | un parametro interno che deve scendere | da −3 verso −9; se risale a 0 è un brutto segno |

- **Convergita:** violazione ed errore duale sotto le soglie. Solo allora la soluzione vale qualcosa.
- **Una "r" dopo il numero dell'iterazione:** fase di recupero. Ipopt non trova la strada e cerca solo di rimettere a posto le equazioni: è un brutto segno.

## 3. Procedura operativa (da seguire ogni volta)

1. **Domanda prima del calcolo.** Ogni prova risponde a una domanda scritta. Nella scheda: obiettivo, dati usati, cosa la confuterebbe, riferimenti con DOI. Lo Studio blocca il lancio se manca qualcosa.
   - Il tipo **diagnosi** serve a prove esplorative: può essere lanciato senza una validazione precedente, ma i risultati non validano il modello e non sbloccano gli esperimenti successivi.
   - Con `calibrazione_geometrica: true` una diagnosi ammette anche una pedivella non misurata: anche in questo caso l'esito non conta mai per V1–V3.
2. **Un solo cambiamento per prova** rispetto alla base. Se ne cambiano due e il risultato cambia, non si sa quale dei due è stato. Le prove di diagnosi si chiamano `P06_diag_<cosa>`.
   - **Si parte copiando il file JSON della base** e si cambia una sola voce. Le voci che mancano nel blocco `modello` (freno, molla, bacino, partenza, sostegno) prendono i valori predefiniti, cioè la vecchia base rigida di P06_base. Errore dell'11/12 (R19, P06_geometria_175): file scritto da capo, senza quelle voci, quindi più fattori cambiati insieme.
3. **Controlla**, circa 35 minuti. Si rifà quando cambia qualcosa che Moco calcola: modello, sella, partenza, criterio, cinematica. Controlla:
   - piedi sui pedali;
   - bacino imposto;
   - violazione che scende di almeno 10 volte in 60 iterazioni;
   - **La sella reagisce come in Clancy**: con il bacino saldato (prove tipo Park, `modello.bacino = "saldato"`) la forma della sella NON si confronta con Clancy (eccezione decisa da Jean l'11/12 per P06_forze: con il bacino fermo non può averla); restano obbligatori spinta sui pedali r ≥ 0,8 e sella che non tira.
   - **Eccezioni per una sola prova** (dal 12/12): solo se le decide Jean. Nel file dell'esperimento, `"eccezioni_controlli": {"<nome esatto della voce>": "<motivo, chi, quando>"}`; la voce resta segnata come non passata, finisce in `controlli.eccezioni` e non blocca il lancio. Va aggiunta PRIMA di Controlla (cambia l'impronta dell'esperimento). Prima volta: P06_forze_b (R29).
   - **Moco non diverge** nelle stesse 60 iterazioni (dall'11/12, dopo R19): bloccante se l'errore di ottimalità sale oltre 20 volte il suo minimo, se l'obiettivo sale oltre 10 volte il minimo, o se la barriera salta e poi l'obiettivo sale (`test/moco_divergenza.py`; si può provare su qualunque registro: `python -I test/moco_divergenza.py <registro> 60`). Provata sui registri: tutte le prove fallite segnalate; PARK_a2 e la griglia grossa di P06_b1 passano. Caso al limite: il pre-controllo di P06_b1 arriva a ×18 contro 20.
   - seduto: pedali e sella come nel misurato;
   - sella lungo il giro contro Clancy (r ≥ 0,8, mai negativa);
   - tempo stimato.

   Se una voce è rossa, il lancio è bloccato.
4. **Lancia solo dallo Studio.** Lo Studio fa girare un Moco alla volta, tiene il PC sveglio e attiva la sorveglianza. **Mai calcoli lanciati a mano fuori dallo Studio** (lezione del 7–8/12: un calcolo senza sorveglianza ha girato 10 ore inutili, insieme a un altro).
   Se un processo esterno viene rilevato, il quadro mostra esperimento e sorveglianza; la curva delle iterazioni è disponibile solo quando il lancio scrive `lancia.log`.
5. **Sorveglianza automatica.** Ferma Moco, salvando la soluzione, se:
   - la violazione non si dimezza in 60 iterazioni (ristagno);
   - la barriera risale di almeno 3 ordini di grandezza per 3 iterazioni di fila;
   - il costo supera 10 volte il minimo con violazione sopra 1 (divergenza).
6. **Leggere l'esito** con la tabella del capitolo 4.
7. **Registrare sempre**, anche le prove fallite, nel registro di laboratorio (`moco/registro.json`, visibile nel quadro di comando): cosa cambia, esito, numeri, conclusione. Le conclusioni importanti vanno anche nel laboratorio online (nodo A7) e in CLAUDE.md.
8. **Sospendere e fermare:**
   - **chiudere il coperchio:** il calcolo si mette in pausa e riprende. Si può fare sempre;
   - **"Ferma a fine fase":** finisce la fase in corso e poi si ferma;
   - **"Ferma subito":** si perde la fase in corso. Solo prima di spegnere o riavviare il PC.

## 4. Dal sintomo alla causa

| Sintomo nel registro | Cosa vuol dire di solito | Cosa si fa |
|---|---|---|
| violazione che scende bene e poi si ferma tra 0,1 e 0,3, errore duale a migliaia | equazioni in conflitto, che non si possono rispettare tutte insieme | cercare il conflitto (`moco_residui.py`): quali equazioni restano violate |
| barriera che risale a 0 e ci resta | Ipopt si è perso | aspettare la sorveglianza; non rilanciare uguale |
| costo molto più alto del previsto | le riserve fanno il lavoro dei muscoli | guardare quali riserve lavorano e dove nel giro |
| forze ai pedali a ±1000 N | è il tetto di Moco: la geometria chiede forze impossibili | controllare che il piede possa davvero stare sul pedale |
| peso sui pedali invece che sulla sella | la sella costa sforzo | sella come vincolo gratuito (fatto il 7/12) |

Un calcolo rilanciato senza cambiare niente dà **esattamente** lo stesso risultato. Rilanciare uguale non serve mai.

## 5. Strumenti

I comandi si eseguono con il Python di OpenSim: `C:/Users/Massimo.Giacon/miniforge3/envs/opensim/python.exe`.

| Comando | Cosa fa |
|---|---|
| Studio Moco (icona sul desktop) | quadro di comando, esperimenti, controlli, lanci, curva in diretta |
| `test/moco_studio.py controlla <esperimento.json>` | i controlli prima del lancio |
| `test/moco_studio.py lancia <esperimento.json>` | il calcolo, fase per fase (di solito lo avvia lo Studio) |
| `test/moco_studio.py chiudi <esperimento.json>` | rende il movimento misurato coerente con la pedivella: piede esattamente sul pedale, angoli cambiati del minimo |
| `test/moco_studio.py sella <esperimento.json>` | la sella e i pedali lungo il giro, su una soluzione salvata |
| `test/moco_residui.py <modello> <soluzione>` | quali equazioni restano violate, e dove |
| `test/moco_vedi.py <modello> <soluzione>` | il ciclista in 3D (pedivella, pedali, sella indicativa) |

## 6. Dove siamo (10/12) e piano

- **Fatto:** l'inverso di Clancy è riprodotto; la posizione del pedale sotto il piede è stata controllata con i marker; i controlli e la sorveglianza Moco sono disponibili.
- **Non risolto:** il predittivo P06 non ha ancora superato V1–V3. `P06_diag_tacchetta` si è fermato alla fase grossa senza convergere; `P06_b2` ha raggiunto il limite di iterazioni senza convergere. Vedi gli esiti e i numeri nel registro.
- **Prima stima geometrica offline:** `test/moco_calibra_geometria.py` adatta i punti di applicazione della forza ai pedali e trasforma due candidati ossei con la cinematica P06. Raggi stimati 177,24 e 176,54 mm (media 176,89); 175 mm è plausibile ma non verificato. Il vertice più basso della mesh è solo un proxy delle tuberosità, non un landmark misurato: il punto medio stimato è circa 254 mm dietro e 760 mm sopra il movimento centrale. Non è una misura della sella né una geometria da inserire direttamente in Moco.
- **Prossimo:** verificare i candidati anatomici; poi implementare una calibrazione separata in cui altezza/arretramento sella e pedivella cambino davvero la geometria e si confrontino con gli angoli misurati. Confrontare 175 mm nominali con il fit cinematico, controllare identificabilità e compatibilità geometrica, fissare i parametri e solo dopo riprendere il predittivo. Il calcolo offline non avvia né modifica Moco.

## 7. Regole scientifiche

- Si copia quello che ha fonte: Clancy, OpenSim, studi con DOI. Niente valori inventati.
- I dati anomali si segnalano, non si scartano.
- Errori e ipotesi sono cose diverse: gli errori si correggono e si rifà la prova; le ipotesi si dichiarano e si verificano con i dati.
- Ogni risultato distingue ciò che è verificato, ciò che è stimato e ciò che non funziona.
