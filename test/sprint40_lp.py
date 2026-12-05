"""Sprint (potenza massima sul giro) dai 40 muscoli copiati da OpenSim, con il vincolo del pedale e i tendini elastici.
- Vincolo del pedale (Jean, 5/12: la potenza alla pedivella è forza sul pedale × velocità del pedale): la gamba è attaccata al pedale con
  un perno, quindi le coppie dei muscoli + peso e inerzia dei segmenti (Winter) devono dare una sola forza al pedale (lavoro virtuale nullo
  per lo spostamento che tiene fermo il pedale, vettore n).
- Valori copiati dal modello di Clancy (P06_moco_modello.osim): attivazione 10 ms, disattivazione 40 ms; fibre passive 70% di allungamento
  a forza massima; 23 muscoli con tendine elastico (4,9% di allungamento a forza massima), gli altri rigidi; velocità massima 10 l0/s;
  curve di DeGroote-Fregly 2016 (forza-lunghezza attiva con larghezza originale 1,0; Clancy usa 1,5 solo per far convergere Moco).
- Tendini elastici (Jean: il tendine accumula energia e la restituisce): con il tendine elastico le fibre non seguono il movimento; si
  simulano (equilibrio forza del tendine = forza della fibra, passo implicito) e si riottimizzano le attivazioni con programmazione lineare
  successiva (linearizzazione attorno alla simulazione, regione di fiducia), tenendo la soluzione con la potenza VERA (simulata) più alta.
- Forza massima ∝ massa muscolare delle gambe (Lee 2000 con sesso ed età; Janssen 2000 per la quota delle donne) · k (costante unica).
Uso: python -I test/sprint40_lp.py <movimenti.json (da sprint40_export.js)> <muscoli-opensim.json> <uscita.json> [k] [larghezza]
Variabili d'ambiente per prove: TENDINI=0 (tutti rigidi), FIBRE=1 (fibre 5/15 l0/s del vecchio modello, senza fonte), INERZIA=x."""
import sys, json, os
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
N = 72; g = np.array([0, -9.81]); TA, TD, E0P, TSTRAIN = 0.010, 0.040, 0.7, 0.049
COMPL = {"addlong", "addmagIsch", "bflh140", "edl", "ehl", "fdl", "fhl", "gaslat140", "gasmed", "glmin3", "perbrev", "perlong", "piri", "recfem",
         "semimem", "semiten", "soleus", "tfl", "tibant", "tibpost", "vasint", "vaslat140", "vasmed"}
H = os.path.dirname(os.path.abspath(__file__))
FIB = json.load(open(os.path.join(H, "fibre-opensim.json"), encoding="utf-8"))["lente"]
VS, VF = 5.0, 15.0
SM = lambda t: 0.244 * t["mass"] + 7.80 * t["h"] / 100 + 6.6 * t.get("sex", 1) - 0.098 * t["age"] - 3.3        # Lee 2000, modello 2 (kg)
SMleg = lambda t: SM(t) * (1 if t.get("sex", 1) else 0.67 / (21.0 / 33.0))                                       # Janssen 2000
SMREF = SMleg({"mass": 72, "h": 178, "age": 35, "sex": 1})
B1 = [(0.815, 1.055, 0.162, 0.063), (0.433, 0.717, -0.030, 0.200), (0.100, 1.000, 0.354, 0.000)]
WID = 1.0
def fLa(l):
    x = 1 + (l - 1) / WID; return sum(a * np.exp(-0.5 * ((x - b) / (c + d * x)) ** 2) for a, b, c, d in B1)
D1, D2, D3, D4 = -0.3211346127989808, -8.149, -0.374, 0.8825327733249912
def fV(v):
    y = D2 * v + D3; return np.maximum(0, D1 * np.log(y + np.sqrt(y * y + 1)) + D4)
def fP(l):
    k, lmin = 4, 0.2; return np.maximum(0, (np.exp(k * (l - 1) / E0P) - np.exp(k * (lmin - 1) / E0P)) / (np.exp(k) - np.exp(k * (lmin - 1) / E0P)))
C1, C2, C3 = 0.200, 0.995, 0.250; KT = np.log((1.0 + C3) / C1) / (1.0 + TSTRAIN - C2)
def fT(lt): return np.maximum(0, C1 * np.exp(KT * (lt - C2)) - C3)        # forza normalizzata del tendine (DeGroote-Fregly)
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

