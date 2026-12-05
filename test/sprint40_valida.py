"""Validazione dello sprint a 40 muscoli con vincolo del pedale, fibre lente/veloci per muscolo (Clancy/Umberger), età e massa muscolare
(Lee 2000, Janssen 2000). Una sola costante k (tensione specifica effettiva) tarata sugli studi lasciandone fuori uno alla volta.
Fibre lente del ciclista: 50% per tutti (nessuna ipotesi per gruppo; variante con le ipotesi del vecchio test come sensibilità).
Studi: Martin 1997 e 2001, Dorel 2005, Gardner 2007 (livello e cadenza ottimale); Martin e Spirduso 2001 (pedivella); Winter 1991 (uomini e
donne, misure del corpo ipotizzate: lo studio dà solo il volume magro della gamba).
Uso: python test/sprint40_valida.py <uscita.json> [k iniziale]"""
import sys, json, subprocess, os, tempfile
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; K0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
CAD = [80, 100, 115, 130, 145, 160]
ST = [("Martin 1997, uomini attivi", dict(mass=78, age=25, h=178), 1317, 122, "massa ipotizzata"),
      ("Martin 2001, ciclisti allenati", dict(mass=74, age=28, h=178, crank=170), 1180, 120, "massa ipotizzata"),
      ("Dorel 2005, pistard elite", dict(h=180, ins=85, mass=85, age=25), 1600, 129.8, "massa ipotizzata"),
      ("Gardner 2007, pistard elite", dict(h=180, ins=85, mass=86.2, age=25), 1791, 128, "180 cm, 86,2 kg")]
prove = []
for n, o, pm, co, note in ST:
    for c in CAD: prove.append(dict(o, id=f"{n}|{c}", cad=c, studio=n, misurato=pm, copt=co))
for cr in [120, 145, 170, 195, 220]:
    for c in [90, 105, 120, 135, 150, 165]: prove.append(dict(id=f"pedivella {cr}|{c}", cad=c, cr=cr, mass=74, age=28, h=178, studio=f"pedivella {cr}"))
for sx, o in [("uomini", dict(sex=1, h=178, mass=75, age=22)), ("donne", dict(sex=0, h=165, mass=60, age=22, ins=77))]:
    for c in CAD: prove.append(dict(o, id=f"Winter {sx}|{c}", cad=c, studio=f"Winter {sx}"))
td = tempfile.mkdtemp(); fp, fm, fr = [os.path.join(td, x) for x in ("prove.json", "mov.json", "lp.json")]
json.dump(prove, open(fp, "w")); subprocess.run(["node", os.path.join(H, "sprint40_export.js"), fp, fm], check=True)
subprocess.run([sys.executable, "-I", os.path.join(H, "sprint40_lp.py"), fm, os.path.join(H, "muscoli-opensim.json"), fr, str(K0)], check=True, capture_output=True)
R = json.load(open(fr, encoding="utf-8")); res = {}
def picco(rows):
    rows = sorted(rows); cs = np.array([r[0] for r in rows]); P = np.array([r[1] for r in rows]); k = int(np.argmax(P)); k = min(max(k, 1), len(P) - 2)
    a, b, c = np.polyfit(cs[k - 1:k + 2], P[k - 1:k + 2], 2); x = -b / (2 * a) if a < 0 else cs[k]; return float(x), float(np.polyval([a, b, c], x)), P
S = {}
for r in R:
    if "errore" in r: print("ERRORE", r["id"], r["errore"]); continue
    st, c = r["id"].split("|"); S.setdefault(st, []).append((float(c), r["P"]))
pk = {st: picco(v) for st, v in S.items()}
print(f"k di partenza {K0}")
ratio = {n: pm / pk[n][1] for n, o, pm, co, note in ST}
lev = {}
for n, o, pm, co, note in ST:
    oth = [np.log(ratio[m]) for m in ratio if m != n]; k = np.exp(np.mean(oth)); pred = pk[n][1] * k
    lev[n] = {"previsto": round(pred), "misurato": pm, "errore_pct": round((pred / pm - 1) * 100, 1), "cadenza_ottimale": round(pk[n][0]), "cadenza_misurata": co}
    print(f"  {n:32s} previsto {pred:5.0f} W contro {pm} ({(pred / pm - 1) * 100:+.1f}%) · cadenza ottimale {pk[n][0]:.0f} contro {co} rpm · {note}")
kall = K0 * np.exp(np.mean([np.log(v) for v in ratio.values()])); print(f"  k su tutti gli studi: {kall:.3f} (tensione specifica effettiva ≈ {60 * kall:.0f} N/cm²)")
cr = {int(st.split()[1]): pk[st] for st in pk if st.startswith("pedivella")}; best = max(v[1] for v in cr.values())
print("pedivella (Martin e Spirduso 2001: massimo a 145–170 mm, 120 e 220 mm circa −4%; cadenza ottimale 136 → 110 rpm):")
for c in sorted(cr): print(f"  {c} mm: {100 * cr[c][1] / best:.1f}% del massimo, cadenza ottimale {cr[c][0]:.0f} rpm")
w = {sx: pk[f"Winter {sx}"] for sx in ("uomini", "donne")}
print(f"donne/uomini (Winter 1991: 673/1007 = 0,668; cadenza ottimale 104,5 contro 119,5 rpm): {w['donne'][1] / w['uomini'][1]:.3f}; cadenza {w['donne'][0]:.0f} contro {w['uomini'][0]:.0f} rpm (misure del corpo ipotizzate)")
json.dump({"k": kall, "livello": lev, "pedivella": {c: {"pct": 100 * cr[c][1] / best, "cadenza": cr[c][0]} for c in cr},
           "donne_uomini": {"rapporto": w["donne"][1] / w["uomini"][1], "cadenze": [w["donne"][0], w["uomini"][0]]}}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
