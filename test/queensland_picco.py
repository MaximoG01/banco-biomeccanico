"""A8b con il criterio dell'articolo (Riveros-Matthey et al. 2026, J R Soc Interface, doi 10.1098/rsif.2026.0006): somma sui muscoli del
quadrato del PICCO di attivazione (profilo medio sugli 11 giri, picco lungo il giro), normalizzato per muscolo e soggetto sul massimo tra le
condizioni. Minimo per soggetto e sella (parabola sulle 5 cadenze), confrontato con la cadenza scelta liberamente dopo la fase di prova
(articolo: bassa 101,9 ± 8, normale 95,5 ± 12, alta 78,3 ± 13 rpm). Protocollo (articolo): 2,5 W/kg per tutte le prove (197 ± 25 W), 3 min
per cadenza, VO2 nell'ultimo minuto; selle 88/100/110% dell'altezza del grande trocantere (83,3 / 94,7 / 104 cm).
Uso: python -I test/queensland_picco.py <file .mat> <uscita.json>"""
import sys, json
import numpy as np, scipy.io as sio
sys.stdout.reconfigure(encoding="utf-8")
m = sio.loadmat(sys.argv[1], squeeze_me=True, struct_as_record=False)
SOG = [f"Subject{i}" for i in range(1, 13)]; SEL = ["LowSaddle", "NormalSaddle", "HighSaddle"]; CAD = [50, 65, 80, 95, 110]
MUS = ['gluteus_maximus', 'vastus_lateralis', 'rectus_femoris', 'biceps_femoris', 'semitendinosus', 'tibialis_anterior', 'soleus', 'medialis_gastrocnemius']
SSC = {"LowSaddle": 101.9, "NormalSaddle": 95.5, "HighSaddle": 78.3}
def picco(s, sel, c, mu):
    e = np.asarray(getattr(getattr(getattr(getattr(m["EMG"], s), sel), f"rpm{c}"), mu), float); return float(np.nanmax(np.nanmean(e, axis=1)))
res = {}; rng = np.random.default_rng(0)
for crit in ("picco2", "picco2_max"):
    res[crit] = {}
    for sel in SEL:
        mins = []
        for s in SOG:
            P = {mu: {(se, c): picco(s, se, c, mu) for se in SEL for c in CAD} for mu in MUS}
            norm = {mu: max(P[mu].values()) for mu in MUS}
            if crit == "picco2": y = [sum((P[mu][(sel, c)] / norm[mu]) ** 2 for mu in MUS) for c in CAD]
            else: y = [max((P[mu][(sel, c)] / norm[mu]) ** 2 for mu in MUS) for c in CAD]
            a, b, _ = np.polyfit(CAD, y, 2); mins.append(-b / (2 * a) if a > 0 else np.nan)
        v = np.array([x for x in mins if np.isfinite(x)]); bs = [np.median(rng.choice(v, len(v))) for _ in range(2000)]
        res[crit][sel] = {"minimo_rpm": round(float(np.median(v)), 1), "IC95": [round(float(x), 1) for x in np.percentile(bs, [2.5, 97.5])], "n": len(v), "SSC_articolo": SSC[sel]}
        print(f"{crit:10s} {sel:13s} minimo {np.median(v):.0f} rpm (IC {np.percentile(bs, 2.5):.0f}–{np.percentile(bs, 97.5):.0f}, n {len(v)}) · cadenza libera {SSC[sel]} rpm")
json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
