"""Diagnosi 3: sella normale con inclinazione del bacino 0 / 5 / 21°: la programmazione lineare trova soluzioni? Si confrontano anche i termini
d'inerzia (Qd) con e senza inclinazione, per vedere se l'anca che si muove crea forze anomale. Uso: python test/a11_diagnosi3.py"""
import sys, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A, sprint40_lp as S
from a11_bacino_util import esporta
mass, h = 79.1, 178
for inc in (0.0001, 5, 21):
    t = esporta([dict(id="x", cad=90, mass=mass, h=h, age=35, sh=742, setback=65, staF=73.5, inclinazione_bacino_deg=inc)])[0]
    P = S.prepara(t, A.MO, 0.634); r = A.costo(t, 2.5 * mass, "volume", quad=5)
    hip = np.array(t["hipP"]); print(f"inclinazione {inc}°: anca su-giù {1000 * (hip[:, 1].max() - hip[:, 1].min()):.1f} mm · Qd max {np.abs(P['Qd']).max():.1f} · soluzione " + ("sì" if r else "NO"), flush=True)
