"""Nuovo modello (SPECS §2bis), passo 2c: allenamento con MCMC gerarchico dei 40 muscoli copiati da OpenSim (test/nuovo_modello.py).
Parametri: log-costo di 12 gruppi muscolari (vasti = 0 di riferimento) per ogni ciclista ~ N(μ_g, τ_g²): la variabilità tra ciclisti resta.
Verosimiglianza: attivazioni assolute di ogni gruppo lungo il giro e quote del lavoro positivo contro OpenSim dello stesso ciclista.
Allenamento P01–P11; verifica P12–P16 mai visti (costi estratti dalla popolazione); bootstrap sui ciclisti; 3 catene con R-hat.
Uso: python -I test/nuovo_mcmc.py <os16.json> <os-muscoli.json> <muscoli-opensim.json> <uscita.json> [iterazioni] [catena]"""
import sys, os, json, importlib.util
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
osj, omj, mpj, out = sys.argv[1:5]; ITER = int(sys.argv[5]) if len(sys.argv) > 5 else 1500; CHAIN = int(sys.argv[6]) if len(sys.argv) > 6 else 0
sys.argv = ["nm", osj, omj, mpj]
spec = importlib.util.spec_from_file_location("nm", os.path.join(os.path.dirname(__file__), "nuovo_modello.py")); nm = importlib.util.module_from_spec(spec); spec.loader.exec_module(nm)
MUS = nm.MUS; OS = nm.OS
GW = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "bfsh": ["bfsh140"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
      "ilio": ["iliacus", "psoas"], "sart": ["sart"], "add": ["addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx", "grac"],
      "glmed": ["glmed1", "glmed2", "glmed3", "glmin1", "glmin2", "glmin3", "piri", "tfl"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"],
      "foot": ["tibant", "tibpost", "edl", "ehl", "fdl", "fhl", "perbrev", "perlong"]}
GN = list(GW); REF = GN.index("vast"); FREE = [g for g in range(len(GN)) if g != REF]
IDX = np.zeros(len(MUS), int)
for g, ms in GW.items():
    for m in ms: IDX[MUS.index(m)] = GN.index(g)
CMP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten", "bfsh140"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
       "ilio": ["iliacus", "psoas"], "sart": ["sart"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
riders = sorted(OS); tr = [p for p in riders if int(p[1:]) <= 11]; te = [p for p in riders if int(p[1:]) > 11]
D = {}
for p in riders:
    d = nm.prep(p); k = np.arange(0, d["n"], 3)                              # un istante su tre (velocità)
    D[p] = {"d": {**{x: d[x][k] for x in ("Fa", "Fp", "MA", "V", "Mj")}, "n": len(k)},
            "aO": {g: np.mean([np.array(OS[p]["series"]["a"][m])[k] for m in ms], 0) for g, ms in CMP.items()},
            "sO": {g: 100 * sum(OS[p]["mus"][m]["Ppos"] for m in ms) / sum(OS[p]["mus"][m]["Ppos"] for m in MUS) for g, ms in CMP.items()}}
SA, SS = 0.04, 2.5
def evalr(p, lw):
    r = nm.solve_fast(D[p]["d"], np.exp(lw[IDX])); A = r["A"]; pos = np.clip(r["P"], 0, None).mean(0); tot = pos.sum()
    am = {g: A[:, [MUS.index(m) for m in ms]].mean(1) for g, ms in CMP.items()}; sm = {g: 100 * pos[[MUS.index(m) for m in ms]].sum() / tot for g, ms in CMP.items()}
    return am, sm
def loglik(p, lw):
    am, sm = evalr(p, lw); n = D[p]["d"]["n"]
    return -sum(((am[g] - D[p]["aO"][g]) ** 2).sum() for g in CMP) / (2 * SA ** 2) * (12 / n) - sum((sm[g] - D[p]["sO"][g]) ** 2 for g in CMP) / (2 * SS ** 2)
def score(ps, draw):   # forma (r) e errore delle quote per ciclista
    R, S = [], []
    for p in ps:
        am, sm = draw(p); R.append([np.corrcoef(am[g], D[p]["aO"][g])[0, 1] if am[g].std() > 1e-9 else 0 for g in CMP]); S.append([abs(sm[g] - D[p]["sO"][g]) for g in CMP])
    return np.array(R), np.array(S)
rng = np.random.default_rng(100 + CHAIN)
W = {p: rng.normal(0, 0.3, len(GN)) * (np.arange(len(GN)) != REF) for p in tr}; mu = rng.normal(0, 0.3, len(GN)) * (np.arange(len(GN)) != REF); tau = np.full(len(GN), 0.5)
ll = {p: loglik(p, W[p]) for p in tr}; step = {p: 0.2 for p in tr}; acc = {p: 0 for p in tr}
lp = lambda w: -(((w[FREE] - mu[FREE]) / tau[FREE]) ** 2).sum() / 2
draws = []; burn = ITER // 2
for it in range(ITER):
    for p in tr:
        prop = W[p].copy(); prop[FREE] += rng.normal(0, step[p], len(FREE)); l2 = loglik(p, prop)
        if np.log(rng.random()) < (l2 + lp(prop)) - (ll[p] + lp(W[p])): W[p], ll[p] = prop, l2; acc[p] += 1
        if it < burn and it % 50 == 49: step[p] *= 1.2 if acc[p] / 50 > 0.3 else 0.8; acc[p] = 0
    Wm = np.array([W[p] for p in tr]); n = len(tr)
    for g in FREE:
        v = 1 / (n / tau[g] ** 2 + 1 / 4); mu[g] = rng.normal(v * Wm[:, g].sum() / tau[g] ** 2, np.sqrt(v))          # priore μ ~ N(0, 2²)
        t2 = abs(tau[g] + rng.normal(0, 0.1)); lt = lambda t: -n * np.log(t) - ((Wm[:, g] - mu[g]) ** 2).sum() / (2 * t * t) - t * t / (2 * 1.0)
        if t2 > 0.02 and np.log(rng.random()) < lt(t2) - lt(tau[g]): tau[g] = t2
    if it >= burn and it % 5 == 0: draws.append({"mu": mu.copy(), "tau": tau.copy(), "W": {p: W[p].copy() for p in tr}})
    if it % 250 == 249: print(f"catena {CHAIN}: {it + 1}/{ITER} · log-verosimiglianza media {np.mean(list(ll.values())):.1f}", flush=True)
json.dump({"GN": GN, "mu": [d["mu"].tolist() for d in draws], "tau": [d["tau"].tolist() for d in draws], "W": {p: [d["W"][p].tolist() for d in draws] for p in tr}},
          open(out, "w", encoding="utf-8"))
