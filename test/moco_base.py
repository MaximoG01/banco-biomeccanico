"""Base Moco (Clancy et al. 2023, gold standard): i 40 muscoli della gamba destra in 72 punti del giro (0° = punto morto superiore).
Per ciclista (1–6), carico (10/30/50) e cadenza (60–120 rpm): angoli di anca, ginocchio e caviglia; per ogni muscolo attivazione,
lunghezza normalizzata delle fibre, forza delle fibre, potenza meccanica (forza × velocità di accorciamento) e costo metabolico (probe di Moco).
Forza delle fibre dai parametri del modello scalato (F0, l0, vmax): F = F0 · (a · fl · fv + fpe), curve di DeGroote e Fregly 2016 come in Moco.
Totali: potenza meccanica netta dei muscoli, costo metabolico (TOTAL, con il basale) ed efficienza lorda = lavoro / energia.
Uso: python -I test/moco_base.py <cartella SimulationData> <uscita.json>"""
import sys, os, re, glob, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, out = sys.argv[1], sys.argv[2]
N = 72
CADS = [60, 70, 80, 90, 100, 110, 120]; LOADS = [10, 30, 50]
GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"],
         "rf": ["recfem"], "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
def sto(f, sep=None):
    L = open(f, encoding="utf-8").read().splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    cols = re.split(r"\t|,", L[i + 1].strip()); d = np.array([[float(x) for x in re.split(r"\t|,", l.strip())] for l in L[i + 2:] if l.strip()])
    return cols, d
def rs(t, y, T):   # ricampiona un giro su 72 punti (periodico)
    ph = (t - t[0]) / T; return np.interp(np.arange(N) / N, ph, y, period=1)
def params(osim):
    s = open(osim, encoding="utf-8").read(); P = {}
    for m in re.finditer(r'<Millard2012EquilibriumMuscle name="([A-Za-z0-9]+)_r">(.*?)</Millard2012EquilibriumMuscle>', s, re.S):
        g = lambda tag, dflt=None: float(re.search(rf"<{tag}>\s*([0-9.eE+-]+)\s*</{tag}>", m.group(2)).group(1)) if re.search(rf"<{tag}>", m.group(2)) else dflt
        P[m.group(1)] = {"F0": g("max_isometric_force"), "l0": g("optimal_fiber_length"), "lts": g("tendon_slack_length"), "a0": g("pennation_angle_at_optimal", 0.0), "vmax": g("max_contraction_velocity", 10.0)}
    mass = sum(float(x) for x in re.findall(r"<mass>\s*([0-9.eE+-]+)\s*</mass>", s)); return P, mass
# curve muscolari di DeGroote e Fregly 2016, come in Moco (Clancy: ModOpReplaceMusclesWithDeGrooteFregly2016, larghezza della curva attiva ×1,5)
B1 = [(0.8150671134243542, 1.055033428970575, 0.162384573599574, 0.063303448465465), (0.433004984392647, 0.716775413397760, -0.029947116970696, 0.200356847296188), (0.1, 1.0, 0.353553390593274, 0.0)]
def fl(l):                                                                       # forza-lunghezza attiva (somma di 3 gaussiane), allargata ×1,5 attorno a l = 1
    l = (l - 1) / 1.5 + 1; return sum(b1 * np.exp(-0.5 * (l - b2) ** 2 / (b3 + b4 * l) ** 2) for b1, b2, b3, b4 in B1)
fpe = lambda l: np.clip((np.exp(4 * (l - 1) / 0.6) - 1) / (np.exp(4) - 1), 0, None)   # passiva (kPE = 4, deformazione 0,6)
def fv(v):                                                                        # v = velocità di allungamento / (vmax·l0); negativa = accorciamento
    d1, d2, d3, d4 = -0.3211346127989808, -8.149, -0.374, 0.8825327733249912
    x = d2 * v + d3; return d1 * np.log(x + np.sqrt(x * x + 1)) + d4
