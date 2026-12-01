"""Perché l'errore della generalizzazione (test/generalizza.py) è così grande, e se un modello non lineare fa meglio (richiesta di Jean, 1/12/2026).
Dati: libreria dei 16 ciclisti (OpenSim/Moco, Clancy 2023): potenza netta di ogni gruppo muscolare a ogni 5° di pedivella.
Verifica uguale per tutti i modelli: "lascia fuori uno" sui ciclisti (si allena sui 15, si prevede il sedicesimo mai visto).
Errore = RMS per grado / RMS della curva vera (come in generalizza.py), più l'errore sul lavoro netto del giro (W).
Modelli:
  media        curva media degli altri 15 (nessuna informazione sul ciclista)
  lineare      a(θ) + b(θ)·carico (quello attuale "solo carico")
  proporz.     curva media per watt × carico del ciclista (passa per lo zero)
  ridge+car.   carico + 6 caratteristiche con priore (λ scelto sui 15, annidato)
  GB           gradient boosting (sklearn): righe = ciclista × grado; ingressi sen θ, cos θ, carico, 6 caratteristiche
  vicino       il ciclista più simile (carico e caratteristiche standardizzate), curva riportata al carico per proporzione
Scomposizione dell'errore del modello lineare:
  fase         errore se si potesse spostare la curva prevista del ritardo migliore (±30°): quanto conta il "quando"
  ampiezza     errore se si conoscesse l'ampiezza giusta (curva prevista riscalata al meglio): quanto conta il "quanto"
Uso: python -I test/confronto_regressioni.py <libreria-opensim.json> <uscita.json>"""
import sys, json, warnings
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
L = json.load(open(sys.argv[1], encoding="utf-8"))["ciclisti"]; riders = sorted(L); n = len(riders)
muscles = sorted(L[riders[0]]["muscoli"])
COV = ["cadenza_rpm", "ginocchio_in_basso_deg", "anca_media_deg", "busto_deg", "massa_kg", "pedivella_mm"]
GR = {"vasti": ["vaslat140", "vasmed", "vasint"], "retto femorale": ["recfem"], "grande gluteo": ["glmax1", "glmax2", "glmax3"], "ileopsoas": ["iliacus", "psoas"],
      "ischiocrurali": ["bflh140", "semimem", "semiten"], "bicipite capo breve": ["bfsh140"], "sartorio": ["sart"], "gastrocnemio": ["gasmed", "gaslat140"],
      "soleo": ["soleus"], "tibiale anteriore": ["tibant"], "adduttori": ["addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx", "grac"]}
Y = {g: np.array([sum(np.array(L[p]["muscoli"][m]["W"]) for m in ms) for p in riders]) for g, ms in GR.items()}   # 16 × 72
load = np.array([np.mean(L[p]["pedale_W"]) for p in riders]); Z = np.array([[L[p]["ciclista"][k] for k in COV] for p in riders], float)
th = np.radians(np.arange(72) * 5)
def err(pred, y): return np.sqrt(((pred - y) ** 2).mean()) / np.sqrt((y ** 2).mean())
def lin(tr, i, y):
    X = np.c_[np.ones(len(tr)), load[tr]]; B = np.linalg.lstsq(X, y[tr], rcond=None)[0]; return np.array([1, load[i]]) @ B
def ridge(tr, i, y):
    def fitp(tr2, lam):
        mu, sd = Z[tr2].mean(0), Z[tr2].std(0); X = np.c_[np.ones(len(tr2)), load[tr2], (Z[tr2] - mu) / sd]
        B = np.linalg.solve(X.T @ X + np.diag([0, 0] + [lam] * len(COV)), X.T @ y[tr2]); return lambda j: np.r_[1, load[j], (Z[j] - mu) / sd] @ B
    lam = min([1, 3, 10, 30, 100], key=lambda l: np.mean([((fitp([k for k in tr if k != j], l)(j) - y[j]) ** 2).mean() for j in tr]))
    return fitp(tr, lam)(i)
