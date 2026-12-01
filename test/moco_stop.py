"""Pulsante "FERMA Moco" (desktop): ferma la coda di test/moco_coda.py senza perdere il lavoro, prima di spegnere o riavviare il PC.
1) crea il file STOP: la coda non comincia altri blocchi;
2) se Moco sta già iterando, cancella il suo file "delete_this_to_stop_optimization…": Moco si ferma dopo l'iterazione in corso (1–5 min)
   e salva la soluzione, che la coda registra come blocco valido;
3) se Moco è ancora nella preparazione (prima della prima iterazione: non c'è niente da salvare), lo chiude subito;
4) aspetta che la coda sia uscita e dice quando si può spegnere.
Uso: python test/moco_stop.py <cartella della coda>"""
import sys, os, glob, time, subprocess
sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.abspath(sys.argv[1]); LOCK = os.path.join(BASE, "coda.lock")
open(os.path.join(BASE, "STOP"), "w").write(time.strftime("%d/%m/%Y %H:%M") + "\n")
def coda_viva():
    if not os.path.exists(LOCK): return False
    pid = open(LOCK).read().strip()
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    return pid.isdigit() and pid in out
def pilota():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'moco_pilota' } | ForEach-Object { $_.ProcessId }"],
                         capture_output=True, text=True).stdout.split()
    return [p for p in out if p.isdigit()]
if not coda_viva():
    print("La coda Moco non è in corso: niente da fermare. Puoi spegnere il PC."); sys.exit(0)
print("Fermo la coda Moco salvando il lavoro. Non chiudere questa finestra e non spegnere finché non lo dice.", flush=True)
detto = False; t0 = time.time()
while coda_viva() and time.time() - t0 < 1800:
    logs = sorted(glob.glob(os.path.join(BASE, "*", "blocco_*.txt")), key=os.path.getmtime)
    itera = bool(logs) and any(l.startswith("iter    objective") for l in open(logs[-1], encoding="utf-8", errors="ignore"))
    stops = glob.glob(os.path.join(BASE, "*", "delete_this_to_stop_optimization*.txt"))
    pp = pilota()
    if pp and itera and stops:
        for f in stops: os.remove(f)
        if not detto: print("Chiesto a Moco di fermarsi dopo l'iterazione in corso e di salvare (di solito 1–5 minuti)...", flush=True); detto = True
    elif pp and not itera:
        for p in pp: subprocess.run(["taskkill", "/F", "/T", "/PID", p], capture_output=True)
        print("Moco era ancora nella preparazione (niente da salvare): chiuso subito. L'ultimo blocco salvato resta valido.", flush=True)
    time.sleep(10)
if coda_viva(): print("La coda non si è fermata entro 30 minuti: controllare dati/moco/completo/coda_log.txt prima di spegnere.")
else:
    print("\nFATTO: lavoro salvato, coda ferma. Ora puoi spegnere o riavviare il PC.")
    print("Al prossimo accesso a Windows la coda riparte da sola dall'ultimo blocco (oppure pulsante 'Riprendi Moco').")
    try: print("Ultime righe:\n" + "".join(open(os.path.join(BASE, "coda_log.txt"), encoding="utf-8").readlines()[-3:]))
    except OSError: pass
