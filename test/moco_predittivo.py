"""Moco predittivo della pedalata (decisione di Jean, 2/12/2026: niente congetture, decide Moco). Passo 1: geometria.
Dai pedali misurati (Clancy) si ricavano centro e raggio della pedivella e la cadenza; dal movimento misurato (IK di Clancy) si esprime la
posizione del pedale nel sistema del calcagno: se il piede è agganciato, quel punto è quasi fisso (dispersione di pochi mm) e diventa il punto
di aggancio del vincolo piede–pedale. Si controlla anche che una pedivella rigida con i due pedali a 180° spieghi le posizioni misurate.
Passi successivi (stesso file, opzioni): modello con pedivella, freno e vincoli; Moco con il criterio J2; validazione su angoli, forza e attivazioni.
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/moco_predittivo.py <cartella progetto con gli zip> <cartella di lavoro con P##_modello.osim, P##_q.sto, P##_pedali.mot> <P06>"""
import sys, os, json
import numpy as np
_lib = os.path.join(os.path.dirname(sys.executable), "Library", "bin")
if os.path.isdir(_lib): os.environ["PATH"] = _lib + os.pathsep + os.environ.get("PATH", ""); os.add_dll_directory(_lib)
sys.stdout.reconfigure(encoding="utf-8")
import opensim as osim
root, W, pid = sys.argv[1:4]; os.chdir(W)
T = {"P06": (120.52, 122.9)}; t1, t2 = T.get(pid, (None, None))
ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}
tp = ped[:, 0]; w = (tp >= t1) & (tp <= t2)
P = {sd: np.c_[[ped[:, pk[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
F = {sd: np.c_[[ped[:, pk[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
lat = int(np.argmin(P["right"][w].std(0))); up = 1; fw = [q for q in range(3) if q not in (lat, up)][0]
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
geo = {}
for sd in ("right", "left"):
    cx, cy, r = circle(P[sd][w, fw], P[sd][w, up]); res = np.hypot(P[sd][w, fw] - cx, P[sd][w, up] - cy) - r
    geo[sd] = (cx, cy, r); print(f"pedale {sd}: centro pedivella ({cx * 1000:.1f}, {cy * 1000:.1f}) mm, raggio {r * 1000:.1f} mm, scarto dal cerchio RMS {res.std() * 1000:.2f} mm; asse laterale = colonna {lat}, quota laterale {P[sd][w, lat].mean() * 1000:.1f} ± {P[sd][w, lat].std() * 1000:.1f} mm")
dc = np.hypot(geo["right"][0] - geo["left"][0], geo["right"][1] - geo["left"][1]) * 1000
th = {sd: np.unwrap(np.arctan2(P[sd][w, up] - geo[sd][1], P[sd][w, fw] - geo[sd][0])) for sd in ("right", "left")}
ph = np.degrees(np.angle(np.exp(1j * (th["right"] - th["left"]))))
cad = abs(np.polyfit(tp[w], th["right"], 1)[0]) * 60 / (2 * np.pi)
print(f"centri destro e sinistro distanti {dc:.1f} mm · sfasamento tra i pedali {np.abs(ph).mean():.1f}° (atteso 180) · cadenza {cad:.1f} rpm (velocità costante: scarto {np.std(np.gradient(th['right'], tp[w])) / np.mean(np.abs(np.gradient(th['right'], tp[w]))) * 100:.1f}%)")
# coppia media alla pedivella (due gambe) = potenza / ω
Pw = sum((F[sd] * np.gradient(P[sd], tp, axis=0)).sum(1) for sd in ("right", "left")); Pw = Pw if Pw[w].mean() > 0 else -Pw
print(f"potenza ai pedali (due gambe) {Pw[w].mean():.1f} W · coppia media al freno {Pw[w].mean() / (cad * 2 * np.pi / 60):.2f} N·m")
# punto del pedale nel sistema del calcagno, lungo il giro (movimento misurato)
model = osim.Model(f"{pid}_modello.osim"); s = model.initSystem(); cs = model.getCoordinateSet(); ground = model.getGround()
tab = osim.TimeSeriesTable(f"{pid}_q.sto"); labels = list(tab.getColumnLabels()); tq = np.array(tab.getIndependentColumn())
Q = np.array([[tab.getDependentColumn(c)[k] for c in labels] for k in range(len(tq))]); rot = {c: cs.get(c).getMotionType() == 1 for c in labels}
aggancio = {}
for side, sd in (("r", "right"), ("l", "left")):
    loc = []
    for k in np.where((tq >= t1) & (tq <= t2))[0][::5]:
        for j, c in enumerate(labels):
            if cs.contains(c): cs.get(c).setValue(s, np.radians(Q[k, j]) if rot[c] else Q[k, j], False)
        model.realizePosition(s); pv = [np.interp(tq[k], tp, P[sd][:, a]) for a in range(3)]
        pl = ground.findStationLocationInAnotherFrame(s, osim.Vec3(*pv), model.getBodySet().get("calcn_" + side)); loc.append([pl.get(0), pl.get(1), pl.get(2)])
    loc = np.array(loc); aggancio[side] = loc.mean(0)
    print(f"pedale nel sistema del calcagno {side}: ({', '.join(f'{v * 1000:.1f}' for v in loc.mean(0))}) mm, dispersione ({', '.join(f'{v * 1000:.1f}' for v in loc.std(0))}) mm su {len(loc)} istanti")
pel = {c: float(Q[(tq >= t1) & (tq <= t2), labels.index(c)].mean()) for c in labels if c.startswith("pelvis")}
pel_sd = {c: float(Q[(tq >= t1) & (tq <= t2), labels.index(c)].std()) for c in labels if c.startswith("pelvis")}
print("bacino medio:", {c: round(v, 3) for c, v in pel.items()}, "· escursione (DS):", {c: round(v, 3) for c, v in pel_sd.items()})
json.dump({"pid": pid, "finestra": [t1, t2], "asse": {"laterale": lat, "su": up, "avanti": fw}, "pedivella": {sd: [round(v, 5) for v in geo[sd]] for sd in geo},
           "cadenza_rpm": round(cad, 2), "potenza_W": round(float(Pw[w].mean()), 1), "coppia_freno_Nm": round(float(Pw[w].mean() / (cad * 2 * np.pi / 60)), 3),
           "aggancio_calcagno_m": {k: [round(float(x), 5) for x in v] for k, v in aggancio.items()}, "bacino_medio": pel},
          open(f"{pid}_predittivo_geometria.json", "w", encoding="utf-8"), indent=1)
print("scritto", f"{pid}_predittivo_geometria.json")