def gb(tr, i, y):
    def rows(js): return np.array([[np.sin(t), np.cos(t), load[j], *Z[j]] for j in js for t in th])
    m = GradientBoostingRegressor(n_estimators=300, learning_rate=0.05, max_depth=3, subsample=0.8, random_state=0)
    m.fit(rows(tr), np.concatenate([y[j] for j in tr])); return m.predict(rows([i]))
def vicino(tr, i, y):
    F = np.c_[load, Z]; mu, sd = F[tr].mean(0), F[tr].std(0); d = (((F[tr] - F[i]) / sd) ** 2).sum(1); j = tr[int(np.argmin(d))]
    return y[j] * load[i] / load[j]
MOD = {"media": lambda tr, i, y: y[tr].mean(0), "lineare": lin, "proporz.": lambda tr, i, y: (y[tr] / load[tr, None]).mean(0) * load[i],
       "ridge+car.": ridge, "GB": gb, "vicino": vicino}
out = {}
print(f"carico dei 16 (W per gamba al pedale): {load.min():.0f}–{load.max():.0f}, media {load.mean():.0f}")
print("\nErrore sul ciclista mai visto (RMS per grado / RMS della curva) · tra parentesi errore sul lavoro netto del giro (W per gamba)")
print(f"{'gruppo':20s}" + "".join(f"{k:>17s}" for k in MOD) + f"{'fase':>8s}{'ampiezza':>10s}{'ritardo°':>9s}")
for g, y in Y.items():
    R = {k: [] for k in MOD}; ph, am, lag = [], [], []
    for i in range(n):
        tr = [j for j in range(n) if j != i]
        for k, f in MOD.items():
            p = f(tr, i, y); R[k].append((err(p, y[i]), p.mean() - y[i].mean()))
        p = lin(tr, i, y)
        sh = min(range(-6, 7), key=lambda s: err(np.roll(p, s), y[i])); ph.append(err(np.roll(p, sh), y[i])); lag.append(abs(sh) * 5)
        a = (p @ y[i]) / (p @ p); am.append(err(a * p, y[i]))
    out[g] = {k: {"errore": round(float(np.mean([e for e, _ in v])), 3), "errore_lavoro_W": round(float(np.mean([abs(w) for _, w in v])), 2)} for k, v in R.items()}
    out[g]["scomposizione_lineare"] = {"con_fase_migliore": round(float(np.mean(ph)), 3), "con_ampiezza_giusta": round(float(np.mean(am)), 3), "ritardo_medio_deg": round(float(np.mean(lag)), 1)}
    print(f"{g:20s}" + "".join(f"{100 * np.mean([e for e, _ in v]):6.0f}% ({np.mean([abs(w) for _, w in v]):4.1f} W)" for v in R.values())
          + f"{100 * np.mean(ph):7.0f}%{100 * np.mean(am):9.0f}%{np.mean(lag):8.0f}")
# variabilità tra i 16 a parità di carico: quanto della differenza tra ciclisti è spiegato dal carico
print("\nQuota della variabilità tra ciclisti (lavoro netto del giro) spiegata dal solo carico, R² fuori campione")
for g, y in Y.items():
    w = y.mean(1); pr = np.array([lin([j for j in range(n) if j != i], i, y).mean() for i in range(n)])
    r2 = 1 - ((pr - w) ** 2).sum() / ((w - w.mean()) ** 2).sum(); out[g]["R2_lavoro_solo_carico"] = round(float(r2), 2)
    print(f"  {g:20s} lavoro medio {w.mean():6.1f} W (DS tra ciclisti {w.std():4.1f})  R² {r2:5.2f}")
json.dump({"fonte": "test/libreria-opensim.json", "carico_W": [round(float(x), 1) for x in load], "modelli": list(MOD), "risultati": out},
          open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("scritto", sys.argv[2])
