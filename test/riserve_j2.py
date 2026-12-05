"""Quanto lavorano le riserve (motori di aiuto sulle articolazioni) nelle 16 soluzioni MocoInverse J2 di Clancy, da cui è copiata la libreria
dei muscoli (nodo A2)? Se le riserve sono piccole rispetto ai momenti articolari, i muscoli spiegano davvero movimento e forze; se sono
grandi, la libreria è "aggiustata" dalle riserve. Momento della riserva = controllo × forza ottimale (stessi valori del codice di Clancy,
ripresi in test/moco_pilota.py: anca flessione/adduzione, ginocchio, caviglia 0,1; rotazione dell'anca 10; bacino 100).
Confronto con il momento articolare netto della libreria (test/libreria-opensim.json, stessa gamba).
Uso: python -I test/riserve_j2.py <ExampleResultsAndCode.zip> <libreria-opensim.json> <uscita.json>"""
import sys, re, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); lib = json.load(open(sys.argv[2], encoding="utf-8"))["ciclisti"]
OF = {"hip_flexion_r": 0.1, "hip_adduction_r": 0.1, "hip_rotation_r": 10, "knee_angle_r": 0.1, "ankle_angle_r": 0.1}
MOM = {"hip_flexion_r": "hip", "knee_angle_r": "knee", "ankle_angle_r": "ankle"}
out = {}
for f in sorted(x for x in z.namelist() if re.search(r"P\d\dCycling_MocoInverse_solution_J2_P\d\d_result\.sto$", x)):
    pid = re.search(r"_J2_(P\d\d)_", f).group(1)
    L = z.read(f).decode(errors="ignore").splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    c = L[i + 1].split("\t"); d = np.array([[float(v) for v in l.split("\t")] for l in L[i + 2:] if l.strip()])
    r = {}
    for coord, of in OF.items():
        j = next((k for k, n in enumerate(c) if "reserve" in n and n.endswith(coord)), None)
        if j is None: continue
        m = np.abs(d[:, j] * of); r[coord] = {"riserva_media_Nm": round(float(m.mean()), 2), "riserva_max_Nm": round(float(m.max()), 2)}
        if coord in MOM and pid in lib:
            net = np.abs(np.array(lib[pid]["momenti_Nm"][MOM[coord]])); r[coord]["momento_netto_medio_Nm"] = round(float(net.mean()), 1)
            r[coord]["quota_pct"] = round(float(m.mean() / net.mean() * 100), 2)
    out[pid] = r
    print(pid, " · ".join(f"{k.replace('_r', '')} {v['riserva_media_Nm']} N·m" + (f" ({v['quota_pct']}% del netto)" if "quota_pct" in v else "") for k, v in r.items()))
q = [v["quota_pct"] for r in out.values() for v in r.values() if "quota_pct" in v]
print(f"\nriserve su anca/ginocchio/caviglia: mediana {np.median(q):.2f}% del momento netto, massimo {np.max(q):.2f}% ({len(out)} ciclisti)")
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
