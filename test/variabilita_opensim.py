"""Variabilità tra ciclisti nella copia di OpenSim (16 ciclisti): le differenze di attivazione si spiegano con qualcosa che il banco conosce?
Candidati per ciclista: coppia media (sempre), cadenza, angolo del ginocchio in basso (altezza sella), angolo medio dell'anca (busto/bacino),
escursione della caviglia (ankling), tutti dalla cinematica di OpenSim. Modello per ogni punto del giro: attivazione = a + b·coppia (+ c·x).
Verifica "lascia fuori uno": si stima su 15, si prevede il sedicesimo; si tiene una variabile solo se riduce l'errore di almeno il 10%.
Uso: python -I test/variabilita_opensim.py <cartella progetto con gli zip> <os16.json> <uscita.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))
root, osj, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = [sys.argv[0], root, osj, os.devnull]                     # riuso le funzioni di copia_opensim.py (crank, binned)
import importlib.util
spec = importlib.util.spec_from_file_location("cop", os.path.join(os.path.dirname(__file__), "copia_opensim.py"))
src = open(spec.origin, encoding="utf-8").read().split("tr = [p for p in riders")[0]   # solo la parte che legge i dati
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
OS, A, T, riders = ns["OS"], ns["A"], ns["T"], ns["riders"]
GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
         "ilio": ["iliacus", "psoas"], "sart": ["sart"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
X = {}
for p in riders:
    s = OS[p]["series"]; X[p] = {"cadenza": OS[p]["cad"], "ginocchio in basso": float(np.min(s["knee"])), "anca media": float(np.mean(s["hip"])), "caviglia (escursione)": float(np.ptp(s["ankle"]))}
CAND = ["cadenza", "ginocchio in basso", "anca media", "caviglia (escursione)"]
def loo(g, covs):
    err = []
    for k, p in enumerate(riders):
        tr = [q for q in riders if q != p]
        Y = np.array([np.mean([A[q][m] for m in GROUP[g]], 0) for q in tr])
        Z = np.array([[1, T[q]] + [X[q][c] for c in covs] for q in tr]); co = np.linalg.lstsq(Z, Y, rcond=None)[0]
        pred = np.array([1, T[p]] + [X[p][c] for c in covs]) @ co; obs = np.mean([A[p][m] for m in GROUP[g]], 0)
        err.append(np.sqrt(((pred - obs) ** 2).mean()) / np.sqrt((obs ** 2).mean()))
    return float(np.mean(err))
print("valori per ciclista:", {c: [round(min(X[p][c] for p in riders), 1), round(max(X[p][c] for p in riders), 1)] for c in CAND})
res = {}
for g in GROUP:
    base = loo(g, []); best, be = [], base
    for c in CAND:
        e = loo(g, [c])
        if e < be * 0.9: best, be = [c], e
    res[g] = {"base": round(base, 3), "covs": best, "err": round(be, 3)}
    print(f"{g:5s}: errore fuori campione solo coppia {100 * base:3.0f}%" + (f" → con {best[0]} {100 * be:3.0f}%" if best else " (nessuna variabile aiuta di almeno il 10%)"))
json.dump({"X": X, "res": res}, open(out, "w", encoding="utf-8"), indent=1)
