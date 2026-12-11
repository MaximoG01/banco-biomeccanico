"""Confronto tra due soluzioni Moco del modello di Park (11/12/2026): angoli contro il riferimento di Park, sforzo dei muscoli, forze ai pedali.
Uso (Python di OpenSim): python test/moco_park_confronto.py PARK_a2 PARK_b  → test/moco-park-confronto-<A>-<B>.json"""
import sys, os, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin"); os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(ROOT, "dati", "moco", "studio")

def leggi(nome):
    d = os.path.join(ST, nome); model = osim.Model(os.path.join(d, "park_moco_modello.osim")); s = model.initSystem()
    traj = osim.MocoTrajectory(os.path.join(d, "park.sto")); tab = traj.exportToStatesTable(); lab = list(tab.getColumnLabels())
    t = np.array(tab.getIndependentColumn()); X = np.array([[tab.getRowAtIndex(i)[j] for j in range(len(lab))] for i in range(len(t))])
    ref = osim.TimeSeriesTable(os.path.join(d, "riferimento_park.sto")); rl = list(ref.getColumnLabels()); rt = np.array(ref.getIndependentColumn())
    R = np.array([[ref.getRowAtIndex(i)[j] for j in range(len(rl))] for i in range(len(rt))])
    ang = {}
    for j, n in enumerate(rl):
        if n.endswith("/value") and n in lab and "crank" not in n:
            ang[n.split("/")[-2]] = round(float(np.degrees(np.sqrt(np.mean((X[:, lab.index(n)] - np.interp(t, rt, R[:, j])) ** 2)))), 2)
    att = [j for j, n in enumerate(lab) if n.endswith("/activation")]
    a = X[:, att]; sforzo = float(np.trapezoid((a ** 3).sum(1), t) / (t[-1] - t[0]))
    att_media = {lab[j].split("/")[-2]: round(float(X[:, j].mean()), 3) for j in att}
    F = {}
    for side in ("r", "l"):
        sp = osim.PointToPointSpring.safeDownCast(model.getForceSet().get(f"Spring_{side}")); k = sp.getStiffness(); f = []
        for i in range(len(t)):
            for j, n in enumerate(lab):
                try: model.setStateVariableValue(s, n, float(X[i, j]))
                except Exception: pass
            model.realizePosition(s)
            p1 = sp.getBody1().findStationLocationInGround(s, sp.get_point1()); p2 = sp.getBody2().findStationLocationInGround(s, sp.get_point2())
            f.append([k * (p1.get(c) - p2.get(c)) for c in range(2)])
        F[side] = np.array(f)
    ck = X[:, next(j for j, n in enumerate(lab) if n.endswith("crank_angle/value"))]
    rom = {n.split("/")[-2]: [round(float(np.degrees(X[:, j].min())), 1), round(float(np.degrees(X[:, j].max())), 1)] for j, n in enumerate(lab)
           if n.endswith("/value") and "crank" not in n and n.split("/")[-2].endswith("_r")}
    return {"rom": rom, "t": t, "crank": ck, "ang_rms_deg": ang, "sforzo_medio_att3": round(sforzo, 4), "attivazione_media": att_media, "F": F}

# forze misurate da Park e Caldwell (15 ciclisti, pedale sinistro, media e DS ogni grado; dati/park2022/forze_misurate.json dal .mat del loro repository).
# I dati sono la forza del piede sul pedale; la molla qui dà quella del pedale sul piede: segno invertito (verificato sulla soluzione di Park).
MIS = json.load(open(os.path.join(ROOT, "dati", "park2022", "forze_misurate.json"), encoding="utf-8"))
def contro_misurato(crank, FL):
    g = np.degrees(np.asarray(crank)) % 360; out = {}
    for i, c in enumerate(("AP", "V")):
        m = np.interp(g, np.arange(361), MIS[c][0]); sd = np.interp(g, np.arange(361), MIS[c][1]); f = -np.asarray(FL)[:, i]
        out[c] = {"r": round(float(np.corrcoef(f, m)[0, 1]), 3), "scarto_RMS_N": round(float(np.sqrt(np.mean((f - m) ** 2))), 1),
                  "entro_1_DS_percento": round(float(np.mean(np.abs(f - m) <= sd) * 100), 1)}
    return out

A, B = leggi(sys.argv[1]), leggi(sys.argv[2])
tt = A["t"]; out = {"confronto": f"{sys.argv[2]} contro {sys.argv[1]}", "data": "2026-12-11"}
for nm, X in ((sys.argv[1], A), (sys.argv[2], B)):
    out[nm] = {"angoli_min_max_gamba_destra_gradi": X["rom"], "angoli_scarto_RMS_da_Park_gradi": X["ang_rms_deg"], "sforzo_medio_attivazioni_al_cubo": X["sforzo_medio_att3"], "attivazione_media": X["attivazione_media"],
               "forza_pedale_destro_N": {"verticale_media": round(float(X["F"]["r"][:, 1].mean()), 1), "verticale_max": round(float(np.abs(X["F"]["r"][:, 1]).max()), 1),
                                          "orizzontale_media": round(float(X["F"]["r"][:, 0].mean()), 1)}}
fb = {c: np.interp(tt, B["t"], B["F"]["r"][:, i]) for i, c in enumerate(("x", "y"))}
out["forze_pedale_destro_B_contro_A"] = {c: {"r": round(float(np.corrcoef(A["F"]["r"][:, i], fb[c])[0, 1]), 3), "scarto_RMS_N": round(float(np.sqrt(np.mean((A["F"]["r"][:, i] - fb[c]) ** 2))), 1)}
                                         for i, c in enumerate(("x", "y"))}
PS = json.load(open(os.path.join(ST, "PARK_a2", "park_forze_soluzione_park.json"), encoding="utf-8"))   # forze sulla soluzione pubblicata da Park
out["forze_pedale_sinistro_contro_misurate"] = {"soluzione_di_Park": contro_misurato(PS["crank"], np.array(PS["l"])[:, :2]),
                                                sys.argv[1]: contro_misurato(A["crank"], A["F"]["l"]), sys.argv[2]: contro_misurato(B["crank"], B["F"]["l"])}
json.dump(out, open(os.path.join(ROOT, "test", f"moco-park-confronto-{sys.argv[1]}-{sys.argv[2]}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
