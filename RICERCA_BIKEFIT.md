# Ricerca di mercato e letteratura sul bike fit (8/12/2026, prima tornata)

Ricerca rapida: alcune ricerche web e su PubMed, non una revisione sistematica. Serve a decidere se il binario "bike fit predittivo con Moco" porta qualcosa di nuovo
e di utile. Da completare prima di decisioni definitive.

## 1. Cosa offre il mercato

| Tipo | Esempi | Come funziona | Validazione trovata |
|---|---|---|---|
| Bike fit con cattura del movimento | Retül (Vantage) | marker attivi LED, telecamere 3D a 18 Hz, angoli in tempo reale mentre il fitter regola la bici | confronto con Vicon (Sensors 2021, 8–15 soggetti): correlazioni alte, 14 misure su 18 usabili in clinica; dubbi sui 18 Hz |
| App con video e intelligenza artificiale | MyVeloFit, BikeFit IA | video di 15 s, riconoscimento delle articolazioni, angoli confrontati con intervalli | nessuna validazione indipendente trovata; critica: guardano gli angoli, di lato, non il movimento |
| Formule dalle misure del corpo | BikeCAD Fit Advisor, Cyclefit | rapporti (sella/cavallo) o algoritmi con gamba e piede, corretti per pedivella e pedale | poche; i metodi comuni per la distanza del manubrio non hanno basi scientifiche |
| Simulazione muscolare per il bike fit | — | — | **nessun prodotto commerciale trovato**; solo ricerca (Clancy/Stanford con OpenSim e Moco; AnyBody con il modello BIKE3D; studi su protesi) |

## 2. Cosa dice la letteratura

- **Husband et al. 2024, revisione sistematica** (J Sports Sci, doi 10.1080/02640414.2024.2394752): 47 studi, nessuno di qualità "buona" (5 "discreta", 33 "scarsa").
  Consenso solo sull'altezza della sella; risultati principali su sella (altezza, arretramento) e inclinazione del busto, per cui conta anche l'aerodinamica.
  **Nessuna raccomandazione chiara** per pedivella, altezza del manubrio, Q factor, posizione della tacchetta.
- **Bini e Priego-Quesada 2022, revisione sistematica sull'altezza della sella** (J Sports Sci, doi 10.1080/02640414.2021.1994727): prove forti che la sella va regolata
  con l'angolo del ginocchio misurato in movimento; prove moderate che cambi **sotto il 4% della lunghezza della gamba** danno cambi trascurabili o piccoli dei
  carichi e **nessun effetto su consumo di ossigeno ed efficienza**; poche prove su prestazione massimale e infortuni.
- **Swart e Holliday 2019** (Curr Sports Med Rep, doi 10.1249/JSR.0000000000000665): angolo del ginocchio in basso 33–43° a bassa intensità, 30–40° ad alta
  (misura dinamica); metodo statico di Holmes per la sella.
- **Priego-Quesada et al. 2024, consenso Delphi** (Sports Med, doi 10.1007/s40279-024-02100-6): come misurare la bici e raccogliere la cinematica; tra gli
  esperti c'è Gatti (coautore di Clancy).
- **Barrajón et al. 2026, revisione sul mal di schiena** (Cureus, doi 10.7759/cureus.101718): 3 studi, il bike fit personalizzato riduce il mal di schiena;
  prove poche.
- **Metodo interessante per noi**: He et al. 2026 (Sensors, doi 10.3390/s26020752): un milione di modelli OpenSim personalizzati (misure del corpo variate) e una
  rete neurale addestrata sulle simulazioni rendono il calcolo istantaneo (R² > 0,95). Per un simulatore di bike fit si potrebbe fare lo stesso: simulazioni Moco
  precalcolate su una griglia di corpi e assetti, poi un modello veloce ("surrogato") per la pagina.

## 3. Cosa ne ricaviamo (da discutere con Jean)

