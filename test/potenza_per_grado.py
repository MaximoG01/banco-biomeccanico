"""Il modello come lo intende Jean: potenza a ogni grado della pedivella e, a quel grado, la potenza di ciascuno dei 40 muscoli (OpenSim).
Potenza del muscolo = forza del tendine × velocità di accorciamento, con velocità = Σ braccio di leva × velocità articolare (tutto da OpenSim,
test/opensim16.py; tendini e attivazioni sono già dentro le forze di Moco). Verifica grado per grado: somma dei muscoli della gamba destra
contro potenza misurata al pedale destro (coppia × velocità angolare) nella stessa finestra di tempo. Uscita: per ogni grado, potenza di ogni
muscolo = parte fissa + parte proporzionale alla coppia media per gamba (16 ciclisti), per la pagina.
Uso: python -I test/potenza_per_grado.py <cartella progetto con gli zip> <os16.json> <uscita.json>"""
import sys, os, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, osj, out = sys.argv[1:4]
sys.argv = [sys.argv[0], root, osj, os.devnull]
src = open(os.path.join(os.path.dirname(__file__), "copia_opensim.py"), encoding="utf-8").read().split("riders = sorted(OS)")[0]
ns = {"__file__": "copia_opensim.py"}; exec(compile(src, "copia_opensim.py", "exec"), ns)
OS, crank, binned = ns["OS"], ns["crank"], ns["binned"]
import zipfile
def pedal_power_bins(p, t):   # potenza al pedale destro per grado (coppia × ω) nella finestra di Moco
    k = int(p[1:]); z = zipfile.ZipFile(os.path.join(root, "P01-08.zip" if k <= 8 else "P09-16.zip"))
    f = [x for x in z.namelist() if x.endswith(f"{p}pedal_force_data_filtered.csv") and not x.startswith("__MACOSX")][0]
    L = z.read(f).decode().splitlines(); i = next(j for j, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); d = np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()]); c = {n: j for j, n in enumerate(cols)}; tp = d[:, 0]
    F = np.c_[[d[:, c[f"right_force_v{a}"]] for a in "xyz"]].T; X = np.c_[[d[:, c[f"right_force_p{a}"]] for a in "xyz"]].T; Pw = (F * np.gradient(X, tp, axis=0)).sum(1)
    w = (tp >= t[0]) & (tp <= t[-1]); Pw = Pw if Pw[w].mean() > 0 else -Pw
    b, _ = crank(p, tp[w]); return np.array([Pw[w][b == j].mean() if (b == j).any() else np.nan for j in range(72)])
riders = sorted(OS); muscles = sorted(OS[riders[0]]["series"]["F"]); PM = {}; PP = {}; T = {}
print("verifica grado per grado (gamba destra): somma della potenza dei 40 muscoli contro potenza misurata al pedale")
for p in riders:
    s = OS[p]["series"]; t = np.array(s["t"]); b, Tm = crank(p, t); T[p] = Tm
    qd = {j: np.gradient(np.radians(np.array(s[j])), t) for j in ("hip", "knee", "ankle")}
    PM[p] = {m: binned(b, np.array(s["F"][m]) * sum(np.array(s["ma"][m][j]) / 1000 * qd[j] for j in qd)) for m in muscles}
    tot = sum(PM[p].values()); ped = pedal_power_bins(p, t); ok = ~np.isnan(ped); PP[p] = ped
    print(f"  {p}: forma r {np.corrcoef(tot[ok], ped[ok])[0, 1]:.2f} · media muscoli {tot.mean():6.1f} W, pedale {np.nanmean(ped):6.1f} W · picco muscoli {tot.max():6.1f}, pedale {np.nanmax(ped):6.1f} W")
# per la pagina: potenza di ogni muscolo per grado = a + b · coppia media per gamba (regressione sui 16)
Tv = np.array([T[p] for p in riders]); X = np.c_[np.ones(len(riders)), Tv]; res = {"muscles": muscles, "T": [round(x, 2) for x in Tv], "pot": {}}
for m in muscles:
    co = np.linalg.lstsq(X, np.array([PM[p][m] for p in riders]), rcond=None)[0]; res["pot"][m] = {"a": co[0].round(2).tolist(), "b": co[1].round(3).tolist()}
json.dump(res, open(out, "w", encoding="utf-8"), separators=(",", ":"))
print(f"scritto {out}")
# scambio di energia della gamba (peso e slancio): differenza grado per grado tra pedale e muscoli; dipende da massa e cadenza (∝ massa·ω² per
# l'inerzia, ∝ massa·ω per il peso). Regressione per grado su [massa·ω, massa·ω²]; verifica "lascia fuori uno" sulla potenza al pedale.
TG = {r["id"]: r for r in json.load(open(os.path.join(os.path.dirname(__file__), "target-opensim.json"), encoding="utf-8"))["riders"]}
om = {p: TG[p]["cad"] * 2 * np.pi / 60 for p in riders}; ms = {p: TG[p]["mass"] or 72 for p in riders}
Rres = {p: np.nan_to_num(PP[p] - sum(PM[p].values())) for p in riders}
Z = lambda p: np.array([ms[p] * om[p], ms[p] * om[p] ** 2])
err, rr = [], []
for p in riders:
    tr = [q for q in riders if q != p]; co = np.linalg.lstsq(np.array([Z(q) for q in tr]), np.array([Rres[q] for q in tr]), rcond=None)[0]
    pred = sum(PM[p].values()) + Z(p) @ co; ok = ~np.isnan(PP[p]); rr.append(np.corrcoef(pred[ok], PP[p][ok])[0, 1]); err.append(np.sqrt(((pred[ok] - PP[p][ok]) ** 2).mean()) / np.sqrt((PP[p][ok] ** 2).mean()))
    rr_m = np.corrcoef(sum(PM[p].values())[ok], PP[p][ok])[0, 1]
print(f"potenza al pedale = muscoli + scambio della gamba ('lascia fuori uno'): forma r media {np.mean(rr):.2f} (solo muscoli {np.mean([np.corrcoef(sum(PM[p].values())[~np.isnan(PP[p])], PP[p][~np.isnan(PP[p])])[0, 1] for p in riders]):.2f}) · errore {100 * np.mean(err):.0f}%")
co = np.linalg.lstsq(np.array([Z(q) for q in riders]), np.array([Rres[q] for q in riders]), rcond=None)[0]
res["gamba"] = {"m_om": co[0].round(4).tolist(), "m_om2": co[1].round(5).tolist()}; json.dump(res, open(out, "w", encoding="utf-8"), separators=(",", ":"))
print("scambio della gamba a 90 rpm, 72 kg, ogni 45°: " + " ".join(f"{Z('P01') @ co[:, j] if False else (72 * 9.42 * co[0][j] + 72 * 9.42 ** 2 * co[1][j]):+.0f}" for j in range(0, 72, 9)) + " W")
