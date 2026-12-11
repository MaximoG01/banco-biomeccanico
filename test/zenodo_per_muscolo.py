"""Modello F, passo 2 dello schema di Jean (11/12/2026): correlazioni su dati APPAIATI (stessa persona) — Zenodo è l'unico nostro insieme con
massa magra e prestazione aerobica insieme (doi 10.5281/zenodo.10841412). Variabili "per kg di massa magra" (categoria nuova) e di qualità:
  potenza massima del test / massa magra (≈ 5 min), soglia del lattato / massa magra, potenza a 4 mmol / massa magra, VO2max / massa magra;
  frazione del VO2max alla soglia; soglia / potenza massima; efficienza lorda a 150–250 W sotto la soglia e pendenza VO2–potenza (dai gradini);
  impulso di O2 massimo = VO2max / FC massima (Fick: gittata × differenza artero-venosa) e per kg di massa magra; Hb.
Correlazioni di Spearman (tutti, uomini) e parziali per sesso ed età; intervalli al 95% con bootstrap (1000).
Il confronto con gli studi pubblicati (passo 3) si fa DOPO, sui numeri che escono qui.
Uso: python -I test/zenodo_per_muscolo.py <data_v2.zip> <gemelli.json> <uscita.json>"""
import sys, io, json, zipfile
import numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); G = {t["id"]: t for t in json.load(open(sys.argv[2], encoding="utf-8"))["test"]}; EQ = 20.9
rows = []
for rid, t in G.items():
    if t["anomalo"] or not (t["massa_magra_kg"] and t["vo2max"] and t["fcmax"]): continue
    try: x = pd.ExcelFile(io.BytesIO(z.read(f"data/{rid}.xlsx")))
    except KeyError: continue
    st = pd.read_excel(x, x.sheet_names[1]).rename(columns=lambda c: str(c).strip())
    st = st[[c for c in ("Actual Power", "VO2", "HR", "Bla") if c in st]].apply(pd.to_numeric, errors="coerce").dropna(subset=["Actual Power", "VO2"])
    ex = st[(st["Actual Power"] > 0) & (st["Actual Power"] <= t["tlac_W"])]
    vabs = ex["VO2"] * t["massa_kg"]                                            # mL/min
    ge = (ex["Actual Power"] / (vabs / 60 * EQ))[(ex["Actual Power"] >= 150) & (ex["Actual Power"] <= 250)]
    slope = np.polyfit(ex["Actual Power"], vabs, 1)[0] if len(ex) >= 3 else np.nan
    lbm = t["massa_magra_kg"]; vo2abs = t["vo2max"] * t["massa_kg"]
    rows.append({"id": rid, "sesso": t["sesso"], "eta": t["eta"], "massa": t["massa_kg"], "massa_magra": lbm, "grasso": t["grasso_pct"], "hb": t["hb"],
                 "VO2max_per_kg_magra": vo2abs / lbm, "pmax_per_kg_magra": t["gradino_max_W"] / lbm, "soglia_per_kg_magra": t["tlac_W"] / lbm,
                 "p4_per_kg_magra": (t["p4mmol_W"] or np.nan) / lbm, "frazione_soglia": t["frac_tlac"], "soglia_su_pmax": t["tlac_W"] / t["gradino_max_W"],
                 "efficienza_lorda": ge.mean() if len(ge) else np.nan, "costo_O2_per_W": slope, "impulso_O2_max": vo2abs / t["fcmax"],
                 "impulso_O2_per_kg_magra": vo2abs / t["fcmax"] / lbm, "fcmax": t["fcmax"]})
D = pd.DataFrame(rows); D["maschio"] = (D.sesso == "M").astype(float)
V = ["massa_magra", "grasso", "eta", "hb", "fcmax", "VO2max_per_kg_magra", "pmax_per_kg_magra", "soglia_per_kg_magra", "p4_per_kg_magra", "frazione_soglia",
     "soglia_su_pmax", "efficienza_lorda", "costo_O2_per_W", "impulso_O2_max", "impulso_O2_per_kg_magra"]
print(f"persone con tutti i dati di base: {len(D)} (uomini {int(D.maschio.sum())}, donne {int(len(D) - D.maschio.sum())})")
R = {"n": len(D), "descrittive": {v: [round(float(x), 3) for x in D[v].quantile([.1, .5, .9])] for v in V}}
print("descrittive P10/50/90:"); [print(f"  {v:26s} {R['descrittive'][v]}") for v in V]
rng = np.random.default_rng(3)
def resid(df, y, cov):                                                         # residui dopo sesso ed età (correlazione parziale)
    X = np.c_[np.ones(len(df)), df[cov].to_numpy(float)]; return df[y].to_numpy(float) - X @ np.linalg.lstsq(X, df[y].to_numpy(float), rcond=None)[0]
def corr(df, a, b, parz):
    d = df[list(dict.fromkeys([a, b, "maschio", "eta"]))].dropna(); cov = [c for c in ("maschio", "eta") if c not in (a, b)]
    xa, xb = (resid(d, a, cov), resid(d, b, cov)) if parz else (d[a].to_numpy(), d[b].to_numpy())
    r = spearmanr(xa, xb).statistic; bs = []
    for _ in range(1000):
        i = rng.integers(0, len(xa), len(xa)); bs.append(spearmanr(xa[i], xb[i]).statistic)
    return {"r": round(float(r), 2), "IC95": [round(float(v), 2) for v in np.percentile(bs, [2.5, 97.5])], "n": int(len(d))}
COPPIE = [("frazione_soglia", "efficienza_lorda"), ("frazione_soglia", "VO2max_per_kg_magra"), ("frazione_soglia", "costo_O2_per_W"), ("frazione_soglia", "soglia_su_pmax"),
          ("VO2max_per_kg_magra", "impulso_O2_per_kg_magra"), ("VO2max_per_kg_magra", "hb"), ("VO2max_per_kg_magra", "eta"), ("pmax_per_kg_magra", "VO2max_per_kg_magra"),
          ("soglia_per_kg_magra", "VO2max_per_kg_magra"), ("soglia_per_kg_magra", "frazione_soglia"), ("efficienza_lorda", "VO2max_per_kg_magra"), ("impulso_O2_per_kg_magra", "hb"),
          ("massa_magra", "VO2max_per_kg_magra"), ("grasso", "VO2max_per_kg_magra"), ("eta", "frazione_soglia")]
R["correlazioni"] = {f"{a} ~ {b}": {"tutti_parziale_sesso_eta": corr(D, a, b, True), "uomini_semplice": corr(D[D.maschio == 1], a, b, False)} for a, b in COPPIE}
print("correlazioni di Spearman (parziali per sesso ed età; IC95 bootstrap):")
for k, v in R["correlazioni"].items(): print(f"  {k:52s} {v['tutti_parziale_sesso_eta']}  | uomini {v['uomini_semplice']['r']}")
json.dump(R, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
