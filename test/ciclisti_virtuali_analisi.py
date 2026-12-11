"""Analisi di test/ciclisti_virtuali.py (11/12/2026). Confronti fissati prima di guardare i risultati:
A1 soglia della pagina (dal VO2max misurato) contro Tlac e potenza a 4 mmol: errore, correlazione, posizione (la FTP sta di solito tra le due soglie).
A2 VO2max ricavato dalla FTP contro misurato: errore e confronto con due alternative semplici (media della popolazione; ACSM sul gradino massimo).
A3 antropometria: regressione dei watt misurati (4 mmol) e della soglia della pagina su massa, altezza, età, VO2max: stessi coefficienti?
B  2000 virtuali: W/kg a 5 s, 1, 5, 20, 60 min contro i quantili GoldenCheetah della pagina; rapporti tra durate.
C  bike fit consigliato: sella contro LeMond (0,883 × cavallo), ginocchio in basso (30–40° dinamico; Swart e Holliday 2019 33–43° a bassa intensità),
   ginocchio sul pedale, pedivella in % della gamba; dipendenza dalla sella di partenza.
D  Jean.
Uso: python -I test/ciclisti_virtuali_analisi.py <grezzi.json> <index.html> <uscita sintesi.json>"""
import sys, json, re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
G = json.load(open(sys.argv[1], encoding="utf-8")); H = open(sys.argv[2], encoding="utf-8").read(); I, U = G["ingressi"], G["uscite"]
dec = json.JSONDecoder(); i = H.index("const GC = ") + len("const GC = ")
GC = {"d": [1, 5, 10, 30, 60, 120, 300, 600, 1200, 1800, 3600], "q": [10, 25, 50, 75, 90]}
GC["p"] = json.loads(re.search(r"p: (\[\[.*?\]\]),", H[i:i + 2000]).group(1))
S = {}
pc = lambda a, qs=(10, 25, 50, 75, 90): [round(float(x), 2) for x in np.percentile(a, qs)]
def err(pred, obs):
    pred, obs = np.asarray(pred, float), np.asarray(obs, float); ok = np.isfinite(pred) & np.isfinite(obs); e = pred[ok] / obs[ok] - 1
    return {"n": int(ok.sum()), "errore_mediano_pct": round(100 * float(np.median(e)), 1), "errore_assoluto_mediano_pct": round(100 * float(np.median(np.abs(e))), 1),
            "P10_P90_pct": [round(100 * float(x), 1) for x in np.percentile(e, [10, 90])], "r": round(float(np.corrcoef(pred[ok], obs[ok])[0, 1]), 3)}
# ---------- A ----------
A = {a["id"]: a for a in I["A"]}; UA = U["A"]
for sx in ("M", "F", "tutti"):
    rows = [(A[u["id"]], u) for u in UA if sx == "tutti" or A[u["id"]]["sesso"] == sx]
    s = [u["soglia"] for _, u in rows]
    S[f"A1_soglia_{sx}"] = {"contro_Tlac": err(s, [a["tlac"] for a, _ in rows]), "contro_4mmol": err(s, [a["p4"] or np.nan for a, _ in rows]),
        "quota_tra_Tlac_e_4mmol_pct": round(100 * np.mean([a["tlac"] <= u["soglia"] <= a["p4"] for a, u in rows if a["p4"]]), 1),
        "quota_sopra_4mmol_pct": round(100 * np.mean([u["soglia"] > a["p4"] for a, u in rows if a["p4"]]), 1),
        "frazione_modello_P10_50_90": pc([u["frazione"] for _, u in rows], (10, 50, 90))}
    vm = [a["vo2"] for a, _ in rows]
    S[f"A2_vo2max_da_ftp_{sx}"] = {"FTP_uguale_4mmol": err([u["vo2_da_p4"] or np.nan for _, u in rows], vm), "FTP_uguale_Tlac": err([u["vo2_da_tlac"] or np.nan for _, u in rows], vm),
        "alternativa_media_popolazione": err([np.mean(vm)] * len(vm), vm),
        "alternativa_ACSM_gradino_max": err([10.8 * a["pmax"] / a["mass"] + 7 for a, _ in rows], vm)}
print("A1 soglia della pagina dal VO2max misurato:")
for sx in ("M", "F"): print(f"  {sx}: contro Tlac {S[f'A1_soglia_{sx}']['contro_Tlac']} | contro 4 mmol {S[f'A1_soglia_{sx}']['contro_4mmol']} | tra le due {S[f'A1_soglia_{sx}']['quota_tra_Tlac_e_4mmol_pct']}%, sopra 4 mmol {S[f'A1_soglia_{sx}']['quota_sopra_4mmol_pct']}%")
print("A2 VO2max ricavato dalla FTP contro misurato:")
for sx in ("M", "F"):
    d = S[f"A2_vo2max_da_ftp_{sx}"]; print(f"  {sx}: FTP=4 mmol {d['FTP_uguale_4mmol']}\n     FTP=Tlac {d['FTP_uguale_Tlac']}\n     media pop. {d['alternativa_media_popolazione']}\n     ACSM gradino max {d['alternativa_ACSM_gradino_max']}")
