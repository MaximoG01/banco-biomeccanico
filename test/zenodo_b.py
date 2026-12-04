"""Modello B, passo 1: test incrementali in bici di Zenodo TCD (dati/zenodo-tcd/data_v2.zip; 285 test di ciclismo: potenza, FC, VO2, lattato a ogni gradino;
VO2max, carico e %VO2max alla soglia del lattato "Tlac", misure del corpo). Si verificano le formule che il banco usa oggi:
  1) costo in O2 della potenza (mL/min per W) e confronto con ACSM (10,8 mL/min per W);
  2) efficienza lorda ai gradini sotto la soglia (potenza / energia da VO2, 20,9 J per mL di O2: valore a RER ~0,95, ±2% tra RER 0,85 e 1,0) e delta efficienza (pendenza);
  3) frazione del VO2max alla soglia del lattato;
  4) soglia = VO2max × massa × 20,9 × efficienza × frazione (formula del banco): verifica con i valori del ciclista (coerenza) e con le medie di popolazione (errore di previsione);
  5) VO2max stimato con ACSM (10,8 × W/kg del gradino massimo + 7) contro misurato.
Dati anomali (es. VO2max < 20 mL/kg/min, forse in L/min) si SEGNALANO e si riportano, non si scartano: i risultati si danno con e senza.
Limiti: durata dei gradini e metodo della soglia "Tlac" non scritti nel file (i valori di lattato alla soglia vanno da ~2 a ~4 mmol/L): la soglia del
lattato NON è la FTP; il VO2 dei gradini alti può non essere stabile. Va eseguito con -I (dati scaricati).
Uso: python -I test/zenodo_b.py <data_v2.zip> <uscita.json>"""
import sys, io, json, zipfile
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
zf, out = sys.argv[1], sys.argv[2]; z = zipfile.ZipFile(zf); EQ = 20.9
S = pd.read_excel(io.BytesIO(z.read("data/Data_Summary.xlsx"))); S = S[S["sport"].astype(str).str.contains("ycl")]
rows, stages, anom = [], [], []
def num(x):
    try: return float(x)
    except Exception: return np.nan
for _, r in S.iterrows():
    try: x = pd.ExcelFile(io.BytesIO(z.read("data/" + r["file"])))
    except KeyError: anom.append({"file": r["file"], "motivo": "file mancante"}); continue
    sh = x.sheet_names; s1 = pd.read_excel(x, sh[0], header=None); s2 = pd.read_excel(x, sh[1]) if len(sh) > 1 else pd.DataFrame(); s3 = pd.read_excel(x, sh[2], header=None) if len(sh) > 2 else pd.DataFrame()
    if s1.shape[1] < 2 or s3.shape[1] < 2 or "Actual Power" not in [str(c).strip() for c in s2.columns]:
        anom.append({"file": r["file"], "motivo": f"formato diverso (fogli {sh}, colonne {list(s2.columns)[:5]})"}); continue
    info ={str(k).strip().rstrip(":"): v for k, v in zip(s1[0], s1[1])}; m3 = {str(k).strip(): num(v) for k, v in zip(s3[0], s3[1])}
    mass = num(info.get("Weight")); vmax = m3.get("VO2max", np.nan); lt = m3.get("Load @ Tlac", np.nan); flt = m3.get("%VO2max @ Tlac", np.nan)
    st = s2.rename(columns=lambda c: str(c).strip()); st = st[[c for c in ("Actual Power", "HR", "VO2", "Bla", "SR/Cadence") if c in st.columns]].apply(pd.to_numeric, errors="coerce").dropna(subset=["Actual Power", "VO2"])
    rid = r["file"].replace(".xlsx", ""); a = []
    if not (vmax >= 20): a.append(f"VO2max {vmax}")
    if not (40 <= mass <= 130): a.append(f"massa {mass}")
    if not (flt > 40 and flt <= 100): a.append(f"%VO2max alla soglia {flt}")
    if a: anom.append({"file": r["file"], "motivo": "; ".join(a)})
    ex = st[st["Actual Power"] > 0]; rest = st[st["Actual Power"] == 0]["VO2"]
    for _, g in ex.iterrows():
        stages.append({"id": rid, "P": g["Actual Power"], "VO2": g["VO2"], "Bla": g.get("Bla", np.nan), "cad": g.get("SR/Cadence", np.nan), "mass": mass, "lt": lt, "sotto": g["Actual Power"] <= lt})
    rows.append({"id": rid, "sesso": str(info.get("Gender", "")).strip(), "mass": mass, "vo2max": vmax, "lt": lt, "frac": flt / 100, "bla_lt": m3.get("Bla @ Tlac", np.nan),
                 "pmax": ex["Actual Power"].max() if len(ex) else np.nan, "rest": rest.mean() if len(rest) else np.nan, "hb": num(info.get("Hb")), "fat": num(info.get("Fat")), "anomalo": bool(a)})
