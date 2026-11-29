"""Vettore di forza sul pedale misurato (Clancy et al. 2023): componente tangenziale (fa girare la pedivella) e radiale
(lungo la pedivella, positiva verso l'esterno) in 72 punti, 0° = punto morto superiore, gamba destra.
Ogni ciclista si normalizza sulla sua forza tangenziale media (il profilo è una forma, la scala la dà la potenza).
Costruzione: P01–P11 (media); verifica: P12–P16. Si salva anche l'indice di efficacia (impulso tangenziale / impulso totale).
Uso: python -I test/forze_pedale.py <cartella esperimenti (P01-08, P09-16)> <uscita.json>"""
import sys, os, glob, json
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
exp, out = sys.argv[1], sys.argv[2]
N = 72
def load_csv(f):
    L = open(f, encoding="utf-8").read().splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    cols = L[i + 1].split(","); return cols, np.array([[float(x) for x in l.split(",")] for l in L[i + 2:] if l.strip()])
def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]; return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
R = {}
for f in sorted(glob.glob(os.path.join(exp, "P*", "P*pedal_force_data_filtered.csv"))):
    pid = os.path.basename(f)[:3]; cols, d = load_csv(f); c = {k: j for j, k in enumerate(cols)}
    P = np.c_[d[:, c["right_force_px"]], d[:, c["right_force_py"]], d[:, c["right_force_pz"]]]
    F = np.c_[d[:, c["right_force_vx"]], d[:, c["right_force_vy"]], d[:, c["right_force_vz"]]]
    ok = np.linalg.norm(F, axis=1) > 5; P, F, t = P[ok], F[ok], d[ok, 0]
    lat = int(np.argmin(P.std(axis=0))); up = 1; fw = [k for k in range(3) if k not in (lat, up)][0]
    x, y = P[:, fw], P[:, up]; cx, cy, rc = circle(x, y); rx, ry = x - cx, y - cy
    top = ry > 0.8 * rc; fwd = np.sign(np.median(np.gradient(x, t)[top])); rx = rx * fwd; Ffw = F[:, fw] * fwd
    th = np.unwrap(np.arctan2(rx, ry)); r = np.hypot(rx, ry)
    ft = (ry * Ffw - rx * F[:, up]) / r; fr = (rx * Ffw + ry * F[:, up]) / r       # tangenziale (verso di marcia: in alto è in avanti) e radiale (verso l'esterno)
    sg = 1.0 if np.mean(ft) > 0 else -1.0; ft, fr = ft * sg, fr * sg                # forza del piede sul pedale (se il file dà la reazione, si inverte tutto)
    b = (np.mod(th, 2 * np.pi) / (2 * np.pi) * N).astype(int) % N
    FT = np.array([ft[b == i].mean() for i in range(N)]); FR = np.array([fr[b == i].mean() for i in range(N)]); m = FT.mean()
    R[pid] = {"ft": (FT / m).round(4).tolist(), "fr": (FR / m).round(4).tolist(), "ie": float(np.sum(np.clip(FT, 0, None)) / np.sum(np.hypot(FT, FR)))}
tr = [k for k in R if int(k[1:]) <= 11]; te = [k for k in R if int(k[1:]) > 11]
mean = lambda ks, key: np.mean([R[k][key] for k in ks], axis=0).round(4).tolist()
res = {"train": {"ft": mean(tr, "ft"), "fr": mean(tr, "fr")}, "test": {"ft": mean(te, "ft"), "fr": mean(te, "fr")}, "riders": R}
json.dump(res, open(out, "w", encoding="utf-8"))
print(f"{len(tr)} ciclisti per costruire, {len(te)} per verificare")
for lab in ("train", "test"):
    a = res[lab]; print(lab, "ogni 30°  tang:", " ".join(f"{a['ft'][j * 6]:+.2f}" for j in range(12)), "| radiale:", " ".join(f"{a['fr'][j * 6]:+.2f}" for j in range(12)))
print("r forma tangenziale train/test:", round(float(np.corrcoef(res["train"]["ft"], res["test"]["ft"])[0, 1]), 3), " radiale:", round(float(np.corrcoef(res["train"]["fr"], res["test"]["fr"])[0, 1]), 3))
print("indice di efficacia medio:", round(float(np.mean([R[k]["ie"] for k in R])), 3))
