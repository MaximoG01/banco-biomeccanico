# Banco biomeccanico ciclista: istruzioni e stato per Claude Code

Questo file sostituisce la memoria della chat di claude.ai, che Claude Code in VS Code non vede.
Aggiornalo alla fine di ogni sessione di lavoro, sezione "Stato", così si può riprendere da qualsiasi parte.

## Chi e come
- Utente: Jean. Profilo e dati personali in `PRIVATO.md` (file locale, non pubblicato): @PRIVATO.md . La fisiologia è nota; i termini di ingegneria e informatica vanno spiegati in parole semplici.
- Lingua: italiano.
- Ogni parte tecnica ha un riassunto per non tecnici.
- Non inserire cose non sicure: dichiarare limiti ed errori, e distinguere ciò che è sicuro e testato da ciò che è stimato.
- Errori: riconoscerli subito, senza troppe spiegazioni.

## Regole sui dati (decise da Jean)
- Strava: escludere SOLO le uscite indoor (VirtualRide/Zwift) di marzo–maggio 2021. Nessun altro dato si esclude senza chiederlo a Jean.
- Un dato che sembra anomalo si segnala e si chiede, non si scarta.
- Nelle analisi potenza-cadenza si escludono i dati senza cadenza (casi e sprint di riferimento del ciclista in `PRIVATO.md`).
- Gli sprint del ciclista di riferimento sono in piedi: non confrontarli con lo sprint da seduto del modello senza dirlo. Negli studi in piedi si fa il 3–7% in più.
- Misure, FTP, ora e VO2max del ciclista di riferimento: in `PRIVATO.md`. Il VO2max viene dalla calibrazione sulla sua FTP: non è una misura indipendente e non vale come prova della soglia.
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
- **Strumenti da terminale per la letteratura (12/12, Printing Press, scelti da Jean per risparmiare token rispetto agli MCP):** in `C:/Users/Massimo.Giacon/AppData/Local/Programs/PrintingPress/bin/` (non nel PATH, chiamarli con il percorso completo, sempre con `--agent` per avere JSON). `openalex-pp-cli.exe works list --search "…" --agent` (articoli OpenAlex; senza chiave usa un budget gratuito condiviso); `scientific-consensus-pp-cli.exe evidence|consensus|gaps "…" --agent` (PubMed + OpenAlex + Crossref + Europe PMC). `clinical-trials-pp-cli.exe search "…" --agent` (ClinicalTrials.gov, EU CTIS, OpenAlex; aggiunto il 12/12). I suoi punteggi di "consenso" e la "piramide" sono calcoli dello strumento, non validati né GRADE: usarli solo per trovare articoli. Jean parla in italiano, i comandi li lancia Claude. Installati con Go 1.27 (winget) e `npx @mvanhorn/printing-press-library@0.1.27 install … --cli-only` (senza skill globale).
- `DIARIO.md`: tutto lo storico delle schede di stato fino all'11/12/2026 (prima stava qui).

