"""Passo 1 del bike fit: posizioni dei centri articolari (anca, ginocchio, caviglia) e dei baricentri di coscia, gamba e piede nel tempo,
da OpenSim (soluzione Moco J2 dei 16 ciclisti di Clancy), più masse e inerzie dei segmenti. Servono alla dinamica inversa
(momenti articolari dalla forza misurata al pedale), da verificare contro i momenti dei muscoli di OpenSim.
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/os_posizioni.py <cartella con i file estratti> <uscita.json> [P01 …]"""
import sys, os, re, json
import numpy as np
import opensim as osim
D, out = sys.argv[1], sys.argv[2]; only = sys.argv[3:] or [f"P{k:02d}" for k in range(1, 17)]
res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
BODIES = {"pelvis": "pelvis", "femur": "femur_r", "tibia": "tibia_r", "talus": "talus_r", "calcn": "calcn_r"}
for pid in only:
    tmp = os.path.join(D, f"_{pid}_senza_carichi.osim")
    if not os.path.exists(tmp):
        txt = open(os.path.join(D, f"{pid}_CyclingModel_moco_J2_{pid}_result.osim"), encoding="utf-8").read()
        txt = re.sub(r"<ExternalLoads[ >].*?</ExternalLoads>", "", txt, flags=re.S); txt = re.sub(r"<ExternalForce[ >].*?</ExternalForce>", "", txt, flags=re.S)
        open(tmp, "w", encoding="utf-8").write(txt)
    model = osim.Model(tmp); model.initSystem()
    traj = osim.StatesTrajectory.createFromStatesTable(model, osim.TimeSeriesTable(os.path.join(D, f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto")), True, True)
    bs = {k: model.getBodySet().get(v) for k, v in BODIES.items()}
    seg = {k: {"m": bs[k].getMass(), "I": [bs[k].getInertia().getMoments().get(i) for i in range(3)], "com": [bs[k].getMassCenter().get(i) for i in range(3)]} for k in ("femur", "tibia", "talus", "calcn")}
    t, P, C = [], {k: [] for k in BODIES}, {k: [] for k in ("femur", "tibia", "talus", "calcn")}
    for i in range(traj.getSize()):
        s = traj.get(i); model.realizePosition(s); t.append(s.getTime())
        for k, b in bs.items(): P[k].append([b.getPositionInGround(s).get(j) for j in range(3)])
        for k in C: C[k].append([b.get(j) for b in [bs[k].findStationLocationInGround(s, bs[k].getMassCenter())] for j in range(3)])
    res[pid] = {"t": np.round(t, 4).tolist(), "pos": {k: np.round(v, 5).tolist() for k, v in P.items()}, "com": {k: np.round(v, 5).tolist() for k, v in C.items()}, "seg": seg}
    print(f"{pid}: {len(t)} istanti · masse coscia {seg['femur']['m']:.1f} kg, gamba {seg['tibia']['m']:.1f}, piede {seg['talus']['m'] + seg['calcn']['m']:.2f}", flush=True)
    json.dump(res, open(out, "w", encoding="utf-8"))
