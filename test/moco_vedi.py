# Guarda una soluzione di Moco nel visualizzatore 3D di OpenSim (Simbody): python moco_vedi.py <modello.osim> <soluzione.sto>
# (Jean 7/12: "c'è modo di creare il modello visuale per capire che fa?"). Si chiude con la finestra.
# Solo per guardare: alla copia del modello si aggiungono forme della bici (pedivella, pedali, movimento centrale, sella indicativa);
# il modello usato da Moco non cambia.
import os, sys
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin"); os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
import opensim as osim
mf, sf = sys.argv[1], sys.argv[2]
geo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati", "opensim_geometria")   # ossa (file .vtp) dal repository pubblico opensim-models
if os.path.isdir(geo): osim.ModelVisualizer.addDirToGeometrySearchPaths(geo)
model = osim.Model(mf); tr = osim.MocoTrajectory(sf)
crank = model.updBodySet().get("pedivella")
def forma(corpo, nome, g, pos, colore):
    fr = osim.PhysicalOffsetFrame(nome, corpo, osim.Transform(osim.Vec3(*pos))); corpo.addComponent(fr)
    g.setColor(osim.Vec3(*colore)); fr.attachGeometry(g)
grigio, nero, rosso = (0.35, 0.35, 0.35), (0.1, 0.1, 0.1), (0.8, 0.15, 0.1)
forma(crank, "vis_movimento_centrale", osim.Cylinder(0.025, 0.07), (0, 0, 0), nero)
for nome in ("piede_pedale_r", "piede_pedale_l"):                         # pedivelle e pedali dove sono gli agganci dei piedi
    loc = None
    if model.getConstraintSet().contains(nome):
        c = osim.PointConstraint.safeDownCast(model.getConstraintSet().get(nome)); loc = c.get_location_body_1()
    elif model.getForceSet().contains(nome):
        c = osim.PointToPointSpring.safeDownCast(model.getForceSet().get(nome)); loc = c.get_point1()
    if loc is None: continue
    p = np.array([loc.get(i) for i in range(3)])
    for k in range(1, 10): forma(crank, f"vis_{nome}_braccio{k}", osim.Sphere(0.012), tuple(p * np.array([k / 10, k / 10, 0])), grigio)
    forma(crank, f"vis_{nome}_perno", osim.Cylinder(0.008, 0.05), tuple(p), nero)        # perno: è sulla pedivella
    lato = nome[-1]; q = c.get_location_body_2() if model.getConstraintSet().contains(nome) else c.get_point2()   # pedale: segue il PIEDE (gira sul perno
    forma(model.updBodySet().get("calcn_" + lato), f"vis_{nome}_pedale", osim.Brick(osim.Vec3(0.05, 0.008, 0.04)),   # insieme al piede, come con le cinghie)
          tuple(q.get(i) for i in range(3)), rosso)                       # (7/12: prima era attaccato alla pedivella e sembrava rigido: errore della sola vista)
SN = tr.getStateNames(); SN = [SN[i] for i in range(len(SN))]
def media(c):
    k = f"/jointset/ground_pelvis/{c}/value"; return float(np.mean(tr.getState(k).to_numpy())) if k in SN else 0.0
sella = (media("pelvis_tx") - 0.02, media("pelvis_ty") - 0.12, media("pelvis_tz"))   # sella INDICATIVA: sotto il bacino medio (non misurata)
forma(model.updGround(), "vis_sella", osim.Brick(osim.Vec3(0.12, 0.012, 0.06)), sella, nero)
model.finalizeConnections(); model.initSystem()
tab = tr.exportToStatesTable()
osim.VisualizerUtilities.showMotion(model, tab)
