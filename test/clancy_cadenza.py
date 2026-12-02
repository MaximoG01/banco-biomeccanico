"""Cadenza e carico nelle 144 simulazioni già fatte da Clancy (SimulationData.zip: 6 ciclisti = soggetti 4, 6, 10, 11, 14, 16; livelli 10/30/50;
cadenze 60–120 rpm e cadenza libera "SSC"; MocoInverse con muscoli di Millard a tendine rigido, gamba destra, 40 muscoli).
Per ogni simulazione: potenza meccanica dei 40 muscoli (forza del tendine × velocità di accorciamento, OpenSim, modello scalato del ciclista),
consumo metabolico dei muscoli (sonde di Umberger 2010 già calcolate da Clancy: TOTAL, BASAL, un valore per muscolo), efficienza muscolare
= potenza meccanica netta / consumo dei muscoli, e un indice di fibre veloci: quota della forza che, per il principio di Henneman, supera la
capacità delle fibre lente del muscolo (attivazione oltre la quota di fibre lente della sonda), pesata sulla forza massima. È un indice, non lattato.
Esclusi dalla potenza i 4 muscoli lunghi delle dita (edl, ehl, fdl, fhl): con il tendine rigido danno valori non calcolabili (contributo minimo).
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/clancy_cadenza.py <cartella progetto con gli zip> <cartella di lavoro per i modelli estratti> <uscita.json>"""
import sys, os, re, json, zipfile
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
root, W, out = sys.argv[1:4]; os.makedirs(W, exist_ok=True)
z = zipfile.ZipFile(os.path.join(root, "SimulationData.zip")); names = [x for x in z.namelist() if not x.startswith("__MACOSX")]
def table(f):
    L = z.read(f).decode(errors="ignore").splitlines(); i = next(j for j, l in enumerate(L) if l.strip().lower() == "endheader")
    c = L[i + 1].split("\t"); d = np.array([[float(v) for v in l.split("\t")] for l in L[i + 2:] if l.strip()]); return c, d
