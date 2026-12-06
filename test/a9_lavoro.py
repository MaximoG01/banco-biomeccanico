"""Test A9 (proposta di Jean, 5/12): cadenza di minimo costo muscolare per watt, dal modello a 40 muscoli, senza EMG.
Scheda (scritta prima del calcolo):
  grandezza = cadenza con il costo di attivazione minimo a potenza fissa (2,5 W/kg, come Queensland);
  criterio  = min Σ_muscoli volume·attivazione media (volume ∝ F0·l0; è il criterio 'energetico' CFa,vol di Riveros-Matthey 2026, R² 0,75 con
              la cadenza libera); controllo: min Σ attivazione. Il range di contrazione ottimale entra da solo: vicino alla lunghezza e alla
              velocità ottimali la stessa forza costa meno attivazione (curve forza-lunghezza e forza-velocità di DeGroote-Fregly copiate);
  vincoli   = potenza alla pedivella = 2,5 W/kg; una sola forza al pedale (coppie dei muscoli + peso e inerzia di coscia, gamba, piede, Winter);
              dinamica di attivazione 10/40 ms (Clancy); tendini rigidi (prima versione); bacino fermo (limite dichiarato);
  confronto = cadenza scelta liberamente, Queensland sella normale 95,5 ± 12 rpm (Riveros-Matthey 2026);
  confutazione = minimo a più di 10 rpm da 95,5.
Ciclista: massa e altezza medie dei soggetti Queensland (79,1 kg, 178 cm), sella predefinita del banco.
Uso: python test/a9_lavoro.py <uscita.json>"""
import sys, os, json, subprocess, tempfile
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import sprint40_lp as S
MO = json.load(open(os.path.join(H, "muscoli-opensim.json"), encoding="utf-8")); N = S.N
def costo(t, Pw, peso="volume", k=0.634, quad=0):
    P = S.prepara(t, MO, k); nm = len(P["names"]); FA, FP = S.rigidi(P, np.arange(nm))
    vol = P["F0"] * P["l0"] if peso == "volume" else np.ones(nm); vol = vol / vol.sum()
    if quad and os.environ.get("TENDINI") == "1":
        # tendini elastici (23 muscoli di Clancy): le fibre si simulano con le attivazioni trovate e si ricalcola, a passi, finché le attivazioni non cambiano
        C = np.where(P["comp"])[0]; r = costo_quad(P, FA, FP, vol, Pw, quad); storia = []
        for it in range(6):
            if r is None: return None
            lm, vm, ft = S.simula(P, r["a"][C], C)
            ca = np.sqrt(np.maximum(lm ** 2 - P["h"][C][:, None] ** 2, 1e-12)) / lm
            FA[C] = P["F0"][C][:, None] * S.forzav(P, lm, vm, C) * ca; FP[C] = P["F0"][C][:, None] * S.fP(lm / P["l0"][C][:, None]) * ca
            r2 = costo_quad(P, FA, FP, vol, Pw, quad)
            if r2 is None: break
            d = float(np.abs(r2["a"] - r["a"]).max()); storia.append(round(d, 3)); r = r2
            if d < 0.02: break
        r["tendini_passi"] = storia; return r
    if quad: return costo_quad(P, FA, FP, vol, Pw, quad)
    idx = lambda j, i: j * N + i; nv = nm * N
    c = np.repeat(vol / N, N)                                                   # Σ volume · attivazione media
    Aeq = np.zeros((N + 1, nv)); beq = np.zeros(N + 1)
    for i in range(N):
        for j in range(nm): Aeq[i, idx(j, i)] = -FA[j, i] * P["dLn"][j, i]
        beq[i] = -(np.sum(-FP[:, i] * P["dLn"][:, i]) + P["Qd"][i])
    PA = FA * -P["vL"]; Aeq[N] = PA.ravel(); beq[N] = Pw / 2 * N - FP.__mul__(-P["vL"]).sum()   # potenza di una gamba = metà
    ka, kd = 1 - np.exp(-P["dt"] / S.TA), 1 - np.exp(-P["dt"] / S.TD); rows, cols, vals, b = [], [], [], []; r = 0
    for j in range(nm):
        for i in range(N):
            i2 = (i + 1) % N
            rows += [r, r]; cols += [idx(j, i2), idx(j, i)]; vals += [1, -(1 - ka)]; b.append(ka); r += 1
            rows += [r, r]; cols += [idx(j, i), idx(j, i2)]; vals += [1 - kd, -1]; b.append(0); r += 1
    res = linprog(c, A_ub=csr_matrix((vals, (rows, cols)), shape=(r, nv)), b_ub=b, A_eq=Aeq, b_eq=beq, bounds=(0.01, 1), method="highs")
    if res.status != 0: return None
    a = res.x.reshape(nm, N)
    # diagnostica del range di contrazione: quota di forza prodotta con fibre entro ±10% della lunghezza ottimale
    return {"costo": float(res.fun), "att_media": float(a.mean()), "att_max": float(a.max())}
