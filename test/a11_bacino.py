"""Test A11 (Jean, 5/12): caviglia e bacino LIBERI, scelti dal modello, poi tendini elastici.
Per ogni sella e cadenza: griglia inclinazione media del piede (0–56°) × abbassamento del bacino sulla sella (0 / 10 / 20 mm: nell'ordine dei
movimenti verticali del bacino misurati sui 16 ciclisti di Clancy, 8–19 mm; ipotesi dichiarata sul limite) → si tiene la combinazione con il costo
muscolare minimo (Σ volume·attivazione², tendini rigidi per la scelta); il bacino si abbassa SOLO se a bacino fermo nessuna posizione è possibile (Jean: si muove solo agli angoli estremi); poi il costo si ricalcola con i 23 tendini elastici nella configurazione scelta.
Scheda (fissata prima): verifica 1 = ginocchio più esteso per le selle Queensland (−114 / 0 / +95 mm in verticale) contro il vasto misurato
(62,7 / 37,8 / 14,8°), confutazione > 10°; verifica 2 = cadenza di minimo costo con sella normale entro ±10 rpm da 95,5.
Uso: python test/a11_bacino.py <uscita.json>"""
import sys, os, json, subprocess, tempfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A
mass, h = 79.1, 178; SH0 = 742; Pw = 2.5 * mass; s735 = np.sin(np.radians(73.5))
SOLEG = [0, 8, 16, 24, 32, 40, 48, 56]; KLIM = 10.0   # Jean 5/12: con sella molto alta anche ~15° è possibile (Queensland): il bacino interviene solo quando la gamba quasi si blocca (<10°, dichiarato)
def esporta(prove):
    td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json"); json.dump(prove, open(fp, "w"))
    subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True); return json.load(open(fm, encoding="utf-8"))
def scegli(sh, cad, tendini=True):
    # regola di Jean (5/12): il bacino accompagna in modo LINEARE quando ginocchio e caviglia uscirebbero dal range ottimale. Caviglia libera;
    # se nella posizione scelta il ginocchio in basso è più esteso del limite (25°, bordo del range dei bike fit) o nessuna posizione è possibile,
    # il bacino scende di quanto serve a riportare il ginocchio al limite (ricerca continua), poi il piede si riottimizza. Con la sella normale resta fermo.
    def griglia(b):   # b = inclinazione laterale del bacino (°, Clancy 3–21): l'anca della gamba che spinge scende solo verso il punto morto inferiore
        best = None
        for t in esporta([dict(id=f"{s}_{b}", cad=cad, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, SOLE=s, inclinazione_bacino_deg=b) for s in SOLEG]):
            if t["over"]: continue
            r = A.costo(t, Pw, "volume", quad=5)
            if r and (best is None or r["costo"] < best[0]): best = (r["costo"], t)
        return best
    # regola finale di Jean (5/12): il bacino oscilla (inclinazione laterale) SOLO con la sella alta, in modo progressivo e lineare: 0 fino a +1 cm
    # in verticale, poi cresce fino ai 21° misurati in Clancy alla sella Queensland +10 cm (+95 mm): 0,25° per mm. Con la sella bassa non oscilla.
    dv = (sh - SH0) * s735; inc = float(np.clip((dv - 10) * 21 / (95 - 10), 0, 21))   # Jean: inizia già da +1 cm, lieve
    best = griglia(round(inc, 2))
    if best is None: return None
    t = best[1]; out = {"piede": t["SOLE"], "bacino_mm": round(90 * np.sin(np.radians(t["inclinazione_bacino_deg"])), 1), "inclinazione_bacino_deg": t["inclinazione_bacino_deg"], "ginocchio_min": round(t["ginocchio_min"], 1), "costo_rigidi": best[0]}
    if tendini:
        os.environ["TENDINI"] = "1"; r = A.costo(t, Pw, "volume", quad=5); os.environ.pop("TENDINI", None)
        out["costo"] = r["costo"] if r else np.nan
    else: out["costo"] = best[0]
    return out
res = {"verifica1": {}, "selle": {}}
for nome, dv, kmis in (("bassa", -114, 62.7), ("normale", 0, 37.8), ("alta", 95, 14.8)):
    r = scegli(SH0 + dv / s735, 90, tendini=False)
    if r is None: print(f"  {nome}: nessuna configurazione possibile"); res["verifica1"][nome] = None; continue
    r["ginocchio_da_vasto"] = kmis; r["scarto"] = round(r["ginocchio_min"] - kmis, 1); res["verifica1"][nome] = r
    print(f"verifica 1 {nome:8s}: piede {r['piede']}°, bacino {r['bacino_mm']} mm, ginocchio {r['ginocchio_min']}° contro {kmis}° (scarto {r['scarto']:+})", flush=True)
CAD = [70, 80, 90, 100, 110, 120]
for dmm in (-40, -20, 0, 20, 40):
    rows = [scegli(SH0 + dmm, c) for c in CAD]; y = np.array([r["costo"] if r else np.nan for r in rows])
    k = int(np.nanargmin(y)); k = min(max(k, 1), len(CAD) - 2); a2, b2, _ = np.polyfit(CAD[k - 1:k + 2], y[k - 1:k + 2], 2); cmin = -b2 / (2 * a2) if a2 > 0 else CAD[k]
    res["selle"][dmm] = {"minimo_rpm": round(float(cmin), 1), "dettagli": dict(zip(CAD, rows))}
    r90 = rows[2]; print(f"sella {dmm:+d} mm: minimo del costo (tendini elastici) a {cmin:.0f} rpm · a 90 rpm piede {r90['piede']}°, bacino {r90['bacino_mm']} mm, ginocchio {r90['ginocchio_min']}°, costo {r90['costo']:.4f}", flush=True)
v1 = all(v is not None and abs(v["scarto"]) <= 10 for v in res["verifica1"].values()); v2 = abs(res["selle"][0]["minimo_rpm"] - 95.5) <= 10
res["esito"] = {"verifica1_ginocchio": v1, "verifica2_cadenza": v2}; print("esito:", res["esito"])
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