def prepara(t, MO, sF):
    Q, A = np.array(t["q"]), np.array(t["A"]); w = t["cad"] * 2 * np.pi / 60; dt = 2 * np.pi / N / w
    Lf, Lt, Lfo = t["Lf"], t["Lt"], t["Lfoot"]; A2 = A[:, 2] + t["off"]; hip = np.array(t["hipP"]) if "hipP" in t else np.array(t["hip"]); sL = (Lf + Lt) / MO["seg_media"]   # anca lungo il giro (bacino che si inclina), se data
    J0 = Lf * ep(A[:, 0]) + Lt * ep(A[:, 1]) + Lfo * ep(A2); J1 = -Lt * ep(A[:, 1]) - Lfo * ep(A2); J2 = Lfo * ep(A2)
    n = np.cross(np.stack([J0[:, 0], J1[:, 0], J2[:, 0]], 1), np.stack([J0[:, 1], J1[:, 1], J2[:, 1]], 1)); n /= np.linalg.norm(n, axis=1)[:, None]
    dphi = np.stack([n[:, 0], n[:, 0] - n[:, 1], n[:, 0] - n[:, 1] + n[:, 2]], 1)
    knee = hip + Lf * e(A[:, 0]); ank = knee + Lt * e(A[:, 1])
    seg = {"coscia": (hip + WIN["coscia"][1] * Lf * e(A[:, 0]), A[:, 0], Lf, WIN["coscia"][1] * Lf * ep(A[:, 0]) * dphi[:, [0]], 0),
           "gamba": (knee + WIN["gamba"][1] * Lt * e(A[:, 1]), A[:, 1], Lt, Lf * ep(A[:, 0]) * dphi[:, [0]] + WIN["gamba"][1] * Lt * ep(A[:, 1]) * dphi[:, [1]], 1),
           "piede": (ank + 0.5 * Lfo * e(A2), A2, Lfo, Lf * ep(A[:, 0]) * dphi[:, [0]] + Lt * ep(A[:, 1]) * dphi[:, [1]] + 0.5 * Lfo * ep(A2) * dphi[:, [2]], 2)}
    Qd = np.zeros(N)
    for k, (rc, ph, L, drc, ki) in seg.items():
        ms = WIN[k][0] * t["mass"] * float(os.environ.get("INERZIA", 1)); I = ms * (WIN[k][2] * L) ** 2
        acc = (np.roll(rc, -1, 0) - 2 * rc + np.roll(rc, 1, 0)) / dt ** 2; ph_u = np.unwrap(ph)
        alpha = np.roll(ph_u, -1) - 2 * ph_u + np.roll(ph_u, 1); alpha = ((alpha + np.pi) % (2 * np.pi) - np.pi) / dt ** 2
        Qd += np.sum((ms * g - ms * acc) * drc, 1) - I * alpha * dphi[:, ki]
    names = list(MO["muscles"]); P = {k: [] for k in ("l0", "lts", "h", "F0", "vmax", "L", "vL", "dLn", "comp", "fs")}
    for nmj in names:
        m = MO["muscles"][nmj]; l0 = m["l0"] * sL; L = Lpoly(m, Q) * sL
        P["l0"].append(l0); P["lts"].append(m["lts"] * sL); P["h"].append(l0 * np.sin(m["pen"])); P["F0"].append(m["F0"] * sF * SMleg(t) / SMREF)
        P["vmax"].append(m["vmax"] * l0); P["L"].append(L); P["vL"].append((np.roll(L, -1) - np.roll(L, 1)) / (2 * dt))
        P["dLn"].append(np.sum(grad(m, Q) * sL * n, 1)); P["comp"].append(nmj in COMPL and os.environ.get("TENDINI", "1") != "0")
        P["fs"].append(min(0.95, max(0.05, FIB[nmj] + t.get("slow", 50) / 100 - 0.5)))
    P = {k: np.array(v) for k, v in P.items()}; P.update(names=names, dt=dt, Qd=Qd, age=t["age"])
    return P
