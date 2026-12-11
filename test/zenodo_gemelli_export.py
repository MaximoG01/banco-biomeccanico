"""Gemelli Zenodo (11/12/2026): un record per ogni test incrementale in bici di Zenodo TCD (dati/zenodo-tcd/data_v2.zip) con le misure che la pagina usa
come ingresso (sesso, età al test, altezza, massa, grasso, massa magra, Hb) e le misure con cui confrontare le sue uscite: VO2max, soglia del lattato
"Tlac", potenza a 2 mmol (dal file) e a 4 mmol (interpolata sui gradini), gradino massimo, FC massima. Nessun dato si scarta: gli anomali si segnalano.
Uso: python -I test/zenodo_gemelli_export.py <data_v2.zip> <uscita.json>"""
import sys, io, json, zipfile
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1]); S = pd.read_excel(io.BytesIO(z.read("data/Data_Summary.xlsx"))); S = S[S["sport"].astype(str).str.contains("ycl")]
num = lambda x: float(x) if pd.notna(pd.to_numeric(x, errors="coerce")) else None
out, anom = [], []
for _, r in S.iterrows():
    try: x = pd.ExcelFile(io.BytesIO(z.read("data/" + r["file"])))
    except KeyError: anom.append([r["file"], "file mancante"]); continue
    sh = x.sheet_names
    if len(sh) < 3: anom.append([r["file"], f"fogli {sh}"]); continue
    s1 = pd.read_excel(x, sh[0], header=None); s2 = pd.read_excel(x, sh[1]); s3 = pd.read_excel(x, sh[2], header=None)
    if s1.shape[1] < 2 or s3.shape[1] < 2: anom.append([r["file"], "formato diverso"]); continue
    info = {str(k).strip().rstrip(":"): v for k, v in zip(s1[0], s1[1])}; m3 = {str(k).strip(): num(v) for k, v in zip(s3[0], s3[1])}
    st = s2.rename(columns=lambda c: str(c).strip())
    if "Actual Power" not in st.columns: anom.append([r["file"], "colonne diverse"]); continue
    st = st[[c for c in ("Actual Power", "HR", "VO2", "Bla") if c in st.columns]].apply(pd.to_numeric, errors="coerce"); ex = st[st["Actual Power"] > 0]
    p4 = None
    if "Bla" in ex and ex["Bla"].notna().sum() >= 2:
        b = ex.dropna(subset=["Bla"]); P, L = b["Actual Power"].to_numpy(), b["Bla"].to_numpy(); k = np.where((L[:-1] < 4) & (L[1:] >= 4))[0]
        if len(k): i = k[0]; p4 = float(P[i] + (4 - L[i]) * (P[i + 1] - P[i]) / (L[i + 1] - L[i]))
    try: age = (pd.to_datetime(r["test_date"]) - pd.to_datetime(r["DOB"])).days / 365.25
    except Exception: age = None
    h = num(r["height"]); h = h * 100 if h and h < 3 else h
    rec = {"id": r["file"].replace(".xlsx", ""), "sesso": str(r["gender"]).strip(), "eta": round(age, 1) if age else None, "altezza_cm": h, "massa_kg": num(r["weight"]),
           "grasso_pct": num(info.get("Fat")), "massa_magra_kg": num(info.get("LBM")), "hb": num(info.get("Hb")),
           "vo2max": m3.get("VO2max"), "tlac_W": m3.get("Load @ Tlac"), "frac_tlac": (m3.get("%VO2max @ Tlac") or np.nan) / 100, "p2mmol_W": m3.get("Load @ 2mmol"), "p4mmol_W": p4,
           "gradino_max_W": float(ex["Actual Power"].max()) if len(ex) else None, "fcmax": m3.get("Hrmax")}
    a = [k for k, (lo, hi) in {"vo2max": (20, 95), "massa_kg": (40, 130), "altezza_cm": (140, 210), "eta": (12, 90)}.items() if not (rec[k] and lo <= rec[k] <= hi)]
    rec["anomalo"] = a; out.append(rec)
json.dump({"fonte": "Zenodo TCD data_v2 (doi 10.5281/zenodo.10841412)", "n": len(out), "non_letti": anom, "test": out}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
D = pd.DataFrame(out); print(f"test {len(D)} (non letti {len(anom)}); anomali {sum(1 for x in out if x['anomalo'])}; sesso {D['sesso'].value_counts().to_dict()}")
print(D[["eta", "altezza_cm", "massa_kg", "grasso_pct", "vo2max", "tlac_W", "p4mmol_W", "gradino_max_W"]].describe().round(1).to_string())
