# Banco biomeccanico ciclista: istruzioni e stato per Claude Code

Questo file sostituisce la memoria della chat di claude.ai, che Claude Code in VS Code non vede.
Aggiornalo alla fine di ogni sessione di lavoro, sezione "Stato", così si può riprendere da qualsiasi parte.

## Chi e come
- Utente: Jean, anestesista (fisiologia nota; i termini di ingegneria e informatica vanno spiegati in parole semplici).
- Lingua: italiano.
- Ogni parte tecnica ha un riassunto per non tecnici.
- Non inserire cose non sicure: dichiarare limiti ed errori, e distinguere ciò che è sicuro e testato da ciò che è stimato.
- Errori: riconoscerli subito, senza troppe spiegazioni.

## Regole sui dati (decise da Jean)
- Strava: escludere SOLO le uscite indoor (VirtualRide/Zwift) di marzo–maggio 2021. Nessun altro dato si esclude senza chiederlo a Jean.
- Un dato che sembra anomalo si segnala e si chiede, non si scarta.
- Nelle analisi potenza-cadenza si escludono i dati senza cadenza. Il 1375 W del 28/05/2021 è vero ma senza cadenza, quindi escluso. Sprint di riferimento: 1356 W del 13/07/2026 (in piedi, partenza quasi da fermo, picco 1412 W a 99–109 rpm).
- I suoi sprint da ~1350 W sono in piedi: non confrontarli con lo sprint da seduto del modello senza dirlo. Negli studi in piedi si fa il 3–7% in più.
- Altri dati di Jean: ora 274 W (16/05/2026), FTP circa 273 W. Misure (29/11/2026): altezza 174 cm, cavallo 82,5 cm, massa 73 kg, età 38 anni, circonferenza coscia 58 cm. VO2max 62,6 accettato da Jean (29/11/2026): viene dalla calibrazione sulla sua FTP (fibre 40%, capacità aerobica 4,5%), quindi non è una misura indipendente e non vale come prova della soglia.
- Riferimento per muscoli e correzioni del modello: sempre OpenSim e lo studio di Clancy 2023 (EMG e cinematica) — deciso da Jean il 29/11/2026.
- **Regola (Jean, 29/11/2026): i dati di OpenSim/Moco si COPIANO nel banco (gradi, attivazioni, quote di lavoro), non si usano per "vedere se il nostro modello congetturale ci assomiglia".** Il nostro modello resta solo dove OpenSim non arriva (fisiologia della soglia, sprint, angoli della bici dell'utente) e per gli esperimenti DoWhy sui cambi di bici.
- Licenza Strava API (dall'11/11/2024): i dati si mostrano solo all'utente stesso; vietato usarli per addestrare modelli di IA/ML. I modelli di popolazione si addestrano su GoldenCheetah OpenData.
- Dati sanitari (GDPR art. 9): finché i calcoli restano nel browser non si conserva nulla.
- Niente marchi, livree o loghi reali: solo loghi caricati dall'utente. (Le geometrie pubblicate dei telai, es. Canyon, sono dati tecnici, non loghi.)
- Si pubblica (push su GitHub) solo quando Jean lo dice.

## Metodo (ordine concordato)
1. Parametri con fonte.
2. Sensibilità.
3. Confronto con dati reali.
4. Identificabilità.
5. Solo dopo: grafo causale e DoWhy, su dati di popolazione.

Prima di ogni passo dire in una riga cosa si fa; alla fine dire cosa è sicuro, cosa è stimato e cosa non funziona.

## File (dal 28/11/2026 la versione di riferimento è quella GitHub)
- `index.html`: pagina completa, contiene il nucleo di calcolo `const MODEL = (() => {…})()` (usato anche dai test in Node tramite `test/load-model.js`). Si modifica direttamente: non c'è più un passo di costruzione.
- `bike3d.js`: ciclista e bici in 3D (Three.js 0.160 da jsDelivr).
- `teoria.html`: teoria, metodo, validazione, bibliografia in italiano; `teoria-en.html`, `teoria-es.html`, `teoria-ca.html` le traduzioni (stessa struttura, stessi id). Se cambi la teoria italiana, aggiorna anche le tre traduzioni.
- `i18n.js`: lingue IT/ES/EN/CA della pagina principale. Dizionario di frasi e di modelli con numeri ({}), applicato anche ai testi creati dopo dai calcoli (MutationObserver). Un testo nuovo in italiano va aggiunto qui, altrimenti resta in italiano. Il link "Teoria e modello" punta a teoria-{lingua}.html. Lingua salvata in localStorage `bio-lang`, altrimenti quella del browser.
- `test/`: test del modello in Node (profili-pro, taratura, sprint-validazione, bikefit-ottimo, allena, …), analisi Python (DoWhy, GoldenCheetah, OpenSim), e `test/ui_test.py`: test Playwright della pagina (desktop, telefono, teoria nelle 4 lingue). `test/gc_volume.py`: volume di allenamento e curva di potenza da GoldenCheetah. Per lanciarlo: `python -m http.server 8765 --bind 127.0.0.1` nella cartella del progetto, poi `.venv/Scripts/python test/ui_test.py` (Chrome in `C:/Program Files/Google/Chrome/Application/chrome.exe`, oppure passare il percorso come secondo argomento).
- `archivio-v05/`: la v0.5 costruita nella chat di claude.ai (`template.html`, `model.js`, `fulltest2.py`), conservata solo come riferimento. Il suo modello è più vecchio: le sue funzioni utili sono state portate in `index.html`.
- `SPECS.md`, `OBIETTIVI.md`: specifiche e obiettivi.
- Sito: https://maximog01.github.io/banco-biomeccanico/ (GitHub `MaximoG01/banco-biomeccanico`, Pages da `main`).
- Versione su Claude (privata, v0.5, con archivio atleti condiviso): https://claude.ai/artifact/HGoXSSpQ7K4zKyUPjvfFyz — NON aggiornata con il modello attuale.
- Documento "Metodo e validazione": https://claude.ai/artifact/JJKHGY3XwoQeyJe2JwgUHi (riferito alla v0.5).
- Su GitHub Pages `claude.use('db')` non esiste: gli atleti si salvano in localStorage, nel codice `cfg1-…` e in file JSON/CSV.

## DECISIONE 30/11/2026: nuovo modello muscolare costruito da OpenSim (vedi SPECS §2bis)
- Il modello muscolare a 8 gruppi scritto a mano ("il nostro modello") NON è più la base: presupposti sbagliati (forze massime fino a 2,5 volte, bracci di leva, ripartizione del lavoro). Jean l'aveva detto più volte: si COPIA OpenSim, si ALLENA su OpenSim + potenziometri, poi si TESTA. Non confrontare più il vecchio modello con OpenSim per "vedere se assomiglia".
- Ordine: 1) copiare i 40 muscoli per gamba del modello di Clancy (parametri e bracci di leva dai modelli scalati dei 16 ciclisti); 2) allenare con MCMC gerarchico sui casi individuali OpenSim e sulle forze/potenze dei pedali, conservando la variabilità tra ciclisti; 3) testare su P12–P16 (bootstrap) e sui dati di Jean; 4) poi fisiologia e DoWhy.
- **Nuovo modello, stato 30/11/2026:**
  - Passo 1 FATTO: `test/os_muscoli.py` (OpenSim, 16 ciclisti, griglia di angoli) → `test/muscoli_polinomi.py` → `test/muscoli-opensim.json` (40 muscoli: F0, l0, tendine, pennazione, vmax; lunghezza come polinomio degli angoli, bracci = derivata; errore dei bracci in pedalata 0,3–4,2 mm). Nei modelli di Clancy la forza massima è uguale per tutti i 16 (non scalata).
  - Bacino (`test/bacino.py`): lo scarto anca banco/OpenSim è l'inclinazione individuale del bacino (r 0,83 con quella di Moco), NON prevedibile da busto, tubo sella o sella (errore ±12,7° comunque): va trattato come variabilità individuale (media 29°).
  - Passo 2b FATTO: `test/nuovo_modello.py` (40 muscoli copiati, curve DeGroote-Fregly, tendine rigido, ripartizione statica min Σ w·a² con i momenti di OpenSim; risolutore veloce verificato contro quello esatto: differenza 0,002). Senza allenamento sui 16: momenti riprodotti (residuo 0,002), quote di lavoro entro ~4 punti (vecchio modello ~10), vasti 36 contro 24.
  - Passo 2c (`test/nuovo_mcmc.py`, `test/nuovo_mcmc_analisi.py`, 3 catene × 2000): verifica P12–P16 forma r 0,62 → 0,72, quote 4,1 → 2,4 punti (bootstrap −1,7, IC −2,7…−0,9), MA R-hat 1,12–1,72 (non converge) e costi estremi: i costi NON sono identificabili. Non adottato.
  - **Modello come lo intende Jean (FATTO, 30/11):** potenza a ogni grado della pedivella = Σ potenza dei 40 muscoli di OpenSim (forza × velocità di accorciamento = forza × Σ braccio × velocità articolare; tendini e attivazioni già dentro le forze di Moco) + scambio di energia della gamba (peso e slancio, regressione per grado su massa·ω e massa·ω²). `test/potenza_per_grado.py` → `test/potenza-per-grado.json`. Verifica: media muscoli = media pedale entro pochi W su tutti i 16; "lascia fuori uno" sulla potenza al pedale grado per grado: forma r 0,99 (solo muscoli 0,79), errore 11%. Nella pagina: grafico "Potenza lungo il giro: muscoli, gamba e pedale" (`OSP`, `drawPow`), alla soglia dell'utente (coppia per gamba estrapolata oltre 9,8 N·m). Test pagina 57/57.
  - **Bike fit, passo 1 (30/11):** `test/os_posizioni.py` (OpenSim: centri articolari e baricentri nel tempo) + `test/dinamica_inversa.py`: dinamica inversa dalla forza misurata con le posizioni di OpenSim = momenti dei muscoli di OpenSim (caviglia r 0,99 err 8%, ginocchio 0,98 err 21%, anca 0,86 err 45%; ampiezze ≈ 1). Con la geometria del banco (`test/geo-export.js`, `test/dinamica_inversa_banco.py`) solo la caviglia torna (r 0,97); ginocchio e anca no (r 0,89 e 0,62, segno invertito in alcuni ciclisti). `test/posizioni_confronto.py`: rapporto femore/tibia di OpenSim 1,21 ± 0,05 (banco dai marker ~1,10) → con 1,21 lo scarto medio del ginocchio scende da 4,1 a 1,3 cm, ma i momenti non migliorano: la causa è la traiettoria lungo il giro (bacino che si muove, pochi cm vicino alla linea della forza), non la forza (prova: posizioni OpenSim + forza ricostruita → forma giusta). Proposta: copiare anche i momenti per grado da OpenSim con la loro dipendenza dalle misure della bici (verifica lascia fuori uno).
  - **Come lavorano le articolazioni** (`test/articolazioni.py` → `test/articolazioni.json`, OpenSim, 16 ciclisti; indicazione di Jean): ginocchio "walker knee" = il centro si sposta ~2 cm da 0° a 130° (−12 mm avanti, −19 mm verticale nel sistema del femore, uguale nei 16 entro pochi mm); rotula/leva del tendine già dentro i bracci dei muscoli copiati (vasti 12–60 mm); bacino in movimento sulla sella (avanti-indietro 8–24 mm, su-giù 8–19 mm, inclinazione laterale 3–21°, rotazione 6–26°), anca 3D (adduzione 8–21° di escursione). Prossimo: centro del ginocchio mobile e movimento medio dell'anca copiati nella geometria del banco, poi di nuovo la dinamica inversa (lascia fuori uno).
  - Prossimo: copiare da Moco tendini elastici (23 muscoli) e dinamica di attivazione, ricontrollare su P12–P16; poi eventuale MCMC con priori centrate su costi uguali (criterio di Moco) e catene più lunghe.
