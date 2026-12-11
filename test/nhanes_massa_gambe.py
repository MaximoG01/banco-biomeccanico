"""Modello F, ipotesi H1 (11/12/2026): le misure del corpo stimano la massa magra delle gambe? Dati NHANES 1999–2006 (CDC, pubblici; dati/nhanes/):
DXA (DXX*: massa magra senza osso delle due gambe DXDLLLE + DXDRLLE, 5 imputazioni multiple per persona → media delle 5), misure del corpo (BMX*: peso,
altezza, BMI, lunghezza della coscia BMXLEG, circonferenze di coscia, polpaccio, braccio, vita), demografia (DEMO*: sesso, età, gravidanza).
Adulti 18–60 anni, non in gravidanza. Fissato prima:
  M0 = quello che la pagina conosce oggi (altezza, peso, sesso, età); M1 = M0 + circonferenza della coscia (il cursore "coscia" della pagina);
  M2 = M1 + lunghezza della coscia; M3 = M2 + polpaccio + vita; più la forma "geometrica" della pagina (massa ∝ circonferenza² × lunghezza).
  Errore fuori campione con validazione incrociata 10 × 5; anche nel sottogruppo "magri e attivi" (BMI 19–26, vita/altezza < 0,5), il più simile ai ciclisti.
  Uscita per il modello F: incertezza (DS) della massa magra delle gambe con e senza la coscia misurata → da confrontare con la prova di recupero.
Limiti dichiarati: NHANES non misura il cavallo né la tibia (il rapporto femore/tibia di Jean non si può verificare qui); popolazione generale, non ciclisti;
la massa magra DXA comprende muscolo, pelle e tendini (non solo muscolo).
Uso: python -I test/nhanes_massa_gambe.py <cartella dati/nhanes> <uscita.json>"""
import sys, os, json
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
cart, out = sys.argv[1], sys.argv[2]
rd = lambda f: pd.read_sas(os.path.join(cart, f), format="xport")
parti = []
for s in ("", "_B", "_C", "_D"):
    d = rd(f"DXX{s}.xpt"); d["gambe"] = (d["DXDLLLE"] + d["DXDRLLE"]) / 1000; d = d.groupby("SEQN", as_index=False)["gambe"].mean()   # media delle 5 imputazioni
    b = rd(f"BMX{s}.xpt")[["SEQN", "BMXWT", "BMXHT", "BMXBMI", "BMXLEG", "BMXTHICR", "BMXCALF", "BMXWAIST", "BMXARMC"]]
    m = rd(f"DEMO{s}.xpt"); m = m[["SEQN", "RIAGENDR", "RIDAGEYR"] + (["RIDEXPRG"] if "RIDEXPRG" in m else [])]
    parti.append(d.merge(b, on="SEQN").merge(m, on="SEQN"))
D = pd.concat(parti, ignore_index=True)
D = D[(D.RIDAGEYR >= 18) & (D.RIDAGEYR <= 60) & (D.get("RIDEXPRG", pd.Series(np.nan, index=D.index)) != 1)].copy()
D["maschio"] = (D.RIAGENDR == 1).astype(float); D["geom"] = D.BMXTHICR ** 2 * D.BMXLEG / 1e4
base = ["BMXHT", "BMXWT", "maschio", "RIDAGEYR"]
MOD = {"M0 altezza, peso, sesso, età (pagina oggi)": base, "M1 + circonferenza coscia": base + ["BMXTHICR"], "M2 + lunghezza coscia": base + ["BMXTHICR", "BMXLEG"],
       "M3 + polpaccio e vita": base + ["BMXTHICR", "BMXLEG", "BMXCALF", "BMXWAIST"], "solo forma geometrica (circonferenza² × lunghezza) + sesso": ["geom", "maschio"],
       "solo circonferenza coscia + sesso": ["BMXTHICR", "maschio"]}
rng = np.random.default_rng(7)
def cv(df, cols, rep=5, k=10):
    df = df.dropna(subset=cols + ["gambe"]); X, y = df[cols].to_numpy(float), df["gambe"].to_numpy(float); e = np.zeros((rep, len(y)))
    for r in range(rep):
        idx = rng.permutation(len(y))
        for te in np.array_split(idx, k):
            tr = np.setdiff1d(idx, te); A = np.c_[np.ones(len(tr)), X[tr]]; co = np.linalg.lstsq(A, y[tr], rcond=None)[0]; e[r, te] = np.c_[np.ones(len(te)), X[te]] @ co - y[te]
    e = e.mean(0)
    return {"n": int(len(y)), "DS_errore_kg": round(float(e.std()), 2), "errore_assoluto_mediano_kg": round(float(np.median(np.abs(e))), 2),
            "errore_pct_mediano": round(100 * float(np.median(np.abs(e / y))), 1), "R2": round(1 - float((e ** 2).mean() / y.var()), 3), "gambe_media_kg": round(float(y.mean()), 1)}
magri = D[(D.BMXBMI >= 19) & (D.BMXBMI <= 26) & (D.BMXWAIST / D.BMXHT < 0.5)]
R = {"n_totale": int(len(D)), "n_magri_attivi": int(len(magri)), "tutti": {}, "magri_attivi": {}, "uomini_magri": {}}
for nome, cols in MOD.items():
    R["tutti"][nome] = cv(D, cols); R["magri_attivi"][nome] = cv(magri, cols); R["uomini_magri"][nome] = cv(magri[magri.maschio == 1], [c for c in cols if c != "maschio"])
for g in ("tutti", "magri_attivi", "uomini_magri"):
    print(g)
    for k, v in R[g].items(): print(f"  {k:62s} {v}")
# per il modello F: la coscia misurata quanto restringe l'incertezza sulla massa delle gambe, nei magri?
um = R["uomini_magri"]; R["per_il_modello_F"] = {"DS_senza_coscia_kg": um["M0 altezza, peso, sesso, età (pagina oggi)"]["DS_errore_kg"], "DS_con_coscia_kg": um["M1 + circonferenza coscia"]["DS_errore_kg"],
    "riduzione_pct": round(100 * (1 - um["M1 + circonferenza coscia"]["DS_errore_kg"] / um["M0 altezza, peso, sesso, età (pagina oggi)"]["DS_errore_kg"]), 1)}
print("per il modello F (uomini magri):", R["per_il_modello_F"])
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
