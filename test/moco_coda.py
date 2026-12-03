"""Coda dei calcoli Moco lunghi (SPECS §4, A4), a blocchi e con ripresa automatica.
Moco in questa installazione non salva le iterazioni intermedie (CasADi 3.6.5 di OpenSim è compilata senza la callback di Ipopt):
ogni lavoro si fa quindi a blocchi di N iterazioni. A fine blocco la soluzione si salva (blocco_XX.sto) e il blocco dopo riparte da lì.
Se il PC si spegne si perde al massimo il blocco in corso; al nuovo accesso (collegamento in Esecuzione automatica) la coda riprende.
Ogni ripartenza azzera la memoria interna di Ipopt (moltiplicatori, parametro di barriera): costa qualche iterazione in più, ma il criterio
di arrivo è lo stesso di Clancy (tolleranze 1e-3), quindi la qualità della soluzione finale non cambia.
Ripartenza (1/12/2026): Ipopt di norma sposta il punto di partenza di 0,01 dai limiti; metà delle attivazioni sta proprio sul limite (0,01),
quindi ogni ripartenza le raddoppiava (costo +0,2%, vincoli violati 2,5) e il blocco rifaceva le stesse iterazioni. Per i blocchi che partono
da una soluzione salvata (vincoli < 1e-2) si scrive ipopt.opt nella cartella di lavoro (Ipopt lo legge da solo): spinta dai limiti 1e-8, barriera
monotona da 1e-5 (3/12: con quella adattiva la barriera saltava a 1 e la soluzione divergeva)
(solo opzioni che conosce anche il vecchio Ipopt dentro Simbody, che legge lo stesso file: slack_bound_push lo fa fallire).
Il criterio di arrivo non cambia. I blocchi da zero restano con le impostazioni di Clancy.
Esiti: "convergito" (Ipopt Solve_Succeeded o Solved_To_Acceptable_Level, criterio di Clancy); "limite" (oltre max_iterazioni);
"fallito" (altro stato di Ipopt o errori ripetuti). Il costo fermo non basta più per chiudere (decisione di Jean: niente scorciatoie sulla qualità).
Finché la coda gira il PC non va in standby da solo e lo schermo resta acceso (SetThreadExecutionState: con lo standby moderno di Windows lo schermo spento per inattività fermava i calcoli). Chiudere il coperchio lo mette comunque in pausa.
Per fermare: pulsante "FERMA Moco" sul desktop (test/moco_stop.py: crea STOP e chiede a Moco di fermarsi dopo l'iterazione in corso salvando la soluzione;
un blocco fermato così vale come blocco salvato). Chiudere la finestra invece fa perdere il blocco in corso. Il pulsante "Riprendi Moco" (e l'accesso a Windows) cancella STOP e riparte.
Uso: python test/moco_coda.py <coda.json>
coda.json: {"blocco": 20, "max_iterazioni": 600, "lavori": [{"id": "P01", "pid": "P01", "delta": 0, "sta": 75, "partenza": ""}, ...]}
  partenza: "" = da zero (come Clancy), "clancy" = soluzione pubblicata, "da:ID" = soluzione di un altro lavoro, oppure il percorso di una soluzione .sto
  campi facoltativi: "carico" (forze ai pedali × carico); "valuta": true (test 'ritrova Clancy': 0 iterazioni, ok se il costo coincide entro 0,01%);
  "fedele": true (ripartenza fedele anche dal primo blocco); "blocchi_max": n (prova di n blocchi).
Controlli (piano del 3/12/2026): dopo il primo blocco di ogni esperimento (sella o carico) test/moco_controlli.py verifica potenza dei muscoli
contro pedale, rotula, ginocchio e costo; se non passa il lavoro è "scartato" e non gira per ore. Se un blocco peggiora sia costo sia vincoli
rispetto al precedente, il registro lo segnala (ATTENZIONE)."""
import sys, os, re, json, time, shutil, subprocess, atexit
sys.stdout.reconfigure(encoding="utf-8")
try:                                                                                 # PC sveglio finché la coda gira (lo standby per inattività fermava Moco)
    import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED: con lo standby moderno lo schermo spento per inattività ferma comunque i processi (2/12)
