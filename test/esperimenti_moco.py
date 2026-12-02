"""Esperimenti virtuali con Moco (SPECS §4, A4): dalle soluzioni della coda (test/moco_coda.py) alla potenza dei 40 muscoli della gamba destra
grado per grado, nello stesso formato della libreria dei 16 (test/libreria_opensim.py), e differenze rispetto alla base dello stesso ciclista.
Potenza del muscolo = forza del tendine × velocità di accorciamento del muscolo-tendine, calcolate da OpenSim con il modello di Moco del lavoro
e il movimento del lavoro (file q: con la sella spostata è quello ricalcolato da test/moco_pilota.py). Angolo della pedivella dai pedali misurati
(stessa finestra di tempo); potenza al pedale = misurata × carico.
Verifica: la base (P06, sella normale) deve tornare con la libreria (Clancy) dello stesso ciclista.
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/esperimenti_moco.py <cartella progetto con gli zip> <cartella della coda> <uscita.json> [lavori …]"""
import sys, os, re, ast, json, zipfile
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
root, BASE, out = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__)); N = 72
# angolo della pedivella e medie per grado: stesse funzioni della libreria (copia_opensim.py), prese dal sorgente senza eseguirne il resto
_src = open(os.path.join(HERE, "copia_opensim.py"), encoding="utf-8").read()
_ns = {"np": np, "zipfile": zipfile, "os": os, "root": root, "N": N}
for node in ast.parse(_src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ("circle", "crank", "binned"): exec(compile(ast.Module([node], []), "copia_opensim.py", "exec"), _ns)
crank, binned = _ns["crank"], _ns["binned"]
def pedale(pid, t):   # potenza misurata al pedale destro per grado (forza × velocità del pedale), stessa finestra
    k = int(pid[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    F = np.c_[[d[:, c[f"right_force_v{a}"]] for a in "xyz"]].T; X = np.c_[[d[:, c[f"right_force_p{a}"]] for a in "xyz"]].T; Pw = (F * np.gradient(X, tp, axis=0)).sum(1)
    w = (tp >= t[0]) & (tp <= t[-1]); Pw = Pw if Pw[w].mean() > 0 else -Pw
    b, _ = crank(pid, tp[w]); return np.array([Pw[w][b == j].mean() if (b == j).any() else np.nan for j in range(N)])
GR = {"vasti": ["vaslat140", "vasmed", "vasint"], "retto femorale": ["recfem"], "grande gluteo": ["glmax1", "glmax2", "glmax3"], "ileopsoas": ["iliacus", "psoas"],
      "ischiocrurali": ["bflh140", "semimem", "semiten"], "bicipite capo breve": ["bfsh140"], "sartorio": ["sart"], "gastrocnemio": ["gasmed", "gaslat140"],
      "soleo": ["soleus"], "tibiale anteriore": ["tibant"], "adduttori": ["addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx", "grac"]}
cfg = json.load(open(os.path.join(BASE, "coda.json"), encoding="utf-8")); JOBS = {j["id"]: j for j in cfg["lavori"]}
only = sys.argv[4:] or [j for j in JOBS if os.path.exists(os.path.join(BASE, j, "stato.json"))]
res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
for jid in only:
    job = JOBS[jid]; pid = job["pid"]; d = os.path.join(BASE, jid); delta = float(job.get("delta", 0)); car = float(job.get("carico", 1))
    st = json.load(open(os.path.join(d, "stato.json"), encoding="utf-8"))
    fin = [x for x in os.listdir(d) if "_finale_" in x] or [x for x in os.listdir(d) if "_provvisorio_" in x]; sol = os.path.join(d, fin[0] if fin else st["blocchi"][-1]["file"])
    stato = st["esito"] or f"in corso ({st['iterazioni']} iterazioni, vincoli {st['blocchi'][-1]['inf_pr']})"
    # modello di Moco del lavoro, senza carichi esterni (non servono per forze e velocità dei muscoli), tendini in modo esplicito per leggere la forza
    txt = open(os.path.join(d, f"{pid}_moco_modello.osim"), encoding="utf-8").read()
    txt = re.sub(r"<ExternalLoads[ >].*?</ExternalLoads>", "", txt, flags=re.S); txt = re.sub(r"<ExternalForce[ >].*?</ExternalForce>", "", txt, flags=re.S)
    tmp = os.path.join(d, "_analisi_modello.osim"); open(tmp, "w", encoding="utf-8").write(txt)
    model = osim.Model(tmp)
    for i in range(model.getMuscles().getSize()):
        m = osim.DeGrooteFregly2016Muscle.safeDownCast(model.getMuscles().get(i))
        if m is not None: m.set_tendon_compliance_dynamics_mode("explicit")
    model.initSystem(); cs = model.getCoordinateSet()
    # stati: movimento (file q del lavoro) + stati dei muscoli (soluzione di Moco), agli istanti della soluzione
    S = osim.TimeSeriesTable(sol); t = np.array(S.getIndependentColumn()); scol = list(S.getColumnLabels())
    qf = os.path.join(d, f"{pid}_q_sella{delta:+.0f}.sto" if delta != 0 else f"{pid}_q.sto"); Q = osim.TimeSeriesTable(qf); tq = np.array(Q.getIndependentColumn())
    deg = Q.getTableMetaDataAsString("inDegrees").strip().lower() == "yes" if Q.hasTableMetaDataKey("inDegrees") else True
    cols, data = [], []
    for c in Q.getColumnLabels():
        if not cs.contains(c): continue
        co = cs.get(c); v = np.array(Q.getDependentColumn(c).to_numpy()); v = np.radians(v) if (deg and co.getMotionType() == 1) else v
        val = np.interp(t, tq, v); spd = np.interp(t, tq, np.gradient(v, tq)); path = co.getAbsolutePathString()
        cols += [path + "/value", path + "/speed"]; data += [val, spd]
    for c in scol:
        if c.endswith("/activation") or c.endswith("/normalized_tendon_force"): cols.append(c); data.append(np.array(S.getDependentColumn(c).to_numpy()))
    tab = osim.TimeSeriesTable(); tab.setColumnLabels(cols); M = np.array(data).T
    for k in range(len(t)): tab.appendRow(float(t[k]), osim.RowVector(list(M[k])))
    tab.addTableMetaDataString("inDegrees", "no")
    traj = osim.StatesTrajectory.createFromStatesTable(model, tab, True, True)
    mus = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]; R = [k for k, m in enumerate(mus) if m.getName().endswith("_r")]
    P = np.zeros((traj.getSize(), len(R))); A = np.zeros_like(P)
    for i in range(traj.getSize()):
        s = traj.get(i); model.realizeDynamics(s)
        for jj, k in enumerate(R): P[i, jj] = -mus[k].getTendonForce(s) * mus[k].getLengtheningSpeed(s); A[i, jj] = mus[k].getActivation(s)
    b, Tm = crank(pid, t); names = [mus[k].getName()[:-2] for k in R]
    pot = {n: binned(b, P[:, jj]) for jj, n in enumerate(names)}; att = {n: binned(b, A[:, jj]) for jj, n in enumerate(names)}
    ped = pedale(pid, t) * car; ok = ~np.isnan(ped)
    if not ok.all(): idx = np.arange(N); ped = np.interp(idx, idx[ok], ped[ok], period=N)
    tot = sum(pot.values()); pos = {g: sum(np.clip(pot[m], 0, None).sum() for m in ms if m in pot) for g, ms in GR.items()}; tp = sum(np.clip(v, 0, None).sum() for v in pot.values())
    res[jid] = {"pid": pid, "sella_mm": delta, "carico": car, "soluzione": os.path.basename(sol), "stato": stato,
                "pedale_W": ped.round(2).tolist(), "muscoli": {n: {"W": pot[n].round(2).tolist(), "attivazione": att[n].round(4).tolist()} for n in names},
                "gruppi": {g: {"netto_W": round(float(sum(pot[m].mean() for m in ms if m in pot)), 2), "quota_lavoro_pct": round(100 * pos[g] / tp, 1)} for g, ms in GR.items()}}
    print(f"{jid} ({stato}): pedale {ped.mean():.1f} W · somma dei muscoli {tot.mean():.1f} W · forma r {np.corrcoef(tot, ped)[0, 1]:.2f} · quote: "
          + ", ".join(f"{g} {res[jid]['gruppi'][g]['quota_lavoro_pct']:.1f}%" for g in ("vasti", "grande gluteo", "ileopsoas", "retto femorale", "ischiocrurali")), flush=True)
    os.remove(tmp); json.dump(res, open(out, "w", encoding="utf-8"), separators=(",", ":"))
# verifica della base contro la libreria (Clancy) e differenze degli esperimenti rispetto alla base dello stesso ciclista
LIB = json.load(open(os.path.join(HERE, "libreria-opensim.json"), encoding="utf-8"))["ciclisti"]
for jid, r in res.items():
    if r["sella_mm"] == 0 and r["carico"] == 1 and r["pid"] in LIB:
        L = LIB[r["pid"]]["muscoli"]; rr = [np.corrcoef(r["muscoli"][m]["W"], L[m]["W"])[0, 1] for m in r["muscoli"] if m in L and np.std(L[m]["W"]) > 0.05]
        dW = [abs(np.mean(r["muscoli"][m]["W"]) - np.mean(L[m]["W"])) for m in r["muscoli"] if m in L]
        print(f"verifica {jid} contro la libreria (Clancy): potenza dei muscoli grado per grado r mediana {np.median(rr):.3f} (min {np.min(rr):.2f}), scarto medio {np.mean(dW):.2f} W per muscolo")
base = {r["pid"]: r for jid, r in res.items() if r["sella_mm"] == 0 and r["carico"] == 1}
for jid, r in res.items():
    if r["pid"] in base and (r["sella_mm"] != 0 or r["carico"] != 1):
        b0 = base[r["pid"]]["gruppi"]
        print(f"{jid} rispetto alla base: " + ", ".join(f"{g} {r['gruppi'][g]['netto_W'] - b0[g]['netto_W']:+.1f} W ({r['gruppi'][g]['quota_lavoro_pct'] - b0[g]['quota_lavoro_pct']:+.1f} punti)"
                                                         for g in ("vasti", "grande gluteo", "ileopsoas", "retto femorale", "ischiocrurali", "gastrocnemio")))
print("scritto", out)
