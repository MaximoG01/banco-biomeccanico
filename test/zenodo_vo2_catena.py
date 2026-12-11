"""Catena di Jean (11/12/2026), anelli verificabili con Zenodo (doi 10.5281/zenodo.10841412; dati/zenodo-tcd/gemelli.json da test/zenodo_gemelli_export.py):
  corpo (massa, altezza, età, sesso, grasso, massa magra) → VO2max;  potenza massima del test (gradino massimo, simile alla potenza di 5 minuti) → VO2max;
  soglia / potenza massima → frazione del VO2max sostenuta (la parte "periferica": mitocondri, capillari, fibre; non separabili qui);
  combinazione → "VO2max corretto". Domande fissate prima:
  Q1 la frazione misurata alla soglia (Tlac) segue il rapporto soglia / potenza massima? (r e errore)
  Q2 VO2max assoluto: quanto spiegano massa, massa magra, potenza massima, soglia, da soli e insieme? Errore lasciando fuori un decimo dei ciclisti
     (validazione incrociata 10 × 10), confrontato con la media della popolazione e con ACSM (10,8 × W/kg + 7).
  Q3 per il VO2max relativo (mL/kg/min) lo stesso, perché è quello che la pagina mostra.
Limiti: il gradino massimo dipende dal protocollo (durata dei gradini non scritta) e non è la potenza di 5 minuti su strada; la soglia Tlac non è la FTP.
Uso: python -I test/zenodo_vo2_catena.py <gemelli.json> <uscita.json>"""
import sys, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
T = [t for t in json.load(open(sys.argv[1], encoding="utf-8"))["test"] if not t["anomalo"] and t["eta"] and t["vo2max"] and t["massa_magra_kg"] and t["grasso_pct"] and t["grasso_pct"] < 50]
n = len(T); rng = np.random.default_rng(1)
g = lambda k: np.array([t[k] if t[k] is not None else np.nan for t in T], float)
mass, h, age, fat, lbm, pmax, tlac, p4, vrel, frac = g("massa_kg"), g("altezza_cm"), g("eta"), g("grasso_pct"), g("massa_magra_kg"), g("gradino_max_W"), g("tlac_W"), g("p4mmol_W"), g("vo2max"), g("frac_tlac")
sex = np.array([1.0 if t["sesso"] == "M" else 0.0 for t in T]); vabs = vrel * mass / 1000   # L/min
R = {"n": n, "uomini": int(sex.sum()), "donne": int(n - sex.sum())}
# Q1
rat = tlac / pmax; ok = np.isfinite(rat) & np.isfinite(frac)
c = np.polyfit(rat[ok], frac[ok], 1); pred = np.polyval(c, rat[ok]); e = pred - frac[ok]
R["Q1_frazione_da_soglia_su_pmax"] = {"r": round(float(np.corrcoef(rat[ok], frac[ok])[0, 1]), 3), "retta": [round(float(x), 3) for x in c],
    "errore_assoluto_mediano_punti": round(100 * float(np.median(np.abs(e))), 1), "DS_frazione_punti": round(100 * float(frac[ok].std()), 1),
    "rapporto_soglia_su_pmax_P10_50_90": [round(float(x), 3) for x in np.percentile(rat[ok], [10, 50, 90])]}
print("Q1 frazione misurata alla soglia contro soglia/potenza massima:", R["Q1_frazione_da_soglia_su_pmax"])
# Q2/Q3: validazione incrociata
def cv(X, y, rep=10, k=10):
    ok = np.all(np.isfinite(X), 1) & np.isfinite(y); X, y = X[ok], y[ok]; err = np.zeros((rep, len(y)))
    for r in range(rep):
        idx = rng.permutation(len(y)); f = np.array_split(idx, k)
        for te in f:
            tr = np.setdiff1d(idx, te); A = np.c_[np.ones(len(tr)), X[tr]]; co = np.linalg.lstsq(A, y[tr], rcond=None)[0]; err[r, te] = np.c_[np.ones(len(te)), X[te]] @ co - y[te]
    e = err.mean(0); return {"n": int(len(y)), "errore_assoluto_mediano": round(float(np.median(np.abs(e))), 3), "errore_pct_mediano": round(100 * float(np.median(np.abs(e / y))), 1),
                             "R2_fuori_campione": round(1 - float((e ** 2).mean() / y.var()), 3)}
modelli = {
    "media della popolazione": np.zeros((n, 0)),
    "massa": np.c_[mass], "massa + sesso + età": np.c_[mass, sex, age], "massa magra": np.c_[lbm], "massa magra + grasso + altezza + sesso + età": np.c_[lbm, fat, h, sex, age],
    "potenza massima": np.c_[pmax], "potenza massima + massa magra + grasso + sesso + età": np.c_[pmax, lbm, fat, sex, age],
    "soglia (Tlac)": np.c_[tlac], "soglia + potenza massima": np.c_[tlac, pmax],
    "tutto (corpo + potenza massima + soglia)": np.c_[pmax, tlac, lbm, fat, h, sex, age]}
R["Q2_VO2max_assoluto_L_min"] = {k: cv(X, vabs) for k, X in modelli.items()}
R["Q3_VO2max_relativo_mL_kg_min"] = {k: cv(X, vrel) for k, X in modelli.items()}
acsm = 10.8 * pmax / mass + 7; e = acsm - vrel; R["Q3_VO2max_relativo_mL_kg_min"]["ACSM 10,8 × W/kg + 7 (senza adattare)"] = {"n": n, "errore_assoluto_mediano": round(float(np.median(np.abs(e))), 2),
    "errore_pct_mediano": round(100 * float(np.median(np.abs(e / vrel))), 1), "errore_medio": round(float(e.mean()), 2)}
for q in ("Q2_VO2max_assoluto_L_min", "Q3_VO2max_relativo_mL_kg_min"):
    print(q)
    for k, v in R[q].items(): print(f"  {k:55s} {v}")
# massa magra: VO2max per kg di massa magra più stabile di quello per kg di massa?
cvm = lambda a: round(float(np.nanstd(a) / np.nanmean(a)), 3)
R["VO2max_per_kg"] = {"per_kg_massa_CV": cvm(vabs * 1000 / mass), "per_kg_massa_magra_CV": cvm(vabs * 1000 / lbm),
                      "differenza_uomini_donne_per_kg_massa_pct": round(100 * (float(np.nanmean(vrel[sex == 1]) / np.nanmean(vrel[sex == 0])) - 1), 1),
                      "differenza_uomini_donne_per_kg_magra_pct": round(100 * (float(np.nanmean((vabs * 1000 / lbm)[sex == 1]) / np.nanmean((vabs * 1000 / lbm)[sex == 0])) - 1), 1)}
print("VO2max per kg:", R["VO2max_per_kg"])
json.dump(R, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
