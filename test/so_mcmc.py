"""Il nostro modello muscolare allenato sui casi individuali di OpenSim (Clancy et al. 2023), con MCMC gerarchico e bootstrap.
Ogni ciclista: i suoi momenti articolari (anca, ginocchio, caviglia) copiati da OpenSim, la sua geometria e i bracci di leva di OpenSim
(test/so-export.js). In ogni posizione i nostri 8 gruppi producono quei momenti con il minimo Σ w·a² (a ≥ 0; NNLS con penalità sul residuo).
Parametri: log w del ciclista r e del gruppo g (vasti = 0 come riferimento) ~ N(μ_g, τ_g²): la variabilità tra ciclisti resta nel modello.
Verosimiglianza: forma dell'attivazione di ogni gruppo (scala libera per ciclista) e quote del lavoro positivo contro OpenSim dello stesso ciclista.
Allenamento: P01–P11. Verifica: P12–P16 mai visti (previsione dalla popolazione: w ~ N(μ, τ) estratto dal posteriore), bootstrap sui ciclisti.
Uso: python -I test/so_mcmc.py <cartella progetto con gli zip> <os16.json> <so16.json> <momenti-opensim.json> <uscita.json> [iterazioni]"""
import sys, os, json
import numpy as np
from scipy.optimize import nnls
sys.stdout.reconfigure(encoding="utf-8")
root, osj, soj, momj, out = sys.argv[1:6]; ITER = int(sys.argv[6]) if len(sys.argv) > 6 else 2000
sys.argv = [sys.argv[0], root, osj, os.devnull]
src = open(os.path.join(os.path.dirname(__file__), "copia_opensim.py"), encoding="utf-8").read().split("tr = [p for p in riders")[0]
ns = {"__file__": "copia_opensim.py"}; exec(compile(src, "copia_opensim.py", "exec"), ns)
OS, A, riders = ns["OS"], ns["A"], ns["riders"]
SO = json.load(open(soj, encoding="utf-8")); MOM = json.load(open(momj, encoding="utf-8"))["riders"]
IDS = SO["ids"]; NG = len(IDS); REF = IDS.index("vast"); FREE = [g for g in range(NG) if g != REF]
G = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
     "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
D = {}
for p in riders:
    rows = SO[p]; Aq = np.array([[x["Aq"] for x in row] for row in rows])            # 72 × 8 × 3
    F = np.array([[x["F"] for x in row] for row in rows]); V = np.array([[x["v"] for x in row] for row in rows])
    Q = np.array([np.array(MOM[p][j]) * MOM[p]["Tm"] for j in ("hip", "knee", "ankle")]).T   # 72 × 3, segno di OpenSim
    aO = np.array([np.mean([A[p][m] for m in G[g]], 0) for g in IDS])                 # 8 × 72
    tot = sum(sum(OS[p]["mus"][m]["Ppos"] for m in ms) for ms in G.values()); sO = np.array([100 * sum(OS[p]["mus"][m]["Ppos"] for m in G[g]) / tot for g in IDS])
    D[p] = {"Aq": Aq, "F": F, "V": V, "Q": Q, "aO": aO, "sO": sO}
LAM = 30.0
def solve(p, w, sign=1.0):   # attivazioni 8 × 72 con costi w
    d = D[p]; a = np.zeros((NG, 72)); sw = np.sqrt(w)
    for i in range(72):
        B = d["Aq"][i].T; q = sign * d["Q"][i]; sc = np.sqrt(LAM) / (np.abs(q).max() + 1.0)
        M = np.vstack([B * sc, np.diag(sw)]); y = np.r_[q * sc, np.zeros(NG)]
        a[:, i] = nnls(M, y, maxiter=200)[0]
    return a
def metrics(p, a):
    d = D[p]; pw = (a * d["F"].T * np.clip(d["V"].T, 0, None)).sum(1); s = 100 * pw / pw.sum() if pw.sum() > 0 else np.zeros(NG)
    r = np.array([np.corrcoef(a[g], d["aO"][g])[0, 1] if a[g].std() > 1e-9 else 0.0 for g in range(NG)])
    return r, s
SA, SS = 0.15, 3.0   # deviazioni della verosimiglianza: forma (scala libera) e quote del lavoro (punti %)
def loglik(p, a):
    d = D[p]; ll = 0.0
    for g in range(NG):
        x, y = a[g], d["aO"][g]; k = (x @ y) / (x @ x) if x @ x > 0 else 0.0
        ll -= ((k * x - y) ** 2).sum() / (2 * (SA * y.max()) ** 2 * 72 / 12)          # ~12 gradi di libertà effettivi lungo il giro
    _, s = metrics(p, a); ll -= ((s - d["sO"]) ** 2).sum() / (2 * SS ** 2)
    return ll
# segno dei momenti: quello che rende fattibile (residuo minore) la soluzione con costi uguali
res = {}
for sg in (1.0, -1.0):
    e = []
    for p in riders[:4]:
        a = solve(p, np.ones(NG), sg); e.append(np.mean([np.linalg.norm(D[p]["Aq"][i].T @ a[:, i] - sg * D[p]["Q"][i]) / (np.linalg.norm(D[p]["Q"][i]) + 1) for i in range(72)]))
    res[sg] = np.mean(e)
