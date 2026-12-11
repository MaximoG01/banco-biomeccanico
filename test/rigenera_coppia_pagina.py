"""Rigenera le costanti della pagina che dipendono dalla coppia media per gamba dei 16 ciclisti (11/12/2026), dopo l'errore trovato in
test/copia_opensim.py: la coppia era una media nel tempo su finestre con un numero non intero di giri (P06 10,35 invece di 7,72 N·m, P14 0,58 invece di 1,67).
Ingressi: test/libreria-opensim.json (potenze e attivazioni dei 40 muscoli per settore di 5°, angoli), test/coppia-per-grado.json (coppia per grado e
forze tangenziale e radiale del pedale destro per settore, test/coppia_per_grado.py), index.html (costanti attuali).
Uscite: index.html con OSC.T, OSC.act, OSC.xrange, OSP.pot e FVM ricalcolati (stesse formule della pagina: y = a + b · coppia [+ c · x]).
- OSC.act: per i muscoli con covariata (gluteo ← ginocchio in basso, ischiocrurali ← anca media) x si prende dagli angoli per settore della libreria
  (prima dalla serie nel tempo: campo 19,3–43,7° contro 19,7–44,3°).
- FVM: lo script originale non c'è; ricostruito dalle forze per settore nella finestra delle simulazioni (con la coppia vecchia riproduce la forma, r 0,998).
- Verifica "lascia fuori uno" con la coppia vecchia e con quella nuova: potenza per grado dei gruppi muscolari e attivazioni.
Uso: python -I test/rigenera_coppia_pagina.py [--scrivi]"""
import sys, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = open("index.html", encoding="utf-8").read(); dec = json.JSONDecoder()
def leggi(nome):
    i = H.index(f"const {nome} = ") + len(f"const {nome} = "); v, j = dec.raw_decode(H[i:]); return v, i, i + j
OSC, *_ = leggi("OSC"); OSP, *_ = leggi("OSP"); FVM, *_ = leggi("FVM")
L = json.load(open("test/libreria-opensim.json", encoding="utf-8"))["ciclisti"]; C = json.load(open("test/coppia-per-grado.json", encoding="utf-8"))
R = sorted(L); assert R == sorted(C) == sorted(OSC["T"])
T_old = np.array([OSC["T"][p] for p in R]); T_new = np.array([C[p]["coppia_gamba_Nm"] for p in R])
XV = {p: {"knee": float(np.min(L[p]["angoli_deg"]["knee"])), "hip": float(np.mean(L[p]["angoli_deg"]["hip"]))} for p in R}
GRUPPI = {"gluteo": ["glmax1", "glmax2", "glmax3"], "ischiocrurali": ["bflh140", "semimem", "semiten"], "vasti": ["vaslat140", "vasmed", "vasint"],
          "retto femorale": ["recfem"], "ileopsoas": ["iliacus", "psoas"], "gastrocnemio": ["gaslat140", "gasmed"], "soleo": ["soleus"], "tibiale": ["tibant"]}
def lsq(X, Y): return np.linalg.lstsq(X, Y, rcond=None)[0]
def loo(T, chiave):
    """errore relativo medio (RMS per grado / RMS osservato) lasciando fuori un ciclista alla volta, per gruppo"""
    out = {}
    for g, ms in GRUPPI.items():
        er = []
        for k in range(16):
            tr = [j for j in range(16) if j != k]; X = np.c_[np.ones(15), T[tr]]
            Y = np.array([sum(np.array(L[R[j]]["muscoli"][m][chiave]) for m in ms) for j in tr]); c = lsq(X, Y)
            obs = sum(np.array(L[R[k]]["muscoli"][m][chiave]) for m in ms); pred = c[0] + c[1] * T[k]
            er.append(np.sqrt(((pred - obs) ** 2).mean()) / np.sqrt((obs ** 2).mean()))
        out[g] = round(100 * float(np.mean(er)), 1)
    return out
print("verifica lascia fuori uno (errore % medio per grado):")
for chiave, nome in (("W", "potenza"), ("attivazione", "attivazione")):
    a, b = loo(T_old, chiave), loo(T_new, chiave)
    print(f"  {nome}: " + " · ".join(f"{g} {a[g]:.0f} → {b[g]:.0f}" for g in GRUPPI) + f"  | media {np.mean(list(a.values())):.1f} → {np.mean(list(b.values())):.1f}")
# nuove costanti
X = np.c_[np.ones(16), T_new]
pot = {}
for m in OSP["pot"]:
    c = lsq(X, np.array([L[p]["muscoli"][m]["W"] for p in R])); pot[m] = {"a": c[0].round(2).tolist(), "b": c[1].round(3).tolist()}
act = {}
for m, old in OSC["act"].items():
    Y = np.array([L[p]["muscoli"][m]["attivazione"] for p in R])
    if "c" in old:
        k = old["x"]; c = lsq(np.array([[1, T_new[j], XV[p][k]] for j, p in enumerate(R)]), Y)
        act[m] = {"a": (c[0] * 1000).round().astype(int).tolist(), "b": (c[1] * 1e5).round().astype(int).tolist(), "c": (c[2] * 1e5).round().astype(int).tolist(), "x": k}
    else:
        c = lsq(X, Y); act[m] = {"a": (c[0] * 1000).round().astype(int).tolist(), "b": (c[1] * 1e5).round().astype(int).tolist()}
fvm = {}
for k, (ka, kb), dig in (("ft_N", ("fa", "fb"), (1, 3)), ("fr_N", ("ra", "rb"), (1, 3))):
    c = lsq(X, np.array([C[p][k] for p in R])); fvm[ka] = c[0].round(dig[0]).tolist(); fvm[kb] = c[1].round(dig[1]).tolist()
    c0 = lsq(np.c_[np.ones(16), T_old], np.array([C[p][k] for p in R]))
    print(f"FVM {ka}/{kb}: con la coppia vecchia forma r {np.corrcoef(c0[1], FVM[kb])[0, 1]:.3f} con l'attuale; nuova pendenza contro attuale r {np.corrcoef(c[1], FVM[kb])[0, 1]:.3f}")
OSC2 = dict(OSC); OSC2["T"] = {p: round(float(t), 2) for p, t in zip(R, T_new)}; OSC2["act"] = act
OSC2["xrange"] = {k: [round(min(XV[p][k] for p in R), 1), round(max(XV[p][k] for p in R), 1)] for k in ("knee", "hip")}
OSP2 = dict(OSP); OSP2["pot"] = pot
print(f"campo della coppia per gamba: {T_new.min():.2f}–{T_new.max():.2f} N·m (prima {T_old.min():.2f}–{T_old.max():.2f})")
if "--scrivi" in sys.argv:
    S = H
    for nome, val in (("FVM", fvm), ("OSP", OSP2), ("OSC", OSC2)):
        i = S.index(f"const {nome} = ") + len(f"const {nome} = "); _, j = dec.raw_decode(S[i:])
        S = S[:i] + json.dumps(val, ensure_ascii=False, separators=(",", ":")) + S[i + j:]
    open("index.html", "w", encoding="utf-8", newline="").write(S); print("index.html aggiornato")
