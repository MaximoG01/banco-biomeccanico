"""Gemelli digitali contro il Moco dello stesso ciclista (16 ciclisti di Clancy): angoli, attivazioni e quote di lavoro, ciclista per ciclista.
Angoli: ginocchio e caviglia direttamente (stessa convenzione); anca: forma (r) e scarto medio (il banco misura dal busto, OpenSim dal bacino).
Attivazioni: correlazione della forma lungo il giro per gruppo. Quote del lavoro positivo per gruppo (somma degli 8 gruppi = 100%).
Uso: python -I test/confronto_gemelli.py <cartella progetto con gli zip> <os16.json> <gemelli.json> [altro gemelli.json …]"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj = sys.argv[1], sys.argv[2]; files = sys.argv[3:]
sys.argv = [sys.argv[0], root, osj, os.devnull]
src = open(os.path.join(os.path.dirname(__file__), "copia_opensim.py"), encoding="utf-8").read().split("tr = [p for p in riders")[0]
ns = {"__file__": "copia_opensim.py"}; exec(compile(src, "copia_opensim.py", "exec"), ns)
OS, A, riders, crank, binned = ns["OS"], ns["A"], ns["riders"], ns["crank"], ns["binned"]
G = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
     "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
ANG = {}
for p in riders:
    s = OS[p]["series"]; b, _ = crank(p, np.array(s["t"])); ANG[p] = {j: binned(b, np.array(s[j])) for j in ("hip", "knee", "ankle")}
for f in files:
    T = json.load(open(f, encoding="utf-8")); print(f"\n=== {os.path.basename(f)}")
    rk, ra, ro, rh, oh = [], [], [], [], []; corr = {g: [] for g in G}; shM = {g: [] for g in G}; shO = {g: [] for g in G}
    for p in riders:
        q = np.array(T[p]["q"]); mk, ma, mh = q[:, 1], q[:, 2], q[:, 0]
        rk.append(np.sqrt(((mk - ANG[p]["knee"]) ** 2).mean())); ra.append(np.sqrt(((ma - ANG[p]["ankle"]) ** 2).mean()))
        ro.append(np.sqrt(((ma - ma.mean() - (ANG[p]["ankle"] - ANG[p]["ankle"].mean())) ** 2).mean()))
        rh.append(np.corrcoef(mh, ANG[p]["hip"])[0, 1]); oh.append(mh.mean() - ANG[p]["hip"].mean())
        tot = sum(T[p]["w"].values()) or 1; totO = sum(sum(OS[p]["mus"][m]["Ppos"] for m in ms) for ms in G.values())
        for g, ms in G.items():
            ao = np.mean([A[p][m] for m in ms], 0); am = np.array(T[p]["a"][g]); corr[g].append(np.corrcoef(am, ao)[0, 1] if am.std() > 0 else 0)
            shM[g].append(100 * T[p]["w"][g] / tot); shO[g].append(100 * sum(OS[p]["mus"][m]["Ppos"] for m in ms) / totO)
    print(f"angoli · ginocchio RMS {np.mean(rk):.1f}° (min {min(rk):.1f}, max {max(rk):.1f}) · caviglia RMS {np.mean(ra):.1f}°, solo forma {np.mean(ro):.1f}° · anca forma r {np.mean(rh):.2f}, scarto medio {np.mean(oh):+.1f}° (da {min(oh):+.0f} a {max(oh):+.0f})")
    print("attivazioni, forma r ciclista per ciclista (media): " + " · ".join(f"{g} {np.nanmean(v):.2f}" for g, v in corr.items()))
    print("quote del lavoro, modello / OpenSim (media dei 16): " + " · ".join(f"{g} {np.mean(shM[g]):.0f}/{np.mean(shO[g]):.0f}%" for g in G))
    print("quote del lavoro, errore medio per ciclista: " + " · ".join(f"{g} {np.mean(np.abs(np.array(shM[g]) - np.array(shO[g]))):.0f}" for g in G) + " punti")
