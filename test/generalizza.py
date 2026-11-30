"""Generalizzazione della libreria dei 16 ciclisti (test/libreria-opensim.json, valori fissi di OpenSim): a ogni grado della pedivella,
potenza di ogni muscolo = a(θ) + b(θ)·carico + Σ c_k(θ)·caratteristica_k.
Carico = potenza media al pedale per gamba (misurata). Caratteristiche candidate (standardizzate): cadenza, ginocchio in basso, anca media,
busto, massa, pedivella. Regressione bayesiana con priori normali sulle caratteristiche (ridge: soluzione esatta, niente catene MCMC da far
convergere); carico e intercetta senza priore.
Verifica: "lascia fuori uno" ANNIDATO (il modello — solo carico, carico + una caratteristica, carico + tutte con priore — si sceglie sui 15
rimasti, poi si prevede il sedicesimo). Incertezza: bootstrap sui ciclisti (2000 ricampionamenti).
Uso: python -I test/generalizza.py <libreria-opensim.json> <uscita.json>"""
import sys, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
L = json.load(open(sys.argv[1], encoding="utf-8"))["ciclisti"]; riders = sorted(L); n = len(riders)
muscles = sorted(L[riders[0]]["muscoli"])
COV = [("cadenza_rpm", 10, "rpm"), ("ginocchio_in_basso_deg", 5, "°"), ("anca_media_deg", 5, "°"), ("busto_deg", 5, "°"), ("massa_kg", 10, "kg"), ("pedivella_mm", 5, "mm")]
GR = {"vasti": ["vaslat140", "vasmed", "vasint"], "retto femorale": ["recfem"], "grande gluteo": ["glmax1", "glmax2", "glmax3"], "ileopsoas": ["iliacus", "psoas"],
      "ischiocrurali": ["bflh140", "semimem", "semiten"], "bicipite capo breve": ["bfsh140"], "sartorio": ["sart"], "gastrocnemio": ["gasmed", "gaslat140"],
      "soleo": ["soleus"], "tibiale anteriore": ["tibant"], "adduttori": ["addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx", "grac"]}
GR["altri"] = [m for m in muscles if not any(m in v for v in GR.values())]
Y = {m: np.array([L[p]["muscoli"][m]["W"] for p in riders]) for m in muscles}                    # 16 × 72
for g, ms in GR.items(): Y["G:" + g] = sum(Y[m] for m in ms)
PED = np.array([L[p]["pedale_W"] for p in riders]); load = PED.mean(1)
Z = np.array([[L[p]["ciclista"][k] for k, _, _ in COV] for p in riders], float)
LAMS = [0.3, 1, 3, 10, 30]
MODELS = [("solo carico", [], 0)] + [(k, [i], 0) for i, (k, _, _) in enumerate(COV)] + [(f"tutte, priore λ={l}", list(range(len(COV))), l) for l in LAMS]
def design(idx, cols):
    mu, sd = Z[idx].mean(0), Z[idx].std(0)
    return lambda rows: np.c_[np.ones(len(rows)), load[rows], (Z[rows][:, cols] - mu[cols]) / sd[cols]] if cols else np.c_[np.ones(len(rows)), load[rows]]
def fit(idx, y, cols, lam):
    D = design(idx, cols); X = D(idx); P = np.diag([0, 0] + [lam] * len(cols))
    B = np.linalg.solve(X.T @ X + P + 1e-9 * np.eye(X.shape[1]), X.T @ y[idx]); return lambda rows: D(rows) @ B, B
def loo_err(idx, y, cols, lam):
    e = []
    for i in idx:
        tr = [j for j in idx if j != i]; f, _ = fit(tr, y, cols, lam); e.append(((f([i])[0] - y[i]) ** 2).mean())
    return np.mean(e)
def score(y, pred):
    return np.sqrt(((pred - y) ** 2).mean()) / np.sqrt((y ** 2).mean()), np.corrcoef(pred, y)[0, 1]
