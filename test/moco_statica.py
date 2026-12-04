"""Partenza "statica" per MocoInverse (idea di Jean, 4/12/2026): sul movimento di un lavoro (es. sella +20) si calcola l'ottimizzazione statica
di OpenSim (istante per istante, tendini rigidi, minimo della somma delle attivazioni al quadrato, stesse riserve e stessi carichi ai pedali di
moco_pilota.py) e la si scrive come file di partenza nel formato di Moco. Moco poi risolve il SUO problema (J2 di Clancy, tendini elastici):
la partenza cambia solo il tempo, non il problema né il criterio di convergenza. moco_pilota.py non si tocca (protocollo del 3/12): il file
si passa come "partenza".
Colonne: attivazioni ed eccitazioni = attivazione statica; forza normalizzata del tendine (23 muscoli elastici) = forza statica / F0; sua
derivata = derivata numerica; riserve = controllo statico. Le colonne che la statica non dà (moltiplicatori) si prendono dal modello di file.
Va eseguito con il Python dell'ambiente conda "opensim", nella cartella del lavoro.
Uso: python test/moco_statica.py <cartella del lavoro> <P06> <file del movimento .sto> <t1> <t2> <file di Moco come modello di colonne> <uscita.sto>"""
import sys, os
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
W, pid, qfile, t1, t2, tmpl, out = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), os.path.abspath(sys.argv[6]), os.path.abspath(sys.argv[7])
os.chdir(W)
# stesso modello di moco_pilota.py (righe 105–123), ma tutti i tendini rigidi
mp = osim.ModelProcessor(f"{pid}_modello.osim"); mp.append(osim.ModOpAddExternalLoads(f"{pid}_carichi.xml")); mp.append(osim.ModOpIgnoreTendonCompliance())
mp.append(osim.ModOpReplaceMusclesWithDeGrooteFregly2016()); wj = osim.StdVectorString()
for j in ("mtp_r", "mtp_l", "subtalar_r", "subtalar_l"): wj.append(j)
mp.append(osim.ModOpReplaceJointsWithWelds(wj)); mp.append(osim.ModOpScaleActiveFiberForceCurveWidthDGF(1.5)); model = mp.process()
for side in ("r", "l"):
    so_ = osim.DeGrooteFregly2016Muscle.safeDownCast(model.getMuscles().get(f"soleus_{side}")); so_.setOptimalFiberLength(so_.get_optimal_fiber_length() * 5.4 / 4.4)
CN = ['pelvis_tilt', 'pelvis_list', 'pelvis_rotation', 'pelvis_tx', 'pelvis_ty', 'pelvis_tz', 'hip_flexion_r', 'hip_adduction_r', 'hip_rotation_r', 'knee_angle_r', 'ankle_angle_r',
      'hip_flexion_l', 'hip_adduction_l', 'hip_rotation_l', 'knee_angle_l', 'ankle_angle_l']
OF = [100, 100, 100, 100, 100, 100, 0.1, 0.1, 10, 0.1, 0.1, 0.1, 0.1, 10, 0.1, 0.1]
for c, of in zip(CN, OF):
    a = osim.CoordinateActuator(); a.setName("reserve_jointset_" + c); a.setCoordinate(model.updCoordinateSet().get(c)); a.setOptimalForce(of); model.addForce(a)
model.finalizeConnections(); s0 = model.initSystem()
rd = os.path.join(W, "_statica"); os.makedirs(rd, exist_ok=True)
tool = osim.AnalyzeTool(); tool.setModel(model); tool.setName(f"{pid}_statica"); tool.setLowpassCutoffFrequency(-1)
tool.setStatesFromMotion(s0, osim.Storage(qfile), True)          # gradi → radianti solo per le coordinate rotazionali (la rotula resta in radianti, come in Moco)
tool.setStartTime(t1); tool.setFinalTime(t2); tool.setResultsDir(rd); tool.setSolveForEquilibrium(False)
so = osim.StaticOptimization(); so.setStartTime(t1); so.setEndTime(t2); so.setUseModelForceSet(True); so.setActivationExponent(2)
so.setUseMusclePhysiology(True); so.setConvergenceCriterion(1e-4); so.setMaxIterations(200)
so.setModel(model); model.addAnalysis(so); tool.run()
def leggi(f):
    L = open(f, encoding="utf-8", errors="ignore").read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip().lower() == "endheader")
    return L[:i + 1], L[i + 1].split("\t"), np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
_, ca, A = leggi(os.path.join(rd, f"{pid}_statica_StaticOptimization_activation.sto"))
_, cf, F = leggi(os.path.join(rd, f"{pid}_statica_StaticOptimization_force.sto"))
head, ct, T = leggi(tmpl); tt = T[:, 0]; G = T.copy(); usate = 0
def interp(col, M, c): return np.interp(tt, M[:, 0], M[:, c.index(col)])
for j, c in enumerate(ct):
    if not c.startswith("/forceset/"): continue
    p = c.split("/"); nome = p[2]
    if len(p) == 3 and nome in ca: G[:, j] = interp(nome, A, ca); usate += 1                                   # eccitazione (muscoli) o controllo (riserve)
    elif len(p) == 4 and p[3] == "activation" and nome in ca: G[:, j] = interp(nome, A, ca); usate += 1
    elif len(p) == 4 and p[3] == "normalized_tendon_force" and nome in cf:
        G[:, j] = interp(nome, F, cf) / model.getMuscles().get(nome).getMaxIsometricForce(); usate += 1
for j, c in enumerate(ct):                                                                                      # derivate dopo le forze
    if c.endswith("/implicitderiv_normalized_tendon_force"): G[:, j] = np.gradient(G[:, ct.index(c.replace("implicitderiv_", ""))], tt); usate += 1
mus = [c for c in ct if c.endswith("/activation")]
G[:, [ct.index(c) for c in mus]] = np.clip(G[:, [ct.index(c) for c in mus]], 0.01, 1)                          # limiti di Moco sulle attivazioni
for c in mus: G[:, ct.index(c[:-len("/activation")])] = G[:, ct.index(c)]
head = [l for l in head if not l.startswith(("objective", "status", "success", "solver_duration", "num_iterations"))]
open(out, "w").write("\n".join(head[:-1] + ["endheader", "\t".join(ct)] + ["\t".join(f"{v:.10g}" for v in r) for r in G]) + "\n")
print(f"scritto {out}: {usate} colonne su {len(ct) - 1} dalla statica; attivazione media gamba destra {np.mean([G[:, ct.index(c)].mean() for c in mus if c.endswith('_r/activation')]):.3f}")
# confronto con il modello di file (se è una soluzione di Moco dello stesso movimento: quanto è vicina la statica)
rr = []
for c in mus:
    if c.endswith("_r/activation") and T[:, ct.index(c)].std() > 1e-3: rr.append(np.corrcoef(T[:, ct.index(c)], G[:, ct.index(c)])[0, 1])
print(f"attivazioni gamba destra: statica contro il file modello r mediana {np.median(rr):.3f} (min {np.min(rr):.3f}) su {len(rr)} muscoli")
