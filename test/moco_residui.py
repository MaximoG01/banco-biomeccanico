# Diagnosi guidata (punto 3, Jean 7/12): su una soluzione di Moco (anche non convergita) ricalcola con OpenSim, nodo per nodo,
# ogni tipo di equazione che Moco deve rispettare, per trovare quella che resta violata quando Moco ristagna:
#   1) equilibrio delle forze per ogni coordinata: M·udot − forze applicate (muscoli, riserve, freno, peso) + Gᵀλ (pedali, rotula, bacino imposto)
#   2) equilibrio dei tendini elastici (residuo implicito di DeGroote-Fregly)
#   3) vincoli di posizione e di velocità (piedi sui pedali, rotula, bacino)
#   4) coerenza tra velocità e derivata delle posizioni (difetti di collocazione, stima con differenze finite)
# Uso (Python di OpenSim, nella cartella dell'esperimento): python moco_residui.py <modello.osim> <soluzione.sto> [uscita.json]
import os, sys, json, re
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
import opensim as osim

mf, sf = sys.argv[1], sys.argv[2]; outf = sys.argv[3] if len(sys.argv) > 3 else None
model = osim.Model(mf); s = model.initSystem(); mat = model.getMatterSubsystem(); IDS = osim.InverseDynamicsSolver(model)
SEGNO = float(os.environ.get("SEGNO_VINCOLI", "-1")); NB = model.getBodySet().getSize() + 1                                       # corpi di Simbody = corpi di OpenSim + terra
tr = osim.MocoTrajectory(sf); t = tr.getTime().to_numpy(); nt = len(t)
nomi = lambda v: [v[i] for i in range(len(v))]
SN, CN, DN, MN = nomi(tr.getStateNames()), nomi(tr.getControlNames()), nomi(tr.getDerivativeNames()), nomi(tr.getMultiplierNames())
S = {n: tr.getState(n).to_numpy() for n in SN}; C = {n: tr.getControl(n).to_numpy() for n in CN}
D = {n: tr.getDerivative(n).to_numpy() for n in DN}; L = {n: tr.getMultiplier(n).to_numpy() for n in MN}
cs_ = model.getCoordinateSet(); nu = s.getNU(); cn = [""] * nu; cpath = [""] * nu   # indice di velocità di ogni coordinata (lo si trova accendendone una alla volta)
for i in range(cs_.getSize()):
    co = cs_.get(i); s.setU(osim.Vector(nu, 0.0)); co.setSpeedValue(s, 1.0); j = int(np.argmax(np.abs(s.getU().to_numpy())))
    cn[j] = co.getName(); cpath[j] = co.getAbsolutePathString()
