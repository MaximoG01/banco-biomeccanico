"""Sprint (potenza massima sul giro) dai 40 muscoli copiati da OpenSim CON il vincolo del pedale.
Correzione del prototipo test/sprint40.js (osservazione di Jean, 5/12: la potenza alla pedivella è forza sul pedale × velocità del pedale).
La gamba (coscia, gamba, piede) è attaccata al pedale con un perno: il pedale riceve una forza (2 componenti) ma le articolazioni sono 3.
Le coppie dei muscoli devono quindi essere coerenti con una sola forza al pedale: per lo spostamento virtuale che tiene fermo il pedale
(vettore n, nullo dello Jacobiano del pedale) il lavoro di muscoli, peso e inerzia dei segmenti deve essere zero. Senza questo vincolo
la parte in più delle coppie farebbe ruotare il piede, non la pedivella.
Problema (programmazione lineare, HiGHS): variabili = attivazioni a[m, i] dei 40 muscoli in 72 posizioni (0,01–1); massimo della potenza
media Σ a·forza·velocità di accorciamento; vincoli: coerenza col pedale a ogni posizione; dinamica di attivazione (salita 15 ms, discesa
60 ms, come Moco) scritta come limiti lineari tra posizioni successive (ciclica). Muscoli: curve di DeGroote-Fregly (larghezza ×1,5 come
Clancy), tendine rigido. Segmenti: masse e inerzie di Winter. Bacino fermo.
Uso: python -I test/sprint40_lp.py <movimenti.json (da sprint40_export.js)> <muscoli-opensim.json> <uscita.json> [scala della forza]"""
import sys, json
import numpy as np
from scipy.optimize import linprog
sys.stdout.reconfigure(encoding="utf-8")
mov, MO, out = json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
SF = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0           # costante k: tensione specifica effettiva rispetto a quella di OpenSim (60 N/cm²)
WID = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0          # larghezza della curva forza-lunghezza attiva (DeGroote-Fregly originale 1,0; Clancy 1,5 per far convergere Moco)
import os
FIB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fibre-opensim.json"), encoding="utf-8"))["lente"]   # quota di fibre lente per muscolo (Clancy/Umberger)
VS, VF = 5.0, 15.0     # velocità massima delle fibre lente e veloci (lunghezze ottimali/s): media 10 con metà fibre = OpenSim (vecchio modello: stesse costanti)
# massa muscolare (Lee 2000, modello 2; risonanza): kg; quota nelle gambe delle donne +5,3% (Janssen 2000: −33% in basso contro −36% in totale)
SM = lambda t: 0.244 * t["mass"] + 7.80 * t["h"] / 100 + 6.6 * t.get("sex", 1) - 0.098 * t["age"] - 3.3
SMleg = lambda t: SM(t) * (1 if t.get("sex", 1) else 0.67 / (21.0 / 33.0))
SMREF = SMleg({"mass": 72, "h": 178, "age": 35, "sex": 1})
N = 72; g = np.array([0, -9.81])
B1 = [(0.815, 1.055, 0.162, 0.063), (0.433, 0.717, -0.030, 0.200), (0.100, 1.000, 0.354, 0.000)]
def fLa(l, w=None):
    w = WID if w is None else w
    x = 1 + (l - 1) / w; return sum(a * np.exp(-0.5 * ((x - b) / (c + d * x)) ** 2) for a, b, c, d in B1)
def fV(v):
    y = -8.149 * v - 0.374; return np.maximum(0, -0.3211346127989808 * np.log(y + np.sqrt(y * y + 1)) + 0.8825327733249912)
def fP(l):
    k, e0, lmin = 4, 0.6, 0.2; return np.maximum(0, (np.exp(k * (l - 1) / e0) - np.exp(k * (lmin - 1) / e0)) / (np.exp(k) - np.exp(k * (lmin - 1) / e0)))
JI = {"hip": 0, "knee": 1, "ankle": 2}
def Lpoly(m, Q):
    X = Q[:, [JI[j] for j in m["joints"]]]; return sum(c * np.prod(X ** np.array(e), axis=1) for e, c in zip(m["terms"], m["coef"]))
