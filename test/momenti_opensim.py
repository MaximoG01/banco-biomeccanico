"""Momenti articolari dei muscoli lungo il giro, copiati da OpenSim (16 ciclisti, test/opensim16.py):
M_j(t) = Σ forza del tendine × braccio di leva (40 muscoli della gamba destra) per anca, ginocchio e caviglia (segno di OpenSim:
positivo = flessione per anca e ginocchio, dorsiflessione per la caviglia). Angolo della pedivella dalla posizione del pedale destro
(0° = punto morto superiore); ogni ciclista si normalizza sulla sua coppia media alla pedivella destra nella stessa finestra.
Costruzione: P01–P11 (media); verifica: P12–P16.
Uso: python -I test/momenti_opensim.py <cartella progetto con gli zip> <os16.json> <uscita.json>"""
import sys, os, re, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj, out = sys.argv[1], sys.argv[2], sys.argv[3]
N = 72
OS = json.load(open(osj, encoding="utf-8"))
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
R = {}
for k in range(1, 17):
    pid = f"P{k:02d}"; z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    P = np.c_[d[:, c["right_force_px"]], d[:, c["right_force_py"]], d[:, c["right_force_pz"]]]; F = np.c_[d[:, c["right_force_vx"]], d[:, c["right_force_vy"]], d[:, c["right_force_vz"]]]
    lat = int(np.argmin(P.std(axis=0))); up = 1; fw = [q for q in range(3) if q not in (lat, up)][0]
    cx, cy, rc = circle(P[:, fw], P[:, up]); rx, ry = P[:, fw] - cx, P[:, up] - cy
    top = ry > 0.8 * rc; fwd = np.sign(np.median(np.gradient(P[:, fw], tp)[top])); rx = rx * fwd; Ffw = F[:, fw] * fwd
    th = np.mod(np.arctan2(rx, ry), 2 * np.pi); r = np.hypot(rx, ry)
    ft = (ry * Ffw - rx * F[:, up]) / r; ft = ft if ft.mean() > 0 else -ft
    s = OS[pid]["series"]; t = np.array(s["t"])
    w = (tp >= t[0]) & (tp <= t[-1]); Tm = float((ft[w] * r[w]).mean())                       # coppia media alla pedivella destra (N·m)
    thm = np.interp(t, tp, np.unwrap(np.arctan2(rx, ry))) % (2 * np.pi)                        # angolo della pedivella negli istanti di Moco
    b = (thm / (2 * np.pi) * N).astype(int) % N
    M = {}
    for j in ("hip", "knee", "ankle"):
        mom = sum(np.array(s["F"][m]) * np.array(s["ma"][m][j]) / 1000 for m in s["F"])       # N·m, segno di OpenSim
        M[j] = np.array([mom[b == i].mean() if (b == i).any() else np.nan for i in range(N)])
        if np.isnan(M[j]).any(): idx = np.arange(N); ok = ~np.isnan(M[j]); M[j] = np.interp(idx, idx[ok], M[j][ok], period=N)
    R[pid] = {"Tm": round(Tm, 2), **{j: (M[j] / Tm).round(4).tolist() for j in M}}
tr = [p for p in R if int(p[1:]) <= 11]; te = [p for p in R if int(p[1:]) > 11]
mean = lambda ps, j: np.mean([R[p][j] for p in ps], axis=0).round(4).tolist()
res = {"train": {j: mean(tr, j) for j in ("hip", "knee", "ankle")}, "test": {j: mean(te, j) for j in ("hip", "knee", "ankle")}, "riders": R}
json.dump(res, open(out, "w", encoding="utf-8"))
for lab in ("train", "test"):
    print(lab, " · ".join(f"{j}: " + " ".join(f"{res[lab][j][i * 6]:+.1f}" for i in range(12)) for j in ("hip", "knee", "ankle")))
print("r forma train/test:", {j: round(float(np.corrcoef(res['train'][j], res['test'][j])[0, 1]), 3) for j in ("hip", "knee", "ankle")})
# momento assoluto = parte fissa + parte proporzionale alla coppia media (regressione per punto del giro su P01–P11), verifica su P12–P16
Mabs = {p: {j: np.array(R[p][j]) * R[p]["Tm"] for j in ("hip", "knee", "ankle")} for p in R}
Tv = np.array([R[p]["Tm"] for p in tr]); AB = {}
for j in ("hip", "knee", "ankle"):
    Y = np.array([Mabs[p][j] for p in tr]); A = np.c_[np.ones(len(Tv)), Tv]; coef = np.linalg.lstsq(A, Y, rcond=None)[0]   # 2 × 72
    AB[j] = {"a": coef[0].round(3).tolist(), "b": coef[1].round(4).tolist()}
    err = []; rr = []
    for p in te:
        pred = coef[0] + coef[1] * R[p]["Tm"]; obs = Mabs[p][j]
        err.append(np.sqrt(((pred - obs) ** 2).mean()) / np.sqrt((obs ** 2).mean())); rr.append(np.corrcoef(pred, obs)[0, 1])
    print(f"{j}: verifica P12–P16 errore {100 * np.mean(err):.0f}% · forma r {np.mean(rr):.2f}")
res["affine"] = AB; json.dump(res, open(out, "w", encoding="utf-8"))
