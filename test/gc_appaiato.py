"""Volume e prestazione APPAIATI sul singolo ciclista, mese per mese (Jean 17/12/2026: "analizzando la prestazione in base ai km/settimana
medi negli ultimi 6 mesi, appaiato sul soggetto singolo", senza perdere la variabilità tra individui).
Dati: GoldenCheetah OpenData (riepiloghi JSON scaricati con test/gc_scarica.py). Scelte fissate PRIMA di vedere i risultati:
  - unità = ciclista × mese; prestazione y = miglior 20 min del mese in W/kg (peso: mediana del mese, altrimenti del ciclista);
    mese valido con ≥ 4 uscite e ≥ 2 uscite con il valore dei 20 min;
  - esposizione x = km/settimana medi nei 6 mesi PRECEDENTI (m−6 … m−1, il mese della prestazione escluso), solo se tutti e 6 i mesi
    hanno almeno un'uscita registrata (altrimenti non si distingue il riposo dal non registrato); scala log2 → effetto per raddoppio;
  - modello misto: y ~ x_dentro + x_tra + età + mese dell'anno, con intercetta E pendenza di x_dentro diverse per ciclista
    (x_tra = media del ciclista, x_dentro = scarto dalla sua media: scomposizione di Mundlak). Si stimano: effetto dentro il ciclista,
    effetto tra ciclisti, deviazione standard delle pendenze individuali (quanto la risposta al volume varia da un ciclista all'altro);
  - stessi filtri di qualità di test/gc_volume.py (uscite impossibili, curva non decrescente, 20 min ≤ 7 W/kg);
  - sensibilità: 2ª migliore del mese; ore invece di km; finestra di 3 mesi; senza i mesi dopo un calo brusco del volume (mese precedente
    < 50% della media dei 6: possibile malattia o infortunio); mesi non sovrapposti (uno ogni 6, contro l'autocorrelazione); donne a parte.
Limiti: osservazionale; la prestazione si vede solo se il ciclista ha fatto uno sforzo massimale nel mese; le finestre si sovrappongono
(errori standard ottimisti nel modello principale: per questo la sensibilità a mesi non sovrapposti).
Uso: .venv/Scripts/python -I test/gc_appaiato.py <cartella json> <out.json>"""
import sys, os, json, glob, warnings, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")


def num(v):
    try: return float(v) if not isinstance(v, list) else 0.0
    except Exception: return 0.0


def leggi(cartella):
    righe = []
    for f in glob.glob(os.path.join(cartella, "*.json")):
        try: d = json.load(open(f, encoding="utf-8-sig"))
        except Exception: continue
        a = d.get("ATHLETE", {}); sex = a.get("gender", "")
        try: yob = int(a.get("yob") or 0)
        except Exception: yob = 0
        M = defaultdict(lambda: {"km": 0.0, "t": 0.0, "n": 0, "w": [], "p20": [], "p5s": [], "p1m": [], "p5m": [], "giorni": set()})
        for r in d.get("RIDES", []):
            if (r.get("sport") or "").lower() not in ("bike", ""): continue
            m = r.get("METRICS", {}); date = (r.get("date") or "")[:10].replace("/", "-")
            if len(date) < 10: continue
            t, km, w = num(m.get("time_riding")), num(m.get("total_distance")), num(m.get("athlete_weight"))
            if not (0 < t < 12 * 3600) or km > 400: continue
            p = {k: num(m.get(f"{k}_critical_power")) for k in ("5s", "1m", "5m", "20m")}
            c = M[date[:7]]; c["km"] += km; c["t"] += t; c["n"] += 1; c["giorni"].add(date)
            if 40 <= w <= 130: c["w"].append(w)
            ok = 0 < p["20m"] <= p["5m"] + 1 <= p["1m"] + 2 <= p["5s"] + 3 and p["5s"] <= 2500
            if ok: c["p20"].append(p["20m"]); c["p5s"].append(p["5s"]); c["p1m"].append(p["1m"]); c["p5m"].append(p["5m"])
        if not M: continue
        wall = [x for c in M.values() for x in c["w"]]
        wmed = float(np.median(wall)) if wall else None
        for mese, c in M.items():
            righe.append({"id": os.path.basename(f)[:8], "sex": sex, "yob": yob, "mese": mese, "km": c["km"], "h": c["t"] / 3600, "n": c["n"],
                          "w": float(np.median(c["w"])) if c["w"] else wmed, "p20": sorted(c["p20"]), "p5s": sorted(c["p5s"]), "p1m": sorted(c["p1m"]), "p5m": sorted(c["p5m"])})
    return pd.DataFrame(righe)


