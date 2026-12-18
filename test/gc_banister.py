"""Carico di allenamento e prestazione con TRE compartimenti (settimane, mesi, anni), appaiato sul singolo ciclista (Jean 17–18/12/2026).
Dati: GoldenCheetah OpenData (riepiloghi JSON di test/gc_scarica.py). Scelte fissate PRIMA di vedere i risultati:
  PRESTAZIONE (metrica dalla curva intensità–durata): per ogni mese i migliori valori a 3, 5, 8, 10, 20, 30 min; modello lavoro–tempo
    (lavoro = CP·t + W′) sulle durate disponibili (≥ 4); CP in W/kg è la prestazione; il mese vale se R² ≥ 0,98, 1 ≤ CP ≤ 7 W/kg, W′ > 0.
  CARICO (intensità × durata, calcolato da noi, non dalla soglia impostata nel programma): per uscita durata_h × (xPower/CP90)² × 100,
    con CP90 = CP stimata dai migliori valori dei 90 giorni PRECEDENTI (stesso modello); IF limitato a 1,5. Controllo: lavoro meccanico (kJ).
  COMPARTIMENTI: Fk(t) = media esponenziale del carico giornaliero fino al giorno prima del mese, costante τk; τ veloce ∈ {7, 14} giorni,
    τ medio ∈ {42, 90}, τ lento = 365. Forme: lineare, logaritmica log(1+F), a saturazione 1−exp(−F/c) con c = mediana di F.
  MODELLO MISTO: y = livello personale + Σk guadagno_k · f(Fk) + età + mese dell'anno; ogni Fk scomposto in media del ciclista (tra) e
    scarto dalla sua media (dentro); intercetta e pendenza del compartimento medio diverse per ciclista.
  SCELTA (forma e τ): errore nel prevedere il FUTURO di ogni ciclista: per ogni ciclista l'ultimo 25% dei mesi fa da prova; confronto con il
    riferimento "media del ciclista". Si tiene il modello con l'errore minore.
  Inclusione: uomini; mese con ≥ 4 uscite; i 12 mesi precedenti con almeno un'uscita ciascuno (altrimenti riposo e non registrato si
    confondono e il compartimento lento non ha senso); ciclisti con ≥ 8 mesi validi.
Limiti: osservazionale; la CP mensile è bassa nei mesi senza sforzi massimali; il modello di Banister ha parametri poco identificabili sul
singolo (qui stimati in un modello misto, che prende in prestito informazione dagli altri ciclisti); solo uomini.
Uso: .venv/Scripts/python -I test/gc_banister.py <cartella json> <out.json>"""
import sys, os, json, glob, warnings, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding="utf-8")
DUR = {"3m": 180, "5m": 300, "8m": 480, "10m": 600, "20m": 1200, "30m": 1800}


def num(v):
    try: return float(v) if not isinstance(v, list) else 0.0
    except Exception: return 0.0


def cp_fit(best):
    """best: {secondi: watt}; modello lavoro–tempo; restituisce (CP, W′, R²) o None"""
    t = np.array(sorted(best));
    if len(t) < 4: return None
    W = np.array([best[s] * s for s in t]); A = np.c_[t, np.ones_like(t)]
    (cp, wp), *_ = np.linalg.lstsq(A, W, rcond=None)
    r2 = 1 - np.sum((W - A @ [cp, wp]) ** 2) / np.sum((W - W.mean()) ** 2)
    return (cp, wp, r2) if wp > 0 and cp > 0 else None


def ciclista(f):
    try: d = json.load(open(f, encoding="utf-8-sig"))
    except Exception: return None                                          # file danneggiato
    a = d.get("ATHLETE", {})
    if a.get("gender") != "M": return None
    try: yob = int(a.get("yob") or 0)
    except Exception: yob = 0
    R = []
    for r in d.get("RIDES", []):
        if (r.get("sport") or "").lower() not in ("bike", ""): continue
        m = r.get("METRICS", {}); s = (r.get("date") or "")[:10].replace("/", "-")
        try: day = dt.date.fromisoformat(s)
        except Exception: continue
        t = num(m.get("time_riding")) or num(m.get("workout_time"))
        if not (0 < t < 12 * 3600): continue
        xp = num(m.get("skiba_xpower")) or num(m.get("average_power")); w = num(m.get("athlete_weight"))
        best = {DUR[k]: num(m.get(f"{k}_critical_power")) for k in DUR}
        best = {s_: v for s_, v in best.items() if 30 < v < 700}
        if any(best.get(a_, 0) < best.get(b_, 0) - 1 for a_, b_ in zip(sorted(best), sorted(best)[1:])): best = {}   # curva non decrescente
        R.append({"day": day, "t": t, "xp": xp if 0 < xp < 700 else 0.0, "kj": num(m.get("total_work")), "w": w if 40 <= w <= 130 else None, "best": best})
    if len(R) < 100: return None
    R.sort(key=lambda r: r["day"]); return {"id": os.path.basename(f)[:8], "yob": yob, "R": R}


