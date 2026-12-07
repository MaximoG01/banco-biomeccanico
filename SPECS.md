# Banco biomeccanico ciclista — Specifiche

Versione: 0.5 · 30/11/2026 (riscritta con Jean: due modelli accoppiati, base Moco) · Autore: Jean (con Claude)
Stato attuale online: https://maximog01.github.io/banco-biomeccanico/ (versione di riferimento). Versione v0.5 su Claude: https://claude.ai/artifact/HGoXSSpQ7K4zKyUPjvfFyz
Documento di metodo e validazione: https://claude.ai/artifact/JJKHGY3XwoQeyJe2JwgUHi (riferito alla v0.5, superato)

---

## 1. Scopo

Uno strumento per ciclisti che parte da **ciò che l'atleta conosce davvero** (FTP, potenza massima, potenza 20 e 5 min, VO₂max se nota, misure del corpo e della bici, km all'anno e alla settimana, file FIT/CSV) e restituisce:

1. **bike fit**: come risponde la sua gamba a un cambio di assetto (angoli, carichi articolari, muscoli che si caricano, costo relativo) e l'assetto più efficiente dentro limiti sicuri;
2. **valori mancanti** (VO₂max, FTP, profilo delle fibre) con il loro margine d'errore, oppure le istruzioni per misurarli;
3. **potenziale e risposta all'allenamento**: curva di potenza attesa con il suo volume e tipo di allenamento;
4. **indicazioni di allenamento** prese dalla letteratura, scelte sul suo profilo.

I parametri "nascosti" (fibre, capacità aerobica del muscolo) non interessano in sé: servono a scegliere il piano di risposta all'allenamento. Si mostrano sempre come **intervalli**.

### Non-obiettivi (per ora)
- Non è un bike fit professionale né uno strumento diagnostico.
- Non stima con precisione la composizione del muscolo di un singolo atleta.
- Non usa dati Strava ottenuti via API per addestrare modelli (vietato dai termini Strava, vedi §8).

---

## 2. Principio (assioma, deciso da Jean il 30/11/2026)

**I dati muscolari, di potenza, di attivazione e antropometrici di partenza sono quelli di OpenSim/Moco (Clancy et al. 2023) e restano fissi.** Non si costruiscono modelli congetturali da confrontare con Moco: si copia, si generalizza e si usa Moco stesso per simulare i cambi. Il vecchio modello a 8 gruppi muscolari scritto a mano è dismesso.

Il sistema è fatto di **due modelli separati che lavorano accoppiati**:

- **A. Modello biomeccanico** (base Moco): dice a che misure di bici e corpo corrisponde una certa potenza, con quali angoli, carichi e muscoli, e come cambia la risposta quando si cambia l'assetto. Serve a trovare la **massima efficienza biomeccanica** e i limiti sicuri.
- **B. Modello medsport** (fisiologia, curva di potenza, allenamento): studia la potenza dell'atleta sulle sue variabili individuali e sull'allenamento; stima i valori mancanti (VO₂max, fibre) e la risposta all'allenamento.
- **Accoppiamento:** A passa a B la variazione **relativa** di efficienza e il carico muscolare dell'assetto (mai il costo energetico assoluto di Moco, che conta solo le gambe ed è sbagliato in assoluto: 26–34% contro 19–23% reale). B lavora sui watt dell'atleta.

---

## 3. Input

Ogni input ha: definizione, come si misura, unità, se è obbligatorio, e se il modello lo può stimare quando manca.