## STATO (scheda corta, 18/12/2026) — storico in DIARIO.md, prove Moco in moco/registro.json, ipotesi in lab/ipotesi.json
- **OBIETTIVO (OBIETTIVI.md, 8/12):** bike fit predittivo con Moco (corpo + bici → angoli, carichi, lavoro dei gruppi muscolari; confronto tra assetti) + modelli fisiologici standard collegati.
- **Moco su Clancy (chiuso il 17/12):** R40 (aggancio sotto i metatarsi) convergita: angoli e forze per gamba ✓, muscoli contro Clancy r 0,43. R44 (forze ai pedali inseguite ×10, partenza calda vera) r 0,61, spinta verticale +11%, ferma all'iterazione 576 (non convergita formalmente). Le forze scelte da Moco dentro la tolleranza spiegano buona parte della distanza; restano i muscoli laterali dell'anca (spinta laterale non inseguita, D2 non lanciata per decisione di Jean). Ciclo automatico: `moco/ciclo.json`, `test/moco_lancio_lungo.py <esperimento> completo` + Utilità di pianificazione.
- **Lezioni di metodo Moco (17/12):** partenza da una soluzione = Ipopt `bound_push`/`bound_frac` 1e-10 + barriera monotona `mu_init` 1e-7 (voce `ipopt` del file dell'esperimento), altrimenti la partenza viene rovinata; con partenza già ammissibile il bloccante "Moco avanza" non ha senso; Hessiana esatta impraticabile su Clancy 3D; diagnosi del pre-controllo corretta per l'aggancio a molla.
- **Binario principale (Jean 18/12: da avviare in una sessione nuova, istruzioni in `moco/PARK_AVVIO.md`):** modello tipo Park scalato dal corpo + profilo di forza tipico (media Park scalata sulla potenza) → validazione delle differenze tra assetti (Queensland, Valencia, pedivella) → griglia di simulazioni a catena (partenza calda) → surrogato liscio (polinomio o processo gaussiano, non random forest) nella pagina.
- **Allenamento (GoldenCheetah, dati in `dati/goldencheetah`, non pubblicati):** stima appaiata mese per mese (ore dei 6 mesi precedenti, `test/gc_appaiato.py`): 20 min +0,16 W/kg per raddoppio (tra ciclisti ~3 volte di più = predisposizione), pubblicata nella pagina il 18/12. Modello a tre compartimenti (`test/gc_banister.py`, Jean: settimane, mesi, anni): batte la media del ciclista (errore 0,33 contro 0,39 W/kg), forma a saturazione, carico in kJ meglio del TSS ricalcolato; il compartimento rapido esce positivo. Pulizia (`test/gc_banister2.py`, 18/12): con le occasioni del mese (uscite + sforzi ≥95% della CP90) il rapido scende del 66% e il medio (90 g) sale a +0,10 W/kg per DS; ma gli "sforzi" sono in parte circolari; con le sole uscite il rapido scende del 22%. L'occasione spiega quindi tra il 22% e il 66% del rapido: non risolto. L'intensità con una curva propria non aggiunge nulla ai kJ; il lento (anni) ≈ 0. Blocchi di 3 mesi (`test/gc_banister3.py`, Jean 18/12), carico preso PRIMA del blocco (previsione vera): le 2 settimane prima prevedono ancora +0,06 W/kg per DS (0,03–0,09) anche a parità di uscite → il rapido non è solo occasione; il medio ≈ 0 se preso all'inizio, +0,07 se preso a metà blocco (compartimenti correlati: separarli è incerto); errore nel futuro 0,33 contro 0,37.
- **Bike fit della pagina: NON validato.** Parte C di `test/ciclisti_virtuali.py` (11/12): sella +8 mm su LeMond ma dipende dalla partenza (−7…+17 mm), ginocchio in basso ~35°, pedivella cambiata nell'89% dei casi, watt guadagnati mediana 0. Test esteso con regole standard in `test/bikefit_standard.py` (18/12, 18 ciclisti × 3 partenze): sella − LeMond mediana +5 mm (−12…+20, cresce con l'altezza), − Hamley +4 mm; ginocchio 35° (30–40° nel 96%); la sella cambia fino a 15–20 mm secondo la partenza; pedivella cambiata nel 93%; penalità zero solo nel 44%; il sesso non è un ingresso della pagina.
- **Privacy (18/12):** il sito pubblica solo le pagine (`_config.yml`); dati personali in `PRIVATO.md` (locale); commit con l'email noreply di GitHub.
- **Uso dell'agente (Jean 18/12: ottimizzare token):** calcoli lunghi con l'Utilità di pianificazione (zero token), notifiche invece di controlli ravvicinati, sottoagenti con modello economico per compiti separati e ben definiti, CLAUDE.md corto, una sessione nuova per ogni filone.
- **APERTO:** traduzioni dei nodi A6h, A9, A9e, A10, A11, B9, E…; B6; B8 da validare in modo indipendente; parti congetturali della pagina (sprint a 8 gruppi, fibre) da togliere o etichettare.
- **DECISIONI in vigore:** pubblicare senza conferme solo lavori di routine sulla pagina (2/12); esperimenti spiegati e concordati prima del lancio (8/12), salvo cicli automatici con budget concordato (16/12); prove Moco a un fattore, copiando il file della base, registro subito.
- ULTIMO AGGIORNAMENTO: 18/12/2026.
