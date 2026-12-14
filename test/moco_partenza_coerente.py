"""Partenza coerente (Jean 14/12, R36): dalla soluzione di una prova si tengono muscoli, tendini e controlli; angoli, velocità e accelerazioni
si prendono dal riferimento del nuovo problema (riferimento.sto, movimento misurato richiuso) e il bacino dal movimento imposto nel modello
(pred_modello.osim). Cambia solo da dove parte Moco, non il problema.
Uso (Python dell'ambiente opensim, nella cartella dell'esperimento): python test/moco_partenza_coerente.py <soluzione.sto> <uscita.sto>"""
import sys, os
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
import opensim as osim
src, out = sys.argv[1], sys.argv[2]
tr = osim.MocoTrajectory(src); tg = tr.getTime().to_numpy()
L = open("riferimento.sto").read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); R = [l for l in L[i + 1:] if l.strip()]
rc = R[0].split("\t"); RD = np.array([[float(x) for x in l.split("\t")] for l in R[1:]])
SN = tr.getStateNames(); SN = [SN[k] for k in range(len(SN))]; DN = tr.getDerivativeNames(); DN = [DN[k] for k in range(len(DN))]
cambiati = []
for j, c in enumerate(rc[1:], 1):
    if c in SN:
        v = np.interp(tg, RD[:, 0], RD[:, j]); tr.setState(c, osim.Vector(list(v))); tr.setState(c.replace("/value", "/speed"), osim.Vector(list(np.gradient(v, tg)))); cambiati.append(c)
m = osim.Model("pred_modello.osim"); m.initSystem(); cs = m.getCoordinateSet()
for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
    f = cs.get(c).getPrescribedFunction(); v = np.array([f.calcValue(osim.Vector(1, float(t))) for t in tg])
    p = f"/jointset/ground_pelvis/{c}"; tr.setState(p + "/value", osim.Vector(list(v))); tr.setState(p + "/speed", osim.Vector(list(np.gradient(v, tg)))); cambiati.append(p + "/value")
for d in DN:
    if d.endswith("/accel"):
        sp = tr.getState(d.replace("/accel", "/speed")).to_numpy(); tr.setDerivative(d, osim.Vector(list(np.gradient(sp, tg))))
tr.write(out); print(f"partenza coerente scritta in {out}: {len(cambiati)} coordinate dal riferimento e dal bacino imposto; muscoli dalla soluzione {src}")