R = pd.DataFrame(rows); G = pd.DataFrame(stages); print(f"test di ciclismo letti: {len(R)}, gradini con potenza > 0: {len(G)}, segnalati come anomali: {len(anom)}")
for a in anom: print("  ANOMALO (non scartato, chiedere a Jean):", a)
res = {"n_test": len(R), "n_gradini": len(G), "anomali": anom}
# 1) costo in O2: VO2 assoluto (mL/min) contro potenza, gradini sotto la soglia, per ciclista
G["VO2abs"] = G["VO2"] * G["mass"]; sl = []
for rid, g in G[G["sotto"]].groupby("id"):
    if len(g) >= 3: sl.append(np.polyfit(g["P"], g["VO2abs"], 1)[0])
sl = np.array(sl); res["costo_O2_mL_min_W"] = {"mediana": round(float(np.median(sl)), 2), "IQR": [round(float(v), 2) for v in np.percentile(sl, [25, 75])], "n": len(sl), "ACSM": 10.8}
print(f"1) costo in O2 sotto la soglia: {np.median(sl):.2f} mL/min per W (IQR {np.percentile(sl, 25):.2f}–{np.percentile(sl, 75):.2f}, n {len(sl)}); ACSM 10,8")
# 2) efficienza lorda e delta
G["GE"] = G["P"] / (G["VO2abs"] / 60 * EQ); sub = G[G["sotto"] & (G["P"] >= 100)]
ge_c = sub.groupby("id")["GE"].mean(); de = 1 / (sl / 60 * EQ)
res["efficienza_lorda"] = {"mediana": round(float(ge_c.median()), 4), "IQR": [round(float(v), 4) for v in ge_c.quantile([.25, .75])], "n": int(len(ge_c))}
res["delta_efficienza"] = {"mediana": round(float(np.median(de)), 4), "IQR": [round(float(v), 4) for v in np.percentile(de, [25, 75])]}
bins = [100, 150, 200, 250, 300, 400]; geb = sub.groupby(pd.cut(sub["P"], bins), observed=True)["GE"].median()
res["efficienza_per_potenza"] = {str(k): round(float(v), 4) for k, v in geb.items()}
print(f"2) efficienza lorda (gradini ≥100 W sotto la soglia): mediana {ge_c.median() * 100:.1f}% (IQR {ge_c.quantile(.25) * 100:.1f}–{ge_c.quantile(.75) * 100:.1f}); delta efficienza {np.median(de) * 100:.1f}%")
print("   per potenza:", {k: f"{v * 100:.1f}%" for k, v in res["efficienza_per_potenza"].items()})
# 3) frazione del VO2max alla soglia
ok = R[~R["anomalo"]]; res["frazione_soglia"] = {"mediana": round(float(ok["frac"].median()), 3), "IQR": [round(float(v), 3) for v in ok["frac"].quantile([.25, .75])],
    "lattato_alla_soglia_mmol": [round(float(v), 1) for v in ok["bla_lt"].quantile([.1, .5, .9])]}
print(f"3) frazione del VO2max alla soglia del lattato: {ok['frac'].median() * 100:.1f}% (IQR {ok['frac'].quantile(.25) * 100:.1f}–{ok['frac'].quantile(.75) * 100:.1f}); lattato alla soglia 10/50/90° percentile {res['frazione_soglia']['lattato_alla_soglia_mmol']}")
# 4) formula del banco: soglia = VO2max × massa × EQ/60 × GE × frazione
def ge_at(rid, p):
    g = G[G["id"] == rid].sort_values("P"); return float(np.interp(p, g["P"], g["GE"])) if len(g) >= 2 else np.nan
