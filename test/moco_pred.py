"""Moco predittivo della pedalata, pilota su P06 (nodo A7 del laboratorio; Jean 6/12: si usa Moco per la dinamica, niente congetture sopra).
Passo A (questo file, comando "modello"):
  1) ergometro dai dati misurati di P06: si prova coppia dei pedali = I·α + freno (minimi quadrati). Risultato (6/12): la velocità della
     pedivella NON segue la coppia delle gambe (r 0,14, R² 0,17); a parte un picco una volta per giro sempre nella stessa fase (artefatto
     della misura) la velocità è quasi costante (85–92 rpm) → ergometro trattato come volano molto pesante (variazione < 1%) con freno a
     coppia costante = coppia media misurata delle gambe;
  2) modello di Clancy (P06) + pedivella (perno nel movimento centrale misurato) + vincoli di punto piede–pedale (punto misurato nel calcagno)
     + freno; bacino saldato nella posizione media misurata (semplificazione dichiarata), dita e sottoastragalica saldate come Clancy;
  3) controllo: nella posa misurata il modello si assembla con i piedi sui pedali (errore in mm).
Va eseguito con il Python dell'ambiente conda "opensim".
Passo B (comando "risolvi"): un giro, stati periodici, criterio = sforzo minimo (somma delle eccitazioni al quadrato, come J2 di Clancy senza il
  termine sul carico del ginocchio); pedivella: angolo iniziale misurato, un giro intero nel tempo di un giro alla cadenza misurata; partenza da
  angoli misurati + attivazioni della soluzione MocoInverse di Clancy (P06_clancy_J2.sto).
Uso: python test/moco_pred.py modello <cartella di lavoro con P06_modello.osim, P06_q.sto, P06_pedali.mot, P06_predittivo_geometria.json>
     python test/moco_pred.py risolvi <cartella di lavoro> [intervalli=40] [iterazioni=1000 | 0 = solo valutare la partenza]"""
