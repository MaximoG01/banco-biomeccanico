"""Modello B, passo 2: relazione VO2–potenza e curva del lattato, ciclista per ciclista (Zenodo TCD, stessi test di test/zenodo_b.py).
Per ogni test: VO2 (mL/min) = a + b · P sui gradini sotto la soglia del lattato (almeno 3); a = consumo "fisso" (base + gambe senza carico),
b = costo in O2 per watt (1/b = delta efficienza). Da qui l'efficienza lorda a ogni potenza: GE(P) = P / ((a + b·P)/60 · 20,9).
Si verifica che questa retta riproduca l'efficienza misurata per fasce di potenza, e come a e b dipendono da massa e VO2max (per la pagina).
Curva del lattato: % del VO2max a cui il lattato supera 2 e 4 mmol/L (interpolazione tra gradini), e se coincidono con la soglia "Tlac".
Dati anomali: segnalati (stessi criteri di zenodo_b.py), non scartati; i risultati si danno con e senza.
Uso: python -I test/zenodo_b2.py <data_v2.zip> <uscita.json>"""
import sys, io, json, zipfile
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); out = sys.argv[2]; EQ = 20.9
S = pd.read_excel(io.BytesIO(z.read("data/Data_Summary.xlsx"))); S = S[S["sport"].astype(str).str.contains("ycl")]
def num(x):
    try: return float(x)
    except Exception: return np.nan
T, G = [], []
for _, r in S.iterrows():
    try: x = pd.ExcelFile(io.BytesIO(z.read("data/" + r["file"])))
    except KeyError: continue
    sh = x.sheet_names
    if len(sh) < 3: continue
    s1 = pd.read_excel(x, sh[0], header=None); s2 = pd.read_excel(x, sh[1]); s3 = pd.read_excel(x, sh[2], header=None)
    s2 = s2.rename(columns=lambda c: str(c).strip())
    if s1.shape[1] < 2 or s3.shape[1] < 2 or "Actual Power" not in s2.columns: continue
    info = {str(k).strip().rstrip(":"): v for k, v in zip(s1[0], s1[1])}; m3 = {str(k).strip(): num(v) for k, v in zip(s3[0], s3[1])}
    mass, vmax, lt, flt = num(info.get("Weight")), m3.get("VO2max", np.nan), m3.get("Load @ Tlac", np.nan), m3.get("%VO2max @ Tlac", np.nan)
    an = not (vmax >= 20) or not (40 <= mass <= 130) or not (40 < flt <= 100)
    st = s2[[c for c in ("Actual Power", "VO2", "Bla") if c in s2.columns]].apply(pd.to_numeric, errors="coerce").dropna(subset=["Actual Power", "VO2"])
    ex = st[st["Actual Power"] > 0].sort_values("Actual Power"); rid = r["file"].replace(".xlsx", "")
    sub = ex[ex["Actual Power"] <= lt]
    a = b = np.nan
    if len(sub) >= 3:
        b, a = np.polyfit(sub["Actual Power"], sub["VO2"] * mass, 1)
    l2 = l4 = np.nan
    if "Bla" in ex.columns and vmax > 20:
        e = ex.dropna(subset=["Bla"]); pv = (e["VO2"] / vmax).values; bl = e["Bla"].values
        for thr in (2, 4):
            k = np.where(bl >= thr)[0]
            if len(k) and k[0] > 0:
                i = k[0]; v = pv[i - 1] + (thr - bl[i - 1]) / (bl[i] - bl[i - 1]) * (pv[i] - pv[i - 1])
                if thr == 2: l2 = v
                else: l4 = v
    T.append(dict(id=rid, mass=mass, vo2max=vmax, lt=lt, frac=flt / 100, bla_lt=m3.get("Bla @ Tlac", np.nan), a=a, b=b, n_sotto=len(sub), f2=l2, f4=l4, anomalo=an,
                  sesso=str(info.get("Gender", "")).strip()))
    for _, g in ex.iterrows(): G.append(dict(id=rid, P=g["Actual Power"], VO2abs=g["VO2"] * mass, sotto=g["Actual Power"] <= lt))
