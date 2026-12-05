"""Diagnosi 2 della sella +10 cm con bacino inclinato (21°): perché la programmazione lineare non trova soluzioni? Si prova la stessa posizione
con potenze crescenti e senza inerzia, per distinguere 'muscoli insufficienti' da 'vincolo incoerente'. Uso: python test/a11_diagnosi2.py"""
import sys, os
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
os.environ.pop("TENDINI", None)
import a9_lavoro as A
from a11_bacino_util import esporta
mass, h = 79.1, 178; sh = 742 + 95 / np.sin(np.radians(73.5))
for s in (24, 40, 56):
    t = esporta([dict(id="x", cad=90, mass=mass, h=h, age=35, sh=sh, setback=65, staF=73.5, SOLE=s, inclinazione_bacino_deg=21)])[0]
    riga = [f"piede {s}°: troppo tesa {t['over']}, ginocchio {t['ginocchio_min']:.0f}°"]
    for wkg in (0.5, 1.5, 2.5):
        r = A.costo(t, wkg * mass, "volume", quad=5); riga.append(f"{wkg} W/kg " + ("NO" if r is None else f"sì (att. max {r['att_max']:.2f})"))
    os.environ["INERZIA"] = "0"; r = A.costo(t, 2.5 * mass, "volume", quad=5); os.environ.pop("INERZIA"); riga.append("2,5 W/kg senza inerzia " + ("NO" if r is None else "sì"))
    print(" · ".join(riga), flush=True)
t = esporta([dict(id="n", cad=90, mass=mass, h=h, age=35, sh=742, setback=65, staF=73.5, inclinazione_bacino_deg=0.0001)])[0]
r = A.costo(t, 2.5 * mass, "volume", quad=5); print("controllo sella normale con il ricalcolo della geometria:", "sì" if r else "NO")
