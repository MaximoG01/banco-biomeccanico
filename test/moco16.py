"""Moco sui 16 ciclisti misurati (Clancy et al. 2023, ExampleResultsAndCode, simulazione J2 con le forze ai pedali):
forze delle fibre lungo il tendine dei 40 muscoli per gamba calcolate da OpenSim; velocità delle fibre dal moltiplicatore
forza-velocità (inversa della curva di DeGroote e Fregly 2016) con l0 e vmax del modello scalato (P*_CyclingModel_rra.osim).
Verifica: la potenza di tutti i muscoli delle due gambe, media sul giro, deve tornare con la potenza misurata ai pedali.
Uscita: per ciclista attivazione, forza e potenza di ogni muscolo (gamba destra, 72 punti), quote di lavoro, potenza totale.
Uso: python -I test/moco16.py <cartella progetto con gli zip> <forze-pedale.json> <uscita.json>"""
import sys, os, re, io, json, zipfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
root, fp, out = sys.argv[1], sys.argv[2], sys.argv[3]
N = 72
ZR = zipfile.ZipFile(os.path.join(root, "ExampleResultsAndCode.zip")); NR = [x for x in ZR.namelist() if not x.startswith("__MACOSX")]
ZP = [zipfile.ZipFile(os.path.join(root, z)) for z in ("P01-08.zip", "P09-16.zip")]
def sto(text):
    L = text.splitlines(); i = next(k for k, l in enumerate(L) if l.strip() == "endheader")
    cols = re.split(r"[\t,]", L[i + 1].strip()); d = np.array([[float(x) for x in re.split(r"[\t,]", l.strip())] for l in L[i + 2:] if l.strip()]); return cols, d
def rd(z, pat): f = [x for x in z.namelist() if pat in x and not x.startswith("__MACOSX")]; return z.read(f[0]).decode("utf-8", "ignore") if f else None
def params(text):
    P = {}
    for m in re.finditer(r'<(?:Millard2012EquilibriumMuscle|DeGrooteFregly2016Muscle|Thelen2003Muscle) name="([A-Za-z0-9]+_[rl])">(.*?)</(?:Millard2012EquilibriumMuscle|DeGrooteFregly2016Muscle|Thelen2003Muscle)>', text, re.S):
        g = lambda tag, d=None: float(re.search(rf"<{tag}>\s*([0-9.eE+-]+)\s*</{tag}>", m.group(2)).group(1)) if re.search(rf"<{tag}>", m.group(2)) else d
        P[m.group(1)] = {"F0": g("max_isometric_force"), "l0": g("optimal_fiber_length"), "vmax": g("max_contraction_velocity", 10.0), "a0": g("pennation_angle_at_optimal", 0.0)}
    return P
def fv_inv(f):   # inversa di fv di DeGroote-Fregly: velocità di allungamento normalizzata (negativa = accorciamento)
    d1, d2, d3, d4 = -0.3211346127989808, -8.149, -0.374, 0.8825327733249912
    return (np.sinh((f - d4) / d1) - d3) / d2
PED = json.load(open(fp, encoding="utf-8"))
GROUP = {"glut": ["glmax1", "glmax2", "glmax3"], "hams": ["bflh140", "semimem", "semiten"], "vast": ["vaslat140", "vasmed", "vasint"], "rf": ["recfem"], "ilio": ["iliacus", "psoas"],
         "gast": ["gasmed", "gaslat140"], "sol": ["soleus"], "ta": ["tibant"]}
res = {}
for k in range(1, 17):
    pid = f"P{k:02d}"; z = ZP[0] if k <= 8 else ZP[1]
    P = params(rd(z, f"{pid}_CyclingModel_rra.osim"))
    cF, dF = sto(ZR.read([x for x in NR if f"/fiber_force_along_tendon_J2_{pid}_result" in x and "active" not in x and "passive" not in x][0]).decode())
    cV, dV = sto(ZR.read([x for x in NR if f"force_velocity_multiplier_J2_{pid}_result" in x][0]).decode())
    cS, dS = sto(ZR.read([x for x in NR if f"{pid}Cycling_MocoInverse_solution_J2_{pid}_result.sto" in x][0]).decode())
    t = dF[:, 0]; jF = {c.split("|")[0].replace("/forceset/", ""): i for i, c in enumerate(cF)}; jV = {c.split("|")[0].replace("/forceset/", ""): i for i, c in enumerate(cV)}
    jS = {c: i for i, c in enumerate(cS)}
    Ptot = np.zeros(len(t)); mus = {}
    for m, q in P.items():
        if m not in jF or m not in jV: continue
        F = dF[:, jF[m]]; vn = fv_inv(np.clip(dV[:, jV[m]], 0.05, 1.75)); v = vn * q["vmax"] * q["l0"]       # velocità della fibra (m/s), + = allungamento
        l = np.full_like(F, q["l0"]); ca = np.sqrt(np.clip(1 - (q["l0"] * np.sin(q["a0"]) / l) ** 2, 0.2, 1))   # pennazione alla lunghezza ottimale (approssimazione)
        Pm = -(F / ca) * v                                                                                        # potenza della fibra: + quando si accorcia
        Ptot += Pm
        if m.endswith("_r"):
            a = dS[:, jS[f"/forceset/{m}/activation"]] if f"/forceset/{m}/activation" in jS else np.zeros_like(F)
            mus[m[:-2]] = {"Ppos": round(float(np.clip(Pm, 0, None).mean()), 2), "Pnet": round(float(Pm.mean()), 2), "Fmax": round(float(F.max()), 1), "amax": round(float(a.max()), 3)}
    rid = [r for r in json.load(open(os.path.join(os.path.dirname(fp), "target-opensim.json"), encoding="utf-8"))["riders"] if r["id"] == pid]
    pw = rid[0]["power"] if rid else None
    tot = sum(m["Ppos"] for m in mus.values()) or 1
    res[pid] = {"Pmus": round(float(Ptot.mean()), 1), "Pmeas": round(pw, 1) if pw else None, "cad": rid[0]["cad"] if rid else None, "mus": mus,
                "share": {g: round(100 * sum(mus[m]["Ppos"] for m in ms if m in mus) / tot, 1) for g, ms in GROUP.items()}}
    print(f"{pid}: potenza dei muscoli (2 gambe) {Ptot.mean():6.1f} W · misurata ai pedali {pw:6.1f} W · rapporto {Ptot.mean() / pw:4.2f} · vasti {res[pid]['share']['vast']}%")
r = np.array([v["Pmus"] / v["Pmeas"] for v in res.values() if v["Pmeas"]])
print(f"rapporto potenza muscoli / pedali: mediana {np.median(r):.2f} (min {r.min():.2f}, max {r.max():.2f})")
for g in GROUP: print(f"  {g}: quota del lavoro positivo {np.mean([v['share'][g] for v in res.values()]):.0f}% (gamba destra, media dei 16)")
json.dump(res, open(out, "w", encoding="utf-8"))
