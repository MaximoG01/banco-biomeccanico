"""Nuovo modello (SPECS §2bis), passo 2b: i 40 muscoli copiati da OpenSim (test/muscoli-opensim.json) distribuiscono i momenti articolari
di ogni ciclista con lo stesso criterio di Moco (minimo di Σ w·a², 0 ≤ a ≤ 1), istante per istante.
Ingressi per ciclista (da OpenSim, test/opensim16.py): angoli di anca, ginocchio e caviglia e momenti articolari dei muscoli (Σ forza × braccio).
Muscoli: lunghezza muscolo-tendine e bracci dalle formule (scalate sulla taglia del ciclista); tendine rigido; fibra = (L − tendine)/cos(pennazione);
forza = F0 · (a · fl · fv + passiva) · cos(pennazione), curve di DeGroote e Fregly 2016 (fl allargata ×1,5) come in Moco.
Senza parametri allenati (w = 1) deve già riprodurre le attivazioni di OpenSim: è la verifica della copia.
Uso: python -I test/nuovo_modello.py <os16.json> <os-muscoli.json> <muscoli-opensim.json> [P01 …]"""
import sys, json
import numpy as np
from scipy.optimize import lsq_linear
sys.stdout.reconfigure(encoding="utf-8")
osj, omj, mpj = sys.argv[1:4]; only = sys.argv[4:]
OS = json.load(open(osj, encoding="utf-8")); OM = json.load(open(omj, encoding="utf-8")); MP = json.load(open(mpj, encoding="utf-8"))
SM = MP["seg_media"]; MUS = list(MP["muscles"]); J = ["hip", "knee", "ankle"]
B1 = [(0.8150671134243542, 1.055033428970575, 0.162384573599574, 0.063303448465465), (0.433004984392647, 0.716775413397760, -0.029947116970696, 0.200356847296188), (0.1, 1.0, 0.353553390593274, 0.0)]
def fl(l): l = (l - 1) / 1.5 + 1; return sum(b1 * np.exp(-0.5 * (l - b2) ** 2 / (b3 + b4 * l) ** 2) for b1, b2, b3, b4 in B1)
fpe = lambda l: np.clip((np.exp(4 * (l - 1) / 0.6) - 1) / (np.exp(4) - 1), 0, None)
def fv(v): d1, d2, d3, d4 = -0.3211346127989808, -8.149, -0.374, 0.8825327733249912; x = d2 * v + d3; return d1 * np.log(x + np.sqrt(x * x + 1)) + d4
def poly(m, q):   # lunghezza (m) e bracci (m, segno di OpenSim) dalla formula, q = angoli in radianti (n × 3)
    P = MP["muscles"][m]; cr = [J.index(j) for j in P["joints"]]; c = np.array(P["coef"]); L = np.zeros(len(q)); MA = np.zeros((len(q), 3))
    for t, k in zip(P["terms"], c):
        L += k * np.prod([q[:, cc] ** e for cc, e in zip(cr, t)], axis=0)
        for jj, cc in enumerate(cr):
            if t[jj] > 0: MA[:, cc] -= k * t[jj] * q[:, cc] ** (t[jj] - 1) * np.prod([q[:, c2] ** e for c2, e in zip(cr, t) if c2 != cc], axis=0)
    return L, MA
def prep(p):
    s = OS[p]["series"]; t = np.array(s["t"]); q = np.radians(np.c_[s["hip"], s["knee"], s["ankle"]]); sc = (OM[p]["seg"]["femore"] + OM[p]["seg"]["tibia"]) / SM
    Mj = np.array([sum(np.array(s["F"][m]) * np.array(s["ma"][m][j]) / 1000 for m in s["F"]) for j in J]).T          # momenti dei muscoli di OpenSim (n × 3)
    n = len(t); Fa = np.zeros((n, len(MUS))); Fp = np.zeros((n, len(MUS))); MA = np.zeros((n, 3, len(MUS))); V = np.zeros((n, len(MUS)))
    for k, m in enumerate(MUS):
        P = MP["muscles"][m]; L, ma = poly(m, q); L, ma = L * sc, ma * sc; l0, lts = P["l0"] * sc, P["lts"] * sc
        lf = np.sqrt(np.clip((L - lts) ** 2 + (l0 * np.sin(P["pen"])) ** 2, 1e-6, None)); ca = np.clip((L - lts) / lf, 0.3, 1)   # pennazione a spessore costante
        vf = np.gradient(L, t) * ca; ln, vn = lf / l0, vf / (P["vmax"] * l0)
        Fa[:, k] = P["F0"] * fl(ln) * fv(np.clip(vn, -1, 1)) * ca; Fp[:, k] = P["F0"] * fpe(ln) * ca; MA[:, :, k] = ma; V[:, k] = -np.gradient(L, t)
    return {"Fa": Fa, "Fp": Fp, "MA": MA, "V": V, "Mj": Mj, "n": n}
