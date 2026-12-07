"""Volano equivalente dell'ergometro di P06 dai dati misurati (Jean, 6/12: credito e debito di energia nelle fasi del giro).
coppia delle gambe sulla pedivella = I·α + freno (somma zero sul giro, non istante per istante). La velocità misurata ha un picco una volta per
giro sempre nella stessa fase (difetto della misura): si toglie quella finestra di fase e si stima I con i minimi quadrati sul resto.
Uso: python test/volano_p06.py <cartella con P06_pedali.mot e P06_predittivo_geometria.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
W = sys.argv[1]; G = json.load(open(os.path.join(W, "P06_predittivo_geometria.json"))); t1, t2 = G["finestra"]
ped = np.loadtxt(os.path.join(W, "P06_pedali.mot"), skiprows=7); pc = open(os.path.join(W, "P06_pedali.mot")).read().splitlines()[6].split("\t"); pk = {n: j for j, n in enumerate(pc)}
tp = ped[:, 0]; dt = np.median(np.diff(tp)); w = (tp >= t1) & (tp <= t2)
P = {sd: np.c_[[ped[:, pk[f"{sd}_force_p{a}"]] for a in "xyz"]].T for sd in ("right", "left")}; F = {sd: np.c_[[ped[:, pk[f"{sd}_force_v{a}"]] for a in "xyz"]].T for sd in ("right", "left")}
C = np.mean([G["pedivella"]["right"][:2], G["pedivella"]["left"][:2]], 0)
th = np.unwrap(np.arctan2(P["right"][:, 1] - C[1], P["right"][:, 0] - C[0])); sg = np.sign(np.median(np.diff(th[w])))
def filtra(x, fc):
    tr = np.polyval(np.polyfit(tp, x, 1), tp); X = np.fft.rfft(x - tr); X[np.fft.rfftfreq(len(x), dt) > fc] = 0; return np.fft.irfft(X, len(x)) + tr
Tq = sg * sum(-((P[sd][:, 0] - C[0]) * F[sd][:, 1] - (P[sd][:, 1] - C[1]) * F[sd][:, 0]) for sd in ("right", "left"))
fase = np.mod(sg * (th - th[w][0]), 2 * np.pi)
for fc in (4, 6, 8):
    om = np.gradient(filtra(th, fc), tp) * sg; al = np.gradient(om, tp); T = filtra(Tq, fc)
    # finestra del difetto: fase dove |α| è massima in media sui giri
    b = np.linspace(0, 2 * np.pi, 37); idx = np.digitize(fase[w], b) - 1; m_ = np.array([np.abs(al[w][idx == i]).mean() for i in range(36)]); f0 = (b[np.argmax(m_)] + b[np.argmax(m_) + 1]) / 2
    for mez in (0, 20, 40):                                                     # semiampiezza della finestra tolta (gradi)
        d = np.degrees(np.angle(np.exp(1j * (fase - f0)))); k = w & (np.abs(d) > mez) if mez else w.copy()
        X = np.c_[al[k], np.ones(k.sum())]; cf, *_ = np.linalg.lstsq(X, T[k], rcond=None); pr = X @ cf
        r2 = 1 - np.sum((T[k] - pr) ** 2) / np.sum((T[k] - T[k].mean()) ** 2); r = np.corrcoef(T[k] - cf[1], al[k])[0, 1]
        print(f"filtro {fc} Hz, tolti ±{mez:2d}° attorno a {np.degrees(f0):5.1f}°: inerzia {cf[0]:6.3f} kg·m², freno {cf[1]:5.2f} N·m, R² {r2:.2f}, r(coppia−freno, α) {r:.2f} · velocità {np.min(om[k]) * 60 / 2 / np.pi:.1f}–{np.max(om[k]) * 60 / 2 / np.pi:.1f} rpm")
# metodo dell'energia (meno rumoroso: integrale invece di doppia derivata). Medie per posizione della pedivella sui 3,5 giri:
# energia data al volano dall'inizio del giro E(θ) = ∫ (coppia − freno medio) dθ ;  energia cinetica ½·I·ω² ⇒ E(θ) − E̅ = ½·I·(ω² − ω̅²)
print("— metodo dell'energia —")
B = np.linspace(0, 2 * np.pi, 73)
for fc in (4, 6, 8):
    om = np.gradient(filtra(th, fc), tp) * sg
    idx = np.digitize(fase[w], B) - 1; Tm = np.array([Tq[w][idx == i].mean() for i in range(72)]); Om = np.array([om[w][idx == i].mean() for i in range(72)])
    dth = 2 * np.pi / 72; E = np.cumsum(Tm - Tm.mean()) * dth; E -= E.mean(); K = 0.5 * (Om ** 2 - (Om ** 2).mean())
    cen = (B[:-1] + B[1:]) / 2
    for mez in (0, 40):
        d = np.degrees(np.angle(np.exp(1j * (cen - np.radians(5 if fc > 4 else 85))))); k = np.abs(d) > mez if mez else np.ones(72, bool)
        I = float(np.sum(E[k] * K[k]) / np.sum(K[k] ** 2)); r = np.corrcoef(E[k], K[k])[0, 1]
        print(f"filtro {fc} Hz, tolti ±{mez}°: inerzia {I:6.2f} kg·m², r(energia, ½ω²) {r:.2f} · energia scambiata picco-picco {np.ptp(E):.1f} J · velocità media per fase {Om.min() * 60 / 2 / np.pi:.1f}–{Om.max() * 60 / 2 / np.pi:.1f} rpm")
