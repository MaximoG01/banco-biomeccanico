"""Bracci di leva dei gruppi muscolari del banco, copiati da OpenSim (16 ciclisti di Clancy, test/opensim16.py).
Per ogni gruppo e articolazione: braccio medio dei muscoli del gruppo pesato sulla forza massima (modello Moco del ciclista),
in funzione dell'angolo articolare di OpenSim, portato negli angoli del banco (anca +32,5°, ginocchio +3,9°, caviglia +5,9°:
differenza tra le medie lungo il giro) e con il segno del banco (positivo = estensore / flessore plantare).
Si adatta la parabola del banco: braccio(q) = c · (1 − amp·(q − picco)²/60²) / (stessa al riferimento), c = braccio alla posizione media.
Uso: python -I test/bracci_opensim.py <os16.json> <cartella con i modelli Moco> <uscita.json>"""
import sys, os, re, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
osj, D, out = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(osj, encoding="utf-8"))
GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"],
         "ilio": ["iliacus", "psoas"], "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"], "sart": ["sart"], "bfsh": ["bfsh140"], "addm": ["addmagIsch", "addmagDist", "addmagMid", "addmagProx"]}
JOINTS = {"glut": ["hip"], "hams": ["hip", "knee"], "vast": ["knee"], "rf": ["hip", "knee"], "ilio": ["hip"], "gast": ["knee", "ankle"], "sol": ["ankle"], "ta": ["ankle"],
          "sart": ["hip", "knee"], "bfsh": ["knee"], "addm": ["hip"]}
OFF = {"hip": 32.5, "knee": 3.9, "ankle": 5.9}; REF = {"hip": 93.0, "knee": 81.1, "ankle": 6.2}   # medie del banco (atleta predefinito, 90 rpm)
JI = {"hip": 0, "knee": 1, "ankle": 2}
def f0(pid):
    s = open(os.path.join(D, f"{pid}_CyclingModel_moco_J2_{pid}_result.osim"), encoding="utf-8").read(); F = {}
    for m in re.finditer(r'<DeGrooteFregly2016Muscle name="([A-Za-z0-9]+)_r">(.*?)</DeGrooteFregly2016Muscle>', s, re.S):
        F[m.group(1)] = float(re.search(r"<max_isometric_force>\s*([0-9.eE+-]+)", m.group(2)).group(1))
    return F
res = {}
for g, ms in GROUP.items():
    res[g] = {"c": [0, 0, 0], "s": [None, None, None], "range": {}}
    for j in JOINTS[g]:
        Q, R = [], []
        for pid, r in d.items():
            F = f0(pid); w = np.array([F.get(m, 0) for m in ms]); w = w / w.sum()
            arm = sum(wi * np.array(r["series"]["ma"][m][j]) for wi, m in zip(w, ms)) / 1000      # m, segno di OpenSim
            Q.append(np.array(r["series"][j]) + OFF[j]); R.append(-arm)                            # angolo e segno del banco
        Q, R = np.concatenate(Q), np.concatenate(R)
        a2, a1, a0 = np.polyfit(Q, R, 2); fit = np.polyval([a2, a1, a0], Q); r2 = 1 - ((R - fit) ** 2).sum() / ((R - R.mean()) ** 2).sum()
        c = float(np.polyval([a2, a1, a0], REF[j]))
        if abs(a2) > 1e-9:
            peak = -a1 / (2 * a2); A = np.polyval([a2, a1, a0], peak); amp = float(-a2 * 60 ** 2 / A)   # braccio = A·(1 − amp·(q−picco)²/60²)
        else: peak, amp = REF[j], 0.0
        res[g]["c"][JI[j]] = round(c, 4); res[g]["s"][JI[j]] = [round(float(peak), 1), round(amp, 3)]
        res[g]["range"][j] = [round(float(R.min()) * 1000, 1), round(float(R.max()) * 1000, 1), round(float(r2), 2)]
        print(f"{g:5s} {j:5s}: braccio {R.min() * 1000:6.1f} … {R.max() * 1000:6.1f} mm, alla posizione media {c * 1000:6.1f} mm · picco {peak:6.1f}° · amp {amp:6.3f} · R² {r2:.2f}")
json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