def forzav(P, lm, vm, idx=slice(None)):
    """forza attiva per attivazione unitaria × fV (con fibre lente/veloci solo se FIBRE=1)"""
    l0, vmax = P["l0"][idx], P["vmax"][idx]
    if os.environ.get("FIBRE"):
        vA = 1 - 0.004 * max(0, P["age"] - 30); fs = P["fs"][idx][:, None]
        return fLa(lm / l0[:, None]) * (fs * fV(vm / (VS * vA * l0[:, None])) + (1 - fs) * fV(vm / (VF * vA * l0[:, None])))
    return fLa(lm / l0[:, None]) * fV(vm / vmax[:, None])
def rigidi(P, idx):
    L, lts, h = P["L"][idx], P["lts"][idx][:, None], P["h"][idx][:, None]
    lm = np.hypot(np.maximum(1e-4, L - lts), h); ca = np.maximum(1e-4, L - lts) / lm; vm = (np.roll(lm, -1, 1) - np.roll(lm, 1, 1)) / (2 * P["dt"])
    F0 = P["F0"][idx][:, None]; return F0 * forzav(P, lm, vm, idx) * ca, F0 * fP(lm / P["l0"][idx][:, None]) * ca
def simula(P, a, idx, S=6, cicli=2, it=24):
    """muscoli con tendine elastico: equilibrio forza del tendine = forza della fibra (passo implicito, bisezione sulla velocità della fibra)"""
    L, l0, lts, h, vmax = P["L"][idx], P["l0"][idx], P["lts"][idx], P["h"][idx], P["vmax"][idx]; dts = P["dt"] / S; nc = len(l0)
    fr = np.arange(N * S) / S; i0 = np.floor(fr).astype(int) % N; i1 = (i0 + 1) % N; wgt = fr - np.floor(fr)
    Ls = L[:, i0] * (1 - wgt) + L[:, i1] * wgt; As = a[:, i0] * (1 - wgt) + a[:, i1] * wgt
    lm = np.hypot(np.maximum(1e-4, Ls[:, 0] - lts), h); out_lm = np.zeros((nc, N)); out_vm = np.zeros((nc, N)); out_ft = np.zeros((nc, N))
    for c in range(cicli):
        for k in range(N * S):
            lo, hi = -vmax * 0.999, vmax * 1.5
            for _ in range(it):
                v = (lo + hi) / 2; l = np.maximum(h * 1.001, lm + v * dts); ct = np.sqrt(l * l - h * h); lt = Ls[:, k] - ct
                ft = fT(lt / lts); fm = ct / l * (As[:, k] * fLa(l / l0) * fV(v / vmax) + fP(l / l0))
                up = ft > fm; lo = np.where(up, v, lo); hi = np.where(up, hi, v)
            v = (lo + hi) / 2; lm = np.maximum(h * 1.001, lm + v * dts)
            if c == cicli - 1 and k % S == 0:
                j = k // S; out_lm[:, j] = lm; out_vm[:, j] = v; ct = np.sqrt(lm * lm - h * h); out_ft[:, j] = fT((Ls[:, k] - ct) / lts)
    return out_lm, out_vm, out_ft
def lp(P, FA, FP, lb, ub):
    nm = FA.shape[0]; nv = nm * N; idx = lambda j, i: j * N + i; PA = FA * -P["vL"]
    Aeq = np.zeros((N, nv)); beq = np.zeros(N)
    for i in range(N):
        for j in range(nm): Aeq[i, idx(j, i)] = -FA[j, i] * P["dLn"][j, i]
        beq[i] = -(np.sum(-FP[:, i] * P["dLn"][:, i]) + P["Qd"][i])
    ka, kd = 1 - np.exp(-P["dt"] / TA), 1 - np.exp(-P["dt"] / TD); rows, cols, vals, b = [], [], [], []; r = 0
    for j in range(nm):
        for i in range(N):
            i2 = (i + 1) % N
            rows += [r, r]; cols += [idx(j, i2), idx(j, i)]; vals += [1, -(1 - ka)]; b.append(ka); r += 1
            rows += [r, r]; cols += [idx(j, i), idx(j, i2)]; vals += [1 - kd, -1]; b.append(0); r += 1
    res = linprog(-PA.ravel(), A_ub=csr_matrix((vals, (rows, cols)), shape=(r, nv)), b_ub=b, A_eq=Aeq, b_eq=beq, bounds=list(zip(lb.ravel(), ub.ravel())), method="highs")
    return (res.x.reshape(nm, N) if res.status == 0 else None), res