res = {"cad": CADS, "loads": LOADS, "riders": {}}
for pdir in sorted(glob.glob(os.path.join(root, "Participant_*"))):
    pid = os.path.basename(pdir).split("_")[1]; osim = glob.glob(os.path.join(pdir, "Scaled_model", "*.osim"))[0]; P, mass = params(osim)
    R = {"mass": round(mass, 2), "cond": {}}
    for ld in LOADS:
        for c in CADS:
            fi = [f for f in (os.path.join(pdir, "Sim_solution", f"qtm_{ld}_{c}rInverseSolution.sto"), os.path.join(pdir, "Sim_solution", f"qtm_{ld}_{c}InverseSolution.sto")) if os.path.exists(f)]
            ff = glob.glob(os.path.join(pdir, "Fib*_length_solution", f"qtm_{ld}_{c}rpm__MuscleAnalysis_FiberLength.sto"))
            fp = glob.glob(os.path.join(pdir, "Metabolic_probes_solution", f"qtm_{ld}_{c}rpm__ProbeReporter_probes.sto"))
            if not (fi and ff and fp): continue
            T = 60 / c
            ci, di = sto(fi[0]); ix = {k: j for j, k in enumerate(ci)}; t = di[:, 0]
            ang = {k: rs(t, np.degrees(di[:, ix[f"/jointset/{j}/value"]]), T).round(2).tolist() for k, j in (("hip", "hip_r/hip_flexion_r"), ("knee", "walker_knee_r/knee_angle_r"), ("ankle", "ankle_r/ankle_angle_r"))}
            cf, df = sto(ff[0]); jf = {k: j for j, k in enumerate(cf)}; tf = df[:, 0]
            cp, dp = sto(fp[0]); jp = {k: j for j, k in enumerate(cp)}; tp = dp[:, 0]
            mus = {}; Pm_tot = np.zeros(N)
            for m, q in P.items():
                if f"/forceset/{m}_r/activation" not in ix or f"{m}_r" not in jf: continue
                a = rs(t, di[:, ix[f"/forceset/{m}_r/activation"]], T)
                lf = rs(tf, df[:, jf[f"{m}_r"]], T); v = np.gradient(np.r_[lf[-1], lf, lf[0]], T / N)[1:-1]   # m/s, periodica
                l = lf / q["l0"]; vn = v / (q["vmax"] * q["l0"])
                F = q["F0"] * (a * fl(l) * fv(vn) + fpe(l))                                                  # forza lungo la fibra (N)
                Pm = -F * v                                                                                   # potenza: + quando la fibra si accorcia
                met = rs(tp, dp[:, jp[f"metabolics_{m}_r"]], T) if f"metabolics_{m}_r" in jp else np.zeros(N)
                mus[m] = {"a": a.round(3).tolist(), "l": l.round(3).tolist(), "F": F.round(1).tolist(), "P": Pm.round(2).tolist(), "met": met.round(2).tolist(),
                          "Ppos": round(float(np.clip(Pm, 0, None).mean()), 2), "Pnet": round(float(Pm.mean()), 2), "Emet": round(float(met.mean()), 2)}
                Pm_tot += Pm
            met_tot = float(rs(tp, dp[:, jp["metabolics_TOTAL"]], T).mean()); basal = float(rs(tp, dp[:, jp["metabolics_BASAL"]], T).mean())
            R["cond"][f"{ld}_{c}"] = {"ang": ang, "mus": mus, "Pmech": round(float(Pm_tot.mean()), 2), "Emet": round(met_tot, 2), "basal": round(basal, 2),
                                      "GE": round(float(Pm_tot.mean()) / met_tot, 4) if met_tot > 0 else None}
    res["riders"][pid] = R
json.dump(res, open(out, "w", encoding="utf-8"))
# riepilogo: efficienza lorda e quota del lavoro positivo per gruppo, media dei ciclisti
print("efficienza lorda di Moco (lavoro netto dei muscoli / costo metabolico totale, una gamba):")
for ld in LOADS:
    print(f"  carico {ld}: " + " ".join(f"{c}:{np.nanmean([R['cond'][f'{ld}_{c}']['GE'] for R in res['riders'].values() if f'{ld}_{c}' in R['cond']]) * 100:.1f}%" for c in CADS))
    print(f"  potenza meccanica media (W, una gamba): " + " ".join(f"{c}:{np.mean([R['cond'][f'{ld}_{c}']['Pmech'] for R in res['riders'].values() if f'{ld}_{c}' in R['cond']]):.0f}" for c in CADS))
sh = {g: [] for g in GROUP}
for R in res["riders"].values():
    C = R["cond"].get("30_90")
    if not C: continue
    tot = sum(m["Ppos"] for m in C["mus"].values())
    for g, ms in GROUP.items(): sh[g].append(100 * sum(C["mus"][m]["Ppos"] for m in ms if m in C["mus"]) / tot)
    oth = 100 - sum(100 * sum(C["mus"][m]["Ppos"] for m in ms if m in C["mus"]) / tot for ms in GROUP.values())
    sh.setdefault("altri 22 muscoli", []).append(oth)
print("quota del lavoro positivo a 90 rpm, carico 30 (media dei ciclisti): " + " · ".join(f"{g} {np.mean(v):.0f}%" for g, v in sh.items()))
