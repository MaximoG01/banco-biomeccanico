"""Posizione di anca, ginocchio e caviglia rispetto al movimento centrale: geometria del banco (test/geo-export.js) contro OpenSim
(test/os_posizioni.py). Movimento centrale in OpenSim = centro del cerchio descritto dal punto di applicazione al pedale destro;
asse x in avanti, y in alto. Si confrontano le posizioni medie sul giro (anca) e lungo il giro (ginocchio, caviglia), in cm.
Uso: python -I test/posizioni_confronto.py <cartella progetto con gli zip> <os-posizioni.json> <geo16.json> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, posj, geoj, out = sys.argv[1:5]
POS = json.load(open(posj, encoding="utf-8")); GEO = json.load(open(geoj, encoding="utf-8"))
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
res = {}; E = {"hip": [], "knee": [], "ankle": [], "pedale": []}
for p in sorted(POS):
    k = int(p[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{p}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}
    t = np.array(POS[p]["t"]); px = np.interp(t, d[:, 0], d[:, c["right_force_px"]]); py = np.interp(t, d[:, 0], d[:, c["right_force_py"]])
    cx, cy, rc = circle(px, py); fwd = np.sign(np.median(np.gradient(px, t)[(py - cy) > 0.8 * rc]))    # verso di marcia
    rel = lambda a: np.c_[(np.array(a)[:, 0] - cx) * fwd, np.array(a)[:, 1] - cy]
    O = {"hip": rel(POS[p]["pos"]["femur"]), "knee": rel(POS[p]["pos"]["tibia"]), "ankle": rel(POS[p]["pos"]["talus"]), "pedale": np.c_[(px - cx) * fwd, py - cy]}
    th = np.mod(np.arctan2((px - cx) * fwd, py - cy), 2 * np.pi); b = (th / (2 * np.pi) * 72).astype(int) % 72
    G = {"hip": np.array([x["hip"] for x in GEO[p]["P"]]), "knee": np.array([x["knee"] for x in GEO[p]["P"]]), "ankle": np.array([x["ank"] for x in GEO[p]["P"]]), "pedale": np.array([x["ped"] for x in GEO[p]["P"]])}
    r = {}
    for j in E:
        ob = np.array([O[j][b == q].mean(0) if (b == q).any() else [np.nan, np.nan] for q in range(72)]); ok = ~np.isnan(ob[:, 0])
        dmean = (G[j][ok].mean(0) - ob[ok].mean(0)) * 100; rms = np.sqrt(((G[j][ok] - ob[ok]) ** 2).sum(1).mean()) * 100
        r[j] = {"scarto_medio_cm": dmean.round(1).tolist(), "rms_cm": round(float(rms), 1)}; E[j].append(dmean)
    res[p] = {**r, "pedivella_cm": round(rc * 100, 1)}
    print(f"{p}: anca scarto (x avanti, y alto) {r['hip']['scarto_medio_cm']} cm · ginocchio {r['knee']['scarto_medio_cm']} (RMS {r['knee']['rms_cm']}) · caviglia {r['ankle']['scarto_medio_cm']}")
for j, v in E.items():
    v = np.array(v); print(f"{j}: scarto medio banco − OpenSim x {v[:, 0].mean():+.1f} ± {v[:, 0].std():.1f} cm, y {v[:, 1].mean():+.1f} ± {v[:, 1].std():.1f} cm")
json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
