"""Funzione comune: esporta il movimento del banco per una lista di prove (test/sprint40_export.js)."""
import os, json, subprocess, tempfile
H = os.path.dirname(os.path.abspath(__file__))
def esporta(prove):
    td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json"); json.dump(prove, open(fp, "w"))
    subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True); return json.load(open(fm, encoding="utf-8"))
