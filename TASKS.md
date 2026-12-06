# Cose da fare

Stato: ⏳ in corso · 🔜 prossima · 📋 in coda · ⏸ sospesa · ✅ fatta (le fatte si spostano nel laboratorio, `lab.html`).
Il codice tra parentesi è il nodo del laboratorio.

## Piano deciso da Jean (5/12 sera): implementare tutto il bike fit → ripetere i test → connettere i modelli (A biomeccanico + B fisiologico)

### Fase 1 — Bike fit nel modello a 40 muscoli (caviglia libera, bacino che oscilla solo con sella alta da +1 cm, tendini elastici, criterio Σ volume·attivazione²)
1. ✅ **Altezza della sella** entro ±4 cm (A10, A11): verifiche superate (ginocchio sul vasto misurato Queensland, cadenza preferita 93 contro 95,5). Aperto: sella +10 cm (con peso e inerzia i muscoli non tengono la gamba in qualche punto del giro: diagnosi punto per punto).
2a. ⏸ (A6h scartata con i valori di Lai 2021: servono velocità delle fibre umane misurate a temperatura del corpo) **Sprint con fibre lente e veloci separate** (ipotesi di Jean, 5/12): a potenza massima si reclutano anche le fibre veloci, quindi cresce la quota dei muscoli grossi e veloci; le fibre lente limitano la cadenza per la loro attivazione più lenta. Oggi il modello ha un solo tipo di fibra per muscolo (velocità 10 l0/s, tempi 10/40 ms per tutti). Fonti per le proprietà separate (velocità massima e tempi di attivazione di fibre lente e veloci), ad accesso libero su PMC: Lai et al. 2021 J R Soc Interface (doi 10.1098/rsif.2020.0765, PMC7879759; modello a due fibre nel ciclismo, reclutamento lento→carico, veloce→cadenza) e Dick et al. 2017 J Exp Biol (doi 10.1242/jeb.154807, PMC5450802; modello differenziale a due elementi contrattili, confrontato con l'ecografia). Quota di fibre per muscolo: Clancy/Umberger (variabile nascosta B6). Test: cadenza ottimale dello sprint 120–130 rpm e livello senza tarare.
2. ⏳ **Pedivella** (A12, 6/12: V1 angoli ✓, V3 costo ±5 mm ✓, V2 quota dell'anca 150→190 mm +7,6 punti ✗ (Barratt: piccola), V4 non decisiva; prossimo: bacino che ruota con pedivelle lunghe (Reynolds 2025) e quote per fasi come Barratt, senza tarare) (ipotesi di Jean: la pedivella sfalsa gli angoli ottimali e abbassa la cadenza effettiva; è legata a doppio filo alla cadenza → confrontare anche a pari velocità del pedale e guardare le lunghezze delle fibre rispetto all'ottimo per ogni pedivella) (Jean, 5/12: prima dell'arretramento, perché cambia gli angoli lungo tutto il giro e si decide con l'altezza: allungandola si abbassa la sella). Stesso modello (caviglia libera, bacino solo con sella alta, tendini elastici). Test da fissare prima: (a) sprint: massimo a 145–170 mm, estremi circa −4% (Martin e Spirduso 2001; oggi sbagliato in entrambi i modelli, A6f); (b) potenza submassimale: costo e cadenza preferita al variare della pedivella contro studi con VO₂ misurato (da cercare su PubMed: es. McDaniel 2002, Ferrer-Roca).
3. 📋 **Arretramento INSIEME all'altezza** = posizione dell'anca su un piano (sono legati: arretrare lungo il tubo inclinato equivale ad alzare). Verifica su Valencia (`dati/valencia-arretramento/Dataset setback SR.xlsx`: 32 ciclisti × 3 arretramenti × 2 intensità; ginocchio, anca, caviglia, inclinazione del bacino, spostamenti, cadenza): il modello deve prevedere i cambi di angoli e bacino nello stesso ciclista (margine fissato dalla variabilità di Valencia prima del calcolo). Valencia non ha consumo: il costo resta non verificato per l'arretramento.
4. 📋 **Tacchetta** (posizione avanti/indietro, spessore): nel banco c'è (leva del piede); cercare studi con tacchetta a metà piede e EMG/VO₂ per la verifica.
5. 📋 **Busto** (dalla geometria reale della bici: anca più chiusa con busto basso): cercare studi su posizione del busto e consumo.
6. 📋 **Braccia come appendice** (Jean, 5/12): non muscoli simulati ma geometria e carico. Peso della parte superiore (busto, testa, braccia ≈ metà del corpo) diviso tra sella e mani secondo il busto; braccia come appoggio e trazione (salita, sprint: dichiarato, non simulato); angolo ottimale del gomito e braccio-busto da fonti di bike fit (oggi gomito fisso a 20° in `bikeTrunk`: diventa un intervallo con fonte). Uso: dopo sella (gambe) e busto, gli angoli delle braccia indicano reach del telaio, lunghezza dell'attacco e spessori. Verifica da cercare: studi su posizione delle mani, carico sulla sella, comfort/potenza.

### Fase 2 — Ripetere i test
- Tutte le verifiche dei nodi A6–A11 con la versione finale del modello (sprint: livello, cadenza ottimale, pedivella; cadenza preferita per sella; ginocchio sul vasto; costo della sella contro il consumo Queensland B7).
- Traduzioni del laboratorio (nodi nuovi A2b, A6–A11, B7, B8 ancora solo in italiano): `lab/traduci_ipotesi.py`.

### Fase 3 — Connettere i modelli (ponte A→B, nodo B7)
- Costo muscolare del modello A → consumo di O₂ (modello B: VO₂ = consumo fisso + 10,8·W, Zenodo) → efficienza e soglia; verifica sul consumo misurato in Queensland (sella: +5…+15%; cadenza: minimo 65 rpm) prima di usarlo nella pagina.
- Fick (B8): DO₂ × estrazione al posto dei "mitocondri equivalenti"; fibre come variabile nascosta (B6).
- Poi nella pagina: tabelle precalcolate (il modello a 40 muscoli è troppo pesante per il browser), verificate lasciando fuori un caso; bike fit con altezza/arretramento consigliati, costo dell'assetto dell'utente, cadenza preferita ed economica, limiti dichiarati.

## Altre priorità ancora valide
- 📋 **Fibre come variabile nascosta** (B6), **sesso e % di grasso nella pagina** (D4), **sprint a 40 muscoli nella pagina** quando A6 passa, **grafo causale nella pagina**.

## Sospese
- ⏸ **Moco**: coda in `dati/moco/completo/coda.json`; ripresa con `banco_moco_avvio_automatico.cmd` nella cartella Esecuzione automatica. Il +20 resta provvisorio (A5).
- ⏸ **Moco predittivo** (A7).

## Domande aperte per Jean
- 7 file anomali di Zenodo (A229, A519 formato diverso; A539 VO₂max 6,2; A218, A3005 VO₂max mancante; A3057, A516 %VO₂max mancante): come trattarli?
- Preset "Pro da grandi giri"?
- Permessi: creare `.claude/settings.local.json` (contenuto proposto in chat il 5/12) per evitare i popup.
