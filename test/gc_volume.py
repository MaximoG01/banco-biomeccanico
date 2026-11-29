"""Volume di allenamento e curva di potenza (GoldenCheetah OpenData).
Per ogni atleta e anno: ore e km a settimana (tutte le uscite in bici, sull'arco di settimane davvero registrate)
e i migliori valori dell'anno (seconda migliore uscita, per robustezza) a 5 s, 1 min, 5 min, 20 min in W/kg.
1) tra ciclisti: quantili per fascia di volume; 2) dentro lo stesso ciclista: variazione della potenza con le ore (effetti fissi).
Uso: python -I test/gc_volume.py <cartella json> <out.json>"""
import sys, os, json, glob, statistics as st
from collections import defaultdict
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
KEYS = {"p5s": "5s_critical_power", "p1m": "1m_critical_power", "p5m": "5m_critical_power", "p20m": "20m_critical_power"}
rows = []
for f in glob.glob(os.path.join(sys.argv[1], "*.json")):
    try: d = json.load(open(f, encoding="utf-8-sig"))
    except Exception: continue
    a = d.get("ATHLETE", {}); sex = a.get("gender", "")
    Y = defaultdict(lambda: {"t": 0.0, "km": 0.0, "n": 0, "days": [], "w": [], **{k: [] for k in KEYS}})
    for r in d.get("RIDES", []):
        if (r.get("sport") or "").lower() not in ("bike", ""): continue
        m = r.get("METRICS", {}); date = (r.get("date") or "")[:10].replace("/", "-")
        if len(date) < 10: continue
        g = lambda k: float(m.get(k) or 0) if not isinstance(m.get(k), list) else 0.0
        try: t, km, w = g("time_riding"), g("total_distance"), g("athlete_weight")
        except Exception: continue
        if not (0 < t < 12 * 3600) or km > 400: continue                       # uscite impossibili
        y = Y[date[:4]]; y["t"] += t; y["km"] += km; y["n"] += 1; y["days"].append(date)
        if 40 <= w <= 130: y["w"].append(w)
        try: cur = {k: g(v) for k, v in KEYS.items()}
        except Exception: continue
        if cur["p5s"] <= 0 or cur["p5s"] > 2500 or cur["p20m"] <= 0: continue
        if cur["p1m"] > cur["p5s"] + 1 or cur["p5m"] > cur["p1m"] + 1 or cur["p20m"] > cur["p5m"] + 1: continue  # curva non decrescente: dato corrotto
        for k in KEYS: y[k].append(cur[k])
    for yr, y in Y.items():
        if y["n"] < 30 or not y["w"] or len(y["p20m"]) < 5: continue
        ds = sorted(y["days"]); import datetime as dt
        span = (dt.date.fromisoformat(ds[-1]) - dt.date.fromisoformat(ds[0])).days / 7
        if span < 26: continue                                                  # almeno sei mesi registrati
        wt = st.median(y["w"]); best = {k: sorted(y[k])[-2] / wt for k in KEYS}
        if best["p5s"] > 28 or best["p20m"] > 7: continue                       # oltre i record: dato non credibile
        rows.append({"id": os.path.basename(f)[:8], "sex": sex, "year": yr, "h": y["t"] / 3600 / span, "km": y["km"] / span, **best})
M = [r for r in rows if r["sex"] == "M"]
print(f"{len(rows)} anni-atleta validi ({len(set(r['id'] for r in rows))} atleti); uomini {len(M)}")
H = np.array([r["h"] for r in M]); KM = np.array([r["km"] for r in M])
bins = [(0, 3), (3, 5), (5, 7), (7, 10), (10, 30)]
out = {"n": len(M), "atleti": len(set(r["id"] for r in M)), "bins": [], "within": {}}
for lo, hi in bins:
    s = [r for r in M if lo <= r["h"] < hi]
    if len(s) < 10: continue
    q = {k: [round(float(np.percentile([r[k] for r in s], p)), 2) for p in (25, 50, 75, 90)] for k in KEYS}
    out["bins"].append({"h": [lo, hi], "n": len(s), "km": round(float(np.median([r["km"] for r in s]))), **q})
    print(f"{lo:>2}–{hi:<2} h/sett (n={len(s):3d}, ~{np.median([r['km'] for r in s]):.0f} km/sett)  20 min W/kg P25/50/75/90: {q['p20m']}   5 s: {q['p5s']}")
# dentro lo stesso ciclista: effetti fissi (si toglie la media di ogni atleta), log delle ore
by = defaultdict(list)
for r in M: by[r["id"]].append(r)
X, Yd = [], {k: [] for k in KEYS}
for rs in by.values():
    if len(rs) < 2: continue
    lh = np.log([r["h"] for r in rs]); X += list(lh - lh.mean())
    for k in KEYS: v = np.array([r[k] for r in rs]); Yd[k] += list(v - v.mean())
X = np.array(X); rng = np.random.default_rng(1)
for k in KEYS:
    y = np.array(Yd[k]); b = (X * y).sum() / (X * X).sum()
    bs = []
    for _ in range(500):
        i = rng.integers(0, len(X), len(X)); bs.append((X[i] * y[i]).sum() / (X[i] ** 2).sum())
    lo_, hi_ = np.percentile(bs, [2.5, 97.5])
    out["within"][k] = {"b": round(float(b), 3), "ci": [round(float(lo_), 3), round(float(hi_), 3)], "n": int(len(X))}
    print(f"dentro lo stesso ciclista, {k}: +{b * np.log(2):.2f} W/kg raddoppiando le ore (IC 95% {lo_ * np.log(2):.2f}…{hi_ * np.log(2):.2f}); {len(X)} anni-atleta")
# tra ciclisti: pendenza sul log delle ore (per confronto)
for k in KEYS:
    y = np.array([r[k] for r in M]); A = np.c_[np.ones(len(H)), np.log(H)]; c, *_ = np.linalg.lstsq(A, y, rcond=None)
    out.setdefault("between", {})[k] = round(float(c[1]), 3)
    print(f"tra ciclisti, {k}: +{c[1] * np.log(2):.2f} W/kg per raddoppio delle ore")
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
