"""Avvio di un lancio lungo di Moco fuori dallo Studio (16/12, R40): come lo Studio impedisce a Windows di andare in sospensione mentre gira
e scrive i registri in dati/moco/studio/<esperimento>/<comando>.log (lancia.log lo legge la sorveglianza). Da far partire con l'Utilità di
pianificazione (priorità normale, consentito a batteria: altrimenti Windows lo rallenta).
Uso: <python di opensim> test/moco_lancio_lungo.py moco/esperimenti/<nome>.json [completo]
  senza "completo": solo lancia (pre-controllo già fatto);
  con "completo" (ciclo automatico, Jean 16/12): chiudi → controlla → lancia, e lancia SOLO se il pre-controllo non ha bloccanti
  (le eccezioni scritte nel file dell'esperimento non bloccano). Esito in <cartella>/ciclo_esito.json."""
import sys, os, ctypes, subprocess, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfgf = os.path.abspath(sys.argv[1]); nome = os.path.splitext(os.path.basename(cfgf))[0]
completo = len(sys.argv) > 2 and sys.argv[2] == "completo"
out = os.path.join(ROOT, "dati", "moco", "studio", nome); os.makedirs(out, exist_ok=True)
esito = {"esperimento": nome, "inizio": time.strftime("%Y-%m-%d %H:%M"), "passi": []}
def scrivi(): json.dump(esito, open(os.path.join(out, "ciclo_esito.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def esegui(comando):
    t0 = time.time()
    with open(os.path.join(out, f"{comando}.log"), "w", encoding="utf-8") as log:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "test", "moco_studio.py"), comando, cfgf], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    esito["passi"].append({"comando": comando, "codice": r.returncode, "minuti": round((time.time() - t0) / 60, 1), "fine": time.strftime("%Y-%m-%d %H:%M")}); scrivi()
    return r.returncode
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: niente sospensione (lo schermo può spegnersi)
codice = 0
try:
    if completo:
        for c in ("chiudi", "controlla"):
            codice = esegui(c)
            if codice: esito["fermato"] = f"{c} fallito (codice {codice})"; break
        if not codice:
            st = json.load(open(os.path.join(out, "stato.json"), encoding="utf-8"))
            bl = st.get("controlli", {}).get("bloccanti", ["pre-controllo senza esito"])
            esito["bloccanti"] = bl; esito["eccezioni"] = st.get("controlli", {}).get("eccezioni", [])
            if bl: esito["fermato"] = "bloccanti non coperti da eccezioni: non lanciato"; codice = 2
    if not codice: codice = esegui("lancia")
finally:
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
    esito["fine"] = time.strftime("%Y-%m-%d %H:%M"); esito["codice"] = codice; scrivi()
sys.exit(codice)
