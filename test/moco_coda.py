"""Coda dei calcoli Moco lunghi (SPECS §4, A4), a blocchi e con ripresa automatica.
Moco in questa installazione non salva le iterazioni intermedie (CasADi 3.6.5 di OpenSim è compilata senza la callback di Ipopt):
ogni lavoro si fa quindi a blocchi di N iterazioni. A fine blocco la soluzione si salva (blocco_XX.sto) e il blocco dopo riparte da lì.
Se il PC si spegne si perde al massimo il blocco in corso; al nuovo accesso (collegamento in Esecuzione automatica) la coda riprende.
Ogni ripartenza azzera la memoria interna di Ipopt (moltiplicatori, parametro di barriera): costa qualche iterazione in più, ma il criterio
di arrivo è lo stesso di Clancy (tolleranze 1e-3), quindi la qualità della soluzione finale non cambia.
Esiti: "convergito" (Ipopt Solve_Succeeded); "fermo" (costo cambiato meno dello 0,01% in ciascuno degli ultimi 2 blocchi e vincoli < 1e-3,
ma Ipopt non dichiara convergenza: è il caso di P06 da zero); "limite" (oltre max_iterazioni); "fallito" (altro stato di Ipopt o errori ripetuti).
Per fermare: pulsante "FERMA Moco" sul desktop (test/moco_stop.py: crea STOP e chiede a Moco di fermarsi dopo l'iterazione in corso salvando la soluzione;
un blocco fermato così vale come blocco salvato). Chiudere la finestra invece fa perdere il blocco in corso. Il pulsante "Riprendi Moco" (e l'accesso a Windows) cancella STOP e riparte.
Uso: python test/moco_coda.py <coda.json>
coda.json: {"blocco": 20, "max_iterazioni": 600, "lavori": [{"id": "P01", "pid": "P01", "delta": 0, "sta": 75, "partenza": ""}, ...]}
  partenza: "" = da zero (come Clancy), "clancy" = soluzione pubblicata, oppure il percorso assoluto di una soluzione .sto"""
import sys, os, re, json, time, shutil, subprocess, atexit
sys.stdout.reconfigure(encoding="utf-8")
CODA = os.path.abspath(sys.argv[1]); BASE = os.path.dirname(CODA)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOTA = os.path.join(ROOT, "test", "moco_pilota.py"); PY = sys.executable
cfg = json.load(open(CODA, encoding="utf-8")); N = int(cfg.get("blocco", 20)); MAXIT = int(cfg.get("max_iterazioni", 600))
def ora(): return time.strftime("%d/%m %H:%M")
def dico(*a):
    msg = f"[{ora()}] " + " ".join(str(x) for x in a); print(msg, flush=True)
    open(os.path.join(BASE, "coda_log.txt"), "a", encoding="utf-8").write(msg + "\n")
# una sola coda alla volta
LOCK = os.path.join(BASE, "coda.lock")
if os.path.exists(LOCK):
    old = open(LOCK).read().strip()
    out = subprocess.run(["tasklist", "/FI", f"PID eq {old}", "/NH"], capture_output=True, text=True).stdout if old.isdigit() else ""
    if old and old in out and "python" in out.lower(): print(f"coda già in corso (processo {old}): esco"); sys.exit(0)
open(LOCK, "w").write(str(os.getpid())); atexit.register(lambda: os.path.exists(LOCK) and os.remove(LOCK))
IT = re.compile(r"^\s*(\d+)r?\s+([-+0-9.eE]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s")
def leggi(log):
    t = open(log, encoding="utf-8", errors="ignore").read(); it = [m for m in (IT.match(l) for l in t.splitlines()) if m]
    st = re.search(r"stato Ipopt: (\S+) · iterazioni (\d+)", t); cl = re.search(r"obiettivo di Clancy: (\S+)", t)
    att = re.search(r"attivazioni gamba destra contro Clancy: r mediana (\S+) \(min (\S+)\), differenza media (\S+)", t)
    return {"stato": st.group(1) if st else None, "iterazioni": int(st.group(2)) if st else None,
            "obiettivo": float(it[-1].group(2)) if it else None, "inf_pr": float(it[-1].group(3)) if it else None,
            "obiettivo_iter0": float(it[0].group(2)) if it else None, "clancy": float(cl.group(1)) if cl else None,
            "r_mediana": float(att.group(1)) if att else None, "r_min": float(att.group(2)) if att else None, "diff_media": float(att.group(3)) if att else None}
