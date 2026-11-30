"""DoWhy sul cambio di assetto, sui 16 ciclisti della libreria OpenSim (test/libreria-opensim.json), SOLO dentro l'intervallo dei 16.
Trattamenti: ginocchio in basso (sella), anca media (arretramento + bacino), busto. Esiti: potenza media del giro per gruppo muscolare (W per gamba)
e lavoro muscolare positivo per watt al pedale (quanto lavoro fanno i muscoli per ogni watt che arriva al pedale).
Grafo: massa → carico; carico, massa, cadenza → angoli e muscoli; busto → anca; angoli → muscoli.
Insiemi di aggiustamento (backdoor): ginocchio | carico, massa, cadenza, anca, busto; anca | carico, massa, cadenza, ginocchio, busto;
busto | carico, massa, cadenza, ginocchio (l'anca è un mediatore del busto e non si aggiusta).
Effetto per +5° (dentro l'intervallo); intervallo 95% bootstrap sui ciclisti; prove di robustezza di DoWhy (placebo, causa casuale, sottocampione).
Uso: python -I test/assetto_dowhy.py <libreria-opensim.json> <uscita.json>"""
import sys, json, warnings, logging
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
from dowhy import CausalModel
sys.stdout.reconfigure(encoding="utf-8")
L = json.load(open(sys.argv[1], encoding="utf-8"))["ciclisti"]; riders = sorted(L)
GR = json.load(open("test/generalizza.json", encoding="utf-8"))["gruppi"]
rows = []
for p in riders:
    c = L[p]["ciclista"]; ped = np.array(L[p]["pedale_W"]); W = {m: np.array(v["W"]) for m, v in L[p]["muscoli"].items()}
    r = {"K": c["ginocchio_in_basso_deg"], "H": c["anca_media_deg"], "B": c["busto_deg"], "Lo": ped.mean(), "M": c["massa_kg"], "C": c["cadenza_rpm"]}
    for g, ms in GR.items(): r[g] = float(sum(W[m] for m in ms).mean())
    r["costo"] = float(sum(np.clip(w, 0, None) for w in W.values()).mean() / ped.mean())
    rows.append(r)
d = pd.DataFrame(rows, index=riders)
G = "digraph { M -> Lo; Lo -> K; Lo -> H; Lo -> B; M -> K; M -> H; M -> B; C -> K; C -> y; Lo -> y; M -> y; B -> H; B -> y; H -> y; K -> y; H -> K; B -> K; }"
ADJ = {"K": ["Lo", "M", "C", "H", "B"], "H": ["Lo", "M", "C", "K", "B"], "B": ["Lo", "M", "C", "K"]}
NAME = {"K": "ginocchio in basso", "H": "anca media", "B": "busto"}
print("Intervallo dei 16 ciclisti: " + " · ".join(f"{NAME[t]} {d[t].min():.1f}–{d[t].max():.1f}°" for t in NAME) + "\n")
rng = np.random.default_rng(3); boots = [rng.integers(0, len(d), len(d)) for _ in range(2000)]
outs = list(GR) + ["costo"]; res = {}; nsig = 0
for t in NAME:
    print(f"=== +5° di {NAME[t]} (a parità di {', '.join({'Lo': 'carico', 'M': 'massa', 'C': 'cadenza', 'K': 'ginocchio', 'H': 'anca', 'B': 'busto'}[a] for a in ADJ[t])})")
    res[t] = {}
    for y in outs:
        x = d[[t] + ADJ[t] + [y]].rename(columns={y: "y"}); g = G if t != "B" else G
        m = CausalModel(data=x.reset_index(drop=True), treatment=t, outcome="y", graph=g.replace("H -> K; B -> K; ", "") if t == "K" else g)
        e = m.identify_effect(proceed_when_unidentifiable=True)
        est = m.estimate_effect(e, method_name="backdoor.linear_regression", control_value=0, treatment_value=5)
        X = np.c_[np.ones(len(x)), x[[t] + ADJ[t]].values]; yy = x["y"].values
        bs = [np.linalg.lstsq(X[b], yy[b], rcond=None)[0][1] * 5 for b in boots if len(set(b)) >= 9]
        lo, hi = np.percentile(bs, [2.5, 97.5]); sig = lo > 0 or hi < 0; nsig += sig
        r1 = m.refute_estimate(e, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=30)
        r2 = m.refute_estimate(e, est, method_name="random_common_cause", num_simulations=30)
        r3 = m.refute_estimate(e, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=30)
        unit = "" if y == "costo" else " W"; base = d[y].mean()
        res[t][y] = {"effetto": round(est.value, 3), "ic95": [round(lo, 3), round(hi, 3)], "media": round(base, 3), "placebo": round(r1.new_effect, 3),
                     "causa_casuale": round(r2.new_effect, 3), "sottocampione": round(r3.new_effect, 3)}
        lab = "lavoro muscolare positivo / pedale" if y == "costo" else y
        print(f"  {lab:34s} {est.value:+6.2f}{unit} ({lo:+.2f}…{hi:+.2f}){' *' if sig else '  '} su {base:.2f}{unit} · placebo {r1.new_effect:+.2f} · causa casuale {r2.new_effect:+.2f} · sottocampione {r3.new_effect:+.2f}")
print(f"\nintervalli che non comprendono 0: {nsig} su {len(NAME) * len(outs)} (per caso se ne aspettano circa {0.05 * len(NAME) * len(outs):.0f})")
json.dump({"fonte": "test/libreria-opensim.json", "intervallo": {t: [round(d[t].min(), 1), round(d[t].max(), 1)] for t in NAME}, "aggiustamento": ADJ, "effetti_per_5_gradi": res},
          open(sys.argv[2], "w", encoding="utf-8"), indent=1)
