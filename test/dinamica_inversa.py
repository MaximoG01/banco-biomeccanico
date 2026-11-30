"""Dinamica inversa dalla forza misurata al pedale (Clancy et al. 2023), verificata contro i momenti dei muscoli di OpenSim.
Per anca, ginocchio e caviglia destri: M_muscoli = Σ (c_s − r_j) × m_s·a_s − (P − r_j) × F_pedale − T_pedale − Σ (c_s − r_j) × m_s·g,
sui segmenti sotto l'articolazione (coscia, gamba, piede). Posizioni e masse da OpenSim (test/os_posizioni.py); forza, punto e coppia del pedale
dal file dei carichi (sistema del laboratorio). Componente sull'asse laterale (piano della pedalata).
Uso: python -I test/dinamica_inversa.py <cartella progetto con gli zip> <os-posizioni.json> <os16.json> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, posj, osj, out = sys.argv[1:5]
POS = json.load(open(posj, encoding="utf-8")); OS = json.load(open(osj, encoding="utf-8"))
DIST = {"hip": ["femur", "tibia", "talus", "calcn"], "knee": ["tibia", "talus", "calcn"], "ankle": ["talus", "calcn"]}
JB = {"hip": "femur", "knee": "tibia", "ankle": "talus"}
g = np.array([0, -9.80665, 0])
def pedal(p, t):
    k = int(p[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{p}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    it = lambda name: np.c_[[np.interp(t, tp, d[:, c[f"{name}{a}"]]) for a in "xyz"]].T
    return it("right_force_v"), it("right_force_p"), it("right_torque_")
res = {}; summary = {j: [] for j in DIST}
for p in sorted(POS):
    Q = POS[p]; t = np.array(Q["t"]); F, Pp, Tq = pedal(p, t)
    r = {k: np.array(v) for k, v in Q["pos"].items()}; cm = {k: np.array(v) for k, v in Q["com"].items()}; m = {k: Q["seg"][k]["m"] for k in Q["seg"]}
    acc = {k: np.gradient(np.gradient(cm[k], t, axis=0), t, axis=0) for k in cm}
    s = OS[p]["series"]; out_p = {}
    for j, segs in DIST.items():
        rj = r[JB[j]]
        Mdyn = sum(np.cross(cm[k] - rj, m[k] * acc[k]) for k in segs)
        Mext = np.cross(Pp - rj, F) + Tq; Mg = sum(np.cross(cm[k] - rj, m[k] * g) for k in segs)
        Mmus = (Mdyn - Mext - Mg)[:, 2]                                               # asse laterale (z del laboratorio)
        Mos = sum(np.array(s["F"][mu]) * np.array(s["ma"][mu][j]) / 1000 for mu in s["F"])
        n = min(len(Mmus), len(Mos)); a, b = Mmus[:n], Mos[:n]
        sg = 1 if np.corrcoef(a, b)[0, 1] >= 0 else -1; rr = np.corrcoef(sg * a, b)[0, 1]; ratio = np.abs(a).mean() / np.abs(b).mean()
        rms = np.sqrt(((sg * a - b) ** 2).mean()) / np.sqrt((b ** 2).mean())
        summary[j].append((sg, rr, ratio, rms)); out_p[j] = {"segno": sg, "r": round(float(rr), 3), "ampiezza": round(float(ratio), 3), "errore": round(float(rms), 3),
                                                              "solo_pedale_r": round(float(np.corrcoef(sg * (-Mext[:n, 2]), b)[0, 1]), 3)}
    res[p] = out_p
    print(f"{p}: " + " · ".join(f"{j} segno {out_p[j]['segno']:+d} r {out_p[j]['r']:.2f} ampiezza {out_p[j]['ampiezza']:.2f} errore {100 * out_p[j]['errore']:.0f}%" for j in DIST), flush=True)
for j in DIST:
    v = np.array(summary[j]); print(f"{j}: segno {'sempre ' + ('+' if (v[:, 0] > 0).all() else '−' if (v[:, 0] < 0).all() else 'misto')} · forma r media {v[:, 1].mean():.2f} · ampiezza {v[:, 2].mean():.2f} · errore {100 * v[:, 3].mean():.0f}%")
json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
