"""Tre compartimenti con prestazione su BLOCCHI di 2–3 mesi (Jean 18/12/2026: "usa il migliore su 2-3 mesi").
Perché: nel mese singolo la CP dipende dall'occasione di fare sforzi massimali (gc_banister2: l'occasione spiega 22–66% del compartimento
rapido). Su 3 mesi quasi tutti fanno qualche sforzo massimale, e l'occasione pesa meno.
Scelte fissate PRIMA di vedere i risultati:
  BLOCCHI di calendario che non si sovrappongono (trimestri; 2 mesi come controllo). Prestazione = CP in W/kg dai migliori valori a
    3–30 min del blocco (modello lavoro–tempo, R² ≥ 0,98, 1–7 W/kg, W′ > 0); peso = mediana del blocco.
  CARICO: kJ al giorno, forma a saturazione, τ 14 / 90 / 365 (base scelta in gc_banister v1). Compartimenti presi al giorno PRIMA
    dell'inizio del blocco (principale: previsione vera); controllo: presi a metà blocco.
  Inclusione: uomini; blocco con ≥ 4 uscite per mese in media; i 12 mesi prima del blocco con almeno un'uscita ciascuno; ciclisti con
    ≥ 6 blocchi validi. Modelli: M0 = tre compartimenti; M1 = M0 + log(1 + uscite del blocco). Modello misto come v1. Errore nel futuro
    sull'ultimo 25% dei blocchi di ogni ciclista, contro la media del ciclista.
Uso: .venv/Scripts/python -I test/gc_banister3.py <cartella json> <out.json>"""
import sys, os, json, glob, warnings, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gc_banister import ciclista, compartimenti, cp_fit
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")


def blocchi(C, B, quando):
    R = C["R"]; d0 = R[0]["day"]; L = np.zeros((R[-1]["day"] - d0).days + 1)
    for r in R: L[(r["day"] - d0).days] += r["kj"]
    wall = [r["w"] for r in R if r["w"]]
    if not wall: return []
    wmed = float(np.median(wall)); per_mese = defaultdict(list); per_blocco = defaultdict(list)
    for r in R:
        k = r["day"].year * 12 + r["day"].month - 1; per_mese[k].append(r); per_blocco[k // B].append(r)
    righe = []
    for b, rs in sorted(per_blocco.items()):
        k0 = b * B; y, mo = divmod(k0, 12); start = dt.date(y, mo + 1, 1)
        if len(rs) < 4 * B or not all((k0 - j) in per_mese for j in range(1, 13)): continue
        best = defaultdict(float)
        for r in rs:
            for s_, v in r["best"].items(): best[s_] = max(best[s_], v)
        fit = cp_fit(best)
        if not fit or fit[2] < 0.98: continue
        wm = [r["w"] for r in rs if r["w"]]; cp = fit[0] / (float(np.median(wm)) if wm else wmed)
        if not (1 <= cp <= 7): continue
        g = (start - d0).days + (int(B * 30.4 / 2) if quando == "meta" else 0)
        righe.append({"id": C["id"], "blocco": f"{y}-{mo + 1:02d}", "mm": mo + 1, "giorno": g, "y": cp, "usc": np.log1p(len(rs)),
                      "eta": (y - C["yob"]) if C["yob"] and 15 <= y - C["yob"] <= 85 else np.nan})
    if not righe: return []
    F = compartimenti(L, [min(r["giorno"], len(L)) for r in righe], (14, 90, 365))
    return [{**r, "F14": F[14][i], "F90": F[90][i], "F365": F[365][i]} for i, r in enumerate(righe)]


def tabella(Cs, B, quando):
    T = pd.DataFrame([r for C in Cs for r in blocchi(C, B, quando)]).dropna(subset=["eta"])
    T = T[T.groupby("id")["id"].transform("size") >= 6].copy()
    T["ord"] = T.groupby("id")["giorno"].rank(method="first"); T["n"] = T.groupby("id")["id"].transform("size")
    T["prova"] = T["ord"] > 0.75 * T["n"]; T["eta_c"] = T["eta"] - T["eta"].mean()
    for nome, col in (("vel", "F14"), ("med", "F90"), ("len", "F365")):
        c = float(np.median(T[col])) or 1.0; v = 1 - np.exp(-T[col] / c)
        T[f"{nome}_tra"] = v.groupby(T["id"]).transform("mean"); T[f"{nome}_dentro"] = v - T[f"{nome}_tra"]
    T["usc_tra"] = T["usc"].groupby(T["id"]).transform("mean"); T["usc_dentro"] = T["usc"] - T["usc_tra"]
    return T


def adatta(D, nomi, tr):
    fml = "y ~ " + " + ".join(f"{n}_dentro + {n}_tra" for n in nomi) + " + eta_c + C(mm)"
    return smf.mixedlm(fml, tr, groups=tr["id"], re_formula="~med_dentro").fit(method="lbfgs", reml=True)


def valuta(D, nomi):
    m = adatta(D, nomi, D); ci = m.conf_int(); fe = m.fe_params
    eff = {n: [round(float(x * D[f"{n}_dentro"].std()), 3) for x in (fe[f"{n}_dentro"], ci.loc[f"{n}_dentro", 0], ci.loc[f"{n}_dentro", 1])] for n in nomi}
    tr, te = D[~D["prova"]], D[D["prova"]]; mt = adatta(D, nomi, tr); re = mt.random_effects
    def blup(i):
        s = re.get(i); return (0.0, 0.0) if s is None else (float(s.iloc[0]), float(s.get("med_dentro", 0.0)))
    pred = mt.predict(te) + np.array([blup(i)[0] + blup(i)[1] * md for i, md in zip(te["id"], te["med_dentro"])])
    rif = te["id"].map(tr.groupby("id")["y"].mean())
    return {"effetti_W_kg_per_1_DS_dentro": eff, "errore_futuro_W_kg": round(float(np.sqrt(np.mean((te["y"] - pred) ** 2))), 4),
            "errore_media_ciclista": round(float(np.sqrt(np.mean((te["y"] - rif) ** 2))), 4), "convergito": bool(m.converged)}


if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*.json")) if not os.path.basename(f).startswith("_")]
    Cs = [c for c in (ciclista(f) for f in fs) if c]
    res = {"scopo": __doc__.split("Uso:")[0].strip(), "analisi": {}}
    for B, quando in ((3, "inizio"), (2, "inizio"), (3, "meta")):
        D = tabella(Cs, B, quando); k = f"blocchi_{B}_mesi_carico_{quando}"
        res["analisi"][k] = {"blocchi": int(len(D)), "ciclisti": int(D["id"].nunique())}
        for nome, nomi in (("M0", ["vel", "med", "len"]), ("M1", ["vel", "med", "len", "usc"])):
            try: res["analisi"][k][nome] = valuta(D, nomi)
            except Exception as ex: res["analisi"][k][nome] = {"errore": str(ex)}
        print(k, json.dumps(res["analisi"][k], ensure_ascii=False), flush=True)
    json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
