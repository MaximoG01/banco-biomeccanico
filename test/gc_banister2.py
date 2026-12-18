"""Tre compartimenti, pulizia (18/12/2026): il compartimento rapido positivo è allenamento o "più occasioni di sforzi massimali"?
Base fissa dalla v1 (test/gc_banister.py, scelta sull'errore nel futuro): carico in kJ, forma a saturazione, τ 14 / 90 / 365 giorni.
Scelte fissate PRIMA di vedere i risultati:
  OCCASIONI (nel mese misurato): n_uscite; n_sforzi = uscite in cui il migliore a 5 min o a 20 min è ≥ 95% della potenza prevista dalla
    CP dei 90 giorni precedenti (CP90 + W′90/t). Entrano come log(1+n), scomposte in media del ciclista e scarto. Il mese senza CP90 si toglie.
  INTENSITÀ (curva propria): carico giornaliero = ore × max(0, IF − 0,75), IF = xPower / CP90 (max 1,5); compartimento τ 42 giorni,
    forma a saturazione con c = mediana dei valori positivi.
  MODELLI: M0 = v1; M1 = M0 + occasioni; M2 = M1 + intensità. Stesso modello misto (intercetta e pendenza del compartimento medio per ciclista).
  CRITERIO: se l'effetto del rapido (W/kg per 1 DS dentro il ciclista) scende di almeno metà da M0 a M1, il rapido era soprattutto occasione.
    Errore nel futuro (ultimo 25% dei mesi di ogni ciclista) per M0, M1, M2. Nota: le occasioni sono del mese misurato, quindi M1/M2 servono
    a interpretare, non a prevedere un mese che non è ancora avvenuto.
Uso: .venv/Scripts/python -I test/gc_banister2.py <cartella json> <out.json>"""
import sys, os, json, glob, warnings, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gc_banister import ciclista, serie, compartimenti, cp_fit
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")


def extra(C):
    """per mese: CP90 (cp, W′) dai 90 giorni prima; occasioni; carico giornaliero di intensità"""
    R = C["R"]; d0 = R[0]["day"]; nd = (R[-1]["day"] - d0).days + 1; Li = np.zeros(nd)
    per_mese = defaultdict(list)
    for r in R: per_mese[(r["day"].year, r["day"].month)].append(r)
    occ = {}
    for (y, mo), rs in per_mese.items():
        m0 = dt.date(y, mo, 1); b = defaultdict(float)
        for r in R:
            if m0 - dt.timedelta(days=90) <= r["day"] < m0:
                for s_, v in r["best"].items(): b[s_] = max(b[s_], v)
        fit = cp_fit(b)
        if not fit or fit[2] < 0.98: continue
        cp, wp, _ = fit
        dure = sum(1 for r in rs if any(r["best"].get(t, 0) >= 0.95 * (cp + wp / t) for t in (300, 1200)))
        occ[f"{y}-{mo:02d}"] = (len(rs), dure)
        for r in rs:
            if r["xp"]: Li[(r["day"] - d0).days] += r["t"] / 3600 * max(0.0, min(r["xp"] / cp, 1.5) - 0.75)
    return occ, Li


def costruisci(Cs):
    righe = []
    for C in Cs:
        s = serie(C, "kj")
        if not s: continue
        L, rr = s
        occ, Li = extra(C); rr = [r for r in rr if r["mese"] in occ]
        if len(rr) < 8: continue
        g = [r["giorno"] for r in rr]; F = compartimenti(L, g, (14, 90, 365)); Fi = compartimenti(Li, g, (42,))[42]
        for i, r in enumerate(rr):
            n, h = occ[r["mese"]]
            righe.append({**r, "F14": F[14][i], "F90": F[90][i], "F365": F[365][i], "Fint": Fi[i], "n_usc": np.log1p(n), "n_sf": np.log1p(h)})
    T = pd.DataFrame(righe).dropna(subset=["eta"])
    T = T[T.groupby("id")["id"].transform("size") >= 8].copy()
    T["ord"] = T.groupby("id")["giorno"].rank(method="first"); T["n"] = T.groupby("id")["id"].transform("size")
    T["prova"] = T["ord"] > 0.75 * T["n"]; T["eta_c"] = T["eta"] - T["eta"].mean()
    return T


