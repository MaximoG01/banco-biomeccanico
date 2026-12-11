# Modello F (fenotipo): dal corpo e dalla curva di potenza a fibre, parte periferica, VO₂max corretto e allenabilità

11/12/2026 · idea di Jean · protocollo scritto prima dei test

**Cos'è.** È un modello **nostro**: una catena di ipotesi che forse nessuno ha messo insieme. Alcuni anelli hanno studi alle spalle, altri sono intuizioni.
Va dimostrato **accurato** (errore piccolo su dati mai visti) e **robusto** (stesso risultato cambiando campione, sottogruppi e ipotesi a priori).
Finché non passa i test, nella pagina compare solo come stima con il suo intervallo, oppure non compare.

**Fuori da questo progetto (extra, per dopo):** collegare il fenotipo al bike fit, cioè scegliere cadenza o posizione aerodinamica secondo l'antropometria e il tipo di muscolo.

---

## 1. La catena (grafo causale scritto prima di guardare i dati)

```
misure del corpo (altezza, massa, BMI, cavallo, femore/tibia, sesso, età, grasso)
        │ H1
        ▼
massa magra delle gambe ──────────────┐
        │                             │ H2
        │      sprint, cadenza ottimale dello sprint (dalla curva e dai file)
        │                             ▼
        │                 indice di fibre veloci (variabile nascosta)
        │                             │ H5
        ▼                             ▼
potenza a 5 min ≈ potenza al VO₂max ── H3 ──► VO₂max
        │                                       │
FTP / potenza a 5 min ── H4 ──► frazione sostenuta del VO₂max ◄── parte periferica (mitocondri, capillari, fibre lente;
        │                                                        non separabili senza biopsia) ── H5
FC massima + Hb ── Fick ──► gittata × estrazione (solo il prodotto: B8)
        │
        ▼
H6: VO₂max "corretto" = combinazione degli anelli, con intervallo
        │
        ▼
H7: allenabilità e curva potenziale (dipendono dal fenotipo, dal volume e dall'età?)
```

Le frecce sono ipotesi causali dai meccanismi. Con i dati che abbiamo si verificano solo come **associazioni** e come **previsioni fuori campione**. Un effetto causale si potrà dichiarare solo se avremo dati sperimentali o longitudinali adatti.

## 2. Ipotesi, dati, test

| | Ipotesi | Base | Dati per il test | Test e criterio di confutazione |
|---|---|---|---|---|
| H1 | Le misure del corpo stimano la massa magra delle gambe | Lee 2000 (massa muscolare, ±2,8 kg); il rapporto femore/tibia è un'idea nostra | **Cercare**: NHANES con DXA (massa magra per regione, circonferenza e lunghezza della coscia: da verificare). Zenodo ha solo la massa magra totale | Errore fuori campione della massa magra delle gambe; confutata se il rapporto femore/tibia non aggiunge nulla al solo BMI e alla statura |
| H2 | Sprint per kg di massa magra delle gambe e cadenza ottimale dello sprint indicano la quota di fibre veloci | Hautier 1996 (n 10: r 0,88 con la cadenza ottimale, doi 10.1007/BF00376503) | **Mancano**: servono biopsie o carnosina misurata con spettroscopia a risonanza (Bex 2017, doi 10.1111/sms.12648) insieme allo sprint. Senza quei dati: solo la prova di recupero (§3) | Con dati di fibre: r ≥ 0,6 fuori campione; senza: la fibra resta una variabile nascosta e si mostra solo come intervallo |
| H3 | La potenza massima aerobica (5 min, gradino massimo) stima il VO₂max | ACSM; **Zenodo 11/12**: R² 0,77 sul VO₂max assoluto, errore 4,9% | Zenodo (gradino del test); **cercare** dati con la potenza di 5 minuti su strada e il VO₂max in laboratorio | Errore relativo ≤ 6% fuori campione con la potenza su strada |
| H4 | FTP / potenza a 5 min stima la frazione sostenuta del VO₂max | Logica; **Zenodo 11/12**: r 0,55 con la frazione misurata, errore 2,3 punti contro DS 4,9 | Zenodo (soglia del lattato / gradino massimo); dati su strada da cercare | Confutata se non spiega almeno il 25% della varianza della frazione in un campione indipendente |
| H5 | La frazione dipende da fibre lente e capacità ossidativa (mitocondri, capillari) | Coyle 1992 (efficienza e fibre lente, n 19); Fick per la parte centrale | Senza biopsie la parte periferica è una sola grandezza: "capacità periferica" | Prova di recupero (§3): se fibre e capacità ossidativa non si separano nemmeno sui virtuali, si dichiara che non si separano |
| H6 | La combinazione degli anelli stima il VO₂max meglio di ogni anello da solo | **Zenodo 11/12, VO₂max relativo**: media 9,1%; ACSM 7,6% (sottostima di 5,3); solo corpo 5,8%; tutto 4,6% (R² 0,68) | Zenodo; poi un insieme di dati indipendente; Jean quando avrà il test | Deve battere ACSM e la sola FTP su dati mai usati per adattarla; intervallo all'80% che contiene il vero nell'80% ±5% dei casi |
| H7 | L'allenabilità (aumento con il volume) dipende da fenotipo, età e livello di partenza | HERITAGE: risposta molto variabile, ereditabilità 47% (doi 10.1152/jappl.1999.87.3.1003); GoldenCheetah: raddoppio delle ore → +0,48 W/kg sui 20 min | GoldenCheetah (da riscaricare: curve per anno, volume, età, peso) | Il modello con il fenotipo deve prevedere la variazione dell'anno dopo meglio del solo volume (validazione per ciclista); altrimenti allenabilità = media di popolazione con intervallo |

