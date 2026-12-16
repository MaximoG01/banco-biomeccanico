"""Studio Moco: programmare bene un esperimento prima di lanciarlo (Jean, 6/12). Un esperimento è un file leggibile in moco/esperimenti/<nome>.json
(ciclista, bici, cadenza, criterio, fasi, verifiche). Comandi:
  controlla  → costruisce il modello e fa i controlli PRIMA di Moco: piedi sui pedali nella posa misurata, partenza lisciata e periodica,
               violazione dei vincoli della partenza, tempo per iterazione misurato (poche iterazioni) e stima del tempo totale;
  lancia     → esegue le fasi una dopo l'altra (inseguimento del movimento misurato → predittivo grossolano → predittivo fine); ogni fase salva
               il suo risultato e la successiva parte da lì: fermandosi si perde al massimo la fase in corso. File STOP nella cartella = ferma
               prima della fase successiva; rilanciando si salta ciò che è già fatto;
  stato      → riassunto delle fasi fatte, tempi, esiti.
Risultati in dati/moco/studio/<nome>/ (stato.json, fasi, registri). Va eseguito con il Python dell'ambiente conda "opensim".
Ipotesi del modello: vedi test/moco_pred.py (pedivella misurata, piede agganciato, freno costante = coppia media misurata, volano pesante,
bacino con movimento misurato, riserve come Clancy). Opzioni dei muscoli nel file dell'esperimento ("modello"): tendini elastici come Clancy
(23 muscoli) o rigidi, larghezza della curva forza-lunghezza (Clancy 1,5; originale 1,0), soleo allungato (Clancy ×5,4/4,4), forza massima non scalata.
Uso: python test/moco_studio.py controlla|lancia|stato moco/esperimenti/P06_base.json"""
import sys, os, json, time, shutil, subprocess
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cmd, cfgf = sys.argv[1], os.path.abspath(sys.argv[2]); cfg = json.load(open(cfgf, encoding="utf-8")); pid = cfg["ciclista"]
NOME = os.path.splitext(os.path.basename(cfgf))[0]                          # cartella = nome del FILE dell'esperimento, come nel server (7/12: un file copiato con il
if cfg.get("nome") != NOME: print(f"attenzione: nome interno '{cfg.get('nome')}' diverso dal file '{NOME}': uso il nome del file", flush=True)   # nome interno vecchio scriveva nella cartella di un altro esperimento)
OUT = os.path.join(ROOT, "dati", "moco", "studio", NOME); os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(ROOT, "dati", "moco", "predittivo")                  # dati misurati di P06 già preparati (passo 1 di A7)
for f in (f"{pid}_modello.osim", f"{pid}_q.sto", f"{pid}_pedali.mot", f"{pid}_predittivo_geometria.json", f"{pid}_clancy_J2.sto"):
    if not os.path.exists(os.path.join(OUT, f)): shutil.copy(os.path.join(SRC, f), OUT)
os.chdir(OUT)
# 15/12 (R41): opzioni di Ipopt che Moco non espone (es. "ipopt": {"mu_strategy": "monotone"}). Ipopt legge ipopt.opt dalla cartella di lavoro
# (verificato: con limited-memory la strategia predefinita è adattiva, la barriera sale e scende); senza la voce il file si toglie.
if cfg.get("ipopt"):
    with open("ipopt.opt", "w") as fh: fh.writelines(f"{k} {v}\n" for k, v in cfg["ipopt"].items())
elif os.path.exists("ipopt.opt"): os.remove("ipopt.opt")
if cmd in ("controlla", "lancia"):                                         # la pagina vede il calcolo anche se non l'ha lanciato lei
    import atexit, ctypes
    if os.path.exists("in_corso.json"):                                     # un solo calcolo per esperimento (6/12: due controlli insieme si rovinavano i file)
        try:
            v_ = json.load(open("in_corso.json")); h_ = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(v_["pid"])); c_ = ctypes.c_ulong()
            if h_ and ctypes.windll.kernel32.GetExitCodeProcess(h_, ctypes.byref(c_)) and c_.value == 259:
                sys.exit(f"sta già girando '{v_['comando']}' (processo {v_['pid']}, dalle {v_['inizio']}): aspetta o fermalo")
        except (ValueError, KeyError, OSError): pass
    json.dump({"comando": cmd, "pid": os.getpid(), "inizio": time.strftime("%Y-%m-%d %H:%M")}, open("in_corso.json", "w"))
    atexit.register(lambda: os.path.exists("in_corso.json") and os.remove("in_corso.json"))
