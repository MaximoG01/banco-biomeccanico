"""Pilota degli esperimenti virtuali (SPECS §4, A4): Moco di Clancy et al. 2023 (MocoInverse J2, stesse impostazioni di
solveMocoInverseCycling_J2.m) rifatto in Python, prima senza cambi (deve ritrovare la loro soluzione), poi con la sella spostata.
Sella spostata di Δ mm lungo il tubo sella: il bacino si sposta di Δ (verso l'alto e indietro), i pedali restano dove sono
(stesse forze misurate, stessi punti di applicazione nel laboratorio), il piede tiene la sua inclinazione quando può;
anca (flessione e adduzione), ginocchio e caviglia di ogni gamba si ricalcolano perché il piede resti sul pedale.
Ipotesi dichiarate: stesse forze ai pedali (stessa potenza) e stessa inclinazione del piede; il bacino non cambia inclinazione.
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/moco_pilota.py <cartella progetto con gli zip> <cartella di lavoro> <P06> <Δ mm> [<angolo tubo sella °> [<partenza: clancy | file .sto> [<opzioni: valuta | max=N,carico=X>]]]  (ultima revisione 3/12/2026, protocollo in CLAUDE.md)
Verifica su P06 da zero (30/11/2026): obiettivo 104,968 contro 104,933 di Clancy, attivazioni gamba destra r mediana 0,999 (28 muscoli su 40
con r ≥ 0,99; i più bassi sono muscoli quasi spenti, attivazione massima ~1%), 304 min, fermato a mano all'iterazione 120 (costo fermo)."""
import sys, os, re, json, time, zipfile
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")       # come "conda activate": serve al risolutore Ipopt di CasADi
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
root, W, pid, delta = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); sta = float(sys.argv[5]) if len(sys.argv) > 5 else 75.0
guess = sys.argv[6] if len(sys.argv) > 6 else ""                                     # "clancy" = soluzione pubblicata di Clancy, oppure un file .sto di Moco
opt = sys.argv[7] if len(sys.argv) > 7 else ""
tok = [t for t in opt.split(",") if t]                                               # opzioni separate da virgole, es. "max=50,carico=1.5"
valuta = "valuta" in tok                                                             # solo valutare la partenza nel nostro problema (0 iterazioni)
maxit = next((int(t[4:]) for t in tok if t.startswith("max=")), -1)                  # blocchi: al massimo N iterazioni, poi si salva e si riparte (test/moco_coda.py)
carico = next((float(t[7:]) for t in tok if t.startswith("carico=")), 1.0)          # esperimento A4: forze e momenti ai pedali × carico, stesso movimento
pedopt = next((t[7:] for t in tok if t.startswith("pedali=")), "")                 # 13/12 diagnosi: altro file di forze ai pedali (stesso formato, es. forze di una soluzione predittiva)
qopt = next((t[2:] for t in tok if t.startswith("q=")), "")                         # 13/12 diagnosi: altro file di movimento (stesso formato del file di Clancy)
nomeopt = next((t[5:] for t in tok if t.startswith("nome=")), "diag")
T = {"P01": (120.63, 122.9), "P02": (120.34, 122.8), "P03": (120.45, 122.8), "P04": (120.5, 122.6), "P05": (120.45, 122.85), "P06": (120.52, 122.9),
     "P07": (120.2, 122.3), "P08": (120.5, 122.75), "P09": (120.09, 122.65), "P10": (120.35, 122.65), "P11": (120, 122.45), "P12": (120.67, 122.95),
     "P13": (120.4, 122.68), "P14": (120.35, 122.65), "P15": (120.55, 122.8), "P16": (120.63, 122.68)}
t1, t2 = T[pid]; os.makedirs(W, exist_ok=True); os.chdir(W)
# 1) file di partenza
z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if int(pid[1:]) <= 8 else "P09-16.zip"))
def get(name):
    f = [x for x in z.namelist() if x.endswith(name) and not x.startswith("__MACOSX")][0]; return z.read(f)