## 3. Metodo

1. **Anello per anello.** Una regressione semplice per ogni freccia, con validazione incrociata ripetuta (10 × 10) e confronto con una previsione di base (media della popolazione, formula pubblicata).
2. **Prova di recupero sui ciclisti virtuali (identificabilità).** Si generano migliaia di ciclisti con fibre, capacità periferica e VO₂max noti, si calcolano le uscite osservabili con il rumore delle misure vere, poi si stimano all'indietro (bayesiano). Se un parametro non si ritrova nemmeno qui, sui dati veri non si stima.
3. **Modello completo.** Bayesiano gerarchico con variabili nascoste (fibre, capacità periferica) e distribuzioni a priori di popolazione con fonte (per esempio vasto laterale 15–85% di fibre lente, Simoneau e Bouchard 1989).
4. **Robustezza.** Bootstrap; sottogruppi per sesso, età e livello; sensibilità alle distribuzioni a priori; risultati con e senza i dati segnalati come anomali.
5. **Validazione esterna.** Su un insieme di dati mai usato; poi su Jean con un test di laboratorio. Criteri fissati qui sopra, prima.
6. **Causalità.** Grafo scritto dai meccanismi (sopra), controllato con le indipendenze che implica (DoWhy, `gcm.falsify`) dove i dati bastano. Effetti causali solo da dati longitudinali o sperimentali, dichiarandone i limiti.

## 4. Dati

- **Disponibili:**
  - Zenodo (doi 10.5281/zenodo.10841412): 276 test validi in laboratorio, con sesso, età, altezza, massa, grasso, massa magra, Hb, VO₂max, soglia del lattato, potenza a 4 mmol, gradino massimo (`dati/zenodo-tcd/gemelli.json`);
  - Clancy 2023: 16 ciclisti con modelli muscolari, senza fibre misurate;
  - i dati di Jean: curva Strava, misure del corpo, file con la cadenza.
- **Da riscaricare:** GoldenCheetah OpenData (curve per anno, volume): serve per H7.
- **Da cercare:**
  - dati con la curva su strada e il test di laboratorio (H3, H4, H6);
  - dati con fibre misurate e sprint (H2);
  - NHANES con DXA (H1).
