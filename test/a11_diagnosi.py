"""Diagnosi della sella Queensland +10 cm (+95 mm in verticale): per ogni inclinazione del piede e abbassamento del bacino, la gamba arriva al
pedale (geometria) e i muscoli riescono a fare 2,5 W/kg (programmazione lineare possibile)? Uso: python test/a11_diagnosi.py"""
import sys, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A
from a11_bacino_util import esporta
mass, h = 79.1, 178; sh = 742 + 95 / np.sin(np.radians(73.5)); Pw = 2.5 * mass
for b in (0, 10, 20):
    mov = esporta([dict(id=f"{s}", cad=80, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, SOLE=s, bacino_mm=b) for s in range(0, 72, 8)])
    riga = []
    for t in mov:
        if t["over"]: riga.append(f"{t['SOLE']}°: non arriva"); continue
        r = A.costo(t, Pw, "volume", quad=5)
        riga.append(f"{t['SOLE']}°: ginocchio {t['ginocchio_min']:.0f}°, " + ("muscoli NON bastano" if r is None else f"costo {r['costo']:.4f}"))
    print(f"bacino {b} mm → " + " | ".join(riga), flush=True)
