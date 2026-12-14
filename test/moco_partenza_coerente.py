"""Partenza coerente (Jean 14/12, R36): dalla soluzione di una prova col bacino fermo si tengono muscoli, tendini, controlli e la pedivella;
il bacino prende il movimento imposto dal modello (pred_modello.osim) e, nodo per nodo, anca (flessione, adduzione, rotazione), ginocchio e
caviglia cambiano DEL MINIMO (Gauss-Newton, passo di norma minima) perché il punto d'aggancio del piede resti dove era nella soluzione
(stessa molla piede-pedale, quindi stessa forza ai pedali) e il piede tenga la sua inclinazione. Cambia solo da dove parte Moco, non il problema.
14/12, prima versione: angoli dal riferimento misurato richiuso → piede a ~6 mm dal pedale del modello = ~600 N di molla finti, violazione 978.
15/12 (R38): con un terzo argomento (modello della soluzione) il punto da raggiungere è quello del VECCHIO aggancio nel vecchio modello,
mentre si muove il NUOVO aggancio del modello della cartella (punto del piede cambiato).
Uso (Python dell'ambiente opensim, nella cartella dell'esperimento): python test/moco_partenza_coerente.py <soluzione.sto> <uscita.sto> [modello_della_soluzione.osim]"""
import sys, os, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
import opensim as osim
src, out = sys.argv[1], sys.argv[2]
tr = osim.MocoTrajectory(src); tg = tr.getTime().to_numpy(); nt = len(tg)
m = osim.Model("pred_modello.osim"); m.initSystem(); cs = m.getCoordinateSet()
SN = tr.getStateNames(); SN = [SN[k] for k in range(len(SN))]; DN = tr.getDerivativeNames(); DN = [DN[k] for k in range(len(DN))]
X = {n: tr.getState(n).to_numpy().copy() for n in SN if n.endswith("/value")}
PELV = ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz")
P = {c: np.array([cs.get(c).getPrescribedFunction().calcValue(osim.Vector(1, float(t))) for t in tg]) for c in PELV}
for c in PELV: cs.get(c).setDefaultIsPrescribed(False)                    # qui il bacino si mette a mano (imposto, Simbody lo riporterebbe al valore dell'istante 0)
s = m.initSystem(); cs = m.getCoordinateSet()
path = {cs.get(i).getName(): cs.get(i).getAbsolutePathString() + "/value" for i in range(cs.getSize())}


def metti(k, extra=None):
    for n, v in X.items():
        c = n.split("/")[-2]
        try: cs.get(c).setValue(s, float(v[k]), False)
        except Exception: pass
    for c, v in (extra or {}).items(): cs.get(c).setValue(s, float(v), False)
    m.realizePosition(s)


def piede(side):
    sp = osim.PointToPointSpring.safeDownCast(m.getForceSet().get("piede_pedale_" + side)); b = sp.getBody2()                                                          # corpo 2 della molla = piede (calcn), corpo 1 = pedivella
    g = b.findStationLocationInGround(s, sp.get_point2()); R = b.getTransformInGround(s).R(); ax = R.multiply(osim.Vector3(1, 0, 0)) if hasattr(osim, "Vector3") else R.multiply(osim.Vec3(1, 0, 0))
    return np.array([g.get(0), g.get(1), g.get(2)]), np.arctan2(ax.get(1), ax.get(0))


VEC = None
if len(sys.argv) > 3:                                                       # vecchio modello: dove stava il vecchio aggancio
    VEC = osim.Model(sys.argv[3]); VEC.initSystem(); vcs = VEC.getCoordinateSet()
    for c in PELV: vcs.get(c).setDefaultIsPrescribed(False)
    vs = VEC.initSystem(); vcs = VEC.getCoordinateSet()
def piede_vecchio(k, side):
    for n_, v_ in X.items():
        try: vcs.get(n_.split("/")[-2]).setValue(vs, float(v_[k]), False)
        except Exception: pass
    VEC.realizePosition(vs); sp = osim.PointToPointSpring.safeDownCast(VEC.getForceSet().get("piede_pedale_" + side)); b = sp.getBody2()
    g = b.findStationLocationInGround(vs, sp.get_point2()); R = b.getTransformInGround(vs).R(); ax = R.multiply(osim.Vec3(1, 0, 0))
    return np.array([g.get(0), g.get(1), g.get(2)]), np.arctan2(ax.get(1), ax.get(0))
X0 = {n_: v_.copy() for n_, v_ in X.items()}
res = []
for k in range(nt):
    metti(k); tgt = {sd: (piede_vecchio(k, sd) if VEC else piede(sd)) for sd in ("r", "l")}   # piede nella soluzione (bacino fermo)
    pel = {c: P[c][k] for c in PELV}; metti(k, pel)
    for sd in ("r", "l"):
        var = [f"hip_flexion_{sd}", f"hip_adduction_{sd}", f"hip_rotation_{sd}", f"knee_angle_{sd}", f"ankle_angle_{sd}"]
        v = np.array([X[path[c]][k] for c in var]); p0, a0 = tgt[sd]

        def resid(v_):
            ex = dict(pel); ex.update(zip(var, v_)); ex[f"knee_angle_{sd}_beta"] = v_[3]   # rotula = ginocchio (accoppiamento del modello)
            metti(k, ex); g, a = piede(sd); return np.r_[(g - p0) * 1000, 50 * (a - a0)]   # mm; inclinazione del piede: 1 rad = 50 mm
        for it in range(15):
            r0 = resid(v); J = np.array([(resid(v + h) - r0) / 1e-4 for h in np.eye(5) * 1e-4]).T
            st = np.linalg.lstsq(J, -r0, rcond=None)[0]; v = v + np.clip(st, -0.1, 0.1)
            if np.abs(st).max() < 1e-7: break
        rf = resid(v); res.append((np.linalg.norm(rf[:3]), abs(rf[3]) / 50))
        for c, x in zip(var, v): X[path[c]][k] = x
        X[path[f"knee_angle_{sd}_beta"]][k] = v[3]
    for c in PELV: X[path[c]][k] = P[c][k]
cambio = {}
for n, v in X.items():
    v0 = tr.getState(n).to_numpy(); c = n.split("/")[-2]
    if not np.allclose(v, v0): cambio[c] = round(float(np.degrees(np.sqrt(np.mean((v - v0) ** 2)))) if c not in ("pelvis_tx", "pelvis_ty", "pelvis_tz") else float(np.sqrt(np.mean((v - v0) ** 2))), 3)
    tr.setState(n, osim.Vector(list(v))); tr.setState(n.replace("/value", "/speed"), osim.Vector(list(np.gradient(v, tg))))
for d in DN:
    if d.endswith("/accel"):
        sp_ = tr.getState(d.replace("/accel", "/speed")).to_numpy(); tr.setDerivative(d, osim.Vector(list(np.gradient(sp_, tg))))
tr.write(out); res = np.array(res)
rep = {"piede_dal_posto_di_prima_mm": {"mediana": round(float(np.median(res[:, 0])), 4), "massimo": round(float(res[:, 0].max()), 4)},
       "inclinazione_piede_max_gradi": round(float(np.degrees(res[:, 1].max())), 4), "cambio_RMS_gradi_o_m": cambio}
json.dump(rep, open("partenza_coerente.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(rep, ensure_ascii=False))