def solve_fast(d, w, rho=1e4):
    """min Σ w·a² + ρ·|momenti − Σ a·(braccio·forza)|², 0 ≤ a ≤ 1 (ρ grande: i momenti si rispettano). Insieme attivo con rilascio
    (condizioni di ottimalità): un muscolo bloccato a 0 si libera se la soluzione lo vuole positivo, uno bloccato a 1 se lo vuole sotto 1."""
    n, K = d["n"], len(w); A = np.zeros((n, K)); res = np.zeros(n)
    for i in range(n):
        Bm = d["MA"][i] * d["Fa"][i]; tg = d["Mj"][i] - d["MA"][i] @ d["Fp"][i]; sc = 1 / (np.abs(Bm).max() + 1e-9); B = Bm * sc; t = tg * sc
        lo = np.zeros(K, bool); hi = np.zeros(K, bool)
        for _ in range(40):
            fr = ~(lo | hi); iw = np.where(fr, 1 / w, 0.0); r = t - B[:, hi].sum(1)
            lam = np.linalg.solve(np.eye(3) / rho + (B * iw) @ B.T, r); g = B.T @ lam / w     # g = attivazione "desiderata" da ogni muscolo
            a = np.where(fr, g, np.where(hi, 1.0, 0.0))
            nlo = (fr & (g < 0)) | (lo & (g <= 0)); nhi = (fr & (g > 1)) | (hi & (g >= 1))
            if (nlo == lo).all() and (nhi == hi).all(): break
            lo, hi = nlo, nhi & ~nlo
        a = np.clip(a, 0, 1); A[i] = a; res[i] = np.linalg.norm(Bm @ a - tg) / (np.linalg.norm(d["Mj"][i]) + 1)
    Ftot = A * d["Fa"] + d["Fp"]; return {"A": A, "F": Ftot, "P": Ftot * d["V"], "res": float(res.mean())}
def solve_exact(d, w):
    n, K = d["n"], len(w); A = np.zeros((n, K)); res = np.zeros(n)
    for i in range(n):
        Bm = d["MA"][i] * d["Fa"][i]; tg = d["Mj"][i] - d["MA"][i] @ d["Fp"][i]; sc2 = 1 / (np.abs(tg).max() + 1)
        M = np.vstack([Bm * sc2 * 30, np.diag(np.sqrt(w))]); y = np.r_[tg * sc2 * 30, np.zeros(K)]
        a = lsq_linear(M, y, bounds=(0, 1), method="bvls").x; A[i] = a; res[i] = np.linalg.norm(Bm @ a - tg) / (np.linalg.norm(d["Mj"][i]) + 1)
    Ftot = A * d["Fa"] + d["Fp"]; return {"A": A, "F": Ftot, "P": Ftot * d["V"], "res": float(res.mean())}
def run(p, w=None):
    return solve_fast(prep(p), np.ones(len(MUS)) if w is None else w)
if __name__ == "__main__":
    riders = only or sorted(OS)
    GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten", "bfsh140"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
             "ilio": ["iliacus", "psoas"], "sart": ["sart"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
    allr = {g: [] for g in GROUP}; sh_m = {g: [] for g in GROUP}; sh_o = {g: [] for g in GROUP}; resid = []
    for p in riders:
        r = run(p); s = OS[p]["series"]; resid.append(r["res"])
        pos_m = np.clip(r["P"], 0, None).mean(0); tot_m = pos_m.sum(); tot_o = sum(OS[p]["mus"][m]["Ppos"] for m in MUS)
        for g, ms in GROUP.items():
            ks = [MUS.index(m) for m in ms]; am = r["A"][:, ks].mean(1); ao = np.mean([s["a"][m] for m in ms], 0)
            allr[g].append(np.corrcoef(am, ao)[0, 1] if am.std() > 1e-9 else 0)
            sh_m[g].append(100 * pos_m[ks].sum() / tot_m); sh_o[g].append(100 * sum(OS[p]["mus"][m]["Ppos"] for m in ms) / tot_o)
        print(f"{p}: residuo dei momenti {r['res']:.3f} · forma r " + " ".join(f"{g} {allr[g][-1]:.2f}" for g in GROUP), flush=True)
    print(f"\nmedia su {len(riders)} ciclisti (senza parametri allenati): residuo {np.mean(resid):.3f}")
    print("forma delle attivazioni (r): " + " · ".join(f"{g} {np.mean(v):.2f}" for g, v in allr.items()))
    print("quote del lavoro, nuovo modello / OpenSim: " + " · ".join(f"{g} {np.mean(sh_m[g]):.0f}/{np.mean(sh_o[g]):.0f}%" for g in GROUP))