SIGN = min(res, key=res.get); print(f"segno dei momenti: {SIGN:+.0f} (residuo relativo {res[SIGN]:.2f}; con l'altro {res[-SIGN]:.2f})")
tr = [p for p in riders if int(p[1:]) <= 11]; te = [p for p in riders if int(p[1:]) > 11]
def report(tag, A_by_p):
    R, S = [], []
    for p, a in A_by_p.items():
        r, s = metrics(p, a); R.append(r); S.append(np.abs(s - D[p]["sO"]))
    R, S = np.array(R), np.array(S)
    print(f"{tag}: forma r media {np.nanmean(R):.2f} · per gruppo " + " ".join(f"{IDS[g]} {np.nanmean(R[:, g]):.2f}" for g in range(NG)))
    print(f"   errore quote del lavoro (punti) media {S.mean():.1f} · per gruppo " + " ".join(f"{IDS[g]} {S[:, g].mean():.0f}" for g in range(NG)))
    return R, S
base_tr = {p: solve(p, np.ones(NG), SIGN) for p in tr}; base_te = {p: solve(p, np.ones(NG), SIGN) for p in te}
report("costi uguali, ciclisti di allenamento", base_tr); Rb, Sb = report("costi uguali, ciclisti di verifica", base_te)
# ---- MCMC gerarchico (Metropolis dentro Gibbs) ----
rng = np.random.default_rng(7)
W = {p: np.zeros(NG) for p in tr}; mu = np.zeros(NG); tau = np.full(NG, 0.5)
cache = {p: loglik(p, solve(p, np.exp(W[p]), SIGN)) for p in tr}; step = {p: 0.25 for p in tr}; acc = {p: 0 for p in tr}
lp_w = lambda w: -(((w[FREE] - mu[FREE]) / tau[FREE]) ** 2).sum() / 2 - np.log(tau[FREE]).sum()
draws = []; burn = ITER // 2
for it in range(ITER):
    for p in tr:
        prop = W[p].copy(); prop[FREE] += rng.normal(0, step[p], len(FREE))
        llp = loglik(p, solve(p, np.exp(prop), SIGN))
        if np.log(rng.random()) < (llp + lp_w(prop)) - (cache[p] + lp_w(W[p])):
            W[p] = prop; cache[p] = llp; acc[p] += 1
        if it < burn and it % 50 == 49: step[p] *= 1.2 if acc[p] / 50 > 0.3 else 0.8; acc[p] = 0
    Wm = np.array([W[p] for p in tr])
    for g in FREE:   # popolazione: μ (normale coniugata, priore N(0, 1)) e τ (Metropolis, semi-normale 0,5)
        n = len(tr); v = 1 / (n / tau[g] ** 2 + 1); mu[g] = rng.normal(v * Wm[:, g].sum() / tau[g] ** 2, np.sqrt(v))
        t2 = abs(tau[g] + rng.normal(0, 0.1)); lt = lambda t: -n * np.log(t) - ((Wm[:, g] - mu[g]) ** 2).sum() / (2 * t * t) - t * t / (2 * 0.25)
        if t2 > 0.02 and np.log(rng.random()) < lt(t2) - lt(tau[g]): tau[g] = t2
    if it >= burn and it % 10 == 0: draws.append({"mu": mu.copy(), "tau": tau.copy(), "W": {p: W[p].copy() for p in tr}})
    if it % 200 == 199: print(f"  {it + 1}/{ITER} · log-verosimiglianza media {np.mean(list(cache.values())):.1f}", flush=True)
# adattamento ai ciclisti di allenamento (media del posteriore individuale): il modello "diventa" quel ciclista?
fit_tr = {p: np.mean([solve(p, np.exp(d["W"][p]), SIGN) for d in draws[::5]], 0) for p in tr}
report("allenato, ciclisti di allenamento (stessi ciclisti)", fit_tr)
# previsione dei ciclisti mai visti: costi estratti dalla popolazione
pred_te = {p: np.mean([solve(p, np.exp(np.where(np.arange(NG) == REF, 0, rng.normal(d["mu"], d["tau"]))), SIGN) for d in draws[::3]], 0) for p in te}
Rt, St = report("allenato, ciclisti di VERIFICA (mai visti)", pred_te)
# bootstrap sui ciclisti di verifica: miglioramento rispetto ai costi uguali
bs = []
for _ in range(2000):
    k = rng.integers(0, len(te), len(te)); bs.append((np.nanmean(Rt[k]) - np.nanmean(Rb[k]), St[k].mean() - Sb[k].mean()))
bs = np.array(bs)
print(f"bootstrap (2000) sui ciclisti di verifica: forma r {np.nanmean(Rt) - np.nanmean(Rb):+.2f} (IC 95% {np.percentile(bs[:, 0], 2.5):+.2f}…{np.percentile(bs[:, 0], 97.5):+.2f}) · "
      f"errore quote {St.mean() - Sb.mean():+.1f} punti (IC 95% {np.percentile(bs[:, 1], 2.5):+.1f}…{np.percentile(bs[:, 1], 97.5):+.1f})")
MU = np.mean([d["mu"] for d in draws], 0); TAU = np.mean([d["tau"] for d in draws], 0)
print("costi di popolazione exp(μ) [intervallo tra ciclisti exp(μ ± τ)]: " + " · ".join(f"{IDS[g]} {np.exp(MU[g]):.2f} [{np.exp(MU[g] - TAU[g]):.2f}–{np.exp(MU[g] + TAU[g]):.2f}]" for g in range(NG)))
json.dump({"ids": IDS, "sign": SIGN, "mu": MU.round(3).tolist(), "tau": TAU.round(3).tolist(), "W": {p: np.mean([d["W"][p] for d in draws], 0).round(3).tolist() for p in tr}},
          open(out, "w", encoding="utf-8"), indent=1)
