"""Potenza ai pedali dei 16 ciclisti di Clancy et al. 2023 (Sci Rep 13:21534) contro la potenza della loro Tabella 1 (Jean, 6/12: prima di scrivere
agli autori bisogna esserne sicuri). Per ogni ciclista, dai file pubblicati (P##pedal_force_data_filtered.csv, 450 Hz, pedali strumentati):
- potenza = forza del pedale sul piede (segno: si prende quello che dà potenza media positiva) · velocità del punto di applicazione, destro + sinistro;
- solo GIRI INTERI (da punto morto superiore a punto morto superiore del pedale destro), su tutta la registrazione disponibile e nel giro analizzato
  da Clancy (finestra delle simulazioni Moco, ~2 min);
- cadenza dal tempo di ogni giro; coppia media = energia per giro / 2π.
Uso: python -I test/potenza_pedali_16.py <cartella con P01-08.zip e P09-16.zip> <uscita.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, out = sys.argv[1], sys.argv[2]
TAB = {"P01": (77, 60), "P02": (80, 107), "P03": (83, 120), "P04": (92, 81), "P05": (84, 136), "P06": (90, 216), "P07": (92, 161), "P08": (90, 117), "P09": (75, 156),
       "P10": (85, 160), "P11": (78, 94), "P12": (80, 116), "P13": (90, 199), "P14": (86, 40), "P15": (85, 144), "P16": (89, 208)}   # Tabella 1: cadenza (rpm), potenza (W)
WIN = {"P01": (120.63, 122.9), "P02": (120.34, 122.8), "P03": (120.45, 122.8), "P04": (120.5, 122.6), "P05": (120.45, 122.85), "P06": (120.52, 122.9),
       "P07": (120.2, 122.3), "P08": (120.5, 122.75), "P09": (120.09, 122.65), "P10": (120.35, 122.65), "P11": (120, 122.45), "P12": (120.67, 122.95),
       "P13": (120.4, 122.68), "P14": (120.35, 122.65), "P15": (120.55, 122.8), "P16": (120.63, 122.68)}  # finestre delle simulazioni (test/moco_pilota.py)
res = {}
for pid in sorted(TAB):
    z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if int(pid[1:]) <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{pid}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; t = d[:, 0]
    P = {sd: np.c_[[d[:, c[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}; F = {sd: np.c_[[d[:, c[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
    pw = {sd: (F[sd] * np.gradient(P[sd], t, axis=0)).sum(1) for sd in ("right", "left")}
    sgn = -1 if (pw["right"] + pw["left"]).mean() < 0 else 1; pw = {sd: sgn * v for sd, v in pw.items()}
    y = P["right"][:, 1]; top = np.where((np.gradient(y, t)[:-1] > 0) & (np.gradient(y, t)[1:] <= 0))[0]
    top = top[np.r_[True, np.diff(t[top]) > 0.3]]                               # un solo massimo per giro
    giri = [(a, b) for a, b in zip(top[:-1], top[1:]) if 0.4 < t[b] - t[a] < 1.2]
    def media(sel):
        if not sel: return None
        E = [(np.trapezoid(pw["right"][a:b], t[a:b]), np.trapezoid(pw["left"][a:b], t[a:b]), t[b] - t[a]) for a, b in sel]
        T_ = sum(e[2] for e in E); Pd = sum(e[0] for e in E) / T_; Ps = sum(e[1] for e in E) / T_
        return {"giri": len(sel), "cadenza_rpm": round(60 * len(sel) / T_, 1), "destro_W": round(Pd, 1), "sinistro_W": round(Ps, 1), "totale_W": round(Pd + Ps, 1),
                "coppia_media_Nm": round((sum(e[0] + e[1] for e in E) / len(sel)) / (2 * np.pi), 2),
                "totale_giro_per_giro_W": [round((e[0] + e[1]) / e[2], 1) for e in E]}
    t1, t2 = WIN[pid]
    tutto = media(giri); fin = media([(a, b) for a, b in giri if t[a] >= t1 - 0.05 and t[b] <= t2 + 0.05])
    res[pid] = {"tabella_cadenza_rpm": TAB[pid][0], "tabella_potenza_W": TAB[pid][1], "registrazione_s": [round(t[0], 2), round(t[-1], 2)], "tutti_i_giri": tutto, "finestra_simulazione": fin}
    print(f"{pid}: tabella {TAB[pid][1]:3d} W {TAB[pid][0]} rpm · pedali (tutti i {tutto['giri']} giri) {tutto['totale_W']:6.1f} W = destro {tutto['destro_W']:5.1f} + sinistro {tutto['sinistro_W']:5.1f}, "
          f"{tutto['cadenza_rpm']} rpm · rapporto {tutto['totale_W'] / TAB[pid][1]:.2f} · finestra Moco {fin['totale_W'] if fin else '—'} W", flush=True)
r = np.array([v["tutti_i_giri"]["totale_W"] / v["tabella_potenza_W"] for v in res.values()])
print(f"rapporto pedali / tabella: mediana {np.median(r):.2f}, intervallo {r.min():.2f}–{r.max():.2f}")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
