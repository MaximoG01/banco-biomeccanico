"""Revisione della pagina con ciclisti reali e virtuali (11/12/2026, richiesta di Jean): le uscite della pagina sono in linea con dati misurati e letteratura?
Tutto si calcola con il codice VERO della pagina (MODEL, pdModel, OPTV/optScore del bike fit, TIPI/taglia), dentro Chrome con Playwright.

Parte A — gemelli Zenodo (283 test incrementali veri, dati/zenodo-tcd/gemelli.json da test/zenodo_gemelli_export.py): ingresso = misure del ciclista
  (altezza, massa, età; cavallo = 0,47 × altezza perché Zenodo non lo dà; coscia e fibre ai valori predefiniti, come un utente che non li conosce).
  A1: soglia della pagina dal VO2max MISURATO contro soglia del lattato (Tlac) e potenza a 4 mmol misurate.
  A2: VO2max che la pagina ricava dalla FTP (stesso calcolo di solveVO2), con FTP = potenza a 4 mmol o = Tlac, contro il VO2max misurato.
Parte B — 2000 ciclisti virtuali (uomini): altezza, massa, età e VO2max ricampionati insieme dagli uomini di Zenodo (si conservano le correlazioni)
  con un piccolo rumore; fibre lente predefinite (50%) oppure variate come in popolazione (DS 15 punti, Simoneau e Bouchard 1989).
  Uscite: soglia, sprint da seduto, curva di potenza 5 s – 60 min (pdModel con W′ di popolazione) → confronto con i quantili GoldenCheetah della pagina.
Parte C — bike fit: 150 ciclisti virtuali con cavallo variabile, bici endurance nella taglia della pagina, sella di partenza = LeMond ± 0–40 mm;
  stessa ricerca di "Trova l'assetto consigliato" (OPTV, optScore) → sella consigliata contro LeMond, ginocchio in basso, ginocchio sul pedale.
Parte D — Jean: misure e watt veri (CLAUDE.md).
Uso: (server: python -m http.server 8765 --bind 127.0.0.1) .venv/Scripts/python test/ciclisti_virtuali.py <gemelli.json> <uscita grezza.json>"""
import sys, json
import numpy as np
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
gem, out = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(20261211)
Z = [t for t in json.load(open(gem, encoding="utf-8"))["test"] if not t["anomalo"] and t["eta"] and t["vo2max"]]
# A: gemelli
A = [{"id": t["id"], "sesso": t["sesso"], "h": t["altezza_cm"], "ins": round(0.47 * t["altezza_cm"], 1), "mass": t["massa_kg"], "age": round(t["eta"]), "vo2": t["vo2max"],
      "tlac": t["tlac_W"], "p4": t["p4mmol_W"], "pmax": t["gradino_max_W"]} for t in Z]
# B: popolazione virtuale dagli uomini di Zenodo
M = [t for t in A if t["sesso"] == "M"]; B = []
for i in range(2000):
    t = M[rng.integers(len(M))]; h = t["h"] + rng.normal(0, 2)
    B.append({"id": f"V{i}", "h": round(h, 1), "ins": round(h * rng.normal(0.468, 0.012), 1), "mass": round(max(48, t["mass"] + rng.normal(0, 2)), 1),
              "age": int(np.clip(t["age"] + rng.normal(0, 3), 18, 70)), "vo2": round(float(np.clip(t["vo2"] + rng.normal(0, 2), 35, 88)), 1),
              "slow_var": round(float(np.clip(rng.normal(50, 15), 15, 85)))})