- **Lo spazio esiste**: nessun prodotto trovato simula i muscoli per il bike fit; il mercato misura angoli e li confronta con intervalli.
- **Ma il valore va dichiarato con prudenza**: le prove dicono che piccoli cambi di sella non cambiano consumo ed efficienza. Il valore di un simulatore sta nello
  **spiegare** carichi e lavoro dei muscoli e nel colmare i parametri dove le prove mancano (pedivella, manubrio, tacchetta), **come ipotesi da verificare**,
  non nel promettere watt.
- **Per essere seri** servono: validazione sugli studi con l'assetto variato, misure standard (consenso Delphi 2024), e un calcolo veloce e affidabile
  (modello semplice o surrogato).

## Fonti web
- Retül, validazione: https://pmc.ncbi.nlm.nih.gov/articles/PMC8271997 · recensione: https://www.bikeradar.com/gear/category/tools/cycling-tools/fitting-systems/product/review-retul-fit-system-42715/
- MyVeloFit: https://www.myvelofit.com/our_process · Triathlete: https://www.triathlete.com/gear/tech-wearables/ai-bike-fit-apps-review-for-triathletes/?scope=anon · Cycling Weekly: https://www.cyclingweekly.com/fitness/bike-fit/is-ai-tech-good-enough-for-bike-fitting-i-had-both-an-ai-and-an-in-person-bike-fit-at-my-local-shop-heres-how-they-differed
- BikeCAD Fit Advisor: https://bikecad.ca/customizing_fit_formulas · regressione dalle misure del corpo: https://pmc.ncbi.nlm.nih.gov/articles/PMC9219349 · Slowtwitch: https://www.slowtwitch.com/industry/bike-fit-software-mainstreams/
- Simulazione: https://humanperformance.stanford.edu/news/data-and-new-simulation-pipeline-to-understand-the-biomechanics-of-cycling/ · https://pmc.ncbi.nlm.nih.gov/articles/PMC8096580 · https://www.biorxiv.org/content/10.1101/615245v1.full.pdf

## Dati per verificare Moco sul cambio di assetto (12/12/2026)
Servono misure dello stesso ciclista con assetti diversi (Clancy ha un solo assetto).
- **Bing et al. 2026**, BMC Sports Sci Med Rehabil, doi 10.1186/s13102-026-01779-6, PMC13474869. 25 soggetti × 3 selle (95/100/105% del trocantere) × 3 potenze; marcatori, forze ai pedali, EMG, modello AnyBody (attivazioni d'accordo con l'EMG). Sella più alta: meno flessione di anca e ginocchio e meno dorsiflessione. Dati: "available from the corresponding author upon reasonable request". È il migliore per noi.
- **Bing et al. 2024**, BioMed Eng OnLine, doi 10.1186/s12938-024-01199-y, PMC10790431. 18 uomini × 5 selle (95–105% del trocantere) × 3 carichi (25/50/75% FTP); EMG di retto femorale, tibiale anteriore, bicipite femorale, gastrocnemio mediale (gastrocnemio +56–127% da 95 a 100%). Senza cinematica. Dati su richiesta.
- **Riveros-Matthey, Connick, Lichtwark, Carroll 2026**, J R Soc Interface, doi 10.1098/rsif.2026.0006. 12 soggetti, più selle e cadenze, EMG e VO₂: la cadenza scelta minimizza l'attivazione, non il consumo. Probabilmente sono i dati Queensland (UQ eSpace UQ:6413ffe), che si scaricano solo dal browser di Jean.
- **Menard et al. 2018**, Sports Biomech, doi 10.1080/14763141.2018.1466906: arretramento (~6 cm), forze al ginocchio con un modello muscolo-scheletrico (tibiofemorale +14–15% con la sella indietro).
- **García-López et al. 2022**, Sports Biomech, doi 10.1080/14763141.2022.2109510: sella ±2%, coordinazione.
- Già in casa: **Valencia** (32 ciclisti × 3 arretramenti × 2 intensità, angoli e bacino), utile per l'arretramento.