def tabella(D, fin=6, misura="km", seconda=False, calo=False, durata="p20"):
    out = []
    for cid, g in D.groupby("id"):
        g = g.set_index("mese"); idx = set(g.index)
        for mese, r in g.iterrows():
            if r["n"] < 4 or len(r[durata]) < 2 or not r["w"]: continue
            y0 = dt.date(int(mese[:4]), int(mese[5:]), 1)
            prec = [(y0.replace(day=1) - pd.DateOffset(months=k)).strftime("%Y-%m") for k in range(1, fin + 1)]
            if not all(p in idx for p in prec): continue
            sett = sum(pd.Period(p).days_in_month for p in prec) / 7
            x = sum(g.loc[p, misura] for p in prec) / sett
            if x <= 0: continue
            if calo and g.loc[prec[0], misura] / (pd.Period(prec[0]).days_in_month / 7) < 0.5 * x: continue
            y = (r[durata][-2] if seconda else r[durata][-1]) / r["w"]
            if not (0.5 < y <= {"p20": 7, "p5m": 8.5, "p1m": 13, "p5s": 28}[durata]): continue
            eta = int(mese[:4]) - r["yob"] if r["yob"] else None
            out.append({"id": cid, "sex": r["sex"], "mese": mese, "mm": int(mese[5:]), "x": np.log2(x), "x_lin": x, "y": y,
                        "eta": eta if eta is not None and 15 <= eta <= 85 else np.nan})
    T = pd.DataFrame(out)
    if T.empty: return T
    T = T[T.groupby("id")["id"].transform("size") >= 6].copy()             # almeno 6 mesi validi per stimare una pendenza individuale
    T["x_tra"] = T.groupby("id")["x"].transform("mean"); T["x_dentro"] = T["x"] - T["x_tra"]
    T["eta_c"] = T["eta"] - T["eta"].mean()
    return T


def stima(T, nome):
    if T.empty or "eta_c" not in T: return {"nome": nome, "nota": "nessun dato valido"}
    T = T.dropna(subset=["eta_c"])
    if len(T) < 50 or T["id"].nunique() < 10: return {"nome": nome, "nota": "troppo pochi dati", "mesi": len(T), "ciclisti": int(T["id"].nunique())}
    m = smf.mixedlm("y ~ x_dentro + x_tra + eta_c + C(mm)", T, groups=T["id"], re_formula="~x_dentro").fit(method="lbfgs", reml=True)
    ci = m.conf_int()
    re = m.random_effects; pend = np.array([m.fe_params["x_dentro"] + v.get("x_dentro", 0.0) for v in re.values()])
    sd_p = float(np.sqrt(max(m.cov_re.loc["x_dentro", "x_dentro"], 0))) if "x_dentro" in m.cov_re.index else None
    r = {"nome": nome, "mesi": int(len(T)), "ciclisti": int(T["id"].nunique()),
         "km_sett_mediana": round(float(np.median(T["x_lin"])), 1),
         "dentro_W_kg_per_raddoppio": [round(float(m.fe_params["x_dentro"]), 3), round(float(ci.loc["x_dentro", 0]), 3), round(float(ci.loc["x_dentro", 1]), 3)],
         "tra_W_kg_per_raddoppio": [round(float(m.fe_params["x_tra"]), 3), round(float(ci.loc["x_tra", 0]), 3), round(float(ci.loc["x_tra", 1]), 3)],
         "DS_pendenze_individuali": None if sd_p is None else round(sd_p, 3),
         "pendenze_individuali_P10_P50_P90": [round(float(np.percentile(pend, q)), 3) for q in (10, 50, 90)],
         "quota_ciclisti_pendenza_positiva": round(float(np.mean(pend > 0)), 2),
         "DS_intercette_W_kg": round(float(np.sqrt(m.cov_re.iloc[0, 0])), 3),
         "convergito": bool(m.converged)}
    print(json.dumps(r, ensure_ascii=False), flush=True)
    return r


if __name__ == "__main__":
    D = leggi(sys.argv[1]); print(f"{D['id'].nunique()} atleti, {len(D)} mesi-atleta letti", flush=True)
    res = {"scopo": __doc__.split("Uso:")[0].strip(), "analisi": []}
    U = D[D["sex"] == "M"]
    T = tabella(U); res["analisi"].append(stima(T, "principale: uomini, km/sett 6 mesi, miglior 20 min"))
    res["analisi"].append(stima(tabella(U, seconda=True), "2ª migliore del mese"))
    res["analisi"].append(stima(tabella(U, misura="h"), "ore/settimana invece di km"))
    res["analisi"].append(stima(tabella(U, fin=3), "finestra di 3 mesi"))
    res["analisi"].append(stima(tabella(U, calo=True), "senza mesi dopo un calo brusco del volume"))
    if not T.empty:
        Tn = T.sort_values(["id", "mese"]); Tn = Tn[Tn.groupby("id").cumcount() % 6 == 0]
        res["analisi"].append(stima(Tn, "mesi non sovrapposti (uno ogni 6)"))
    res["analisi"].append(stima(tabella(D[D["sex"] == "F"]), "donne"))
    # 18/12: per la pagina (ingresso = ore a settimana), tutte le durate della tabella, stesso disegno
    res["pagina_ore"] = {d: stima(tabella(U, misura="h", durata=d), f"pagina: ore/settimana 6 mesi, {d}") for d in ("p5s", "p1m", "p5m", "p20")}
    json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