dico(f"coda avviata (processo {os.getpid()}), blocchi di {N} iterazioni, {len(cfg['lavori'])} lavori")
for job in cfg["lavori"]:
    d = os.path.join(BASE, job["id"]); os.makedirs(d, exist_ok=True); sf = os.path.join(d, "stato.json")
    st = json.load(open(sf, encoding="utf-8")) if os.path.exists(sf) else {"blocchi": [], "iterazioni": 0, "esito": None, "errori": 0}
    if st["esito"]: continue
    tag = f"sella{float(job.get('delta', 0)):+.0f}"
    while True:
        if os.path.exists(os.path.join(BASE, "STOP")): dico("trovato STOP: mi fermo"); sys.exit(0)
        while True:                                                                  # un solo Moco alla volta: aspetta se ne gira già un altro (memoria)
            ps = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'moco_pilota' }).Count"],
                                capture_output=True, text=True).stdout.strip()
            if not ps.isdigit() or int(ps) == 0: break
            if os.path.exists(os.path.join(BASE, "STOP")): dico("trovato STOP: mi fermo"); sys.exit(0)
            dico(f"aspetto: {ps} altri calcoli Moco in corso"); time.sleep(60)
        k = len(st["blocchi"]) + 1
        guess = os.path.join(d, st["blocchi"][-1]["file"]) if st["blocchi"] else job.get("partenza", "")
        log = os.path.join(d, f"blocco_{k:02d}.txt"); t0 = time.time()
        dico(f"{job['id']}: blocco {k} (iterazioni fatte {st['iterazioni']}), partenza {os.path.basename(guess) if guess else 'da zero'}")
        with open(log, "w", encoding="utf-8") as fo:
            rc = subprocess.run([PY, PILOTA, ROOT, d, job["pid"], str(job.get("delta", 0)), str(job.get("sta", 75)), guess, f"max={N}"],
                                stdout=fo, stderr=subprocess.STDOUT, cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
        r = leggi(log); out = os.path.join(d, f"{job['pid']}_moco_{tag}.sto")
        if (rc != 0 or r["stato"] is None or not os.path.exists(out)) and os.path.exists(os.path.join(BASE, "STOP")):
            dico(f"{job['id']}: blocco {k} interrotto dal pulsante FERMA durante la preparazione (l'ultimo blocco salvato resta valido)"); sys.exit(0)
        if rc != 0 or r["stato"] is None or not os.path.exists(out):
            st["errori"] += 1; dico(f"{job['id']}: blocco {k} finito con errore (codice {rc}), tentativo {st['errori']}")
            if st["errori"] >= 3: st["esito"] = "fallito: errori ripetuti"; json.dump(st, open(sf, "w", encoding="utf-8"), indent=1); break
            continue
        fn = f"blocco_{k:02d}.sto"; shutil.move(out, os.path.join(d, fn))
        st["blocchi"].append(dict(r, file=fn, minuti=round((time.time() - t0) / 60, 1))); st["iterazioni"] += r["iterazioni"] or 0
        dico(f"{job['id']}: blocco {k} in {(time.time() - t0) / 60:.0f} min · {r['stato']} · costo {r['obiettivo_iter0']} → {r['obiettivo']} · vincoli {r['inf_pr']}"
             + (f" · Clancy {r['clancy']}" if r["clancy"] else ""))
        B = st["blocchi"]
        if r["stato"] in ("Solve_Succeeded", "Solved_To_Acceptable_Level"): st["esito"] = "convergito"
        elif r["stato"] not in ("Maximum_Iterations_Exceeded", "User_Requested_Stop"): st["esito"] = f"fallito: {r['stato']}"
        elif len(B) >= 3 and all(abs(B[-i]["obiettivo"] - B[-i - 1]["obiettivo"]) < 1e-4 * abs(B[-i]["obiettivo"]) for i in (1, 2)) and r["inf_pr"] < 1e-3:
            st["esito"] = "fermo: costo stabile, Ipopt non dichiara convergenza"
        elif st["iterazioni"] >= MAXIT: st["esito"] = "limite di iterazioni"
        json.dump(st, open(sf, "w", encoding="utf-8"), indent=1)
        if st["esito"]:
            shutil.copy(os.path.join(d, fn), os.path.join(d, f"{job['pid']}_finale_{tag}.sto"))
            riga = (f"{job['id']}: {st['esito']} · {st['iterazioni']} iterazioni in {len(B)} blocchi ({sum(b['minuti'] for b in B) / 60:.1f} h) · costo {r['obiettivo']}"
                    + (f" contro Clancy {r['clancy']} ({100 * (r['obiettivo'] / r['clancy'] - 1):+.2f}%)" if r["clancy"] else "")
                    + (f" · attivazioni r mediana {r['r_mediana']} (min {r['r_min']})" if r["r_mediana"] is not None else ""))
            dico(riga); open(os.path.join(BASE, "riepilogo.txt"), "a", encoding="utf-8").write(riga + "\n"); break
dico("coda finita")
