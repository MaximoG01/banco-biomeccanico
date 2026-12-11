"""Prova a) della fase 1 (Jean, 8/12/2026): il modello di Park, Caldwell, Umberger 2022 (PLoS One, doi 10.1371/journal.pone.0264346;
codice e dati pubblici in dati/park2022/repo, https://github.com/sangsoopark1739/pedaling_DC_OpenSim) risolto con Moco.
Domanda: il nostro modo di usare Moco risolve un problema di pedalata su un modello che SAPPIAMO risolvibile (loro: 31 nodi, 226 iterazioni,
"Optimal Solution Found")? Se no, l'errore è nel nostro impianto di base.
Scelte approvate da Jean (8/12): (1) si inseguono gli angoli della LORO soluzione convergita (coerenti con la dinamica del loro modello,
quindi una soluzione esiste) + attivazioni al cubo come Park; (2) muscoli Millard convertiti in DeGroote-Fregly (conversione standard di Moco),
tendini elastici come i loro. Il resto come Park: bacino saldato, modello piano, piede–pedivella con molle di 100.000 N/m, coppia resistente
imposta nel tempo, un giro (1,914 s), periodico (stati uguali all'inizio e alla fine, tranne l'angolo della pedivella).
Uso (Python di OpenSim): python moco_park.py controlla|lancia <esperimento.json>
11/12: il pre-controllo fa anche la prova breve di 60 iterazioni (Moco avanza e non diverge, test/moco_divergenza.py)."""
import sys, os, json, time, subprocess, glob, atexit, hashlib
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin"); os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
cmd, cfgf = sys.argv[1], os.path.abspath(sys.argv[2]); cfg = json.load(open(cfgf, encoding="utf-8"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NOME = os.path.splitext(os.path.basename(cfgf))[0]
PARK = os.path.join(ROOT, "dati", "park2022", "repo")
OUT = os.path.join(ROOT, "dati", "moco", "studio", NOME); os.makedirs(OUT, exist_ok=True); os.chdir(OUT)
if not cmd.startswith("_"):   # 11/12: il processo figlio della prova breve non tocca il segnale "in corso" del padre
    json.dump({"comando": cmd, "pid": os.getpid(), "inizio": time.strftime("%Y-%m-%d %H:%M")}, open("in_corso.json", "w"))
    atexit.register(lambda: os.path.exists("in_corso.json") and os.remove("in_corso.json"))
STATO = "stato.json"; stato = json.load(open(STATO, encoding="utf-8")) if os.path.exists(STATO) else {"esperimento": NOME, "fasi": {}, "controlli": None}
def salva(): stato["aggiornato"] = time.strftime("%Y-%m-%d %H:%M"); json.dump(stato, open(STATO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
P = cfg.get("park", {}); TF = 1.914; N = int(P.get("intervalli", 30))

def modello():
    m0 = osim.Model(os.path.join(PARK, "MatlabCode", "Model", "Pedaling_Model.osim"))
    if P.get("sella_mm"):   # 11/12: sella più alta di sella_mm lungo il tubo sella = movimento centrale spostato dello stesso tratto verso il basso, lungo la retta bacino–movimento centrale
        po = m0.updJointSet().get("ground_crank").upd_frames(0); assert po.getName() == "ground_offset"; t0 = po.get_translation()
        v = np.array([t0.get(0), t0.get(1)]); u = v / np.linalg.norm(v); n = v + u * float(P["sella_mm"]) / 1000
        po.set_translation(osim.Vec3(float(n[0]), float(n[1]), t0.get(2)))
    mp = osim.ModelProcessor(m0); mp.append(osim.ModOpReplaceMusclesWithDeGrooteFregly2016())
    if P.get("tendini", "elastici") == "elastici": mp.append(osim.ModOpTendonComplianceDynamicsModeDGF("implicit"))
    else: mp.append(osim.ModOpIgnoreTendonCompliance())
    m = mp.process(); m.finalizeConnections()
    if P.get("inseguimento_forze"):   # 11/12: punti delle molle piede–pedivella come Station, per inseguire la forza = k × (punto pedale − punto piede)
        for side in ("r", "l"):
            sp = osim.PointToPointSpring.safeDownCast(m.getForceSet().get(f"Spring_{side}"))
            for nome, fr, pt in ((f"st_molla1_{side}", sp.getBody1(), sp.get_point1()), (f"st_molla2_{side}", sp.getBody2(), sp.get_point2())):
                stn = osim.Station(fr, osim.Vec3(pt.get(0), pt.get(1), pt.get(2))); stn.setName(nome); m.addModelComponent(stn)
        m.finalizeConnections()
    m.printToXML("park_moco_modello.osim"); return m

def riferimento(model):
    """angoli e velocità della soluzione convergita di Park (31 nodi), con i nomi di Moco"""
    L = open(os.path.join(PARK, "Optimal_Solution_Results", "N31_Equal_Optimal_States.sto")).read().splitlines()
    i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); c = L[i + 1].split("\t")
    D = np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
    cs = model.getCoordinateSet(); T = osim.TimeSeriesTable(); lab = osim.StdVectorString(); cols = []
    for j, n in enumerate(c[1:], 1):
        base = n[:-2] if n.endswith("_u") else n
        if cs.contains(base): lab.append(cs.get(base).getAbsolutePathString() + ("/speed" if n.endswith("_u") else "/value")); cols.append(j)
    T.setColumnLabels(lab)
    for r in D: T.appendRow(float(r[0]), osim.RowVector([float(r[j]) for j in cols]))
    T.addTableMetaDataString("inDegrees", "no"); osim.STOFileAdapter.write(T, "riferimento_park.sto"); return D, c

def problema(model, maxit):
    tr = osim.MocoTrack(); tr.setName("park"); tr.setModel(osim.ModelProcessor(model)); tr.setStatesReference(osim.TableProcessor("riferimento_park.sto"))
    tr.set_states_global_tracking_weight(float(P.get("peso_inseguimento", 10))); tr.set_allow_unused_references(True); tr.set_track_reference_position_derivatives(False)
    tr.set_control_effort_weight(float(P.get("peso_sforzo", 1.0))); tr.set_initial_time(0); tr.set_final_time(TF); tr.set_mesh_interval(TF / N)
    if P.get("partenza_dal_riferimento"): tr.set_apply_tracked_states_to_guess(True)      # prova a2 (8/12): partire dalla posa di Park, non da valori di comodo
    st = tr.initialize(); pr = st.updProblem()
    osim.MocoControlGoal.safeDownCast(pr.updGoal("control_effort")).setExponent(int(P.get("esponente_sforzo", 3)))   # Park: attivazioni al cubo
    per = osim.MocoPeriodicityGoal("periodico"); pr.addGoal(per); SV = model.getStateVariableNames()
    for sn in [SV.get(i) for i in range(SV.getSize())]:
        if not sn.endswith("crank_angle/value"): per.addStatePair(osim.MocoPeriodicityGoalPair(sn))
    CK = model.getCoordinateSet().get("crank_angle").getAbsolutePathString()
    pr.setStateInfo(CK + "/value", [-0.5, 2 * np.pi + 0.5], 0, 2 * np.pi)                   # Park: pedivella da 0° a 360°
    FT = P.get("inseguimento_forze")
    if FT:   # 11/12 (Jean: "2"): sforzo + inseguimento delle forze misurate da Park (pedale sinistro, 15 ciclisti; destro = sinistro spostato di 180°), come Park
        MIS = json.load(open(os.path.join(ROOT, "dati", "park2022", "forze_misurate.json"), encoding="utf-8"))
        R = osim.TimeSeriesTable("riferimento_park.sto"); tr_ = np.array(R.getIndependentColumn())
        ck = np.array(R.getDependentColumn(CK + "/value").to_numpy()); gr = np.degrees(ck) % 360
        for side, off in (("r", 180), ("l", 0)):
            sp = osim.PointToPointSpring.safeDownCast(model.getForceSet().get(f"Spring_{side}")); k = sp.getStiffness()
            p1 = model.getComponent(f"/componentset/st_molla1_{side}").getAbsolutePathString(); p2 = model.getComponent(f"/componentset/st_molla2_{side}").getAbsolutePathString()
            for idx, c in ((0, "AP"), (1, "V")):
                sd = float(np.mean(MIS[c][1]))                                  # DS media del giro (Park normalizza punto per punto: qui non si può)
                y = -np.interp((gr + off) % 360, np.arange(361), MIS[c][0]) / k  # misurato = forza del piede sul pedale = −k (p1 − p2)
                fn = osim.PiecewiseLinearFunction()
                for ti, yi in zip(tr_, y): fn.addPoint(float(ti), float(yi))
                g = osim.MocoOutputTrackingGoal(f"forza_{c}_{side}", float(FT["peso_per_DS2"]) * (k / sd) ** 2)
                g.setOutputPath(p1 + "|location"); g.setSecondOutputPath(p2 + "|location"); g.setOperation("subtraction"); g.setOutputIndex(idx); g.setTrackingFunction(fn); g.setExponent(2)   # scarto al quadrato (il predefinito di MocoOutputGoal è 1: errore trovato nel pre-controllo)
                pr.addGoal(g)
    so = osim.MocoCasADiSolver.safeDownCast(st.updSolver()); so.resetProblem(pr); so.set_num_mesh_intervals(N); so.set_transcription_scheme("hermite-simpson")
    if P.get("tendini", "elastici") == "elastici": so.set_minimize_implicit_auxiliary_derivatives(True); so.set_implicit_auxiliary_derivatives_weight(1e-5)
    if P.get("partenza_da_soluzione"):   # 11/12: partenza dalla soluzione di un'altra prova (stessa geometria), non dalla posa di Park
        so.setGuessFile(os.path.join(ROOT, "dati", "moco", "studio", P["partenza_da_soluzione"], "park.sto"))
    so.set_optim_convergence_tolerance(1e-3); so.set_optim_constraint_tolerance(1e-3); so.set_optim_max_iterations(maxit)
    return st, so

def forze_pedale(model, traj):
    """forza della molla piede–pedivella (N) lungo il giro: k × (punto sulla pedivella − punto sul piede), sistema del laboratorio"""
    s = model.initSystem(); out = {}
    tab = traj.exportToStatesTable(); t = np.array(tab.getIndependentColumn()); lab = list(tab.getColumnLabels())
    for side in ("r", "l"):
        sp = osim.PointToPointSpring.safeDownCast(model.getForceSet().get(f"Spring_{side}")); k = sp.getStiffness()
        F = []
        for i in range(len(t)):
            row = tab.getRowAtIndex(i)
            for j, n in enumerate(lab):
                try: model.setStateVariableValue(s, n, float(row[j]))
                except Exception: pass
            model.realizePosition(s)
            p1 = sp.getBody1().findStationLocationInGround(s, sp.get_point1()); p2 = sp.getBody2().findStationLocationInGround(s, sp.get_point2())
            F.append([k * (p1.get(a) - p2.get(a)) for a in range(3)])   # forza della pedivella sul piede
        out[side] = np.array(F)
    return t, out

def guardiano_on():
    esito_g = "sorveglianza.json"
    if os.path.exists(esito_g): os.remove(esito_g)
    json.dump(sorted(glob.glob("delete_this_to_stop_optimization*.txt")), open("_prima.json", "w"))
    return subprocess.Popen([sys.executable, "-I", os.path.join(ROOT, "test", "moco_guardiano.py"), "lancia.log",
                             str(os.path.getsize("lancia.log") if os.path.exists("lancia.log") else 0), "_prima.json", esito_g, str(os.getpid()), "60"]), esito_g

NPROVA = 60   # iterazioni della prova breve del pre-controllo (come test/moco_studio.py)
if cmd == "_prova":
    model = modello(); model.initSystem(); riferimento(model); st, so = problema(model, NPROVA); st.solve()

if cmd == "controlla":
    model = modello(); s = model.initSystem(); D, c = riferimento(model); rep = {}
    rep["massa_kg"] = round(model.getTotalMass(s), 1); rep["muscoli"] = model.getMuscles().getSize()
    rep["riferimento"] = {"nodi": int(D.shape[0]), "durata_s": round(float(D[-1, 0]), 3), "pedivella_giri": round(float((D[-1, c.index("crank_angle")] - D[0, c.index("crank_angle")]) / 2 / np.pi), 3)}
    # piede sul pedale nella soluzione di Park: allungamento delle molle (atteso: pochi mm, 334 N ≈ 3,3 mm)
    st0, so0 = problema(model, 0); g = so0.createGuess(); g.setStatesTrajectory(osim.TimeSeriesTable("riferimento_park.sto"), True, True)
    t, F = forze_pedale(model, g); rep["molle_forza_media_N"] = {sd: [round(float(v), 1) for v in F[sd].mean(0)] for sd in F}
    rep["molle_forza_max_N"] = {sd: round(float(np.linalg.norm(F[sd], axis=1).max()), 1) for sd in F}
    voci = [{"nome": "Modello di Park aperto e convertito (DeGroote-Fregly)", "valore": f"{rep['massa_kg']} kg, {rep['muscoli']} muscoli", "ok": rep["muscoli"] == 18, "spiegazione": "Park 2022: 9 muscoli per gamba, 67 kg."},
            {"nome": "Riferimento = soluzione convergita di Park", "valore": f"{rep['riferimento']['nodi']} nodi, {rep['riferimento']['durata_s']} s, {rep['riferimento']['pedivella_giri']} giri", "ok": abs(rep["riferimento"]["pedivella_giri"] - 1) < 0.01, "spiegazione": "Un giro di pedivella in 1,914 s (31 rpm)."},
            {"nome": "Forze delle molle nella posa di Park (piede sul pedale)", "valore": f"massimo {max(rep['molle_forza_max_N'].values()):.0f} N", "ok": max(rep["molle_forza_max_N"].values()) < 1500, "spiegazione": "Con il piede sul pedale le molle danno forze come i pedali misurati (centinaia di N); migliaia vorrebbero dire piede lontano dal pedale."}]
    # 11/12 (dopo R19, moco/MANUALE.md): prova breve di NPROVA iterazioni in un processo figlio che registra Ipopt; Moco deve avanzare e non divergere
    log = "controllo_prova.log"
    with open(log, "w") as fh: subprocess.run([sys.executable, os.path.abspath(__file__), "_prova", cfgf], stdout=fh, stderr=subprocess.STDOUT, cwd=OUT)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import moco_divergenza
    rr = moco_divergenza.righe_ipopt(log, NPROVA); div_, div_msg = moco_divergenza.diverge(rr)
    v0, v1 = (rr[0][2], rr[-1][2]) if rr else (None, None)
    rep["prova_breve"] = {"iterazioni": NPROVA, "violazione_iniziale": v0, "violazione_finale": v1, "ultima_iterazione": rr[-1][0] if rr else None, "diverge": div_, "divergenza": div_msg}
    finita = bool(rr) and rr[-1][0] < NPROVA      # Ipopt finito prima: convergita nella prova (va bene)
    voci += [{"nome": f"Moco avanza: violazione dei vincoli in {NPROVA} iterazioni", "valore": f"{v0} → {v1} (iterazione {rep['prova_breve']['ultima_iterazione']})",
              "ok": v0 is not None and v1 is not None and (v1 <= v0 / 10 or v1 < 1e-3 or finita), "spiegazione": "La violazione deve scendere almeno di 10 volte (o essere già sotto la tolleranza 1e-3)."},
             {"nome": f"Moco non diverge nelle {NPROVA} iterazioni della prova", "valore": div_msg, "ok": not div_, "spiegazione": "Regola dell'11/12 (test/moco_divergenza.py): errore di ottimalità non oltre 20 volte il minimo, obiettivo non oltre 10 volte, barriera senza salti con obiettivo in salita."}]
    rep["voci"] = voci; rep["bloccanti"] = [v["nome"] for v in voci if not v["ok"]]
    rep["impronta"] = hashlib.sha1(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    stato["controlli"] = rep; salva(); print(json.dumps(rep, ensure_ascii=False, indent=1), flush=True)

if cmd == "lancia":
    model = modello(); model.initSystem(); riferimento(model)
    st, so = problema(model, int(P.get("iterazioni_max", 1000))); nome_f = "park"
    stato["fasi"][nome_f] = {"inizio": time.strftime("%Y-%m-%d %H:%M"), "fatta": False}; salva()
    print(f"fase park (inseguimento della soluzione di Park, {N} intervalli) partita alle {time.strftime('%H:%M')}", flush=True)
    pg, esito_g = guardiano_on(); t0 = time.time()
    sol = st.solve(); sol.unseal(); sol.write("park.sto"); pg.terminate()
    gu = json.load(open(esito_g, encoding="utf-8")) if os.path.exists(esito_g) else {}
    stato["fasi"][nome_f].update({"fatta": True, "convergita": bool(sol.success()), "stato_ipopt": sol.getStatus(), "iterazioni": sol.getNumIterations(),
                                  "obiettivo": sol.getObjective(), "minuti": round((time.time() - t0) / 60, 1)})
    if gu: stato["fasi"][nome_f]["sorveglianza"] = gu
    salva()
    print(f"fase park: {'convergita' if sol.success() else 'NON convergita'} ({sol.getStatus()}), {sol.getNumIterations()} iterazioni, obiettivo {sol.getObjective():.4f}, {(time.time() - t0) / 60:.1f} min", flush=True)
    # verifica in più: forze ai pedali contro i dati di Park (gamba sinistra, media ± DS su 361 punti del giro)
    try:
        import h5py
    except ImportError:
        h5py = None
    if h5py is None: print("(h5py non c'è nel Python di OpenSim: confronto con i dati fatto a parte)", flush=True)
