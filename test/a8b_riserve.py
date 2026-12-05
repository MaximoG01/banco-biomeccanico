"""Controllo del test A8b: nelle 144 simulazioni di Clancy le riserve (motori ideali sulle articolazioni che aiutano i muscoli in MocoInverse)
crescono con la cadenza? Se sì, lo sforzo dei muscoli che cala con la cadenza può essere un artefatto.
Per ogni simulazione: media nel tempo della somma dei quadrati dei controlli delle riserve della gamba destra e del bacino, e loro quota
rispetto allo sforzo dei muscoli. Uso: python -I test/a8b_riserve.py <SimulationData.zip> <uscita.json>"""
import sys, re, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); names = [x for x in z.namelist() if not x.startswith("__MACOSX")]
def leggi(f):
    L = z.read(f).decode(errors="ignore").splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    c = L[i + 1].split("\t"); return c, np.array([[float(v) for v in l.split("\t")] for l in L[i + 2:] if l.strip()])
rows = []; cols_shown = False
for f in names:
    m = re.search(r"Participant_(\d)/Sim_solution/qtm_(\d+)_(\d+)r?InverseSolution\.sto$", f)
    if not m: continue
    c, d = leggi(f)
    res_cols = [j for j, n in enumerate(c) if "reserve" in n.lower() or n.startswith("/forceset/") and "activation" not in n and not re.search(r"_[rl]$", n) and n.count("/") == 2]
    if not cols_shown: print("colonne riserve (esempio):", [c[j] for j in res_cols][:12]); cols_shown = True
    act = [j for j, n in enumerate(c) if n.endswith("_r/activation")]
    rr = [j for j in res_cols if c[j].endswith("_r") or "pelvis" in c[j] or c[j].rstrip("/").split("_")[-1] == "r"]
    rows.append(dict(p=int(m.group(1)), lv=int(m.group(2)), cad=int(m.group(3)), J2=float(np.mean(np.sum(d[:, act] ** 2, 1))),
                     ris=float(np.mean(np.sum(d[:, [j for j in res_cols if "pelvis" not in c[j]]] ** 2, 1))), nris=len(res_cols)))   # solo anca, ginocchio, caviglia (le riserve del bacino sono l'appoggio sulla sella)
print("simulazioni:", len(rows), "· colonne di riserva per simulazione:", sorted({r["nris"] for r in rows}))
out = {}
for lv in (10, 30, 50):
    R = [r for r in rows if r["lv"] == lv]
    for cad in sorted({r["cad"] for r in R}):
        Rc = [r for r in R if r["cad"] == cad]; out[f"{lv}_{cad}"] = {"J2": round(float(np.mean([r["J2"] for r in Rc])), 3), "riserve": round(float(np.mean([r["ris"] for r in Rc])), 3)}
    print(f"carico {lv}: " + " · ".join(f"{k.split('_')[1]} rpm muscoli {v['J2']:.2f} riserve {v['riserve']:.2f}" for k, v in out.items() if k.startswith(f"{lv}_")))
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
