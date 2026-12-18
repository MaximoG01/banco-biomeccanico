"""Bike fit ATTUALE della pagina contro le regole standard, su ciclisti tipo (18/12/2026).
Codice VERO della pagina (MODEL, OPTV, optScore, taglia, frameP, SL) dentro Chrome con Playwright; stessa ricerca di "Trova l'assetto consigliato".
Ciclisti: altezze 150..200, cavallo 0,45/0,47/0,49 x altezza, massa da BMI 22, eta 35; uomini e donne (la pagina NON ha il sesso: i due gruppi sono identici
e si calcolano una volta sola, annotato nel json). Partenze: LeMond -30 mm, LeMond, LeMond +30 mm.
Regole: LeMond 0,883 x cavallo (centro movimento-sella); Hamley 109% del cavallo = pedale-sella -> sella = 1,09 x cavallo - pedivella (trascura lo spessore pedale+suola, circa 10-15 mm);
  ginocchio in basso 25-35 (Holmes, statico) e 30-40 (dinamico); pedivella in % della gamba (la pagina usa 19-21%).
Uso: (server: python -m http.server 8765 --bind 127.0.0.1) .venv/Scripts/python test/bikefit_standard.py [chrome.exe]"""
import sys, json
import numpy as np
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
CH = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
ALT = [150, 160, 170, 180, 190, 200]; FR = [0.45, 0.47, 0.49]; FRN = {0.45: "corte", 0.47: "medie", 0.49: "lunghe"}
OFF = [-30, 0, 30]
rows = [{"id": f"h{h}_g{FRN[f]}", "h": h, "gambe": FRN[f], "ins": round(h * f, 1), "mass": round(22 * (h / 100) ** 2, 1), "age": 35} for h in ALT for f in FR]
JS = r"""
(rows) => { const {OPTV, taglia, frameP, DEF, SL} = window.__B; const lim = {}; for (const g of SL) for (const s of g[1]) lim[s[0]] = [s[2], s[3]];
  const res = [];
  for (const c of rows) {
    const rif = []; for (const k of ['h', 'ins', 'mass', 'age']) if (c[k] < lim[k][0] || c[k] > lim[k][1]) rif.push(`${k}=${c[k]} fuori da ${lim[k][0]}-${lim[k][1]}`);
    const z = taglia('Endurance', c.h), out = {id: c.id, taglia: z, fuori_intervallo: rif, partenze: []};
    const base = {...DEF, ...frameP('Endurance', z), h: c.h, ins: c.ins, mass: c.mass, age: c.age, taglia: z}; out.crank_bici = base.crank;
    for (const off of [-30, 0, 30]) {
      const q0 = {...base, sh: Math.round(8.83 * c.ins) + off}; const r0 = MODEL.run(q0), tr0 = r0.trunk, cache = new Map();
      const ev = qq => { const k = OPTV.map(([v]) => qq[v]).join('|'); if (!cache.has(k)) { const r = MODEL.run(qq); cache.set(k, {r, ...optScore(r, qq, q0)}); } return cache.get(k); };
      let best = {...q0, geo: 0, trunk: tr0}, bE = ev(best);
      for (const [k, g] of OPTV) for (const v of g(best[k])) { const qq = {...best, [k]: v}, e = ev(qq); if (e.score > bE.score + 1e-6) { best = qq; bE = e; } }
      const f1 = bE.r.fit;
      out.partenze.push({off, sh0: q0.sh, crank0: q0.crank, knee0: r0.fit.kneeBDC, sh: best.sh, setback: best.setback, crank: best.crank, cleat: best.cleat,
        knee: f1.kneeBDC, kops: f1.kops, ankle: f1.ankle, crankPct: f1.crankPct, pen: bE.pen, over: !!bE.r.over}); }
    res.push(out); }
  return res; }
"""
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CH); pg = br.new_page()
    def espone(route):
        r = route.fetch(); t = r.text(); k = "function optScore(r, q, q0) {"; assert t.count(k) == 1
        route.fulfill(response=r, body=t.replace(k, "window.__B = {OPTV, taglia, frameP, DEF, SL};\n" + k))
    pg.route("**/index.html", espone)
    pg.goto("http://127.0.0.1:8765/index.html"); pg.wait_for_function("() => typeof MODEL !== 'undefined' && window.__B", timeout=60000); pg.wait_for_timeout(3000)
    U = []
    for i in range(0, len(rows), 3):
        U += pg.evaluate(JS, rows[i:i + 3]); print(f"{len(U)}/{len(rows)}", flush=True)
    br.close()