if not os.path.exists(f"{pid}_pedali.mot"):
    L = get(f"{pid}pedal_force_data_filtered.csv").decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); rows = [l.split(",") for l in L[i + 2:] if l.strip()]; rows = [r for r in rows if t1 - 0.5 <= float(r[0]) <= t2 + 0.5]
    open(f"{pid}_pedali.mot", "w").write(f"{pid}_pedali\nversion=1\nnRows={len(rows)}\nnColumns={len(cols)}\ninDegrees=no\nendheader\n" + "\t".join(cols) + "\n" + "\n".join("\t".join(r) for r in rows) + "\n")
    x = get(f"{pid}external_loads_pedal.xml").decode().replace(f"{pid}pedal_force_data_filtered.csv", f"{pid}_pedali.mot"); open(f"{pid}_carichi.xml", "w").write(x)
    m = get(f"{pid}_CyclingModel_rra.osim").decode("utf-8", "ignore")
    m = re.sub(r"<ExternalLoads[ >].*?</ExternalLoads>", "", m, flags=re.S); m = re.sub(r"<ExternalForce[ >].*?</ExternalForce>", "", m, flags=re.S)
    open(f"{pid}_modello.osim", "w", encoding="utf-8").write(m)
    open(f"{pid}_q.sto", "wb").write(get(f"{pid}rra_cycling_Kinematics_q.sto"))
carfile, tagc = f"{pid}_carichi.xml", ""
if carico != 1:                                                                      # carico aumentato: stesse traiettorie e punti di applicazione, forze × carico (ipotesi dichiarata)
    tagc = f"_carico{carico:g}"; pf, cf = f"{pid}_pedali{tagc}.mot", f"{pid}_carichi{tagc}.xml"
    if not os.path.exists(cf):
        TAB, NL = chr(9), chr(10)
        L = open(f"{pid}_pedali.mot").read().splitlines(); cols = L[6].split(TAB); sc = [j for j, c in enumerate(cols) if "_force_v" in c or "_torque_" in c]
        rows = [l.split(TAB) for l in L[7:] if l.strip()]
        for r in rows:
            for j in sc: r[j] = repr(float(r[j]) * carico)
        open(pf, "w").write(NL.join(L[:7]) + NL + NL.join(TAB.join(r) for r in rows) + NL)
        open(cf, "w").write(open(f"{pid}_carichi.xml").read().replace(f"{pid}_pedali.mot", pf))
    carfile = cf; print(f"carico × {carico:g}: forze e momenti ai pedali moltiplicati, stesso movimento", flush=True)
if pedopt:
    carfile = f"{pid}_carichi_{nomeopt}.xml"; tagc += f"_{nomeopt}"
    open(carfile, "w").write(open(f"{pid}_carichi.xml").read().replace(f"{pid}_pedali.mot", os.path.basename(pedopt))); print("forze ai pedali da", pedopt, flush=True)
# 2) cinematica con la sella spostata
qfile = f"{pid}_q.sto"; tag = f"sella{delta:+.0f}"
if delta != 0 and os.path.exists(f"{pid}_q_{tag}.sto") and os.path.getmtime(f"{pid}_q_{tag}.sto") > os.path.getmtime(os.path.abspath(__file__)):
    qfile = f"{pid}_q_{tag}.sto"   # già calcolata in un blocco precedente con questo stesso codice (se lo script è più nuovo, si rifà)
