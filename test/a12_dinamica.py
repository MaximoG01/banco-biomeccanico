"""A12, dinamica (Jean, 6/12: "in teoria l'adattamento va caviglia → ginocchio → anca, progressivo"). Per 150 / 170 / 190 mm a 90 rpm, 240 W:
(1) quanto costa ogni inclinazione del piede (la caviglia è l'unico grado di libertà del modello con anca ferma: ginocchio e anca seguono
    dalla geometria) → la caviglia si adatta o no?;
(2) potenze articolari per fase come Barratt 2016: estensione (velocità angolare verso l'estensione) e flessione, media sul giro (W),
    più il momento massimo di estensione di ogni articolazione.
Uso: python test/a12_dinamica.py <uscita.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A, sprint40_lp as S
from a11_bacino_util import esporta
MO = A.MO; mass, h, SH0, PW = 79.1, 178, 742, 240.0
SOLEG = [0, 8, 16, 24, 32, 40, 48, 56]; ART = ("anca", "ginocchio", "caviglia")
def fasi(t, F):
    P = S.prepara(t, MO, 0.634); Q = np.array(t["q"]); sL = (t["Lf"] + t["Lt"]) / MO["seg_media"]
    qd = (np.roll(Q, -1, 0) - np.roll(Q, 1, 0)) / (2 * P["dt"]); M = np.zeros((S.N, 3))
    for j, nm in enumerate(P["names"]): M -= F[j][:, None] * S.grad(MO["muscles"][nm], Q) * sL
    Pj = M * qd; ext = qd < 0                       # banco/OpenSim: anca e ginocchio flessione +, caviglia dorsiflessione + → estensione = q̇ < 0
    out = {}
    for k, a in enumerate(ART):
        out[a] = {"estensione_W": round(float(np.mean(Pj[:, k] * ext[:, k])), 1), "flessione_W": round(float(np.mean(Pj[:, k] * ~ext[:, k])), 1),
                  "momento_estensore_max_Nm": round(float(-M[:, k].min()), 1), "escursione_deg": round(float(np.degrees(Q[:, k].max() - Q[:, k].min())), 1),
                  "vel_estensione_media_deg_s": round(float(np.degrees(-qd[ext[:, k], k].mean())), 1)}
    return out
res = {}
for cr in (150, 170, 190):
    sh = SH0 - (cr - 172.5); costi = {}; best = None
    for t in esporta([dict(id=f"{cr}_{s}", cad=90, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, cr=cr, SOLE=s) for s in SOLEG]):
        if t["over"]: costi[t["SOLE"]] = None; continue
        os.environ["TENDINI"] = "1"; r = A.costo(t, PW, "volume", quad=5); os.environ.pop("TENDINI", None)
        costi[t["SOLE"]] = round(r["costo"], 5) if r else None
        if r and (best is None or r["costo"] < best[0]): best = (r["costo"], t, r)
    c0 = best[0]; rel = {s: (round((v / c0 - 1) * 100, 1) if v else None) for s, v in costi.items()}
    res[cr] = {"piede_scelto": best[1]["SOLE"], "costo_per_piede_pct": rel, "fasi": fasi(best[1], best[2]["F"])}
    print(f"{cr} mm: piede scelto {best[1]['SOLE']}° · costo rispetto al minimo per piede " + " ".join(f"{s}°:{v:+.1f}%" if v is not None else f"{s}°:—" for s, v in rel.items()), flush=True)
    for a, v in res[cr]["fasi"].items(): print(f"    {a:9s} estensione {v['estensione_W']:6.1f} W · flessione {v['flessione_W']:6.1f} W · momento estensore max {v['momento_estensore_max_Nm']:5.1f} N·m · escursione {v['escursione_deg']:5.1f}° · vel. estensione {v['vel_estensione_media_deg_s']:6.1f}°/s", flush=True)
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