### 3.1 Prestazione (da Garmin/Strava o test)
| Input | Definizione | Unità | Obbligatorio | Se manca |
|---|---|---|---|---|
| FTP | potenza sostenibile circa 1 h (o 95% dei 20 min, convenzione da dichiarare) | W | consigliato | stimabile da 20 min o da VO₂max, con errore dichiarato |
| Potenza massima | picco 5 s, con indicazione **seduto / in piedi** | W | consigliato | non stimabile in modo affidabile → istruzioni per un test |
| Potenza 20 min | massimo 20 min | W | opzionale | serve per stimare la FTP |
| Potenza 5 min | massimo 5 min | W | opzionale | serve per stimare VO₂max |
| VO₂max | da laboratorio o stima del dispositivo (indicare quale) | mL/kg/min | opzionale | stimabile da potenza (equazioni pubblicate, errore dichiarato) |
| Cadenza del picco | cadenza alla potenza massima | rpm | opzionale | — |

Regole dati: si escludono dalle analisi potenza-cadenza i dati senza cadenza; un dato anomalo si segnala e si chiede, non si scarta (vedi skill biomeccanica).

### 3.2 Antropometria
| Input | Come si misura | Unità |
|---|---|---|
| Altezza | in piedi, scalzo | cm |
| Massa | mattino, a digiuno | kg |
| Età | — | anni |
| Cavallo | scalzo, libro tra le gambe spinto verso l'alto, dal bordo del libro al pavimento | cm |
| Circonferenza coscia | in piedi, rilassato, a metà tra piega inguinale e bordo superiore della rotula, metro aderente | cm |
| Lunghezza coscia (opzionale) | dal grande trocantere all'interlinea articolare laterale del ginocchio | cm |
| Sesso | per le equazioni di stima | — |

### 3.3 Bici (misure standard da bike fitting)
| Input | Definizione | Unità |
|---|---|---|
| Altezza sella | dal centro del movimento centrale alla superficie della sella, lungo il tubo sella | mm |
| Arretramento sella | distanza orizzontale tra punta della sella e verticale del movimento centrale | mm |
| Pedivella | lunghezza stampata sulla pedivella | mm |
| Stack, reach | dalla tabella geometrie del telaio | mm |
| Angolo tubo sella | dalla tabella geometrie | ° |
| Attacco manubrio | lunghezza (mm) e angolo (°) | mm, ° |
| Spessori sotto l'attacco | — | mm |
| Reach e drop del manubrio | dalla scheda del manubrio | mm |
| Spessore scarpa + tacchetta + pedale | dal centro del perno pedale alla pianta del piede | mm |

### 3.4 Allenamento
Km all'anno e alla settimana (o ore), ore di altri sport, anni di pratica. Inserimento manuale o da file esportati dall'utente (FIT/CSV), elaborati nel browser.

---

## 4. Modello A — biomeccanico (ordine di lavoro vincolante)

| Passo | Cosa | Come | Stato |
|---|---|---|---|
| A1 | **Libreria Moco** | i 16 ciclisti di Clancy, valori fissi per grado: potenza al pedale, potenza e attivazione dei 40 muscoli, angoli, momenti, caratteristiche (`test/libreria-opensim.json`) | ✅ 30/11 |
| A2 | **Modello importato** | modelli OpenSim scalati dei 16 + script Moco originali (MocoInverse J2, muscoli DeGroote-Fregly) | ✅ disponibili |
| A3 | **Bici di ogni caso** | Clancy ha impostato la bici con una formula da altezza, cavallo e piede (non erano le loro bici): altezza e arretramento della sella, pedivella e busto si ricostruiscono dai marker, in mm come §3.3 | da fare |
| A4 | **Esperimenti virtuali** | per ogni ciclista, Moco ricalcola muscoli, attivazioni e carichi articolari con un assetto cambiato (sella ±, arretramento ±, pedivella ±), anche fuori dall'intervallo dei 16. Il cambio lo decidiamo noi: l'effetto è causale per costruzione dentro il modello. **Prima una prova pilota: 1 ciclista, 3 altezze di sella;** si prosegue solo se Moco converge e i versi tornano con la letteratura | pilota da fare |
| A5 | **Validazione su studi sperimentali** | confronto dei versi e delle grandezze con studi reali sulla sella: EMG e costo energetico a più altezze (Università del Queensland, Bing et al. 2024), cinematica con più arretramenti (Valencia) | da fare |
| A6 | **Modello generalizzato** | per ogni muscolo e grado: risposta = f(carico, cadenza, assetto, misure del corpo), costruito sui 16 reali + esperimenti virtuali; intervalli da bootstrap/MCMC gerarchico (variabilità tra ciclisti). Verifica "lascia fuori un ciclista" | prima versione sui soli 16 (`test/generalizza.py`) |
| A7 | **Bike fit** | per le misure dell'utente: risposta al cambio di assetto e assetto più efficiente dentro i limiti articolari | da fare |

