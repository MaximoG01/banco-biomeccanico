"""Test A8b: cadenza di minimo sforzo muscolare (laboratorio, nodo A8b).
Scheda del test (scritta prima del calcolo):
  grandezza  = cadenza con lo sforzo muscolare più basso a potenza fissa;
  criterio   = media nel tempo della somma dei quadrati delle attivazioni dei 40 muscoli della gamba destra (il criterio di Moco J2);
               controllo: somma semplice delle attivazioni;
  confronto  = Neptune e Hull 1999: minimo a ~90 rpm a 265 W (due gambe);
  confutazione = minimo a più di 10 rpm da 90 rpm a 265 W, oppure andamento piatto (curvatura non diversa da 0).
Dati: 144 simulazioni Moco di Clancy (SimulationData.zip: 6 ciclisti, carichi 10/30/50, 60–120 rpm). Allo stesso "carico" la potenza cambia
tra le cadenze, quindi: sforzo = ciclista + b1·cadenza + b2·cadenza² + b3·potenza (potenza netta dei muscoli della gamba destra da
test/clancy-cadenza.json), minimo a potenza fissa = −b1/(2·b2); intervallo dal bootstrap per ciclista.
Uso: python -I test/a8b_sforzo.py <SimulationData.zip> <clancy-cadenza.json> <uscita.json>"""
import sys, re, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); CC = json.load(open(sys.argv[2], encoding="utf-8")); out = sys.argv[3]
names = [x for x in z.namelist() if not x.startswith("__MACOSX")]
def leggi(f):
    L = z.read(f).decode(errors="ignore").splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    c = L[i + 1].split("\t"); return c, np.array([[float(v) for v in l.split("\t")] for l in L[i + 2:] if l.strip()])
rows = []
for pid in range(1, 7):
    mf = next(x for x in names if x.startswith(f"SimulationData/Participant_{pid}/Scaled_model/") and x.endswith(".osim"))
    subj = "P%02d" % int(re.search(r"subject(\d+)", mf).group(1))
    for f in names:
        m = re.search(rf"Participant_{pid}/Sim_solution/qtm_(\d+)_(\d+)r?InverseSolution\.sto$", f)
        if not m: continue
        lv, cad = int(m.group(1)), int(m.group(2)); key = f"{subj}_{lv}_{cad}"
        if key not in CC: continue
        c, d = leggi(f); A = d[:, [j for j, n in enumerate(c) if n.endswith("_r/activation")]]
        rows.append(dict(sogg=subj, livello=lv, cad=float(CC[key]["cadenza_rpm"]), P=CC[key]["potenza_muscoli_W"], J2=float(np.mean(np.sum(A ** 2, 1))), S1=float(np.mean(np.sum(A, 1)))))
print("simulazioni lette:", len(rows), "· ciclisti:", sorted({r["sogg"] for r in rows}))
SOG = sorted({r["sogg"] for r in rows}); PT = 265 / 2      # 265 W (due gambe) di Neptune e Hull = 132,5 W per gamba
def fit(R, y):
    X = np.array([[1.0 * (r["sogg"] == s) for s in SOG] + [r["cad"], r["cad"] ** 2, r["P"]] for r in R]); Y = np.array([r[y] for r in R])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); res = Y - X @ b
    return b, 1 - np.sum(res ** 2) / np.sum((Y - Y.mean()) ** 2)
res = {"n": len(rows), "potenza_per_gamba_W": [round(float(np.percentile([r["P"] for r in rows], q)), 1) for q in (5, 50, 95)]}
for y in ("J2", "S1"):
    for nome, R in (("tutti i carichi", rows), ("carichi 30 e 50", [r for r in rows if r["livello"] >= 30])):
        b, r2 = fit(R, y); cmin = -b[-3] / (2 * b[-2]) if b[-2] > 0 else float("nan")
        rng = np.random.default_rng(1); bs, curv = [], []
        for _ in range(2000):
            ss = rng.choice(SOG, len(SOG)); RR = [r for s in ss for r in R if r["sogg"] == s]
            try:
                bb, _ = fit(RR, y); curv.append(bb[-2]); bs.append(-bb[-3] / (2 * bb[-2]) if bb[-2] > 0 else np.nan)
            except Exception: pass
        bs = np.array(bs); ok = bs[np.isfinite(bs)]; ci = np.percentile(ok, [2.5, 97.5]) if len(ok) > 50 else [np.nan, np.nan]
        pc = float(np.mean(np.array(curv) > 0))
        print(f"{y} ({nome}, {len(R)} simulazioni): minimo a {cmin:.0f} rpm (IC95 {ci[0]:.0f}–{ci[1]:.0f}; curvatura positiva nel {pc * 100:.0f}% dei bootstrap), R² {r2:.2f}, potenza +10 W → sforzo {b[-1] * 10:+.3f}")
        res[f"{y}|{nome}"] = {"minimo_rpm": round(cmin, 1), "IC95": [round(float(v), 1) for v in ci], "curvatura_positiva_pct": round(pc * 100), "R2": round(float(r2), 3)}
v = res["J2|carichi 30 e 50"]
esito = "confutata" if (not np.isfinite(v["minimo_rpm"]) or abs(v["minimo_rpm"] - 90) > 10 or v["curvatura_positiva_pct"] < 90) else "non confutata"
res["confronto"] = {"Neptune_Hull_1999_rpm": 90, "esito": esito}
print(f"\nconfronto con Neptune e Hull (90 rpm a 265 W): {esito}")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