elif delta != 0:
    model = osim.Model(f"{pid}_modello.osim"); s = model.initSystem(); cs = model.getCoordinateSet(); ground = model.getGround()
    tab = osim.TimeSeriesTable(qfile); labels = list(tab.getColumnLabels()); tt = np.array(tab.getIndependentColumn())
    Q = np.array([[tab.getDependentColumn(c)[k] for c in labels] for k in range(len(tt))])
    rot = {c: cs.get(c).getMotionType() == 1 for c in labels}
    ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}
    P = {sd: np.c_[[np.interp(tt, ped[:, 0], ped[:, pk[f"{sd}_force_p{a}"]]) for a in "xyz"]].T for sd in ("right", "left")}
    # verso di marcia dal giro del pedale destro: x in avanti se il pedale in alto va verso +x
    py = P["right"][:, 1]; top = py > np.percentile(py, 80); fwd = np.sign(np.median(np.gradient(P["right"][:, 0], tt)[top]))
    dx, dy = -fwd * delta / 1000 * np.cos(np.radians(sta)), delta / 1000 * np.sin(np.radians(sta))
    def setq(row):
        row = row.copy()
        for sd_ in ("r", "l"): row[labels.index(f"knee_angle_{sd_}_beta")] = np.radians(row[labels.index(f"knee_angle_{sd_}")])   # rotula = ginocchio in radianti (accoppiamento del modello)
        for j, c in enumerate(labels): cs.get(c).setValue(s, np.radians(row[j]) if rot[c] else row[j], False)
        model.assemble(s); model.realizePosition(s)
    def foot(side, ploc):
        b = model.getBodySet().get("calcn_" + side); g = b.findStationLocationInGround(s, osim.Vec3(*ploc)); R = b.getTransformInGround(s).R()
        ax = R.multiply(osim.Vec3(1, 0, 0)); return np.array([g.get(0), g.get(1), g.get(2)]), np.arctan2(ax.get(1), ax.get(0))
    keep = (tt >= t1 - 0.05) & (tt <= t2 + 0.05); res = []
    for k in np.where(keep)[0]:
        row = Q[k].copy(); setq(row); tgt = {}
        for side, sd in (("r", "right"), ("l", "left")):
            b = model.getBodySet().get("calcn_" + side); pl = ground.findStationLocationInAnotherFrame(s, osim.Vec3(*P[sd][k]), b)
            ploc = [pl.get(0), pl.get(1), pl.get(2)]; tgt[side] = (ploc, foot(side, ploc)[1])
        row[labels.index("pelvis_tx")] += dx; row[labels.index("pelvis_ty")] += dy
        for side, sd in (("r", "right"), ("l", "left")):
            var = [labels.index(f"hip_flexion_{side}"), labels.index(f"hip_adduction_{side}"), labels.index(f"knee_angle_{side}"), labels.index(f"ankle_angle_{side}")]
            ploc, ang0 = tgt[side]
            def resid(v):
                r2 = row.copy(); r2[var] = v; setq(r2); g, a = foot(side, ploc)
                return np.r_[(g - P[sd][k]) * 1000, 50 * (a - ang0)]          # mm; inclinazione del piede: 1 rad = 50 mm
            v = row[var].copy()
            for it in range(12):                                                  # Gauss-Newton con derivate numeriche (gradi)
                r0 = resid(v); J = np.array([(resid(v + h) - r0) / 0.05 for h in np.eye(4) * 0.05]).T
                step = np.linalg.lstsq(J, -r0, rcond=None)[0]; v = v + np.clip(step, -5, 5)
                if np.abs(step).max() < 1e-3: break
            row[var] = v; r_end = resid(v); res.append((np.linalg.norm(r_end[:3]), np.degrees(r_end[3] / 50)))
        for sd_ in ("r", "l"): row[labels.index(f"knee_angle_{sd_}_beta")] = np.radians(row[labels.index(f"knee_angle_{sd_}")])   # rotula in radianti (nel file di Clancy è così anche se il file dice gradi; OpenSim non la converte). Errore corretto il 2/12: prima np.degrees
        Q[k] = row
    for j, c in enumerate(labels):
        col = tab.updDependentColumn(c)
        for k in range(len(tt)): col[k] = Q[k, j]
    tab.trim(t1 - 0.05, t2 + 0.05)                                                   # solo le righe ricalcolate (fuori resterebbe il movimento vecchio, con un salto)
    qfile = f"{pid}_q_{tag}.sto"; osim.STOFileAdapter.write(tab, qfile); res = np.array(res)
    i0 = labels.index("knee_angle_r"); kk = Q[keep, i0]
    print(f"cinematica con sella {delta:+.0f} mm: piede sul pedale entro {res[:, 0].max():.1f} mm (mediana {np.median(res[:, 0]):.2f}), inclinazione del piede cambiata al massimo di {np.abs(res[:, 1]).max():.1f}° · ginocchio destro {kk.min():.1f}–{kk.max():.1f}°", flush=True)