- Fatto finora per il punto 2 con il vecchio modello (solo come prova, non adottato): `test/so_mcmc.py` (verifica P12–P16: forma r 0,43 → 0,61, quote 9,9 → 6,0 punti, ma costi estremi che compensano le forze sbagliate, gluteo peggiore, una sola catena).

## Modello (versione GitHub, novembre 2026) — il modello muscolare qui descritto è da sostituire
- **Geometria**: gamba e piede rigido, 72 posizioni della pedivella.
  - Sella dalle misure di bike fit in mm: altezza lungo il tubo sella dal centro del movimento centrale, arretramento della punta, angolo del tubo sella del telaio; ossa ischiatiche 150 mm dietro la punta (stima dichiarata, presa dalla v0.5). Il centro dell'anca è 0,033 × altezza sopra l'appoggio.
  - Piede: suola media 27° punta in giù, ±21° lungo il giro (marker di calcagno e 1° metatarso, 16 ciclisti di Clancy 2023); il tallone sale di 1,3° ogni 10 rpm (Moco).
  - Bici reale: stack, reach, sterzo, spessori, attacco, reach e drop del manubrio, mani (leve, presa bassa, parte alta) → inclinazione del busto (busto 0,288 × H, braccio con gomito a 20°, Winter).
- **Muscoli di Hill**: 8 gruppi; tendine elastico con passo implicito; controllo a sforzo minimo (come Moco J1) con peso e inerzia delle gambe; fibre lente per muscolo (Johnson 1973, come nel modello OpenSim di Clancy); vmax 5/15 lunghezze/s (10 per una fibra mista, come OpenSim). Età: forza −0,15%/anno (la perdita di muscolo è già nella coscia), velocità −0,4%/anno.
- **Soglia** = VO2max × massa × 20,9 × efficienza lorda × frazione sostenibile (mitocondri, fibre lente, reclutamento delle veloci); riserva periferica di O2 ×2. Cinque costanti tarate su 13 obiettivi: 5 profili su 5 nel range.
- **Sprint**: potenza massima sul giro a 100–130 rpm; validato su Martin 1997/2001, Dorel 2005, Gardner 2007 (cadenza ottimale entro pochi rpm, coppia massima 268 contro 266 N·m).
- **Curva di potenza** 1 s – 60 min: modello omni-dominio (Puchowicz 2020), percentili di 372 ciclisti GoldenCheetah; W′ dalla popolazione (poco prevedibile, R² 0,12).
- **Validazione su Clancy 2023**: coppia sul pedale nei 5 ciclisti di test errore 20%, forma r 0,98–0,99, ginocchio 3,2° RMS; DoWhy sulla cadenza: 5 muscoli su 8 nel verso giusto.
- **Bike fit**: "Trova l'assetto più efficiente" cerca altezza sella e arretramento (mm), pedivella e tacchetta entro i limiti (ginocchio in basso 30–40°, in alto ≤122°, anca ≥45°, caviglia 15–35°, ginocchio sul pedale ±2 cm, pedivella 19–21% della gamba) e ricalcola attacco e spessori per mantenere il busto. Più pulsante "Sella da formula LeMond" e guida alle misure.
- **FTP nota** (campo "La tua FTP" nella pagina): il VO₂max si ricava dalla FTP (SPECS §2) e si ricalcola solo se cambiano FTP, corpo, fisiologia o cadenza, non la bici; con FTP 0 la soglia si stima dal VO₂max.
- **File** ("Carica i tuoi file"): FIT (anche .gz), CSV secondo per secondo, activities.csv di Strava, letti nel browser → curva personale (1 s–60 min), valori per la calibrazione, volume (solo se ≥ 4 settimane); picchi oltre 2500 W segnalati, non scartati. Km anche al mese e all'anno.
- **Allenamento e potenziale** (GoldenCheetah, 802 anni-atleta di 307 uomini): percentile della propria curva al proprio volume (ore o km/settimana, 25 km/h) e valore atteso con più ore dentro lo stesso ciclista: raddoppiando le ore 20 min +0,33 W/kg (0,26–0,41), 5 min +0,41, 1 min +0,55, 5 s +0,73. È un'associazione, non un esperimento.
- **Calibrazione sui dati dell'atleta** ("I tuoi dati"): se mancano, FTP = 0,905 × migliori 20 min (0,86–0,95) e VO₂max = 10,8 × W/kg dei 5 min + 7 (ACSM, ±10%); fibre lente dallo sprint (da seduto del modello entro ±5%; sprint in piedi ÷ 1,03–1,07); con VO2max misurato i mitocondri dalla soglia (±5%); senza, il VO2max necessario per mitocondri 4,5/6/7,5/9% (non separabili); se la soglia non si raggiunge lo dice. Si mostrano sempre intervalli.
  - Sprint dichiarato: in piedi (÷ 1,03–1,07), da seduto, "non so" (÷ 1,00–1,07); si mostrano anche le fibre dell'altro caso. Fibre lente come intervallo + profilo indicativo (veloce < 40%, mista 40–60%, endurance > 60%, o "tra" due). Con VO₂max noto il risultato principale è la frazione sostenibile del VO₂max (soglia ÷ potenza al VO₂max); "capacità aerobica del muscolo" (ex densità mitocondriale, chiave `mito`) è l'indice che riassume mitocondri, capillari, lattato, calcolato su tutte le fibre compatibili. Deciso con Jean il 29/11/2026.
  - Lo sprint del modello è sempre da seduto: in pagina si scrive "da seduto" con la stima in piedi (×1,03–1,07).