T = pd.DataFrame(T); G = pd.DataFrame(G); ok = T[~T["anomalo"] & T["a"].notna() & (T["b"] > 0)]
res = {"n_test": int(len(T)), "n_con_retta": int(len(ok)), "anomali_esclusi_qui": int(T["anomalo"].sum())}
q = lambda s, ps=(.05, .25, .5, .75, .95): [round(float(v), 3) for v in s.quantile(list(ps))]
res["a_mL_min"] = q(ok["a"]); res["b_mL_min_W"] = q(ok["b"]); res["a_per_kg"] = q(ok["a"] / ok["mass"])
print(f"retta VO2 = a + b·P su {len(ok)} test: a (mL/min) 5/25/50/75/95° {res['a_mL_min']}; b {res['b_mL_min_W']}; a per kg {res['a_per_kg']}")
# a dipende dalla massa? b dal VO2max?
X = np.column_stack([np.ones(len(ok)), ok["mass"]]); ca, *_ = np.linalg.lstsq(X, ok["a"], rcond=None)
ra = np.corrcoef(ok["mass"], ok["a"])[0, 1]; rb = np.corrcoef(ok["vo2max"], ok["b"])[0, 1]; rab = np.corrcoef(ok["a"], ok["b"])[0, 1]
res["a_contro_massa"] = {"r": round(float(ra), 3), "a = c0 + c1·massa": [round(float(v), 2) for v in ca]}
res["b_contro_vo2max_r"] = round(float(rb), 3); res["a_contro_b_r"] = round(float(rab), 3)
print(f"a contro massa r {ra:.2f} (a = {ca[0]:.0f} + {ca[1]:.2f}·kg); b contro VO2max r {rb:.2f}; a contro b r {rab:.2f} (compensazione tra le due stime)")
# la retta riproduce l'efficienza misurata per fasce di potenza?
G = G.merge(ok[["id", "a", "b"]], on="id"); G = G[G["sotto"] & (G["P"] >= 100)]
G["GE"] = G["P"] / (G["VO2abs"] / 60 * EQ); G["GEr"] = G["P"] / ((G["a"] + G["b"] * G["P"]) / 60 * EQ)
am, bm = float(ok["a"].median()), float(ok["b"].median()); G["GEp"] = G["P"] / ((am + bm * G["P"]) / 60 * EQ)
bins = [100, 150, 200, 250, 300, 400]; t = G.groupby(pd.cut(G["P"], bins), observed=True)[["GE", "GEr", "GEp"]].median()
res["GE_per_fascia"] = {str(k): {"misurata": round(float(v["GE"]), 4), "retta_individuale": round(float(v["GEr"]), 4), "retta_mediana": round(float(v["GEp"]), 4)} for k, v in t.iterrows()}
for k, v in t.iterrows(): print(f"  {k}: GE misurata {v['GE'] * 100:.1f}% · retta del ciclista {v['GEr'] * 100:.1f}% · retta mediana {v['GEp'] * 100:.1f}%")
res["errore_GE_retta_individuale_pct"] = round(float(((G["GEr"] / G["GE"] - 1).abs()).median() * 100), 2)
res["errore_GE_retta_mediana_pct"] = round(float(((G["GEp"] / G["GE"] - 1).abs()).median() * 100), 2)
print(f"  |errore| mediano sull'efficienza di un gradino: retta del ciclista {res['errore_GE_retta_individuale_pct']}%, retta mediana {res['errore_GE_retta_mediana_pct']}%")
# soglia prevista dalla retta: P = (frazione·VO2max·massa − a)/b
pr = (ok["frac"] * ok["vo2max"] * ok["mass"] - ok["a"]) / ok["b"]; e = (pr / ok["lt"] - 1).dropna()
pm = (float(ok["frac"].median()) * ok["vo2max"] * ok["mass"] - am) / bm; em = (pm / ok["lt"] - 1).dropna()
res["soglia_dalla_retta"] = {"valori_del_ciclista_abs_err_pct": round(float(e.abs().median() * 100), 1),
    "solo_VO2max_e_massa_abs_err_pct": round(float(em.abs().median() * 100), 1), "solo_VO2max_e_massa_P10_P90_pct": [round(float(v * 100), 1) for v in em.quantile([.1, .9])],
    "r": round(float(np.corrcoef(pm.loc[em.index], ok.loc[em.index, "lt"])[0, 1]), 3)}
print(f"soglia = (frazione·VO2max·massa − a)/b: con i valori del ciclista |errore| {res['soglia_dalla_retta']['valori_del_ciclista_abs_err_pct']}%; con le mediane "
      f"|errore| {res['soglia_dalla_retta']['solo_VO2max_e_massa_abs_err_pct']}% (10–90° {res['soglia_dalla_retta']['solo_VO2max_e_massa_P10_P90_pct']}), r {res['soglia_dalla_retta']['r']}")
# curva del lattato
L = T[~T["anomalo"]]
res["lattato"] = {"pct_VO2max_a_2_mmol": q(L["f2"].dropna()), "pct_VO2max_a_4_mmol": q(L["f4"].dropna()), "n2": int(L["f2"].notna().sum()), "n4": int(L["f4"].notna().sum()),
    "Tlac_contro_2mmol_r": round(float(L[["frac", "f2"]].dropna().corr().iloc[0, 1]), 3), "Tlac_contro_4mmol_r": round(float(L[["frac", "f4"]].dropna().corr().iloc[0, 1]), 3),
    "lattato_a_Tlac": q(L["bla_lt"].dropna())}
print(f"lattato: %VO2max a 2 mmol {res['lattato']['pct_VO2max_a_2_mmol']} (n {res['lattato']['n2']}); a 4 mmol {res['lattato']['pct_VO2max_a_4_mmol']} (n {res['lattato']['n4']}); "
      f"Tlac contro 2 mmol r {res['lattato']['Tlac_contro_2mmol_r']}, contro 4 mmol r {res['lattato']['Tlac_contro_4mmol_r']}; lattato a Tlac {res['lattato']['lattato_a_Tlac']}")
res["sesso"] = T["sesso"].value_counts().to_dict()
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("scritto", out)