import sys, os, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
cmd, W = sys.argv[1], sys.argv[2]; os.chdir(W); pid = "P06"
G = json.load(open(f"{pid}_predittivo_geometria.json", encoding="utf-8")); t1, t2 = G["finestra"]
# --- dati misurati ---------------------------------------------------------------------------------------------
ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}
tp = ped[:, 0]; w = (tp >= t1) & (tp <= t2)
P = {sd: np.c_[[ped[:, pk[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
F = {sd: np.c_[[ped[:, pk[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}   # forza del pedale SUL piede
cx, cy, R = G["pedivella"]["right"]; cxl, cyl, Rl = G["pedivella"]["left"]; C = np.array([(cx + cxl) / 2, (cy + cyl) / 2]); Rm = (R + Rl) / 2
zr, zl = P["right"][w, 2].mean(), P["left"][w, 2].mean()
th = np.unwrap(np.arctan2(P["right"][:, 1] - C[1], P["right"][:, 0] - C[0]))           # angolo del pedale destro nel laboratorio
dt = np.median(np.diff(tp))
def filtra(x, fc=8.0):                                                                     # passa-basso 8 Hz (come Barratt 2016) prima di derivare:
    tr = np.polyval(np.polyfit(tp, x, 1), tp); X = np.fft.rfft(x - tr)                       # tolta la tendenza lineare, si azzerano le frequenze sopra fc
    X[np.fft.rfftfreq(len(x), dt) > fc] = 0; return np.fft.irfft(X, len(x)) + tr
ths = filtra(th); om = np.gradient(ths, tp); al = np.gradient(om, tp)
# coppia delle gambe sulla pedivella (attorno all'asse z): forza sul pedale = −forza sul piede
Tq = filtra(sum(-((P[sd][:, 0] - C[0]) * F[sd][:, 1] - (P[sd][:, 1] - C[1]) * F[sd][:, 0]) for sd in ("right", "left")))
sgn = np.sign(np.median(om[w]))                                                           # verso di rotazione nel laboratorio
# I·α = Tq − freno; freno = sgn·(c0 + c1·|ω|) (si oppone al moto)
A = np.c_[al[w], sgn * np.ones(w.sum()), sgn * np.abs(om[w])]; coef, *_ = np.linalg.lstsq(A, Tq[w], rcond=None); I, c0, c1 = coef
pred = A @ coef; r2 = 1 - np.sum((Tq[w] - pred) ** 2) / np.sum((Tq[w] - Tq[w].mean()) ** 2)
A2 = np.c_[al[w], sgn * np.ones(w.sum())]; coef2, *_ = np.linalg.lstsq(A2, Tq[w], rcond=None)
print(f"pedivella: centro ({C[0] * 1000:.1f}, {C[1] * 1000:.1f}) mm, raggio {Rm * 1000:.1f} mm, pedali a z {zr * 1000:.1f} / {zl * 1000:.1f} mm; verso {'antiorario' if sgn > 0 else 'orario'} (+z)")
print(f"cadenza {np.abs(om[w]).mean() * 60 / 2 / np.pi:.1f} rpm (min {np.abs(om[w]).min() * 60 / 2 / np.pi:.1f}, max {np.abs(om[w]).max() * 60 / 2 / np.pi:.1f}) · coppia media delle gambe {sgn * Tq[w].mean():.2f} N·m")
print(f"ergometro dai dati: inerzia equivalente {I:.3f} kg·m², freno c0 {c0:.2f} N·m + c1 {c1:.3f} N·m·s (R² {r2:.3f}); solo coppia costante: inerzia {coef2[0]:.3f}, c0 {coef2[1]:.2f}")
erg = {"centro": C.tolist(), "raggio": Rm, "z": [zr, zl], "verso": float(sgn), "inerzia": float(I), "c0": float(c0), "c1": float(c1), "r2": float(r2), "theta0": float(th[w][0]),
       "cadenza_rpm": float(np.abs(om[w]).mean() * 60 / 2 / np.pi), "potenza_W": float(sgn * (Tq[w] * om[w]).mean())}
json.dump(erg, open(f"{pid}_ergometro.json", "w"), indent=1)
if cmd == "modello":
    # --- modello -----------------------------------------------------------------------------------------------------
    IV = 10.0                                                                     # inerzia del volano (kg·m²): velocità quasi costante, come nei dati
    TB = float(sgn * Tq[w].mean())                                                # freno = coppia media misurata delle gambe (N·m)
    m0 = osim.Model(f"{pid}_modello.osim"); s0 = m0.initSystem(); cs = m0.getCoordinateSet()
    tab = osim.TimeSeriesTable(f"{pid}_q.sto"); lab = list(tab.getColumnLabels()); tq = np.array(tab.getIndependentColumn())
    Q = np.array([[tab.getDependentColumn(c)[k] for c in lab] for k in range(len(tq))]); ww = (tq >= t1) & (tq <= t2)
    rot = {c: cs.get(c).getMotionType() == 1 for c in lab}
    for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):   # bacino nella posizione media misurata
        v = Q[ww, lab.index(c)].mean(); cs.get(c).setDefaultValue(np.radians(v) if rot[c] else v)
    m0.printToXML(f"{pid}_pred_base.osim")
    sb = m0.initSystem(); m0.realizePosition(sb); TP = m0.getBodySet().get("pelvis").getTransformInGround(sb)   # posa del bacino (la saldatura di Moco la azzera)
    TPp = [TP.p().get(i) for i in range(3)]; TPr = TP.R().convertRotationToBodyFixedXYZ(); TPr = [TPr.get(i) for i in range(3)]
    mp = osim.ModelProcessor(f"{pid}_pred_base.osim"); mp.append(osim.ModOpIgnoreTendonCompliance()); mp.append(osim.ModOpReplaceMusclesWithDeGrooteFregly2016())
    wj = osim.StdVectorString()
    for j in ("mtp_r", "mtp_l", "subtalar_r", "subtalar_l"): wj.append(j)
    mp.append(osim.ModOpReplaceJointsWithWelds(wj)); mp.append(osim.ModOpScaleActiveFiberForceCurveWidthDGF(1.5)); model = mp.process()
    for side in ("r", "l"):                                                       # come Clancy (J2): fibre del soleo allungate
        so = osim.DeGrooteFregly2016Muscle.safeDownCast(model.getMuscles().get(f"soleus_{side}")); so.setOptimalFiberLength(so.get_optimal_fiber_length() * 5.4 / 4.4)
    ground = model.getGround()
    # bacino: movimento MISURATO di P06 imposto (6/12: fermo alla media il piede finiva a 54–92 mm dal pedale; rotazione 12°, inclinazioni 4°),
    # lisciato con 3 armonici della frequenza di pedalata sui 3,5 giri misurati → uguale a ogni giro (periodico), tempo 0 = inizio della finestra
    TG = 60 / erg["cadenza_rpm"]; tt = tq[ww] - t1; fou = {}
    Xf = np.c_[[np.ones_like(tt)] + [f(2 * np.pi * k * tt / TG) for k in (1, 2, 3) for f in (np.cos, np.sin)]].T
    for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
        y = Q[ww, lab.index(c)]; y = np.radians(y) if rot[c] else y; cf = np.linalg.lstsq(Xf, y, rcond=None)[0]; fou[c] = cf
        ts = np.linspace(-0.1, TG + 0.1, 121); Xs = np.c_[[np.ones_like(ts)] + [f(2 * np.pi * k * ts / TG) for k in (1, 2, 3) for f in (np.cos, np.sin)]].T
        sp = osim.SimmSpline(); [sp.addPoint(float(a_), float(b_)) for a_, b_ in zip(ts, Xs @ cf)]; co = model.updCoordinateSet().get(c)
        co.setPrescribedFunction(sp); co.setDefaultIsPrescribed(True)
        print(f"bacino {c}: escursione misurata {np.ptp(y) * (180 / np.pi if rot[c] else 1000):.1f} {'°' if rot[c] else 'mm'}, spiegata dai 3 armonici R² {1 - np.var(y - Xf @ cf) / np.var(y):.2f}")
    crank = osim.Body("pedivella", 1.0, osim.Vec3(0), osim.Inertia(0.01, 0.01, IV)); model.addBody(crank)
    pin = osim.PinJoint("pedivella_perno", ground, osim.Vec3(C[0], C[1], 0), osim.Vec3(0), crank, osim.Vec3(0), osim.Vec3(0)); model.addJoint(pin)
    pin.updCoordinate().setName("pedivella_angolo"); pin.updCoordinate().setRangeMin(-50); pin.updCoordinate().setRangeMax(50)
    for side, z, ang in (("r", zr, 0.0), ("l", zl, np.pi)):
        ag = G["aggancio_calcagno_m"][side]
        pcn = osim.PointConstraint(crank, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z), model.getBodySet().get("calcn_" + side), osim.Vec3(*ag))
        pcn.setName("piede_pedale_" + side); model.addConstraint(pcn)
    fr = osim.ExpressionBasedCoordinateForce("pedivella_angolo", f"{-sgn * TB}"); fr.setName("freno"); model.addForce(fr)   # si oppone al verso di rotazione
    for c, of in (("hip_flexion", 0.1), ("hip_adduction", 0.1), ("hip_rotation", 10), ("knee_angle", 0.1), ("ankle_angle", 0.1)):   # riserve come Clancy (J2)
        for side in ("r", "l"):
            a = osim.CoordinateActuator(); a.setName(f"riserva_{c}_{side}"); a.setCoordinate(model.updCoordinateSet().get(f"{c}_{side}")); a.setOptimalForce(of); model.addForce(a)
    model.finalizeConnections(); model.printToXML(f"{pid}_pred_modello.osim")
    # --- controllo: posa misurata → assemblaggio con i piedi sui pedali ---------------------------------------------
    s = model.initSystem(); cs = model.getCoordinateSet(); err = []
    for k in np.where(ww)[0][::40]:
        for j, c in enumerate(lab):
            if cs.contains(c) and c not in ("subtalar_angle_r", "subtalar_angle_l", "mtp_angle_r", "mtp_angle_l"):
                cs.get(c).setValue(s, np.radians(Q[k, j]) if rot[c] else Q[k, j], False)
        cs.get("pedivella_angolo").setValue(s, float(np.interp(tq[k], tp, th)), False)
        model.realizePosition(s); prima = []
        for side, sd in (("r", "right"), ("l", "left")):
            pa = model.getBodySet().get("calcn_" + side).findStationLocationInGround(s, osim.Vec3(*G["aggancio_calcagno_m"][side]))
            pb = crank.findStationLocationInGround(s, osim.Vec3(Rm * np.cos(0 if side == "r" else np.pi), Rm * np.sin(0 if side == "r" else np.pi), zr if side == "r" else zl))
            prima.append(np.linalg.norm([pa.get(i) - pb.get(i) for i in range(3)]) * 1000)
        q0 = {c: cs.get(c).getValue(s) for c in ("hip_flexion_r", "knee_angle_r", "ankle_angle_r", "hip_adduction_r", "hip_rotation_r")}
        model.assemble(s); model.realizePosition(s)
        dq = {c: np.degrees(cs.get(c).getValue(s) - v) for c, v in q0.items()}
        err.append((tq[k], *prima, max(abs(v) for v in dq.values())))
        print(f"t {tq[k]:.2f}: piede–pedale prima dell'assemblaggio dx {prima[0]:.1f} mm, sx {prima[1]:.1f} mm · dopo, angoli spostati al massimo di {err[-1][3]:.1f}°")
    print(f"modello salvato: {pid}_pred_modello.osim · freno {TB:.2f} N·m · volano {IV} kg·m² · gradi di libertà {model.getCoordinateSet().getSize()} · vincoli {model.getConstraintSet().getSize()}")

if cmd == "risolvi":
    import time
    NI = int(sys.argv[3]) if len(sys.argv) > 3 else 40; MAXIT = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
    model = osim.Model(f"{pid}_pred_modello.osim"); model.initSystem(); TG = 60 / erg["cadenza_rpm"]; th0 = erg["theta0"]; sg = erg["verso"]
    st = osim.MocoStudy(); st.setName("P06_predittivo"); pr = st.updProblem(); pr.setModelAsCopy(model); pr.setTimeBounds(0, TG)
    CK = "/jointset/pedivella_perno/pedivella_angolo"
    pr.setStateInfo(CK + "/value", [th0 - 3 * np.pi, th0 + 3 * np.pi], th0, th0 + sg * 2 * np.pi)
    om0 = sg * 2 * np.pi / TG; pr.setStateInfo(CK + "/speed", sorted([om0 * 0.7, om0 * 1.3]))
    pr.setStateInfoPattern("/jointset/.*/speed", [-50, 50]); pr.setStateInfo(CK + "/speed", sorted([om0 * 0.7, om0 * 1.3]))
    eff = osim.MocoControlGoal("sforzo", 1.0); pr.addGoal(eff)
    per = osim.MocoPeriodicityGoal("periodico"); pr.addGoal(per)
    SVN = model.getStateVariableNames()
    for sn in [SVN.get(i) for i in range(SVN.getSize())]:
        if "pelvis" in sn or sn == CK + "/value": continue
        per.addStatePair(osim.MocoPeriodicityGoalPair(sn))
    so = st.initCasADiSolver(); so.set_num_mesh_intervals(NI); so.set_transcription_scheme("hermite-simpson")
    so.set_multibody_dynamics_mode("implicit"); so.set_enforce_constraint_derivatives(True)
    so.set_optim_convergence_tolerance(1e-3); so.set_optim_constraint_tolerance(1e-3); so.set_optim_max_iterations(MAXIT if MAXIT > 0 else 0)
    # partenza: angoli misurati (un giro dalla finestra) + attivazioni MocoInverse di Clancy
    gs = so.createGuess("bounds"); nt = gs.getNumTimes(); tg = np.linspace(0, TG, nt); gs.setTime(osim.Vector(list(tg)))
    tab = osim.TimeSeriesTable(f"{pid}_q.sto"); lab = list(tab.getColumnLabels()); tq = np.array(tab.getIndependentColumn())
    cs = model.getCoordinateSet(); PATH = {cs.get(i).getName(): cs.get(i).getAbsolutePathString() for i in range(cs.getSize())}
    for c in lab:
        if c not in PATH or c.startswith(("pelvis", "subtalar", "mtp")): continue
        y = np.array([tab.getDependentColumn(c)[k] for k in range(len(tq))]); y = np.radians(y) if (cs.get(c).getMotionType() == 1 or c.endswith("beta")) and not c.endswith("beta") else (y if not c.endswith("beta") else y)
        if c.endswith("beta"): y = np.radians(np.array([tab.getDependentColumn(c.replace("_beta", ""))[k] for k in range(len(tq))]))   # rotula = ginocchio in radianti (vedi errore del 2/12)
        v = np.interp(tg + t1, tq, y); gs.setState(PATH[c] + "/value", osim.Vector(list(v))); gs.setState(PATH[c] + "/speed", osim.Vector(list(np.gradient(v, tg))))
    thg = np.interp(tg + t1, tp, ths); gs.setState(CK + "/value", osim.Vector(list(thg))); gs.setState(CK + "/speed", osim.Vector(list(np.gradient(thg, tg))))
    L = open(f"{pid}_clancy_J2.sto").read().splitlines(); i0 = next(j for j, l in enumerate(L) if l.strip() == "endheader"); cc = L[i0 + 1].split("\t")
    D = np.array([[float(x) for x in l.split("\t")] for l in L[i0 + 2:] if l.strip()])
    for j, c in enumerate(cc):
        if c.endswith("/activation"):
            a = np.clip(np.interp(tg + t1, D[:, 0], D[:, j]), 0.01, 1); ctl = c.replace("/activation", "")
            gs.setState(c, osim.Vector(list(a))); gs.setControl(ctl, osim.Vector(list(a)))
    for nm in gs.getControlNames():
        if "riserva" in nm: gs.setControl(nm, osim.Vector([0.0] * nt))
    so.setGuess(gs); t0 = time.time(); sol = st.solve(); sol.unseal()
    tag = f"N{NI}_it{MAXIT}"; sol.write(f"{pid}_pred_{tag}.sto")
    print(f"PREDITTIVO {tag}: {'convergito' if sol.success() else 'NON convergito'} ({sol.getStatus()}), iterazioni {sol.getNumIterations()}, obiettivo {sol.getObjective():.4f}, tempo {(time.time() - t0) / 60:.1f} min", flush=True)
