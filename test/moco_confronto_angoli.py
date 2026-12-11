# Confronto angolo per angolo lungo il giro: movimento inseguito (riferimento del predittivo) contro soluzione di Moco (Jean 8/12: "vedere gli
# aggiustamenti fatti durante il processo"). Uscita: tabella con scarto medio e massimo per angolo + immagine con le curve (PNG).
# Uso (Python di OpenSim, nella cartella dell'esperimento): python moco_confronto_angoli.py <riferimento.sto> <soluzione.sto> [<soluzione2.sto> ...]
import os, sys, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin"); os.environ["PATH"] = _lib + os.pathsep + os.environ["PATH"]; os.add_dll_directory(_lib)
import opensim as osim
ref = osim.TimeSeriesTable(sys.argv[1]); rl = list(ref.getColumnLabels()); rt = np.array(ref.getIndependentColumn())
ANG = [("hip_flexion", "anca flessione"), ("hip_adduction", "anca adduzione"), ("hip_rotation", "anca rotazione"), ("knee_angle", "ginocchio"), ("ankle_angle", "caviglia")]
CK = "/jointset/pedivella_perno/pedivella_angolo/value"
def fase(t, ang): return np.mod((ang - ang[0]) * np.sign(ang[-1] - ang[0]), 2 * np.pi)
out = {}; curve = {}
rk = ref.getDependentColumn(CK).to_numpy() if CK in rl else None
for sf in sys.argv[2:]:
    tr = osim.MocoTrajectory(sf); t = tr.getTime().to_numpy(); SN = tr.getStateNames(); SN = [SN[i] for i in range(len(SN))]
    ck = tr.getState(CK).to_numpy(); out[sf] = {}
    for side in ("r", "l"):
        for c, nome in ANG:
            k = next((n for n in SN if n.endswith(f"/{c}_{side}/value")), None)
            if not k or k not in rl: continue
            y = np.degrees(tr.getState(k).to_numpy()); yr = np.degrees(np.interp(t, rt, ref.getDependentColumn(k).to_numpy()))   # stesso istante (riferimento e problema vanno da 0 alla durata del giro; per angolo della pedivella sbagliava se gira all'indietro)
            d = y - yr; out[sf][f"{nome} {side}"] = {"scarto_medio_RMS_gradi": round(float(np.sqrt(np.mean(d ** 2))), 2), "scarto_massimo_gradi": round(float(np.abs(d).max()), 2)}
            curve.setdefault(f"{nome} {side}", {"riferimento": (fase(t, ck), yr)})[sf] = (fase(t, ck), y)
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open("confronto_angoli.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    nomi = [k for k in curve if k.endswith(" r")]; fig, ax = plt.subplots(len(nomi), 1, figsize=(7, 2.2 * len(nomi)), sharex=True)
    for a, k in zip(np.atleast_1d(ax), nomi):
        for et, (f, y) in curve[k].items():
            o = np.argsort(f); a.plot(np.degrees(f[o]), y[o], label=("movimento misurato (inseguito)" if et == "riferimento" else os.path.basename(et)), lw=2 if et == "riferimento" else 1.5, color="0.6" if et == "riferimento" else None)
        a.set_ylabel(k + " (°)")
    np.atleast_1d(ax)[-1].set_xlabel("posizione della pedivella (°, dall'inizio del giro)"); np.atleast_1d(ax)[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig("confronto_angoli.png", dpi=110); print("immagine: confronto_angoli.png")
except ImportError:
    print("(matplotlib non c'è: solo la tabella)")
