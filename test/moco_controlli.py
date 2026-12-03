"""Controlli automatici su un lavoro Moco dopo il primo blocco (piano del 3/12/2026: trovare gli errori prima di spendere ore di PC).
1) potenza: media della somma dei 40 muscoli (gamba destra) contro potenza misurata al pedale destro × carico, scarto ≤ max(5 W, 15%)
   (al primo blocco i vincoli non sono ancora rispettati del tutto: per questo la tolleranza non è più stretta);
2) rotula: nel movimento del lavoro la coordinata accoppiata knee_angle_r_beta deve essere l'angolo del ginocchio in radianti (scarto ≤ 0,01 rad);
3) ginocchio dentro 0–150°;
4) costo ≤ 1,2 × costo dell'ultimo blocco della base dello stesso ciclista × carico² (se la base c'è).
La potenza dei muscoli viene da test/esperimenti_moco.py (verificato sulla base P06 contro Clancy: r 0,997).
Uso (per provarlo): python test/moco_controlli.py <cartella progetto con gli zip> <cartella della coda> <lavoro>"""
import sys, os, json, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def leggi_sto(f):
    L = open(f, encoding="utf-8", errors="ignore").read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip().lower() == "endheader")
    c = L[i + 1].split("\t"); return c, np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()])
def controlla(root, base, jid, py=sys.executable):
    root, base = os.path.abspath(root), os.path.abspath(base)                     # percorsi assoluti (il 3/12 un percorso relativo dava un falso "scartato")
    job = next(j for j in json.load(open(os.path.join(base, "coda.json"), encoding="utf-8"))["lavori"] if j["id"] == jid)
    pid, delta, car = job["pid"], float(job.get("delta", 0)), float(job.get("carico", 1)); d = os.path.join(base, jid); motivi, det = [], {}
    qf = os.path.join(d, f"{pid}_q_sella{delta:+.0f}.sto" if delta != 0 else f"{pid}_q.sto")
    if os.path.exists(qf):
        c, q = leggi_sto(qf); kn = q[:, c.index("knee_angle_r")]; be = q[:, c.index("knee_angle_r_beta")]
        det["rotula_scarto_rad"] = round(float(np.abs(be - np.radians(kn)).max()), 4); det["ginocchio_deg"] = [round(float(kn.min()), 1), round(float(kn.max()), 1)]
        if det["rotula_scarto_rad"] > 0.01: motivi.append(f"rotula incoerente col ginocchio (scarto {det['rotula_scarto_rad']} rad)")
        if kn.min() < 0 or kn.max() > 150: motivi.append(f"ginocchio fuori 0–150° ({det['ginocchio_deg']})")
    else: motivi.append("manca il file del movimento")
    st = json.load(open(os.path.join(d, "stato.json"), encoding="utf-8")); costo = st["blocchi"][-1]["obiettivo"] if st["blocchi"] else None
    sb = os.path.join(base, pid, "stato.json")
    if costo and os.path.exists(sb) and jid != pid:
        bb = json.load(open(sb, encoding="utf-8"))["blocchi"]
        if bb:
            det["costo"], det["costo_base"] = costo, bb[-1]["obiettivo"]
            lim = 1.2 * bb[-1]["obiettivo"] * car ** 2                                 # lo sforzo cresce circa col quadrato delle forze: con carico ×c la soglia è ×c²
            if costo > lim: motivi.append(f"costo {costo:.1f} oltre il limite {lim:.1f} (1,2 × base × carico²)")
    out = os.path.join(d, "_controllo.json")
    if os.path.exists(out): os.remove(out)
    subprocess.run([py, os.path.join(HERE, "esperimenti_moco.py"), root, base, out, jid], capture_output=True, text=True, cwd=root)
    try:
        r = json.load(open(out, encoding="utf-8"))[jid]; ped = float(np.mean(r["pedale_W"])); mus = float(np.sum([np.mean(v["W"]) for v in r["muscoli"].values()]))
        det["pedale_W"], det["muscoli_W"] = round(ped, 1), round(mus, 1)
        if abs(mus - ped) > max(5.0, 0.15 * abs(ped)): motivi.append(f"potenza dei muscoli {mus:.1f} W contro pedale {ped:.1f} W")
    except Exception as e: motivi.append(f"analisi della potenza non riuscita ({str(e)[:80]})")
    return not motivi, motivi, det
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ok, motivi, det = controlla(sys.argv[1], sys.argv[2], sys.argv[3])
    print("CONTROLLI SUPERATI" if ok else "SCARTATO: " + "; ".join(motivi)); print(det)
