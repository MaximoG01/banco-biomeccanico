"""Analisi del pilota di Moco predittivo su P06 (nodo A7). Verifiche fissate PRIMA del calcolo (scheda A7):
  V1 angoli contro il misurato: RMS anca e ginocchio ≤ 5°, caviglia ≤ 8°;
  V2 coppia delle gambe sulla pedivella lungo il giro contro quella misurata (dai pedali): forma r ≥ 0,8;
  V3 attivazioni contro MocoInverse di Clancy (stesso ciclista, movimento misurato): r mediana ≥ 0,7 sui muscoli con attivazione massima > 5%.
Controlli: lavoro delle riserve (motori di aiuto) e coppia media delle gambe = freno.
Tutto si confronta alla stessa posizione della pedivella (non allo stesso istante). Solo numpy: va bene con qualsiasi Python.
Uso: python test/moco_pred_analisi.py <cartella di lavoro> <soluzione .sto> [uscita.json]"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
W, SOL = sys.argv[1], sys.argv[2]; OUT = sys.argv[3] if len(sys.argv) > 3 else None
os.chdir(W); pid = "P06"
G = json.load(open(f"{pid}_predittivo_geometria.json", encoding="utf-8")); E = json.load(open(f"{pid}_ergometro.json", encoding="utf-8")); t1, t2 = G["finestra"]
def sto(f):
    L = open(f).read().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader"); c = L[i + 1].split("\t")
    deg = any(l.strip().lower() == "indegrees=yes" for l in L[:i])
    return c, np.array([[float(x) for x in l.split("\t")] for l in L[i + 2:] if l.strip()]), deg
cs, S, _ = sto(SOL); col = {c: j for j, c in enumerate(cs)}; ts = S[:, 0]
CK = "/jointset/pedivella_perno/pedivella_angolo"; sg = E["verso"]; th0 = E["theta0"]
fase_p = np.mod(sg * (S[:, col[CK + "/value"]] - th0), 2 * np.pi)            # 0 → 2π lungo il giro, dalla stessa posizione iniziale
# misurato: angoli (IK), pedali, attivazioni di Clancy
qc, Q, qdeg = sto(f"{pid}_q.sto"); tq = Q[:, 0]
ped = np.loadtxt(f"{pid}_pedali.mot", skiprows=7); pc = open(f"{pid}_pedali.mot").read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}; tp = ped[:, 0]
C = np.array(E["centro"]); Pr = np.c_[[ped[:, pk[f"right_force_p{a}"]] for a in "xyz"]].T
th = np.unwrap(np.arctan2(Pr[:, 1] - C[1], Pr[:, 0] - C[0]))
def fase_mis(t): return np.mod(sg * (np.interp(t, tp, th) - th0), 2 * np.pi)
B = np.linspace(0, 2 * np.pi, 73)[:-1] + np.pi / 72                           # 72 posizioni della pedivella (ogni 5°)
def per_fase(f, y, t_mask=None):
    """media per posizione della pedivella (sui giri disponibili)"""
    o = np.argsort(f); f, y = f[o], y[o]; return np.interp(B, f, y, period=2 * np.pi)
w = (tq >= t1) & (tq <= t2); fq = fase_mis(tq[w]); res = {"V1": {}, "V2": {}, "V3": {}}
print("V1 angoli (previsto contro misurato, RMS per posizione della pedivella):")
ok1 = True
for side in ("r", "l"):
    for c, lim, path in ((f"hip_flexion_{side}", 5, f"/jointset/hip_{side}/hip_flexion_{side}/value"), (f"knee_angle_{side}", 5, f"/jointset/walker_knee_{side}/knee_angle_{side}/value"),
                         (f"ankle_angle_{side}", 8, f"/jointset/ankle_{side}/ankle_angle_{side}/value")):
        ym = Q[w, qc.index(c)]; yp = np.degrees(S[:, col[path]]); am, ap = per_fase(fq, ym), per_fase(fase_p, yp)
        rms = float(np.sqrt(np.mean((ap - am) ** 2))); r = float(np.corrcoef(am, ap)[0, 1]); ok = rms <= lim; ok1 &= ok
        res["V1"][c] = {"rms_deg": round(rms, 2), "r": round(r, 3), "media_prevista": round(float(ap.mean()), 1), "media_misurata": round(float(am.mean()), 1), "ok": ok}
        print(f"  {c:16s} RMS {rms:5.1f}° (limite {lim}) forma r {r:.3f} · media prevista {ap.mean():6.1f}° misurata {am.mean():6.1f}° {'✓' if ok else '✗'}")
# V2: coppia delle gambe sulla pedivella. Misurata dai pedali; prevista = I·α + freno (dinamica della pedivella del modello)
TQm = None
Fm = {sd: np.c_[[ped[:, pk[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}; Pm = {sd: np.c_[[ped[:, pk[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
TQm = sg * sum(-((Pm[sd][:, 0] - C[0]) * Fm[sd][:, 1] - (Pm[sd][:, 1] - C[1]) * Fm[sd][:, 0]) for sd in ("right", "left"))
wp = (tp >= t1) & (tp <= t2); cm = per_fase(fase_mis(tp[wp]), TQm[wp])
om = S[:, col[CK + "/speed"]]; acc = np.gradient(om, ts); IV = 10.0; TB = TQm[wp].mean()   # TQm è già nel verso del moto: freno = coppia media (positiva)
cp = per_fase(fase_p, sg * IV * acc + TB)
r2 = float(np.corrcoef(cm, cp)[0, 1]); ok2 = r2 >= 0.8
res["V2"] = {"r": round(r2, 3), "media_prevista": round(float(cp.mean()), 2), "media_misurata": round(float(cm.mean()), 2), "max_prevista": round(float(cp.max()), 1), "max_misurata": round(float(cm.max()), 1),
             "velocita_rpm_min_max": [round(float(np.abs(om).min() * 60 / 2 / np.pi), 1), round(float(np.abs(om).max() * 60 / 2 / np.pi), 1)], "ok": ok2}
print(f"V2 coppia delle gambe sulla pedivella: forma r {r2:.3f} (limite 0,8) {'✓' if ok2 else '✗'} · media {cp.mean():.2f} contro {cm.mean():.2f} N·m · massimo {cp.max():.1f} contro {cm.max():.1f} · cadenza {res['V2']['velocita_rpm_min_max']} rpm")
# V3: attivazioni contro MocoInverse di Clancy
ac, A, _ = sto(f"{pid}_clancy_J2.sto"); wa = (A[:, 0] >= t1) & (A[:, 0] <= t2); fa = fase_mis(A[wa, 0]); rr = {}
for side in ("r", "l"):
    for j, c in enumerate(ac):
        if c.endswith("/activation") and f"_{side}/" in c and c in col:
            am = per_fase(fa, A[wa, j]); ap = per_fase(fase_p, S[:, col[c]])
            if max(am.max(), ap.max()) > 0.05 and am.std() > 1e-4 and ap.std() > 1e-4: rr[c.split("/")[2]] = round(float(np.corrcoef(am, ap)[0, 1]), 3)
med = float(np.median(list(rr.values()))) if rr else float("nan"); ok3 = med >= 0.7
res["V3"] = {"r_mediana": round(med, 3), "muscoli": len(rr), "per_muscolo": rr, "ok": ok3}
print(f"V3 attivazioni contro MocoInverse di Clancy: r mediana {med:.3f} su {len(rr)} muscoli attivi (limite 0,7) {'✓' if ok3 else '✗'}")
print("   più bassi:", sorted(rr.items(), key=lambda x: x[1])[:6]); print("   più alti:", sorted(rr.items(), key=lambda x: -x[1])[:6])
# riserve
rs = {c.split("/")[-1]: round(float(np.abs(S[:, col[c]]).max()), 3) for c in cs if "riserva" in c and c.count("/") == 2}
print("riserve (controllo massimo; coppia = controllo × forza ottimale 0,1 o 10 N·m):", rs)
# sostegno del bacino (sella e busto): potenza media che mette nel sistema; non deve "pedalare" al posto dei muscoli
pot = 0.0
for c in ("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"):
    k = f"/forceset/sostegno_{c}"; v = f"/jointset/ground_pelvis/{c}/speed"
    if k in col and v in col: pot += float(np.mean(S[:, col[k]] * 100 * S[:, col[v]]))   # forza ottimale del sostegno: 100 N
import re as _re                                                            # 7/12: bacino retto solo dal vincolo del movimento imposto (nessun attuatore):
_uno = sorted({int(_re.match(r"lambda_cid(\d+)_p0$", n).group(1)) for n in col if _re.match(r"lambda_cid\d+_p0$", n) and n.replace("_p0", "_p1") not in col})
if not any(k.startswith("/forceset/sostegno_") for k in col):                # forza generalizzata del vincolo = −λ (convenzione di Simbody)
    for c, i in zip(("pelvis_tilt", "pelvis_list", "pelvis_rotation", "pelvis_tx", "pelvis_ty", "pelvis_tz"), _uno[:6]):
        v = f"/jointset/ground_pelvis/{c}/speed"
        if v in col: pot += float(np.mean(-S[:, col[f"lambda_cid{i}_p0"]] * S[:, col[v]]))
res["sostegno_bacino_potenza_media_W"] = round(pot, 2)
print(f"sostegno del bacino: potenza media {pot:.1f} W (deve essere piccola rispetto alla potenza ai pedali, ~{TB * 2 * np.pi * E.get('cadenza_rpm', 89) / 60:.0f} W)")
res["riserve_controllo_max"] = rs; res["esito"] = {"V1": ok1, "V2": ok2, "V3": ok3}
if OUT: json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
