"""Prova A6g (ipotesi di Jean, 5/12): coordinazione reale invece di quella ideale nello sprint a 40 muscoli.
Ogni muscolo mantiene la FORMA della sua attivazione lungo il giro presa dalle simulazioni Moco di Clancy (SimulationData.zip: 6 ciclisti,
carico 50, 60–120 rpm; queste simulazioni partono dal movimento misurato, bacino compreso, e dalle forze vere ai pedali, quindi contengono
i ritardi dovuti al corpo che oscilla sul pedale); nello sprint può solo alzarne l'ampiezza (0–1). Le simulazioni coprono un giro e si
allineano al punto di massima flessione del ginocchio dei 16 ciclisti misurati. Sopra 120 rpm si usa la forma a 120 (dichiarato).
Vincolo del pedale morbido (scarto penalizzato e riportato). Stessa verifica di test/sprint40_valida.py: livello con una costante k
(lasciando fuori uno studio), cadenza ottimale, pedivella (Martin e Spirduso 2001), donne/uomini.
Uso: python test/sprint40_a6g.py <SimulationData.zip> <uscita.json>"""
import sys, os, json, re, zipfile, subprocess, tempfile
import numpy as np
from scipy.optimize import linprog
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import sprint40_lp as S
N = 72; CADS = [60, 70, 80, 90, 100, 110, 120]
zf, out = sys.argv[1], sys.argv[2]; z = zipfile.ZipFile(zf); names = [x for x in z.namelist() if not x.startswith("__MACOSX")]
MO = json.load(open(os.path.join(H, "muscoli-opensim.json"), encoding="utf-8")); MUS = list(MO["muscles"])
lib = json.load(open(os.path.join(H, "libreria-opensim.json"), encoding="utf-8"))["ciclisti"]
K0 = int(np.argmax(np.mean([lib[p]["angoli_deg"]["knee"] for p in lib], axis=0)))            # posizione del ginocchio più flesso nei 16 misurati
def leggi(f):
    L = z.read(f).decode(errors="ignore").splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    c = L[i + 1].split("\t"); return {k: j for j, k in enumerate(c)}, np.array([[float(v) for v in l.split("\t")] for l in L[i + 2:] if l.strip()])
rs = lambda y: np.interp(np.arange(N) / N, np.linspace(0, 1, len(y), endpoint=False), y, period=1)
FORME, VAR = {}, {}
for c in CADS:
    per = []
    for pid in range(1, 7):
        f = next((x for x in names if re.search(rf"Participant_{pid}/Sim_solution/qtm_50_{c}r?InverseSolution\.sto$", x)), None)
        if not f: continue
        col, d = leggi(f); kn = rs(d[:, col["/jointset/walker_knee_r/knee_angle_r/value"]]); sh = K0 - int(np.argmax(kn))
        A = {}
        for m in MUS:
            a = np.roll(rs(d[:, col[f"/forceset/{m}_r/activation"]]), sh); A[m] = a / max(a.max(), 1e-3)
        per.append(A)
    FORME[c] = {m: np.mean([A[m] for A in per], axis=0) for m in MUS}
    VAR[c] = len(per)
print("forme per cadenza (ciclisti):", VAR)
def forma(cad):
    c = min(CADS, key=lambda x: abs(x - min(max(cad, 60), 120))); return np.array([FORME[c][m] for m in MUS])
def solve(t, k=1.0, lam=1.0):
    P = S.prepara(t, MO, k); nm = len(MUS); FA, FP = S.rigidi(P, np.arange(nm)); SH = forma(t["cad"])
    PA = SH * FA * -P["vL"]; CA = -SH * FA * P["dLn"]; b = -(np.sum(-FP * P["dLn"], 0) + P["Qd"])
    # variabili: s (nm), sp (N), sm (N); max Σ s·PA − λ Σ(sp+sm) → min
    c = np.concatenate([-PA.sum(1), lam * np.ones(2 * N)])
    Aeq = np.hstack([CA.T, np.eye(N), -np.eye(N)])
    r = linprog(c, A_eq=Aeq, b_eq=b, bounds=[(0, 1)] * nm + [(0, None)] * (2 * N), method="highs")
    s = r.x[:nm]; Pw = 2 * float(s @ PA.sum(1) + np.sum(FP * -P["vL"])) / N; slack = float(np.mean(np.abs(r.x[nm:nm + N] - r.x[nm + N:])))
    r0 = linprog(-PA.sum(1), bounds=[(0, 1)] * nm, method="highs"); P0 = 2 * float(r0.x @ PA.sum(1) + np.sum(FP * -P["vL"])) / N
    return {"P": Pw, "P_senza_vincolo": P0, "scarto_vincolo": slack, "ampiezze": dict(zip(MUS, np.round(s, 3)))}