C = [dict(b, off=int(rng.choice([-40, -20, 0, 20, 40]))) for b in B[:150]]
D = {"h": 174, "ins": 82.5, "mass": 73, "age": 38, "thigh": round(58 / np.pi, 2), "ftp": 273, "sprint_piedi": 1356, "ora": 274, "vo2_calibrato": 62.6}
JS = r"""
(args) => { const [kind, rows] = args; const res = []; const {OPTV, taglia, frameP, DEF} = window.__B;
  const base = c => { const z = taglia('Endurance', c.h); return {...DEF, ...frameP('Endurance', z), h: c.h, ins: c.ins, mass: c.mass, age: c.age, sh: Math.round(8.83 * c.ins), taglia: z}; };
  const vo2FromFtp = (q, ftp) => { let v = 50; for (let k = 0; k < 2; k++) v = Math.min(90, Math.max(25, v * ftp / MODEL.run({...q, vo2: v}).Pthr)); return Math.round(v * 2) / 2; };
  const curva = (q, r, sp) => { const M = pdModel(sp, r.Pthr, q.mass); return Object.fromEntries([5, 60, 300, 1200, 3600].map(t => [t, M.P(t) / q.mass])); };
  for (const c of rows) {
    const q = base(c);
    if (kind === 'A') { const r = MODEL.run({...q, vo2: c.vo2});
      res.push({id: c.id, soglia: r.Pthr, frazione: r.fthr, GE: r.GE, taglia: q.taglia, vo2_da_p4: c.p4 ? vo2FromFtp(q, c.p4) : null, vo2_da_tlac: c.tlac ? vo2FromFtp(q, c.tlac) : null}); }
    else if (kind === 'B') { const out = {id: c.id};
      for (const [lab, slow] of [['def', 50], ['var', c.slow_var]]) { const qq = {...q, vo2: c.vo2, slow}; const r = MODEL.run(qq), sp = MODEL.sprint(qq);
        out[lab] = {soglia: r.Pthr, frazione: r.fthr, sprint: sp[1], cad_sprint: sp[0], curva: curva(qq, r, sp[1])}; }
      res.push(out); }
    else if (kind === 'C') { const q0 = {...q, vo2: c.vo2, sh: q.sh + c.off}; const r0 = MODEL.run(q0), tr0 = r0.trunk, cache = new Map();
      const ev = qq => { const k = OPTV.map(([v]) => qq[v]).join('|'); if (!cache.has(k)) { const r = MODEL.run(qq); cache.set(k, {r, ...optScore(r, qq, q0)}); } return cache.get(k); };
      let best = {...q0, geo: 0, trunk: tr0}, bE = ev(best);
      for (const [k, g] of OPTV) for (const v of g(best[k])) { const qq = {...best, [k]: v}, e = ev(qq); if (e.score > bE.score + 1e-6) { best = qq; bE = e; } }
      const f0 = r0.fit, f1 = bE.r.fit;
      res.push({id: c.id, taglia: q.taglia, off: c.off, lemond: Math.round(8.83 * c.ins), sh0: q0.sh, sh: best.sh, setback0: q0.setback, setback: best.setback, crank0: q0.crank, crank: best.crank, cleat: best.cleat,
        knee0: f0.kneeBDC, knee: f1.kneeBDC, kops0: f0.kops, kops: f1.kops, ankle: f1.ankle, hipMin: f1.hipMin, crankPct: f1.crankPct, pen: bE.pen, dW: bE.r.Pthr - r0.Pthr, over: !!bE.r.over}); }
    else if (kind === 'D') { const q2 = {...q, thigh: c.thigh}; const v = vo2FromFtp(q2, c.ftp); const r = MODEL.run({...q2, vo2: v}), sp = MODEL.sprint({...q2, vo2: v});
      const sp50 = sp[1]; const fib = []; for (let s = 10; s <= 90; s += 10) fib.push([s, MODEL.sprint({...q2, vo2: v, slow: s})[1]]);
      res.push({vo2_da_ftp: v, soglia: r.Pthr, frazione: r.fthr, GE: r.GE, sprint_seduto_fibre50: sp50, cad_sprint: sp[0], sprint_per_fibre: fib, curva: curva(q2, r, sp50), taglia: q.taglia}); }
  }
  return res; }
"""
res = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=sys.argv[3] if len(sys.argv) > 3 else "C:/Program Files/Google/Chrome/Application/chrome.exe"); pg = br.new_page()
    # le costanti della pagina stanno dentro un blocco: nella sola copia caricata qui si aggiunge una riga che le espone (il file non cambia)
    def espone(route):
        r = route.fetch(); t = r.text(); k = "function optScore(r, q, q0) {"; assert t.count(k) == 1
        route.fulfill(response=r, body=t.replace(k, "window.__B = {OPTV, taglia, frameP, DEF};\n" + k))
    pg.route("**/index.html", espone)
    pg.goto("http://127.0.0.1:8765/index.html"); pg.wait_for_function("() => typeof MODEL !== 'undefined' && window.__B", timeout=60000); pg.wait_for_timeout(3000)
    for kind, rows, ch in (("D", [D], 1), ("A", A, 40), ("C", C, 10), ("B", B, 100)):
        res[kind] = []
        for i in range(0, len(rows), ch):
            res[kind] += pg.evaluate(JS, [kind, rows[i:i + ch]]); print(f"{kind}: {len(res[kind])}/{len(rows)}", flush=True)
    br.close()
json.dump({"ingressi": {"A": A, "B": B, "C": C, "D": D}, "uscite": res}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("scritto", out)
