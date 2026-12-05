# Architettura del banco

## Due modelli e il ponte (SPECS §2bis)
```
corpo (altezza, cavallo, massa, età, sesso, % grasso) ──► massa muscolare delle gambe (Lee 2000, Janssen 2000)
                                                          │
bici (sella, arretramento, pedivella, busto) ──► angoli ──┼──► A · 40 muscoli copiati da OpenSim/Moco ──► potenza per grado, sprint
                                                          │                                              │
% fibre lente (nascosta, popolazione) ────────────────────┘                                              ▼
                                                                                                curva di potenza 1 s – 60 min
VO₂max, frazione sostenibile ──► B · consumo di O₂ misurato (Zenodo): VO₂ = a + 10,8·W ──► soglia ───────┘   ▲
                                                                                                             │
record dell'utente (file FIT/CSV) ──► fatica: W′ e calo oltre 30 min ─────────────────────────────────────────┘
ponte A→B (assetto → consumo di O₂): da verificare (lab: B7)
```

## Pagine (GitHub Pages, ramo main)
| Pagina | File | Contenuto |
|---|---|---|
| Simulatore | `index.html` (+ `bike3d.js`, `i18n.js`) | nucleo di calcolo `const MODEL = (() => {…})()`, grafici, bike fit, calibrazione sui file; 4 lingue |
| Teoria | `teoria*.html` | generate da `test/teoria_build.py` (4 lingue) |
| Laboratorio | `lab.html` + `lab/ipotesi.json` | albero delle ipotesi, solo italiano |

Tutto il calcolo resta nel browser (GDPR): nessun dato dell'utente esce dalla pagina.

## Dati e script (cartella `test/`)
| Filone | Script | Uscita | Dati di partenza (in `dati/`, fuori da git) |
|---|---|---|---|
| Libreria OpenSim (16 ciclisti) | `libreria_opensim.py`, `os_muscoli.py`, `muscoli_polinomi.py`, `fibre_opensim.py` | `libreria-opensim.json`, `muscoli-opensim.json`, `fibre-opensim.json` | zip di Clancy 2023 (cartella del progetto) |
| Moco (esperimenti) | `moco_pilota.py`, `moco_coda.py`, `moco_controlli.py`, `moco_statica.py`, `esperimenti_moco.py` | `dati/moco/completo/…` | modelli di Clancy |
| Sprint a 40 muscoli | `sprint40_export.js` → `sprint40_lp.py` → `sprint40_valida.py` | `sprint40-valida.json` | studi di sprint (in `sprint40_valida.py`) |
| Modello B | `zenodo_b.py`, `zenodo_b2.py`, `b_confronto_ge.js` | `zenodo-b.json`, `zenodo-b2.json`, `b-confronto-ge.json` | `dati/zenodo-tcd/data_v2.zip` |
| Popolazione e allenamento | `gc_volume.py`, `gc_dowhy.py`, `gc_intensita.py` | (nella pagina: `GC`, `GV`) | GoldenCheetah OpenData |
| Test | `ui_test.py` (Playwright), `profili-pro.js`, `jean-test.js`, `sprint-validazione.js` | — | — |

Ambienti: `.venv` (Python con numpy, scipy, pandas, DoWhy, Playwright); conda `opensim` (OpenSim 4.6, Moco). Node per il nucleo di calcolo (`test/load-model.js` estrae `MODEL` da `index.html`).
