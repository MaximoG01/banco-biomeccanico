"""Copia di OpenSim per la pagina (Clancy et al. 2023, 16 ciclisti, simulazione Moco J2 rifatta con OpenSim: test/opensim16.py).
Per ognuno dei 40 muscoli della gamba destra e per ogni grado della pedivella (72 punti, 0° = punto morto superiore):
attivazione = a + b · coppia media alla pedivella (N·m, una gamba), stimata sui 16 ciclisti (75–99 rpm, 29–156 W in due gambe).
Quote del lavoro positivo di ogni muscolo (potenza = forza del tendine × velocità di accorciamento) e momenti articolari
(stessa forma a + b · coppia). Verifica fuori campione: coefficienti su 11 ciclisti, errore sui 5 lasciati fuori (P12–P16).
Uso: python -I test/copia_opensim.py <cartella progetto con gli zip> <os16.json> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj, out = sys.argv[1], sys.argv[2], sys.argv[3]
N = 72
OS = json.load(open(osj, encoding="utf-8"))
GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
         "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
def crank(pid, t):   # angolo della pedivella destra negli istanti di Moco e coppia media alla pedivella (N·m) nella stessa finestra
    k = int(pid[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    P = np.c_[d[:, c["right_force_px"]], d[:, c["right_force_py"]], d[:, c["right_force_pz"]]]; F = np.c_[d[:, c["right_force_vx"]], d[:, c["right_force_vy"]], d[:, c["right_force_vz"]]]
    lat = int(np.argmin(P.std(axis=0))); up = 1; fw = [q for q in range(3) if q not in (lat, up)][0]
    cx, cy, rc = circle(P[:, fw], P[:, up]); rx, ry = P[:, fw] - cx, P[:, up] - cy
    top = ry > 0.8 * rc; fwd = np.sign(np.median(np.gradient(P[:, fw], tp)[top])); rx = rx * fwd; Ffw = F[:, fw] * fwd; r = np.hypot(rx, ry)
    ft = (ry * Ffw - rx * F[:, up]) / r; ft = ft if ft.mean() > 0 else -ft
    w = (tp >= t[0]) & (tp <= t[-1]); th = np.interp(t, tp, np.unwrap(np.arctan2(rx, ry))) % (2 * np.pi)
    return (th / (2 * np.pi) * N).astype(int) % N, float((ft[w] * r[w]).mean())
def binned(b, y):
    v = np.array([y[b == i].mean() if (b == i).any() else np.nan for i in range(N)]); ok = ~np.isnan(v); idx = np.arange(N)
    return np.interp(idx, idx[ok], v[ok], period=N)
riders = sorted(OS); muscles = sorted(OS[riders[0]]["series"]["a"]); A = {}; M = {}; T = {}; SH = {}
for pid in riders:
    s = OS[pid]["series"]; b, Tm = crank(pid, np.array(s["t"])); T[pid] = Tm
    A[pid] = {m: binned(b, np.array(s["a"][m])) for m in muscles}
    M[pid] = {j: binned(b, sum(np.array(s["F"][m]) * np.array(s["ma"][m][j]) / 1000 for m in muscles)) for j in ("hip", "knee", "ankle")}
    tot = sum(OS[pid]["mus"][m]["Ppos"] for m in muscles); SH[pid] = {m: 100 * OS[pid]["mus"][m]["Ppos"] / tot for m in muscles}
def affine(ids, Y):  # per ogni punto del giro: y = a + b · coppia
    Tv = np.array([T[p] for p in ids]); X = np.c_[np.ones(len(ids)), Tv]; return np.linalg.lstsq(X, np.array([Y[p] for p in ids]), rcond=None)[0]
tr = [p for p in riders if int(p[1:]) <= 11]; te = [p for p in riders if int(p[1:]) > 11]
print("verifica fuori campione (coefficienti su P01–P11, errore su P12–P16):")
for g, ms in GROUP.items():
    co = {m: affine(tr, {p: A[p][m] for p in tr}) for m in ms}; er = []; rr = []
    for p in te:
        pred = np.mean([co[m][0] + co[m][1] * T[p] for m in ms], 0); obs = np.mean([A[p][m] for m in ms], 0)
        er.append(np.sqrt(((pred - obs) ** 2).mean()) / np.sqrt((obs ** 2).mean())); rr.append(np.corrcoef(pred, obs)[0, 1])
    print(f"  attivazione {g:5s}: errore {100 * np.mean(er):3.0f}% · forma r {np.mean(rr):.2f}")
# coefficienti finali su tutti i 16 ciclisti, per la pagina
res = {"muscles": muscles, "T": {p: round(T[p], 2) for p in riders}, "act": {}, "mom": {}, "share": {m: round(float(np.mean([SH[p][m] for p in riders])), 2) for m in muscles}}
# variabilità tra ciclisti spiegata (verifica "lascia fuori uno", test/variabilita_opensim.py): gluteo ← angolo del ginocchio in basso, ischiocrurali ← angolo medio dell'anca
COV = {"glmax1": "knee", "glmax2": "knee", "glmax3": "knee", "bflh140": "hip", "semimem": "hip", "semiten": "hip"}
XV = {p: {"knee": float(np.min(OS[p]["series"]["knee"])), "hip": float(np.mean(OS[p]["series"]["hip"]))} for p in riders}
res["xrange"] = {k: [round(min(XV[p][k] for p in riders), 1), round(max(XV[p][k] for p in riders), 1)] for k in ("knee", "hip")}
for m in muscles:
    if m in COV:
        k = COV[m]; Z = np.array([[1, T[p], XV[p][k]] for p in riders]); co = np.linalg.lstsq(Z, np.array([A[p][m] for p in riders]), rcond=None)[0]
        res["act"][m] = {"a": (co[0] * 1000).round().astype(int).tolist(), "b": (co[1] * 1e5).round().astype(int).tolist(), "c": (co[2] * 1e5).round().astype(int).tolist(), "x": k}
    else:
        co = affine(riders, {p: A[p][m] for p in riders}); res["act"][m] = {"a": (co[0] * 1000).round().astype(int).tolist(), "b": (co[1] * 1e5).round().astype(int).tolist()}
for j in ("hip", "knee", "ankle"): co = affine(riders, {p: M[p][j] for p in riders}); res["mom"][j] = {"a": co[0].round(2).tolist(), "b": co[1].round(4).tolist()}
json.dump(res, open(out, "w", encoding="utf-8"), separators=(",", ":"))
print("quote del lavoro (16 ciclisti):", " · ".join(f"{m} {v:.1f}%" for m, v in sorted(res["share"].items(), key=lambda kv: -kv[1])[:12]))
print(f"scritto {out}: {os.path.getsize(out) / 1024:.0f} kB")