if qopt:
    if delta != 0: sys.exit("q= vale solo con la sella invariata (Δ 0)")
    qfile = qopt; tag += f"_{nomeopt}" if not pedopt else ""; print("movimento da", qopt, flush=True)
# 3) MocoInverse J2 come Clancy
tag += tagc
mp = osim.ModelProcessor(f"{pid}_modello.osim"); mp.append(osim.ModOpAddExternalLoads(carfile)); mp.append(osim.ModOpIgnoreTendonCompliance())
mp.append(osim.ModOpReplaceMusclesWithDeGrooteFregly2016()); wj = osim.StdVectorString()
for j in ("mtp_r", "mtp_l", "subtalar_r", "subtalar_l"): wj.append(j)
mp.append(osim.ModOpReplaceJointsWithWelds(wj)); mp.append(osim.ModOpScaleActiveFiberForceCurveWidthDGF(1.5)); im = mp.process()
ML = ['addbrev', 'addlong', 'addmagDist', 'addmagIsch', 'addmagMid', 'addmagProx', 'bflh140', 'bfsh140', 'edl', 'ehl', 'fdl', 'fhl', 'gaslat140', 'gasmed', 'glmax1', 'glmax2',
      'glmax3', 'glmed1', 'glmed2', 'glmed3', 'glmin1', 'glmin2', 'glmin3', 'grac', 'iliacus', 'perbrev', 'perlong', 'piri', 'psoas', 'recfem', 'sart', 'semimem', 'semiten', 'soleus',
      'tfl', 'tibant', 'tibpost', 'vasint', 'vaslat140', 'vasmed']
