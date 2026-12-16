"""Avvio di un lancio lungo di Moco fuori dallo Studio (16/12, R40): come lo Studio impedisce a Windows di andare in sospensione mentre gira
e scrive il registro in dati/moco/studio/<esperimento>/lancia.log (lo legge la sorveglianza). Da far partire con l'Utilità di pianificazione
(priorità normale, consentito a batteria: altrimenti Windows lo rallenta).
Uso: <python di opensim> test/moco_lancio_lungo.py moco/esperimenti/<nome>.json"""
import sys, os, ctypes, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfgf = os.path.abspath(sys.argv[1]); nome = os.path.splitext(os.path.basename(cfgf))[0]
out = os.path.join(ROOT, "dati", "moco", "studio", nome); os.makedirs(out, exist_ok=True)
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: niente sospensione (lo schermo può spegnersi)
try:
    with open(os.path.join(out, "lancia.log"), "w", encoding="utf-8") as log:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "test", "moco_studio.py"), "lancia", cfgf], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
finally:
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
sys.exit(r.returncode)
