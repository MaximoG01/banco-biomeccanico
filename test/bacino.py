"""Nuovo modello, passo 2a: dall'angolo dell'anca della geometria del banco (coscia rispetto al busto) a quello di OpenSim (coscia rispetto al bacino).
Per ogni ciclista: scarto = media lungo il giro (anca del banco − anca di OpenSim); inclinazione del bacino media dalla soluzione Moco
(pelvis_tilt). Predittori che il banco conosce: inclinazione del busto, angolo del tubo sella, sella in × cavallo (test/geometria-ciclisti.json).
Verifica "lascia fuori uno"; si confronta con lo scarto medio costante (+32,5°).
Uso: python -I test/bacino.py <cartella con le soluzioni Moco estratte> <os16.json> <gemelli.json> <uscita.json>"""
import sys, os, json, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
D, osj, gmj, out = sys.argv[1:5]
OS = json.load(open(osj, encoding="utf-8")); GM = json.load(open(gmj, encoding="utf-8"))
GEO = {g["id"]: g for g in json.loads(open(os.path.join(os.path.dirname(__file__), "geometria-ciclisti.json"), encoding="utf-8").read().replace("NaN", "null"))}
rows = []
for p in sorted(OS):
    L = open(os.path.join(D, f"{p}Cycling_MocoInverse_solution_J2_{p}_result.sto"), encoding="utf-8").read().splitlines()
    i = next(k for k, l in enumerate(L) if l.strip() == "endheader"); cols = L[i + 1].split("\t")
    dd = np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
    tilt = float(np.degrees(dd[:, cols.index("/jointset/ground_pelvis/pelvis_tilt/value")]).mean())
    off = float(np.mean(np.array(GM[p]["q"])[:, 0]) - np.mean(OS[p]["series"]["hip"]))
    g = GEO.get(p, {}); rows.append({"id": p, "off": off, "tilt": tilt, "trunk": g.get("trunk"), "sta": g.get("sta"), "saddle": g.get("saddle")})
for r in rows: print(f"{r['id']}: scarto {r['off']:+5.1f}° · bacino (Moco) {r['tilt']:+6.1f}° · busto {r['trunk']} · tubo sella {r['sta']} · sella {r['saddle']}")
off = np.array([r["off"] for r in rows]); tilt = np.array([r["tilt"] for r in rows])
print(f"\ncorrelazione scarto ~ bacino di Moco: r {np.corrcoef(off, tilt)[0, 1]:+.2f}")
def loo(keys):
    ok = [r for r in rows if all(r[k] is not None for k in keys)]; e = []
    for k, r in enumerate(ok):
        tr = [x for j, x in enumerate(ok) if j != k]
        X = np.array([[1] + [x[c] for c in keys] for x in tr]); y = np.array([x["off"] for x in tr]); co = np.linalg.lstsq(X, y, rcond=None)[0]
        e.append(np.array([1] + [r[c] for c in keys]) @ co - r["off"])
    return np.sqrt(np.mean(np.square(e))), len(ok)
print(f"errore 'lascia fuori uno' (RMS) dello scarto: costante {loo([])[0]:.1f}°")
best = ([], loo([])[0])
for keys in (["trunk"], ["sta"], ["saddle"], ["trunk", "sta"], ["trunk", "saddle"]):
    e, n = loo(keys); print(f"  con {', '.join(keys):15s}: {e:.1f}° (n {n})")
    if e < best[1] * 0.9: best = (keys, e)
ok = [r for r in rows if all(r[k] is not None for k in best[0])]
X = np.array([[1] + [x[c] for c in best[0]] for x in ok]); co = np.linalg.lstsq(X, np.array([x["off"] for x in ok]), rcond=None)[0]
print(f"scelto: scarto = {co[0]:.2f}" + "".join(f" {c:+.3f}·{k}" for c, k in zip(co[1:], best[0])) + f" (errore {best[1]:.1f}°)")
json.dump({"keys": best[0], "coef": co.round(4).tolist(), "loo_rms": round(float(best[1]), 2), "rows": rows}, open(out, "w", encoding="utf-8"), indent=1)