def solve(t, MO, sF=1.0, iters=8):
    P = prepara(t, MO, sF); nm = len(P["names"]); C = np.where(P["comp"])[0]; Rg = np.where(~P["comp"])[0]
    FA = np.zeros((nm, N)); FP = np.zeros((nm, N)); FA[Rg], FP[Rg] = rigidi(P, Rg); FA[C], FP[C] = rigidi(P, C)       # partenza: tutti rigidi
    a, res = lp(P, FA, FP, np.full((nm, N), 0.01), np.ones((nm, N)))
    if a is None: return {"id": t["id"], "errore": res.message}
    P_rigido = 2 * float(np.sum((a * FA + FP) * -P["vL"])) / N
    def vera(a):
        F = a * FA + FP; F = F.copy(); dl = None
        if len(C):
            lm, vm, ft = simula(P, a[C], C); F[C] = P["F0"][C][:, None] * ft
            ca = np.sqrt(np.maximum(lm ** 2 - P["h"][C][:, None] ** 2, 1e-12)) / lm
            dl = (P["F0"][C][:, None] * forzav(P, lm, vm, C) * ca, P["F0"][C][:, None] * fP(lm / P["l0"][C][:, None]) * ca)
        pw = 2 * float(np.sum(F * -P["vL"])) / N; resid = np.sum(-F * P["dLn"], 0) + P["Qd"]
        return pw, dl, float(np.sqrt(np.mean(resid ** 2)))
    if not len(C): return {"id": t["id"], "cad": t["cad"], "crank": t["crank"], "P": round(P_rigido, 1), "P_rigido": round(P_rigido, 1)}
    best_a = a; best, dl, rr = vera(a); delta = 0.3; storia = [round(best, 1)]
    for k in range(iters):
        FA[C], FP[C] = dl
        a2, res = lp(P, FA, FP, np.maximum(0.01, best_a - delta), np.minimum(1, best_a + delta))
        if a2 is None: delta /= 2; continue
        pw, dl2, rr2 = vera(a2); storia.append(round(pw, 1))
        if pw > best: best, best_a, dl, rr = pw, a2, dl2, rr2
        else: delta /= 2
        if delta < 0.02: break
    F = best_a * FA + FP
    if dl is not None: FA[C], FP[C] = dl
    mus = {P["names"][j]: round(float(np.mean(F[j] * -P["vL"][j])), 1) for j in range(nm)}                  # W per gamba (linearizzato attorno alla soluzione)
    return {"id": t["id"], "cad": t["cad"], "crank": t["crank"], "P": round(best, 1), "P_rigido": round(P_rigido, 1), "residuo_vincolo_W": round(rr, 1), "storia": storia,
            "muscoli_W_gamba": mus, "attivazione_media": {P["names"][j]: round(float(best_a[j].mean()), 3) for j in range(nm)}}
# ---- due tipi di fibra per muscolo (Lai, Dick, Biewener, Wakeling 2021, J R Soc Interface, doi 10.1098/rsif.2020.0765, §2.3) ----
# lente: velocità massima 5 l0/s, curvatura forza-velocità 0,18, attivazione 45 ms; veloci: 10 l0/s, 0,25, 25 ms; disattivazione = attivazione / 0,6.
# Forza massima divisa tra i due tipi secondo la quota di fibre lente del muscolo (Clancy/Umberger, spostata dalla quota del ciclista).
# Ogni tipo ha la sua attivazione (due elementi contrattili indipendenti, come nel modello di Lai); tendini rigidi in questa versione.
FT = {"lente": (5.0, 0.18, 0.045, 0.045 / 0.6), "veloci": (10.0, 0.25, 0.025, 0.025 / 0.6)}
def fV_hill(v, vmax, k):
    """forza-velocità: accorciamento con la curva di Hill (curvatura k = a/F0), allungamento con la parte eccentrica di DeGroote-Fregly"""
    u = -v / vmax; conc = np.maximum(0, (1 - u) / (1 + u / k)); return np.where(v < 0, conc, fV(v / vmax))