STATO = "stato.json"; stato = json.load(open(STATO, encoding="utf-8")) if os.path.exists(STATO) else {"esperimento": cfg["nome"], "fasi": {}, "controlli": None}
def salva(): stato["aggiornato"] = time.strftime("%Y-%m-%d %H:%M"); json.dump(stato, open(STATO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def leggi_sto(f):
    L = open(f).read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); c = L[i + 1].split("\t")
    return c, np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
# ---------------------------------------------------------------------------------------------------------------------------------
# dati misurati
b_ = cfg.get("bici", {})
G = json.load(open(f"{pid}_predittivo_geometria.json", encoding="utf-8")); t1, t2 = G["finestra"]
ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}
tp = ped[:, 0]; w = (tp >= t1) & (tp <= t2); dtp = np.median(np.diff(tp))
P = {sd: np.c_[[ped[:, pk[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
F = {sd: np.c_[[ped[:, pk[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
cx, cy, R = G["pedivella"]["right"]; cxl, cyl, Rl = G["pedivella"]["left"]; C = np.array([(cx + cxl) / 2, (cy + cyl) / 2])
pedivella_cfg = b_.get("pedivella_mm", "misurata")
if pedivella_cfg == "misurata":
    Rm = (R + Rl) / 2
else:
    try: pedivella_mm = float(pedivella_cfg)
    except (TypeError, ValueError): sys.exit(f"pedivella_mm non valida: {pedivella_cfg!r}")
    if not np.isfinite(pedivella_mm) or not 100 <= pedivella_mm <= 220: sys.exit("pedivella_mm deve essere 'misurata' o un numero tra 100 e 220")
    Rm = pedivella_mm / 1000
zr, zl = P["right"][w, 2].mean(), P["left"][w, 2].mean()
th = np.unwrap(np.arctan2(P["right"][:, 1] - C[1], P["right"][:, 0] - C[0])); sgn = float(np.sign(np.median(np.diff(th[w]))))
TQ = sgn * sum(-((P[sd][:, 0] - C[0]) * F[sd][:, 1] - (P[sd][:, 1] - C[1]) * F[sd][:, 0]) for sd in ("right", "left"))
_giri = np.where(w & (np.abs(np.diff(np.floor((th - th[w][0]) * sgn / (2 * np.pi)), prepend=0)) > 0))[0]   # inizi di giro dentro la finestra
wg_ = np.zeros_like(w); wg_[_giri[0]:_giri[-1]] = True if len(_giri) >= 2 else w[_giri[0]:_giri[-1]]
_PW = sum(-(F[sd] * np.gradient(P[sd], tp, axis=0)).sum(1) for sd in ("right", "left"))   # potenza ai pedali = forza sul pedale × velocità del pedale
_om = abs(np.polyfit(tp[wg_], th[wg_], 1)[0])                               # velocità angolare media sui giri interi
TB = float(_PW[wg_].mean() / _om)                                           # freno = energia per giro / angolo del giro, su GIRI INTERI (6/12: la coppia media
POTENZA_PEDALI = float(_PW[wg_].mean())                                     # nel tempo su 3,5 giri dava 15,4 N·m = 143 W; l'energia per giro dà ~137 W)
th0 = float(th[w][0]); cad = abs(np.polyfit(tp[w], th[w], 1)[0]) * 60 / 2 / np.pi; TG = 60 / cad; IV = 10.0
for _f in cfg["fasi"]:                                                      # griglia in secondi (Clancy: 0,01 s) → numero di intervalli per giro (Jean 7/12)
    if _f.get("griglia_s"): _f["intervalli"] = int(round(TG / float(_f["griglia_s"])))
json.dump({"centro": C.tolist(), "raggio": Rm, "verso": sgn, "theta0": th0, "cadenza_rpm": cad, "freno_Nm": TB, "volano_kgm2": IV},
          open(f"{pid}_ergometro.json", "w"), indent=1)                    # serve all'analisi (test/moco_pred_analisi.py)
MOD = cfg.get("modello", {})
if MOD.get("aggancio_calcagno_mm"):                                         # 15/12 (Jean, R38): punto d'aggancio del piede scelto nell'esperimento (mm, sistema del calcagno)
    G["aggancio_calcagno_m"] = {sd_: [float(v_) / 1000 for v_ in MOD["aggancio_calcagno_mm"][sd_]] for sd_ in ("r", "l")}
ELASTICI = MOD.get("tendini", "elastici_clancy") == "elastici_clancy"; LARGHEZZA = float(MOD.get("larghezza_curva_forza_lunghezza", 1.5)); SOLEO = bool(MOD.get("soleo_allungato", True))
BACINO_FERMO = MOD.get("bacino") == "saldato"                               # 8/12 (prova b1, come Park 2022): bacino fermo nella posizione media
FRENO_MISURATO = MOD.get("freno") == "misurato"                             # 8/12 (come Park): coppia resistente = coppia misurata dei pedali per posizione della pedivella, pedivella leggera
TOLL = float(MOD.get("aggancio_tolleranza_mm", 0) or 0) / 1000             # 15/12 (Jean, R39): margine del punto d'aggancio (tacchetta che Moco sposta e tiene ferma nel giro)
MOLLA = float(MOD.get("molla_piede_N_m", 0) or 0)                          # piede–pedale: 0 = vincolo rigido; >0 = molla (Park 2022: 100.000 N/m)
FTR = cfg["criterio"].get("inseguimento_forze")                            # 11/12 (Jean, strada 2 provata su Park: PARK_e): sforzo + forze misurate ai pedali
SOST_VINCOLO = str(cfg["criterio"].get("sostegno_bacino", 1.0)) == "vincolo"                # bacino retto solo dalla forza del vincolo del movimento imposto (7/12)
MUSCOLI = ['addbrev', 'addlong', 'addmagDist', 'addmagIsch', 'addmagMid', 'addmagProx', 'bflh140', 'bfsh140', 'edl', 'ehl', 'fdl', 'fhl', 'gaslat140', 'gasmed', 'glmax1', 'glmax2',
           'glmax3', 'glmed1', 'glmed2', 'glmed3', 'glmin1', 'glmin2', 'glmin3', 'grac', 'iliacus', 'perbrev', 'perlong', 'piri', 'psoas', 'recfem', 'sart', 'semimem', 'semiten', 'soleus',
           'tfl', 'tibant', 'tibpost', 'vasint', 'vaslat140', 'vasmed']
ELASTICI_CLANCY = {"addlong", "addmagIsch", "bflh140", "edl", "ehl", "fdl", "fhl", "gaslat140", "gasmed", "glmin3", "perbrev", "perlong", "piri", "recfem",
                   "semimem", "semiten", "soleus", "tfl", "tibant", "tibpost", "vasint", "vaslat140", "vasmed"}   # come in test/moco_pilota.py (J2 di Clancy)
calibrazione_geometrica = cfg.get("calibrazione_geometrica") is True
pedivella_ammessa = pedivella_cfg == "misurata" or (
    cfg.get("tipo") == "diagnosi" and calibrazione_geometrica and pedivella_cfg != "misurata"
)
NON_ANCORA = [] if (cfg.get("tipo", "validazione") in ("validazione", "diagnosi") and pedivella_ammessa and not b_.get("sella_delta_mm")
                    and not b_.get("arretramento_delta_mm") and cfg.get("cadenza_rpm", "misurata") == "misurata" and cfg.get("potenza", "misurata") == "misurata"
                    and not cfg.get("criterio", {}).get("metabolico")) else \
    ["il motore per ora fa solo la validazione sul misurato (pilota A7): assetto, cadenza, potenza e criterio si aggiungono dopo che la validazione passa V1–V3"]
QFILE = f"{pid}_q.sto"
if MOD.get("cinematica") == "chiusa" and cmd != "chiudi":                    # 7/12: movimento reso coerente con la pedivella (comando "chiudi")
    QFILE = f"{pid}_q_chiuso_bacino_fermo.sto" if BACINO_FERMO else f"{pid}_q_chiuso.sto"
    if not os.path.exists(QFILE): sys.exit("manca la cinematica chiusa: prima il comando 'chiudi'")
tab = osim.TimeSeriesTable(QFILE); lab = list(tab.getColumnLabels()); tq = np.array(tab.getIndependentColumn())
Q = np.array([[tab.getDependentColumn(c)[k] for c in lab] for k in range(len(tq))]); ww = (tq >= t1) & (tq <= t2)
if BACINO_FERMO:                                                            # bacino fermo: tutte le coordinate del bacino al loro valore medio nella finestra
    for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"): Q[:, lab.index(c)] = Q[ww, lab.index(c)].mean()
fase_q = sgn * (np.interp(tq[ww], tp, th) - th0)                           # posizione della pedivella (rad, da 0) per ogni istante misurato
def armonici(fase, y, K):
    X = np.c_[[np.ones_like(fase)] + [f(k * fase) for k in range(1, K + 1) for f in (np.cos, np.sin)]].T; return np.linalg.lstsq(X, y, rcond=None)[0]
def valuta_arm(cf, fase):
    K = (len(cf) - 1) // 2; X = np.c_[[np.ones_like(fase)] + [f(k * fase) for k in range(1, K + 1) for f in (np.cos, np.sin)]].T; return X @ cf
ROT = lambda c: c not in ("pelvis_tx", "pelvis_ty", "pelvis_tz")            # tutte le coordinate tranne le traslazioni del bacino sono angoli (gradi nel file)
# (errore corretto il 6/12: prima "non comincia con pelvis_t" escludeva anche pelvis_tilt, imposta così a −18 rad; trovato dal controllo dei piedi)
# ---------------------------------------------------------------------------------------------------------------------------------
def modello():
    """modello di P06 + pedivella + piedi agganciati + freno + bacino con movimento misurato (3 armonici) + riserve; salvato come pred_modello.osim"""
    m0 = osim.Model(f"{pid}_modello.osim"); m0.initSystem()
    mp = osim.ModelProcessor(m0)
    if not ELASTICI: mp.append(osim.ModOpIgnoreTendonCompliance())
    mp.append(osim.ModOpReplaceMusclesWithDeGrooteFregly2016())
    wj = osim.StdVectorString()
    for j in ("mtp_r", "mtp_l", "subtalar_r", "subtalar_l"): wj.append(j)
    mp.append(osim.ModOpReplaceJointsWithWelds(wj))
    if LARGHEZZA != 1.0: mp.append(osim.ModOpScaleActiveFiberForceCurveWidthDGF(LARGHEZZA))
    model = mp.process()
    for side in ("r", "l"):
        if ELASTICI:                                                        # tendini elastici solo nei 23 muscoli di Clancy (J2), gli altri rigidi
            for nm in MUSCOLI:
                mu = osim.DeGrooteFregly2016Muscle.safeDownCast(model.getMuscles().get(f"{nm}_{side}")); mu.set_ignore_tendon_compliance(nm not in ELASTICI_CLANCY)
        if SOLEO:
            so = osim.DeGrooteFregly2016Muscle.safeDownCast(model.getMuscles().get(f"soleus_{side}")); so.setOptimalFiberLength(so.get_optimal_fiber_length() * 5.4 / 4.4)
    if ELASTICI:
        mp1 = osim.ModelProcessor(model); mp1.append(osim.ModOpTendonComplianceDynamicsModeDGF("implicit")); model = mp1.process()
    crank = osim.Body("pedivella", 0.01 if FRENO_MISURATO else 1.0, osim.Vec3(0), osim.Inertia(1e-4, 1e-4, 1e-4) if FRENO_MISURATO else osim.Inertia(0.01, 0.01, IV)); model.addBody(crank)
    pin = osim.PinJoint("pedivella_perno", model.getGround(), osim.Vec3(C[0], C[1], 0), osim.Vec3(0), crank, osim.Vec3(0), osim.Vec3(0)); model.addJoint(pin)
    pin.updCoordinate().setName("pedivella_angolo"); pin.updCoordinate().setRangeMin(-50); pin.updCoordinate().setRangeMax(50)
    for side, z, ang in (("r", zr, 0.0), ("l", zl, np.pi)):
        corpo_p, punto_p = model.getBodySet().get("calcn_" + side), osim.Vec3(*G["aggancio_calcagno_m"][side])
        if TOLL:                                                            # 15/12 (R39): tacchetta = due scorrimenti (avanti-indietro e di lato nel sistema del calcagno) dal punto
            sl_ = osim.Body(f"tacchetta_mezzo_{side}", 1e-3, osim.Vec3(0), osim.Inertia(1e-7, 1e-7, 1e-7)); model.addBody(sl_)   # d'aggancio; un attuatore senza costo la
            tc_ = osim.Body(f"tacchetta_{side}", 1e-3, osim.Vec3(0), osim.Inertia(1e-7, 1e-7, 1e-7)); model.addBody(tc_)          # tiene: Moco sceglie dove, la velocità è 0
            j1_ = osim.SliderJoint(f"tacchetta_x_{side}", corpo_p, punto_p, osim.Vec3(0), sl_, osim.Vec3(0), osim.Vec3(0)); model.addJoint(j1_)
            j2_ = osim.SliderJoint(f"tacchetta_z_{side}", sl_, osim.Vec3(0), osim.Vec3(0, -np.pi / 2, 0), tc_, osim.Vec3(0), osim.Vec3(0, -np.pi / 2, 0)); model.addJoint(j2_)
            for jj_ in (j1_, j2_):
                co_ = jj_.updCoordinate(); co_.setName(jj_.getName()); co_.setRangeMin(-TOLL); co_.setRangeMax(TOLL); co_.setDefaultValue(0.0)
                at_ = osim.CoordinateActuator(); at_.setName(f"tieni_{jj_.getName()}"); at_.setCoordinate(co_); at_.setOptimalForce(1000.0); at_.setMinControl(-1); at_.setMaxControl(1); model.addForce(at_)
            corpo_p, punto_p = tc_, osim.Vec3(0)
        if MOLLA:                                                           # 7/12: come Park, Caldwell, Umberger 2022 (doi 10.1371/journal.pone.0264346): con il vincolo
            sp_ = osim.PointToPointSpring(crank, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z), corpo_p,   # rigido non risolvevano,
                                          punto_p, MOLLA, 0.0)                                           # con una molla di 100.000 N/m sì
            sp_.setName("piede_pedale_" + side); model.addForce(sp_)
            if FTR:                                                         # 11/12: punti della molla come Station, per inseguire la forza misurata = k × (punto pedivella − punto piede)
                for nome_, fr_, pt_ in ((f"st_molla1_{side}", crank, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z)),
                                        (f"st_molla2_{side}", corpo_p, punto_p)):
                    stn_ = osim.Station(fr_, pt_); stn_.setName(nome_); model.addModelComponent(stn_)
            continue
        pcn = osim.PointConstraint(crank, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z), model.getBodySet().get("calcn_" + side), osim.Vec3(*G["aggancio_calcagno_m"][side]))
        pcn.setName("piede_pedale_" + side); model.addConstraint(pcn)
    if FRENO_MISURATO:                                                      # coppia misurata dei pedali (media dei 3,5 giri per posizione della pedivella), come Park 2022
        fi_ = np.mod(sgn * (th[w] - th0), 2 * np.pi); nb = 72; kb = np.minimum((fi_ / (2 * np.pi) * nb).astype(int), nb - 1)
        tqb = np.array([TQ[w][kb == i].mean() for i in range(nb)]); fc = (np.arange(nb) + 0.5) * 2 * np.pi / nb
        fz = osim.SimmSpline()
        for tt_ in np.linspace(-0.1, TG + 0.1, 121): fz.addPoint(float(tt_), float(-sgn * np.interp(np.mod(2 * np.pi * tt_ / TG, 2 * np.pi), fc, tqb, period=2 * np.pi)))
        fr = osim.PrescribedForce("freno", crank); fr.setForceIsInGlobalFrame(True); fr.setTorqueFunctions(osim.Constant(0), osim.Constant(0), fz); model.addForce(fr)
    else:
        fr = osim.ExpressionBasedCoordinateForce("pedivella_angolo", f"{-sgn * TB}"); fr.setName("freno"); model.addForce(fr)
    for c, of in (("hip_flexion", 0.1), ("hip_adduction", 0.1), ("hip_rotation", 10), ("knee_angle", 0.1), ("ankle_angle", 0.1)):
        for side in ("r", "l"):
            a = osim.CoordinateActuator(); a.setName(f"riserva_{c}_{side}"); a.setCoordinate(model.updCoordinateSet().get(f"{c}_{side}")); a.setOptimalForce(of); model.addForce(a)
    for c in (() if SOST_VINCOLO else ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz")):   # sostegno del bacino (sella e busto, assenti nel modello):
        a = osim.CoordinateActuator(); a.setName(f"sostegno_{c}"); a.setCoordinate(model.updCoordinateSet().get(c)); a.setOptimalForce(100)    # come Clancy 2023: 6 attuatori sul bacino
        a.setMinControl(-10); a.setMaxControl(10); model.addForce(a)                                                                          # fino a ~1 peso corporeo, dentro lo sforzo
    # bacino: movimento misurato imposto. Va impostato DOPO aver aggiunto pedivella, vincoli e forze: aggiungendo componenti OpenSim
    # ricostruisce le coordinate e l'impostazione fatta prima si perde (errore trovato il 6/12: il bacino era libero e senza forze)
    gp = model.updJointSet().get("ground_pelvis")
    for i in range(gp.numCoordinates()):
        co = gp.upd_coordinates(i); c = co.getName()
        y = Q[ww, lab.index(c)]; y = np.radians(y) if ROT(c) else y; cf = armonici(2 * np.pi * (tq[ww] - t1) / TG, y, 3)
        ts = np.linspace(-0.1, TG + 0.1, 121); sp = osim.SimmSpline()
        for a_, b_ in zip(ts, valuta_arm(cf, 2 * np.pi * ts / TG)): sp.addPoint(float(a_), float(b_))
        co.setPrescribedFunction(osim.Constant(float(np.mean(y))) if BACINO_FERMO else sp); co.setDefaultIsPrescribed(True)
    model.finalizeConnections(); model.printToXML("pred_modello.osim")
    txt = open("pred_modello.osim", encoding="utf-8").read()                # controllo sul file salvato: il bacino deve risultare imposto
    for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
        i = txt.index(f'<Coordinate name="{c}">'); blk = txt[i:txt.index("</Coordinate>", i)]
        if "<prescribed>true</prescribed>" not in blk or ("<Constant" if BACINO_FERMO else "<SimmSpline") not in blk: sys.exit(f"ERRORE: nel modello salvato {c} non è imposto")
    return osim.Model("pred_modello.osim")
def riferimento(model, n=101):
    """movimento misurato reso periodico: ogni angolo delle gambe come 6 armonici della posizione della pedivella (3,5 giri misurati);
    pedivella a velocità costante (la velocità misurata ha un picco una volta per giro: artefatto, vedi A7)"""
    cs = model.getCoordinateSet(); tr = np.linspace(0, TG, n); fr_ = 2 * np.pi * tr / TG; cols, V = [], []
    for c in lab:
        if c.startswith(("pelvis", "subtalar", "mtp")) or not cs.contains(c): continue
        src = c.replace("_beta", "") if c.endswith("_beta") else c          # rotula = ginocchio in radianti (accoppiamento; errore del 2/12)
        y = np.radians(Q[ww, lab.index(src)]); cols.append(cs.get(c).getAbsolutePathString() + "/value"); V.append(valuta_arm(armonici(fase_q, y, 6), fr_))
    cols.append("/jointset/pedivella_perno/pedivella_angolo/value"); V.append(th0 + sgn * fr_)
    T = osim.TimeSeriesTable(); lv = osim.StdVectorString()
    for c in cols: lv.append(c)
    T.setColumnLabels(lv); V = np.array(V)
    for k, t in enumerate(tr): T.appendRow(float(t), osim.RowVector(list(V[:, k])))
    T.addTableMetaDataString("inDegrees", "no"); osim.STOFileAdapter.write(T, "riferimento.sto"); return T
def problema(model, fase, N, partenza=None, maxit=None):
    """fase 'inseguimento' (MocoTrack sul riferimento + sforzo) o 'predittivo' (solo il criterio); un giro, stati periodici"""
    CK = "/jointset/pedivella_perno/pedivella_angolo"
    if fase["tipo"] == "inseguimento":
        tr = osim.MocoTrack(); tr.setName(fase["nome"]); tr.setModel(osim.ModelProcessor(model)); tr.setStatesReference(osim.TableProcessor("riferimento.sto"))
        tr.set_states_global_tracking_weight(fase.get("peso_inseguimento", 10)); tr.set_allow_unused_references(True); tr.set_track_reference_position_derivatives(True)
        tr.set_control_effort_weight(cfg["criterio"].get("sforzo", 1.0)); tr.set_initial_time(0); tr.set_final_time(TG); tr.set_mesh_interval(TG / N)
        st = tr.initialize(); pr = st.updProblem(); ce = osim.MocoControlGoal.safeDownCast(pr.updGoal("control_effort"))
    else:
        st = osim.MocoStudy(); st.setName(fase["nome"]); pr = st.updProblem(); pr.setModelAsCopy(model); pr.setTimeBounds(0, TG)
        eff = osim.MocoControlGoal("sforzo", cfg["criterio"].get("sforzo", 1.0)); pr.addGoal(eff)
    g_eff = ce if fase["tipo"] == "inseguimento" else osim.MocoControlGoal.safeDownCast(pr.updGoal("sforzo"))                # sella e busto non sono muscoli delle gambe (errore del 6/12: con peso pieno Moco
    if int(cfg["criterio"].get("esponente", 2)) != 2: g_eff.setExponent(int(cfg["criterio"]["esponente"]))   # 8/12: Park 2022 usa le attivazioni al cubo
    ws = 0.0 if SOST_VINCOLO else float(cfg["criterio"].get("sostegno_bacino", 1.0))              # toglieva il peso dalla sella e lo metteva sui pedali, glutei al 100%)
    for c in (() if SOST_VINCOLO else ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz")): g_eff.setWeightForControl(f"/forceset/sostegno_{c}", ws)
    pr.setStateInfo(CK + "/value", [th0 - 3 * np.pi, th0 + 3 * np.pi], th0, th0 + sgn * 2 * np.pi)
    om0 = sgn * 2 * np.pi / TG; pr.setStateInfoPattern("/jointset/.*/speed", [-50, 50]); pr.setStateInfo(CK + "/speed", sorted([om0 * 0.7, om0 * 1.3]))
    if TOLL:                                                                # 15/12 (R39): tacchetta entro ±TOLL, ferma nel giro; il suo attuatore non costa
        for sd_ in ("r", "l"):
            for ax_ in ("x", "z"):
                pth_ = f"/jointset/tacchetta_{ax_}_{sd_}/tacchetta_{ax_}_{sd_}"; pr.setStateInfo(pth_ + "/value", [-TOLL, TOLL]); pr.setStateInfo(pth_ + "/speed", [0, 0])
                g_eff.setWeightForControl(f"/forceset/tieni_tacchetta_{ax_}_{sd_}", 0.0)
    per = osim.MocoPeriodicityGoal("periodico"); pr.addGoal(per); SV = model.getStateVariableNames()
    for sn in [SV.get(i) for i in range(SV.getSize())]:                     # periodicità su tutti gli stati tranne bacino (imposto) e angolo della pedivella (+360°).
        if "pelvis" not in sn and sn != CK + "/value": per.addStatePair(osim.MocoPeriodicityGoalPair(sn))   # 7/12: provata solo sulle grandezze indipendenti
                                                                            # (togliendo le condizioni doppie): PEGGIO (iter. 53: violazione 18,8 contro 0,2), quindi rimessa
    if FTR and MOLLA:   # 11/12: inseguimento delle forze misurate ai pedali di P06 (sul piede), media per posizione della pedivella a passi di 5°, come PARK_e
        tg_ = np.linspace(0, TG, 181); fg_ = np.mod(2 * np.pi * tg_ / TG, 2 * np.pi); fa_ = np.mod(sgn * (th[w] - th0), 2 * np.pi); b_ = (fa_ // np.radians(5)).astype(int)
        cen_ = (np.arange(72) + 0.5) * np.radians(5)
        for side, sd in (("r", "right"), ("l", "left")):
            p1_ = model.getComponent(f"/componentset/st_molla1_{side}").getAbsolutePathString(); p2_ = model.getComponent(f"/componentset/st_molla2_{side}").getAbsolutePathString()
            for idx, c_ in ((0, "x"), (1, "y")):
                med_ = np.array([F[sd][w, idx][b_ == k].mean() for k in range(72)])
                y_ = np.interp(fg_, cen_, med_, period=2 * np.pi) / MOLLA     # forza della molla sul piede = MOLLA × (p1 − p2) = forza misurata del pedale sul piede
                fn_ = osim.PiecewiseLinearFunction()
                for ti, yi in zip(tg_, y_): fn_.addPoint(float(ti), float(yi))
                sdv = float(FTR["DS_N"][c_])
                g = osim.MocoOutputTrackingGoal(f"forza_{c_}_{side}", float(FTR["peso_per_DS2"]) * (MOLLA / sdv) ** 2)
                g.setOutputPath(p1_ + "|location"); g.setSecondOutputPath(p2_ + "|location"); g.setOperation("subtraction"); g.setOutputIndex(idx)
                g.setTrackingFunction(fn_); g.setExponent(2); pr.addGoal(g)
    wg = float(cfg["criterio"].get("ginocchio", 0))
    if wg:                                                                  # J2 di Clancy 2023: forza di compressione tibiofemorale al quadrato, due ginocchia
        for side in ("r", "l"):
            g = osim.MocoJointReactionGoal("tibiofemorale_" + side); g.setWeight(wg); g.setJointPath(f"/jointset/walker_knee_{side}"); g.setLoadsFrame("child")
            g.setExpressedInFramePath(f"/bodyset/tibia_{side}"); v_ = osim.StdVectorString(); v_.append("force-y"); g.setReactionMeasures(v_); pr.addGoal(g)
    so = osim.MocoCasADiSolver.safeDownCast(st.updSolver()); so.resetProblem(pr); so.set_num_mesh_intervals(N); so.set_transcription_scheme("hermite-simpson")
    wd = float(cfg["criterio"].get("derivate_tendini", 0))
    if wd and ELASTICI: so.set_minimize_implicit_auxiliary_derivatives(True); so.set_implicit_auxiliary_derivatives_weight(wd)   # Clancy J2: 1e-5 (riga 134 del suo script)
    so.set_multibody_dynamics_mode("implicit"); so.set_enforce_constraint_derivatives(True)
    so.set_optim_convergence_tolerance(1e-3); so.set_optim_constraint_tolerance(1e-3); so.set_optim_max_iterations(fase["iterazioni_max"] if maxit is None else maxit)
    if cfg.get("hessiana"): so.set_optim_hessian_approximation(cfg["hessiana"])   # 16/12 (R42): "exact" = Moco/CasADi calcolano le derivate seconde (predefinita "limited-memory", stimata)
    if partenza: so.setGuessFile(partenza)
    else: so.setGuess(partenza_misurata(model, so))
    return st, so
def partenza_fase(f):
    """12/12 (P06_forze_b): il pre-controllo prova la stessa partenza del lancio; se la prima fase dichiara un file di partenza, si usa quello (prima si provava sempre la partenza statica)"""
    if not f.get("partenza"): return None
    p = f"{f['partenza']}.sto"
    if not os.path.exists(p): sys.exit(f"manca la partenza {p}")
    return p
def partenza_misurata(model, so):
    """angoli e velocità dal riferimento lisciato (pedivella a velocità costante) + attivazioni MocoInverse di Clancy per posizione della pedivella"""
    gs = so.createGuess("bounds"); nt = gs.getNumTimes(); tg = np.linspace(0, TG, nt); gs.setTime(osim.Vector(list(tg)))
    rc, RD = leggi_sto("riferimento.sto")
    for j, c in enumerate(rc[1:], 1):
        v = np.interp(tg, RD[:, 0], RD[:, j]); gs.setState(c, osim.Vector(list(v))); gs.setState(c.replace("/value", "/speed"), osim.Vector(list(np.gradient(v, tg))))
    ac, A = leggi_sto(MOD.get("partenza_file", f"{pid}_clancy_J2.sto")); wa = (A[:, 0] >= t1) & (A[:, 0] <= t2); fa = np.mod(sgn * (np.interp(A[wa, 0], tp, th) - th0), 2 * np.pi)
    o = np.argsort(fa); fg = np.mod(2 * np.pi * tg / TG, 2 * np.pi)
    for j, c in enumerate(ac):
        if c.endswith("/activation"):
            a = np.clip(np.interp(fg, fa[o], A[wa, j][o], period=2 * np.pi), 0.01, 1)
            gs.setState(c, osim.Vector(list(a))); gs.setControl(c.replace("/activation", ""), osim.Vector(list(a)))
    SNg = gs.getStateNames(); SNg = set(SNg[i] for i in range(len(SNg))); CNg = gs.getControlNames(); CNg = set(CNg[i] for i in range(len(CNg)))
    for j, c in enumerate(ac):                                              # sostegno del bacino = riserve del bacino della soluzione di Clancy (stessa forza ottimale 100)
        if c.startswith("/forceset/reserve_jointset_pelvis_"):
            nm = c.replace("/forceset/reserve_jointset_", "/forceset/sostegno_")
            if nm in CNg: gs.setControl(nm, osim.Vector(list(np.interp(fg, fa[o], A[wa, j][o], period=2 * np.pi))))   # stessa forza ottimale (100)
    if SOST_VINCOLO:                                                        # 7/12: sostegno = forza del vincolo del bacino imposto; partenza = riserve del bacino di Clancy
        MB = gs.getMultiplierNames(); MB = moltiplicatori_bacino([MB[i] for i in range(len(MB))])   # segno −1 come i pedali (forza = −λ; prova 7/12: λ verticale −118 = sostegno verso l'alto)
        for j, c in enumerate(ac):
            if c.startswith("/forceset/reserve_jointset_pelvis_") and c.split("_jointset_")[1] in MB:
                gs.setMultiplier(MB[c.split("_jointset_")[1]], osim.Vector(list(-100 * np.interp(fg, fa[o], A[wa, j][o], period=2 * np.pi))))
    for j, c in enumerate(ac):                                              # tendini elastici: forza del tendine dalla soluzione inversa di Clancy (stessi 23 muscoli)
        if c.endswith("/normalized_tendon_force") and c in SNg:
            v = np.interp(fg, fa[o], A[wa, j][o], period=2 * np.pi); gs.setState(c, osim.Vector(list(v)))
            dc = c.replace("/normalized_tendon_force", "/implicitderiv_normalized_tendon_force")   # è una "derivata" della traiettoria, non un controllo
            DNg = gs.getDerivativeNames(); DNg = set(DNg[i] for i in range(len(DNg)))
            if dc in DNg: gs.setDerivative(dc, osim.Vector(list(np.gradient(v, tg))))
            elif dc in CNg: gs.setControl(dc, osim.Vector(list(np.gradient(v, tg))))
    # bacino: valori e velocità dal movimento imposto (altrimenti la partenza li mette a metà dei limiti, es. altezza 0 invece di 1,29 m)
    for c in (() if os.environ.get("NO_PELV") else ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz")):
        y = Q[ww, lab.index(c)]; y = np.radians(y) if ROT(c) else y; v = valuta_arm(armonici(2 * np.pi * (tq[ww] - t1) / TG, y, 3), 2 * np.pi * tg / TG)
        pth = f"/jointset/ground_pelvis/{c}"; gs.setState(pth + "/value", osim.Vector(list(v))); gs.setState(pth + "/speed", osim.Vector(list(np.gradient(v, tg))))
    # accelerazioni (incognite del modo implicito) dalle velocità della partenza
    DN = gs.getDerivativeNames()
    for nm in ([] if os.environ.get("NO_ACC") else [DN[i] for i in range(len(DN)) if DN[i].endswith("/accel")]):
        sp_ = gs.getState(nm.replace("/accel", "/speed")).to_numpy() if hasattr(gs.getState(nm.replace("/accel", "/speed")), "to_numpy") else np.array([gs.getState(nm.replace("/accel", "/speed")).get(i) for i in range(nt)])
        gs.setDerivative(nm, osim.Vector(list(np.gradient(sp_, tg))))
    # forze piede–pedale (moltiplicatori dei vincoli di punto) dalle forze misurate: segno scelto con il controllo (variabile SEGNO_LAMBDA)
    sl = float(os.environ.get("SEGNO_LAMBDA", "-1"))                        # −1: provato il 6/12 (violazione 891 → 76; con +1 839, senza 449)
    if sl:
        MN = gs.getMultiplierNames(); MN = [MN[i] for i in range(len(MN))]; pts = sorted({n.rsplit("_p", 1)[0] for n in MN if n.endswith("_p2")})
        fm = np.mod(sgn * (tp[w] - tp[w][0]) * 0 + sgn * (th[w] - th0), 2 * np.pi); o = np.argsort(fm)
        for cid, sd in zip(pts, ("right", "left")):
            for a in range(3):
                fv = np.interp(np.mod(2 * np.pi * tg / TG, 2 * np.pi), fm[o], F[sd][w, a][o], period=2 * np.pi)
                gs.setMultiplier(f"{cid}_p{a}", osim.Vector(list(sl * fv)))
    CN = gs.getControlNames()
    for nm in [CN[i] for i in range(len(CN))] if not hasattr(CN, "getSize") else [CN.get(i) for i in range(CN.getSize())]:
        if "riserva" in nm: gs.setControl(nm, osim.Vector([0.0] * nt))
    return gs
def diagnosi(model, gs):
    """quanto la partenza viola ogni gruppo di equazioni, calcolato con OpenSim nodo per nodo (senza Moco):
    coordinate imposte (bacino), rotula = ginocchio, piede sul pedale (posizione e velocità), e dinamica: forza o coppia che mancherebbe a ogni
    coordinata con le forze dei muscoli, del sostegno del bacino e dei pedali (misurate) della partenza (dinamica inversa)"""
    s = model.initSystem(); cs = model.getCoordinateSet(); SN = gs.getStateNames(); SN = [SN[i] for i in range(len(SN))]
    DN = gs.getDerivativeNames(); DN = [DN[i] for i in range(len(DN))]; tg = gs.getTime().to_numpy(); nt = len(tg)
    val = {n: gs.getState(n).to_numpy() for n in SN}; acc = {n: gs.getDerivative(n).to_numpy() for n in DN}
    _o = model.getCoordinateNamesInMultibodyTreeOrder(); ordine = [_o.getElt(i) if hasattr(_o, 'getElt') else _o.get(i) for i in range(_o.size())]; PATH = {cs.get(i).getName(): cs.get(i).getAbsolutePathString() for i in range(cs.getSize())}
    ids = osim.InverseDynamicsSolver(model); out = {}
    CN_ = gs.getControlNames(); sost = {CN_[i]: gs.getControl(CN_[i]).to_numpy() for i in range(len(CN_)) if "sostegno_" in CN_[i]}
    fm = np.mod(sgn * (th[w] - th0), 2 * np.pi); om_ = np.argsort(fm)    # forze misurate dei pedali SUL piede, per posizione della pedivella
    Fp = {sd: np.c_[[np.interp(np.mod(2 * np.pi * tg / TG, 2 * np.pi), fm[om_], F[sd][w, a][om_], period=2 * np.pi) for a in range(3)]].T for sd in ("right", "left")}
    def tieni(gruppo, nome, v, unita):
        k = (gruppo, nome); out[k] = (max(out.get(k, (0, unita))[0], abs(float(v))), unita)
    for k in range(nt):
        s.setTime(float(tg[k]))
        for n in SN: model.setStateVariableValue(s, n, float(val[n][k]))
        model.realizeVelocity(s)
        for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
            co = cs.get(c); tieni("bacino imposto", c, co.getValue(s) - co.getPrescribedFunction().calcValue(osim.Vector(1, float(tg[k]))), "rad o m")
        for sd in ("r", "l"): tieni("rotula", f"rotula {sd} − ginocchio", cs.get(f"knee_angle_{sd}_beta").getValue(s) - cs.get(f"knee_angle_{sd}").getValue(s), "rad")
        for side, ang, z in (("r", 0.0, zr), ("l", np.pi, zl)):
            cal = model.getBodySet().get("calcn_" + side); pv = model.getBodySet().get("pedivella"); a_ = osim.Vec3(*G["aggancio_calcagno_m"][side]); b2 = osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z)
            pa, pb = cal.findStationLocationInGround(s, a_), pv.findStationLocationInGround(s, b2)
            va, vb = cal.findStationVelocityInGround(s, a_), pv.findStationVelocityInGround(s, b2)
            tieni("piede sul pedale", f"posizione {side}", np.linalg.norm([pa.get(i) - pb.get(i) for i in range(3)]), "m")
            tieni("piede sul pedale", f"velocità {side}", np.linalg.norm([va.get(i) - vb.get(i) for i in range(3)]), "m/s")
        ud = osim.Vector(len(ordine), 0.0)
        for i, c in enumerate(ordine):
            nm = PATH[c] + "/accel"
            if nm in acc: ud.set(i, float(acc[nm][k]))
        model.realizeDynamics(s); tau = ids.solve(s, ud)
        # forze generalizzate delle forze misurate ai pedali (lavoro virtuale, differenze finite): sul piede +F, sulla pedivella −F
        Qp = np.zeros(len(ordine)); q0 = {c: cs.get(c).getValue(s) for c in ordine}; eps = 1e-6
        def punti():
            model.realizePosition(s); r_ = []
            for side, ang, z in (("r", 0.0, zr), ("l", np.pi, zl)):
                pa = model.getBodySet().get("calcn_" + side).findStationLocationInGround(s, osim.Vec3(*G["aggancio_calcagno_m"][side]))
                pb = model.getBodySet().get("pedivella").findStationLocationInGround(s, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z))
                r_.append((np.array([pa.get(i) for i in range(3)]), np.array([pb.get(i) for i in range(3)])))
            return r_
        for i, c in enumerate(ordine):
            if MOLLA: break                                                 # 17/12: con l'aggancio a molla le forze ai pedali sono già forze del modello (le conta ids.solve);
                                                                            # sottrarre anche le misurate le contava due volte (falso residuo di ~96 N·m all'anca da R38 a R43)
            cs.get(c).setValue(s, q0[c] + eps, False); P1 = punti(); cs.get(c).setValue(s, q0[c] - eps, False); P2 = punti(); cs.get(c).setValue(s, q0[c], False)
            for (a1, b1), (a2, b2_), sd in zip(P1, P2, ("right", "left")):
                Qp[i] += Fp[sd][k] @ ((a1 - a2) / (2 * eps)) - Fp[sd][k] @ ((b1 - b2_) / (2 * eps))
        for c in ordine: cs.get(c).setValue(s, q0[c], False)
        model.realizeDynamics(s)
        for sd in ("r", "l"):                                               # 17/12: il vincolo rotula = ginocchio dà coppie uguali e opposte (moltiplicatore, che ids.solve non
            ik, ib = ordine.index(f"knee_angle_{sd}"), ordine.index(f"knee_angle_{sd}_beta")   # conta): il residuo vero è la somma, la rotula non si conta a parte
            tau.set(ik, tau.get(ik) + tau.get(ib)); tau.set(ib, 0.0)
        for i, c in enumerate(ordine):
            tau.set(i, tau.get(i) - Qp[i])                                  # parte data dalle forze misurate ai pedali
            if c.startswith("pelvis") and f"/forceset/sostegno_{c}" in sost: tau.set(i, tau.get(i) - sost[f"/forceset/sostegno_{c}"][k] * 100)   # forza data dal sostegno della partenza
            if SOST_VINCOLO and c.startswith("pelvis"): continue                     # lo regge la forza del vincolo, che la partenza non ha
            g = "dinamica del bacino (la dà il movimento imposto)" if c.startswith("pelvis") else "dinamica (forza o coppia mancante)"
            tieni(g, c, tau.get(i), "N o N·m")
    righe = [{"gruppo": g, "nome": n, "max": v, "unita": u} for (g, n), (v, u) in out.items()]
    return sorted(righe, key=lambda r: -r["max"])
# Sorveglianza del registro durante una fase: test/moco_guardiano.py, in un processo separato (7/12: il thread qui dentro restava
# bloccato da Moco per tutta la fase e non è mai intervenuto).
# Sostegno del bacino (7/12): con "vincolo" il bacino è retto SOLO dalla forza del suo movimento imposto (vincolo di Simbody, gratuita),
# senza i 6 attuatori. Con entrambi il sostegno era ridondante: la stessa forza poteva venire dall'uno o dall'altro, Moco vagava tra
# soluzioni equivalenti (6/12: inclinazione retta dal vincolo, 79 N·m; 7/12: dagli attuatori) e non convergeva (errore duale 2,6e4).
def moltiplicatori_bacino(MN):
    """nomi dei moltiplicatori dei 6 vincoli del bacino imposto: i vincoli a un'equazione con i numeri più bassi, nell'ordine delle coordinate"""
    import re as _re
    num = lambda n: int(_re.match(r"lambda_cid(\d+)_p", n).group(1))
    uno = sorted({num(n) for n in MN if _re.match(r"lambda_cid\d+_p0$", n) and ("lambda_cid%d_p1" % num(n)) not in MN})
    return dict(zip(("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"), [f"lambda_cid{i}_p0" for i in uno[:6]]))
# 7/12 (Jean): il carico sulla sella non è fisso, è una reazione che cambia fase per fase con la spinta sui pedali; la sella può solo spingere
def spinta_molle(pv):
    """con l'aggancio a molla (8/12): spinta verticale dei due piedi sui pedali a ogni nodo (N, positiva verso il basso) = forza della molla sul piede, verso l'alto"""
    mm = osim.Model("pred_modello.osim"); ss = mm.initSystem(); tab_ = pv.exportToStatesTable(); lab_ = list(tab_.getColumnLabels()); up = G["asse"]["su"]; out = []
    for i in range(tab_.getNumRows()):
        row = tab_.getRowAtIndex(i)
        for j, n in enumerate(lab_):
            try: mm.setStateVariableValue(ss, n, float(row[j]))
            except Exception: pass
        mm.realizePosition(ss); tot = 0.0
        for side in ("r", "l"):
            sp = osim.PointToPointSpring.safeDownCast(mm.getForceSet().get("piede_pedale_" + side))
            p1 = sp.getBody1().findStationLocationInGround(ss, sp.get_point1()); p2 = sp.getBody2().findStationLocationInGround(ss, sp.get_point2())
            tot += sp.getStiffness() * (p1.get(up) - p2.get(up))
        out.append(tot)
    return np.array(out)
def seduto_per_fase(pv):
    MN = pv.getMultiplierNames(); MN = [MN[i] for i in range(len(MN))]; up = G["asse"]["su"]; pts = sorted({n.rsplit("_p", 1)[0] for n in MN if n.endswith("_p2")})
    _ac, _A = leggi_sto(f"{pid}_clancy_J2.sto"); _wa = (_A[:, 0] >= t1) & (_A[:, 0] <= t2)
    def per_fase_(ang, y, nb=24):
        f_ = np.mod(sgn * (ang - th0), 2 * np.pi); k_ = np.minimum((f_ / (2 * np.pi) * nb).astype(int), nb - 1)
        return np.array([y[k_ == i].mean() if np.any(k_ == i) else np.nan for i in range(nb)])
    ang_m = pv.getState("/jointset/pedivella_perno/pedivella_angolo/value").to_numpy()
    sella_m = (-pv.getMultiplier(moltiplicatori_bacino(MN)["pelvis_ty"]).to_numpy()) if SOST_VINCOLO else pv.getControl("/forceset/sostegno_pelvis_ty").to_numpy() * 100
    ped_m = spinta_molle(pv) if MOLLA else -sum(pv.getMultiplier(f"{c}_p{up}").to_numpy() for c in pts)
    sm, sc_ = per_fase_(ang_m, sella_m), per_fase_(np.interp(_A[_wa, 0], tp, th), _A[_wa, _ac.index("/forceset/reserve_jointset_pelvis_ty")] * 100)
    pm, pmis = per_fase_(ang_m, ped_m), per_fase_(th[w], F["right"][w, up] + F["left"][w, up])
    ok_ = ~np.isnan(sm) & ~np.isnan(sc_) & ~np.isnan(pm) & ~np.isnan(pmis)
    return {"sella_r_con_Clancy": round(float(np.corrcoef(sm[ok_], sc_[ok_])[0, 1]), 3), "sella_RMS_N": round(float(np.sqrt(np.mean((sm[ok_] - sc_[ok_]) ** 2))), 1),
                              "pedali_r_con_misurato": round(float(np.corrcoef(pm[ok_], np.abs(pmis[ok_]))[0, 1]), 3), "pedali_RMS_N": round(float(np.sqrt(np.mean((pm[ok_] - np.abs(pmis[ok_])) ** 2))), 1),
                              "sella_minima_N": round(float(np.nanmin(sella_m)), 1), "sella_per_fase_N": [round(float(x), 1) for x in sm], "sella_clancy_per_fase_N": [round(float(x), 1) for x in sc_]}
NPROVA = 60                                                                 # iterazioni della prova breve nei controlli (Moco deve avanzare)
def violazione_da_log(f):
    """dal registro di Ipopt: violazione dei vincoli (inf_pr) alla prima e all'ultima iterazione, numero di iterazioni"""
    import re; RX = re.compile(r"^\s*(\d+)r?\s+([-+]?\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+([-+]?\d+\.\d)\s")   # riga di iterazione di Ipopt: iter, obiettivo, inf_pr, inf_du, lg(mu)
    righe = []                                                              # (errore del 6/12: il lettore largo prendeva righe di altre tabelle)
    for l in open(f, encoding="utf-8", errors="ignore"):
        m_ = RX.match(l)
        if m_: righe.append([m_.group(1), m_.group(2), m_.group(3)])
    return (float(righe[0][2]), float(righe[-1][2]), len(righe)) if righe else (None, None, 0)
# ---------------------------------------------------------------------------------------------------------------------------------
if cmd == "sella":                                                          # voce 7 su una soluzione salvata (es. prova.sto)
    r_ = seduto_per_fase(osim.MocoTrajectory(sys.argv[3] if len(sys.argv) > 3 else "prova.sto")); print(json.dumps(r_, ensure_ascii=False)); sys.exit(0)
def forze_contro_misurate(sto_):                                            # 12/12 (P06_forze_b): forze ai pedali (molla) di una soluzione contro le misurate, per componente
    pv = osim.MocoTrajectory(sto_); mm = osim.Model("pred_modello.osim"); ss = mm.initSystem()
    tab_ = pv.exportToStatesTable(); lab_ = list(tab_.getColumnLabels()); Fm = {"r": [], "l": []}
    for i in range(tab_.getNumRows()):
        row = tab_.getRowAtIndex(i)
        for j, n in enumerate(lab_):
            try: mm.setStateVariableValue(ss, n, float(row[j]))
            except Exception: pass
        mm.realizePosition(ss)
        for side in ("r", "l"):
            sp = osim.PointToPointSpring.safeDownCast(mm.getForceSet().get("piede_pedale_" + side))
            p1 = sp.getBody1().findStationLocationInGround(ss, sp.get_point1()); p2 = sp.getBody2().findStationLocationInGround(ss, sp.get_point2())
            Fm[side].append([sp.getStiffness() * (p1.get(k) - p2.get(k)) for k in range(3)])   # forza della molla sul piede = forza del pedale sul piede
            Fm[side + "_tq"] = Fm.get(side + "_tq", []) + [-((p1.get(0) - C[0]) * Fm[side][-1][1] - (p1.get(1) - C[1]) * Fm[side][-1][0])]   # coppia sulla pedivella (forza sul pedale = −forza sul piede)
    ang_m = pv.getState("/jointset/pedivella_perno/pedivella_angolo/value").to_numpy()
    def per_fase_(ang, y, nb=24):
        f_ = np.mod(sgn * (ang - th0), 2 * np.pi); k_ = np.minimum((f_ / (2 * np.pi) * nb).astype(int), nb - 1)
        return np.array([y[k_ == i].mean() if np.any(k_ == i) else np.nan for i in range(nb)])
    out = {}
    for side, sd in (("r", "right"), ("l", "left")):
        A_ = np.array(Fm[side])
        for idx, c_ in ((0, "x"), (1, "y"), (2, "z")):                    # 16/12: anche z (laterale), non inseguita
            a_, b_ = per_fase_(ang_m, A_[:, idx]), per_fase_(th[w], F[sd][w, idx]); ok_ = ~np.isnan(a_) & ~np.isnan(b_)
            out[f"{c_}_{side}"] = {"r": round(float(np.corrcoef(a_[ok_], b_[ok_])[0, 1]), 3), "RMS_N": round(float(np.sqrt(np.mean((a_[ok_] - b_[ok_]) ** 2))), 1),
                                   "media_modello_N": round(float(np.mean(a_[ok_])), 1), "media_misurata_N": round(float(np.mean(b_[ok_])), 1)}
    tqm_ = sgn * (np.array(Fm["r_tq"]) + np.array(Fm["l_tq"])); a_, b_ = per_fase_(ang_m, tqm_), per_fase_(th[w], TQ[w]); ok_ = ~np.isnan(a_) & ~np.isnan(b_)
    for sd in ("right", "left"):                                            # 16/12: coppie misurate al pedale (l'aggancio a molla, un punto, non le trasmette)
        out[f"coppie_misurate_{sd}_Nm"] = {a: {"media": round(float(np.mean(ped[w, pk[f"{sd}_torque_{a}"]])), 2), "RMS": round(float(np.sqrt(np.mean(ped[w, pk[f"{sd}_torque_{a}"]] ** 2))), 2)} for a in "xyz"}
    out["coppia_pedivella"] = {"r": round(float(np.corrcoef(a_[ok_], b_[ok_])[0, 1]), 3), "media_modello_Nm": round(float(np.mean(a_[ok_])), 2), "media_misurata_Nm": round(float(np.mean(b_[ok_])), 2),
                               "nota": "con il freno misurato e la pedivella leggera la coppia è imposta (= misurata): non è una verifica; V2 di moco_pred_analisi (I=10, freno costante) non vale qui"}
    return out
if cmd == "forze":
    if not MOLLA: sys.exit("solo con l'aggancio a molla")
    out = forze_contro_misurate(sys.argv[3] if len(sys.argv) > 3 else "grossa.sto")
    print(json.dumps(out, ensure_ascii=False)); sys.exit(0)
if cmd == "chiudi":                                                         # 7/12: movimento misurato reso COERENTE con la pedivella. Nel misurato il punto d'aggancio del
    # piede sta 10–28 mm dal pedale (marker, scala del modello, cinematica inversa): in MocoInverse di Clancy non contava (forze applicate al piede),
    # con l'anello chiuso sì (passo 2: riserve fino a 118 N·m, pedali a ±1000 N). Per ogni istante si cambiano flessione e adduzione dell'anca,
    # ginocchio e caviglia DEL MINIMO (passo di norma minima, Gauss-Newton) perché l'aggancio stia sul pedale alla posizione misurata della pedivella;
    # bacino e rotazione dell'anca restano misurati. Uscita: {pid}_q_chiuso.sto (stesso formato del file di Clancy, gradi; rotula = ginocchio in radianti).
    model = osim.Model(f"{pid}_modello.osim"); s_ = model.initSystem(); cs_ = model.getCoordinateSet()
    rot_ = {c: cs_.get(c).getMotionType() == 1 for c in lab if cs_.contains(c)}
    def mettiq(row):
        for sd_ in ("r", "l"): row[lab.index(f"knee_angle_{sd_}_beta")] = np.radians(row[lab.index(f"knee_angle_{sd_}")])
        for j, c in enumerate(lab):
            if cs_.contains(c): cs_.get(c).setValue(s_, np.radians(row[j]) if rot_[c] else row[j], False)
        model.realizePosition(s_)
    def piede(side):
        g = model.getBodySet().get("calcn_" + side).findStationLocationInGround(s_, osim.Vec3(*G["aggancio_calcagno_m"][side])); return np.array([g.get(0), g.get(1), g.get(2)])
    Qc = Q.copy(); kk = np.where((tq >= t1 - 0.05) & (tq <= t2 + 0.05))[0]; prima, dopo, dq = [], [], []
    for k in kk:
        ang = float(np.interp(tq[k], tp, th)); row = Qc[k].copy(); mettiq(row)
        for side, a0, z in (("r", 0.0, zr), ("l", np.pi, zl)):
            tgt = np.array([C[0] + Rm * np.cos(ang + a0), C[1] + Rm * np.sin(ang + a0), z]); prima.append(np.linalg.norm(piede(side) - tgt) * 1000)
            var = [lab.index(f"{c}_{side}") for c in ("hip_flexion", "hip_adduction", "knee_angle", "ankle_angle") + (("hip_rotation",) if BACINO_FERMO else ())]; v0 = row[var].copy(); v = v0.copy()
            def res(vv):
                r2 = row.copy(); r2[var] = vv; mettiq(r2); return (piede(side) - tgt) * 1000          # mm
            for it in range(15):
                r0 = res(v); J = np.array([(res(v + h) - r0) / 0.02 for h in np.eye(len(var)) * 0.02]).T
                stp = np.linalg.lstsq(J, -r0, rcond=None)[0]; v = v + np.clip(stp, -5, 5)          # norma minima: cambia gli angoli il meno possibile
                if np.linalg.norm(r0) < 0.01: break
            row[var] = v; dopo.append(np.linalg.norm(res(v))); dq.append(np.abs(v - v0))
        mettiq(row); Qc[k] = row
    dq = np.array(dq)
    tab2 = osim.TimeSeriesTable(f"{pid}_q.sto")
    for j, c in enumerate(lab):
        col = tab2.updDependentColumn(c)
        for k in kk: col[int(k)] = float(Qc[k, j])
    tab2.trim(float(tq[kk[0]]), float(tq[kk[-1]])); osim.STOFileAdapter.write(tab2, f"{pid}_q_chiuso_bacino_fermo.sto" if BACINO_FERMO else f"{pid}_q_chiuso.sto")
    nomi_dq = ("anca_flessione", "anca_adduzione", "ginocchio", "caviglia", "anca_rotazione")[:dq.shape[1]]
    rep_ = {"pedivella_mm": round(Rm * 1000, 2),
            "piede_pedale_prima_mm": {"mediana": round(float(np.median(prima)), 1), "massimo": round(float(np.max(prima)), 1)},
            "piede_pedale_dopo_mm": {"mediana": round(float(np.median(dopo)), 3), "massimo": round(float(np.max(dopo)), 3)},
            "cambio_angoli_gradi": {c: {"rms": round(float(np.sqrt(np.mean(dq[:, i] ** 2))), 3),
                                       "mediana": round(float(np.median(dq[:, i])), 2),
                                       "massimo": round(float(np.max(dq[:, i])), 2)}
                                    for i, c in enumerate(nomi_dq)}}
    json.dump(rep_, open("cinematica_chiusa_bacino_fermo.json" if BACINO_FERMO else "cinematica_chiusa.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(rep_, ensure_ascii=False), flush=True)
    sys.exit(0)
if cmd == "inverso":                                                        # PASSO 2 della costruzione per gradi (Jean 7/12): MocoInverse J2 come Clancy (movimento
    # misurato imposto, stesse riserve, stesso costo), ma SENZA le forze ai pedali imposte: piedi agganciati alla pedivella (vincoli), Moco sceglie come
    # spingere. Sulla pedivella agisce la coppia misurata istante per istante (come Park 2022, doi 10.1371/journal.pone.0264346): la componente che fa
    # girare la pedivella è data, la direzione della forza sul pedale e la ripartizione tra le gambe e la sella sono libere.
    model = modello()
    gp = model.updJointSet().get("ground_pelvis")
    for i in range(gp.numCoordinates()): gp.upd_coordinates(i).setDefaultIsPrescribed(False)   # il bacino lo impone MocoInverse con tutto il movimento
    for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
        if model.getForceSet().contains(f"sostegno_{c}"): continue
        a_ = osim.CoordinateActuator(); a_.setName(f"sostegno_{c}"); a_.setCoordinate(model.updCoordinateSet().get(c)); a_.setOptimalForce(100); model.addForce(a_)   # = riserve di Clancy
    fs_ = model.updForceSet(); fs_.remove(fs_.getIndex("freno"))
    cr = model.updBodySet().get("pedivella"); cr.setMass(0.01); cr.setInertia(osim.Inertia(1e-4, 1e-4, 1e-4))   # pedivella leggera: la coppia la dà il dato
    tt_ = tp[(tp >= t1 - 0.05) & (tp <= t2 + 0.05)][::4]; fz = osim.PiecewiseLinearFunction()
    for a2, b2 in zip(tt_, np.interp(tt_, tp, -sgn * TQ)): fz.addPoint(float(a2), float(b2))   # freno = − coppia misurata dei pedali (attorno all'asse z)
    pf = osim.PrescribedForce("freno_misurato", cr); pf.setForceIsInGlobalFrame(True); pf.setTorqueFunctions(osim.Constant(0), osim.Constant(0), fz); model.addForce(pf)
    model.finalizeConnections(); model.initSystem(); model.printToXML("inverso_modello.osim")
    L_ = open(QFILE).read().splitlines(); ih = next(j for j, l in enumerate(L_) if l.strip() == "endheader")
    head_ = [("nColumns=%d" % (int(l.split("=")[1]) + 1)) if l.startswith("nColumns=") else l for l in L_[:ih + 1]]
    rows_ = [l for l in L_[ih + 2:] if l.strip()]; tq_ = np.array([float(r.split()[0]) for r in rows_]); ang_ = np.degrees(np.interp(tq_, tp, th))
    NL = chr(10); TAB = chr(9)
    open("inverso_q.sto", "w").write(NL.join(head_ + [L_[ih + 1] + TAB + "pedivella_angolo"] + [r + TAB + "%.8f" % v for r, v in zip(rows_, ang_)]) + NL)
    inv = osim.MocoInverse(); inv.setModel(osim.ModelProcessor(model)); inv.setKinematics(osim.TableProcessor("inverso_q.sto")); inv.set_kinematics_allow_extra_columns(True)
    inv.set_initial_time(t1); inv.set_final_time(t1 + TG); inv.set_mesh_interval(0.01)   # UN giro (come il predittivo; Clancy 3,5 giri): risposta in ~1–2 h invece di ~5
    st_ = inv.initialize(); pr_ = st_.updProblem()
    for side in ("r", "l"):
        g = osim.MocoJointReactionGoal("tibiofemoral_compressive_force_" + side); g.setWeight(1e-3); g.setJointPath(f"/jointset/walker_knee_{side}"); g.setLoadsFrame("child")
        g.setExpressedInFramePath(f"/bodyset/tibia_{side}"); v_ = osim.StdVectorString(); v_.append("force-y"); g.setReactionMeasures(v_); pr_.addGoal(g)
    osim.MocoControlGoal.safeDownCast(pr_.updGoal("excitation_effort")).setWeight(2)
    so_ = osim.MocoCasADiSolver.safeDownCast(st_.updSolver()); so_.resetProblem(pr_)
    so_.set_minimize_implicit_auxiliary_derivatives(True); so_.set_implicit_auxiliary_derivatives_weight(1e-5)
    so_.set_optim_convergence_tolerance(1e-3); so_.set_optim_constraint_tolerance(1e-3)
    if len(sys.argv) > 3: so_.set_optim_max_iterations(int(sys.argv[3]))
    t0 = time.time(); print(f"inverso con le forze ai pedali libere partito alle {time.strftime('%H:%M')}", flush=True)
    sol = st_.solve(); sol.unseal(); sol.write("inverso.sto")
    print(f"inverso: {'convergito' if sol.success() else 'NON convergito'} ({sol.getStatus()}), {sol.getNumIterations()} iterazioni, obiettivo {sol.getObjective():.4f}, {(time.time() - t0) / 60:.1f} min", flush=True)
    sys.exit(0)
if cmd == "controlla" and NON_ANCORA:
    stato["controlli"] = {"voci": [{"nome": "Tipo di esperimento", "valore": cfg.get("tipo", "validazione"), "ok": False, "spiegazione": NON_ANCORA[0]}], "bloccanti": NON_ANCORA}
    salva(); sys.exit(NON_ANCORA[0])
if cmd == "controlla":
    t0 = time.time(); model = modello(); s = model.initSystem(); cs = model.getCoordinateSet(); rep = {}
    err = []
    for k in np.where(ww)[0][::25]:                                         # piedi sui pedali nella posa misurata (bacino misurato lisciato)
        s.setTime(float((tq[k] - t1) % TG))                                 # il bacino imposto segue il tempo (fase del giro)
        for j, c in enumerate(lab):
            if not cs.contains(c) or c.startswith(("subtalar", "mtp")): continue
            if c.startswith("pelvis"): v = cs.get(c).getPrescribedFunction().calcValue(osim.Vector(1, s.getTime()))   # il movimento imposto è un vincolo: si mette il suo valore
            elif c.endswith("_beta"): v = np.radians(Q[k, lab.index(c.replace("_beta", ""))])                        # rotula = ginocchio in radianti
            else: v = np.radians(Q[k, j]) if ROT(c) else Q[k, j]
            cs.get(c).setValue(s, float(v), False)
        cs.get("pedivella_angolo").setValue(s, float(np.interp(tq[k], tp, th)), False); model.realizePosition(s)
        for side, ang, z in (("r", 0.0, zr), ("l", np.pi, zl)):
            pa = model.getBodySet().get("calcn_" + side).findStationLocationInGround(s, osim.Vec3(*G["aggancio_calcagno_m"][side]))
            pb = model.getBodySet().get("pedivella").findStationLocationInGround(s, osim.Vec3(Rm * np.cos(ang), Rm * np.sin(ang), z))
            err.append(np.linalg.norm([pa.get(i) - pb.get(i) for i in range(3)]) * 1000)
    rep["piede_pedale_mm"] = {"mediana": round(float(np.median(err)), 1), "massimo": round(float(np.max(err)), 1)}
    T = riferimento(model); y0 = {c: np.radians(Q[ww, lab.index(c)]) for c in ("hip_flexion_r", "knee_angle_r", "ankle_angle_r")}
    rep["riferimento_lisciato_RMS_deg"] = {c: round(float(np.degrees(np.sqrt(np.mean((valuta_arm(armonici(fase_q, y, 6), fase_q) - y) ** 2)))), 2) for c, y in y0.items()}
    print(f"1) piedi sui pedali nella posa misurata: mediana {rep['piede_pedale_mm']['mediana']} mm, massimo {rep['piede_pedale_mm']['massimo']} mm", flush=True)
    print(f"2) riferimento periodico (6 armonici della posizione della pedivella): scarto dal misurato {rep['riferimento_lisciato_RMS_deg']} °", flush=True)
    f0 = cfg["fasi"][0]; N = f0["intervalli"]; log = "controllo_tempo.log"
    # Moco scrive il registro di Ipopt sull'uscita del processo: questa parte gira in un processo figlio che la registra
    with open(log, "w") as fh: subprocess.run([sys.executable, os.path.abspath(__file__), "_tempo", cfgf], stdout=fh, stderr=subprocess.STDOUT, cwd=OUT)
    v0, v1, nit = violazione_da_log(log); tt = json.load(open("_tempo.json"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import moco_divergenza   # 11/12 (dopo R19): la violazione da sola non basta
    div_, div_msg = moco_divergenza.diverge(moco_divergenza.righe_ipopt(log, NPROVA))
    rep["fase1"] = {"nome": f0["nome"], "intervalli": N, "violazione_iniziale": v0, "dopo_prova_breve": v1, "iterazioni_prova": NPROVA, "diverge": div_, "divergenza": div_msg,
                    "preparazione_s": tt["preparazione_s"], "s_per_iterazione": tt["s_per_iterazione"]}
    print(f"3b) segni di divergenza nella prova breve: {'SÌ' if div_ else 'no'} ({div_msg})", flush=True)
    stima = sum(tt["preparazione_s"] + tt["s_per_iterazione"] * (f["intervalli"] / N) * f["iterazioni_max"] for f in cfg["fasi"]) / 3600
    rep["stima_ore_al_massimo"] = round(stima, 1)
    print(f"3) fase '{f0['nome']}' ({N} intervalli): violazione dei vincoli della partenza {v0} → {v1} dopo {NPROVA} iterazioni", flush=True)
    print(f"4) tempo: preparazione {tt['preparazione_s']:.0f} s, {tt['s_per_iterazione']:.1f} s per iterazione → tutte le fasi al massimo delle iterazioni ≈ {stima:.1f} ore (di solito meno)", flush=True)
    st, so = problema(model, f0, N, partenza=partenza_fase(f0), maxit=0); eq = diagnosi(model, so.getGuess()); rep["equazioni"] = eq[:12]
    print("5) equazioni più violate dalla partenza:", flush=True)
    for r in eq[:12]: print(f"   {r['gruppo']:48s} {r['nome']:26s} {r['max']:.4g} {r['unita']}", flush=True)
    # voci per la pagina e blocchi (soglie dichiarate qui; il lancio è bloccato se una voce bloccante non passa)
    # seduto: dopo la prova breve la forza verticale media ai pedali e il sostegno verticale del bacino devono somigliare al misurato e a Clancy
    pv = osim.MocoTrajectory("prova.sto"); MN = pv.getMultiplierNames(); MN = [MN[i] for i in range(len(MN))]; up = G["asse"]["su"]
    pts = sorted({n.rsplit("_p", 1)[0] for n in MN if n.endswith("_p2")})
    fv_mod = abs(float(np.mean(spinta_molle(pv)))) if MOLLA else abs(sum(float(np.mean(pv.getMultiplier(f"{c}_p{up}").to_numpy())) for c in pts)); fv_mis = abs(sum(float(np.mean(F[sd][w, up])) for sd in ("right", "left")))
    sy_mod = abs(float(np.mean(pv.getMultiplier(moltiplicatori_bacino(MN)["pelvis_ty"]).to_numpy()))) if SOST_VINCOLO else float(np.mean(pv.getControl("/forceset/sostegno_pelvis_ty").to_numpy())) * 100
    _ac, _A = leggi_sto(f"{pid}_clancy_J2.sto"); _wa = (_A[:, 0] >= t1) & (_A[:, 0] <= t2); sy_cl = float(np.mean(_A[_wa, _ac.index("/forceset/reserve_jointset_pelvis_ty")])) * 100
    rep["seduto"] = {"pedali_verticale_media_N": round(fv_mod, 1), "misurata_N": round(fv_mis, 1), "sostegno_verticale_N": round(sy_mod, 1), "clancy_N": round(sy_cl, 1)}
    print(f"6) seduto: forza verticale media ai pedali {fv_mod:.0f} N (misurata {fv_mis:.0f}); sostegno verticale del bacino {sy_mod:.0f} N (Clancy {sy_cl:.0f})", flush=True)
    rep["seduto_per_fase"] = seduto_per_fase(pv)
    sp_ = rep["seduto_per_fase"]
    print(f"7) sella lungo il giro: r {sp_['sella_r_con_Clancy']} con Clancy, scarto {sp_['sella_RMS_N']} N; pedali lungo il giro: r {sp_['pedali_r_con_misurato']} con il misurato, scarto {sp_['pedali_RMS_N']} N; sella minima {sp_['sella_minima_N']} N (deve essere ≥ 0: la sella non tira)", flush=True)
    pp = rep["piede_pedale_mm"]; bac = max([r["max"] for r in eq if r["gruppo"] == "bacino imposto"] or [0])
    rep["voci"] = [
     {"nome": "Piedi sui pedali nella posa misurata", "valore": f"mediana {pp['mediana']} mm, massimo {pp['massimo']} mm", "ok": pp["mediana"] <= 25,
      "spiegazione": "Con angoli e bacino misurati il punto del calcagno deve stare sul pedale; pochi mm = precisione dei dati (soglia mediana 25 mm)."},
     {"nome": "Bacino imposto nel modello salvato", "valore": "sì", "ok": True, "spiegazione": "Il movimento misurato del bacino è davvero nel modello (errore del 6/12 corretto e controllato sul file)."},
     {"nome": "Bacino della partenza = movimento imposto", "valore": f"scarto massimo {bac:.2g}", "ok": bac < 1e-3, "spiegazione": "Se la partenza mette il bacino altrove, Moco parte molto lontano dalla soluzione."},
     {"nome": f"Moco avanza: violazione dei vincoli in {NPROVA} iterazioni", "valore": f"{v0} all'inizio → {v1} dopo {NPROVA} iterazioni", "ok": v0 is not None and v1 is not None and v1 <= v0 / 10,
      "spiegazione": f"Prova breve prima del lancio lungo: la violazione deve scendere almeno di 10 volte in {NPROVA} iterazioni, altrimenti Moco ristagna e si spendono ore. (6/12: sostituisce la soglia 'sotto 1 dopo 3 iterazioni', nata da una lettura sbagliata del registro.)"},
     {"nome": f"Moco non diverge nelle {NPROVA} iterazioni della prova", "valore": div_msg, "ok": not div_,
      "spiegazione": "11/12, dopo R19: la violazione può scendere di 10 volte mentre il calcolo diverge. Blocca se l'errore di ottimalità sale oltre 20 volte il suo minimo, se l'obiettivo sale oltre 10 volte il minimo, o se la barriera salta e poi l'obiettivo sale (test/moco_divergenza.py, provata sui registri: tutte le prove fallite segnalate, PARK_a2 e la griglia grossa di P06_b1 no)."},
     {"nome": "Il ciclista resta seduto (dopo la prova breve)", "valore": f"pedali {fv_mod:.0f} N contro {fv_mis:.0f} misurati; sella {sy_mod:.0f} N contro {sy_cl:.0f} di Clancy", "ok": fv_mod <= 1.5 * fv_mis,
      "spiegazione": "Forza verticale media sui due pedali entro 1,5 volte la misurata. Il 6/12 la prima prova lunga è fallita perché Moco toglieva il peso dalla sella (che costava sforzo) e lo metteva sui pedali: 760 N contro 335, glutei sinistri al 100%."},
     {"nome": "La sella reagisce come in Clancy lungo il giro (dopo la prova breve)", "valore": f"sella r {sp_['sella_r_con_Clancy']} (scarto {sp_['sella_RMS_N']} N), pedali r {sp_['pedali_r_con_misurato']} (scarto {sp_['pedali_RMS_N']} N), sella minima {sp_['sella_minima_N']} N",
      "ok": (BACINO_FERMO or sp_["sella_r_con_Clancy"] >= 0.8) and sp_["pedali_r_con_misurato"] >= 0.8 and sp_["sella_minima_N"] >= 0,   # Jean 11/12 (P06_forze): col bacino saldato la forma della sella non si confronta con Clancy
      "spiegazione": "Eccezione (Jean 11/12): con il bacino saldato (come Park) la forza sulla sella è la reazione di un bacino fermo e non può avere la forma di Clancy; restano obbligatori la spinta sui pedali (r ≥ 0,8) e la sella che non tira. Jean 7/12: il carico sulla sella è una reazione che cambia fase per fase con la spinta sui pedali (il bacino resta fermo perché la spinta non basta a sollevarlo). Forma lungo il giro contro Clancy (forze dei pedali misurate) e spinta verticale sui pedali contro il misurato: r ≥ 0,8; la sella può solo spingere (minimo ≥ 0)."},
     {"nome": "Tempo stimato", "valore": f"{tt['s_per_iterazione']:.1f} s per iterazione; al massimo ≈ {stima:.1f} ore", "ok": True, "spiegazione": "Misurato su 3 iterazioni; di solito servono meno iterazioni del massimo."}]
    ecc = cfg.get("eccezioni_controlli") or {}                              # 12/12 (Jean, P06_forze_b): eccezioni decise da Jean per UNA prova, nome della voce → motivo
    rep["eccezioni"] = [{"nome": v["nome"], "motivo": ecc[v["nome"]]} for v in rep["voci"] if not v["ok"] and v["nome"] in ecc]   # la voce resta "non passata", ma non blocca
    rep["bloccanti"] = NON_ANCORA + [v["nome"] for v in rep["voci"] if not v["ok"] and v["nome"] not in ecc]
    import hashlib; rep["impronta"] = hashlib.sha1(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()   # esperimento controllato
    stato["controlli"] = rep; salva(); print(f"controlli salvati in {os.path.join(OUT, STATO)} ({(time.time() - t0) / 60:.1f} min) · bloccanti: {rep['bloccanti'] or 'nessuno'}")
if cmd == "_tempo":                                                         # interno: misura il tempo per iterazione della prima fase
    model = osim.Model("pred_modello.osim"); model.initSystem(); f0 = cfg["fasi"][0]; ta = time.time()
    st, so = problema(model, f0, f0["intervalli"], partenza=partenza_fase(f0), maxit=0); st.solve(); tprep = time.time() - ta
    st, so = problema(model, f0, f0["intervalli"], partenza=partenza_fase(f0), maxit=NPROVA); tb = time.time(); sp = st.solve(); t3 = time.time() - tb; sp.unseal(); sp.write("prova.sto")
    json.dump({"preparazione_s": tprep, "s_per_iterazione": max(0.1, (t3 - tprep) / NPROVA)}, open("_tempo.json", "w"))
if cmd == "lancia":
    model = modello(); riferimento(model); model.initSystem(); prec = None  # 7/12: il modello si ricostruisce SEMPRE dall'esperimento (prima si usava quello salvato
                                                                            # dall'ultimo Controlla: lanciando senza controlli poteva essere vecchio)
    for f in cfg["fasi"]:
        out = f"{f['nome']}.sto"
        if stato["fasi"].get(f["nome"], {}).get("convergita"): prec = out; print(f"fase {f['nome']}: già fatta e convergita, si salta"); continue
        if stato["fasi"].get(f["nome"], {}).get("fatta"):                   # fatta ma NON convergita: si rifà (7/12: prima si saltava e la fase dopo partiva da una soluzione non valida)
            vec = f"{f['nome']}_non_convergita_{time.strftime('%Y%m%d_%H%M')}.sto"
            if os.path.exists(out): os.replace(out, vec)
            stato.setdefault("archivio", []).append({**stato["fasi"][f["nome"]], "fase": f["nome"], "file": vec}); print(f"fase {f['nome']}: non convergita prima, la rifaccio (vecchia in {vec})", flush=True)
        if os.path.exists("STOP"): print("STOP trovato: mi fermo prima della fase", f["nome"]); break
        part = f"{f['partenza']}.sto" if f.get("partenza") else None
        if part and not os.path.exists(part): sys.exit(f"manca la partenza {part}")
        print(f"fase {f['nome']} ({f['tipo']}, {f['intervalli']} intervalli, al massimo {f['iterazioni_max']} iterazioni) partita alle {time.strftime('%H:%M')}", flush=True)
        stato["fasi"][f["nome"]] = {"inizio": time.strftime("%Y-%m-%d %H:%M"), "fatta": False}; salva()
        st, so = problema(model, f, f["intervalli"], partenza=part); t0 = time.time()
        import glob; esito_g = f"sorveglianza_{f['nome']}.json"; gu = {}; pg = None
        if os.path.exists(esito_g): os.remove(esito_g)
        json.dump(sorted(glob.glob("delete_this_to_stop_optimization*.txt")), open("_prima.json", "w"))
        if f.get("sorveglianza", True):
            pg = subprocess.Popen([sys.executable, "-I", os.path.join(ROOT, "test", "moco_guardiano.py"), "lancia.log", str(os.path.getsize("lancia.log") if os.path.exists("lancia.log") else 0),
                                   "_prima.json", esito_g, str(os.getpid()), str(f.get("ristagno_iterazioni", 60)), ",".join(f.get("regole_sorveglianza", ["ristagno", "barriera", "divergenza"]))])
        sol = st.solve(); sol.unseal(); sol.write(out)
        if pg: pg.terminate()
        if os.path.exists(esito_g): gu = json.load(open(esito_g, encoding="utf-8"))
        stato["fasi"][f["nome"]].update({"fatta": True, "convergita": bool(sol.success()), "stato_ipopt": sol.getStatus(), "iterazioni": sol.getNumIterations(),
                                         "obiettivo": sol.getObjective(), "minuti": round((time.time() - t0) / 60, 1)})
        if gu: stato["fasi"][f["nome"]]["sorveglianza"] = gu
        salva()
        print(f"fase {f['nome']}: {'convergita' if sol.success() else 'NON convergita'} ({sol.getStatus()}), {sol.getNumIterations()} iterazioni, obiettivo {sol.getObjective():.4f}, {(time.time() - t0) / 60:.1f} min", flush=True)
        if gu: print(f"fermata dalla sorveglianza: {gu['spiegazione']}", flush=True)
        if not sol.success(): print("fase non convergita: mi fermo (la successiva partirebbe da una soluzione non valida)"); break
        prec = out
    ultima = cfg["fasi"][-1]["nome"]
    if stato["fasi"].get(ultima, {}).get("fatta") and stato["fasi"][ultima].get("convergita"):   # analisi finale: verifiche V1–V3 (scheda A7)
        subprocess.run([sys.executable, os.path.join(ROOT, "test", "moco_pred_analisi.py"), OUT, f"{ultima}.sto", "analisi.json"], cwd=OUT)
        a = json.load(open("analisi.json", encoding="utf-8")); v = cfg.get("verifiche", {})
        if FRENO_MISURATO and MOLLA:
            a["forze_pedali"] = forze_contro_misurate(f"{ultima}.sto"); json.dump(a, open("analisi.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        V1 = [f"{k} {x['rms_deg']}°" for k, x in a["V1"].items()]
        ver = [{"nome": "V1 angoli (RMS)", "valore": ", ".join(V1), "ok": a["esito"]["V1"], "soglia": f"anca e ginocchio ≤ {v.get('V1_anca_ginocchio_rms_deg', 5)}°, caviglia ≤ {v.get('V1_caviglia_rms_deg', 8)}°"},
               {"nome": "V2 coppia sulla pedivella (forma)", "valore": f"r {a['V2']['r']}", "ok": a["esito"]["V2"], "soglia": f"r ≥ {v.get('V2_coppia_r', 0.8)}"}
               if not (FRENO_MISURATO and MOLLA) else                       # 12/12: col freno misurato la coppia è imposta; V2 = forze per gamba contro le misurate
               {"nome": "V2 forze ai pedali per gamba (forma; la coppia è imposta dal freno misurato)", "valore": ", ".join(f"{k} r {x['r']}" for k, x in a["forze_pedali"].items() if k != "coppia_pedivella"),
                "ok": min(x["r"] for k, x in a["forze_pedali"].items() if k != "coppia_pedivella") >= v.get('V2_coppia_r', 0.8), "soglia": f"r ≥ {v.get('V2_coppia_r', 0.8)} per ogni componente"},
               {"nome": "V3 attivazioni contro MocoInverse", "valore": f"r mediana {a['V3']['r_mediana']} su {a['V3']['muscoli']} muscoli", "ok": a["esito"]["V3"], "soglia": f"r ≥ {v.get('V3_attivazioni_r_mediana', 0.7)}"}]
        tipo_esito = cfg.get("tipo", "validazione")
        stato["esito"] = {"tipo": tipo_esito, "validato": all(x["ok"] for x in ver) if tipo_esito == "validazione" else None,
                          "verifiche": ver, "riserve": a.get("riserve_controllo_max")}
        if tipo_esito != "validazione": stato["esito"]["nota"] = "Confronto diagnostico: non costituisce validazione del modello."
        salva()
        print("verifiche:", [(x["nome"], x["valore"], "✓" if x["ok"] else "✗") for x in ver], flush=True)
if cmd == "stato":
    print(json.dumps(stato, ensure_ascii=False, indent=1))
