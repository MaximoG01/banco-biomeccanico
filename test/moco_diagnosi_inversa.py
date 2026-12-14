"""Diagnosi (Jean 13/12, dopo R33): quale ingresso del predittivo allontana i muscoli da Clancy?
MocoInverse J2 di Clancy (test/moco_pilota.py, che sul nostro P06 ritrova Clancy con r 0,999) con UN ingresso preso dalla soluzione predittiva:
  (a) forze  = movimento misurato + forze ai pedali della soluzione (molla piede-pedale, x y z; momenti ai pedali 0, perché la molla non ne dà;
               punti di applicazione misurati);
  (b) movimento = forze misurate + movimento della soluzione (bacino fermo come nel predittivo, gambe, rotula).
La soluzione predittiva copre un giro: si riporta sul tempo misurato (3,5 giri) per angolo della pedivella destra.
Se i muscoli di (a) o (b) si allontanano da Clancy verso quelli della soluzione, quell'ingresso spiega la differenza.
Uso (Python dell'ambiente opensim): python test/moco_diagnosi_inversa.py prepara|lancia|analizza <cartella della soluzione> [grossa.sto]"""
import sys, os, json, time, glob, subprocess, zipfile
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cmd, SOLD = sys.argv[1], os.path.abspath(sys.argv[2]); SOLF = sys.argv[3] if len(sys.argv) > 3 else "grossa.sto"
pid = "P06"; NOMESOL = os.path.basename(SOLD)
CASI = {"forze": os.path.join(ROOT, "dati", "moco", "studio", f"DIAG_inverso_forze_{NOMESOL}"),
        "movimento": os.path.join(ROOT, "dati", "moco", "studio", f"DIAG_inverso_movimento_{NOMESOL}")}
SRC = os.path.join(ROOT, "dati", "moco", "P06_da_zero")                   # file del pilota che ha ritrovato Clancy (modello, carichi, pedali, movimento)
TAB, NL = "\t", "\n"


def leggi(f):
    L = open(f).read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    R = [l for l in L[i + 1:] if l.strip()]                                    # righe vuote saltate (file di Clancy con \r\r\n)
    return L[:i + 1], R[0].split(TAB), np.array([[float(x) for x in l.split(TAB)] for l in R[1:]])


# angolo della pedivella destra dai pedali misurati (come test/moco_studio.py, righe 52–70)
G = json.load(open(os.path.join(SOLD, f"{pid}_predittivo_geometria.json"), encoding="utf-8")); t1, t2 = G["finestra"]
hp, cp, Dp = leggi(os.path.join(SRC, f"{pid}_pedali.mot")); kp = {c: j for j, c in enumerate(cp)}
cx, cy, _ = G["pedivella"]["right"]; cxl, cyl, _ = G["pedivella"]["left"]; C = np.array([(cx + cxl) / 2, (cy + cyl) / 2])
tp = Dp[:, 0]; th = np.unwrap(np.arctan2(Dp[:, kp["right_force_py"]] - C[1], Dp[:, kp["right_force_px"]] - C[0]))
w = (tp >= t1) & (tp <= t2); sgn = float(np.sign(np.median(np.diff(th[w])))); th0 = float(th[w][0])
fase = lambda a: np.mod(sgn * (a - th0), 2 * np.pi)


def soluzione():
    """fase della pedivella, forze della molla sul piede (N, terra) e coordinate della soluzione, per istante"""
    import opensim as osim
    os.chdir(SOLD); pv = osim.MocoTrajectory(SOLF); mm = osim.Model("pred_modello.osim"); ss = mm.initSystem()
    tab = pv.exportToStatesTable(); lab = list(tab.getColumnLabels()); F = {"r": [], "l": []}; Q = {}
    for i in range(tab.getNumRows()):
        row = tab.getRowAtIndex(i)
        for j, n in enumerate(lab):
            try: mm.setStateVariableValue(ss, n, float(row[j]))
            except Exception: pass
        mm.realizePosition(ss)
        for side in ("r", "l"):
            sp = osim.PointToPointSpring.safeDownCast(mm.getForceSet().get("piede_pedale_" + side))
            p1 = sp.getBody1().findStationLocationInGround(ss, sp.get_point1()); p2 = sp.getBody2().findStationLocationInGround(ss, sp.get_point2())
            F[side].append([sp.getStiffness() * (p1.get(k) - p2.get(k)) for k in range(3)])   # forza del pedale sul piede (come forze_contro_misurate)
    for j, n in enumerate(lab):
        if n.endswith("/value"): Q[n.split("/")[-2]] = np.array([tab.getRowAtIndex(i)[j] for i in range(tab.getNumRows())])
    f = fase(pv.getState("/jointset/pedivella_perno/pedivella_angolo/value").to_numpy())
    return f, {s: np.array(v) for s, v in F.items()}, Q