- **Trovati l'11/12 (ricerca su PubMed e sul web):**
  - **NHANES 1999–2006** (pubblico, CDC): DXA con la massa magra degli arti, circonferenza della coscia e del polpaccio, BMI, età, sesso. 15.293 adulti in Santos et al. 2019 (doi 10.1002/jpen.1605): la circonferenza del polpaccio con sesso, etnia ed età spiega quasi il 90% della massa magra degli arti. → H1 si può verificare (non sono ciclisti: va dichiarato).
  - **Jeppesen et al. 2024** (doi 10.1111/sms.14500), 21 ciclisti d'élite con tutto insieme: massa magra delle gambe (DXA), fibre del vasto laterale (biopsia), sprint di 6 s, 4 minuti massimali, VO₂max. È l'insieme ideale per H2 e H3, ma i dati individuali non risultano pubblici → **chiedere agli autori** (gruppo di Hostrup, Copenaghen).
  - **Lievens et al. 2021** (doi 10.1249/MSS.0000000000002518): carnosina (indice di fibre) in 80 ciclisti di livello mondiale. Ai velocisti di pista corrisponde una tipologia più veloce; su strada, chi ha una tipologia più veloce fa più punti nelle corse di un giorno (r 0,52). → verifica di popolazione per il profilo, senza curve individuali.
  - **PLOS ONE 2020** (doi 10.1371/journal.pone.0229466), 7 ciclisti amatori con test di laboratorio e prove massimali; secondo l'articolo dati e codice sono su Kaggle → da verificare.
  - Non trovato un insieme di dati aperto con curva su strada e VO₂max di laboratorio per molti ciclisti: probabilmente si deve raccogliere (Jean e collaboratori) o chiedere agli autori.

## 5. Primi risultati (11/12/2026, `test/zenodo_vo2_catena.py` → `test/zenodo-vo2-catena.json`)

- **VO₂max relativo, errore fuori campione:**

  | Previsione | Errore |
  |---|---|
  | Media della popolazione | 9,1% |
  | ACSM sul gradino massimo | 7,6% (sottostima di 5,3 mL/kg/min) |
  | Solo potenza massima | 7,4% |
  | Corpo (massa magra, grasso, altezza, sesso, età) | 5,8% |
  | Corpo + potenza massima | 4,7% |
  | Tutto | 4,6% |

  → H6 regge su Zenodo; il guadagno viene soprattutto dalle misure del corpo insieme alla potenza.
- **VO₂max assoluto:** la potenza massima da sola spiega il 77% (R²); aggiungere il corpo porta al 78%.
- **Massa magra:** le donne hanno il 12% di VO₂max in meno per kg di peso, ma solo l'1% in meno per kg di massa magra. La variabilità tra persone scende da CV 13% a 10%. Quindi la massa magra assorbe quasi tutta la differenza tra i sessi: il sesso può entrare nel modello attraverso la massa magra.
- **H4:** il rapporto soglia / potenza massima spiega circa il 30% della frazione sostenuta (r 0,55).
- **Limiti:** gradino massimo e soglia del lattato sono misure di laboratorio, non la potenza di 5 minuti e la FTP su strada; tutti i numeri vengono da un solo insieme di dati (ciclisti allenati) e vanno replicati.

## 6. Prova di recupero sui ciclisti virtuali (11/12/2026, `test/fenotipo_recupero.js` → `test/fenotipo-recupero.json`)

- **Impostazione:** 12.000 ciclisti generati con il modello della pagina, corpo fisso. Parametri nascosti dalle distribuzioni a priori: fibre lente, capacità aerobica, coscia, VO₂max. Su 300 casi si risale ai parametri con la verosimiglianza; il rumore delle misure è quello reale (3% sulle potenze, 5 rpm sulla cadenza, 1,5 cm sulla coscia).
- **Criterio fissato prima:** "stimabile" se la DS a posteriori è ≤ 0,5 della DS a priori e la copertura all'80% è 75–85%.

| Parametro | Sprint + 5 min + FTP | + coscia misurata | + cadenza dello sprint | + VO₂max misurato |
|---|---|---|---|---|
| VO₂max | stimabile (DS 0,13; r 0,99) | sì | sì | sì |
| fibre lente | no (DS 0,59; r 0,77) | **sì** (0,40; r 0,91) | **sì** (0,32; r 0,94) | DS 0,32, copertura 0,72 |
| capacità aerobica | no (0,66; r 0,70) | no (0,58) | no (0,57) | no (0,52; r 0,77) |
| coscia | no (0,56) | misurata | — | — |

- **Conclusioni** (limite superiore: il modello è "vero" per costruzione):
  - le fibre si stimano solo se si misura la coscia, oppure la si ricava bene dal corpo (H1); la cadenza dello sprint aiuta;
  - capacità aerobica e fibre non si separano: si danno come una sola "capacità periferica" con intervallo;
  - nel modello la cadenza ottimale dello sprint dipende quasi solo dalle fibre (r −0,98), più che negli studi (Hautier r 0,88, n 10): quindi l'aiuto della cadenza è sovrastimato.
- La copertura al 72% nello scenario completo viene dal campione efficace piccolo (circa 24): servono più simulazioni, non è una conclusione sul modello.

