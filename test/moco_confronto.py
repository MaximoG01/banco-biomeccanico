"""Pagina di confronto (Jean 13/12: "dall'immagine non si capisce dove sbaglia"): per una soluzione di Moco predittivo,
ogni muscolo lungo il giro del PROPRIO pedale (0° = pedale in alto, 90° = avanti, 180° = in basso) contro MocoInverse J2 di Clancy,
e gli angoli contro il misurato. Stessi dati e stesso confronto per posizione della pedivella di test/moco_pred_analisi.py (V1, V3).
Solo numpy: va bene con qualsiasi Python. Scrive una pagina autonoma (dati dentro), da aprire nel browser.
Uso: python test/moco_confronto.py <cartella di lavoro> <soluzione .sto> [uscita.html]"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
W, SOL = sys.argv[1], sys.argv[2]; OUT = sys.argv[3] if len(sys.argv) > 3 else "confronto.html"
os.chdir(W); pid = "P06"; NOME = os.path.basename(os.path.abspath(W))
G = json.load(open(f"{pid}_predittivo_geometria.json", encoding="utf-8")); E = json.load(open(f"{pid}_ergometro.json", encoding="utf-8")); t1, t2 = G["finestra"]
def sto(f):
    L = open(f).read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); c = L[i + 1].split("\t")
    return c, np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
cs, S = sto(SOL); col = {c: j for j, c in enumerate(cs)}
CK = "/jointset/pedivella_perno/pedivella_angolo"; sg = E["verso"]; up = G["asse"]["su"]; av = G["asse"]["avanti"]
# angolo del pedale destro dal punto morto superiore, nel verso del moto (0 = in alto, 90 = avanti)
def dal_pms(theta): return np.mod(sg * (theta - np.pi / 2), 2 * np.pi)
C = np.array(E["centro"])
qc, Q = sto(f"{pid}_q.sto"); tq = Q[:, 0]
ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}; tp = ped[:, 0]
Pr = np.c_[[ped[:, pk[f"right_force_p{a}"]] for a in "xyz"]].T
th = np.unwrap(np.arctan2(Pr[:, up] - C[1], Pr[:, av] - C[0]))
# controllo del verso: nel tempo l'angolo dal punto morto superiore deve crescere
assert np.polyfit(tp, sg * th, 1)[0] > 0, "verso della pedivella non coerente"
NB = 72; B = (np.arange(NB) + 0.5) * 2 * np.pi / NB
def per_fase(f, y):
    o = np.argsort(f); return np.interp(B, f[o], y[o], period=2 * np.pi)
phi_p = dal_pms(S[:, col[CK + "/value"]])
def phi_mis(t): return dal_pms(np.interp(t, tp, th))
w = (tq >= t1) & (tq <= t2)
NOMI = {"addbrev": "adduttore breve", "addlong": "adduttore lungo", "addmagDist": "grande adduttore distale", "addmagIsch": "grande adduttore ischiatico",
        "addmagMid": "grande adduttore medio", "addmagProx": "grande adduttore prossimale", "bflh140": "bicipite femorale lungo", "bfsh140": "bicipite femorale breve",
        "edl": "estensore lungo delle dita", "ehl": "estensore lungo dell'alluce", "fdl": "flessore lungo delle dita", "fhl": "flessore lungo dell'alluce",
        "gaslat140": "gastrocnemio laterale", "gasmed": "gastrocnemio mediale", "glmax1": "grande gluteo 1", "glmax2": "grande gluteo 2", "glmax3": "grande gluteo 3",
        "glmed1": "medio gluteo 1", "glmed2": "medio gluteo 2", "glmed3": "medio gluteo 3", "glmin1": "piccolo gluteo 1", "glmin2": "piccolo gluteo 2", "glmin3": "piccolo gluteo 3",
        "grac": "gracile", "iliacus": "iliaco", "perbrev": "peroneo breve", "perlong": "peroneo lungo", "piri": "piriforme", "psoas": "psoas", "recfem": "retto femorale",
        "sart": "sartorio", "semimem": "semimembranoso", "semiten": "semitendinoso", "soleus": "soleo", "tfl": "tensore della fascia lata", "tibant": "tibiale anteriore",
        "tibpost": "tibiale posteriore", "vasint": "vasto intermedio", "vaslat140": "vasto laterale", "vasmed": "vasto mediale"}
# muscoli: stessi criteri di V3 (attivazione massima > 5% e curva non piatta); il sinistro spostato di 180° = angolo del SUO pedale
ac, A = sto(f"{pid}_clancy_J2.sto"); wa = (A[:, 0] >= t1) & (A[:, 0] <= t2); fa = phi_mis(A[wa, 0]); mus = []
for side, sh in (("r", 0.0), ("l", np.pi)):
    for j, c in enumerate(ac):
        if c.endswith("/activation") and f"_{side}/" in c and c in col:
            am = per_fase(np.mod(fa - sh, 2 * np.pi), A[wa, j]); ap = per_fase(np.mod(phi_p - sh, 2 * np.pi), S[:, col[c]])
            if max(am.max(), ap.max()) > 0.05 and am.std() > 1e-4 and ap.std() > 1e-4:
                k = c.split("/")[2]; base = k.rsplit("_", 1)[0]
                mus.append({"id": k, "nome": f"{NOMI.get(base, base)} {'dx' if side == 'r' else 'sx'}", "r": round(float(np.corrcoef(am, ap)[0, 1]), 3),
                            "modello": [round(float(x), 4) for x in ap], "clancy": [round(float(x), 4) for x in am]})
mus.sort(key=lambda m: m["r"])
ang = []
for side, sh in (("r", 0.0), ("l", np.pi)):
    for c, path, nome in ((f"hip_flexion_{side}", f"/jointset/hip_{side}/hip_flexion_{side}/value", "flessione dell'anca"),
                          (f"knee_angle_{side}", f"/jointset/walker_knee_{side}/knee_angle_{side}/value", "flessione del ginocchio"),
                          (f"ankle_angle_{side}", f"/jointset/ankle_{side}/ankle_angle_{side}/value", "caviglia (+ = dorsiflessione)")):
        am = per_fase(np.mod(phi_mis(tq[w]) - sh, 2 * np.pi), Q[w, qc.index(c)]); ap = per_fase(np.mod(phi_p - sh, 2 * np.pi), np.degrees(S[:, col[path]]))
        ang.append({"id": c, "nome": f"{nome} {'dx' if side == 'r' else 'sx'}", "rms": round(float(np.sqrt(np.mean((ap - am) ** 2))), 2), "r": round(float(np.corrcoef(am, ap)[0, 1]), 3),
                    "modello": [round(float(x), 2) for x in ap], "misurato": [round(float(x), 2) for x in am]})
dati = {"esperimento": NOME, "soluzione": SOL, "gradi": [round(float(np.degrees(b)), 1) for b in B], "muscoli": mus, "angoli": ang,
        "r_mediana": round(float(np.median([m["r"] for m in mus])), 3)}
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moco", "confronto_modello.html"), encoding="utf-8").read()
open(OUT, "w", encoding="utf-8").write(tpl.replace("/*DATI*/null", json.dumps(dati, ensure_ascii=False)))
print(f"{OUT}: {len(mus)} muscoli (r mediana {dati['r_mediana']}), {len(ang)} angoli")