def solve2(t, MO, sF=1.0):
    P = prepara(t, MO, sF); nm = len(P["names"]); L, lts, h = P["L"], P["lts"][:, None], P["h"][:, None]; l0 = P["l0"][:, None]
    lm = np.hypot(np.maximum(1e-4, L - lts), h); ca = np.maximum(1e-4, L - lts) / lm; vm = (np.roll(lm, -1, 1) - np.roll(lm, 1, 1)) / (2 * P["dt"])
    fs = P["fs"][:, None]; FAs, FAf = [], []
    vs, ks, _, _ = FT["lente"]; vf, kf, _, _ = FT["veloci"]
    FAs = P["F0"][:, None] * fs * fLa(lm / l0) * fV_hill(vm, vs * l0, ks) * ca
    FAf = P["F0"][:, None] * (1 - fs) * fLa(lm / l0) * fV_hill(vm, vf * l0, kf) * ca
    FP = P["F0"][:, None] * fP(lm / l0) * ca
    FA = np.vstack([FAs, FAf]); FPd = np.vstack([FP, np.zeros_like(FP)])                                # passiva contata una volta
    P2 = dict(P); P2["vL"] = np.vstack([P["vL"], P["vL"]]); P2["dLn"] = np.vstack([P["dLn"], P["dLn"]])
    TAv = np.array([FT["lente"][2]] * nm + [FT["veloci"][2]] * nm); TDv = np.array([FT["lente"][3]] * nm + [FT["veloci"][3]] * nm)
    a, res = lp_tempi(P2, FA, FPd, np.full((2 * nm, N), 0.0), np.ones((2 * nm, N)), TAv, TDv)
    if a is None: return {"id": t["id"], "errore": res.message}
    pw = 2 * float(np.sum((a * FA + FPd) * -P2["vL"])) / N
    q = {"lente_W": round(float(np.sum(a[:nm] * FA[:nm] * -P["vL"]) * 2 / N), 1), "veloci_W": round(float(np.sum(a[nm:] * FA[nm:] * -P["vL"]) * 2 / N), 1)}
    return {"id": t["id"], "cad": t["cad"], "crank": t["crank"], "P": round(pw, 1), "quote": q}
def lp_tempi(P, FA, FP, lb, ub, TAv, TDv):
    """come lp() ma con tempi di attivazione diversi per ogni riga (tipo di fibra)"""
    nm = FA.shape[0]; nv = nm * N; idx = lambda j, i: j * N + i; PA = FA * -P["vL"]
    Aeq = np.zeros((N, nv)); beq = np.zeros(N)
    for i in range(N):
        for j in range(nm): Aeq[i, idx(j, i)] = -FA[j, i] * P["dLn"][j, i]
        beq[i] = -(np.sum(-FP[:, i] * P["dLn"][:, i]) + P["Qd"][i])
    rows, cols, vals, b = [], [], [], []; r = 0
    for j in range(nm):
        ka, kd = 1 - np.exp(-P["dt"] / TAv[j]), 1 - np.exp(-P["dt"] / TDv[j])
        for i in range(N):
            i2 = (i + 1) % N
            rows += [r, r]; cols += [idx(j, i2), idx(j, i)]; vals += [1, -(1 - ka)]; b.append(ka); r += 1
            rows += [r, r]; cols += [idx(j, i), idx(j, i2)]; vals += [1 - kd, -1]; b.append(0); r += 1
    res = linprog(-PA.ravel(), A_ub=csr_matrix((vals, (rows, cols)), shape=(r, nv)), b_ub=b, A_eq=Aeq, b_eq=beq, bounds=list(zip(lb.ravel(), ub.ravel())), method="highs")
    return (res.x.reshape(nm, N) if res.status == 0 else None), res
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    mov, MO, out = json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
    sF = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    if len(sys.argv) > 5: WID = float(sys.argv[5])
    R = []
    for t in mov:
        r = solve2(t, MO, sF) if os.environ.get('FIBRE2') else solve(t, MO, sF); R.append(r); print(r["id"], r.get("cad"), r.get("crank"), "P", r.get("P"), "rigido", r.get("P_rigido"), r.get("storia", ""), r.get("errore", ""), flush=True)
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
