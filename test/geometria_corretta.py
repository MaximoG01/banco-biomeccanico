"""Punti 1–2 del bike fit: geometria del banco con le articolazioni come lavorano in OpenSim, poi dinamica inversa contro OpenSim.
1) Ginocchio: centro mobile con la flessione (origine della tibia nel sistema del femore, media dei 16 modelli OpenSim, test/articolazioni.json),
   scalato sulla lunghezza del femore del ciclista; il ginocchio si ricalcola perché la catena anca–ginocchio–caviglia si chiuda.
2) Anca: movimento lungo il giro dovuto al bacino (spostamento del centro dell'anca rispetto alla sua media, per grado; profilo medio degli altri 15
   ciclisti: verifica "lascia fuori uno").
Poi dinamica inversa (forza misurata del ciclista, segmenti di Winter) e confronto con i momenti dei muscoli di OpenSim.
Uso: python -I test/geometria_corretta.py <cartella progetto con gli zip> <geo16r.json> <os-posizioni.json> <articolazioni.json> <momenti-opensim.json> <forze-pedale.json>"""
import sys, os, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, geoj, posj, artj, momj, fpj = sys.argv[1:7]
GEO = json.load(open(geoj, encoding="utf-8")); POS = json.load(open(posj, encoding="utf-8")); ART = json.load(open(artj, encoding="utf-8"))
MOM = json.load(open(momj, encoding="utf-8"))["riders"]; FP = json.load(open(fpj, encoding="utf-8"))["riders"]
riders = sorted(GEO)
# 1) ginocchio: origine della tibia nel sistema del femore in funzione della flessione, normalizzata sulla lunghezza del femore a 0°
KN = np.array([np.array(ART[p]["ginocchio"]) for p in ART]); kang = KN[0, :, 0]
kx = np.mean([k[:, 1] / abs(k[0, 2]) for k in KN], 0); ky = np.mean([k[:, 2] / abs(k[0, 2]) for k in KN], 0)   # x avanti, y in alto (y(0°) = −1)
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
# 2) spostamento dell'anca per grado (OpenSim), rispetto alla sua media
HIPD = {}
for p in riders:
    k = int(p[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{p}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); cols = L[i + 1].split(",")
    d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}
    t = np.array(POS[p]["t"]); px = np.interp(t, d[:, 0], d[:, c["right_force_px"]]); py = np.interp(t, d[:, 0], d[:, c["right_force_py"]])
    cx, cy, rc = circle(px, py); fwd = np.sign(np.median(np.gradient(px, t)[(py - cy) > 0.8 * rc]))
    b = (np.mod(np.arctan2((px - cx) * fwd, py - cy), 2 * np.pi) / (2 * np.pi) * 72).astype(int) % 72
    h = np.c_[(np.array(POS[p]["pos"]["femur"])[:, 0] - cx) * fwd, np.array(POS[p]["pos"]["femur"])[:, 1] - cy]
    hb = np.array([h[b == q].mean(0) for q in range(72)]); HIPD[p] = hb - hb.mean(0)
g = np.array([0, -9.80665]); cr = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
def knee_pos(hip, ank, Lf, Lt):   # catena con centro del ginocchio mobile: si cerca l'orientamento del femore che chiude la catena
    out = np.zeros_like(hip)
    for i in range(len(hip)):
        dvec = ank[i] - hip[i]; D = np.linalg.norm(dvec); best = None
        for it in range(3):
            if best is None: kdeg = 90.0
            ox, oy = np.interp(kdeg, kang, kx) * Lf, np.interp(kdeg, kang, ky) * Lf      # ginocchio nel sistema del femore
            # il femore punta verso il basso-avanti; si cerca l'angolo φ del femore tale che |ankle − knee| = Lt (ricerca fine)
            phis = np.radians(np.linspace(-200, 20, 2201)); ux, uy = np.cos(phis), np.sin(phis)        # asse del femore (dall'anca al ginocchio)
            kxw = hip[i, 0] + (-oy) * ux + ox * (-uy); kyw = hip[i, 1] + (-oy) * uy + ox * ux      # y del femore = −asse; x = perpendicolare in avanti
            err = np.abs(np.hypot(ank[i, 0] - kxw, ank[i, 1] - kyw) - Lt); cand = np.where(err < 0.002)[0]
            j = cand[np.argmax(kxw[cand])] if len(cand) else np.argmin(err)                              # ginocchio in avanti
            best = np.array([kxw[j], kyw[j]]); tib = ank[i] - best; fem = np.array([ux[j], uy[j]])
            kdeg = np.degrees(np.arccos(np.clip(np.dot(fem, tib / np.linalg.norm(tib)), -1, 1)))
        out[i] = best
    return out