s.setU(osim.Vector(nu, 0.0))
ordineL = sorted(MN, key=lambda n: (int(re.match(r"lambda_cid(\d+)_p(\d+)", n).group(1)), int(re.match(r"lambda_cid(\d+)_p(\d+)", n).group(2))))
fs = model.getForceSet(); acts = model.getActuators()
musc = [model.getMuscles().get(i) for i in range(model.getMuscles().getSize())]
elast = [m for m in musc if m.getAbsolutePathString() + "/normalized_tendon_force" in S]
res_dyn = np.zeros((nt, len(cn))); res_qerr = []; res_uerr = []; res_ten = np.zeros((nt, len(elast))); lfib = np.zeros((nt, len(musc)))
print("moltiplicatori di Simbody:", s.getNMultipliers(), "nella soluzione:", len(MN))
for k in range(nt):
    s.setTime(float(t[k]))
    for n in SN:
        if n.endswith("/value") or n.endswith("/speed"):
            c = model.getComponent(n.rsplit("/", 1)[0]); co = osim.Coordinate.safeDownCast(c)
            pass                                                            # anche il bacino imposto: la soluzione ne contiene i valori
            if n.endswith("/value"): co.setValue(s, float(S[n][k]), False)
            else: co.setSpeedValue(s, float(S[n][k]))
        else:
            model.setStateVariableValue(s, n, float(S[n][k]))
    model.realizeVelocity(s)
    ctrl = model.updControls(s)
    for i in range(acts.getSize()):
        a = osim.ScalarActuator.safeDownCast(acts.get(i)); p = a.getAbsolutePathString()
        if p in C: a.setControls(osim.Vector(1, float(C[p][k])), ctrl)
    model.setControls(s, ctrl)
    for m in elast:                                                          # derivata del tendine data da Moco (variabile discreta)
        dn = m.getAbsolutePathString() + "/implicitderiv_normalized_tendon_force"
        if dn in D: m.setDiscreteVariableValue(s, "implicitderiv_normalized_tendon_force", float(D[dn][k]))
    model.realizeDynamics(s)
    res_qerr.append(np.abs(s.getQErr().to_numpy()).max() if s.getNQErr() else 0.0); res_uerr.append(np.abs(s.getUErr().to_numpy()).max() if s.getNUErr() else 0.0)
    lam = osim.Vector(s.getNMultipliers(), 0.0)
    for i, n in enumerate(ordineL[: s.getNMultipliers()]): lam.set(i, float(L[n][k]))
    bC = osim.VectorOfSpatialVec(); mC = osim.Vector()
    mat.calcConstraintForcesFromMultipliers(s, lam, bC, mC)
                 # forze dei vincoli (pedali, rotula, bacino imposto) dai moltiplicatori
    ud = osim.Vector(nu, 0.0)
    for i, p in enumerate(cpath):
        if p + "/accel" in D: ud.set(i, float(D[p + "/accel"][k]))
    r0 = IDS.solve(s, ud).to_numpy()                                        # M·udot − forze del modello (muscoli, riserve, freno, peso)
    z = osim.Vector(nu, 0.0); zb = osim.VectorOfSpatialVec(NB, osim.SpatialVec(osim.Vec3(0), osim.Vec3(0)))
    rc = IDS.solve(s, z, mC, bC).to_numpy() - IDS.solve(s, z, z, zb).to_numpy()   # − forze dei vincoli
    r = r0 + SEGNO * rc
    res_dyn[k] = r
    for j, m in enumerate(elast):
        res_ten[k, j] = osim.OutputDouble.safeDownCast(m.getOutput("implicitresidual_normalized_tendon_force")).getValue(s)
    for j, m in enumerate(musc): lfib[k, j] = osim.OutputDouble.safeDownCast(m.getOutput("normalized_fiber_length")).getValue(s)
# 4) velocità contro derivata delle posizioni (differenze finite sui nodi: stima grossolana, solo per vedere se qualcosa è fuori scala)
dif = {}
for p in cpath:
    if p + "/value" in S and p + "/speed" in S:
        dif[p.split("/")[-1]] = float(np.abs(np.gradient(S[p + "/value"], t) - S[p + "/speed"]).max())
out = {"nodi": nt,
       "equilibrio_forze_max_per_coordinata": dict(sorted({c: round(float(np.abs(res_dyn[:, i]).max()), 4) for i, c in enumerate(cn)}.items(), key=lambda x: -x[1])),
       "tendini_residuo_max": dict(sorted({m.getName(): round(float(np.nanmax(np.abs(res_ten[:, j]))), 4) for j, m in enumerate(elast)}.items(), key=lambda x: -x[1])[:10]),
       "vincoli_posizione_max": float(max(res_qerr)), "vincoli_velocita_max": float(max(res_uerr)),
       "velocita_contro_derivata_max": dict(sorted(dif.items(), key=lambda x: -x[1])[:8])}
out["fibra_normalizzata_fuori_0.5_1.5"] = {m.getName(): [round(float(lfib[:, j].min()), 3), round(float(lfib[:, j].max()), 3)] for j, m in enumerate(musc) if lfib[:, j].min() < 0.5 or lfib[:, j].max() > 1.5}
out["per_nodo"] = {c: [round(float(x), 4) for x in res_dyn[:, i]] for i, c in enumerate(cn) if c}   # nodi pari = estremi degli intervalli, dispari = punti medi (Hermite-Simpson)
pari, disp = np.abs(res_dyn[0::2]).max(), np.abs(res_dyn[1::2]).max()
out["max_estremi_intervalli"], out["max_punti_medi"] = round(float(pari), 4), round(float(disp), 4)
for k_, v in out.items():
    if k_ != "per_nodo": print(k_, v if not isinstance(v, dict) else list(v.items())[:10])
if outf: json.dump(out, open(outf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