## 7. H1 su NHANES 1999–2006 (11/12/2026, `test/nhanes_massa_gambe.py` → `test/nhanes-massa-gambe.json`)

- **Dati:** CDC, pubblici. 13.587 adulti tra 18 e 60 anni; massa magra delle due gambe misurata con DXA (media delle 5 imputazioni). Validazione incrociata 10 × 5.

| Stima | tutti | magri e attivi (BMI 19–26, vita/altezza < 0,5) | uomini magri |
|---|---|---|---|
| altezza, peso, sesso, età (la pagina li conosce già) | 5,8% (R² 0,89) | 5,7% | 5,5% (DS 1,46 kg) |
| + circonferenza della coscia | 5,5% | 5,5% | 4,9% (DS 1,33 kg) |
| + lunghezza della coscia | 5,5% | 5,4% | 5,0% |
| + polpaccio e vita | 5,0% (R² 0,92) | 4,9% | **3,9%** (DS 1,07 kg) |
| solo circonferenza della coscia + sesso (come la pagina oggi) | 7,9% | 7,6% | 6,8% |

- **Conclusioni:**
  - H1 regge nella popolazione generale: dalle misure del corpo la massa magra delle gambe si stima entro circa ±5,5%, ±4% aggiungendo le circonferenze di polpaccio e vita;
  - la sola circonferenza della coscia, oggi usata dalla pagina come scala del muscolo, è la stima peggiore;
  - aggiunta alle altre misure, la coscia riduce l'incertezza solo del 9%.
- **Legame con la prova di recupero (§6):** "coscia misurata ±1,5 cm" equivale a conoscere la sezione del muscolo entro circa ±5,5%, ed era la condizione per stimare le fibre. Le misure del corpo da sole danno già circa ±5,5%. Quindi, **se la regola vale anche per i ciclisti**, le fibre sono stimabili senza metro.
- **Limiti:**
  - NHANES è popolazione generale; negli atleti la massa muscolare supera quella prevista dalle misure (A6: per i velocisti l'errore era −19% con Lee 2000), quindi la regola va verificata sui ciclisti (Jeppesen 2024 ha la DXA delle gambe);
  - NHANES non misura cavallo né tibia: il rapporto femore/tibia resta da verificare;
  - la massa magra DXA non è solo muscolo.
- **Proposta per la pagina (da concordare):** stimare il muscolo delle gambe da altezza, peso, sesso ed età (più polpaccio e vita se l'utente li misura), invece che dalla sola circonferenza della coscia.

## 8. Prova di recupero 2: muscolo dalle misure del corpo (11/12/2026, `test/fenotipo_recupero2.js` → `test/fenotipo-recupero2.json`)

- **Impostazione:** 12.000 ciclisti virtuali, 300 casi. Osservabili: sprint, 5 minuti, FTP, più il muscolo stimato dalle misure del corpo con l'errore trovato su NHANES. In un caso il ciclista ha più muscolo di quanto dicono le sue misure, e la stima non lo sa.

| Caso | Fibre lente | Capacità aerobica | VO₂max |
|---|---|---|---|
| e) muscolo ±5,5% (altezza, peso, sesso, età) | **stimabili** (DS 0,41; copertura 0,78; r 0,90) | no (0,59) | sì |
| f) ±3,9% (+ polpaccio e vita) | **stimabili** (0,35; r 0,93) | no | sì |
| g) ±8% (errore più grande negli atleti, ipotesi) | **stimabili** (0,46; r 0,89) | no | sì |
| h) ±5,5%, ma il ciclista ha il 10% di muscolo in più del previsto | **sbagliate senza accorgersene**: −6,5 punti di fibre lente, copertura 0,49 | no | sì |
| i) come e) + cadenza dello sprint | stimabili (0,33; r 0,93) | no | sì |

- **Conclusioni** (limite superiore: il modello è "vero"):
  - le fibre si stimano senza metro, dalle sole misure del corpo, anche con un errore dell'8% sul muscolo;
  - il rischio è lo scostamento sistematico: con più muscolo del previsto, lo sprint forte viene attribuito a fibre veloci e l'intervallo non lo copre. Negli atleti è plausibile (velocisti, A6);
  - la capacità aerobica non si separa mai.
