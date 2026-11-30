"""Libreria dei 16 ciclisti di Clancy et al. 2023 così come la danno OpenSim e i pedali (decisione di Jean, 30/11/2026: si tengono fissi i valori di
OpenSim, ciclista per ciclista, senza altri modelli sopra). Per ogni ciclista e ogni grado della pedivella (72 punti, 0° = punto morto superiore):
potenza misurata al pedale destro; per ciascuno dei 40 muscoli della gamba destra potenza (forza del tendine × velocità di accorciamento, da OpenSim)
e attivazione (Moco); angoli e momenti di anca, ginocchio e caviglia (OpenSim). Più le caratteristiche del ciclista.
Uso: python -I test/libreria_opensim.py <cartella progetto con gli zip> <os16.json> <uscita.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj, out = sys.argv[1:4]
sys.argv = [sys.argv[0], root, osj, os.devnull]
src = open(os.path.join(os.path.dirname(__file__), "potenza_per_grado.py"), encoding="utf-8").read().split("\nriders = sorted(OS); muscles")[0]
ns = {"__file__": os.path.join(os.path.dirname(__file__), "potenza_per_grado.py")}; exec(compile(src, "potenza_per_grado.py", "exec"), ns)
OS, crank, binned, pedal_power_bins = ns["OS"], ns["crank"], ns["binned"], ns["pedal_power_bins"]
TG = {r["id"]: r for r in json.load(open(os.path.join(os.path.dirname(__file__), "target-opensim.json"), encoding="utf-8"))["riders"]}
GEO = {g["id"]: g for g in json.loads(open(os.path.join(os.path.dirname(__file__), "geometria-ciclisti.json"), encoding="utf-8").read().replace("NaN", "null"))}
lib = {}
for p in sorted(OS):
    s = OS[p]["series"]; t = np.array(s["t"]); b, Tm = crank(p, t); muscles = sorted(s["F"])
    qd = {j: np.gradient(np.radians(np.array(s[j])), t) for j in ("hip", "knee", "ankle")}
    pot = {m: binned(b, np.array(s["F"][m]) * sum(np.array(s["ma"][m][j]) / 1000 * qd[j] for j in qd)) for m in muscles}
    att = {m: binned(b, np.array(s["a"][m])) for m in muscles}
    ang = {j: binned(b, np.array(s[j])) for j in ("hip", "knee", "ankle")}
    mom = {j: binned(b, sum(np.array(s["F"][m]) * np.array(s["ma"][m][j]) / 1000 for m in muscles)) for j in ("hip", "knee", "ankle")}
    ped = pedal_power_bins(p, t); ok = ~np.isnan(ped)
    if not ok.all(): idx = np.arange(72); ped = np.interp(idx, idx[ok], ped[ok], period=72)
    g = GEO.get(p, {}); r = TG[p]
    lib[p] = {"ciclista": {"massa_kg": round(r["mass"], 1) if r.get("mass") else None, "cadenza_rpm": round(r["cad"], 1), "potenza_W_due_gambe": round(r["power"], 1),
                           "pedivella_mm": round(r["crank"], 1), "coppia_media_gamba_Nm": round(Tm, 2), "altezza_cm": g.get("h"), "cavallo_cm": g.get("ins"),
                           "busto_deg": g.get("trunk"), "ginocchio_in_basso_deg": round(float(ang["knee"].min()), 1), "anca_media_deg": round(float(ang["hip"].mean()), 1)},
              "pedale_W": ped.round(2).tolist(), "muscoli": {m: {"W": pot[m].round(2).tolist(), "attivazione": att[m].round(4).tolist()} for m in muscles},
              "angoli_deg": {j: v.round(2).tolist() for j, v in ang.items()}, "momenti_Nm": {j: v.round(3).tolist() for j, v in mom.items()}}
    tot = sum(pot.values())
    print(f"{p}: pedale {ped.mean():6.1f} W · somma dei muscoli {tot.mean():6.1f} W · muscoli che fanno più lavoro: " +
          ", ".join(f"{m} {np.clip(pot[m], 0, None).mean():.0f} W" for m in sorted(muscles, key=lambda m: -np.clip(pot[m], 0, None).mean())[:4]))
json.dump({"fonte": "Clancy et al. 2023 (Sci Rep 13), simulazioni Moco J2 rifatte con OpenSim 4.6; pedali misurati; gamba destra; 72 punti del giro (0° = punto morto superiore)",
           "ciclisti": lib}, open(out, "w", encoding="utf-8"), separators=(",", ":"))
print(f"scritto {out}: {os.path.getsize(out) / 1024:.0f} kB")
