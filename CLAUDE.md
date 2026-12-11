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
- Si pubblica (push su GitHub) solo quando Jean lo dice. **Per ora (Jean, 2/12/2026): "non chiedermi più conferme"** — decidere, testare, pubblicare quando i test passano, e riferire dopo cosa si è deciso.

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
- `teoria.html`: teoria, metodo, validazione, bibliografia in italiano; `teoria-en.html`, `teoria-es.html`, `teoria-ca.html` le traduzioni (stessa struttura, stessi id). Dal 2/12/2026 si generano tutte e quattro con `python -I test/teoria_build.py .` (testi nelle 4 lingue dentro lo script).
- `i18n.js`: lingue IT/ES/EN/CA della pagina principale. Dizionario di frasi e di modelli con numeri ({}), applicato anche ai testi creati dopo dai calcoli (MutationObserver). Un testo nuovo in italiano va aggiunto qui, altrimenti resta in italiano. Il link "Teoria e modello" punta a teoria-{lingua}.html. Lingua salvata in localStorage `bio-lang`, altrimenti quella del browser.
- `test/`: test del modello in Node (profili-pro, taratura, sprint-validazione, bikefit-ottimo, allena, …), analisi Python (DoWhy, GoldenCheetah, OpenSim), e `test/ui_test.py`: test Playwright della pagina (desktop, telefono, teoria nelle 4 lingue). `test/gc_volume.py`: volume di allenamento e curva di potenza da GoldenCheetah. Per lanciarlo: `python -m http.server 8765 --bind 127.0.0.1` nella cartella del progetto, poi `.venv/Scripts/python test/ui_test.py` (Chrome in `C:/Program Files/Google/Chrome/Application/chrome.exe`, oppure passare il percorso come secondo argomento).
- `archivio-v05/`: la v0.5 costruita nella chat di claude.ai (`template.html`, `model.js`, `fulltest2.py`), conservata solo come riferimento. Il suo modello è più vecchio: le sue funzioni utili sono state portate in `index.html`.
- `SPECS.md`, `OBIETTIVI.md`: specifiche e obiettivi.
- Sito: https://maximog01.github.io/banco-biomeccanico/ (GitHub `MaximoG01/banco-biomeccanico`, Pages da `main`).
- Versione su Claude (privata, v0.5, con archivio atleti condiviso): https://claude.ai/artifact/HGoXSSpQ7K4zKyUPjvfFyz — NON aggiornata con il modello attuale.
- Documento "Metodo e validazione": https://claude.ai/artifact/JJKHGY3XwoQeyJe2JwgUHi (riferito alla v0.5).
- Su GitHub Pages `claude.use('db')` non esiste: gli atleti si salvano in localStorage, nel codice `cfg1-…` e in file JSON/CSV.
- `METODO.md` (scopi S1–S7, ciclo dell'esperimento), `TASKS.md` (priorità), `ARCHITETTURA.md`, `DESIGN.md`, `RICERCA_BIKEFIT.md` (mercato e letteratura del bike fit, prima tornata 8/12).
- Laboratorio: `lab.html` con l'albero delle ipotesi `lab/ipotesi.json`; traduzioni con `python -I lab/traduci_ipotesi.py lab` (testi nel dizionario dello script). **A ogni esperimento aggiornare il nodo e la traduzione.**
- Moco: Studio `moco/studio.html` + `moco/studio_server.py` (avvio con `moco/Studio Moco.cmd`), motore `test/moco_studio.py` (comandi `controlla`, `lancia`, `chiudi`, `inverso`, `sella`), sorveglianza `test/moco_guardiano.py`; esperimenti in `moco/esperimenti/*.json`; **registro di tutte le prove in `moco/registro.json`**; manuale operativo `moco/MANUALE.md`, verifiche `moco/VERIFICA.md`. Risultati in `dati/moco/studio/<esperimento>/` (esclusa da git).
- `DIARIO.md`: tutto lo storico delle schede di stato fino all'11/12/2026 (prima stava qui).

## STATO (scheda corta, 11/12/2026) — il dettaglio storico è in DIARIO.md
- **OBIETTIVO (impostazione dell'8/12, OBIETTIVI.md):** bike fit predittivo con Moco (dalle misure del corpo e della bici: angoli, lavoro dei muscoli, carichi; confronto tra assetti) + modelli fisiologici standard collegati (CP/W′, curva potenza–durata, volume). Niente ponte muscolo per muscolo assetto → FTP.
- **Pagina pubblicata** (`origin/main`, PR #1 `9465ecd`): modello B (Zenodo), curva di potenza con W′ dai record, controllo di Fick B8 (coerenza, non validazione), nota Queensland B7 corretta (10 cm ≠ pochi mm).
- **Moco RIPRESO sul binario Park (Jean, 11/12 sera).** PARK_b (R20) = PARK_a2 con il solo inseguimento degli angoli 10 → 0,1: pre-controllo con "Moco non diverge" superato, converge in 44 iterazioni (1,3 min); angoli vicini a Park, sforzo −65%, forze al pedale diverse (`test/moco-park-confronto.json`). PARK_c (R21, predittivo puro) converge in 41 iterazioni (1,2 min), Moco sposta soprattutto la caviglia. Contro le forze misurate da Park (`dati/park2022/forze_misurate.json`) PARK_b e PARK_c sbagliano la spinta avanti-indietro (r −0,36 / −0,33; la soluzione di Park 0,99): limite del criterio dello sforzo minimo. Strada 2 (Jean): sforzo + inseguimento delle forze misurate (`test/moco_park.py`, `inseguimento_forze`; MocoOutputTrackingGoal con esponente 2). PARK_d (peso pari allo sforzo) avanti-indietro ancora sbagliata; PARK_e (×10) avanti-indietro r 0,73, verticale 0,995, sforzo +79%, converge in 3,1 min. Sella ±1 cm su PARK_e (R24–R26): convergono partendo dalla soluzione a solo sforzo alla stessa sella (dalla posa di Park il pre-controllo le bloccava); ginocchio in basso ±4,5° per cm nella direzione attesa, sforzo ±2–3%; la spinta resta quella inseguita. In corso: P06_forze (P06_b1 + forze misurate di P06, solo fase grossa; `criterio.inseguimento_forze` in `test/moco_studio.py`). Jean (11/12 sera) non è convinto delle modifiche alla pagina: progetto da rivedere con lui. Prima (11/12 mattina) era in pausa. Convergono solo PARK_a2 (piano, 15 min) e la griglia grossa di P06_b1; su Clancy P06 nessuna prova completa converge (R01–R19). Alla ripresa: binario principale = modello semplice tipo Park adattato al ciclista; su Clancy solo prove a un fattore copiando il file della base, griglia grossa e tempo massimo (`moco/MANUALE.md`).
- **FATTO 11/12 (pubblicato):** coppia per gamba dei 16 corretta (media per grado, `test/coppia_per_grado.py`; prima media nel tempo su 3,0–3,5 giri: P06 10,35 → 7,72, P14 0,58 → 1,67; campo 1,7–8,7 N·m, non 0,6–10,4); `OSC`, `OSP`, `FVM` rigenerati dalla libreria (`test/rigenera_coppia_pagina.py`; FVM ricostruito: lo script originale non c'era). Lascia fuori uno quasi uguale (51,4 → 50,7%), ma alla soglia tipica (12,6 N·m) la somma dei muscoli passa da −18% a −6% del pedale. Test UI 73/73 (corretti 2 controlli B8 del test: pannello chiuso e dati di Fick persi al ricaricamento).
- **FATTO 11/12: revisione della pagina con ciclisti reali e virtuali (nodo B9, `test/ciclisti_virtuali.py`, `test/ciclisti-virtuali.json`).** 276 test Zenodo (doi 10.5281/zenodo.10841412), 2000 virtuali, dati Strava di Jean 2026 (5 s 1356, 1 min 650, 5 min 355, 20 min 294, 1 h 273 W). Soglia dal VO₂max misurato: −3,4% contro 4 mmol (MAE 6,3%, r 0,75), come una formula semplice; VO₂max dalla FTP MAE 7,0% contro 7,8% della media di popolazione; 20 min → FTP 0,905 contro 0,86 della curva (incoerenza 5%); bike fit: pedivella cambiata nell'89% dei casi, sella finale che dipende dalla partenza (24 mm); taglie solo 171–192 cm. Proposte in B9, da concordare con Jean prima di toccare la pagina.
- **FATTO 11/12: pre-controllo Moco con la voce bloccante "Moco non diverge"** (`test/moco_divergenza.py`), provata su R01–R19.
- **NUOVO PROGETTO 11/12: modello F (fenotipo), idea di Jean, protocollo in `FENOTIPO.md`, ramo E del laboratorio.** Corpo + curva → fibre → parte periferica → VO₂max corretto → allenabilità; modello nostro da dimostrare (ipotesi H1–H7 con criteri fissati prima). Primo risultato (E6, Zenodo): VO₂max relativo errore 4,6% combinando corpo e prestazione contro 7,6% ACSM e 9,1% media; la massa magra spiega la differenza tra i sessi. Prossimo: prova di recupero sui virtuali; ricerca dei dati mancanti (fibre + sprint, strada + laboratorio, DXA). Bike fit legato al fenotipo = progetto extra, per dopo.
- **FATTO 11/12 sera (pubblicato): tolte dalla pagina le stime fuorvianti (FENOTIPO.md §12).** (a) Lo sprint non stima più le fibre lente (la potenza di picco la decide il muscolo; fibre solo dalla cadenza ottimale): ora confronta lo sprint del modello con il tuo, come controllo della coscia; il cursore delle fibre va in "Avanzate, solo se misurate". (b) "Capacità aerobica (mitocondri equivalenti)" sostituita dalla **frazione sostenibile del VO₂max** (`p.fraz`, 65–94%; ricavata da FTP e VO₂max, o VO₂max compatibile con frazioni 74–90%); niente tetto dei mitocondri quando c'è `p.fraz`; vecchi atleti e codici convertiti (`fraz0`, nel codice il posto di `mito` porta 100 + frazione). (c) Efficienza non più legata alle fibre (`eTyp = 1`). I test in Node senza `p.fraz` restano sul modello di prima. Resta congetturale: il reclutamento delle fibre veloci (`wII`) che abbassa la frazione con fibre lente basse. Test UI 74/74.
- **FATTO 11/12: MASEM per le 4 colonne del modello F valutata e scartata per ora** (FENOTIPO.md §12): la riga delle fibre ha 5–8 studi piccoli, discordanti, e nessun r fibre–muscolo negli abstract.
- **PROSSIMA AZIONE:** (1) ~~scala di "Potenza lungo il giro"~~ fatto; (2) proporre a Jean cosa togliere o etichettare nella pagina tra le parti congetturali (cursori fibre e "mitocondri equivalenti", calibrazione dei mitocondri, sprint a 8 gruppi; OBIETTIVI 8/12 punto 5); (3) seconda tornata di `RICERCA_BIKEFIT.md`.
- **APERTO:** traduzioni mancanti dei nodi A6h, A9, A9e, A10, A11; B6 (fibre come variabile nascosta); B8 da validare in modo indipendente.
- **BLOCCHI:** convergenza di Moco su Clancy 3D; tempo di PC (fino a 6 min per iterazione con 68 intervalli).
- **ERRORI E LEZIONI (11/12):** P06_geometria_175 (R19) era scritta da capo senza le voci del blocco `modello`, quindi ha cambiato più fattori insieme (base rigida di P06_base + pedivella 175 + 68 intervalli + ginocchio 0,001) e non dice niente sulla pedivella; il registro non conteneva P06_b2 e la prova della notte (ora R18, R19). Regola: ogni prova parte da una copia del file della base, e ogni prova va nel registro subito dopo.
- **DECISIONI in vigore:** Moco ripreso sul binario Park, prove a un fattore concordate (11/12 sera); impostazione dell'8/12 (OBIETTIVI.md); pubblicare senza conferme solo lavori di routine sulla pagina (2/12); esperimenti spiegati e concordati prima del lancio (8/12).
- ULTIMO AGGIORNAMENTO: 11/12/2026.