- **Cosa serve:** verificare su ciclisti veri quanto il muscolo si discosta da quello previsto dalle misure (Jeppesen 2024 ha la DXA delle gambe). Nella pagina, finché non c'è questa verifica, l'intervallo delle fibre va allargato per tenere conto dello scostamento, oppure si chiede di misurare polpaccio e coscia come controllo.

## 9. I legami MISURATI (studi con biopsia o imaging) e cosa permettono sul singolo ciclista (11/12/2026)

Correzione di metodo (Jean, 11/12): l'idea è ricavare i legami da **dati veri** in cui muscolo, potenza, curva e, dove c'è, fibre, VO₂max ed estrazione sono misurati insieme, non da prove sul nostro modello sintetico. Le prove di recupero (§6, §8) dicono solo che cosa il nostro modello ritrova di sé stesso.

**I legami misurati sono in `test/fenotipo-correlazioni.json` (fonti PubMed con DOI). In sintesi:**

| Legame | Misura | Fonte |
|---|---|---|
| volume magro della gamba → potenza di picco | r 0,92 (n 14) | Pearson et al. 2006 |
| massa magra delle gambe (DXA) → potenza di picco / media in 30 s | 46% / 67,5% della varianza (n 61) | Galvan-Alvarez et al. 2024 |
| fibre veloci → potenza di picco, **oltre** alla massa magra | solo +4,3% (media +2,1%) | Galvan-Alvarez et al. 2024 |
| muscolo della coscia → coppia contro cadenza | coppia per litro = 61,7 − 0,234 × cadenza (r 0,99, n 13) | McCartney et al. 1983 |
| fibre veloci → **cadenza ottimale** dello sprint | r 0,80 (n 14); r 0,88 (n 10) | Pearson 2006; Hautier 1996 |
| VO₂max → calo di potenza in 30 s | r −0,69 (n 13) | McCartney et al. 1983 |
| capacità respiratoria del muscolo → soglia in % del VO₂max | r 0,83 | Ivy et al. 1980 |
| fibre lente → soglia in % del VO₂max | r 0,70 | Ivy et al. 1980 |
| fibre lente → soglia alta a pari VO₂max | 67% contro 47% di fibre lente; capillari + soglia = 92% della resistenza | Coyle et al. 1988 |
| fibre lente → efficienza | r 0,58–0,85 | Mogensen 2006; Coyle 1992 |
| anni di allenamento → fibre lente | r 0,75 (n 15) | Coyle et al. 1991 |
| allenamento → aumento del VO₂max | da quasi 0 a oltre 1 L/min; ereditabilità 47% | HERITAGE, Bouchard 1999 |

**Cosa ne segue per stimare le fibre di un ciclista.** Varianza di popolazione delle fibre lente: DS circa 15 punti (vasto laterale 15–85%). Incertezza rimasta = 15 × √(1 − r²); più indicatori si combinano supponendo che siano legati tra loro solo attraverso le fibre.

| Che cosa si conosce | Incertezza sulle fibre (DS) |
|---|---|
| niente (popolazione) | ±15 punti |
| potenza di picco, a pari muscolo | ±14,7 (r 0,21: quasi nulla) |
| FTP / 5 minuti (r 0,70 × 0,55 = 0,39) | ±13,8 |
| frazione alla soglia misurata in laboratorio | ±10,7 |
| **cadenza ottimale dello sprint** | **±7–9** |
| cadenza ottimale + FTP / 5 minuti | ±7,9 |
| cadenza ottimale + frazione misurata | ±7,2 |

**Conclusioni:**
- nei dati veri **il muscolo decide quanta potenza, le fibre a che cadenza**;
- la sola potenza dello sprint quasi non dice nulla sulle fibre. È il contrario di quanto fa il modello della pagina (prove §6 e §8): la pagina sopravvaluta il legame tra fibre e potenza di picco, e va corretta;
- l'indicatore misurabile delle fibre è la **cadenza ottimale dello sprint** (curva coppia-cadenza), che si ricava dai file con potenza e cadenza;
- la parte periferica (capacità respiratoria, capillari) è legata alla soglia in % del VO₂max più delle fibre stesse (r 0,83 contro 0,70), ma senza biopsia resta una grandezza unica.

**Limiti:** studi piccoli (10–61 persone), popolazioni e metodi diversi (ATPasi, MHC, area): i numeri sono ordini di grandezza, non una matrice unica. Nessuno studio misura tutto insieme in ciclisti, tranne quelli con dati non pubblici (Jeppesen 2024).

