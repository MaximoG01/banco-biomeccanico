"""Test A9 sulle tre selle Queensland (88 / 100 / 110% dell'altezza del grande trocantere; Riveros-Matthey et al. 2026, doi 10.1098/rsif.2026.0006).
Scheda (fissata prima): la cadenza di minimo costo muscolare (Σ volume·attivazione², tendini elastici, 2,5 W/kg) deve SCENDERE alzando la sella
(cadenza libera misurata: bassa 101,9, normale 95,5, alta 78,3 rpm); sella normale entro ±10 rpm da 95,5.
Sella nel banco: normale = sella predefinita (742 mm lungo il tubo); bassa −12% e alta +10% dell'altezza del trocantere media dei soggetti
(94,7 cm), cioè −114 e +95 mm in verticale, divisi per il seno dell'angolo del tubo (73,5°).
Caviglia (dai dati, non ipotizzata): dal file Queensland la lunghezza misurata del vasto laterale (muscolo + tendine) per sella → di quanto cambia
l'angolo minimo del ginocchio (formula del vasto laterale di OpenSim, dipende solo dal ginocchio) → nel banco si cerca l'inclinazione media del piede
che dà lo stesso cambio. Bacino fermo (limite dichiarato).
Uso: python test/a9_selle.py <file .mat Queensland> <uscita.json>"""
import sys, os, json, subprocess, tempfile
import numpy as np, scipy.io as sio
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ["TENDINI"] = "1"
import a9_lavoro as A
m = sio.loadmat(sys.argv[1], squeeze_me=True, struct_as_record=False); out = sys.argv[2]
SOG = [f"Subject{i}" for i in range(1, 13)]; SEL = ["LowSaddle", "NormalSaddle", "HighSaddle"]
# 1) lunghezza misurata del vasto laterale: minimo sul giro (ginocchio più esteso), media sui giri e su 65–95 rpm
def lmin(s, sel):
    v = [np.nanmean(np.nanmin(np.asarray(getattr(getattr(getattr(getattr(m["MTU_Length"], s), sel), f"rpm{c}"), "vastus_lateralis_mtu_lengh"), float), axis=1)) for c in (65, 80, 95)]
    return float(np.mean(v))
dL = {sel: float(np.median([lmin(s, sel) - lmin(s, "NormalSaddle") for s in SOG])) for sel in SEL}
MO = A.MO; vl = MO["muscles"]["vaslat140"]
L = lambda q: sum(c * q ** e[0] for e, c in zip(vl["terms"], vl["coef"]))
def esporta(prove):
    td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json"); json.dump(prove, open(fp, "w"))
    subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True); return json.load(open(fm, encoding="utf-8"))
mass, h = 79.1, 178; SH0 = 742; DSH = {"LowSaddle": -114 / np.sin(np.radians(73.5)), "NormalSaddle": 0.0, "HighSaddle": 95 / np.sin(np.radians(73.5))}
base = esporta([dict(id="n", cad=90, mass=mass, h=h, age=35, sh=SH0)])[0]; k0 = base["ginocchio_min"]; S0 = base["SOLE"]
# angolo minimo del ginocchio atteso per sella: L(k) = L(k0) + ΔL (lunghezze del modello generico; i soggetti sono di taglia simile al banco)
gr = np.radians(np.linspace(0, 130, 1301)); Lg = np.array([L(q) for q in gr])
target = {sel: float(np.degrees(np.interp(L(np.radians(k0)) + dL[sel], Lg, gr))) for sel in SEL}
print("vasto laterale misurato, scarto della lunghezza minima dalla sella normale (mm):", {k: round(v * 1000, 1) for k, v in dL.items()})
print("ginocchio più esteso atteso (°):", {k: round(v, 1) for k, v in target.items()}, "· banco sella normale", round(k0, 1))
SOLE = {"NormalSaddle": S0}
for sel in ("LowSaddle", "HighSaddle"):
    lo, hi = -10.0, 70.0
    for _ in range(12):
        mid = (lo + hi) / 2; r = esporta([dict(id="x", cad=90, mass=mass, h=h, age=35, sh=SH0 + DSH[sel], SOLE=mid)])[0]
        if r["ginocchio_min"] < target[sel]: lo = mid
        else: hi = mid
    SOLE[sel] = (lo + hi) / 2
    r = esporta([dict(id="x", cad=90, mass=mass, h=h, age=35, sh=SH0 + DSH[sel], SOLE=SOLE[sel])])[0]
    print(f"{sel}: sella {SH0 + DSH[sel]:.0f} mm, inclinazione media del piede {SOLE[sel]:.1f}° (normale {S0:.1f}°), ginocchio più esteso {r['ginocchio_min']:.1f}° (atteso {target[sel]:.1f}°), gamba troppo tesa: {r['over']}")
CAD = [60, 70, 80, 90, 100, 110, 120]; Pw = 2.5 * mass; res = {"dL_mm": dL, "ginocchio_atteso": target, "SOLE": SOLE, "selle": {}}
SSC = {"LowSaddle": 101.9, "NormalSaddle": 95.5, "HighSaddle": 78.3}
for sel in SEL:
    mov = esporta([dict(id=f"{sel}{c}", cad=c, mass=mass, h=h, age=35, sh=SH0 + DSH[sel], SOLE=SOLE[sel]) for c in CAD])
    y = []
    for t in mov:
        r = A.costo(t, Pw, "volume", quad=5); y.append(r["costo"] if r else np.nan)
    y = np.array(y); k = int(np.nanargmin(y)); k = min(max(k, 1), len(CAD) - 2); a2, b2, _ = np.polyfit(CAD[k - 1:k + 2], y[k - 1:k + 2], 2)
    cmin = -b2 / (2 * a2) if a2 > 0 else CAD[k]
    res["selle"][sel] = {"costo": dict(zip(CAD, [round(float(v), 5) for v in y])), "minimo_rpm": round(float(cmin), 1), "cadenza_libera": SSC[sel]}
    print(f"{sel:13s} minimo del costo a {cmin:.0f} rpm (cadenza libera misurata {SSC[sel]}) · costo " + " · ".join(f"{c}:{v:.4f}" for c, v in zip(CAD, y)), flush=True)
mn = [res["selle"][s]["minimo_rpm"] for s in SEL]
res["esito"] = {"verso_giusto": bool(mn[0] > mn[1] > mn[2]), "normale_entro_10": bool(abs(mn[1] - 95.5) <= 10)}
print("esito:", res["esito"])
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
