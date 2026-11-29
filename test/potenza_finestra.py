"""Potenza ai pedali (destro + sinistro) nella stessa finestra di tempo simulata da Moco (istanti t1–t2 di runMocoInverseCycling.m),
per confrontarla con la potenza dei muscoli calcolata da OpenSim (test/opensim16.py).
Potenza = forza del piede sul pedale · velocità del pedale (derivata della posizione), somma delle due gambe.
Uso: python -I test/potenza_finestra.py <cartella progetto con gli zip> <os16.json>"""
import sys, os, re, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj = sys.argv[1], sys.argv[2]
code = zipfile.ZipFile(os.path.join(root, "ExampleResultsAndCode.zip")).read("ExampleResultsAndCode/code/runMocoInverseCycling.m").decode()
WIN = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r"solveMocoInverseCycling_J2\('(P\d+)',([\d.]+),([\d.]+)", code)}
OS = json.load(open(osj, encoding="utf-8"))
rows = []
for k in range(1, 17):
    pid = f"P{k:02d}"; z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; t = d[:, 0]
    t1, t2 = WIN[pid]; w = (t >= t1) & (t <= t2); P = 0.0
    for side in ("right", "left"):
        F = np.c_[[d[:, c[f"{side}_force_v{a}"]] for a in "xyz"]].T; X = np.c_[[d[:, c[f"{side}_force_p{a}"]] for a in "xyz"]].T
        V = np.gradient(X, t, axis=0); p = (F * V).sum(1)
        P += abs(p[w].mean())                                      # il verso della forza dipende dalla convenzione del file: conta il modulo
    m = OS.get(pid, {}).get("Pmus")
    rows.append((pid, P, m)); print(f"{pid}: pedali (2 gambe, finestra Moco {t1}–{t2} s) {P:6.1f} W · muscoli OpenSim {m:6.1f} W · rapporto {m / P:4.2f}")
r = np.array([m / P for _, P, m in rows]); print(f"rapporto muscoli / pedali nella stessa finestra: mediana {np.median(r):.2f} (min {r.min():.2f}, max {r.max():.2f})")
