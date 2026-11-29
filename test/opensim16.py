"""Copia di Moco con OpenSim (Clancy et al. 2023, simulazione J2 dei 16 ciclisti misurati).
Per ogni ciclista: modello Moco (P##_CyclingModel_moco_J2_P##_result.osim) e soluzione (attivazioni e stati); per ogni istante
OpenSim calcola per ciascuno degli 80 muscoli forza del tendine, velocità di allungamento del muscolo-tendine, forza e velocità
delle fibre e bracci di leva su anca, ginocchio e caviglia. Potenza al sistema scheletrico = forza del tendine × velocità di accorciamento.
Verifica: la potenza di tutti i muscoli, media, deve tornare con la potenza misurata ai pedali (test/target-opensim.json).
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/opensim16.py <cartella con i file estratti> <target-opensim.json> <uscita.json> [P01 …]"""
import sys, os, json
import numpy as np
import opensim as osim
D, tgt, out = sys.argv[1], sys.argv[2], sys.argv[3]
only = sys.argv[4:] or [f"P{k:02d}" for k in range(1, 17)]
PW = {r["id"]: r for r in json.load(open(tgt, encoding="utf-8"))["riders"]}
COORD = {"hip": "hip_flexion_r", "knee": "knee_angle_r", "ankle": "ankle_angle_r"}
res = {}
if os.path.exists(out): res = json.load(open(out, encoding="utf-8"))
for pid in only:
    try:
        import re as _re   # i carichi esterni (pedali) non servono per forze e velocità dei muscoli: si tolgono da una copia del modello
        txt = open(os.path.join(D, f"{pid}_CyclingModel_moco_J2_{pid}_result.osim"), encoding="utf-8").read()
        txt = _re.sub(r"<ExternalLoads[ >].*?</ExternalLoads>", "", txt, flags=_re.S); txt = _re.sub(r"<ExternalForce[ >].*?</ExternalForce>", "", txt, flags=_re.S)
        tmp = os.path.join(D, f"_{pid}_senza_carichi.osim"); open(tmp, "w", encoding="utf-8").write(txt)
        model = osim.Model(tmp)
        model.initSystem()
        table = osim.TimeSeriesTable(os.path.join(D, f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto"))
        traj = osim.StatesTrajectory.createFromStatesTable(model, table, True, True)
        muscles = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]
        names = [m.getName() for m in muscles]; cs = model.getCoordinateSet()
        T = traj.getSize(); t = np.zeros(T); Pmt = np.zeros((T, len(muscles))); Pfib = np.zeros((T, len(muscles)))
        q = {k: np.zeros(T) for k in COORD}; act = np.zeros((T, len(muscles))); F = np.zeros((T, len(muscles)))
        MA = {k: np.zeros((T, len(muscles))) for k in COORD}; LMT = np.zeros((T, len(muscles)))
        for i in range(T):
            s = traj.get(i); t[i] = s.getTime()
            model.realizeDynamics(s)
            for k, c in COORD.items(): q[k][i] = np.degrees(cs.get(c).getValue(s))
            for j, m in enumerate(muscles):
                ft = m.getTendonForce(s); v = m.getLengtheningSpeed(s)
                Pmt[i, j] = -ft * v; Pfib[i, j] = -m.getFiberForce(s) * m.getFiberVelocity(s)
                act[i, j] = m.getActivation(s); F[i, j] = ft; LMT[i, j] = m.getLength(s)
                if names[j].endswith("_r"):
                    for k, c in COORD.items(): MA[k][i, j] = m.computeMomentArm(s, cs.get(c))
        Pm = float(Pmt.sum(1).mean()); meas = PW.get(pid, {}).get("power")
        R = [j for j, n in enumerate(names) if n.endswith("_r")]
        res[pid] = {"Pmus": round(Pm, 1), "Pfib": round(float(Pfib.sum(1).mean()), 1), "Pmeas": round(meas, 1) if meas else None, "cad": PW.get(pid, {}).get("cad"),
                    "mus": {names[j][:-2]: {"Ppos": round(float(np.clip(Pmt[:, j], 0, None).mean()), 2), "Pnet": round(float(Pmt[:, j].mean()), 2),
                                            "PfibPos": round(float(np.clip(Pfib[:, j], 0, None).mean()), 2), "Fmax": round(float(F[:, j].max()), 1), "amax": round(float(act[:, j].max()), 3)} for j in R},
                    "series": {"t": t.round(4).tolist(), **{k: v.round(2).tolist() for k, v in q.items()},
                               "ma": {names[j][:-2]: {k: (MA[k][:, j] * 1000).round(2).tolist() for k in COORD} for j in R},
                               "a": {names[j][:-2]: act[:, j].round(3).tolist() for j in R}, "F": {names[j][:-2]: F[:, j].round(1).tolist() for j in R}}}
        print(f"{pid}: potenza muscoli (80, due gambe) {Pm:6.1f} W · fibre {res[pid]['Pfib']:6.1f} W · misurata ai pedali {meas:6.1f} W · rapporto {Pm / meas:4.2f}", flush=True)
    except Exception as e:
        print(f"{pid}: errore {e}", flush=True)
    json.dump(res, open(out, "w", encoding="utf-8"))
r = [v["Pmus"] / v["Pmeas"] for v in res.values() if v.get("Pmeas")]
if r: print(f"rapporto potenza muscoli / pedali: mediana {np.median(r):.2f} (min {min(r):.2f}, max {max(r):.2f}) su {len(r)} ciclisti")