# stesse prove di sprint40_valida.py
ST = [("Martin 1997, uomini attivi", dict(mass=78, age=25, h=178), 1317, 122), ("Martin 2001, ciclisti allenati", dict(mass=74, age=28, h=178, crank=170), 1180, 120),
      ("Dorel 2005, pistard elite", dict(h=180, ins=85, mass=85, age=25), 1600, 129.8), ("Gardner 2007, pistard elite", dict(h=180, ins=85, mass=86.2, age=25), 1791, 128)]
CAD = [int(x) for x in os.environ.get("CADENZE", "80,100,115,130,145,160").split(",")]; prove = []   # CADENZE=70,...,120: solo dove ci sono le simulazioni di Clancy
for n, o, pm, co in ST:
    for c in CAD: prove.append(dict(o, id=f"{n}|{c}", cad=c))
for cr in [120, 145, 170, 195, 220]:
    for c in CAD: prove.append(dict(id=f"pedivella {cr}|{c}", cad=c, cr=cr, mass=74, age=28, h=178))
for sx, o in [("uomini", dict(sex=1, h=178, mass=75, age=22)), ("donne", dict(sex=0, h=165, mass=60, age=22, ins=77))]:
    for c in CAD: prove.append(dict(o, id=f"Winter {sx}|{c}", cad=c))
td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json")
json.dump(prove, open(fp, "w")); subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True)
mov = json.load(open(fm, encoding="utf-8")); R = {}
for t in mov:
    st, c = t["id"].split("|"); r = solve(t, 0.634); R.setdefault(st, []).append((float(c), r["P"], r["P_senza_vincolo"], r["scarto_vincolo"]))
def picco(rows, j=1):
    rows = sorted(rows); cs = np.array([r[0] for r in rows]); P = np.array([r[j] for r in rows]); k = int(np.argmax(P)); k = min(max(k, 1), len(P) - 2)
    a, b, c = np.polyfit(cs[k - 1:k + 2], P[k - 1:k + 2], 2); x = -b / (2 * a) if a < 0 else cs[k]; return float(x), float(np.polyval([a, b, c], x))
res = {"forme_ciclisti_per_cadenza": VAR, "studi": {}, "pedivella": {}}
for j, lab in ((1, "con vincolo del pedale (morbido)"), (2, "senza vincolo")):
    pk = {st: picco(v, j) for st, v in R.items()}; ratio = {n: pm / pk[n][1] for n, o, pm, co in ST}
    print(f"\n== coordinazione di Moco, {lab} ==")
    for n, o, pm, co in ST:
        k = np.exp(np.mean([np.log(ratio[m]) for m in ratio if m != n])); pred = pk[n][1] * k
        print(f"  {n:32s} previsto {pred:5.0f} W contro {pm} ({(pred / pm - 1) * 100:+.1f}%) · cadenza ottimale {pk[n][0]:.0f} contro {co} rpm")
        res["studi"].setdefault(lab, {})[n] = {"errore_pct": round((pred / pm - 1) * 100, 1), "cadenza": round(pk[n][0]), "misurata": co}
    cr = {int(s.split()[1]): pk[s] for s in pk if s.startswith("pedivella")}; best = max(v[1] for v in cr.values())
    print("  pedivella (studi: massimo a 145–170 mm, estremi circa −4%):", " · ".join(f"{c} mm {100 * cr[c][1] / best:.1f}% ({cr[c][0]:.0f} rpm)" for c in sorted(cr)))
    res["pedivella"][lab] = {c: round(100 * cr[c][1] / best, 1) for c in sorted(cr)}
    w = {s: pk[f"Winter {s}"] for s in ("uomini", "donne")}; print(f"  donne/uomini {w['donne'][1] / w['uomini'][1]:.3f} (Winter 0,668)")
sc = np.mean([r[3] for v in R.values() for r in v]); print(f"\nscarto medio del vincolo del pedale: {sc:.1f} (unità di potenza virtuale, W)")
res["scarto_vincolo_medio"] = round(float(sc), 1)
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
