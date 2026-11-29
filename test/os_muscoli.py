"""Passo 1 del nuovo modello (SPECS §2bis): copia dei 40 muscoli della gamba destra dai modelli OpenSim dei 16 ciclisti di Clancy.
Per ogni ciclista e muscolo: forza massima, lunghezza ottimale delle fibre, lunghezza del tendine a riposo, pennazione, velocità massima;
lunghezza muscolo-tendine e bracci di leva su anca, ginocchio e caviglia calcolati da OpenSim su una griglia di angoli
(anca 0–120°, ginocchio 0–130°, caviglia −30…+30°, passo 10°). Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/os_muscoli.py <cartella con i modelli Moco estratti> <uscita.json> [P01 …]"""
import sys, os, re, json, itertools
import numpy as np
import opensim as osim
D, out = sys.argv[1], sys.argv[2]; only = sys.argv[3:] or [f"P{k:02d}" for k in range(1, 17)]
COORD = {"hip": "hip_flexion_r", "knee": "knee_angle_r", "ankle": "ankle_angle_r"}
GRID = {"hip": np.arange(0, 121, 10), "knee": np.arange(0, 131, 10), "ankle": np.arange(-30, 31, 10)}
res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
for pid in only:
    txt = open(os.path.join(D, f"{pid}_CyclingModel_moco_J2_{pid}_result.osim"), encoding="utf-8").read()
    txt = re.sub(r"<ExternalLoads[ >].*?</ExternalLoads>", "", txt, flags=re.S); txt = re.sub(r"<ExternalForce[ >].*?</ExternalForce>", "", txt, flags=re.S)
    tmp = os.path.join(D, f"_{pid}_muscoli.osim"); open(tmp, "w", encoding="utf-8").write(txt)
    model = osim.Model(tmp); state = model.initSystem(); cs = model.getCoordinateSet()
    mus = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]; mus = [m for m in mus if m.getName().endswith("_r")]
    par = {}
    for m in mus:
        n = m.getName()[:-2]
        par[n] = {"F0": m.getMaxIsometricForce(), "l0": m.getOptimalFiberLength(), "lts": m.getTendonSlackLength(),
                  "pen": m.getPennationAngleAtOptimalFiberLength(), "vmax": m.getMaxContractionVelocity()}
    # segmenti (per riportare tutto alla taglia dell'utente): lunghezza di femore e tibia dal modello scalato
    pts = {}
    for b in ("femur_r", "tibia_r", "talus_r"):
        pts[b] = np.array([model.getBodySet().get(b).getPositionInGround(state).get(k) for k in range(3)])
    seg = {"femore": float(np.linalg.norm(pts["femur_r"] - pts["tibia_r"])), "tibia": float(np.linalg.norm(pts["tibia_r"] - pts["talus_r"]))}
    rows = []
    for h, k, a in itertools.product(GRID["hip"], GRID["knee"], GRID["ankle"]):
        cs.get(COORD["hip"]).setValue(state, np.radians(h), False); cs.get(COORD["knee"]).setValue(state, np.radians(k), False)
        cs.get(COORD["ankle"]).setValue(state, np.radians(a), False); model.assemble(state); model.realizeVelocity(state)
        rows.append([float(h), float(k), float(a)] + [v for m in mus for v in (m.getLength(state), *(m.computeMomentArm(state, cs.get(COORD[j])) for j in ("hip", "knee", "ankle")))])
    R = np.array(rows)
    res[pid] = {"seg": seg, "par": par, "muscles": [m.getName()[:-2] for m in mus], "grid": R.round(5).tolist()}
    print(f"{pid}: {len(mus)} muscoli, {len(rows)} posizioni, femore {seg['femore']:.3f} m, tibia {seg['tibia']:.3f} m", flush=True)
    json.dump(res, open(out, "w", encoding="utf-8"))
