"""Test A8a (cadenza di massima economia), A8b (cadenza di minimo sforzo muscolare, EMG MISURATO) e B7 (sella → consumo) sui dati Queensland
(Riveros-Matthey, Connick, Lichtwark, Carroll; dataset doi 10.48610/6413ffe; articolo J R Soc Interface 2026, doi 10.1098/rsif.2026.0006;
licenza: riuso con citazione completa). 12 soggetti × 3 selle (normale, bassa, alta) × 5 cadenze (50–110 rpm).
Schede dei test (scritte prima del calcolo):
  A8a grandezza = cadenza con potenza metabolica (MP, W/kg) minima; confronto = Foss e Hallén 2004 (60–80 rpm), cioè sotto la cadenza libera;
      confutazione = minimo dentro ±5 rpm dalla cadenza libera o assente.
  A8b grandezza = cadenza con sforzo muscolare minimo = media sul giro e sui giri della somma dei quadrati degli EMG degli 8 muscoli
      (criterio J2 di Moco; controllo: somma semplice); confronto = Neptune e Hull 1999 (~90 rpm); confutazione = minimo a più di 10 rpm da 90.
  B7  grandezza = differenza di MP tra selle alla stessa cadenza (stessa persona); confutazione per la previsione 'la sella non cambia il consumo'
      (quella usata oggi nella pagina) = differenza con intervallo che non contiene 0.
IPOTESI DA VERIFICARE con il manoscritto: stessa potenza esterna per la stessa persona a tutte le cadenze e selle (senza questo MP non misura l'economia).
MP: media della seconda metà dei 101 campioni (stato stazionario, ipotesi). Minimo: parabola per soggetto e sella; mediana tra soggetti, IC bootstrap.
Uso: python -I test/queensland_cadenza.py <file .mat> <uscita.json>"""
import sys, json
import numpy as np, scipy.io as sio
sys.stdout.reconfigure(encoding="utf-8")
m = sio.loadmat(sys.argv[1], squeeze_me=True, struct_as_record=False); out = sys.argv[2]
SOG = [f"Subject{i}" for i in range(1, 13)]; SEL = ["LowSaddle", "NormalSaddle", "HighSaddle"]; CAD = [50, 65, 80, 95, 110]
MUS = ['gluteus_maximus', 'vastus_lateralis', 'rectus_femoris', 'biceps_femoris', 'semitendinosus', 'tibialis_anterior', 'soleus', 'medialis_gastrocnemius']
def mp(s, sel, c):
    g = getattr(getattr(getattr(m["Gases"], s), sel), f"rpm{c}"); v = np.asarray(g.MP, float); return float(np.nanmean(v[len(v) // 2:]))
def emg(s, sel, c, p):
    e = getattr(getattr(getattr(m["EMG"], s), sel), f"rpm{c}"); return float(np.nansum([np.nanmean(np.asarray(getattr(e, mu), float) ** p) for mu in MUS]))
def minimo(y):
    a, b, _ = np.polyfit(CAD, y, 2); return -b / (2 * a) if a > 0 else np.nan
res = {"fonte": "Riveros-Matthey et al., dataset doi 10.48610/6413ffe (UQ eSpace, 2024); J R Soc Interface 2026 doi 10.1098/rsif.2026.0006", "selle": {}}
rng = np.random.default_rng(0)
def boot(v):
    v = np.array([x for x in v if np.isfinite(x)]); b = [np.median(rng.choice(v, len(v))) for _ in range(2000)]; return float(np.median(v)), [float(x) for x in np.percentile(b, [2.5, 97.5])], len(v)
for sel in SEL:
    r = {}
    for nome, f in (("MP", lambda s, c: mp(s, sel, c)), ("EMG2", lambda s, c: emg(s, sel, c, 2)), ("EMG1", lambda s, c: emg(s, sel, c, 1))):
        mins = []; curve = []
        for s in SOG:
            try: y = [f(s, c) for c in CAD]; curve.append(y); mins.append(minimo(y))
            except Exception as ex: mins.append(np.nan)
        med, ci, n = boot(mins); r[nome] = {"minimo_rpm": round(med, 1), "IC95": [round(x, 1) for x in ci], "n_con_minimo": n, "media_per_cadenza": [round(float(np.mean([c[i] for c in curve])), 3) for i in range(len(CAD))]}
    res["selle"][sel] = r
    print(f"{sel:13s} minimo MP {r['MP']['minimo_rpm']:.0f} rpm (IC {r['MP']['IC95'][0]:.0f}–{r['MP']['IC95'][1]:.0f}, n {r['MP']['n_con_minimo']}) · minimo EMG² {r['EMG2']['minimo_rpm']:.0f} rpm (IC {r['EMG2']['IC95'][0]:.0f}–{r['EMG2']['IC95'][1]:.0f}, n {r['EMG2']['n_con_minimo']}) · EMG {r['EMG1']['minimo_rpm']:.0f} rpm")
    print(f"   MP medio per cadenza (W/kg): {r['MP']['media_per_cadenza']}")
# B7: sella → consumo, stessa persona e cadenza
print("\nB7: differenza di MP rispetto alla sella normale (W/kg; media e IC95 bootstrap sui soggetti)")
res["B7"] = {}
for sel in ("LowSaddle", "HighSaddle"):
    row = {}
    for c in CAD:
        d = np.array([mp(s, sel, c) - mp(s, "NormalSaddle", c) for s in SOG]); b = [np.mean(rng.choice(d, len(d))) for _ in range(2000)]
        row[c] = {"media": round(float(d.mean()), 3), "IC95": [round(float(x), 3) for x in np.percentile(b, [2.5, 97.5])], "pct": round(float(d.mean() / np.mean([mp(s, 'NormalSaddle', c) for s in SOG]) * 100), 1)}
    res["B7"][sel] = row
    print(f"  {sel:11s} " + " · ".join(f"{c} rpm {v['media']:+.2f} ({v['IC95'][0]:+.2f}…{v['IC95'][1]:+.2f}; {v['pct']:+.1f}%)" for c, v in row.items()))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
