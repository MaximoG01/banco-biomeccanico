"""Passo 1 (seconda parte): formule dei 40 muscoli copiati da OpenSim (test/os_muscoli.py).
Per ogni muscolo: lunghezza muscolo-tendine = polinomio (5° grado per una o due articolazioni, 3° per tre) negli angoli delle sole articolazioni che attraversa;
i bracci di leva sono la derivata (braccio = −dL/dθ), quindi lunghezze e bracci restano coerenti. Ogni ciclista si riporta alla
taglia comune dividendo lunghezze e bracci per (femore + tibia) / media dei 16. Parametri: mediana dei 16 (con la dispersione).
Verifica: R² della lunghezza ed errore RMS dei bracci di leva contro quelli calcolati da OpenSim.
Uso: python -I test/muscoli_polinomi.py <os-muscoli.json> <uscita.json>"""
import sys, json, itertools
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8")); riders = sorted(d)
SEG = {p: d[p]["seg"]["femore"] + d[p]["seg"]["tibia"] for p in riders}; SM = float(np.mean(list(SEG.values())))
names = d[riders[0]]["muscles"]; J = ["hip", "knee", "ankle"]
def terms(cols, deg=3):   # esponenti dei monomi nelle articolazioni attraversate
    return [e for e in itertools.product(range(deg + 1), repeat=len(cols)) if 0 < sum(e) <= deg] + [tuple([0] * len(cols))]
res = {"seg_media": SM, "muscles": {}}; worst = []
for mi, m in enumerate(names):
    Q, L, MA = [], [], []
    for p in riders:
        G = np.array(d[p]["grid"]); s = SM / SEG[p]
        Q.append(np.radians(G[:, :3])); L.append(G[:, 3 + 4 * mi] * s); MA.append(G[:, 4 + 4 * mi: 7 + 4 * mi] * s)
    Q, L, MA = np.vstack(Q), np.concatenate(L), np.vstack(MA)
    cross = [j for j in range(3) if np.abs(MA[:, j]).max() > 0.002]                      # attraversa l'articolazione se il braccio supera 2 mm
    T = terms(cross, 5 if len(cross) <= 2 else 3); X = np.array([[np.prod([Q[n, c] ** e for c, e in zip(cross, t)]) for t in T] for n in range(len(Q))])
    coef = np.linalg.lstsq(X, L, rcond=None)[0]; fit = X @ coef
    r2 = 1 - ((L - fit) ** 2).sum() / ((L - L.mean()) ** 2).sum() if L.std() > 0 else 1.0
    err = []; errc = []
    cyc = (np.degrees(Q[:, 0]) >= 10) & (np.degrees(Q[:, 0]) <= 110) & (np.degrees(Q[:, 1]) >= 15) & (np.degrees(Q[:, 1]) <= 125)   # angoli della pedalata
    for jj, c in enumerate(cross):   # braccio = −dL/dθ dal polinomio
        dX = np.array([[(t[jj] * Q[n, c] ** (t[jj] - 1) if t[jj] > 0 else 0) * np.prod([Q[n, cc] ** e for cc, e in zip(cross, t) if cc != c]) for t in T] for n in range(len(Q))])
        e = -(dX @ coef) - MA[:, c]; err.append(np.sqrt((e ** 2).mean()) * 1000); errc.append(np.sqrt((e[cyc] ** 2).mean()) * 1000)
    par = {k: float(np.median([d[p]["par"][m][k] for p in riders])) for k in ("F0", "l0", "lts", "pen", "vmax")}
    cv = float(np.std([d[p]["par"][m]["F0"] for p in riders]) / par["F0"])
    res["muscles"][m] = {**{k: round(v, 5) for k, v in par.items()}, "F0_cv": round(cv, 3), "joints": [J[c] for c in cross], "terms": [list(t) for t in T],
                         "coef": [round(float(x), 7) for x in coef], "r2": round(float(r2), 4), "ma_rms_mm": [round(float(e), 2) for e in err], "ma_rms_pedalata_mm": [round(float(e), 2) for e in errc]}
    worst.append((max(errc) if errc else 0, m))
    print(f"{m:11s} articolazioni {','.join(J[c] for c in cross):15s} F0 {par['F0']:6.0f} N (±{100 * cv:3.0f}%) · R² lunghezza {r2:.4f} · errore bracci {', '.join(f'{e:.1f}' for e in err)} mm (in pedalata {', '.join(f'{e:.1f}' for e in errc)})")
print("errore sui bracci più alto negli angoli della pedalata:", ", ".join(f"{m} {e:.1f} mm" for e, m in sorted(worst, reverse=True)[:5]))
json.dump(res, open(out, "w", encoding="utf-8"), separators=(",", ":"))