except Exception: pass
OPT_RIPARTENZA = chr(10).join(["bound_push 1e-8", "bound_frac 1e-8", "mu_strategy monotone", "mu_init 1e-5", ""])   # valide anche per il vecchio Ipopt di Simbody; monotone (3/12): con la strategia adattiva Ipopt alzava di colpo la barriera a 1 dopo poche iterazioni e la soluzione divergeva (P02 da Clancy: 202,6 → 190000)
CODA =os.path.abspath(sys.argv[1]); BASE = os.path.dirname(CODA)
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
def esito_di(jid):
    sf_ = os.path.join(BASE, jid, "stato.json")
    try: return json.load(open(sf_, encoding="utf-8")).get("esito")
    except (OSError, ValueError): return None
while True:                                                                          # l'elenco si rilegge prima di ogni lavoro: si può riordinare mentre la coda gira
    try: cfg = json.load(open(CODA, encoding="utf-8"))
    except (OSError, ValueError): pass
    job = next((j for j in cfg["lavori"] if not esito_di(j["id"])), None)
    if job is None: break
    d = os.path.join(BASE, job["id"]); os.makedirs(d, exist_ok=True); sf = os.path.join(d, "stato.json")
    st = json.load(open(sf, encoding="utf-8")) if os.path.exists(sf) else {"blocchi": [], "iterazioni": 0, "esito": None, "errori": 0}
    if st["esito"]: continue
    car = float(job.get("carico", 1)); tag = f"sella{float(job.get('delta', 0)):+.0f}" + (f"_carico{car:g}" if car != 1 else "")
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
        if guess.startswith("da:"):                                                  # esperimento: parte dalla soluzione finale (o dall'ultimo blocco) di un altro lavoro
            rd_ = os.path.join(BASE, guess[3:]); fin = ([x for x in os.listdir(rd_) if "_finale_" in x] or [x for x in os.listdir(rd_) if "_provvisorio_" in x]) if os.path.isdir(rd_) else []   # stesso ordine di esperimenti_moco.py
            sr = json.load(open(os.path.join(rd_, "stato.json"), encoding="utf-8")) if os.path.exists(os.path.join(rd_, "stato.json")) else {"blocchi": []}
            guess = os.path.join(rd_, fin[0]) if fin else (os.path.join(rd_, sr["blocchi"][-1]["file"]) if sr["blocchi"] else "")
            if not guess: st["esito"] = "fallito: manca la soluzione di partenza"; json.dump(st, open(sf, "w", encoding="utf-8"), indent=1); dico(f"{job['id']}: {st['esito']}"); break
        opt = os.path.join(d, "ipopt.opt")                                           # ripartenza fedele da una soluzione salvata (vedi sopra)
        ip_ = st["blocchi"][-1].get("inf_pr") if st["blocchi"] else None
        vicino = bool(job.get("fedele")) or bool(job.get("valuta"))                 # 3/12: la ripartenza "fedele" non regge (T3: costo +0,5%; P02 da Clancy: divergenza o deriva),
        if vicino: open(opt, "w").write(OPT_RIPARTENZA)                             # si usa solo nei test "valuta"; le ripartenze vere usano i valori normali di Ipopt      # ripartenza fedele; per gli esperimenti (movimento o carico nuovi, vincoli lontani)
        elif os.path.exists(opt): os.remove(opt)                                     # servono i valori normali di Ipopt, altrimenti resta incollato ai limiti
        try: N = int(json.load(open(CODA, encoding="utf-8")).get("blocco", N))        # la grandezza del blocco si può cambiare mentre la coda gira
        except (OSError, ValueError): pass
        log = os.path.join(d, f"blocco_{k:02d}.txt"); t0 = time.time()
        if job.get("valuta"):                                                        # test di non-regressione: costo della soluzione di Clancy nel nostro problema (0 iterazioni)
            dico(f"{job['id']}: test 'ritrova Clancy' (0 iterazioni), partenza {guess}")
            with open(log, "w", encoding="utf-8") as fo:
                rc = subprocess.run([PY, PILOTA, ROOT, d, job["pid"], "0", str(job.get("sta", 75)), guess, "valuta"], stdout=fo, stderr=subprocess.STDOUT, cwd=ROOT,
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
            if rc != 0 and os.path.exists(os.path.join(BASE, "STOP")): dico(f"{job['id']}: interrotto dal pulsante FERMA"); sys.exit(0)
            r = leggi(log)
            if r["obiettivo_iter0"] and r["clancy"]:
                sc = r["obiettivo_iter0"] / r["clancy"] - 1
                st["esito"] = f"valuta {'ok' if abs(sc) <= 1e-4 else 'FALLITA'}: costo {r['obiettivo_iter0']} contro Clancy {r['clancy']} ({100 * sc:+.4f}%), vincoli {r['inf_pr']}"
            else: st["esito"] = f"valuta FALLITA: risultato non letto (codice {rc})"
            json.dump(st, open(sf, "w", encoding="utf-8"), indent=1); dico(f"{job['id']}: {st['esito']}")
            open(os.path.join(BASE, "riepilogo.txt"), "a", encoding="utf-8").write(f"{job['id']}: {st['esito']}\n"); break
        dico(f"{job['id']}: blocco {k} (iterazioni fatte {st['iterazioni']}), partenza {os.path.basename(guess) if guess else 'da zero'}")
        with open(log, "w", encoding="utf-8") as fo:
            rc = subprocess.run([PY, PILOTA, ROOT, d, job["pid"], str(job.get("delta", 0)), str(job.get("sta", 75)), guess, f"max={N}" + (f",carico={car:g}" if car != 1 else "")],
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
        if k == 1 and (float(job.get("delta", 0)) != 0 or car != 1):                # controlli automatici dopo il primo blocco di un esperimento (test/moco_controlli.py)
            json.dump(st, open(sf, "w", encoding="utf-8"), indent=1)
            try:
                sys.path.insert(0, os.path.dirname(PILOTA)); import moco_controlli
                okc, motivi, det = moco_controlli.controlla(ROOT, BASE, job["id"], PY)
            except Exception as e: okc, motivi, det = False, [f"controlli non eseguiti ({str(e)[:80]})"], {}
            dico(f"{job['id']}: controlli dopo il primo blocco " + ("superati" if okc else "NON superati: " + "; ".join(motivi)) + f" · {det}")
            if not okc:
                st["esito"] = "scartato: " + "; ".join(motivi); json.dump(st, open(sf, "w", encoding="utf-8"), indent=1)
                open(os.path.join(BASE, "riepilogo.txt"), "a", encoding="utf-8").write(f"{job['id']}: {st['esito']}\n"); break
        if len(B) >= 2 and None not in (B[-1]["obiettivo"], B[-2]["obiettivo"], B[-1]["inf_pr"], B[-2]["inf_pr"]) and B[-1]["obiettivo"] > 1.001 * B[-2]["obiettivo"] and B[-1]["inf_pr"] > B[-2]["inf_pr"]:
            dico(f"{job['id']}: ATTENZIONE: il blocco {k} ha peggiorato sia il costo ({B[-2]['obiettivo']} → {B[-1]['obiettivo']}) sia i vincoli ({B[-2]['inf_pr']} → {B[-1]['inf_pr']})")
        if r["stato"] in ("Solve_Succeeded", "Solved_To_Acceptable_Level"): st["esito"] = "convergito"
        elif r["stato"] not in ("Maximum_Iterations_Exceeded", "User_Requested_Stop"): st["esito"] = f"fallito: {r['stato']}"
        elif st["iterazioni"] >= MAXIT: st["esito"] = "limite di iterazioni"
        elif job.get("blocchi_max") and len(B) >= int(job["blocchi_max"]): st["esito"] = f"prova finita ({len(B)} blocchi)"
        json.dump(st, open(sf, "w", encoding="utf-8"), indent=1)
        if st["esito"]:
            shutil.copy(os.path.join(d, fn), os.path.join(d, f"{job['pid']}_finale_{tag}.sto"))
            riga = (f"{job['id']}: {st['esito']} · {st['iterazioni']} iterazioni in {len(B)} blocchi ({sum(b['minuti'] for b in B) / 60:.1f} h) · costo {r['obiettivo']}"
                    + (f" contro Clancy {r['clancy']} ({100 * (r['obiettivo'] / r['clancy'] - 1):+.2f}%)" if r["clancy"] else "")
                    + (f" · attivazioni r mediana {r['r_mediana']} (min {r['r_min']})" if r["r_mediana"] is not None else ""))
            dico(riga); open(os.path.join(BASE, "riepilogo.txt"), "a", encoding="utf-8").write(riga + "\n"); break
dico("coda finita")
