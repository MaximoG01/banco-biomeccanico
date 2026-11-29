"""Analisi delle catene di test/nuovo_mcmc.py: convergenza (R-hat di Gelman-Rubin sui costi di popolazione), adattamento ai ciclisti
di allenamento, previsione dei ciclisti mai visti (P12–P16) con costi estratti dalla popolazione, bootstrap sui ciclisti,
confronto con il modello non allenato (costi uguali). Uscita: costi di popolazione (media e dispersione) per il banco.
Uso: python -I test/nuovo_mcmc_analisi.py <os16.json> <os-muscoli.json> <muscoli-opensim.json> <uscita.json> <catena0.json> <catena1.json> …"""
import sys, os, json, importlib.util
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
osj, omj, mpj, out = sys.argv[1:5]; chains = [json.load(open(f, encoding="utf-8")) for f in sys.argv[5:]]
sys.argv = ["mc", osj, omj, mpj, os.devnull, "0"]
src = open(os.path.join(os.path.dirname(__file__), "nuovo_mcmc.py"), encoding="utf-8").read().split("rng = np.random.default_rng")[0]
ns = {"__file__": os.path.join(os.path.dirname(__file__), "nuovo_mcmc.py"), "__name__": "mc"}; exec(compile(src, "nuovo_mcmc.py", "exec"), ns)
GN, FREE, REF, tr, te, evalr, score, CMP = ns["GN"], ns["FREE"], ns["REF"], ns["tr"], ns["te"], ns["evalr"], ns["score"], ns["CMP"]
MU = np.array([c["mu"] for c in chains]); TAU = np.array([c["tau"] for c in chains])          # catene × estrazioni × gruppi
def rhat(x):   # x: catene × estrazioni
    m, n = x.shape; B = n * x.mean(1).var(ddof=1); Wv = x.var(1, ddof=1).mean(); return np.sqrt(((n - 1) / n * Wv + B / n) / Wv) if Wv > 0 else 1.0
print("convergenza (R-hat, ideale < 1,1): " + " · ".join(f"{GN[g]} {rhat(MU[:, :, g]):.2f}" for g in FREE))
mu_all = MU.reshape(-1, len(GN)); tau_all = TAU.reshape(-1, len(GN)); rng = np.random.default_rng(1)
cg = list(CMP)
def show(tag, R, S):
    print(f"{tag}: forma r media {np.nanmean(R):.2f} · " + " ".join(f"{g} {np.nanmean(R[:, k]):.2f}" for k, g in enumerate(cg)))
    print(f"   errore quote (punti) media {S.mean():.1f} · " + " ".join(f"{g} {S[:, k].mean():.0f}" for k, g in enumerate(cg)))
zero = np.zeros(len(GN))
Rb_tr, Sb_tr = score(tr, lambda p: evalr(p, zero)); show("non allenato, ciclisti di allenamento", Rb_tr, Sb_tr)
Rb_te, Sb_te = score(te, lambda p: evalr(p, zero)); show("non allenato, ciclisti di verifica", Rb_te, Sb_te)
def post_mean(p, W):   # media delle previsioni su estrazioni dei costi del ciclista
    sel = W[rng.integers(0, len(W), 30)]; outs = [evalr(p, w) for w in sel]
    return {g: np.mean([o[0][g] for o in outs], 0) for g in CMP}, {g: np.mean([o[1][g] for o in outs]) for g in CMP}
Wtr = {p: np.vstack([np.array(c["W"][p]) for c in chains]) for p in tr}
Rf, Sf = score(tr, lambda p: post_mean(p, Wtr[p])); show("allenato, ciclisti di allenamento (il modello diventa quel ciclista?)", Rf, Sf)
def pop_draws(k=30):
    i = rng.integers(0, len(mu_all), k); w = rng.normal(mu_all[i], tau_all[i]); w[:, REF] = 0; return w
Rt, St = score(te, lambda p: post_mean(p, pop_draws())); show("allenato, ciclisti di VERIFICA mai visti", Rt, St)
bs = []
for _ in range(2000):
    k = rng.integers(0, len(te), len(te)); bs.append((np.nanmean(Rt[k]) - np.nanmean(Rb_te[k]), St[k].mean() - Sb_te[k].mean()))
bs = np.array(bs)
print(f"bootstrap (2000) sui ciclisti di verifica, allenato − non allenato: forma {np.nanmean(Rt) - np.nanmean(Rb_te):+.2f} (IC 95% {np.percentile(bs[:, 0], 2.5):+.2f}…{np.percentile(bs[:, 0], 97.5):+.2f}) · "
      f"quote {St.mean() - Sb_te.mean():+.1f} punti (IC 95% {np.percentile(bs[:, 1], 2.5):+.1f}…{np.percentile(bs[:, 1], 97.5):+.1f})")
m, t = mu_all.mean(0), tau_all.mean(0)
print("costi di popolazione exp(μ) [tra ciclisti exp(μ ± τ)]: " + " · ".join(f"{GN[g]} {np.exp(m[g]):.2f} [{np.exp(m[g] - t[g]):.2f}–{np.exp(m[g] + t[g]):.2f}]" for g in range(len(GN))))
json.dump({"gruppi": GN, "mu": m.round(4).tolist(), "tau": t.round(4).tolist(), "rhat": [round(float(rhat(MU[:, :, g])), 3) for g in range(len(GN))]}, open(out, "w", encoding="utf-8"), indent=1)