def grad(m, Q, eps=1e-5):
    G = np.zeros_like(Q)
    for k in range(3):
        d = np.zeros(3); d[k] = eps; G[:, k] = (Lpoly(m, Q + d) - Lpoly(m, Q - d)) / (2 * eps)
    return G
ep = lambda f: np.stack([-np.sin(f), np.cos(f)], 1); e = lambda f: np.stack([np.cos(f), np.sin(f)], 1)
WIN = {"coscia": (0.100, 0.433, 0.323), "gamba": (0.0465, 0.433, 0.302), "piede": (0.0145, 0.5, 0.475)}
def solve(t, sF=SF, ta=0.015, td=0.060):
    Q, A = np.array(t["q"]), np.array(t["A"]); w = t["cad"] * 2 * np.pi / 60; dt = 2 * np.pi / N / w
    Lf, Lt, Lfo = t["Lf"], t["Lt"], t["Lfoot"]; A2 = A[:, 2] + t["off"]; hip = np.array(t["hip"])
    sL = (Lf + Lt) / MO["seg_media"]
    # Jacobiano del pedale rispetto agli angoli di OpenSim (anca, ginocchio, caviglia) e vettore n che tiene fermo il pedale
    J0 = Lf * ep(A[:, 0]) + Lt * ep(A[:, 1]) + Lfo * ep(A2); J1 = -Lt * ep(A[:, 1]) - Lfo * ep(A2); J2 = Lfo * ep(A2)
    n = np.cross(np.stack([J0[:, 0], J1[:, 0], J2[:, 0]], 1), np.stack([J0[:, 1], J1[:, 1], J2[:, 1]], 1)); n /= np.linalg.norm(n, axis=1)[:, None]
    dphi = np.stack([n[:, 0], n[:, 0] - n[:, 1], n[:, 0] - n[:, 1] + n[:, 2]], 1)     # variazione degli angoli assoluti dei segmenti
    # peso e inerzia dei segmenti (Winter): lavoro virtuale lungo n
    knee = hip + Lf * e(A[:, 0]); ank = knee + Lt * e(A[:, 1])
    seg = {"coscia": (hip + WIN["coscia"][1] * Lf * e(A[:, 0]), A[:, 0], Lf, WIN["coscia"][1] * Lf * ep(A[:, 0]) * dphi[:, [0]]),
           "gamba": (knee + WIN["gamba"][1] * Lt * e(A[:, 1]), A[:, 1], Lt, Lf * ep(A[:, 0]) * dphi[:, [0]] + WIN["gamba"][1] * Lt * ep(A[:, 1]) * dphi[:, [1]]),
           "piede": (ank + 0.5 * Lfo * e(A2), A2, Lfo, Lf * ep(A[:, 0]) * dphi[:, [0]] + Lt * ep(A[:, 1]) * dphi[:, [1]] + 0.5 * Lfo * ep(A2) * dphi[:, [2]])}
    Qd = np.zeros(N)
    for k, (rc, ph, L, drc) in seg.items():
        ms = WIN[k][0] * t["mass"] * float(os.environ.get("INERZIA", 1)); I = ms * (WIN[k][2] * L) ** 2   # INERZIA=0: senza peso e inerzia dei segmenti (prova)
        acc = (np.roll(rc, -1, 0) - 2 * rc + np.roll(rc, 1, 0)) / dt ** 2; ph_u = np.unwrap(ph); alpha = (np.roll(ph_u, -1) - 2 * ph_u + np.roll(ph_u, 1)); alpha = (alpha + np.pi) % (2 * np.pi) - np.pi; alpha /= dt ** 2
        ki = {"coscia": 0, "gamba": 1, "piede": 2}[k]
        Qd += np.sum((ms * g - ms * acc) * drc, 1) - I * alpha * dphi[:, ki]
    # muscoli
    names = list(MO["muscles"]); nm = len(names); PA = np.zeros((nm, N)); PP = np.zeros((nm, N)); CA = np.zeros((nm, N)); CP = np.zeros((nm, N))
    for j, nmj in enumerate(names):
        m = MO["muscles"][nmj]; l0, lts = m["l0"] * sL, m["lts"] * sL; h = l0 * np.sin(m["pen"]); F0 = m["F0"] * sF * SMleg(t) / SMREF
        L = Lpoly(m, Q) * sL; Gr = grad(m, Q) * sL; lm = np.hypot(np.maximum(1e-4, L - lts), h); ca = np.maximum(1e-4, L - lts) / lm
        vm = (np.roll(lm, -1) - np.roll(lm, 1)) / (2 * dt); vL = (np.roll(L, -1) - np.roll(L, 1)) / (2 * dt)
        if os.environ.get("FIBRE"):   # PROVA, non predefinita (Jean 5/12: niente valori senza fonte): fibre lente/veloci 5/15 l0/s ed età −0,4%/anno del vecchio modello
            fs = min(0.95, max(0.05, FIB[nmj] + t.get("slow", 50) / 100 - 0.5)); vA = 1 - 0.004 * max(0, t["age"] - 30)
            fv = fs * fV(vm / (VS * vA * l0)) + (1 - fs) * fV(vm / (VF * vA * l0))
        else: fv = fV(vm / (m["vmax"] * l0))                                          # copiato da OpenSim: 10 lunghezze/s, un solo tipo di fibra
        Fa = F0 * fLa(lm / l0) * fv * ca; Fp = F0 * fP(lm / l0) * ca
        PA[j], PP[j] = Fa * -vL, Fp * -vL
        dLn = np.sum(Gr * n, 1)                              # variazione di lunghezza per lo spostamento che tiene fermo il pedale
        CA[j], CP[j] = -Fa * dLn, -Fp * dLn                  # lavoro virtuale della forza del muscolo (forza che accorcia: lavoro = −F·dL)
    nv = nm * N; idx = lambda j, i: j * N + i
    c = -PA.ravel()
    Aeq = np.zeros((N, nv)); beq = np.zeros(N)
    for i in range(N):
        for j in range(nm): Aeq[i, idx(j, i)] = CA[j, i]
        beq[i] = -(CP[:, i].sum() + Qd[i])
    ka, kd = 1 - np.exp(-dt / ta), 1 - np.exp(-dt / td); rows, cols, vals, b = [], [], [], []; r = 0
    for j in range(nm):
        for i in range(N):
            i2 = (i + 1) % N
            rows += [r, r]; cols += [idx(j, i2), idx(j, i)]; vals += [1, -(1 - ka)]; b.append(ka); r += 1        # salita limitata
            rows += [r, r]; cols += [idx(j, i), idx(j, i2)]; vals += [1 - kd, -1]; b.append(0); r += 1           # discesa limitata
    from scipy.sparse import csr_matrix
    Aub = csr_matrix((vals, (rows, cols)), shape=(r, nv))
    res = linprog(c, A_ub=Aub, b_ub=b, A_eq=Aeq, b_eq=beq, bounds=(0.01, 1), method="highs")
    if res.status != 0: return {"id": t["id"], "errore": res.message}
    a = res.x.reshape(nm, N); P = 2 * (np.sum(a * PA) + PP.sum()) / N
    # senza vincolo del pedale (come il prototipo) per confronto
    P0 = float("nan")
    if os.environ.get("SENZA_VINCOLO"):
        res0 = linprog(c, A_ub=Aub, b_ub=b, bounds=(0.01, 1), method="highs"); P0 = 2 * (np.sum(res0.x.reshape(nm, N) * PA) + PP.sum()) / N
    mus = {names[j]: round(float(2 * (a[j] @ PA[j] + PP[j].sum()) / N / 2), 1) for j in range(nm)}
    return {"id": t["id"], "cad": t["cad"], "crank": t["crank"], "P": round(float(P), 1), "P_senza_vincolo": round(float(P0), 1), "muscoli_W_gamba": mus}
R = [solve(t) for t in mov]
for r in R: print(r["id"], r.get("cad"), r.get("crank"), "P", r.get("P"), "senza vincolo", r.get("P_senza_vincolo"), r.get("errore", ""))
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