# ---- confronto con le regole ----
def q(a, p): return float(np.percentile(a, p))
def pc(a): return {"P10": q(a, 10), "P50": q(a, 50), "P90": q(a, 90), "min": float(np.min(a)), "max": float(np.max(a))} if len(a) else None
cas = []
for c, u in zip(rows, U):
    ins = c["ins"] * 10; lem = 0.883 * ins
    pa = []
    for p in u["partenze"]:
        ham = 1.09 * ins - p["crank"]           # Hamley: pedale (a ore 6) - sella 109% -> centro movimento-sella = meno la pedivella
        pa.append(dict(p, lemond=lem, hamley=ham, d_lemond=p["sh"] - lem, d_hamley=p["sh"] - ham,
                       knee_holmes=25 <= p["knee"] <= 35, knee_dinamico=30 <= p["knee"] <= 40, crank_pct_19_21=19 <= p["crankPct"] <= 21,
                       crank_cambiata=abs(p["crank"] - p["crank0"]) > 1e-6))
    shs = [p["sh"] for p in pa]
    cas.append({**c, "taglia": u["taglia"], "fuori_intervallo": u["fuori_intervallo"], "crank_bici": u["crank_bici"], "partenze": pa,
                "robustezza_sella_mm": max(shs) - min(shs), "gamba_mm": ins})
ok = [c for c in cas if not c["fuori_intervallo"]]
P = [dict(p, h=c["h"], gambe=c["gambe"], id=c["id"]) for c in ok for p in c["partenze"]]
rias = {"n_ciclisti_tipo": len(rows), "n_ricerche": len(P), "rifiutati_dalla_pagina": [(c["id"], c["fuori_intervallo"]) for c in cas if c["fuori_intervallo"]],
        "nota_sesso": "la pagina non ha il sesso: uomini e donne con stessa altezza, cavallo, massa ed eta danno lo stesso identico risultato; calcolati una volta (18 ciclisti = 36 uomini+donne)",
        "quota_ginocchio_holmes_25_35": float(np.mean([p["knee_holmes"] for p in P])), "quota_ginocchio_dinamico_30_40": float(np.mean([p["knee_dinamico"] for p in P])),
        "quota_pedivella_19_21": float(np.mean([p["crank_pct_19_21"] for p in P])), "quota_pedivella_cambiata": float(np.mean([p["crank_cambiata"] for p in P])),
        "quota_pen_zero": float(np.mean([p["pen"] == 0 for p in P])), "quota_over": float(np.mean([p["over"] for p in P])),
        "d_lemond_mm": pc([p["d_lemond"] for p in P]), "d_hamley_mm": pc([p["d_hamley"] for p in P]),
        "ginocchio_gradi": pc([p["knee"] for p in P]), "pedivella_mm": pc([p["crank"] for p in P]), "pedivella_pct_gamba": pc([p["crankPct"] for p in P]),
        "robustezza_sella_mm": pc([c["robustezza_sella_mm"] for c in ok]),
        "per_altezza": {h: {"d_lemond_P50": q([p["d_lemond"] for p in P if p["h"] == h], 50), "d_hamley_P50": q([p["d_hamley"] for p in P if p["h"] == h], 50),
                            "ginocchio_P50": q([p["knee"] for p in P if p["h"] == h], 50), "pedivella_P50": q([p["crank"] for p in P if p["h"] == h], 50),
                            "pedivella_bici": [c["crank_bici"] for c in ok if c["h"] == h][0]} for h in ALT}}
json.dump({"riepilogo": rias, "ciclisti": cas}, open("test/bikefit-standard.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
f = lambda d: f"P10 {d['P10']:.1f} / P50 {d['P50']:.1f} / P90 {d['P90']:.1f} (min {d['min']:.1f}, max {d['max']:.1f})"
print(f"ciclisti tipo {len(rows)} (x2 sessi identici), ricerche {len(P)}, rifiutati {len(rias['rifiutati_dalla_pagina'])}")
print("ginocchio in basso", f(rias["ginocchio_gradi"]), "| dentro 25-35:", f"{100*rias['quota_ginocchio_holmes_25_35']:.0f}%", "| dentro 30-40:", f"{100*rias['quota_ginocchio_dinamico_30_40']:.0f}%")
print("sella - LeMond mm", f(rias["d_lemond_mm"])); print("sella - Hamley mm", f(rias["d_hamley_mm"]))
print("pedivella mm", f(rias["pedivella_mm"]), "| % gamba", f(rias["pedivella_pct_gamba"]), "| in 19-21%:", f"{100*rias['quota_pedivella_19_21']:.0f}%", "| cambiata:", f"{100*rias['quota_pedivella_cambiata']:.0f}%")
print("robustezza (max-min sella tra 3 partenze) mm", f(rias["robustezza_sella_mm"]), "| ricerche senza penalita:", f"{100*rias['quota_pen_zero']:.0f}%")
for h, d in rias["per_altezza"].items(): print(h, {k: round(v, 1) for k, v in d.items()})
