"""Come lavorano le articolazioni nel modello OpenSim di Clancy (Lai et al. 2017), per copiarle nella geometria del banco.
1) Ginocchio ("walker knee"): posizione dell'origine della tibia nel sistema del femore al variare della flessione (0–130°): quanto si sposta
   il centro di rotazione; anche la rotula (knee_angle_r_beta, accoppiata).
2) Anca e bacino durante la pedalata (soluzione Moco J2): escursione di pelvis_tx, pelvis_ty, pelvis_tilt, pelvis_list, pelvis_rotation
   e di adduzione e rotazione dell'anca.
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/articolazioni.py <cartella con i file estratti> <uscita.json> [P02]"""
import sys, os, json
import numpy as np
import opensim as osim
D, out = sys.argv[1], sys.argv[2]; riders = sys.argv[3:] or [f"P{k:02d}" for k in range(1, 17)]
res = {}
for pid in riders:
    model = osim.Model(os.path.join(D, f"_{pid}_senza_carichi.osim")); s = model.initSystem(); cs = model.getCoordinateSet()
    fem = model.getBodySet().get("femur_r"); tib = model.getBodySet().get("tibia_r")
    kn = []
    for k in range(0, 131, 10):
        cs.get("knee_angle_r").setValue(s, np.radians(k), False); model.assemble(s); model.realizePosition(s)
        o = tib.findStationLocationInAnotherFrame(s, osim.Vec3(0, 0, 0), fem); kn.append([k, o.get(0), o.get(1), o.get(2)])
    kn = np.array(kn); disp = (kn[:, 1:3] - kn[0, 1:3]) * 1000
    L = open(os.path.join(D, f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto"), encoding="utf-8").read().splitlines()
    i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); cols = L[i + 1].split("\t"); d = np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
    col = lambda name: d[:, cols.index(f"/jointset/{name}/value")]
    pel = {"tx_mm": np.ptp(col("ground_pelvis/pelvis_tx")) * 1000, "ty_mm": np.ptp(col("ground_pelvis/pelvis_ty")) * 1000,
           "tilt_deg": np.degrees(np.ptp(col("ground_pelvis/pelvis_tilt"))), "list_deg": np.degrees(np.ptp(col("ground_pelvis/pelvis_list"))),
           "rot_deg": np.degrees(np.ptp(col("ground_pelvis/pelvis_rotation"))), "add_deg": np.degrees(np.ptp(col("hip_r/hip_adduction_r"))),
           "add_media_deg": float(np.degrees(col("hip_r/hip_adduction_r").mean())), "hiprot_deg": np.degrees(np.ptp(col("hip_r/hip_rotation_r")))}
    res[pid] = {"ginocchio": kn.round(5).tolist(), "bacino": {k: round(float(v), 2) for k, v in pel.items()}}
    print(f"{pid}: centro del ginocchio da 0° a 130° si sposta di {disp[-1, 0]:+.1f} mm (avanti) e {disp[-1, 1]:+.1f} mm (verticale), massimo {np.abs(disp).max():.1f} mm · "
          f"bacino: avanti/indietro {pel['tx_mm']:.0f} mm, su/giù {pel['ty_mm']:.0f} mm, inclinazione {pel['tilt_deg']:.1f}°, laterale {pel['list_deg']:.1f}°, rotazione {pel['rot_deg']:.1f}° · "
          f"anca: adduzione {pel['add_deg']:.1f}° (media {pel['add_media_deg']:+.1f}°), rotazione {pel['hiprot_deg']:.1f}°", flush=True)
json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