res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
for part in sorted({x.split("/")[1] for x in names if x.startswith("SimulationData/Participant_")}):
    mf = [x for x in names if x.startswith(f"SimulationData/{part}/Scaled_model/") and x.endswith(".osim")][0]
    subj = "P%02d" % int(re.search(r"subject(\d+)", mf).group(1)); mp = os.path.join(W, f"{subj}_clancy_sim.osim"); open(mp, "wb").write(z.read(mf))
    model = osim.Model(mp)
    for i in range(model.getMuscles().getSize()): model.getMuscles().get(i).set_ignore_tendon_compliance(True)   # come nelle soluzioni (nessuno stato del tendine)
    model.initSystem(); mus = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]; mn = [m.getName() for m in mus]
    F0 = np.array([m.getMaxIsometricForce() for m in mus])
    txt = open(mp, encoding="utf-8", errors="ignore").read()
    slow = {}
    for blk in re.findall(r"<Umberger2010MuscleMetabolicsProbe_MetabolicMuscleParameter name=\"([^\"]+)\">(.*?)</Umberger2010MuscleMetabolicsProbe_MetabolicMuscleParameter>", txt, re.S):
        r = re.search(r"<ratio_slow_twitch_fibers>([^<]+)", blk[1]); slow[blk[0]] = float(r.group(1)) if r else 0.5
    fs = np.array([slow.get(n, 0.5) for n in mn])
    sols = sorted(x for x in names if x.startswith(f"SimulationData/{part}/Sim_solution/") and x.endswith("InverseSolution.sto"))
    for s in sols:
        cond = re.search(r"qtm_(\d+)_(\w+?)r?InverseSolution", s.split("/")[-1]); lvl, cad = cond.group(1), cond.group(2)
        key = f"{subj}_{lvl}_{cad}"
        if key in res: continue
        pf = [x for x in names if x.startswith(f"SimulationData/{part}/Metabolic_probes_solution/qtm_{lvl}_{cad}rpm") and x.endswith("ProbeReporter_probes.sto")]
        if not pf: print(key, "senza sonde metaboliche"); continue
        try:
            open(os.path.join(W, "_sol.sto"), "wb").write(z.read(s)); tab = osim.TimeSeriesTable(os.path.join(W, "_sol.sto"))
            traj = osim.StatesTrajectory.createFromStatesTable(model, tab, True, True); n = traj.getSize(); t = np.zeros(n)
            P = np.zeros((n, len(mus))); A = np.zeros((n, len(mus))); F = np.zeros((n, len(mus)))
            for i in range(n):
                st = traj.get(i); t[i] = st.getTime(); model.realizeDynamics(st)
                for j, m in enumerate(mus): F[i, j] = m.getTendonForce(st); P[i, j] = -F[i, j] * m.getLengtheningSpeed(st); A[i, j] = m.getActivation(st)
        except Exception as e:
            print(key, "errore", str(e)[:120]); continue
        bad = [mn[j] for j in range(len(mus)) if not np.isfinite(P[:, j]).all()]   # muscoli delle dita (edl, ehl, fdl, fhl): con il tendine rigido la geometria non torna
        P[:, [mn.index(b) for b in bad]] = 0; F[:, [mn.index(b) for b in bad]] = 0
        pc, pdd = table(pf[0]); ci = {c: k for k, c in enumerate(pc)}
        met_mus = sum(pdd[:, ci[c]] for c in pc if c.startswith("metabolics_") and c not in ("metabolics_TOTAL", "metabolics_BASAL")).mean()
        dur = t[-1] - t[0]; cadv = float(cad) if cad.isdigit() else 60.0 / dur   # finestra di un giro (verificato sulle cadenze imposte)
        fast = float((np.clip(A - fs, 0, None) / (1 - fs) * F0).sum(1).mean() / F0.sum())
        res[key] = {"ciclista": subj, "livello": int(lvl), "cadenza_nominale": cad, "cadenza_rpm": round(cadv, 1), "durata_s": round(float(dur), 3),
                    "potenza_muscoli_W": round(float(P.sum(1).mean()), 1), "lavoro_positivo_W": round(float(np.clip(P, 0, None).sum(1).mean()), 1),
                    "metabolico_muscoli_W": round(float(met_mus), 1), "metabolico_totale_W": round(float(pdd[:, ci["metabolics_TOTAL"]].mean()), 1),
                    "basale_W": round(float(pdd[:, ci["metabolics_BASAL"]].mean()), 1), "muscoli_esclusi": bad, "indice_fibre_veloci": round(fast, 4),
                    "efficienza_muscoli": round(float(P.sum(1).mean() / met_mus), 3) if met_mus > 0 else None}
        r = res[key]; print(f"{key}: {r['cadenza_rpm']} rpm · muscoli {r['potenza_muscoli_W']} W · consumo muscoli {r['metabolico_muscoli_W']} W · efficienza {r['efficienza_muscoli']} · fibre veloci {r['indice_fibre_veloci']}", flush=True)
        json.dump(res, open(out, "w", encoding="utf-8"), indent=0)
# riepilogo: per livello, efficienza e indice di fibre veloci in funzione della cadenza (media dei ciclisti)
print("\nlivello · cadenza: potenza meccanica media (gamba destra), efficienza dei muscoli, indice di fibre veloci (media dei ciclisti)")
for lvl in (10, 30, 50):
    rows = [v for v in res.values() if v["livello"] == lvl]
    for cad in ["60", "70", "80", "90", "100", "110", "120", "SSC"]:
        rr = [v for v in rows if v["cadenza_nominale"] == cad and v["efficienza_muscoli"] is not None]
        if rr: print(f"  {lvl} · {cad:>3}: {np.mean([v['cadenza_rpm'] for v in rr]):5.1f} rpm  {np.mean([v['potenza_muscoli_W'] for v in rr]):6.1f} W  eff {np.mean([v['efficienza_muscoli'] for v in rr]):.3f}  veloci {np.mean([v['indice_fibre_veloci'] for v in rr]):.4f}  (n {len(rr)})")
print("scritto", out)
