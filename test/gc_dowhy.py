"""Grafo causale e DoWhy sul potenziale (GoldenCheetah OpenData, righe da gc_intensita.py --csv).
Domanda: quanto cambia il miglior 20 minuti (W/kg) se lo stesso ciclista si allena più ore? do(log ore + log 2).
Grafo: età → ore, età → potenza; intensità (quote L3, L4, L5+) → potenza, e legata alle ore; talento e tratti fissi
del ciclista (non osservati) → ore e potenza: si tolgono con gli effetti fissi (si sottrae la media di ogni atleta).
Stima: backdoor, regressione lineare. Refutazioni: placebo, causa comune casuale, sottocampione 80%, confondente nascosto.
Uso: python -I test/gc_dowhy.py righe.csv out.txt"""
import sys, warnings, logging
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
sys.stdout.reconfigure(encoding="utf-8")
from dowhy import CausalModel
d = pd.read_csv(sys.argv[1]).dropna(subset=["age"])
d["logh"] = np.log(d["h"])
out = []
def say(s): print(s); out.append(s)
say(f"{len(d)} anni-atleta con età, {d['id'].nunique()} ciclisti uomini")
G = """digraph { age -> logh; age -> y; L3 -> y; L4 -> y; L5 -> y; L3 -> logh; L4 -> logh; L5 -> logh; logh -> y; }"""
for y, lab in [("p20m", "20 min"), ("p5m", "5 min"), ("p1m", "1 min"), ("p5s", "5 s")]:
    for kind in ["dentro lo stesso ciclista", "tra ciclisti diversi"]:
        x = d[["id", "logh", "age", "L3", "L4", "L5", y]].copy().rename(columns={y: "y"})
        if kind.startswith("dentro"):
            x = x[x.groupby("id")["id"].transform("size") >= 2]
            for c in ["logh", "age", "L3", "L4", "L5", "y"]: x[c] = x[c] - x.groupby("id")[c].transform("mean")
        m = CausalModel(data=x, treatment="logh", outcome="y", graph=G)
        e = m.identify_effect(proceed_when_unidentifiable=True)
        est = m.estimate_effect(e, method_name="backdoor.linear_regression", control_value=0, treatment_value=np.log(2))
        line = f"{lab}, {kind} (n {len(x)}): raddoppio delle ore {est.value:+.2f} W/kg"
        if y == "p20m":
            r1 = m.refute_estimate(e, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=50)
            r2 = m.refute_estimate(e, est, method_name="random_common_cause", num_simulations=50)
            r3 = m.refute_estimate(e, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=50)
            line += f" · placebo {r1.new_effect:+.2f} · causa casuale {r2.new_effect:+.2f} · sottocampione {r3.new_effect:+.2f}"
            if kind.startswith("dentro"):
                for s in [0.05, 0.1, 0.2]:   # confondente nascosto che sposta ore e potenza di s deviazioni standard
                    r4 = m.refute_estimate(e, est, method_name="add_unobserved_common_cause", confounders_effect_on_treatment="linear",
                                           confounders_effect_on_outcome="linear", effect_strength_on_treatment=s, effect_strength_on_outcome=s)
                    line += f" · nascosto {s:.2f} → {r4.new_effect:+.2f}"
        say(line)
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out) + "\n")