res = {}; allidx = list(range(n))
print("Verifica su ciclisti mai visti (lascia fuori uno annidato), errore RMS per grado / RMS del muscolo, e forma r")
print(f"{'muscolo':22s} {'solo carico':>16s} {'modello scelto':>16s}  scelto sui 16 (quante volte nei 16 giri)")
for g in GR:
    y = Y["G:" + g]; base, nest, picks = [], [], []
    for i in allidx:
        tr = [j for j in allidx if j != i]
        f0, _ = fit(tr, y, [], 0); base.append(score(y[i], f0([i])[0]))
        best = min(MODELS, key=lambda M: loo_err(tr, y, M[1], M[2])); picks.append(best[0])
        f, _ = fit(tr, y, best[1], best[2]); nest.append(score(y[i], f([i])[0]))
    full = min(MODELS, key=lambda M: loo_err(allidx, y, M[1], M[2]))
    b, s = np.mean(base, 0), np.mean(nest, 0)
    res[g] = {"solo_carico": {"errore": round(b[0], 3), "r": round(b[1], 3)}, "annidato": {"errore": round(s[0], 3), "r": round(s[1], 3)}, "scelto": full[0],
              "scelte_nei_giri": {k: picks.count(k) for k in set(picks)}}
    print(f"{g:22s} {100 * b[0]:5.0f}%  r {b[1]:.2f}   {100 * s[0]:5.0f}%  r {s[1]:.2f}   {full[0]} ({picks.count(full[0])}/16)")
# effetto di ogni caratteristica (una alla volta, con il carico) sul lavoro medio del giro del muscolo: bootstrap sui ciclisti
rng = np.random.default_rng(1); NB = 2000; boots = [rng.integers(0, n, n) for _ in range(NB)]
print("\nEffetto sulla potenza media del giro (W per gamba, a carico uguale), mediana e intervallo 95% bootstrap; * = intervallo che non comprende 0")
print(f"{'muscolo':22s} " + " ".join(f"{('+' + str(u) + ' ' + un + ' ' + k.split('_')[0]):>20s}" for k, u, un in COV))
EFF = {}
for g in GR:
    y = Y["G:" + g].mean(1); row = []; EFF[g] = {}
    for i, (k, u, un) in enumerate(COV):
        est = []
        for bi in boots:
            if len(set(bi)) < 5: continue
            X = np.c_[np.ones(n), load, Z[:, i]][bi]; est.append(np.linalg.lstsq(X, y[bi], rcond=None)[0][2] * u)
        lo, me, hi = np.percentile(est, [2.5, 50, 97.5]); EFF[g][k] = [round(lo, 2), round(me, 2), round(hi, 2)]
        row.append(f"{me:+6.1f} ({lo:+.1f}…{hi:+.1f}){'*' if lo > 0 or hi < 0 else ' '}")
    print(f"{g:22s} " + " ".join(f"{r:>20s}" for r in row))
# modello finale per ciascuno dei 40 muscoli: scelto con "lascia fuori uno" sui 16; coefficienti per grado con intervallo bootstrap
fin = {}
for m in muscles:
    y = Y[m]; M = min(MODELS, key=lambda M: loo_err(allidx, y, M[1], M[2])); f, B = fit(allidx, y, M[1], M[2])
    bs = []
    for bi in boots[:500]:
        if len(set(bi)) < 8: continue
        D = design(list(bi), M[1]); X = D(list(bi)); P = np.diag([0, 0] + [M[2]] * len(M[1]))
        bs.append(np.linalg.solve(X.T @ X + P + 1e-9 * np.eye(X.shape[1]), X.T @ y[bi]))
    bs = np.array(bs)
    fin[m] = {"modello": M[0], "caratteristiche": [COV[i][0] for i in M[1]], "media": Z[:, M[1]].mean(0).round(3).tolist(), "ds": Z[:, M[1]].std(0).round(3).tolist(),
              "coef": B.round(4).tolist(), "coef_ic95": np.percentile(bs, [2.5, 97.5], 0).round(4).tolist()}
# controllo: la somma dei 40 muscoli prevista fuori campione contro il pedale misurato
e = []
for i in allidx:
    tr = [j for j in allidx if j != i]; tot = np.zeros(72)
    for m in muscles:
        M = fin[m]; cols = [k for k, (c, _, _) in enumerate(COV) if c in M["caratteristiche"]]; lam = 0 if len(cols) <= 1 else float(M["modello"].split("=")[1])
        f, _ = fit(tr, Y[m], cols, lam); tot += f([i])[0]
    e.append((tot.mean() - PED[i].mean(), np.corrcoef(tot, PED[i])[0, 1]))
e = np.array(e)
print(f"\nsomma dei 40 muscoli prevista sul ciclista lasciato fuori contro il suo pedale: scarto medio {np.abs(e[:, 0]).mean():.1f} W, forma r {e[:, 1].mean():.2f} (min {e[:, 1].min():.2f})")
json.dump({"fonte": "test/libreria-opensim.json (Clancy 2023, OpenSim/Moco)", "carico": "potenza media al pedale per gamba (W)",
           "caratteristiche": [{"nome": k, "unita": un} for k, _, un in COV], "gruppi": GR, "verifica": res, "effetti_bootstrap": EFF, "muscoli": fin},
          open(sys.argv[2], "w", encoding="utf-8"), separators=(",", ":"))
print("scritto", sys.argv[2])