ok = ok.assign(ge_lt=[ge_at(i, p) for i, p in zip(ok["id"], ok["lt"])])
pred_i = ok["vo2max"] * ok["mass"] * EQ / 60 * ok["ge_lt"] * ok["frac"]
ge_pop, fr_pop = float(ok["ge_lt"].median()), float(ok["frac"].median()); pred_p = ok["vo2max"] * ok["mass"] * EQ / 60 * ge_pop * fr_pop
res["campi_5_95"] = {"GE_alla_soglia": [round(float(v), 4) for v in ok["ge_lt"].quantile([.05, .5, .95])], "frazione": [round(float(v), 3) for v in ok["frac"].quantile([.05, .5, .95])],
                     "frazione_max": round(float(ok["frac"].max()), 3), "soglia_W_kg": [round(float(v), 2) for v in (ok["lt"] / ok["mass"]).quantile([.05, .5, .95])]}
print("   5°/50°/95° percentile:", res["campi_5_95"])
e_i = (pred_i / ok["lt"] - 1).dropna(); e_p = (pred_p / ok["lt"] - 1).dropna()
res["formula_soglia"] = {"coerenza_valori_individuali": {"errore_mediano_pct": round(float(e_i.median() * 100), 1), "errore_assoluto_mediano_pct": round(float(e_i.abs().median() * 100), 1)},
    "previsione_con_medie": {"GE_alla_soglia": round(ge_pop, 4), "frazione": round(fr_pop, 3), "errore_mediano_pct": round(float(e_p.median() * 100), 1),
    "errore_assoluto_mediano_pct": round(float(e_p.abs().median() * 100), 1), "P10_P90_pct": [round(float(v * 100), 1) for v in e_p.quantile([.1, .9])],
    "r_previsto_misurato": round(float(np.corrcoef(pred_p.loc[e_p.index], ok.loc[e_p.index, "lt"])[0, 1]), 3)}}
print(f"4) soglia = VO2max × massa × 20,9 × GE × frazione: con i valori del ciclista errore mediano {e_i.median() * 100:+.1f}% (|errore| {e_i.abs().median() * 100:.1f}%: coerenza dei dati);")
print(f"   con le medie (GE alla soglia {ge_pop * 100:.1f}%, frazione {fr_pop * 100:.1f}%): |errore| mediano {e_p.abs().median() * 100:.1f}%, 10–90° percentile {e_p.quantile(.1) * 100:+.1f}…{e_p.quantile(.9) * 100:+.1f}%, r {res['formula_soglia']['previsione_con_medie']['r_previsto_misurato']}")
# 5) ACSM: VO2max = 10,8 × W/kg + 7 (con il gradino massimo)
acsm = 10.8 * ok["pmax"] / ok["mass"] + 7; ea = (acsm - ok["vo2max"]).dropna()
res["ACSM_vo2max"] = {"scarto_medio": round(float(ea.mean()), 1), "DS": round(float(ea.std()), 1), "scarto_pct_mediano": round(float((ea / ok.loc[ea.index, "vo2max"]).median() * 100), 1),
    "r": round(float(np.corrcoef(acsm.loc[ea.index], ok.loc[ea.index, "vo2max"])[0, 1]), 3)}
print(f"5) VO2max ACSM dal gradino massimo contro misurato: scarto {ea.mean():+.1f} ± {ea.std():.1f} mL/kg/min ({res['ACSM_vo2max']['scarto_pct_mediano']:+.1f}% mediano), r {res['ACSM_vo2max']['r']}")
# frazione alla soglia: dipende dal VO2max? (per la taratura del banco)
c = np.corrcoef(ok["vo2max"], ok["frac"])[0, 1]; res["frazione_vs_vo2max_r"] = round(float(c), 3)
print(f"   frazione alla soglia contro VO2max: r {c:.2f}")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("scritto", out)