def idyn(P, F, m, om):
    seg = {"thigh": (0.100 * m, P["hip"] + 0.433 * (P["knee"] - P["hip"])), "shank": (0.0465 * m, P["knee"] + 0.433 * (P["ank"] - P["knee"])), "foot": (0.0145 * m, P["ank"] + 0.5 * (P["ped"] - P["ank"]))}
    dth = 2 * np.pi / 72; acc = {k: (np.roll(c, -1, 0) - 2 * c + np.roll(c, 1, 0)) / dth ** 2 * om ** 2 for k, (mm, c) in seg.items()}
    DIST = {"hip": ["thigh", "shank", "foot"], "knee": ["shank", "foot"], "ankle": ["foot"]}; JP = {"hip": P["hip"], "knee": P["knee"], "ankle": P["ank"]}
    return {j: sum(cr(seg[k][1] - JP[j], seg[k][0] * acc[k]) for k in s) - cr(P["ped"] - JP[j], -F) - sum(cr(seg[k][1] - JP[j], seg[k][0] * np.tile(g, (72, 1))) for k in s) for j, s in DIST.items()}
SIGN = {"hip": 1, "knee": -1, "ankle": 1}   # convenzione di OpenSim (dalla dinamica inversa con le posizioni vere)
res = {v: {j: [] for j in SIGN} for v in ("cerniera", "ginocchio mobile", "ginocchio mobile + anca")}
for p in riders:
    G = GEO[p]; P0 = {k: np.array([x[k] for x in G["P"]]) for k in ("ped", "ank", "knee", "hip")}; m = G["mass"]; om = G["cad"] * 2 * np.pi / 60; Lc = G["crank"] / 1000
    Lf = np.linalg.norm(P0["knee"] - P0["hip"], axis=1).mean(); Lt = np.linalg.norm(P0["ank"] - P0["knee"], axis=1).mean()
    th = 2 * np.pi * np.arange(72) / 72; tv = np.c_[np.cos(th), -np.sin(th)]; rv = np.c_[np.sin(th), np.cos(th)]; Tm = MOM[p]["Tm"]
    F = (np.array(FP[p]["ft"]) * Tm / Lc)[:, None] * tv + (np.array(FP[p]["fr"]) * Tm / Lc)[:, None] * rv
    hipd = np.mean([HIPD[q] for q in riders if q != p], 0)                                             # lascia fuori uno
    V = {"cerniera": P0, "ginocchio mobile": {**P0, "knee": knee_pos(P0["hip"], P0["ank"], Lf, Lt)}}
    h2 = P0["hip"] + hipd; V["ginocchio mobile + anca"] = {**P0, "hip": h2, "knee": knee_pos(h2, P0["ank"], Lf, Lt)}
    for v, P in V.items():
        M = idyn(P, F, m, om)
        for j in SIGN:
            o = np.array(MOM[p][j]) * Tm; a = SIGN[j] * M[j]
            res[v][j].append((np.corrcoef(a, o)[0, 1], np.sqrt(((a - o) ** 2).mean()) / np.sqrt((o ** 2).mean())))
for v, R in res.items():
    print(f"{v:26s}: " + " · ".join(f"{j} r {np.mean([x[0] for x in R[j]]):.2f} (min {np.min([x[0] for x in R[j]]):.2f}) errore {100 * np.mean([x[1] for x in R[j]]):.0f}%" for j in SIGN))