# A3 antropometria (uomini)
rows = [(A[u["id"]], u) for u in UA if A[u["id"]]["sesso"] == "M" and A[u["id"]]["p4"]]
X = np.array([[1, a["mass"], a["h"], a["age"], a["vo2"]] for a, _ in rows]); sd = X[:, 1:].std(0)
co_m = np.linalg.lstsq(X, np.array([a["p4"] for a, _ in rows]), rcond=None)[0]; co_p = np.linalg.lstsq(X, np.array([u["soglia"] for _, u in rows]), rcond=None)[0]
nomi = ["massa", "altezza", "età", "VO2max"]
S["A3_watt_per_1_DS"] = {n: {"misurato_4mmol_W": round(float(co_m[k + 1] * sd[k]), 1), "pagina_W": round(float(co_p[k + 1] * sd[k]), 1), "DS": round(float(sd[k]), 1)} for k, n in enumerate(nomi)}
print("A3 watt per una deviazione standard (uomini, regressione multipla):", S["A3_watt_per_1_DS"])
# ---------- B ----------
B = {b["id"]: b for b in I["B"]}; UB = U["B"]; S["B"] = {}
for lab in ("def", "var"):
    d = {}
    for t, k in ((5, 1), (60, 4), (300, 6), (1200, 8), (3600, 10)):
        v = [u[lab]["curva"][str(t)] for u in UB]; q = GC["p"][k]
        d[f"{t}s"] = {"virtuali_P10_25_50_75_90": pc(v), "GoldenCheetah_P10_25_50_75_90": q,
                      "quota_virtuali_sopra_P90_GC_pct": round(100 * np.mean(np.array(v) > q[4]), 1), "quota_sotto_P10_GC_pct": round(100 * np.mean(np.array(v) < q[0]), 1)}
    sw = [u[lab]["sprint"] / B[u["id"]]["mass"] for u in UB]
    d["sprint_seduto_W_kg"] = pc(sw); d["sprint_in_piedi_x1_05_W_kg"] = pc(np.array(sw) * 1.05); d["GC_1s"] = GC["p"][0]
    r5 = [u[lab]["curva"]["300"] / u[lab]["curva"]["3600"] for u in UB]; r20 = [u[lab]["curva"]["1200"] / u[lab]["curva"]["3600"] for u in UB]; r1 = [u[lab]["curva"]["60"] / u[lab]["curva"]["3600"] for u in UB]
    d["rapporti_mediani"] = {"5min_su_60min": round(float(np.median(r5)), 2), "20min_su_60min": round(float(np.median(r20)), 2), "1min_su_60min": round(float(np.median(r1)), 2),
                             "GC_mediane": {"5min_su_60min": round(GC["p"][6][2] / GC["p"][10][2], 2), "20min_su_60min": round(GC["p"][8][2] / GC["p"][10][2], 2), "1min_su_60min": round(GC["p"][4][2] / GC["p"][10][2], 2)}}
    d["cadenza_sprint_P10_50_90"] = pc([u[lab]["cad_sprint"] for u in UB], (10, 50, 90))
    S["B"][lab] = d
print("B 2000 virtuali (fibre predefinite 50%) contro GoldenCheetah:")
for k, v in S["B"]["def"].items(): print(f"  {k}: {v}")
print("  con fibre variate (DS 15): 5 s", S["B"]["var"]["5s"]["virtuali_P10_25_50_75_90"], "sprint", S["B"]["var"]["sprint_seduto_W_kg"])
# ---------- C ----------
UC = U["C"]; S["C"] = {}
d_le = np.array([c["sh"] - c["lemond"] for c in UC]); kn = np.array([c["knee"] for c in UC]); kn0 = np.array([c["knee0"] for c in UC])
S["C"] = {"n": len(UC), "sella_consigliata_meno_LeMond_mm_P10_50_90": pc(d_le, (10, 50, 90)), "ginocchio_in_basso_consigliato_P10_50_90": pc(kn, (10, 50, 90)),
          "ginocchio_in_basso_alla_LeMond": pc([c["knee0"] for c in UC if c["off"] == 0], (10, 50, 90)),
          "ginocchio_sul_pedale_cm_P10_50_90": pc([c["kops"] for c in UC], (10, 50, 90)), "pedivella_pct_gamba_P10_50_90": pc([c["crankPct"] for c in UC], (10, 50, 90)),
          "quota_con_penalita_pct": round(100 * np.mean([c["pen"] > 0 for c in UC]), 1), "quota_pedivella_cambiata_pct": round(100 * np.mean([c["crank"] != c["crank0"] for c in UC]), 1),
          "quota_tacchetta_cambiata_pct": round(100 * np.mean([c["cleat"] != 0 for c in UC]), 1),
          "per_partenza": {str(o): {"sella_meno_LeMond_mediana": round(float(np.median([c["sh"] - c["lemond"] for c in UC if c["off"] == o])), 1),
                                     "ginocchio_mediano": round(float(np.median([c["knee"] for c in UC if c["off"] == o])), 1)} for o in (-40, -20, 0, 20, 40)},
          "taglie": {z: sum(c["taglia"] == z for c in UC) for z in ("S", "M", "L")}, "watt_guadagnati_P10_50_90": pc([c["dW"] for c in UC], (10, 50, 90))}
print("C bike fit consigliato:", json.dumps(S["C"], ensure_ascii=False))
# ---------- D ----------
D, UD = I["D"], U["D"][0]; S["D"] = {"VO2max_dalla_FTP_273": UD["vo2_da_ftp"], "VO2max_accettato": D["vo2_calibrato"], "soglia": round(UD["soglia"]), "frazione": round(UD["frazione"], 3),
    "sprint_seduto_fibre50": round(UD["sprint_seduto_fibre50"]), "sprint_misurato_in_piedi": D["sprint_piedi"], "sprint_misurato_diviso_1_03_1_07": [round(D["sprint_piedi"] / 1.07), round(D["sprint_piedi"] / 1.03)],
    "sprint_per_fibre": [[s, round(w)] for s, w in UD["sprint_per_fibre"]], "curva_W": {k: round(v * D["mass"]) for k, v in UD["curva"].items()}, "ora_misurata_W": D["ora"], "taglia": UD["taglia"]}
print("D Jean:", json.dumps(S["D"], ensure_ascii=False))
json.dump(S, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