def costo_quad(P, FA, FP, vol, Pw, K):
    """costo al quadrato (fatica): Σ volume·attivazione², approssimato con K tratti lineari crescenti (programmazione lineare esatta per funzioni convesse)"""
    from scipy.sparse import eye, kron, hstack, vstack, identity
    nm = FA.shape[0]; na = nm * N; w = 0.99 / K
    B = kron(identity(na), np.ones((1, K)), format="csr")                     # a = 0,01 + B·s
    slope = np.array([(2 * k + 1) * w for k in range(K)])                       # pendenza del tratto k di a² (da 0)
    c = np.concatenate([np.tile(slope, na) * np.repeat(np.repeat(vol / N, N), K)])
    Aeq = np.zeros((N + 1, na)); beq = np.zeros(N + 1)
    for i in range(N):
        Aeq[i, np.arange(nm) * N + i] = -FA[:, i] * P["dLn"][:, i]
        beq[i] = -(np.sum(-FP[:, i] * P["dLn"][:, i]) + P["Qd"][i]) - 0.01 * np.sum(-FA[:, i] * P["dLn"][:, i])
    PA = FA * -P["vL"]; Aeq[N] = PA.ravel(); beq[N] = Pw / 2 * N - np.sum(FP * -P["vL"]) - 0.01 * PA.sum()
    ka, kd = 1 - np.exp(-P["dt"] / S.TA), 1 - np.exp(-P["dt"] / S.TD); rows, cols, vals, b = [], [], [], []; r = 0
    for j in range(nm):
        for i in range(N):
            i1, i2 = j * N + i, j * N + (i + 1) % N
            rows += [r, r]; cols += [i2, i1]; vals += [1, -(1 - ka)]; b.append(ka - 0.01 * ka); r += 1
            rows += [r, r]; cols += [i1, i2]; vals += [1 - kd, -1]; b.append(0.01 * kd); r += 1
    D = csr_matrix((vals, (rows, cols)), shape=(r, na))
    res = linprog(c, A_ub=D @ B, b_ub=b, A_eq=csr_matrix(Aeq) @ B, b_eq=beq, bounds=(0, w), method="highs")
    if res.status != 0: return None
    a = 0.01 + (B @ res.x).reshape(nm, N)
    return {"costo": float(np.sum(vol[:, None] * a ** 2) / N), "att_media": float(a.mean()), "att_max": float(a.max()), "muscoli_sopra_50pct": int(np.sum(a.max(1) > 0.5)), "a": a, "F": a * FA + FP}
if __name__ == "__main__":
    CAD = [50, 60, 70, 80, 90, 100, 110, 120]; mass, h = 79.1, 178
    prove = [dict(id=f"c{c}", cad=c, mass=mass, h=h, age=35) for c in CAD]
    td = tempfile.mkdtemp(); fp, fm = os.path.join(td, "p.json"), os.path.join(td, "m.json")
    json.dump(prove, open(fp, "w")); subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True, capture_output=True)
    mov = json.load(open(fm, encoding="utf-8")); Pw = 2.5 * mass; out = {"potenza_W": Pw, "risultati": {}}
    QUAD = int(os.environ.get("QUAD", 0))
    for peso in ("volume", "uguale"):
        rows = []
        for t in mov:
            r = costo(t, Pw, peso, quad=QUAD); rows.append((t["cad"], r["costo"] if r else np.nan, r["att_max"] if r else np.nan))
            if r and "tendini_passi" in r: print(f"   {t['cad']} rpm: passi dei tendini (cambio massimo di attivazione) {r['tendini_passi']}", flush=True)
        cs = np.array([x[0] for x in rows]); y = np.array([x[1] for x in rows]); ok = np.isfinite(y)
        k = int(np.nanargmin(y)); k = min(max(k, 1), len(cs) - 2); a2, b2, c2 = np.polyfit(cs[k - 1:k + 2], y[k - 1:k + 2], 2); cmin = -b2 / (2 * a2) if a2 > 0 else cs[k]
        print(f"peso {peso}: costo per cadenza " + " · ".join(f"{c} rpm {v:.4f}" for c, v, _ in rows) + f"\n   minimo a {cmin:.0f} rpm (cadenza libera Queensland 95,5 ± 12) · attivazione massima " + ", ".join(f"{m_:.2f}" for _, _, m_ in rows))
        out["risultati"][peso] = {"costo": {int(c): v for c, v, _ in rows}, "minimo_rpm": round(float(cmin), 1)}
    v = out["risultati"]["volume"]["minimo_rpm"]; out["esito"] = "non confutata" if abs(v - 95.5) <= 10 else "confutata"
    print("esito (criterio pesato sul volume, ±10 rpm da 95,5):", out["esito"])
    json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