def periodica(fm, y, fq):
    o = np.argsort(fm); return np.interp(fq, fm[o], y[o], period=2 * np.pi)


def liscia(fm, y, fq, nh=10):
    """serie di Fourier (nh armoniche) sulla fase: per il movimento, che MocoInverse deriva due volte. 14/12: con l'interpolazione a
    tratti di retta le accelerazioni esplodevano agli spigoli (violazione 4460 ferma, prova R35 bloccata)"""
    M = lambda f: np.column_stack([np.ones_like(f)] + [g(k * f) for k in range(1, nh + 1) for g in (np.cos, np.sin)])
    c = np.linalg.lstsq(M(fm), y, rcond=None)[0]; return M(fq) @ c, float(np.sqrt(np.mean((M(fm) @ c - y) ** 2)))


if cmd == "prepara":
    fm, Fm, Qm = soluzione()
    for d in CASI.values():
        os.makedirs(d, exist_ok=True)
        for f in (f"{pid}_modello.osim", f"{pid}_carichi.xml", f"{pid}_pedali.mot", f"{pid}_q.sto"):
            if not os.path.exists(os.path.join(d, f)): open(os.path.join(d, f), "wb").write(open(os.path.join(SRC, f), "rb").read())
    # (a) forze della soluzione sul tempo misurato
    D = Dp.copy(); fq = fase(th)
    for side, sd in (("r", "right"), ("l", "left")):
        for k, a in enumerate("xyz"): D[:, kp[f"{sd}_force_v{a}"]] = periodica(fm, Fm[side][:, k], fq)
        for a in "xyz": D[:, kp[f"{sd}_torque_{a}"]] = 0.0
    hd = [l.replace(f"{pid}_pedali", f"{pid}_pedali_soluzione") if l.strip() == f"{pid}_pedali" else l for l in hp]
    open(os.path.join(CASI["forze"], f"{pid}_pedali_soluzione.mot"), "w").write(NL.join(hd + [TAB.join(cp)] + [TAB.join(repr(float(x)) for x in r) for r in D]) + NL)
    # (b) movimento della soluzione sul tempo misurato (gradi come nel file di Clancy; rotula = ginocchio in radianti)
    hq, cq, Dq = leggi(os.path.join(SRC, f"{pid}_q.sto")); fqq = fase(np.interp(Dq[:, 0], tp, th)); cambiate = []; scarti = {}
    for j, c in enumerate(cq):
        if c in Qm:
            v, res_ = liscia(fm, Qm[c], fqq); scarti[c] = round(res_ if (c in ("pelvis_tx", "pelvis_ty", "pelvis_tz") or c.endswith("_beta")) else float(np.degrees(res_)), 4)
            Dq[:, j] = v if (c in ("pelvis_tx", "pelvis_ty", "pelvis_tz") or c.endswith("_beta")) else np.degrees(v); cambiate.append(c)
    open(os.path.join(CASI["movimento"], f"{pid}_q_soluzione.sto"), "w").write(NL.join(hq + [TAB.join(cq)] + [TAB.join(repr(float(x)) for x in r) for r in Dq]) + NL)
    # controlli: le forze misurate e quelle della soluzione, medie su tutta la finestra
    rep = {"soluzione": os.path.join(NOMESOL, SOLF), "coordinate_cambiate": cambiate, "scarto_serie_di_Fourier_gradi_o_m": scarti,
           "forze_medie_N": {sd: {"misurata": [round(float(Dp[w, kp[f"{sd}_force_v{a}"]].mean()), 1) for a in "xyz"],
                                  "soluzione": [round(float(D[w, kp[f"{sd}_force_v{a}"]].mean()), 1) for a in "xyz"]} for sd in ("right", "left")}}
    json.dump(rep, open(os.path.join(CASI["forze"], "..", f"DIAG_prepara_{NOMESOL}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False)); sys.exit(0)

if cmd == "lancia":                                                         # in fila: (a) poi (b), ognuno con la sorveglianza di moco_guardiano
    PY = sys.executable
    import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)   # 14/12: PC sveglio finché gira (come lo Studio); il coperchio chiuso lo sospende comunque
    scelti = sys.argv[4].split(",") if len(sys.argv) > 4 else list(CASI)     # es. "movimento" per rilanciarne uno solo
    for caso, d in [(k, v) for k, v in CASI.items() if k in scelti]:
        opz = f"max=1000,pedali={pid}_pedali_soluzione.mot,nome=forze" if caso == "forze" else f"max=1000,q={pid}_q_soluzione.sto,nome=movimento"
        log = os.path.join(d, "lancia.log"); fl = open(log, "w", encoding="utf-8")
        prima = os.path.join(d, "_prima.json"); json.dump(sorted(glob.glob(os.path.join(d, "delete_this_to_stop_optimization*.txt"))), open(prima, "w"))
        print(f"{caso}: partito alle {time.strftime('%H:%M')}", flush=True)
        pr = subprocess.Popen([PY, os.path.join(ROOT, "test", "moco_pilota.py"), ROOT, d, pid, "0", "75", "clancy", opz], cwd=d, stdout=fl, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        json.dump({"comando": "diagnosi inversa " + caso, "pid": pr.pid, "inizio": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(d, "in_corso.json"), "w"))
        pg = subprocess.Popen([PY, "-I", os.path.join(ROOT, "test", "moco_guardiano.py"), log, "0", "_prima.json", "sorveglianza.json", str(pr.pid), "60"], cwd=d)
        pr.wait(); pg.terminate(); fl.close(); os.remove(os.path.join(d, "in_corso.json"))
        coda = open(log, encoding="utf-8", errors="ignore").read().splitlines()
        print(caso + ":", NL.join(l for l in coda if l.startswith(("Moco ", "stato Ipopt", "attivazioni", "SORVEGLIANZA", "Traceback"))), flush=True)
    sys.exit(0)

if cmd == "analizza":                                                       # muscoli di (a) e (b) contro Clancy e contro la soluzione predittiva, per angolo della pedivella
    zr = zipfile.ZipFile(os.path.join(ROOT, "ExampleResultsAndCode.zip"))
    f = [x for x in zr.namelist() if x.endswith(f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto") and not x.startswith("__MACOSX")][0]
    open(os.path.join(SOLD, "_clancy_risultato.sto"), "w").write(zr.read(f).decode())
    _, cc, Dc = leggi(os.path.join(SOLD, "_clancy_risultato.sto")); _, cs_, Ds = leggi(os.path.join(SOLD, SOLF))
    import opensim as osim
    fs = fase(osim.MocoTrajectory(os.path.join(SOLD, SOLF)).getState("/jointset/pedivella_perno/pedivella_angolo/value").to_numpy())
    NB = 72; bins = lambda f_: np.minimum((f_ / (2 * np.pi) * NB).astype(int), NB - 1)
    def per_fase(f_, y, sposta=0.0):
        k = bins(np.mod(f_ + sposta, 2 * np.pi)); return np.array([y[k == i].mean() if np.any(k == i) else np.nan for i in range(NB)])
    def curve(cols, D, f_):
        out = {}
        for side, sh in (("r", 0.0), ("l", np.pi)):                        # gamba sinistra alla sua fase (come test/moco_confronto.py)
            for c in cols:
                if c.startswith("/forceset/") and c.endswith("/activation") and c.split("/")[2].endswith("_" + side):
                    out[c.split("/")[2]] = per_fase(f_, D[:, cols.index(c)], sh)
        return out
    fc = fase(np.interp(Dc[:, 0], tp, th)); A = {"Clancy": curve(cc, Dc, fc), "soluzione": curve(cs_, Ds, fs)}
    for caso, d in CASI.items():
        fsol = sorted(f_ for f_ in glob.glob(os.path.join(d, f"{pid}_moco_*.sto")) if "_valuta" not in f_)
        if fsol: _, ca, Da = leggi(fsol[-1]); A[caso] = curve(ca, Da, fase(np.interp(Da[:, 0], tp, th)))
    def r_med(x, y):
        rr = []
        for m in sorted(set(x) & set(y)):
            a, b = x[m], y[m]; ok = ~np.isnan(a) & ~np.isnan(b)
            if ok.sum() > 10 and np.nanstd(a) > 1e-3 and np.nanmax(a) > 0.02: rr.append((m, float(np.corrcoef(a[ok], b[ok])[0, 1])))
        return rr
    rep = {}
    for k in [k for k in ("soluzione", "forze", "movimento") if k in A]:
        rc, rs = r_med(A["Clancy"], A[k]), (r_med(A["soluzione"], A[k]) if k != "soluzione" else [])
        rep[k] = {"contro_Clancy_r_mediana": round(float(np.median([v for _, v in rc])), 3), "muscoli": len(rc),
                  "contro_soluzione_r_mediana": round(float(np.median([v for _, v in rs])), 3) if rs else None,
                  "bicipite_femorale_lungo_contro_Clancy": {m: round(v, 2) for m, v in rc if m.startswith("bflh")}}
    json.dump(rep, open(os.path.join(ROOT, "dati", "moco", "studio", f"DIAG_analisi_{NOMESOL}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False)); sys.exit(0)
sys.exit("comando sconosciuto")
