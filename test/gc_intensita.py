"""Tipo di allenamento (intensità) e curva di potenza (GoldenCheetah OpenData).
Per ogni atleta e anno (stessi filtri di gc_volume.py): ore a settimana e quota del tempo nelle zone di potenza di Coggan
(L1–L2 sotto il 75% della CP, L3 76–90%, L4 91–105%, L5+ sopra il 105%; zone calcolate da GoldenCheetah sulla CP impostata
dall'atleta, quindi dipendono da quanto era aggiornata). Migliori valori dell'anno (seconda uscita migliore) in W/kg.
Dentro lo stesso ciclista (effetti fissi): potenza ~ log(ore) + quota L3 + quota L4 + quota L5+ (riferimento L1–L2).
Intervalli di confidenza bootstrap per atleta (si ricampionano i ciclisti, non le righe).
Uso: python -I test/gc_intensita.py <cartella json> <out.json> [--cp-aggiornata] [--csv righe.csv]"""
import sys, os, json, glob, statistics as st, datetime as dt
from collections import defaultdict
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
KEYS = {"p5s": "5s_critical_power", "p1m": "1m_critical_power", "p5m": "5m_critical_power", "p20m": "20m_critical_power"}
Z = {"L12": ["time_in_zone_L1", "time_in_zone_L2"], "L3": ["time_in_zone_L3"], "L4": ["time_in_zone_L4"], "L5": ["time_in_zone_L5", "time_in_zone_L6", "time_in_zone_L7"]}
num = lambda x: float(x) if not isinstance(x, list) and x not in (None, "") else 0.0
rows = []
for f in glob.glob(os.path.join(sys.argv[1], "*.json")):
    try: d = json.load(open(f, encoding="utf-8-sig"))
    except Exception: continue
    a = d.get("ATHLETE", {}); sex = a.get("gender", "")
    try: yob = int(a.get("yob") or 0)
    except Exception: yob = 0
    Y = defaultdict(lambda: {"t": 0.0, "n": 0, "days": [], "w": [], "cp": [], "z": defaultdict(float), "zt": 0.0, **{k: [] for k in KEYS}})
    for r in d.get("RIDES", []):
        if (r.get("sport") or "").lower() not in ("bike", ""): continue
        m = r.get("METRICS", {}); date = (r.get("date") or "")[:10].replace("/", "-")
        if len(date) < 10: continue
        try: t, w = num(m.get("time_riding")), num(m.get("athlete_weight"))
        except Exception: continue
        if not (0 < t < 12 * 3600) or num(m.get("total_distance")) > 400: continue
        y = Y[date[:4]]; y["t"] += t; y["n"] += 1; y["days"].append(date)
        if 40 <= w <= 130: y["w"].append(w)
        try:
            zz = {k: sum(num(m.get(c)) for c in cs) for k, cs in Z.items()}
            if num(m.get("cp_setting")) > 0 and 0 < sum(zz.values()) <= t * 1.05:
                for k, v in zz.items(): y["z"][k] += v
                y["cp"].append(num(m.get("cp_setting")))
                y["zt"] += sum(zz.values())
        except Exception: pass
        try: cur = {k: num(m.get(v)) for k, v in KEYS.items()}
        except Exception: continue
        if cur["p5s"] <= 0 or cur["p5s"] > 2500 or cur["p20m"] <= 0: continue
        if cur["p1m"] > cur["p5s"] + 1 or cur["p5m"] > cur["p1m"] + 1 or cur["p20m"] > cur["p5m"] + 1: continue
        for k in KEYS: y[k].append(cur[k])
    for yr, y in Y.items():
        if y["n"] < 30 or not y["w"] or len(y["p20m"]) < 5 or y["zt"] < 0.5 * y["t"]: continue   # zone per almeno metà del tempo
        ds = sorted(y["days"]); span = (dt.date.fromisoformat(ds[-1]) - dt.date.fromisoformat(ds[0])).days / 7
        if span < 26: continue
        wt = st.median(y["w"]); best = {k: sorted(y[k])[-2] / wt for k in KEYS}
        if best["p5s"] > 28 or best["p20m"] > 7: continue
        cpr = st.median(y["cp"]) / (0.95 * sorted(y["p20m"])[-2]) if y["cp"] else 0   # CP impostata / 0,95 × miglior 20 min
        age = int(yr) - yob if yob else None
        rows.append({"id": os.path.basename(f)[:8], "sex": sex, "cpr": cpr, "year": int(yr), "age": age if age is not None and 15 <= age <= 85 else None, "h": y["t"] / 3600 / span, **{k: y["z"][k] / y["zt"] for k in Z}, **best})
AGG = "--cp-aggiornata" in sys.argv
M = [r for r in rows if r["sex"] == "M" and (not AGG or 0.85 <= r["cpr"] <= 1.15)]
if AGG: print("solo anni con CP impostata entro ±15% di 0,95 × miglior 20 min")
print(f"{len(rows)} anni-atleta con zone; uomini {len(M)} ({len(set(r['id'] for r in M))} atleti)")
q = lambda k: [round(float(np.percentile([r[k] for r in M], p)) * 100, 1) for p in (25, 50, 75)]
print("quota del tempo (P25/50/75, %): L1–L2", q("L12"), " L3", q("L3"), " L4", q("L4"), " L5+", q("L5"))
by = defaultdict(list)
for r in M: by[r["id"]].append(r)
groups = [rs for rs in by.values() if len(rs) >= 2]
XN = ["logh", "L3", "L4", "L5"]
def design(gs):
    X, Yd = [], {k: [] for k in KEYS}
    for rs in gs:
        A = np.array([[np.log(r["h"]), r["L3"], r["L4"], r["L5"]] for r in rs]); X.append(A - A.mean(0))
        for k in KEYS: v = np.array([r[k] for r in rs]); Yd[k].append(v - v.mean())
    return np.vstack(X), {k: np.concatenate(v) for k, v in Yd.items()}
X, Yd = design(groups); rng = np.random.default_rng(1)
out = {"n": len(M), "atleti": len(set(r["id"] for r in M)), "n_within": int(len(X)), "atleti_within": len(groups),
       "quote": {k: q(k) for k in Z}, "within": {}}
for k in KEYS:
    b = np.linalg.lstsq(X, Yd[k], rcond=None)[0]; bs = []
    for _ in range(400):
        g = [groups[i] for i in rng.integers(0, len(groups), len(groups))]; Xb, Yb = design(g); bs.append(np.linalg.lstsq(Xb, Yb[k], rcond=None)[0])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    out["within"][k] = {n: {"b": round(float(b[i]), 3), "ci": [round(float(lo[i]), 3), round(float(hi[i]), 3)]} for i, n in enumerate(XN)}
    print(f"{k}: raddoppio ore {b[0] * np.log(2):+.2f} W/kg ({lo[0] * np.log(2):+.2f}…{hi[0] * np.log(2):+.2f}); "
          + "; ".join(f"+10 punti di tempo in {n} {b[i] / 10:+.2f} ({lo[i] / 10:+.2f}…{hi[i] / 10:+.2f})" for i, n in enumerate(XN) if i))
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--csv" in sys.argv:                                                   # righe per gc_dowhy.py
    import csv
    with open(sys.argv[sys.argv.index("--csv") + 1], "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, fieldnames=list(M[0].keys())); w.writeheader(); w.writerows(M)

