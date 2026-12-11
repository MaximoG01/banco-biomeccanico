"""Coppia media per gamba dei 16 ciclisti di Clancy 2023 come media PER GRADO della pedivella (11/12/2026).
Errore trovato: test/copia_opensim.py (crank) faceva la media nel tempo sulla finestra delle simulazioni, che non contiene un numero intero di giri
(P06: 3,52 giri): così una parte del giro pesa doppio e la coppia esce falsata (P06 10,35 invece di 7,72 N·m; P14 0,58 invece di 1,67).
Le potenze e le attivazioni dei muscoli della libreria sono invece medie per grado: la coppia va calcolata allo stesso modo.
Qui: coppia tangenziale del pedale destro (forza tangenziale × raggio) media per ognuno dei 72 settori, poi media dei settori; inoltre forza
tangenziale e radiale per settore (per FVM della pagina).
Uso: python -I test/coppia_per_grado.py <cartella con P01-08.zip e P09-16.zip> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, out = sys.argv[1], sys.argv[2]
N = 72
WIN = {"P01": (120.63, 122.9), "P02": (120.34, 122.8), "P03": (120.45, 122.8), "P04": (120.5, 122.6), "P05": (120.45, 122.85), "P06": (120.52, 122.9),
       "P07": (120.2, 122.3), "P08": (120.5, 122.75), "P09": (120.09, 122.65), "P10": (120.35, 122.65), "P11": (120, 122.45), "P12": (120.67, 122.95),
       "P13": (120.4, 122.68), "P14": (120.35, 122.65), "P15": (120.55, 122.8), "P16": (120.63, 122.68)}   # finestre delle simulazioni (test/moco_pilota.py)
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
res = {}
for pid, (t1, t2) in WIN.items():
    z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if int(pid[1:]) <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    P = np.c_[[d[:, c[f"right_force_p{a}"]] for a in "xyz"]].T; F = np.c_[[d[:, c[f"right_force_v{a}"]] for a in "xyz"]].T
    lat = int(np.argmin(P.std(axis=0))); up = 1; fw = [q for q in range(3) if q not in (lat, up)][0]          # stessi passi di test/copia_opensim.py (crank)
    cx, cy, rc = circle(P[:, fw], P[:, up]); rx, ry = P[:, fw] - cx, P[:, up] - cy
    top = ry > 0.8 * rc; fwd = np.sign(np.median(np.gradient(P[:, fw], tp)[top])); rx = rx * fwd; Ffw = F[:, fw] * fwd; r = np.hypot(rx, ry)
    ft = (ry * Ffw - rx * F[:, up]) / r; fr = (rx * Ffw + ry * F[:, up]) / r; sg = 1.0 if ft.mean() > 0 else -1.0; ft, fr = ft * sg, fr * sg
    w = (tp >= t1) & (tp <= t2); b = ((np.arctan2(rx, ry) % (2 * np.pi)) / (2 * np.pi) * N).astype(int) % N
    sett = lambda y: np.array([y[w][b[w] == j].mean() for j in range(N)])
    TQ = sett(ft * r); res[pid] = {"coppia_gamba_Nm": round(float(TQ.mean()), 3), "coppia_tempo_Nm": round(float((ft * r)[w].mean()), 3),
                                   "giri_finestra": round(float((np.unwrap(np.arctan2(rx, ry))[w][-1] - np.unwrap(np.arctan2(rx, ry))[w][0]) / (2 * np.pi)), 2),
                                   "ft_N": sett(ft).round(2).tolist(), "fr_N": sett(fr).round(2).tolist(), "raggio_mm": round(float(rc * 1000), 1)}
    print(f"{pid}: coppia per grado {res[pid]['coppia_gamba_Nm']:5.2f} N·m · media nel tempo (vecchia) {res[pid]['coppia_tempo_Nm']:5.2f} · giri nella finestra {res[pid]['giri_finestra']}")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
