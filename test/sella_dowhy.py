"""DoWhy sull'effetto della sella nel modello (dati da test/sella-dataset.js).
Trattamenti: 'alta' (mm sopra la sella di LeMond) e 'bassa' (mm sotto); esito: variazione della soglia (%).
Cause comuni (corpo e bici): altezza, cavallo, massa, pedivella, coscia, fibre lente, cadenza, arretramento.
Riferimento: spostamenti di ~±4% dell'altezza sella (~±30 mm) costano pochi punti percentuali (Price e Donne 1997; Bini et al. 2011).
Uso: python -I test/sella_dowhy.py sella.csv [etichetta]"""
import sys, warnings, logging
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING); sys.stdout.reconfigure(encoding="utf-8")
from dowhy import CausalModel
d = pd.read_csv(sys.argv[1]); lab = sys.argv[2] if len(sys.argv) > 2 else ""
C = ["h", "ins", "mass", "crank", "thigh", "slow", "cad", "setback"]
print(f"{lab}: {len(d)} atleti virtuali")
for t, other in (("alta", "bassa"), ("bassa", "alta")):
    G = "digraph {" + " ".join(f"{c} -> dftp; {c} -> {t};" for c in C) + f" {other} -> dftp; {t} -> dftp; }}"
    m = CausalModel(data=d, treatment=t, outcome="dftp", graph=G); e = m.identify_effect(proceed_when_unidentifiable=True)
    est = m.estimate_effect(e, method_name="backdoor.linear_regression", control_value=0, treatment_value=30)
    r1 = m.refute_estimate(e, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=30)
    r2 = m.refute_estimate(e, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=30)
    print(f"  sella {t} di 30 mm: soglia {est.value:+.2f}% · placebo {r1.new_effect:+.2f} · sottocampione {r2.new_effect:+.2f}")
for lo, hi in ((-40, -25), (-25, -10), (-10, 10), (10, 25), (25, 40)):   # forma della relazione (media per fascia)
    s = d[(d.d >= lo) & (d.d < hi)]; print(f"  spostamento {lo:+d}…{hi:+d} mm: soglia {s.dftp.mean():+.2f}% (n {len(s)}), ginocchio in basso {s.knee.mean():.0f}°")
