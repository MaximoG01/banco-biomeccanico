"""Test A10 (Jean, 5/12): caviglia LIBERA, scelta dal modello. Per ogni sella e cadenza si prova una griglia di inclinazioni medie del piede
e si tiene quella con il costo muscolare minimo (Σ volume·attivazione², 40 muscoli, 2,5 W/kg, tendini rigidi per velocità, vincolo del pedale,
inerzie di Winter, bacino fermo). Gli angoli vengono solo da ossa, articolazioni e muscoli.
Scheda (fissata prima):
  verifica 1 = ginocchio più esteso previsto per le selle Queensland (−114 / 0 / +95 mm in verticale) contro quello ricavato dalla lunghezza
               misurata del vasto laterale (62,7 / 37,8 / 14,8°); confutazione: scarto > 10°;
  verifica 2 = cadenza di minimo costo con sella normale entro ±10 rpm da 95,5 (cadenza libera Queensland);
  uso        = sella ±20 e ±40 mm lungo il tubo (bike fit reale): cadenza di minimo costo e piede scelto.
Uso: python test/a10_caviglia.py <uscita.json>"""
import sys, os, json, subprocess, tempfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A
mass, h = 79.1, 178; SH0 = 742; Pw = 2.5 * mass; s735 = np.sin(np.radians(73.5))
SOLEG = [0, 8, 16, 24, 32, 40, 48, 56]
def esporta(prove):
    td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json"); json.dump(prove, open(fp, "w"))
    subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True); return json.load(open(fm, encoding="utf-8"))
def scegli(sh, cad):
    mov = esporta([dict(id=f"{s}", cad=cad, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, SOLE=s) for s in SOLEG]); rows = []   # sh vale solo insieme a setback (geom del banco)
    for t in mov:
        r = A.costo(t, Pw, "volume", quad=5) if not t["over"] else None
        rows.append((t["SOLE"], r["costo"] if r else np.inf, t["ginocchio_min"]))
    k = int(np.argmin([x[1] for x in rows])); best = rows[k]
    if 0 < k < len(rows) - 1 and np.isfinite(rows[k - 1][1]) and np.isfinite(rows[k + 1][1]):      # rifinitura con parabola
        x = [rows[k + i][0] for i in (-1, 0, 1)]; y = [rows[k + i][1] for i in (-1, 0, 1)]; a, b, c = np.polyfit(x, y, 2)
        if a > 0: s = -b / (2 * a); kn = np.interp(s, [r[0] for r in rows], [r[2] for r in rows]); return s, float(np.polyval([a, b, c], s)), float(kn)
    return best
res = {"verifica1": {}, "selle": {}}
print("verifica 1: selle Queensland a 90 rpm, piede scelto dal modello")
for nome, dv, kmis in (("bassa", -114, 62.7), ("normale", 0, 37.8), ("alta", 95, 14.8)):
    s, cst, kn = scegli(SH0 + dv / s735, 90)
    res["verifica1"][nome] = {"piede": round(float(s), 1), "ginocchio_previsto": round(kn, 1), "ginocchio_da_vasto": kmis, "scarto": round(kn - kmis, 1)}
    print(f"  {nome:8s} piede {s:5.1f}° · ginocchio più esteso previsto {kn:5.1f}° contro {kmis}° dal vasto misurato (scarto {kn - kmis:+.1f}°)", flush=True)
CAD = [70, 80, 90, 100, 110, 120]
for dmm in (-40, -20, 0, 20, 40):
    y, sc, kn = [], [], []
    for c in CAD:
        s, cst, k = scegli(SH0 + dmm, c); y.append(cst); sc.append(s); kn.append(k)
    y = np.array(y, float); k = int(np.nanargmin(y)); k = min(max(k, 1), len(CAD) - 2); a2, b2, _ = np.polyfit(CAD[k - 1:k + 2], y[k - 1:k + 2], 2)
    cmin = -b2 / (2 * a2) if a2 > 0 else CAD[k]
    res["selle"][dmm] = {"minimo_rpm": round(float(cmin), 1), "costo": dict(zip(CAD, [round(float(v), 5) for v in y])), "piede": dict(zip(CAD, [round(float(v), 1) for v in sc])), "ginocchio_min": dict(zip(CAD, [round(float(v), 1) for v in kn]))}
    print(f"sella {dmm:+d} mm: minimo del costo a {cmin:.0f} rpm · piede scelto {sc[2]:.1f}° a 90 rpm · ginocchio più esteso {kn[2]:.1f}° · costo a 90 rpm {y[2]:.4f}", flush=True)
v1 = all(abs(v["scarto"]) <= 10 for v in res["verifica1"].values()); v2 = abs(res["selle"][0]["minimo_rpm"] - 95.5) <= 10
res["esito"] = {"verifica1_ginocchio": v1, "verifica2_cadenza": v2}; print("esito:", res["esito"])
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
