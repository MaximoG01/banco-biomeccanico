"""Fasi muscolari da OpenSim Moco (Clancy et al. 2023) per il modello: attivazione media di ogni gruppo lungo il giro
(72 punti, 0° = punto morto superiore) a 60–120 rpm, media dei 3 carichi. Ogni condizione si normalizza sul massimo
fra tutti i gruppi (si conservano le ampiezze relative tra muscoli). Costruzione: ciclisti Moco 1–4; verifica: 5–6.
Uso: python -I test/fasi_opensim.py <cartella SimulationData> <uscita.json>"""
import sys, os, glob, json, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, out = sys.argv[1], sys.argv[2]
N = 72
GROUPS = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"],
          "rf": ["recfem"], "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
CADS = [60, 70, 80, 90, 100, 110, 120]
def load(f):
    L = open(f, encoding="utf-8").read().splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split("\t"); d = np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()]); col = {k: j for j, k in enumerate(cols)}
    rs = lambda yv: np.interp(np.arange(N) / N, np.linspace(0, 1, len(yv), endpoint=False), yv, period=1)
    A = {g: rs(np.mean([d[:, col[f"/forceset/{m}_r/activation"]] for m in ms], axis=0)) for g, ms in GROUPS.items()}
    mx = max(a.max() for a in A.values()); return {g: a / mx for g, a in A.items()}
res = {"cad": CADS, "train": {}, "test": {}, "n": {}}
for part, ids in (("train", [1, 2, 3, 4]), ("test", [5, 6])):
    for c in CADS:
        fs = []
        for pid in ids:
            for load_ in (10, 30, 50):
                for name in (f"qtm_{load_}_{c}rInverseSolution.sto", f"qtm_{load_}_{c}InverseSolution.sto"):
                    f = os.path.join(root, f"Participant_{pid}", "Sim_solution", name)
                    if os.path.exists(f): fs.append(load(f)); break
        res["n"][f"{part}_{c}"] = len(fs)
        res[part][str(c)] = {g: [round(float(x), 3) for x in np.mean([a[g] for a in fs], axis=0)] for g in GROUPS}
json.dump(res, open(out, "w", encoding="utf-8"))
print("condizioni per cadenza:", res["n"])
for g in GROUPS:   # quanto le fasi dei ciclisti 1–4 somigliano a quelle dei ciclisti 5–6 (r) a ogni cadenza
    print(g.ljust(5), " ".join(f"{c}:{np.corrcoef(res['train'][str(c)][g], res['test'][str(c)][g])[0, 1]:.2f}" for c in CADS))
