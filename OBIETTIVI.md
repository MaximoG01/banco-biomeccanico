# Memo degli obiettivi — Banco biomeccanico ciclista

28/11/2026 · Jean · aggiornato il 29/11/2026 e l'8/12/2026 (nuova impostazione)

Questo memo raccoglie **tutti** gli obiettivi dichiarati, anche quelli non ancora fattibili, con lo stato di fattibilità e cosa servirebbe. Le specifiche tecniche sono in SPECS.md.

Legenda: ✅ fattibile ora · 🟡 fattibile con dati o lavoro in più · 🟠 richiede team o competenze esterne · 🔴 bloccato da vincoli esterni

---

## Impostazione dell'8/12/2026 (decisa con Jean, sostituisce la visione "tutto in uno")

**Obiettivo principale: un bike fit predittivo con Moco.** Partendo dalle misure del corpo del ciclista (antropometria) e della bici, un modello muscoloscheletrico
scalato su di lui **prevede** come pedalerà con un certo assetto: angoli, lavoro dei gruppi muscolari, carichi articolari. Si possono confrontare assetti diversi
("cosa succede se"). La novità ipotizzata: nei prodotti commerciali la simulazione muscolare per il bike fit non c'è (ricerca rapida dell'8/12; da confermare con la
ricerca di mercato); le app video confrontano angoli con intervalli di riferimento. Uso pensato: amatori e semi-pro.

**Fisiologia e allenamento: modelli esistenti collegati, non nostri.** Modelli standard e validati (potenza critica e W′, profilo potenza–durata, volume di allenamento)
per dare un quadro più ampio, senza pretese di novità: il mercato (WKO, Xert, INSCYD, intervals.icu, centri di preparazione) è già avanti. Solo grandezze misurabili o
formule con fonte; fibre e mitocondri escono dal calcolo (al più variabili latenti da interpretare).

**Niente ponte diretto muscolo per muscolo tra assetto e FTP.** Dentro intervalli ragionevoli l'assetto sposta l'efficienza di pochi punti percentuali, il corpo
si adatta, l'allenamento pesa molto di più. Un eventuale ponte solo empirico (efficienza misurata negli studi) e solo se l'effetto conta.

**Ordine di lavoro.**
1. Ricerca di mercato e di letteratura sul bike fit: cosa esiste, come si valida, se qualcuno simula i muscoli; banche dati mancanti.
2. Motore Moco affidabile: un modello che converge sempre e in fretta (oggi: modello semplice tipo Park 2022 converge in 15 minuti; Clancy dettagliato non ancora).
   Binario principale = modello semplice adattato al ciclista; Clancy = riferimento di ricerca, prove brevi e a tempo.
3. Validazione: P06 (V1–V3), poi gli studi con l'assetto cambiato (Queensland sella, studi sulla pedivella, Valencia arretramento).
4. Scala dal corpo: modello scalato dalle sole misure antropometriche (senza marker) e verifica su Clancy (16 ciclisti con modelli scalati dai marker).
5. Pagina: simulatore "cosa succede se" e collegamento ai modelli fisiologici standard; togliere o etichettare come stime le parti congetturali (sprint dal modello
   a 8 gruppi, fibre, mitocondri).

**Punto di decisione.** Si va avanti su ciò che è nuovo e verificabile; se la ricerca di mercato mostra che esiste già, o la validazione non regge, si ferma o resta
uno strumento personale. Riferimento di metodo: Hicks et al. 2015 (doi 10.1115/1.4029304).

---

## Visione (28/11/2026, superata dall'impostazione dell'8/12)

Uno strumento che, partendo da ciò che un ciclista conosce (dati Garmin/Strava, antropometria, misure della bici), gli restituisca una bici ottimizzata, una stima dei valori che non conosce, il proprio potenziale e indicazioni di allenamento — con limiti e incertezze sempre dichiarati. Interessante sia per studio sia, eventualmente, a scopo commerciale.

