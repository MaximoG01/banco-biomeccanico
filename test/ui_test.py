"""Prova automatica della pagina (Playwright): carica index.html servito da un server locale e controlla
interfaccia, direzione degli effetti, misure della bici in mm, A/B, assetto più efficiente, calibrazione, atleti e migrazione.
Uso: python -m http.server 8765 --bind 127.0.0.1   (nella cartella del progetto, in un altro terminale)
     python test/ui_test.py [url] [percorso di chrome]
"""
import sys, re, os, struct, tempfile
def make_fit(path):  # FIT sintetico: curva di potenza e FC di picco a 190 bpm
    t0 = 1000000000; recs = []
    for i in range(1200):
        recs.append(b"\x00" + struct.pack("<IHIB", t0 + i, 900 if 100 <= i < 110 else 300, i * 1000, 190))
    d = b"\x40\x00\x00" + struct.pack("<HB", 20, 4) + bytes([253, 4, 0x86, 7, 2, 0x84, 5, 4, 0x86, 3, 1, 2]) + b"".join(recs)
    d += b"\x41\x00\x00" + struct.pack("<HB", 18, 4) + bytes([5, 1, 0x00, 8, 4, 0x86, 9, 4, 0x86, 2, 4, 0x86]) + b"\x01" + struct.pack("<BIII", 2, 1200000, 1200000, t0)
    open(path, "wb").write(struct.pack("<BBHI4sH", 14, 0x10, 2132, len(d), b".FIT", 0) + d + b"\x00\x00")
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/index.html"
CHROME = sys.argv[2] if len(sys.argv) > 2 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
res = []
def ok(name, cond, info=""): res.append(("OK " if cond else "KO ") + name + (" — " + str(info) if info != "" else ""))
num = lambda s: float(re.sub(r"[^\d,.\-−]", "", s).replace("−", "-").replace(",", "."))

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    for vw, label in [((1280, 900), "desktop"), ((390, 844), "telefono")]:
        pg = b.new_page(viewport={"width": vw[0], "height": vw[1]}); pg.set_default_timeout(90000)   # calcoli lunghi su un computer carico
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.evaluate("localStorage.clear(); localStorage.setItem('bio-lang', 'it')"); pg.reload(); pg.wait_for_timeout(4000)
        ftp = lambda: num(pg.inner_text("#pw"))                    # soglia in W/kg
        ftpw = lambda: num(pg.inner_text("#wkg"))                  # soglia in W
        spr = lambda: num(pg.inner_text("#ftp").split("W")[0])     # sprint in W
        ok(f"[{label}] caricamento senza errori", not errs, errs)
        ok(f"[{label}] nessuno scorrimento orizzontale", pg.evaluate("document.documentElement.scrollWidth") <= vw[0], pg.evaluate("document.documentElement.scrollWidth"))
        ok(f"[{label}] soglia e sprint plausibili", 2.5 < ftp() < 4.5 and 800 < spr() < 1400, f"{ftp()} W/kg, {spr()} W")
        if label == "telefono": pg.close(); continue
        ok("3D attivo", pg.evaluate("document.querySelector('#bike').classList.contains('has3d')"))
        pg.evaluate("document.querySelectorAll('details.adv').forEach(d => d.open = true)")
        def setv(k, v):  # scrive il valore e conferma (calcolo immediato)
            pg.fill("#s-" + k, str(v)); pg.dispatch_event("#s-" + k, "change"); pg.wait_for_timeout(50)
        def row(label):  # cella della colonna attuale nella tabella del bike fit
            return pg.evaluate("l => { for (const tr of document.querySelectorAll('#tfit tbody tr')) if (tr.cells[0].textContent.startsWith(l)) return tr.cells[2].textContent; return ''; }", label)
        reset = lambda: (pg.click("#reset"), pg.wait_for_timeout(300))
        def waitcal():  # la stima automatica parte 0,5 s dopo l'ultima modifica e scrive "Applicati" quando ha finito
            pg.wait_for_timeout(700); pg.wait_for_function("() => /Applicati|almeno/.test(document.querySelector('#cres').textContent) && !document.querySelector('#calib').disabled", timeout=180000); return pg.inner_text("#cres")
        clearcal = lambda: pg.evaluate("document.querySelector('#cres').textContent = ''")
        s0 = spr(); setv("thigh", 66); s1 = spr(); setv("thigh", 55); ok("coscia più grande → più sprint", s1 > s0, f"{s0} → {s1}")
        setv("age", 65); s2 = spr(); setv("age", 35); ok("età 65 → meno sprint", s2 < s0, f"{s0} → {s2}")
        f0 = ftpw(); setv("vo2", 35); f1 = ftpw(); ok("VO₂max basso → soglia più bassa", f1 < f0, f"{f0} → {f1}")
        setv("vo2", 40); a = ftpw(); setv("vo2", 80); c = ftpw(); setv("vo2", 50); ok("VO₂max ×2 → soglia ×2,0–2,5 (modello B: VO₂ = consumo fisso + 10,8·W, quindi un po' più del doppio)", 2.0 < c / a < 2.5, f"×{c / a:.2f}")
        pg.wait_for_timeout(300); nli = pg.locator("#vo2x li").count(); ncir = pg.locator("#cvo2 svg circle").count()
        ok("modello B: grafico consumo di O₂ → soglia (soglia e VO₂max segnati) e 4 righe di spiegazione", nli == 4 and ncir >= 2, f"{nli} righe, {ncir} punti")
        setrec = lambda t, v: pg.evaluate(f"(()=>{{const e=document.querySelector('#rec{t}'); e.value='{v}'; e.dispatchEvent(new Event('input'));}})()")
        setrec(60, 520); setrec(300, 330); setrec(1200, 280); pg.wait_for_timeout(300); fz = pg.inner_text("#pdfit")
        wtxt = pg.inner_text("#pdtab tbody"); setrec(60, ""); setrec(300, ""); setrec(1200, ""); pg.wait_for_timeout(200)
        ok("fatica dai record: W′ stimato dai tuoi record (curva personale)", fz.startswith("Fatica stimata da 3") and "dai tuoi record" in wtxt, fz[:90])
        g0 = pg.evaluate("Math.max(...OSA.glut)"); h0 = pg.evaluate("Math.max(...OSA.vast)")
        k0 = num(pg.inner_text("#kbdc")); setv("sh", 772)
        g1 = pg.evaluate("Math.max(...OSA.glut)"); h1 = pg.evaluate("Math.max(...OSA.vast)")
        ok("copia OpenSim: il gluteo segue l'altezza della sella, i vasti restano la media", abs(g1 - g0) > 0.005 and abs(h1 - h0) < abs(g1 - g0), f"gluteo {g0:.3f} → {g1:.3f}, vasti {h0:.3f} → {h1:.3f}")
        ok("tabella dei muscoli da OpenSim con 12 righe più 'altri'", len(pg.query_selector_all("#tm tbody tr")) == 13, len(pg.query_selector_all("#tm tbody tr"))); k1 = num(pg.inner_text("#kbdc")); w = pg.inner_text("#warn")
        ok("sella +30 mm → ginocchio più teso e avviso", k1 < k0 - 8 and ("teso" in w or "alta" in w), f"{k0}° → {k1}° | {w}"); setv("sh", 742)
        setv("sh", 700); pg.click("#lemond"); pg.wait_for_timeout(300); ok("sella LeMond = 742 mm per cavallo 84", pg.input_value("#s-sh") == "742", pg.input_value("#s-sh"))
        t0 = num(row("Inclinazione busto")); setv("stem", 140); setv("freach", 440); t1 = num(row("Inclinazione busto")); setv("stem", 100); setv("freach", 393)
        ok("manubrio più lontano → busto più basso", t1 < t0, f"{t0}° → {t1}°")
        pg.select_option("#s-hand", "1"); pg.dispatch_event("#s-hand", "change"); tb = num(row("Inclinazione busto"))
        setv("bard", 150); tb2 = num(row("Inclinazione busto")); setv("bard", 125)
        pg.select_option("#s-hand", "2"); pg.dispatch_event("#s-hand", "change"); tt = num(row("Inclinazione busto"))
        pg.select_option("#s-hand", "0"); pg.dispatch_event("#s-hand", "change")
        ok("presa bassa → busto più basso, parte alta → più alto", tb < t0 < tt, f"bassa {tb}°, leve {t0}°, alta {tt}°")
        ok("drop del manubrio maggiore → busto più basso in presa bassa", tb2 < tb, f"{tb}° → {tb2}°")
        # tutti i campi agli estremi: niente NaN
        bad = []
        for k in pg.evaluate("[...document.querySelectorAll('#ctrls input[type=number]')].map(i => i.id.slice(2))"):
            if pg.is_disabled("#s-" + k) or k in ("ftpIn", "pmaxIn", "p20In", "vo2In", "kmY"): continue   # i watt hanno controlli dedicati (fanno partire la stima)
            for v in [pg.get_attribute("#s-" + k, "min"), pg.get_attribute("#s-" + k, "max")]:
                setv(k, v); t = pg.inner_text("#pw") + pg.inner_text("#ftp") + pg.evaluate("document.querySelector('#tfit tbody').textContent + document.querySelector('#fitab').textContent")
                if "NaN" in t or "Infinity" in t: bad.append(f"{k}={v}")
            reset()
        ok("tutti i campi agli estremi senza NaN", not bad and not errs, bad or errs)
        setv("sh", 9999); ok("valore fuori range riportato al massimo", pg.input_value("#s-sh") == "950", pg.input_value("#s-sh")); reset()
        # confronto A/B
        pg.click("#fitA"); pg.wait_for_timeout(200); setv("sh", 752)
        d = pg.evaluate("() => { for (const tr of document.querySelectorAll('#tfit tbody tr')) if (tr.cells[0].textContent.startsWith('Altezza sella')) return tr.cells[3].textContent; }")
        ok("A fissato, sella +10 mm → differenza mostrata", "+10" in d, d)
        ab = pg.inner_text("#fitab"); ok("A e B affiancati, confronto sotto", pg.locator("#fitab .abgrid .abh").count() == 3 and "Confronto" in ab and "+10 mm" in ab, ab[-160:].replace(chr(10), " | ")); pg.click("#fitOff"); reset()
        # assetto più efficiente
        pg.click("#optbtn"); pg.wait_for_function("() => !document.querySelector('#optres').hidden", timeout=120000)
        o = pg.inner_text("#optres"); ok("assetto consigliato: misure in mm e busto mantenuto", "Altezza sella" in o and "mm" in o and "mantenuta" in o, o[:160].replace("\n", " | "))
        pg.click("#optapply"); pg.wait_for_timeout(300); ok("applica e confronta → A/B in tabella", "A = assetto di partenza" in pg.inner_text("#fitn")); pg.click("#fitOff"); reset()
        pg.click("#frames [data-f='Endurance|M']"); pg.wait_for_timeout(300); ok("bici endurance M: geometria del costruttore", pg.input_value("#s-fstack") == "584", pg.input_value("#s-fstack")); reset()
        pg.click("#frames [data-f='MTB|S']"); pg.wait_for_timeout(300); ok("MTB S: sterzo 67°, reach 425", float(pg.input_value("#s-hta")) == 67 and pg.input_value("#s-freach") == "425", pg.input_value("#s-hta") + " " + pg.input_value("#s-freach"))
        ok("taglia contornata per l'altezza (178 cm → M aero)", pg.evaluate("document.querySelector(\"#frames [data-f='Aero|M']\").classList.contains('rec')")); reset()
        # stima automatica dai watt scritti in alto (dati di Jean)
        pg.click("#calib"); pg.wait_for_timeout(300); ok("ricalcolo senza dati → messaggio", "almeno" in pg.inner_text("#cres"))
        sl0 = pg.input_value("#s-slow"); clearcal()
        setv("ftpIn", 273); setv("pmaxIn", 1356); pg.select_option("#s-standIn", "0"); pg.dispatch_event("#s-standIn", "change"); cr = waitcal()
        ok("stima automatica con i dati di Jean: fibre dichiarate non stimabili, VO₂max come intervallo", "Fibre lente: non stimabili" in cr and ("VO₂max compatibile" in cr or "non raggiunta" in cr), cr[:260].replace("\n", " | "))
        ok("sprint: solo controllo del muscolo (modello contro il tuo)", "Sprint da seduto: modello" in cr, [l for l in cr.split("\n") if "Sprint da seduto" in l][:1])
        ok("stima applicata da sola → fibre invariate, frazione 74–90%, soglia = FTP", pg.input_value("#s-slow") == sl0 and 74 <= float(pg.input_value("#s-fraz")) <= 90 and "Applicati" in cr and (abs(ftpw() - 273) <= 3 or "non si raggiunge" in pg.inner_text("#warn")), f"fibre {sl0} → {pg.input_value('#s-slow')}, frazione {pg.input_value('#s-fraz')}, {ftpw()} W · {pg.inner_text('#warn')[:80]}")
        clearcal(); setv("vo2In", 62); cr = waitcal()
        ok("VO₂max misurato → frazione sostenibile ricavata; VO₂max fisso", "Frazione sostenibile del VO₂max" in cr and "Capacità aerobica del muscolo" not in cr and pg.is_disabled("#s-vo2") and pg.input_value("#s-vo2") == "62", cr[:200].replace("\n", " | "))
        for kk in ("ftpIn", "pmaxIn", "vo2In"): setv(kk, 0)
        pg.wait_for_timeout(700); pg.wait_for_function("() => !document.querySelector('#calib').disabled", timeout=180000); reset()
        # viste, rotazione, curva di potenza
        pg.click("#dopen"); pg.wait_for_timeout(300)
        for v in ["muscoli", "atleta", "entrambi"]: pg.click(f"#views [data-v={v}]"); pg.wait_for_timeout(100)
        pg.click("#dclose"); pg.wait_for_timeout(200)
        for r in [0, 90, 180, 270, 359]: pg.eval_on_selector("#rot", f"e => {{ e.value = '{r}'; e.dispatchEvent(new Event('input', {{bubbles: true}})); }}"); pg.wait_for_timeout(60)
        ok("viste e rotazione senza errori", not errs, errs)
        ok("curva di potenza: tabella compilata", pg.evaluate("document.querySelectorAll('#pdtab tbody tr').length") >= 5)
        # atleti salvati sul dispositivo
        setv("mass", 85); setv("stem", 120); pg.fill("#aname", "Prova"); pg.click("#savebtn"); pg.wait_for_timeout(400)
        ok("salva atleta sul dispositivo", "Prova" in pg.inner_text("#llist"))
        pg.reload(); pg.wait_for_timeout(4000); ok("atleta e stato dopo ricarica", "Prova" in pg.inner_text("#llist") and pg.input_value("#s-mass") == "85")
        reset(); pg.click("[data-lload]"); pg.wait_for_timeout(500); ok("riapre atleta con massa e attacco", pg.input_value("#s-mass") == "85" and pg.input_value("#s-stem") == "120", pg.input_value("#s-mass") + " " + pg.input_value("#s-stem"))
        pg.on("dialog", lambda d: d.accept()); pg.click("[data-ldel]"); pg.wait_for_timeout(400); ok("elimina atleta", "Prova" not in pg.inner_text("#llist"))
        # codice condivisibile con le misure in mm
        setv("sh", 760); setv("setback", 40); code = pg.input_value("#ccode"); reset(); pg.fill("#cin", code); pg.click("#cimp button"); pg.wait_for_timeout(500)
        ok("codice atleta: riapre sella e arretramento in mm", pg.input_value("#s-sh") == "760" and pg.input_value("#s-setback") == "40", pg.input_value("#s-sh") + " " + pg.input_value("#s-setback"))
        # migrazione da salvataggi con la sella in × cavallo
        pg.evaluate("localStorage.clear(); localStorage.setItem('bio-lang', 'it'); localStorage.setItem('bio-cicl3', JSON.stringify({h:178,ins:84,mass:70,ratio:1.15,crank:170,saddle:0.89,trunk:45,sta:74,thigh:19,mito:6,slow:50,age:35,vo2:50,cad:95}))")
        pg.goto(URL); pg.wait_for_timeout(4000)
        ok("migrazione: mitocondri 6 → frazione sostenibile 86%", pg.input_value("#s-fraz") == "86", pg.input_value("#s-fraz"))
        ok("migrazione: sella 0,89 × 84 a 74° → circa 750 mm e 56 mm", abs(float(pg.input_value("#s-sh")) - 750) <= 2 and abs(float(pg.input_value("#s-setback")) - 56) <= 2, pg.input_value("#s-sh") + " " + pg.input_value("#s-setback"))
        # FTP nota → VO2max ricavato; la bici poi sposta la soglia
        clearcal(); setv("ftpIn", 273); waitcal()
        ok("FTP nota 273 W → soglia 273 W e VO₂max ricavato (campo bloccato)", abs(ftpw() - 273) <= 3 and pg.is_disabled("#s-vo2") and "stimato" in pg.inner_text("#o-vo2"), f"{ftpw()} W, VO₂max {pg.input_value('#s-vo2')}")
        setv("sh", 772); f2 = ftpw(); setv("sh", 742)
        # Il modello non trasferisce alle regolazioni normali l'effetto Queensland, misurato con spostamenti di sella di circa 10 cm.
        ok("con la FTP nota la sella +30 mm sposta la soglia meno del 2% (modello B)", abs(f2 - 273) <= 0.02 * 273, f"sella +30 mm → {f2} W")
        ok("nota B7 distingue i grandi spostamenti Queensland dal bike fit normale", "Queensland" in pg.inner_text("#vo2x") and "10 cm" in pg.inner_text("#vo2x") and "millimetri" in pg.inner_text("#vo2x"))
        setv("ftpIn", 0); pg.wait_for_timeout(300); ok("FTP 0 → VO₂max di nuovo modificabile", not pg.is_disabled("#s-vo2"))
        # file: FIT sintetico e activities.csv di Strava
        tmp = tempfile.mkdtemp(); fit = os.path.join(tmp, "prova.fit"); make_fit(fit)
        pg.set_input_files("#ffile", fit); pg.wait_for_function("() => /Curva di potenza personale|Non letti/.test(document.querySelector('#fres').textContent)", timeout=30000)
        ok("file FIT: curva personale (1 s 900, 5 min 320, 20 min 305 W) nei campi in alto", pg.input_value("#s-pmaxIn") == "900" and pg.input_value("#m-p5") == "320" and pg.input_value("#s-p20In") == "305", pg.inner_text("#fres")[:200].replace("\n", " | "))
        pg.evaluate("document.querySelector('#fick-panel').open = true")   # 11/12: a pannello chiuso il testo è nascosto e inner_text restituisce ''
        ok("B8: il picco FC viene letto dai record FIT e produce il controllo di Fick", pg.input_value("#fick-hr") == "190" and "impulso di O₂ implicito" in pg.inner_text("#fick-out"), pg.inner_text("#fick-out"))
        pg.fill("#fick-hb", "15.1")
        ok("B8: Hb facoltativa converte l'impulso in gittata × estrazione senza separarle", "gittata × estrazione implicita" in pg.inner_text("#fick-out") and "I due fattori non si separano" in pg.inner_text("#fick-out"), pg.inner_text("#fick-out"))
        hr_csv = os.path.join(tmp, "hr.csv")
        open(hr_csv, "w", encoding="utf-8").write("seconds,power,heart_rate\n0,200,170\n1,210,195\n")
        pg.set_input_files("#ffile", hr_csv); pg.wait_for_timeout(300)
        ok("B8: CSV secondo per secondo aggiorna il massimo FC osservato", pg.input_value("#fick-hr") == "195", pg.input_value("#fick-hr"))
        csv = os.path.join(tmp, "activities.csv")
        open(csv, "w", encoding="utf-8").write('Activity ID,Activity Date,Activity Name,Activity Type,Elapsed Time,Distance,Moving Time\n' + "\n".join(f'{i},"Nov {1 + 2 * i}, 2026, 9:00:00 AM",Giro,Ride,7300,{50 + i},7200' for i in range(15)) + '\n99,"Nov 2, 2026, 9:00:00 AM",Corsa,Run,3000,10,3000\n')
        pg.set_input_files("#ffile", csv); pg.wait_for_function("() => /Volume/.test(document.querySelector('#fres').textContent)", timeout=30000)
        ok("activities.csv di Strava: volume dalle sole uscite in bici", "15 uscite" in pg.inner_text("#fres") and pg.input_value("#v-h") != "", pg.inner_text("#fres")[:160].replace("\n", " | "))
        pg.wait_for_timeout(700); pg.wait_for_function("() => !document.querySelector('#calib').disabled", timeout=180000); setv("pmaxIn", 0); setv("p20In", 0); pg.evaluate("document.querySelector('#m-p5').value = ''")
        pg.evaluate("localStorage.removeItem('bio-rec')"); pg.reload(); pg.wait_for_timeout(4000); pg.evaluate("document.querySelectorAll('details.adv').forEach(d => d.open = true)")
        # allenamento e potenziale (GoldenCheetah)
        rows = pg.eval_on_selector_all("#vtab tbody tr", "t => t.map(r => [...r.cells].map(c => c.textContent))")
        ok("allenamento: 4 durate con percentile e mediana", len(rows) == 4 and all(r[2] and r[3] for r in rows), rows[:1])
        pg.fill("#v-h", "4"); pg.dispatch_event("#v-h", "change"); pg.fill("#v-h2", "8"); pg.dispatch_event("#v-h2", "change"); pg.wait_for_timeout(200)
        last = pg.eval_on_selector_all("#vtab tbody tr", "t => t.map(r => r.cells[4].textContent)")
        ok("allenamento: raddoppiando le ore, 20 min +0,16 W/kg (appaiato mese per mese, 18/12)", "+0,16" in last[3], last[3])
        pg.fill("#v-km", "250"); pg.dispatch_event("#v-km", "change"); pg.wait_for_timeout(200)
        ok("allenamento: 250 km a settimana → 10 ore", pg.input_value("#v-h") == "10", pg.input_value("#v-h"))
        pg.fill("#v-kmy", "6500"); pg.dispatch_event("#v-kmy", "change"); pg.wait_for_timeout(200)
        ok("allenamento: 6500 km all'anno → 5 ore a settimana", pg.input_value("#v-h") == "5", pg.input_value("#v-h"))
        # valore mancante: soglia dai migliori 20 minuti (stima automatica)
        clearcal(); setv("p20In", 300); t = waitcal()
        ok("stima: soglia dai 20 minuti", "Soglia stimata dai 20 minuti" in t and "258–285 W" in t, t[:160])
        setv("p20In", 0)
        # "non so" in piedi/seduto: lo sprint del modello si confronta con il tuo diviso 1,00–1,07; la frazione si ricava da FTP e VO2max (11/12/2026)
        clearcal(); setv("ftpIn", 273); setv("pmaxIn", 1356); setv("vo2In", 70); pg.select_option("#s-standIn", "2"); pg.dispatch_event("#s-standIn", "change"); t = waitcal()
        ok("non so in piedi/seduto: sprint confrontato con 1268–1356 W; frazione da FTP e VO₂max", "tuo 1267–1356 W" in t and ("Frazione sostenibile del VO₂max:" in t) and "profilo" not in t, t[:220].replace("\n", " | "))
        for kk in ("ftpIn", "pmaxIn", "vo2In"): setv(kk, 0)
        pg.select_option("#s-standIn", "0"); pg.dispatch_event("#s-standIn", "change"); pg.wait_for_timeout(700); pg.wait_for_function("() => !document.querySelector('#calib').disabled", timeout=180000)
        setv("kmY", 9000); ok("km all'anno in alto → ore a settimana nel pannello", pg.input_value("#v-h") == "7", pg.input_value("#v-h")); setv("kmY", 0)
        ok("potenziale nel riquadro dei risultati", "W sui 20 minuti" in pg.inner_text("#pot"), pg.inner_text("#pot"))
        pg.evaluate("document.querySelector('#fick-panel').open = true")
        pg.fill("#fick-hr", "190"); pg.wait_for_timeout(200)   # 11/12: dopo il ricaricamento della pagina i dati di Fick (temporanei per scelta) non ci sono più
        pg.click(".langsel [data-lang=en]"); pg.wait_for_timeout(500); en = pg.inner_text("h1"); fick_en = pg.inner_text("#fick-panel"); b7_en = pg.inner_text("#vo2x")
        pg.click(".langsel [data-lang=es]"); pg.wait_for_timeout(500); es = pg.inner_text("h1"); pg.click(".langsel [data-lang=ca]"); pg.wait_for_timeout(500); ca = pg.inner_text("h1"); pg.click(".langsel [data-lang=it]"); pg.wait_for_timeout(500)
        pg.click(".langsel [data-lang=en]"); pg.wait_for_timeout(500)
        ok("inglese: pannello allenamento tradotto e teoria in inglese", "Training and potential" in pg.inner_text("body") and pg.get_attribute("nav a[href^=teoria]", "href") == "teoria-en.html", pg.get_attribute("nav a[href^=teoria]", "href"))
        ok("inglese: Fick e correzione Queensland tradotti", "Fick check" in fick_en and "implied O₂ pulse" in fick_en and "Queensland measured" in b7_en, f"implied O₂ pulse {'implied O₂ pulse' in fick_en} · Queensland measured {'Queensland measured' in b7_en} · " + fick_en[-240:].replace("\n", " | "))
        pg.click(".langsel [data-lang=it]"); pg.wait_for_timeout(300)
        ok("lingue EN, ES, CA e ritorno in italiano", "Biomechanics" in en and "Banco biomecánico" in es and "Banc biomecànic" in ca and "Banco biomeccanico" in pg.inner_text("h1"), f"{en} | {es} | {ca}")
        ok("nessun errore JavaScript in tutta la prova", not errs, errs)
        pg.close()
    # teoria nelle quattro lingue
    base = URL.rsplit("/", 1)[0]
    for f, lg, h1 in [("teoria.html", "it", "Teoria e modello"), ("teoria-en.html", "en", "Theory and model"), ("teoria-es.html", "es", "Teoría y modelo"), ("teoria-ca.html", "ca", "Teoria i model")]:
        pg = b.new_page(viewport={"width": 390, "height": 844}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/" + f); pg.wait_for_timeout(500)
        ok(f"teoria {lg}: titolo, lingua, nessun errore, niente scorrimento orizzontale", pg.inner_text("h1") == h1 and pg.get_attribute("html", "lang") == lg and not errs and pg.evaluate("document.documentElement.scrollWidth") <= 390, f"{pg.inner_text('h1')} {pg.evaluate('document.documentElement.scrollWidth')}")
        pg.close()
    # laboratorio: albero delle ipotesi (lab/ipotesi.json), scheda del nodo, filtro per stato, indirizzo del nodo, telefono
    for vw in ({"width": 1280, "height": 900}, {"width": 390, "height": 844}):
        pg = b.new_page(viewport=vw); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("try { localStorage.setItem('bio-lang', 'it') } catch (e) {}")   # il browser di prova è in inglese: si parte dall'italiano
        pg.goto(base + "/lab.html#B2"); pg.wait_for_timeout(800)
        n0 = pg.locator("#tree .node").count(); h2 = pg.inner_text("#card h2")
        pg.click("#bar .chip.s-scartata"); pg.wait_for_timeout(200); n1 = pg.locator("#tree .node.scartata").count(); pg.click("#bar .chip.s-scartata")
        nsc = pg.locator("#scopi .sc").count(); pg.locator("#scopi .sc").nth(2).click(); pg.wait_for_timeout(200); nS3 = pg.locator("#tree .node").count(); pg.locator("#scopi .sc").nth(2).click()
        ok(f"laboratorio [{vw['width']}]: 7 scopi, filtro per scopo, scheda con 'Serve a' e 'Cosa la confuterebbe'", nsc == 7 and 0 < nS3 < n0 and "Serve a" in pg.inner_text("#card") and "Cosa la confuterebbe" in pg.inner_text("#card"), f"{nsc} scopi, {nS3} nodi con lo scopo 3")
        pg.locator("#tree .node", has_text="Fatica dai record").first.click(); pg.wait_for_timeout(200)
        ok(f"laboratorio [{vw['width']}]: albero, scheda dal link #B2, filtro, scelta di un nodo, niente errori né scorrimento orizzontale",
           n0 >= 10 and h2.startswith("Retta VO₂") and n1 == 0 and "Fatica dai record" in pg.inner_text("#card h2") and not errs and pg.evaluate("document.documentElement.scrollWidth") <= vw["width"],
           f"{n0} nodi, scheda '{h2[:30]}', scartate col filtro {n1}, {pg.evaluate('document.documentElement.scrollWidth')}")
        pg.click("#langs button[lang=en]"); pg.wait_for_timeout(500); h1en = pg.inner_text("h1"); c2en = pg.inner_text("#card h2")
        nbok = all(pg.request.get(base + f"/lab/informatica{s}.html").status == 200 for s in ("", "-en", "-es", "-ca"))
        pg.click("#langs button[lang=it]"); pg.wait_for_timeout(300)
        ok(f"laboratorio [{vw['width']}]: inglese (titolo e ipotesi tradotti) e quaderno informatico nelle 4 lingue", h1en.startswith("Lab:") and c2en.startswith("Fatigue") and nbok and not errs, f"{h1en[:30]} | {c2en[:30]} | quaderni {nbok}")
        pg.close()
    b.close()
print("\n".join(res)); print(f"\n{sum(r.startswith('OK') for r in res)} su {len(res)} controlli superati")
