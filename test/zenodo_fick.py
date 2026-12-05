"""Principio di Fick (suggerito da Jean, 5/12): VO₂max = DO₂max × estrazione massima, DO₂ = gittata × CaO₂, CaO₂ = 1,34 × Hb × SaO₂ (+ 0,003 × PaO₂).
Prova sui test di Zenodo (record 10841412): il VO₂max assoluto segue l'emoglobina, a parità di massa e sesso? E l'impulso di O₂ massimo
(VO₂max / FC max = gittata sistolica × differenza artero-venosa) quanto vale e da cosa dipende?
Senza gittata cardiaca misurata, estrazione e gittata non si separano: si stima solo il loro prodotto.
Uso: python -I test/zenodo_fick.py <data_v2.zip> <uscita.json>"""
import sys, io, json, zipfile
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); S = pd.read_excel(io.BytesIO(z.read("data/Data_Summary.xlsx"))); S = S[S["sport"].astype(str).str.contains("ycl")]
def num(x):
    try: return float(x)
    except Exception: return np.nan
R = []
for _, r in S.iterrows():
    try: x = pd.ExcelFile(io.BytesIO(z.read("data/" + r["file"])))
    except KeyError: continue
    sh = x.sheet_names
    if len(sh) < 3: continue
    s1 = pd.read_excel(x, sh[0], header=None); s2 = pd.read_excel(x, sh[1]).rename(columns=lambda c: str(c).strip()); s3 = pd.read_excel(x, sh[2], header=None)
    if s1.shape[1] < 2 or s3.shape[1] < 2 or "HR" not in s2.columns: continue
    info = {str(k).strip().rstrip(":"): v for k, v in zip(s1[0], s1[1])}; m3 = {str(k).strip(): num(v) for k, v in zip(s3[0], s3[1])}
    mass, vmax, hb = num(info.get("Weight")), m3.get("VO2max", np.nan), num(info.get("Hb"))
    hr = pd.to_numeric(s2["HR"], errors="coerce").max()
    R.append(dict(id=r["file"], sesso=str(info.get("Gender", "")).strip(), mass=mass, vo2=vmax * mass / 1000 if vmax > 20 else np.nan, vo2kg=vmax if vmax > 20 else np.nan, hb=hb, hrmax=hr,
                  fat=num(info.get("Fat"))))
D = pd.DataFrame(R); D["maschio"] = D["sesso"].str.upper().str.startswith("M").astype(float)
ok = D.dropna(subset=["vo2", "hb", "mass"]); ok = ok[(ok["hb"] > 8) & (ok["hb"] < 22)]
res = {"n": int(len(ok)), "Hb_g_dL": [round(float(v), 1) for v in ok["hb"].quantile([.05, .5, .95])], "sesso": ok["sesso"].value_counts().to_dict()}
print(f"test con VO₂max e Hb: {len(ok)}; Hb 5/50/95% {res['Hb_g_dL']} g/dL; sesso {res['sesso']}")
r1 = np.corrcoef(ok["hb"], ok["vo2"])[0, 1]; X = np.column_stack([np.ones(len(ok)), ok["hb"], ok["mass"], ok["maschio"]])
b, *_ = np.linalg.lstsq(X, ok["vo2"], rcond=None); pred = X @ b; r2 = 1 - np.sum((ok["vo2"] - pred) ** 2) / np.sum((ok["vo2"] - ok["vo2"].mean()) ** 2)
# bootstrap del coefficiente dell'Hb
rng = np.random.default_rng(0); bs = []
for _ in range(2000):
    i = rng.integers(0, len(ok), len(ok)); bb, *_ = np.linalg.lstsq(X[i], ok["vo2"].values[i], rcond=None); bs.append(bb[1])
ci = np.percentile(bs, [2.5, 97.5]); rel = b[1] / ok["vo2"].mean() / (1 / ok["hb"].mean())
res["VO2max_contro_Hb"] = {"r_semplice": round(float(r1), 3), "L_min_per_g_dL": round(float(b[1]), 3), "IC95": [round(float(v), 3) for v in ci], "R2_con_massa_e_sesso": round(float(r2), 3),
                           "elasticita": round(float(rel), 2)}
print(f"VO₂max (L/min) contro Hb: r {r1:.2f}; a parità di massa e sesso {b[1]:+.3f} L/min per g/dL (IC95 {ci[0]:+.3f}…{ci[1]:+.3f}); R² {r2:.2f}; elasticità {rel:.2f} (Fick puro con gittata ed estrazione fisse: 1)")
# impulso di O₂ massimo = gittata sistolica × differenza artero-venosa (mL per battito)
o = ok.dropna(subset=["hrmax"]); o = o[o["hrmax"] > 140]; pulse = o["vo2"] * 1000 / o["hrmax"]; cao2 = 1.34 * o["hb"] * 0.97 * 10   # mL O₂ per L di sangue (SaO₂ 97% ipotizzata)
prod = pulse / cao2 * 1000   # mL di sangue per battito × estrazione = gittata sistolica efficace
res["impulso_O2_max_mL"] = [round(float(v), 1) for v in pulse.quantile([.05, .5, .95])]
res["gittata_x_estrazione_mL"] = [round(float(v), 0) for v in prod.quantile([.05, .5, .95])]
print(f"impulso di O₂ massimo (VO₂max/FC max) 5/50/95%: {res['impulso_O2_max_mL']} mL per battito")
print(f"gittata sistolica × estrazione (dall'impulso e dal CaO₂ con SaO₂ 97% ipotizzata): {res['gittata_x_estrazione_mL']} mL; con estrazione 0,75–0,85 → gittata ≈ {prod.median() / 0.85:.0f}–{prod.median() / 0.75:.0f} mL")
json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
