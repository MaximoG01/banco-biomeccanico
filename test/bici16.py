"""SPECS §4, A3: la bici di ciascuno dei 16 ciclisti di Clancy et al. 2023, ricostruita dai dati (le misure del corpo e della bici non
sono pubblicate). Movimento centrale e pedivella: cerchio descritto dal punto di applicazione al pedale destro. Centro dell'anca: posizione
media nel giro dalla soluzione Moco (test/os_posizioni.py). Altezza dell'anca in piedi: modello OpenSim scalato in posizione neutra
(centro dell'anca sopra l'origine del calcagno, circa la pianta del piede). Da qui:
- arretramento e altezza del centro dell'anca rispetto al movimento centrale (mm);
- distanza movimento centrale → centro dell'anca e suo angolo (tubo sella "effettivo");
- quella distanza in % dell'altezza dell'anca in piedi (misura simile alla % del trocantere usata negli studi sulla sella).
Va eseguito con il Python dell'ambiente conda "opensim".
Uso: python test/bici16.py <cartella progetto con gli zip> <cartella con _Pxx_senza_carichi.osim> <os-posizioni.json> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
import opensim as osim
root, D, posj, out = sys.argv[1:5]
POS = json.load(open(posj, encoding="utf-8")); LIB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "libreria-opensim.json"), encoding="utf-8"))["ciclisti"]
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
res = {}
for p in sorted(POS):
    k = int(p[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{p}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); cols = L[i + 1].split(",")
    d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}
    t = np.array(POS[p]["t"]); px = np.interp(t, d[:, 0], d[:, c["right_force_px"]]); py = np.interp(t, d[:, 0], d[:, c["right_force_py"]])
    cx, cy, rc = circle(px, py); fwd = np.sign(np.median(np.gradient(px, t)[(py - cy) > 0.8 * rc]))
    hip = np.array(POS[p]["pos"]["femur"]); hx = -(hip[:, 0].mean() - cx) * fwd; hy = hip[:, 1].mean() - cy      # hx > 0: anca dietro il movimento centrale
    m = osim.Model(os.path.join(D, f"_{p}_senza_carichi.osim")); s = m.initSystem(); m.realizePosition(s)
    fe = m.getBodySet().get("femur_r").getPositionInGround(s); ca = m.getBodySet().get("calcn_r").getPositionInGround(s)
    tib = m.getBodySet().get("tibia_r").getPositionInGround(s); ta = m.getBodySet().get("talus_r").getPositionInGround(s)
    hstand = fe.get(1) - ca.get(1); femur = np.hypot(fe.get(0) - tib.get(0), fe.get(1) - tib.get(1)); tibia = np.hypot(tib.get(0) - ta.get(0), tib.get(1) - ta.get(1))
    dist = np.hypot(hx, hy); ang = np.degrees(np.arctan2(hy, hx))
    res[p] = {"pedivella_mm": round(rc * 1000, 1), "anca_dietro_mm": round(hx * 1000, 1), "anca_sopra_mm": round(hy * 1000, 1), "mc_anca_mm": round(dist * 1000, 1),
              "angolo_tubo_effettivo_deg": round(ang, 1), "anca_in_piedi_mm": round(hstand * 1000, 1), "mc_anca_su_anca_in_piedi_pct": round(100 * dist / hstand, 1),
              "femore_mm": round(femur * 1000, 1), "tibia_mm": round(tibia * 1000, 1), "massa_kg": LIB[p]["ciclista"]["massa_kg"],
              "ginocchio_in_basso_deg": LIB[p]["ciclista"]["ginocchio_in_basso_deg"], "busto_deg": LIB[p]["ciclista"]["busto_deg"]}
    r = res[p]; print(f"{p}: pedivella {r['pedivella_mm']} mm · anca {r['anca_dietro_mm']} mm dietro e {r['anca_sopra_mm']} mm sopra il movimento centrale "
                      f"(distanza {r['mc_anca_mm']} mm, angolo {r['angolo_tubo_effettivo_deg']}°) · anca in piedi {r['anca_in_piedi_mm']} mm → {r['mc_anca_su_anca_in_piedi_pct']}% · "
                      f"femore {r['femore_mm']}, tibia {r['tibia_mm']} mm · ginocchio in basso {r['ginocchio_in_basso_deg']}°", flush=True)
v = np.array([[r["mc_anca_su_anca_in_piedi_pct"], r["angolo_tubo_effettivo_deg"], r["ginocchio_in_basso_deg"]] for r in res.values()])
print(f"intervallo dei 16: distanza movimento centrale–anca {v[:, 0].min():.1f}–{v[:, 0].max():.1f}% dell'anca in piedi · angolo {v[:, 1].min():.1f}–{v[:, 1].max():.1f}° · "
      f"correlazione con il ginocchio in basso r {np.corrcoef(v[:, 0], v[:, 2])[0, 1]:.2f}")
json.dump({"fonte": "Clancy et al. 2023: pedali misurati, soluzione Moco, modelli OpenSim scalati", "ciclisti": res}, open(out, "w", encoding="utf-8"), indent=1)
