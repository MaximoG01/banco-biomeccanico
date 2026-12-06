"""Test A12b (ipotesi di Jean, 6/12): adattamento progressivo caviglia → ginocchio → anca, guidato dalla massa muscolare (i muscoli grandi restano
nel range ottimale, i piccoli della caviglia compensano). Scheda nel laboratorio (nodo A12b), fissata prima del calcolo.
Caviglia più libera: inclinazione media del piede (SOLE), ampiezza (ankl) e fase (SPH) del suo movimento, scelte con lo stesso costo
Σ volume·attivazione² (tendini rigidi per la scelta, poi tendini elastici nella configurazione scelta). 150 / 165 / 170 / 175 / 190 mm, 90 rpm, 240 W.
Confronto: stessa prova con la caviglia di A12 (ampiezza 21°, fase 18°, solo la media libera).
Uso: python test/a12_caviglia.py <uscita.json>"""
import sys, os, json, itertools
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A, sprint40_lp as S
from a11_bacino_util import esporta
MO = A.MO; mass, h, SH0, PW = 79.1, 178, 742, 240.0
GRUPPI = {"grandi": ["glmax1", "glmax2", "glmax3", "vasint", "vaslat140", "vasmed"], "caviglia": ["soleus", "gaslat140", "gasmed", "tibant"]}

def misure(t, F):
    P = S.prepara(t, MO, 0.634); Q = np.array(t["q"]); sL = (t["Lf"] + t["Lt"]) / MO["seg_media"]
    qd = (np.roll(Q, -1, 0) - np.roll(Q, 1, 0)) / (2 * P["dt"]); M = np.zeros((S.N, 3))
    for j, nm in enumerate(P["names"]): M -= F[j][:, None] * S.grad(MO["muscles"][nm], Q) * sL
    pos = np.maximum(M * qd, 0).mean(0); quote = pos / pos.sum() * 100
    lm = np.hypot(np.maximum(1e-4, P["L"] - P["lts"][:, None]), P["h"][:, None]) / P["l0"][:, None]; wa = np.maximum(F, 0)
    lung = {}
    for g, ms in GRUPPI.items():
        ix = [P["names"].index(m) for m in ms]; lung[g] = round(float(np.sum(wa[ix] * lm[ix]) / np.sum(wa[ix])), 4)
    lung_m = {m: round(float(np.sum(wa[j] * lm[j]) / max(np.sum(wa[j]), 1e-9)), 4) for j, m in enumerate(P["names"]) if m in sum(GRUPPI.values(), [])}
    q = np.degrees(Q)
    return {"quote": {"anca": round(quote[0], 1), "ginocchio": round(quote[1], 1), "caviglia": round(quote[2], 1)}, "l_su_l0": lung, "l_su_l0_muscoli": lung_m,
            "caviglia_escursione": round(q[:, 2].max() - q[:, 2].min(), 1), "ginocchio_max": round(q[:, 1].max(), 1), "anca_max": round(q[:, 0].max(), 1)}

def prova(cr, libera):
    sh = SH0 - (cr - 172.5)
    if libera: comb = list(itertools.product([16, 20, 24, 28, 32], [11, 16, 21, 26, 31], [0, 18, 36]))
    else: comb = [(s, 21, 18) for s in (16, 20, 24, 28, 32)]
    mov = esporta([dict(id=f"{cr}_{s}_{a}_{f}", cad=90, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, cr=cr, SOLE=s, ankl=a, SPH=f) for s, a, f in comb])
    best = None
    for t in mov:
        if t["over"]: continue
        r = A.costo(t, PW, "volume", quad=5)
        if r and (best is None or r["costo"] < best[0]): best = (r["costo"], t)
    t = best[1]; os.environ["TENDINI"] = "1"; r = A.costo(t, PW, "volume", quad=5); os.environ.pop("TENDINI", None)
    out = {"pedivella": cr, "piede_medio": t["SOLE"], "ampiezza": t["ankl"], "fase": t["SPH"], "costo": r["costo"]}; out.update(misure(t, r["F"])); return out

res = {"A12": [], "libera": []}
for cr in (150, 165, 170, 175, 190):
    for k, lib in (("A12", False), ("libera", True)):
        o = prova(cr, lib); res[k].append(o)
        print(f"{k:6s} {cr} mm: piede {o['piede_medio']}° ampiezza {o['ampiezza']}° fase {o['fase']}° · costo {o['costo']:.5f} · escursione caviglia {o['caviglia_escursione']}° · ginocchio max {o['ginocchio_max']}° · anca max {o['anca_max']}° · quote {o['quote']} · l/l0 {o['l_su_l0']}", flush=True)
L = {k: {o["pedivella"]: o for o in v} for k, v in res.items()}; E = {}
for k in ("A12", "libera"):
    d = L[k]; dg = abs(d[190]["l_su_l0"]["grandi"] - d[150]["l_su_l0"]["grandi"]); dc = abs(d[190]["l_su_l0"]["caviglia"] - d[150]["l_su_l0"]["caviglia"])
    esc = {c: d[c]["caviglia_escursione"] for c in d}; dq = d[190]["quote"]["anca"] - d[150]["quote"]["anca"]
    E[k] = {"P1_dl_grandi": round(dg, 4), "P1_dl_caviglia": round(dc, 4), "P1": dg < dc,
            "P2_esc_165_175": round(abs(esc[175] - esc[165]), 1), "P2_190_max": esc[190] == max(esc.values()), "P2": abs(esc[175] - esc[165]) <= 3 and esc[190] == max(esc.values()),
            "P3_quota_anca_150_190": round(dq, 1), "P3": abs(dq) <= 5}
    print(k, E[k], flush=True)
res["esito"] = E
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
