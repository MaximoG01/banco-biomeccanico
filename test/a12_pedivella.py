"""Test A12 (Jean, 5/12): lunghezza della pedivella a potenza submassimale, modello di A11 (40 muscoli, caviglia libera, tendini elastici,
costo Σ volume·attivazione²). Scheda nel laboratorio (lab/ipotesi.json, nodo A12), fissata prima del calcolo di costi e potenze:
  V1 cinematica: flessione massima del ginocchio +0,9…3,4° ogni +5 mm (Ferrer-Roca 2017), caviglia quasi invariata (Barratt 2016);
  V2 quote di lavoro positivo di anca/ginocchio/caviglia tra 150 e 190 mm a 90 rpm: nessuna cambia più di 5 punti (Barratt 2016);
  V3 costo a ±5 mm entro il 5% (Ferrer-Roca 2017, Li 2025; indiretta: costo di fatica, non consumo);
  V4 il costo segue la velocità del pedale più della cadenza; la pedivella aggiunge < 0,05 di R² (McDaniel 2002; indiretta).
Sella: estensione massima della gamba uguale (Barratt 2016): sella lungo il tubo −Δpedivella; arretramento fermo; bacino fermo.
Uso: python test/a12_pedivella.py <uscita.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A, sprint40_lp as S
from a11_bacino_util import esporta
MO = A.MO; mass, h, SH0, PW = 79.1, 178, 742, 240.0
SOLEG = [0, 8, 16, 24, 32, 40, 48, 56]

def scegli(cr, cad):
    sh = SH0 - (cr - 172.5); best = None
    for t in esporta([dict(id=f"{cr}_{cad}_{s}", cad=cad, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, cr=cr, SOLE=s) for s in SOLEG]):
        if t["over"]: continue
        r = A.costo(t, PW, "volume", quad=5)
        if r and (best is None or r["costo"] < best[0]): best = (r["costo"], t)
    if best is None: return None
    t = best[1]; os.environ["TENDINI"] = "1"; r = A.costo(t, PW, "volume", quad=5); os.environ.pop("TENDINI", None)
    if r is None: return None
    out = {"pedivella": cr, "cadenza": cad, "piede": t["SOLE"], "costo": r["costo"], "velocita_pedale": round(cr / 1000 * cad * 2 * np.pi / 60, 3)}
    out.update(articolazioni(t, r["F"]))
    q = np.degrees(np.array(t["q"])); out["ginocchio_min"], out["ginocchio_max"] = round(q[:, 1].min(), 1), round(q[:, 1].max(), 1)
    out["anca_max"] = round(q[:, 0].max(), 1); out["caviglia_escursione"] = round(q[:, 2].max() - q[:, 2].min(), 1)
    return out

def articolazioni(t, F):
    """potenze articolari dai 40 muscoli: momento = −Σ F·dL/dq (bracci copiati da OpenSim), potenza = momento × velocità angolare;
    più la lunghezza di lavoro delle fibre (l/l0 media pesata sulla forza attiva, geometria a tendine rigido: approssimazione dichiarata)"""
    P = S.prepara(t, MO, 0.634); Q = np.array(t["q"]); sL = (t["Lf"] + t["Lt"]) / MO["seg_media"]
    qd = (np.roll(Q, -1, 0) - np.roll(Q, 1, 0)) / (2 * P["dt"])
    M = np.zeros((S.N, 3))
    for j, nm in enumerate(P["names"]): M -= F[j][:, None] * S.grad(MO["muscles"][nm], Q) * sL
    Pj = M * qd; pos = np.maximum(Pj, 0).mean(0); quote = pos / pos.sum() * 100
    lm = np.hypot(np.maximum(1e-4, P["L"] - P["lts"][:, None]), P["h"][:, None]) / P["l0"][:, None]
    wa = np.maximum(F, 0); lmed = float(np.sum(wa * lm) / np.sum(wa))
    vm = -P["vL"] / P["vmax"][:, None]; vmed = float(np.sum(wa * np.maximum(vm, 0)) / np.sum(wa))
    return {"quote_lavoro_pos": {"anca": round(quote[0], 1), "ginocchio": round(quote[1], 1), "caviglia": round(quote[2], 1)},
            "potenza_articolazioni_W": round(float(Pj.sum(1).mean()), 1), "l_su_l0": round(lmed, 3), "v_su_vmax": round(vmed, 3)}

res = {}
print("— A: 90 rpm, pedivelle 150–190 mm (V1, V2, V3)", flush=True)
CR = [150, 165, 167.5, 170, 172.5, 175, 177.5, 190]; res["90rpm"] = []
for cr in CR:
    r = scegli(cr, 90); res["90rpm"].append(r)
    print(f"  {cr} mm: costo {r['costo']:.4f} · piede {r['piede']}° · ginocchio {r['ginocchio_min']}–{r['ginocchio_max']}° · anca max {r['anca_max']}° · caviglia escursione {r['caviglia_escursione']}° · quote {r['quote_lavoro_pos']} · Σ articolazioni {r['potenza_articolazioni_W']} W (attesi {PW/2:.0f}) · l/l0 {r['l_su_l0']} · v/vmax {r['v_su_vmax']}", flush=True)
R = {r["pedivella"]: r for r in res["90rpm"]}
dk = (R[177.5]["ginocchio_max"] - R[167.5]["ginocchio_max"]) / 2; v1 = 0.9 <= dk <= 3.4
dq = {k: R[190]["quote_lavoro_pos"][k] - R[150]["quote_lavoro_pos"][k] for k in ("anca", "ginocchio", "caviglia")}; v2 = all(abs(x) <= 5 for x in dq.values())
c0 = R[172.5]["costo"]; d3 = [(R[167.5]["costo"] / c0 - 1) * 100, (R[177.5]["costo"] / c0 - 1) * 100]; v3 = all(abs(x) <= 5 for x in d3)
print(f"V1 ginocchio +{dk:.2f}° ogni 5 mm → {'ok' if v1 else 'CONFUTATA'}; V2 cambio quote 150→190 {dq} → {'ok' if v2 else 'CONFUTATA'}; V3 costo −5/+5 mm {d3[0]:+.1f}% / {d3[1]:+.1f}% → {'ok' if v3 else 'CONFUTATA'}", flush=True)
print("— B: 145 / 170 / 195 mm × 50–110 rpm (V4, cadenza di minimo costo)", flush=True)
res["griglia"] = []; CAD = [50, 60, 70, 80, 90, 100, 110]; res["minimi"] = {}
for cr in (145, 170, 195):
    rows = [scegli(cr, c) for c in CAD]; res["griglia"] += [r for r in rows if r]
    y = np.array([r["costo"] if r else np.nan for r in rows]); k = int(np.nanargmin(y)); k = min(max(k, 1), len(CAD) - 2)
    a2, b2, _ = np.polyfit(CAD[k - 1:k + 2], y[k - 1:k + 2], 2); cmin = -b2 / (2 * a2) if a2 > 0 else CAD[k]
    res["minimi"][cr] = {"cadenza": round(float(cmin), 1), "velocita_pedale": round(cr / 1000 * cmin * 2 * np.pi / 60, 3)}
    print(f"  {cr} mm: costo " + " · ".join(f"{c} {v:.4f}" for c, v in zip(CAD, y)) + f" → minimo {cmin:.0f} rpm, pedale {res['minimi'][cr]['velocita_pedale']} m/s", flush=True)
G = res["griglia"]; y = np.array([r["costo"] for r in G]); v = np.array([r["velocita_pedale"] for r in G]); c = np.array([r["cadenza"] for r in G]); L = np.array([r["pedivella"] for r in G])
def r2(X):
    X = np.column_stack([np.ones(len(y))] + X); b = np.linalg.lstsq(X, y, rcond=None)[0]; return 1 - np.sum((y - X @ b) ** 2) / np.sum((y - y.mean()) ** 2)
R2v, R2c, R2vL = r2([v, v ** 2]), r2([c, c ** 2]), r2([v, v ** 2, L])
v4 = R2v > R2c and (R2vL - R2v) < 0.05
print(f"V4 R² velocità del pedale {R2v:.3f} · cadenza {R2c:.3f} · velocità + pedivella {R2vL:.3f} → {'ok' if v4 else 'CONFUTATA'}", flush=True)
res["esito"] = {"V1": [round(dk, 2), v1], "V2": [dq, v2], "V3": [[round(x, 2) for x in d3], v3], "V4": [round(R2v, 3), round(R2c, 3), round(R2vL, 3), v4]}
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
