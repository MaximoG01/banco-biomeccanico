"""Dinamica inversa con la GEOMETRIA DEL BANCO (come nella pagina) e la forza misurata al pedale di ogni ciclista, contro i momenti dei muscoli
di OpenSim. Posizioni di pedale, caviglia, ginocchio e anca dalla nostra geometria con le misure del ciclista (test/geo-export.js);
segmenti di Winter (coscia 10%, gamba 4,65%, piede 1,45% della massa; baricentri al 43,3% di coscia e gamba, piede a metà caviglia–pedale);
forza del piede sul pedale per grado (test/forze-pedale.json, tangenziale e radiale, in newton dalla coppia media); accelerazioni dal giro (ω costante).
Uso: python -I test/dinamica_inversa_banco.py <geo16.json> <momenti-opensim.json> <forze-pedale.json>"""
import sys, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
GEO = json.load(open(sys.argv[1], encoding="utf-8")); MOM = json.load(open(sys.argv[2], encoding="utf-8"))["riders"]; FP = json.load(open(sys.argv[3], encoding="utf-8"))["riders"]
g = np.array([0, -9.80665]); cr = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
S = {j: [] for j in ("hip", "knee", "ankle")}
for p, G in sorted(GEO.items()):
    P = {k: np.array([x[k] for x in G["P"]]) for k in ("ped", "ank", "knee", "hip")}; om = G["cad"] * 2 * np.pi / 60; m = G["mass"]; Lc = G["crank"] / 1000
    th = 2 * np.pi * np.arange(72) / 72; t = np.c_[np.cos(th), -np.sin(th)]; rr = np.c_[np.sin(th), np.cos(th)]
    Tm = MOM[p]["Tm"]; ft = np.array(FP[p]["ft"]) * Tm / Lc; fr = np.array(FP[p]["fr"]) * Tm / Lc; F = ft[:, None] * t + fr[:, None] * rr     # forza del piede sul pedale (N)
    seg = {"thigh": (0.100 * m, P["hip"] + 0.433 * (P["knee"] - P["hip"])), "shank": (0.0465 * m, P["knee"] + 0.433 * (P["ank"] - P["knee"])), "foot": (0.0145 * m, P["ank"] + 0.5 * (P["ped"] - P["ank"]))}
    dth = 2 * np.pi / 72; acc = {k: (np.roll(c, -1, 0) - 2 * c + np.roll(c, 1, 0)) / dth ** 2 * om ** 2 for k, (mm, c) in seg.items()}
    DIST = {"hip": ["thigh", "shank", "foot"], "knee": ["shank", "foot"], "ankle": ["foot"]}; JP = {"hip": P["hip"], "knee": P["knee"], "ankle": P["ank"]}
    for j, segs in DIST.items():
        rj = JP[j]
        # il pedale spinge sul piede con −F: momento esterno = (ped − rj) × (−F)
        Mm = sum(cr(seg[k][1] - rj, seg[k][0] * acc[k]) for k in segs) - cr(P["ped"] - rj, -F) - sum(cr(seg[k][1] - rj, seg[k][0] * np.tile(g, (72, 1))) for k in segs)
        o = np.array(MOM[p][j]) * Tm
        sg = 1 if np.corrcoef(Mm, o)[0, 1] >= 0 else -1; S[j].append((sg, np.corrcoef(sg * Mm, o)[0, 1], np.abs(Mm).mean() / np.abs(o).mean(), np.sqrt(((sg * Mm - o) ** 2).mean()) / np.sqrt((o ** 2).mean())))
for j, v in S.items():
    v = np.array(v); print(f"{j}: segno {'sempre +' if (v[:, 0] > 0).all() else 'sempre −' if (v[:, 0] < 0).all() else 'misto'} · forma r media {v[:, 1].mean():.2f} (min {v[:, 1].min():.2f}) · ampiezza {v[:, 2].mean():.2f} · errore {100 * v[:, 3].mean():.0f}%")