### Regola di lancio Moco (Jean, 6/12/2026, vincolante)
Ogni volta che parte un test con Moco, **prima** si illustra la scheda del test (nel file dell'esperimento `moco/esperimenti/<nome>.json`, mostrata dallo Studio Moco e riferita a Jean in chat):
1. **Obiettivo**: la domanda e il nodo del laboratorio a cui risponde; che cosa confuterebbe l'ipotesi.
2. **Input**: dati misurati usati (ciclista, bici, cadenza, potenza), ipotesi del modello (tendini, curve dei muscoli, bacino, ergometro, aggancio alla tacchetta, riserve e sostegno del bacino) e criterio (pesi della funzione).
3. **Riferimenti**: fonti con DOI dei dati, dei parametri e degli studi di confronto.
4. **Verifiche** con le soglie fissate prima del calcolo.
5. **Controlli superati** (piedi sui pedali, bacino imposto, partenza, tempo stimato).
Lo Studio Moco blocca il lancio se la scheda è incompleta, se i controlli non sono superati o se l'esperimento è cambiato dopo i controlli. Motivo: il 6/12 un lancio è partito con un'impostazione sbagliata (bacino libero, poi inclinazione del bacino a −90°, poi bacino senza sostegno) senza che obiettivo e input fossero stati dichiarati e controllati.

Note di metodo:
- **Bootstrap e MCMC non aumentano i casi**: misurano l'incertezza e la variabilità tra ciclisti. I casi si aumentano solo con esperimenti virtuali Moco (fisica del muscolo) o con dati veri in più.
- **Fuori dall'intervallo dei 16** la risposta di Moco è una stima fatta con la fisica del muscolo, non un dato misurato: si dichiara come tale e si confronta con A5.
- **DoWhy** non serve sugli esperimenti virtuali (il cambio è assegnato); serve sui dati osservazionali (popolazione, dati dell'utente). Prova fatta sui 16 reali: `test/assetto_dowhy.py` (effetti deboli: assetti dei 16 troppo simili).
- Attese realistiche: le differenze in watt o in efficienza tra assetti saranno piccole (pochi %) e incerte; il guadagno principale del bike fit è nei carichi articolari e nei sovraccarichi evitati.

---

## 5. Modello B — medsport (dopo il modello A)

| Parte | Cosa | Dati | Stato |
|---|---|---|---|
| B1 | Stima dei valori mancanti: FTP da 20 min, VO₂max da 5 min e FTP, profilo delle fibre dallo sprint (seduto/in piedi) | oggi equazioni pubblicate (ACSM, Coggan); da rifare su dati veri di test incrementali (Zenodo, Trinity College Dublin, 285 test in bici, da verificare) | prima versione nella pagina |
| B2 | Curva di potenza 1 s – 60 min sulle variabili individuali | GoldenCheetah OpenData (372 ciclisti per i percentili) | fatta |
| B3 | Curva di allenamento legata alla curva di potenza: volume e tipo di allenamento → curva attesa | GoldenCheetah (802 anni-atleta); grafo causale e DoWhy qui (dati osservazionali) | volume fatto; intensità debole; mancano le donne |
| B4 | Piano di risposta individuale e metodo di allenamento consigliato | letteratura (meta-analisi su distribuzione dell'intensità ecc.), scelta sul profilo dell'atleta | da fare |
| B5 | Accoppiamento con A: l'efficienza relativa dell'assetto modifica i watt attesi | uscita di A4/A6 | da fare |

Metodo di stima: ML o modelli statistici scelti sul confronto fuori campione; ogni stima con intervallo.

Tutti i calcoli sui dati dell'utente avvengono **nel browser**: nessun dato personale viene inviato a un server.

---

## 6. Validazione e criteri di accettazione

1. **Parametri con fonte**: ogni numero ha una fonte o l'etichetta "stimato".
2. **Modello A**: verifica "lascia fuori un ciclista" sulla libreria Moco; versi e grandezze degli esperimenti virtuali contro gli studi sperimentali sulla sella (A5).
3. **Modello B**: verifica fuori campione su GoldenCheetah e sui dataset di test incrementali.
4. **Test di Jean** (regola fissata prima di guardare il risultato), con le sue misure (174 cm, cavallo 82,5, 73 kg, 38 anni, coscia 58 cm): entro **±10%** dello sprint seduto stimato da quello in piedi (1356 W del 13/07/2026, meno 3–7%) e della potenza di 1 ora (273 W, 16/05/2026).
5. **Identificabilità**: si dichiara per ogni parametro interno se è stimabile, e con che intervallo.
6. **Test automatici** dell'interfaccia (`test/ui_test.py`, oggi 57 controlli) a ogni rilascio.

---

## 7. Stato: sicuro / stimato / mancante (30/11/2026)

| Sicuro e testato | Stimato | Mancante |
|---|---|---|
| Libreria Moco dei 16 (somma dei muscoli = pedale entro pochi W); potenza per grado = muscoli + scambio della gamba (forma r 0,99, errore 11% fuori campione); pagina, lingue, file FIT/CSV, curva di potenza, volume ↔ curva | Generalizzazione sui 16 (il carico spiega quasi tutto; le caratteristiche aggiungono poco); FTP e VO₂max dai watt (±10%); fibre come intervalli; efficienza lorda e soglia (vecchio modello, ancora nella pagina) | Bici dei 16 in mm (A3), esperimenti virtuali Moco (A4), validazione sulla sella (A5), bike fit nuovo (A7), modello B su dati veri di laboratorio, tipo di allenamento, donne |

Nella pagina, finché A non è pronto: muscoli, forza al pedale e potenza per grado vengono dalla copia di OpenSim; i watt del bike fit e la soglia vengono ancora dal vecchio modello, etichettati "stima del modello, non validata".

---

## 8. Vincoli esterni

- **Strava API**: dall'11/11/2024 i dati possono essere mostrati solo all'utente stesso ed è vietato usarli per addestrare modelli di IA/ML; a giugno 2026 nuove restrizioni sulle piattaforme intermediarie. → Il modello del potenziale va addestrato su dati aperti (GoldenCheetah OpenData), non su dati Strava.
- **Garmin**: programma sviluppatori con approvazione (da verificare condizioni).
- **Alternativa senza API**: l'utente carica i propri file esportati (FIT/CSV), elaborati nel browser.
- **Dati sanitari (GDPR art. 9)**: VO₂max, frequenza cardiaca e peso sono dati relativi alla salute. Finché tutto resta nel browser non si conservano dati; con account e server servono consenso esplicito, valutazione d'impatto, cifratura.

### Fonti di dati
| Dove | Cosa | Per |
|---|---|---|
| Clancy et al. 2023 (SimTK cycling_sim, Dryad) | 16 ciclisti: modelli OpenSim, Moco, pedali, marker; 6 ciclisti a più cadenze e carichi | A1–A4 |
| Università del Queensland, Riveros-Matthey et al. 2024 (UQ eSpace, DOI 10.48610/6413ffe) | EMG e consumo energetico a più altezze di sella e cadenze (MATLAB). Accesso "aperto" ma il server blocca lo scaricamento automatico (403): da scaricare a mano dal browser | A5 |
| Bing et al. 2024 (BioMed Eng OnLine) | 5 altezze di sella con EMG; dati da chiedere agli autori | A5 |
| Valencia, Encarnación-Martínez et al. 2025 (Mendeley Data, DOI 10.17632/tvnwnzy8vm.1, CC BY 4.0) | **scaricato** in `dati/valencia-arretramento/`: 192 righe = 32 ciclisti × 3 arretramenti (codici 0/1/2) × 2 intensità; massimi/minimi e fasi di ginocchio, anca, caviglia, inclinazione del bacino, cadenza. Senza misure del corpo né mm dell'arretramento (vanno presi dall'articolo) | A5 |
| Zenodo, Trinity College Dublin 2024 (record 10841412, CC BY 4.0) | **scaricato** in `dati/zenodo-tcd/`: 835 test incrementali, 285 in bici (ergometro). Per ciascuno: sesso, data di nascita, altezza, peso, pliche, massa magra, Hb/Hct; gradini di potenza con FC, VO₂, lattato; VO₂max, carico alla soglia del lattato e a 2 mmol. Niente potenze su strada (5 o 20 min) | B1 |
| GoldenCheetah OpenData | curve di potenza e volume di migliaia di ciclisti | B2–B3 |
| INEFC Barcellona | dati di laboratorio (da contattare) | A5, B1 |

---

## 9. Roadmap

| Fase | Contenuto |
|---|---|
| 1 | ✅ Pagina, ingressi, lingue, file FIT/CSV, curva di potenza, volume ↔ curva, libreria Moco |
| 2 | Modello A: A3 → pilota A4 → A4 completo → A5 → A6 → A7 |
| 3 | Modello B: B1 su dati veri, B3 con intensità e DoWhy, B4, accoppiamento B5 |
| 4 | Account, server, integrazioni ufficiali, conformità GDPR (richiede team) |

---

## 10. Registro decisioni

- 25/11/2026: input da diametro coscia (non fibra); VO₂max come limite centrale; niente marchi o livree reali.
- 26/11/2026: metodo in 4 passi (fonti, sensibilità, validazione, identificabilità) prima di DoWhy; regole dati Strava; sprint di riferimento 1356 W in piedi.
- 28/11/2026: inversione della direzione (dati noti → parametri interni come intervalli); bike fit su misure standard; obiettivi a 4 output (vedi OBIETTIVI.md).
- 28/11/2026 (v0.5): geometria da misure di bike fit (geomFit); bike fit suggerito su griglia sella × arretramento; calibrazione sui dati dell'atleta. Fonte ginocchio dinamico: Swart e Holliday 2019 (Curr Sports Med Rep, doi 10.1249/JSR.0000000000000665).
- 28/11/2026 (unione): la versione GitHub con il 3D diventa quella di riferimento; la v0.5 resta in archivio-v05/.
- 29/11/2026: lingue IT/ES/EN/CA anche per la teoria; pannello "Allenamento e potenziale"; stime di VO₂max (5 min) e FTP (20 min); numeri con la virgola in tutte le lingue.
- 30/11/2026: si copia OpenSim/Moco (Clancy 2023); il modello muscolare a 8 gruppi scritto a mano è dismesso; libreria dei 16 con valori fissi; potenza per grado = muscoli + scambio della gamba.
- 30/11/2026 (sera, riscrittura con Jean): due modelli separati e accoppiati (A biomeccanico su base Moco, B medsport); i casi si aumentano con esperimenti virtuali Moco, non con ciclisti artificiali da bootstrap/MCMC; DoWhy sui dati osservazionali; prima del lavoro completo una prova pilota Moco (1 ciclista, 3 altezze di sella).