def serie(C, misura="tss"):
    """carico giornaliero (array dal primo all'ultimo giorno) e tabella mensile (CP W/kg, CP90 per il carico)"""
    R = C["R"]; d0 = R[0]["day"]; nd = (R[-1]["day"] - d0).days + 1; L = np.zeros(nd)
    wall = [r["w"] for r in R if r["w"]]; wmed = float(np.median(wall)) if wall else None
    if not wmed: return None
    # CP dei 90 giorni precedenti, aggiornata per mese (per l'intensità relativa del carico)
    per_mese = defaultdict(list)
    for r in R: per_mese[(r["day"].year, r["day"].month)].append(r)
    mesi = sorted(per_mese); cp90 = {}
    for (y, mo) in mesi:
        m0 = dt.date(y, mo, 1); fin = [r for r in R if m0 - dt.timedelta(days=90) <= r["day"] < m0]
        b = defaultdict(float)
        for r in fin:
            for s_, v in r["best"].items(): b[s_] = max(b[s_], v)
        fit = cp_fit(b); cp90[(y, mo)] = fit[0] if fit and fit[2] >= 0.98 else None
    for r in R:
        i = (r["day"] - d0).days
        if misura == "kj": L[i] += r["kj"]; continue
        cp = cp90.get((r["day"].year, r["day"].month))
        if not cp or not r["xp"]: continue
        IF = min(r["xp"] / cp, 1.5); L[i] += r["t"] / 3600 * IF ** 2 * 100
    righe = []
    for (y, mo) in mesi:
        rs = per_mese[(y, mo)]
        if len(rs) < 4: continue
        prec = [((y * 12 + mo - 1 - k) // 12, (y * 12 + mo - 1 - k) % 12 + 1) for k in range(1, 13)]
        if not all(p in per_mese for p in prec): continue
        b = defaultdict(float)
        for r in rs:
            for s_, v in r["best"].items(): b[s_] = max(b[s_], v)
        fit = cp_fit(b)
        if not fit or fit[2] < 0.98: continue
        wm = [r["w"] for r in rs if r["w"]]; w = float(np.median(wm)) if wm else wmed; cp = fit[0] / w
        if not (1 <= cp <= 7): continue
        righe.append({"id": C["id"], "mese": f"{y}-{mo:02d}", "mm": mo, "giorno": (dt.date(y, mo, 1) - d0).days, "y": cp,
                      "eta": (y - C["yob"]) if C["yob"] and 15 <= y - C["yob"] <= 85 else np.nan})
    return L, righe


def compartimenti(L, giorni, taus):
    out = {}
    for tau in taus:
        a = np.exp(-1 / tau); F = np.zeros(len(L) + 1)
        for i, v in enumerate(L): F[i + 1] = a * F[i] + (1 - a) * v                # F[i] = carico mediato fino al giorno i−1 (escluso il giorno i)
        out[tau] = np.array([F[g] for g in giorni])
    return out


def costruisci(Cs, misura):
    righe = []
    TAUS = (7, 14, 42, 90, 365)
    for C in Cs:
        s = serie(C, misura)
        if not s: continue
        L, rr = s
        if len(rr) < 8: continue
        F = compartimenti(L, [r["giorno"] for r in rr], TAUS)
        for i, r in enumerate(rr): righe.append({**r, **{f"F{t}": F[t][i] for t in TAUS}})
    T = pd.DataFrame(righe).dropna(subset=["eta"])
    T = T[T.groupby("id")["id"].transform("size") >= 8].copy()
    T["ord"] = T.groupby("id")["giorno"].rank(method="first"); T["n"] = T.groupby("id")["id"].transform("size")
    T["prova"] = T["ord"] > 0.75 * T["n"]; T["eta_c"] = T["eta"] - T["eta"].mean()
    return T


def forma(x, tipo, c):
    return x if tipo == "lineare" else (np.log1p(x) if tipo == "log" else 1 - np.exp(-x / c))


def adatta(T, tf, tm, tipo, solo_stima=False):
    D = T.copy(); termini = []
    for nome, tau in (("vel", tf), ("med", tm), ("len", 365)):
        c = float(np.median(D[f"F{tau}"])) or 1.0
        v = forma(D[f"F{tau}"], tipo, c)
        D[f"{nome}_tra"] = v.groupby(D["id"]).transform("mean"); D[f"{nome}_dentro"] = v - D[f"{nome}_tra"]
        termini += [f"{nome}_dentro", f"{nome}_tra"]
    fml = "y ~ " + " + ".join(termini) + " + eta_c + C(mm)"
    tr = D if solo_stima else D[~D["prova"]]
    m = smf.mixedlm(fml, tr, groups=tr["id"], re_formula="~med_dentro").fit(method="lbfgs", reml=True)
    if solo_stima: return m, D
    te = D[D["prova"]]; re = m.random_effects
    def blup(i):                                                            # intercetta e pendenza personali stimate sui mesi di stima
        s = re.get(i)
        return (0.0, 0.0) if s is None else (float(s.iloc[0]), float(s.get("med_dentro", 0.0)))
    pred = m.predict(te) + np.array([blup(i)[0] + blup(i)[1] * md for i, md in zip(te["id"], te["med_dentro"])])
    rif = te["id"].map(tr.groupby("id")["y"].mean())                         # riferimento: media del ciclista nei mesi di stima
    return float(np.sqrt(np.mean((te["y"] - pred) ** 2))), float(np.sqrt(np.mean((te["y"] - rif) ** 2)))


if __name__ == "__main__":
    fs = [f for f in glob.glob(os.path.join(sys.argv[1], "*.json")) if not os.path.basename(f).startswith("_")]
    Cs = [c for c in (ciclista(f) for f in fs) if c]; print(f"{len(Cs)} ciclisti uomini con ≥ 100 uscite", flush=True)
    res = {"scopo": __doc__.split("Uso:")[0].strip(), "confronti": [], "scelto": None}
    for misura in ("tss", "kj"):
        T = costruisci(Cs, misura); print(f"[{misura}] {len(T)} mesi, {T['id'].nunique()} ciclisti, {int(T['prova'].sum())} mesi di prova", flush=True)
        for tipo in ("lineare", "log", "saturazione"):
            for tf in (7, 14):
                for tm in (42, 90):
                    try: e, e0 = adatta(T, tf, tm, tipo)
                    except Exception as ex: print("errore", misura, tipo, tf, tm, ex); continue
                    r = {"carico": misura, "forma": tipo, "tau_veloce": tf, "tau_medio": tm, "tau_lento": 365, "errore_W_kg": round(e, 4), "errore_media_ciclista": round(e0, 4)}
                    res["confronti"].append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
    best = min(res["confronti"], key=lambda r: r["errore_W_kg"]); res["scelto"] = best
    T = costruisci(Cs, best["carico"]); m, D = adatta(T, best["tau_veloce"], best["tau_medio"], best["forma"], solo_stima=True)
    ci = m.conf_int(); fe = m.fe_params
    sd = {nome: float(D[f"{nome}_dentro"].std()) for nome in ("vel", "med", "len")}
    res["stima_finale"] = {"mesi": int(len(D)), "ciclisti": int(D["id"].nunique()),
        "effetti_W_kg_per_1_DS_dentro_il_ciclista": {nome: [round(float(fe[f"{nome}_dentro"] * sd[nome]), 3), round(float(ci.loc[f"{nome}_dentro", 0] * sd[nome]), 3), round(float(ci.loc[f"{nome}_dentro", 1] * sd[nome]), 3)] for nome in sd},
        "effetti_tra_ciclisti_coefficienti": {nome: [round(float(fe[f"{nome}_tra"]), 3), round(float(ci.loc[f"{nome}_tra", 0]), 3), round(float(ci.loc[f"{nome}_tra", 1]), 3)] for nome in sd},
        "DS_pendenze_individuali_compartimento_medio_per_1_DS": round(float(np.sqrt(max(m.cov_re.loc["med_dentro", "med_dentro"], 0))) * sd["med"], 3),
        "DS_livello_personale_W_kg": round(float(np.sqrt(m.cov_re.iloc[0, 0])), 3), "convergito": bool(m.converged)}
    print(json.dumps(res["stima_finale"], ensure_ascii=False), flush=True)
    json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
