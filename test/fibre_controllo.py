# Controllo A (fase 0, 8/12): lunghezza normalizzata delle fibre (l/l0) nell'inverso di Clancy rifatto (converge) per tutti i muscoli,
# per vedere se il tensore della fascia lata (e altri) stanno vicino al minimo del modello (0,2 l0) anche lì.
# Uso: python fibre_controllo.py <modello_inverso.osim> <soluzione_inverso.sto> <movimento_q.sto> [t1 t2]
import os, sys, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin"); os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
import opensim as osim
mf, sf, qf = sys.argv[1:4]
m = osim.Model(mf); s = m.initSystem(); cs = m.getCoordinateSet()
tab = osim.TimeSeriesTable(qf); lab = list(tab.getColumnLabels()); tq = np.array(tab.getIndependentColumn())
Q = np.array([[tab.getDependentColumn(c)[k] for c in lab] for k in range(len(tq))])
tr = osim.MocoTrajectory(sf); t = tr.getTime().to_numpy(); SN = tr.getStateNames(); SN = [SN[i] for i in range(len(SN))]
S = {n: tr.getState(n).to_numpy() for n in SN}
mus = [m.getMuscles().get(i) for i in range(m.getMuscles().getSize())]
L = np.zeros((0, len(mus)))
for tk in t[::3]:
    s.setTime(float(tk)); row = np.array([np.interp(tk, tq, Q[:, j]) for j in range(len(lab))])
    for j, c in enumerate(lab):
        if not cs.contains(c): continue
        co = cs.get(c); v = row[j]
        if co.getMotionType() == 1 and not c.endswith("_beta"): v = np.radians(v)    # rotula: nel file di Clancy è già in radianti
        co.setValue(s, float(v), False)
    for n in SN:
        if n.startswith("/forceset/"): m.setStateVariableValue(s, n, float(np.interp(tk, t, S[n])))
    m.realizeDynamics(s)
    L = np.vstack([L, [osim.OutputDouble.safeDownCast(mu.getOutput("normalized_fiber_length")).getValue(s) for mu in mus]])
res = sorted(((float(L[:, i].min()), float(L[:, i].max()), mu.getName()) for i, mu in enumerate(mus)))
print("muscoli con la fibra più corta (minimo, massimo in l/l0) — inverso di Clancy rifatto:")
for a, b, n in res[:10]: print(f"  {n:14s} {a:.3f} – {b:.3f}")
print("tensore della fascia lata:", [(n, round(a, 3), round(b, 3)) for a, b, n in res if n.startswith("tfl")])
json.dump({n: [round(a, 3), round(b, 3)] for a, b, n in res}, open("fibre_inverso_clancy.json", "w"), indent=0)