def prepara(T):
    D = T.copy()
    def scomponi(nome, v):
        D[f"{nome}_tra"] = v.groupby(D["id"]).transform("mean"); D[f"{nome}_dentro"] = v - D[f"{nome}_tra"]
    for nome, col in (("vel", "F14"), ("med", "F90"), ("len", "F365")):
        c = float(np.median(D[col])) or 1.0; scomponi(nome, 1 - np.exp(-D[col] / c))
    pos = D["Fint"][D["Fint"] > 0]; c = float(np.median(pos)) if len(pos) else 1.0
    scomponi("int", 1 - np.exp(-D["Fint"] / c)); scomponi("usc", D["n_usc"]); scomponi("sf", D["n_sf"])
    return D


MOD = {"M0": ["vel", "med", "len"], "M1": ["vel", "med", "len", "usc", "sf"], "M2": ["vel", "med", "len", "usc", "sf", "int"]}


def adatta(D, nomi, tr):
    fml = "y ~ " + " + ".join(f"{n}_dentro + {n}_tra" for n in nomi) + " + eta_c + C(mm)"
    return smf.mixedlm(fml, tr, groups=tr["id"], re_formula="~med_dentro").fit(method="lbfgs", reml=True)


def errore(D, nomi):
    tr, te = D[~D["prova"]], D[D["prova"]]; m = adatta(D, nomi, tr); re = m.random_effects
    def blup(i):
        s = re.get(i); return (0.0, 0.0) if s is None else (float(s.iloc[0]), float(s.get("med_dentro", 0.0)))
    pred = m.predict(te) + np.array([blup(i)[0] + blup(i)[1] * md for i, md in zip(te["id"], te["med_dentro"])])
    rif = te["id"].map(tr.groupby("id")["y"].mean())
    return float(np.sqrt(np.mean((te["y"] - pred) ** 2))), float(np.sqrt(np.mean((te["y"] - rif) ** 2)))


if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*.json")) if not os.path.basename(f).startswith("_")]
    Cs = [c for c in (ciclista(f) for f in fs) if c]
    D = prepara(costruisci(Cs)); print(f"{len(D)} mesi, {D['id'].nunique()} ciclisti", flush=True)
    res = {"scopo": __doc__.split("Uso:")[0].strip(), "mesi": int(len(D)), "ciclisti": int(D["id"].nunique()), "modelli": {}}
    for k, nomi in MOD.items():
        m = adatta(D, nomi, D); ci = m.conf_int(); fe = m.fe_params
        eff = {n: [round(float(x * D[f"{n}_dentro"].std()), 3) for x in (fe[f"{n}_dentro"], ci.loc[f"{n}_dentro", 0], ci.loc[f"{n}_dentro", 1])] for n in nomi}
        e, e0 = errore(D, nomi)
        res["modelli"][k] = {"effetti_W_kg_per_1_DS_dentro": eff, "errore_futuro_W_kg": round(e, 4), "errore_media_ciclista": round(e0, 4), "convergito": bool(m.converged)}
        print(k, json.dumps(res["modelli"][k], ensure_ascii=False), flush=True)
    v0, v1 = res["modelli"]["M0"]["effetti_W_kg_per_1_DS_dentro"]["vel"][0], res["modelli"]["M1"]["effetti_W_kg_per_1_DS_dentro"]["vel"][0]
    res["verdetto_rapido"] = {"M0": v0, "M1": v1, "riduzione": round(1 - v1 / v0, 3) if v0 else None,
                              "soprattutto_occasione": bool(v0 and v1 <= 0.5 * v0)}
    print(json.dumps(res["verdetto_rapido"], ensure_ascii=False))
    json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