## 10. Metodo per la cadenza ottimale dai file del ciclista (11/12/2026)

- **Dati:** da uno sprint massimale registrato con potenza e cadenza si calcola la coppia (potenza / velocità angolare) a ogni campione. Sul tratto di massimo sforzo si adattano la retta coppia–cadenza e la parabola potenza–cadenza; il vertice della parabola è la cadenza ottimale. Secondo Gardner et al. 2007 (doi 10.1007/s00421-007-0498-4) il profilo su strada e quello in laboratorio coincidono (velocisti d'élite: 128 ± 7 rpm).
- **Stima delle fibre:** scarto della cadenza ottimale dalla media dei ciclisti allenati (120 ± 8 rpm, Hautier 1996), moltiplicato per r ≈ 0,84 e per la DS di popolazione delle fibre (15 punti). Incertezza ±7–9 punti (§9).
- **Applicato ai dati di Jean** (sprint del 13/07/2026, Strava, 1 Hz): risultato salvato solo in `dati/jean/` per la licenza Strava; è coerente con la calibrazione precedente.
- **Limiti:** 1 Hz invece di dati per pedalata; sprint in piedi da quasi fermo; fatica negli ultimi secondi; riferimento da 10 persone; la cadenza ottimale cala con l'età.
- **Protocollo consigliato:** 2–3 sprint massimali di 6 s da seduto con rapporti diversi (uno partendo a circa 60 rpm con rapporto lungo, uno a circa 90 rpm con rapporto corto), recupero di 5 minuti, potenza e cadenza registrate.

## 11. Schema di Jean (11/12/2026): 1) dati appaiati che abbiamo, 2) correlazioni, 3) confronto con gli studi

### 1. Inventario: quali variabili misurate sulla stessa persona

| Dati | Persone | Misurato sulla stessa persona | Manca |
|---|---|---|---|
| Zenodo | 276 | sesso, età, altezza, massa, grasso, **massa magra**, Hb, VO₂max, FC massima, soglia del lattato, 2 e 4 mmol, **potenza massima del test (~5 min)**, VO₂/FC/lattato per gradino | sprint, 1 min, muscolo delle gambe, fibre |
| Queensland | 12 | VO₂ ed EMG a 5 cadenze × 3 selle, cadenza libera | misure del corpo per persona, potenza massimale, fibre |
| Clancy | 16 | forze ai pedali, cinematica, lunghezze dei segmenti | fisiologia, curva |
| Valencia | 32 | angoli, sesso, cadenza | fisiologia |
| NHANES | 13.587 | misure del corpo, massa magra delle gambe (DXA) | prestazione |
| Jean | 1 | curva completa, cadenza dello sprint, misure del corpo | laboratorio |

**Nessun insieme ha muscolo + potenza a più durate + VO₂max o fibre insieme.** Si può studiare su dati appaiati solo il lato aerobico (Zenodo). Lo sprint e il minuto in rapporto al muscolo esistono solo negli studi pubblicati.

### 2. Correlazioni su Zenodo per kg di massa magra (`test/zenodo_per_muscolo.py` → `test/zenodo-per-muscolo.json`)

Spearman, parziali per sesso ed età, IC95 bootstrap; n 267–276.

| Coppia | r (IC95) | uomini |
|---|---|---|
| frazione alla soglia ~ efficienza lorda | −0,10 (−0,22; 0,02) | −0,17 |
| frazione ~ VO₂max per kg di massa magra | −0,03 (−0,15; 0,09) | −0,08 |
| frazione ~ soglia / potenza massima | 0,63 (0,54; 0,71) | 0,64 |
| VO₂max per kg magra ~ impulso di O₂ per kg magra | **0,85** (0,80; 0,89) | 0,86 |
| VO₂max per kg magra ~ Hb (concentrazione) | −0,05 (−0,17; 0,08) | −0,11 |
| VO₂max per kg magra ~ età | −0,28 (−0,38; −0,16) | −0,22 |
| VO₂max per kg magra ~ efficienza | −0,27 (−0,38; −0,13) | −0,17 |
| VO₂max per kg magra ~ massa magra | −0,26 (−0,37; −0,14) | −0,32 |
| VO₂max per kg magra ~ grasso | −0,26 (−0,36; −0,14) | −0,39 |
| soglia per kg magra ~ VO₂max per kg magra / ~ frazione | 0,59 / 0,48 | 0,65 / 0,40 |

Valori tipici (P10/50/90): VO₂max per kg di massa magra 65 / 73 / 84 mL/min; potenza massima per kg magra 4,8 / 5,5 / 6,2 W; soglia per kg magra 3,8 / 4,5 / 5,0 W.

### 3. Confronto con gli studi pubblicati

| Ipotesi | Atteso dagli studi | Zenodo | Esito |
|---|---|---|---|
| frazione ed efficienza dipendono entrambe dalle fibre lente | se così, r ≈ 0,70 × 0,75 ≈ +0,5 (Ivy 1980; Coyle 1992) | −0,10 | **non confermata**: un unico "fattore fibre" comune non si vede |
| la frazione è indipendente dal VO₂max | Coyle 1988: soglia 66% contro 82% a pari VO₂max | −0,03 | **confermata** |
| VO₂max ed efficienza sono inversi | Lucía 2002 (11 professionisti): r −0,64 / −0,72 | −0,27 | **stessa direzione**, più debole (popolazione più varia) |
| il VO₂max segue l'Hb | Prommer 2018: massa di Hb r 0,94; la concentrazione no | −0,05 (concentrazione) | coerente: serve la massa di Hb, non la concentrazione |
| il VO₂max per kg di muscolo è soprattutto centrale | Fick | impulso di O₂ per kg magra r 0,85 | coerente |

**Conclusioni (dati appaiati veri):**
- per kg di muscolo esistono almeno **due assi aerobici indipendenti**:
  1. quanto O₂ consuma al massimo ogni kg di muscolo, soprattutto apporto centrale (gittata);
  2. quanta parte se ne sostiene, cioè la frazione (periferia: mitocondri, capillari).
  Nella curva corrispondono a 5 min per kg di muscolo e al rapporto 60 min / 5 min;
- l'idea di un solo "tipo di fibra" che spieghi insieme frazione ed efficienza non regge in questi 270 ciclisti;
- **limiti:** gradini di durata non nota (efficienza non a stato stabile); massa magra totale, non delle gambe; nessuna misura di fibre.

## 12. Si possono costruire le 4 colonne dagli studi? Mappa delle coppie per una meta-analisi (MASEM) (11/12/2026)

Idea di Jean: se gli studi riportano solo una parte delle coppie, ma con una colonna in comune, si possono unire (meta-analisi di matrici di correlazione, MASEM, l'equivalente della network meta-analisi per le correlazioni; MCMC o bootstrap per l'incertezza) e stimare anche le correlazioni indirette.

**Regole fissate prima di cercare:**
- una correlazione mai osservata direttamente non si ricava da due coppie con una colonna in comune: è solo limitata. Esempio: fibre ~ quota di soglia 0,70 e quota ~ VO₂max per kg −0,03 lasciano fibre ~ VO₂max tra −0,73 e +0,69. Un numero preciso esce solo assumendo l'indipendenza condizionata, cioè l'ipotesi da dimostrare;
- quindi ogni coppia deve comparire in almeno uno studio, meglio in più di uno;
- MCMC e bootstrap danno l'incertezza, non aggiungono persone.

**Ricerca su PubMed** (11/12/2026, abstract; colonne: M muscolo delle gambe, P potenza a varie durate, V VO₂max, F % fibre lente):

| Coppia | Studi trovati (n) | r negli abstract | Giudizio |
|---|---|---|---|
| M–P | Pearson 2006 (14), Galvan-Alvarez 2024 (61), Zenodo (276, massa magra totale) | 0,92; R² 0,46 (picco) e 0,68 (30 s) | coperta bene |
| M–V | Zenodo (276) e molti altri | — | coperta bene |
| P–V | Zenodo (276), Coyle 1991 (15) | — | coperta bene |
| F–P sprint e cadenza | Hautier 1996 (10), Pearson 2006 (14), Galvan-Alvarez 2024 (61), Tesch 1985 (13) | 0,88 e 0,80 sulla cadenza ottimale; solo 2–4% di varianza della potenza oltre al muscolo | coperta, campioni piccoli |
| F–P soglia e potenza critica | Mitchell 2018 (14), Farina 2006 (10), Ivy 1980 | 0,79 (CP); R² 0,77 (potenza alla soglia); 0,70–0,74 | coperta, campioni piccoli, **confusa dall'allenamento** (Coyle 1991: anni di allenamento ~ % fibre lente r 0,75) |
| F–P un'ora e potenza massima | Hopker 2013 (40), Segerström 2011 (39), Farina 2006 (10) | nessun effetto delle fibre sulla prestazione (Hopker); contributo piccolo (Segerström); R² 0,42 (Farina) | **risultati discordanti** |
| F–V | Farina 2006 (10), Segerström 2011 (39), Stuart 2013 (39), Simoneau e Bouchard 1995 (348), HERITAGE (78) | r quasi mai nell'abstract | esiste; i numeri sono solo nei testi completi |
| **F–M** | Galvan-Alvarez 2024 e Pearson 2006 hanno entrambe le misure; Sinha-Hikim 2002 (39): il testosterone aumenta il volume ma non cambia le quote di fibre; D'Antona 2006 (5+5): nei culturisti più fibre 2X | **nessun r nell'abstract** | **buco**: da cercare nei testi completi |
| F–efficienza (extra) | Coyle 1992 e Horowitz 1994 (sì); Hopker 2013 (40) e HERITAGE 2025 (78) (no) | — | discordante; il nostro Zenodo (−0,10) sta con Hopker e HERITAGE |

Fonti (PubMed): Farina 2006 doi 10.1016/j.jelekin.2006.03.003; Mitchell 2018 doi 10.1152/japplphysiol.01126.2017; Hopker 2013 doi 10.1152/japplphysiol.00361.2013; Segerström 2011 doi 10.1519/JSC.0b013e31820238c5; Stuart 2013 doi 10.1210/jc.2012-3876; Simoneau e Bouchard 1995 doi 10.1002/j.1550-8528.1995.tb00117.x; Tremblay 2025 (HERITAGE) doi 10.14814/phy2.70626; Coyle 1991 PMID 1997818; Horowitz 1994 doi 10.1055/s-2007-1021038; Tesch 1985 doi 10.1007/BF00426139; Sinha-Hikim 2002 doi 10.1152/ajpendo.00502.2001; D'Antona 2006 doi 10.1113/jphysiol.2005.101642; Galvan-Alvarez 2024 doi 10.1111/sms.14545; le altre in §9.

**Quanto guadagnerebbe il calcolo inverso.** Le fibre lente hanno deviazione standard di circa 10–13 punti (Simoneau e Bouchard 1995: 38,6 ± 10,3 e ± 13,4 negli uomini).
- Con la sola cadenza ottimale (r 0,80–0,88) l'errore resta di circa ±6–7 punti.
- Aggiungendo la soglia (r 0,70–0,79) si scenderebbe a ±4–5 punti **solo se** cadenza e soglia portano informazioni indipendenti sulle fibre. Ma la correlazione tra cadenza ottimale e soglia non è misurata in nessuno studio trovato: è proprio una casella mancante.
- Il legame tra fibre e soglia è in parte allenamento, non tipo di muscolo.

**Giudizio (11/12/2026): per ora non ha senso.** La rete è collegata, ma la riga delle fibre poggerebbe su 5–8 studi da 10–40 persone. Questi studi sono:
- eterogenei: istochimica o MHC, sedentari, anziani, élite;
- discordanti su prestazione ed efficienza;
- senza la coppia F–M negli abstract.

Il guadagno atteso rispetto alla sola cadenza (±6–7 punti) è piccolo e dipende da una casella non osservata. Potrebbe valere come articolo di sintesi, dopo aver estratto i testi completi (circa 10 studi), non come stima per la pagina.

**Conseguenza (decisione di Jean, 11/12):** si torna al modello fisiologico di base già fattibile. Si tolgono o si etichettano le stime fuorvianti della pagina e si riprende Moco.

Le stime fuorvianti trovate con questa ricerca:
- le **fibre lente ricavate dalla potenza di picco dello sprint**, oggi in `calibrate()` di `index.html`. La potenza di picco dipende dal muscolo: le fibre ne spiegano il 2–4%. Le fibre si leggono solo dalla cadenza ottimale;
- la **"capacità aerobica del muscolo (mitocondri equivalenti)"**: con i soli watt non si separa dal VO₂max (lo dice già la pagina). I dati veri danno come grandezza sostenibile la frazione del VO₂max, non i mitocondri;
- l'**efficienza più alta con più fibre lente** (`eTyp = 0,85 + 0,3 × slow`, da Coyle 1992): non confermata da Hopker 2013, HERITAGE 2025 e Zenodo.