---

## Obiettivi per l'atleta

| # | Obiettivo | Stato | Note |
|---|---|---|---|
| A1 | Inserire FTP, potenza massima, VO₂max (anche stimato) | ✅ | input manuale |
| A2 | Inserire antropometria e misure bici standard con riferimenti chiari | ✅ | vedi SPECS §3 |
| A3 | Ottimizzazione biomeccanica con confronto in watt | ✅ | il guadagno in watt dipende da un modello ancora da validare |
| A4 | Stima dei valori mancanti (VO₂max, FTP) | ✅ | FTP da 20 min (0,905 × P20, 0,86–0,95), VO₂max da 5 min (ACSM, ±10%), VO₂max ricavato dalla FTP nella pagina; la potenza massima non è stimabile in modo affidabile |
| A5 | Fibre lente e capacità aerobica del singolo atleta | 🟡 | intervalli + profilo (veloce/mista/endurance); con VO₂max noto la frazione sostenibile; sprint in piedi/seduto dichiarato |
| A6 | Potenziale in base al volume di allenamento | ✅ prima versione | GoldenCheetah: percentile al proprio volume e atteso con più ore (dentro lo stesso ciclista); DoWhy +0,42 W/kg sui 20 min per raddoppio delle ore |
| A7 | Indicazioni sul tipo di allenamento | 🟡 | analisi fatta (zone di Coggan, GoldenCheetah): nessun effetto robusto dell'intensità con CP aggiornata, solo il volume; indicazioni generali, non mediche |
| A8 | Import automatico da Strava/Garmin | ✅ alternativa | API vietate per IA/ML (Strava) o da approvare (Garmin); fatto il caricamento dei propri file FIT/CSV/activities.csv nel browser |

## Obiettivi di metodo

| # | Obiettivo | Stato |
|---|---|---|
| M1 | Modello muscolare e fisiologico corretto e testato | 🟡 in corso |
| M2 | Ogni parametro con fonte o etichetta "stimato" | ✅ fatto per la versione attuale |
| M3 | Calibrazione inversa (dai dati agli intervalli dei parametri) | ✅ |
| M4 | Grafo causale e DoWhy sul modello del potenziale | 🟡 prima versione (test/gc_dowhy.py) |
| M5 | Metodo riutilizzabile come skill generica per altri studi biomeccanici | 🟡 dopo M1–M3 |

## Obiettivi di prodotto

| # | Obiettivo | Stato | Costo indicativo (stima grezza) |
|---|---|---|---|
| P1 | Pagina pubblica statica (GitHub Pages), calcoli nel browser | ✅ | dominio ~10–20 €/anno |
| P2 | 4 lingue (ES/EN/CA/IT) | ✅ | — |
| P3 | Account privato, server, cifratura | 🟠 | sviluppo: migliaia–decine di migliaia di €; hosting 20–200 €/mese |
| P4 | Uso di dati sanitari per previsioni | 🟠 | consulenza privacy/legale (GDPR art. 9) |
| P5 | Elaborazione ML lato server | 🟠 | come P3 |
| P6 | Valutazione commerciale | aperto | prima validare interesse e accuratezza |

I costi sono ordini di grandezza, non preventivi.

---

## Domande aperte

1. Che accuratezza minima serve perché A4–A6 siano utili? (proposta: dichiarare l'errore e non mostrare valori sotto una soglia di affidabilità)
2. Il progetto può diventare il TFM di un master in data science a Barcellona?
3. Chi fa da cofondatore tecnico se si arriva a P3?
4. Commerciale o open source/ricerca?

## Risorse a Barcellona da valutare
- Master in data science (UB) come contesto per la fase 3.
- INEFC (scienze dello sport) per validazione e dati di laboratorio.
- Barcelona Activa per supporto a progetti d'impresa.
- Cluster dell'industria sportiva catalana (INDESCAT).
(da verificare condizioni e contatti)