TC = [1, 0, 1, 0, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
for side in ("r", "l"):
    for name, f in zip(ML, TC):
        mu = osim.DeGrooteFregly2016Muscle.safeDownCast(im.getMuscles().get(f"{name}_{side}")); mu.set_ignore_tendon_compliance(bool(f))
    so = osim.DeGrooteFregly2016Muscle.safeDownCast(im.getMuscles().get(f"soleus_{side}")); so.setOptimalFiberLength(so.get_optimal_fiber_length() * 5.4 / 4.4)
mp1 = osim.ModelProcessor(im); mp1.append(osim.ModOpTendonComplianceDynamicsModeDGF("implicit")); model = mp1.process()
CN = ['pelvis_tilt', 'pelvis_list', 'pelvis_rotation', 'pelvis_tx', 'pelvis_ty', 'pelvis_tz', 'hip_flexion_r', 'hip_adduction_r', 'hip_rotation_r', 'knee_angle_r', 'ankle_angle_r',
      'hip_flexion_l', 'hip_adduction_l', 'hip_rotation_l', 'knee_angle_l', 'ankle_angle_l']
OF = [100, 100, 100, 100, 100, 100, 0.1, 0.1, 10, 0.1, 0.1, 0.1, 0.1, 10, 0.1, 0.1]
for c, of in zip(CN, OF):
    a = osim.CoordinateActuator(); a.setName("reserve_jointset_" + c); a.setCoordinate(model.updCoordinateSet().get(c)); a.setOptimalForce(of); model.addForce(a)
model.finalizeConnections()
inv = osim.MocoInverse(); inv.setModel(osim.ModelProcessor(model)); inv.setKinematics(osim.TableProcessor(qfile)); inv.set_kinematics_allow_extra_columns(True)
inv.set_initial_time(t1); inv.set_final_time(t2); inv.set_mesh_interval(0.01)
study = inv.initialize(); problem = study.updProblem()
for side in ("r", "l"):
    g = osim.MocoJointReactionGoal("tibiofemoral_compressive_force_" + side); g.setWeight(1e-3); g.setJointPath(f"/jointset/walker_knee_{side}"); g.setLoadsFrame("child")
    g.setExpressedInFramePath(f"/bodyset/tibia_{side}"); v = osim.StdVectorString(); v.append("force-y"); g.setReactionMeasures(v); problem.addGoal(g)
model.initSystem()
osim.MocoControlGoal.safeDownCast(problem.updGoal("excitation_effort")).setWeight(2)
solver = osim.MocoCasADiSolver.safeDownCast(study.updSolver()); solver.resetProblem(problem)
solver.set_minimize_implicit_auxiliary_derivatives(True); solver.set_implicit_auxiliary_derivatives_weight(1e-5)
solver.set_optim_convergence_tolerance(1e-3); solver.set_optim_constraint_tolerance(1e-3)
# (tolti il 3/12: set_output_interval e la partenza "ultimo" — con la CasADi di OpenSim i file intermedi sono tutti uguali; si salva a blocchi con test/moco_coda.py)
if guess:                                                                            # partenza da una soluzione già nota: cambia il tempo, non la soluzione
    if guess == "clancy":
        zr = zipfile.ZipFile(os.path.join(root, "ExampleResultsAndCode.zip"))
        f = [x for x in zr.namelist() if x.endswith(f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto") and not x.startswith("__MACOSX")][0]
        L = zr.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); cols = L[i + 1].split("\t")
        keep = [j for j, c in enumerate(cols) if not c.startswith("/jointset/")]           # angoli e velocità: in MocoInverse sono imposti, non incognite
        nd = len(cols) - len(keep); head = [f"num_states={int(l.split('=')[1]) - nd}" if l.startswith("num_states=") else l for l in L[:i + 1]]
        body = ["\t".join(r[j] for j in keep) for r in (l.split("\t") for l in L[i + 1:] if l.strip())]
        guess = f"{pid}_clancy_J2.sto"; open(guess, "w").write("\n".join(head + body) + "\n")
    solver.setGuessFile(guess); solver.set_optim_sparsity_detection("initial-guess"); print("partenza da", guess, flush=True)
if valuta: solver.set_optim_max_iterations(0); tag += "_valuta"                     # costo e vincoli della partenza, senza ottimizzare
if maxit > 0 and not valuta: solver.set_optim_max_iterations(maxit)
t0 = time.time(); sol = study.solve(); ok = sol.success(); sol.unseal(); sol.write(f"{pid}_moco_{tag}.sto")
model.printToXML(f"{pid}_moco_modello.osim")
print(f"Moco {tag}: {'convergito' if ok else 'NON convergito'} in {(time.time() - t0) / 60:.1f} min, obiettivo {sol.getObjective():.4f}", flush=True)
print(f"stato Ipopt: {sol.getStatus()} · iterazioni {sol.getNumIterations()}", flush=True)
# 4) confronto con la soluzione di Clancy (solo senza cambi)
if delta == 0 and carico == 1:
    zr = zipfile.ZipFile(os.path.join(root, "ExampleResultsAndCode.zip"))
    f = [x for x in zr.namelist() if x.endswith(f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto") and not x.startswith("__MACOSX")][0]
    def rd(text):
        L = text.splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); c = L[i + 1].split("\t")
        return c, np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
    t0txt = zr.read(f).decode(); c0, d0 = rd(t0txt); c1, d1 = rd(open(f"{pid}_moco_{tag}.sto").read())
    print("obiettivo di Clancy:", next((l.split("=")[1] for l in t0txt.splitlines() if l.startswith("objective=")), "?"), flush=True)
    rr, dd = [], []
    for m in ([] if valuta else ML):
        k = f"/forceset/{m}_r/activation"
        if k in c0 and k in c1:
            a0 = d0[:, c0.index(k)]; a1 = np.interp(d0[:, 0], d1[:, 0], d1[:, c1.index(k)])
            if a0.std() > 1e-4: rr.append(np.corrcoef(a0, a1)[0, 1])
            dd.append(np.abs(a0 - a1).mean())
    if rr: print(f"attivazioni gamba destra contro Clancy: r mediana {np.median(rr):.3f} (min {np.min(rr):.3f}), differenza media {np.mean(dd):.4f}")