## Stato (29/11/2026, notte): copia di OpenSim
- **OpenSim 4.6 installato** (Miniforge in `C:\Users\Massimo.Giacon\miniforge3`, ambiente conda `opensim`: `C:/Users/Massimo.Giacon/miniforge3/envs/opensim/python.exe`). Dati di Clancy nella cartella del progetto (zip ignorati da git): `P01-08.zip`, `P09-16.zip` (esperimenti), `SimulationData.zip` (Moco 6 ciclisti × cadenze × carichi, con probe metaboliche), `ExampleResultsAndCode.zip` (Moco dei 16 ciclisti, script originali; Moco usa muscoli DeGroote-Fregly, curva attiva ×1,5).
- `test/opensim16.py` (Python di OpenSim): per i 16 ciclisti, 80 muscoli, istante per istante forza del tendine, velocità, potenza, bracci di leva. **Verifica: potenza dei muscoli / potenza ai pedali (due gambe, stessa finestra, `test/potenza_finestra.py`) = mediana 1,02 (0,93–1,20).**
- Dalla copia: quota del lavoro positivo (gamba destra, 16 ciclisti) vasti 24%, retto femorale 13%, gluteo 12%, ileopsoas 11%, ischiocrurali 7% + capo breve 3%, sartorio 8%, gastrocnemio 7%, adduttori 4%, soleo 3%, tibiale 3%. Il nostro modello aveva vasti 55%, ileopsoas 3%: bracci di leva sbagliati (ileopsoas 25 mm contro 37 di OpenSim, vasti quasi fissi contro 12–60 mm) e direzione della forza scelta dal modello invece che data.
- `test/bracci_opensim.py` → `test/bracci-opensim.json` (parabole dei bracci da OpenSim; con questi i profili restano 4/5, quote quasi invariate). `test/momenti_opensim.py` (momenti articolari).
- **Nella pagina** (`test/copia_opensim.py` → `test/copia-opensim.json`, inserito come `OSC` in index.html): mappa "Quando si accendono i muscoli", tabella dei muscoli e colori dei muscoli in 2D e 3D vengono dalla copia di OpenSim (12 righe: anche sartorio, adduttori, gluteo medio, bicipite capo breve), attivazione = a + b · coppia per gamba alla soglia. Media dei 16: fuori campione la forma regge per ileopsoas (r 0,93) e gastrocnemio (0,87), poco per vasti (0,37) e tibiale (0,59) — variabilità tra ciclisti di OpenSim stesso.
- Non riuscito: efficienza da Moco (le prove a cadenze diverse non hanno i carichi esterni; il costo metabolico di Moco conta solo le gambe: 26–34% contro 19–23% reale). L'efficienza resta tarata sui dati fisiologici.
- Pagina: campi in alto ("I tuoi watt e il tuo allenamento"), stima automatica di VO2max, fibre, capacità aerobica; pubblicata (78650de).
- **Copia individuale** (`test/variabilita_opensim.py`, verifica "lascia fuori uno" sui 16): solo 2 variabilità spiegate — gluteo ← angolo del ginocchio in basso (errore 51 → 40%), ischiocrurali ← anca media (71 → 57%); gli altri muscoli restano la media. Nella pagina con la sella e il busto dell'utente, limitati all'intervallo dei 16.
- **Forza sul pedale e coppia** nella pagina: misurate (Clancy, 16 ciclisti), per grado forza = parte fissa (peso della gamba) + parte ∝ coppia per gamba (regressione); alla soglia predefinita la coppia per gamba (≈12,6 N·m) supera il massimo dei 16 (9,8): estrapolata.
- **Decisioni di Jean (29/11)**: modello muscolare sospeso dove si sovrappone a Moco; il bike fit tiene i watt ma etichettati "stima del modello, non validata"; l'efficienza lorda resta quella del nostro modello (tarata sui profili).
- **Gemelli digitali** (`test/gemelli.js`, `test/confronto_gemelli.py`): con le misure di ogni ciclista, angoli ok (ginocchio 4,8°, forma di anca e caviglia giusta; scarto dell'anca 12–66° = inclinazione individuale del bacino, che il banco non conosce); attivazioni r 0,41–0,71; quote di lavoro sbagliate (vasti 57% contro 30%). Causa: i momenti articolari che il nostro modello ricava dalla forza sul pedale (anca con forma sbagliata, ampiezze 3–6×); NON è la direzione della forza né il peso della gamba. Prossimo passo se si riprende il modello: dinamica inversa ufficiale di OpenSim per trovare l'errore.
- Il ripristino ("Valori iniziali") annulla le stime automatiche in corso; test della pagina con attesa massima 90 s (57/57).

## Stato (29/11/2026, sera)
- **Test fissato prima con le misure di Jean** (`test/jean-test.js`, resto predefinito): sprint da seduto 1141 W contro 1267–1317 attesi (−10,0%, al limite: passa); soglia 238 W contro 273 (−12,9%: fuori) perché il VO2max predefinito è 50; con VO2max 55–62 rientra. Calibrazione: fibre lente 20–40% (in piedi); il quadro coerente è fibre ~40% e VO2max ~56–63 (con fibre 20% servirebbe VO2max 77–90 e frazione 61–72%). Serve un VO2max misurato.
- **Tipo di allenamento** (`test/gc_intensita.py`, 532 anni-atleta): con le sole CP aggiornate, il tempo sopra soglia (L5+) non ha effetto robusto sui 20 min (−0,05 W/kg per +10 punti); L4 +0,14 (0,01–0,32), debole. Robusto solo il volume.
- **DoWhy sul potenziale** (`test/gc_dowhy.py`): raddoppio ore +0,42 W/kg sui 20 min dentro lo stesso ciclista; regge a placebo, causa casuale, sottocampione; un confondente nascosto di 0,2 DS lo annulla (0,1 → +0,21).
- **Muscoli in più** (`test/muscoli-extra.js`, bicipite capo breve + grande adduttore): vasti 55 → 48%, sprint più vicino agli studi (scarto medio 1,6 → 0,75 DS) ma Tmax 301 contro 266, coppia Clancy nel test 20 → 24% e fasi peggiori: NON adottati.
- **Fasi muscolari riviste con Jean**: ischiocrurali, gluteo, tibiale e retto femorale vanno "come OpenSim" (il modello è in ritardo di 30–90°); in risalita "tira un poco" (i pedali di Clancy, a 111 W medi, danno −16 N·m). Ritaratura dei pesi di sforzo (`node test/allena.js 300`): test coppia 20 → 14%, fasi r medio 0,52 → 0,61, vasti 31% (OpenSim 32%), MA soglia −20% (profili tutti bassi) e ischiocrurali 0% del lavoro: NON adottata. Prossimo passo: ritarare insieme pesi muscolari e le 5 costanti della soglia, con la quota di lavoro per muscolo di OpenSim nell'obiettivo.

- **Fasi di OpenSim nel modello** (opzione `K.FASI = 1`, dati in `FASI_OS` dentro MODEL da `test/fasi_opensim.py`, ciclisti Moco 1–4, 60–120 rpm, interpolate sulla cadenza; `K.FA` = ampiezze per gruppo, stimate con `node test/allena-fasi.js 200` → `test/parametri-fasi.json`). Risultati sui ciclisti mai visti: coppia 19% (attuale 20%), coppia in risalita −15,5 = misurata, fasi r medio 0,73 (attuale 0,52). MA efficienza lorda 13% e soglia dei profili dimezzata: la co-attivazione di OpenSim nel nostro calcolo dell'efficienza costa troppo (ampiezze di tibiale, ileopsoas e soleo ×4). NON adottata (default `FASI: 0`). Per adottarla: efficienza con il modello energetico di Moco (Umberger) e ritaratura delle costanti della soglia.
- Anche tra ciclisti OpenSim le fasi di ischiocrurali (r 0,04–0,53) e tibiale a bassa cadenza (0,10–0,33) variano molto: per loro non esiste una fase unica.
- **Sella e DoWhy sul modello**: `test/sella-dataset.js` + `test/sella_dowhy.py` (atleti virtuali, sella di LeMond ±40 mm): sella +30 mm → soglia −1,6% (robusto, plausibile); sella più bassa NON penalizzata (−25…−40 mm: +0,3%, ginocchio 44–49°), contro la letteratura (Price e Donne 1997). Spiega perché l'ottimizzatore va al limite dei 40°. Prossima correzione: costo del ginocchio molto flesso (rotula, curva forza-lunghezza dei vasti).

## Stato precedente (29/11/2026)
- **Unione fatta** (su richiesta di Jean): le funzioni della v0.5 (misure bici in mm, mani e drop, LeMond, guida alle misure, calibrazione sui dati) sono nella versione GitHub, sul modello validato e con il 3D. Il confronto A/B resta quello della pagina ("Fissa A", poi B = assetto attuale). La v0.5 è in `archivio-v05/`.
- **Lingue** IT/ES/EN/CA sulla pagina principale (i18n.js, controllo automatico: nessun testo resta in italiano) e sulla teoria (teoria-en/es/ca.html). **Test**: `test/ui_test.py` (vedi sotto per il numero di controlli); test del modello in Node invariati (profili 5/5).
- **Nuovo (29/11)**: pannello "Allenamento e potenziale" (GoldenCheetah) e stime di VO₂max (5 min) e FTP (20 min) nella calibrazione; nella teoria la sezione "Volume di allenamento e potenziale" e le fonti ACSM e Coggan.
- **Prova con i dati di Jean** sul modello attuale (corpo predefinito: 178 cm, cavallo 84, 72 kg, coscia 55 cm, NON sono le sue misure; FTP 273, sprint 1356 in piedi): fibre lente 10–30%; con così poche fibre lente la soglia si raggiunge solo con VO2max 81–90, e con mitocondri 4,5% non si raggiunge (limite muscolare). Il risultato non è credibile finché mancano le sue misure vere: è la prova che la coscia e la massa contano.
- **Stimato, non misurato**: ossa ischiatiche 150 mm dietro la punta, braccio e busto da Winter, fattore in piedi 1,03–1,07, costanti della soglia, parametri dei singoli muscoli.
- **Non funziona ancora bene**: vasti troppo carichi (55% contro 32% in OpenSim); ischiocrurali, retto femorale e tibiale nel verso sbagliato con la cadenza; sprint in piedi non meccanicistico.

## Prossimi passi
1. Fatto il test con le misure di Jean (vedi Stato). Manca il VO2max misurato per chiudere il test sulla soglia.
2. Ritaratura congiunta pesi di sforzo + costanti della soglia sulle fasi e quote di lavoro di OpenSim (Clancy); poi rivalutare i gruppi in più con bracci di leva da OpenSim/Arnold 2010.
3. Sprint in piedi calcolato davvero: peso del corpo, trazione delle braccia.
4. Fatto: caricamento FIT/CSV nel browser.
5. Lingue: fatte (pagina principale e teoria). Traduzioni ES/CA da rileggere da chi conosce il lessico ciclistico. Numeri sempre con la virgola, in tutte le lingue.
6. Fase 3: prima versione del potenziale fatta (volume → curva, dentro lo stesso ciclista). Mancano: tipo di allenamento (intensità), donne, grafo causale e DoWhy su GoldenCheetah.

Domanda aperta per Jean: un preset "Pro da grandi giri" (fibre lente 70–80%, mitocondri 9–10%)?
