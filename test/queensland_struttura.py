"""Struttura del file Queensland (altezze della sella: EMG, gas, cinetica del ginocchio, lunghezze muscolo-tendine; 12 soggetti).
Dati scaricati: si legge con -I e senza eseguire niente del file. Uso: python -I test/queensland_struttura.py <file .mat>"""
import sys
import numpy as np, scipy.io as sio
sys.stdout.reconfigure(encoding="utf-8")
m = sio.loadmat(sys.argv[1], squeeze_me=True, struct_as_record=False)
def mostra(v, nome, liv=0, maxliv=4):
    pad = "  " * liv
    if hasattr(v, "_fieldnames"):
        print(f"{pad}{nome}: struttura con {len(v._fieldnames)} campi {v._fieldnames[:12]}")
        if liv < maxliv:
            for f in v._fieldnames[:6]: mostra(getattr(v, f), f, liv + 1, maxliv)
    elif isinstance(v, np.ndarray):
        if v.dtype == object: print(f"{pad}{nome}: array di oggetti {v.shape}"); [mostra(x, f"{nome}[{i}]", liv + 1, maxliv) for i, x in enumerate(v.flat[:2])]
        else: print(f"{pad}{nome}: array {v.shape} {v.dtype}" + (f" min {np.nanmin(v):.3g} max {np.nanmax(v):.3g}" if v.size and v.dtype.kind in 'fiu' else ""))
    else: print(f"{pad}{nome}: {type(v).__name__} {str(v)[:80]}")
for k in ("Gases", "EMG", "Knee_Kinetics", "MTU_Length"):
    print("=" * 20, k); mostra(getattr(m[k], "Subject1"), "Subject1")
