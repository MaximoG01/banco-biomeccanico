"""Studio Moco — server locale della pagina per impostare, controllare e lanciare le sperimentazioni Moco (Jean, 6/12/2026).
Solo libreria standard di Python. Ascolta SOLO su 127.0.0.1 (il PC stesso), porta 8770.
Moco gira con il Python dell'ambiente conda "opensim" (test/moco_studio.py); un Moco alla volta (coda); il PC resta sveglio mentre gira.
Uso: python moco/studio_server.py   (oppure l'icona "Studio Moco" sul desktop)"""
import os, sys, json, re, time, threading, subprocess, webbrowser, ctypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESP = os.path.join(ROOT, "moco", "esperimenti"); RIS = os.path.join(ROOT, "dati", "moco", "studio")
PY_OPENSIM = os.environ.get("PY_OPENSIM", r"C:\Users\Massimo.Giacon\miniforge3\envs\opensim\python.exe")
MOTORE = os.path.join(ROOT, "test", "moco_studio.py"); PORTA = 8770
NOME_OK = re.compile(r"^[A-Za-z0-9_\-]{1,60}$")
CODA, PROC, LOCK = [], {}, threading.Lock()            # coda dei lanci; processi attivi {nome: (comando, Popen)}

def cartella(nome): d = os.path.join(RIS, nome); os.makedirs(d, exist_ok=True); return d
def leggi_json(p, dflt=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return dflt
def iterazioni(log):
    """righe di iterazione di Ipopt nel registro: [iterazione, obiettivo, violazione dei vincoli]"""
    RX = re.compile(r"^\s*(\d+)r?\s+([-+]?\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+([-+]?\d+\.\d)\s")
    out = []
    try:
        for l in open(log, encoding="utf-8", errors="ignore"):
            m_ = RX.match(l)
            if m_: out.append([int(m_.group(1)), float(m_.group(2)), float(m_.group(3))])
    except FileNotFoundError: pass
    return out
def vivo(pid):
    """il processo esiste ancora? (Windows: OpenProcess + GetExitCodeProcess = 259 se attivo)"""
    try:
        k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, int(pid))
        if not h: return False
        c = ctypes.c_ulong(); k.GetExitCodeProcess(h, ctypes.byref(c)); k.CloseHandle(h); return c.value == 259
    except Exception: return False
def in_corso(nome):
    """comando in corso per l'esperimento: lanciato da questo server, oppure da fuori (file in_corso.json scritto dal motore)"""
    with LOCK: att = PROC.get(nome)
    if att and att[1].poll() is None: return att[0]
    f = leggi_json(os.path.join(RIS, nome, "in_corso.json"))
    return f["comando"] if f and vivo(f.get("pid", 0)) else None
def coda_di_testo(log, n=40):
    try: return "".join(open(log, encoding="utf-8", errors="ignore").readlines()[-n:])
    except FileNotFoundError: return ""
def valida(e):
    """controlla i campi dell'esperimento; restituisce l'elenco dei problemi (vuoto = va bene)"""
    p = []
    if not NOME_OK.match(str(e.get("nome", ""))): p.append("nome: solo lettere, numeri, _ e - (al massimo 60)")
    if e.get("tipo", "validazione") not in ("validazione", "diagnosi", "assetto", "cadenza_potenza", "criterio", "serie"): p.append("tipo sconosciuto")
    if not re.match(r"^P(0[1-9]|1[0-6])$", str(e.get("ciclista", ""))): p.append("ciclista: P01–P16 (i 16 di Clancy)")
    fasi = e.get("fasi", [])
    if not fasi: p.append("servono le fasi")
    for f in fasi:
        if f.get("tipo") not in ("inseguimento", "predittivo"): p.append(f"fase {f.get('nome')}: tipo inseguimento o predittivo")
        if not (5 <= int(f.get("intervalli", 0)) <= 200): p.append(f"fase {f.get('nome')}: intervalli tra 5 e 200")
        if not (0 <= int(f.get("iterazioni_max", -1)) <= 5000): p.append(f"fase {f.get('nome')}: iterazioni tra 0 e 5000")
    return p

def sveglio(on):
    """chiede a Windows di non andare in standby mentre Moco gira (lo schermo può spegnersi)"""
    try: ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
    except Exception: pass
def esegui(nome, comando):
    """lancia test/moco_studio.py <comando> per l'esperimento; registro in dati/moco/studio/<nome>/<comando>.log"""
    d = cartella(nome); log = open(os.path.join(d, f"{comando}.log"), "w", encoding="utf-8")
    mot = (leggi_json(os.path.join(ESP, nome + ".json"), {}) or {}).get("motore") or ""             # motore dell'esperimento (8/12: Park usa test/moco_park.py)
    mot = os.path.join(ROOT, *mot.split("/")) if re.match(r"^test/moco_[a-z_]+\.py$", mot) else MOTORE
    pr = subprocess.Popen([PY_OPENSIM, mot, comando, os.path.join(ESP, nome + ".json")], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    with LOCK: PROC[nome] = (comando, pr)
    return pr
def corridore():
    """un Moco alla volta: prende il primo della coda e lo esegue fino alla fine"""
    while True:
        nome = None
        with LOCK:
            if CODA and not any(c == "lancia" and p.poll() is None for c, p in PROC.values()): nome = CODA.pop(0)
        if nome:
            sveglio(True); stop = os.path.join(cartella(nome), "STOP")
            if os.path.exists(stop): os.remove(stop)
            esegui(nome, "lancia").wait(); sveglio(False)
        time.sleep(2)

def calcoli_sul_pc():
    """processi Python di Moco in esecuzione sul PC (motore, sorveglianza, script a mano), con l'esperimento e da quanto girano"""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'moco_|opensim' -and $_.CommandLine -notmatch 'studio_server' } | "
          "ForEach-Object { [pscustomobject]@{pid=$_.ProcessId; cmd=$_.CommandLine; inizio=$_.CreationDate.ToString('yyyy-MM-dd HH:mm')} } | ConvertTo-Json -Compress")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        d = json.loads(r.stdout) if r.stdout.strip() else []
    except Exception as ex: return {"errore": str(ex), "calcoli": []}
    d = d if isinstance(d, list) else [d]; out = []
    for x in d:
        c = x.get("cmd", ""); m_ = re.search(r"moco_studio\.py\s+(\w+)\s+\S*?([A-Za-z0-9_\-]+)\.json", c)
        ruolo = ("sorveglianza" if "moco_guardiano" in c else "visualizzatore 3D" if "moco_vedi" in c else "diagnosi delle equazioni" if "moco_residui" in c
                 else ("Moco (" + m_.group(1) + ")" if m_ else "script Moco a mano"))
        out.append({"pid": x.get("pid"), "ruolo": ruolo, "esperimento": m_.group(2) if m_ else "", "inizio": x.get("inizio"),
                    "dallo_studio": any(p.pid == x.get("pid") for _, p in PROC.values()), "comando": c[-160:]})
    with LOCK: coda = list(CODA)
    return {"calcoli": out, "coda": coda, "moco_attivi": sum(1 for o in out if o["ruolo"].startswith("Moco (lancia") or o["ruolo"].startswith("Moco (inverso") or o["ruolo"].startswith("Moco (controlla") or o["ruolo"] == "script Moco a mano")}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def manda(self, obj, code=200, tipo="application/json"):
        b = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", tipo + "; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def corpo(self):
        n = int(self.headers.get("Content-Length", 0)); return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
    def nome(self, q):
        n = (q.get("nome") or [""])[0]
        if not NOME_OK.match(n): raise ValueError("nome non valido")
        return n
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path in ("/", "/studio.html"):
                return self.manda(open(os.path.join(ROOT, "moco", "studio.html"), "rb").read(), tipo="text/html")
            if u.path == "/api/esperimenti":
                out = []
                for f in sorted(os.listdir(ESP)):
                    if not f.endswith(".json"): continue
                    e = leggi_json(os.path.join(ESP, f), {}); n = f[:-5]; st = leggi_json(os.path.join(RIS, n, "stato.json"), {})
                    with LOCK: att = PROC.get(n); in_coda = n in CODA
                    out.append({"nome": n, "tipo": e.get("tipo", "validazione"), "ciclista": e.get("ciclista"), "descrizione": e.get("descrizione", ""),
                                "controllato": bool(st.get("controlli")), "fasi_fatte": [k for k, v in st.get("fasi", {}).items() if v.get("fatta")],
                                "in_corso": in_corso(n), "in_coda": in_coda, "esito": st.get("esito")})
                return self.manda(out)
            if u.path == "/api/macchina":                                   # quadro di comando: TUTTI i calcoli Moco sul PC, anche lanciati fuori dallo Studio (lezione 7–8/12)
                return self.manda(calcoli_sul_pc())
            if u.path == "/api/registro":                                   # registro di laboratorio (moco/registro.json)
                return self.manda(leggi_json(os.path.join(ROOT, "moco", "registro.json"), {"prove": []}))
            if u.path == "/manuale":                                        # manuale operativo (moco/MANUALE.md), testo
                return self.manda(open(os.path.join(ROOT, "moco", "MANUALE.md"), "rb").read(), tipo="text/plain")
            if u.path == "/api/esperimento":
                return self.manda(leggi_json(os.path.join(ESP, self.nome(q) + ".json"), {}))
            if u.path == "/api/stato":
                n = self.nome(q); d = os.path.join(RIS, n); st = leggi_json(os.path.join(d, "stato.json"), {})
                with LOCK: att = PROC.get(n); pos = CODA.index(n) + 1 if n in CODA else 0
                corre = in_corso(n)
                log = os.path.join(d, ("controllo_tempo" if corre == "controlla" else "lancia") + ".log")   # iterazioni: della prova breve o del lancio
                return self.manda({"stato": st, "in_corso": corre, "posizione_in_coda": pos, "iterazioni": iterazioni(log)[-600:],
                                   "registro": coda_di_testo(log), "registro_controlli": coda_di_testo(os.path.join(d, "controlla.log"), 30),
                                   "stop_chiesto": os.path.exists(os.path.join(d, "STOP"))})
            return self.manda({"errore": "non trovato"}, 404)
        except Exception as ex: return self.manda({"errore": str(ex)}, 400)
    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path == "/api/esperimento":
                e = self.corpo(); prob = valida(e)
                if prob: return self.manda({"errore": "; ".join(prob)}, 400)
                json.dump(e, open(os.path.join(ESP, e["nome"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                return self.manda({"ok": True})
            n = self.nome(q)
            with LOCK: att = PROC.get(n)
            occupato = in_corso(n) is not None
            if u.path == "/api/controlla":
                if occupato: return self.manda({"errore": "sta già girando"}, 409)
                esegui(n, "controlla"); return self.manda({"ok": True})
            if u.path == "/api/lancia":
                sc = leggi_json(os.path.join(ESP, n + ".json"), {}).get("scheda") or {}   # regola di Jean (6/12, SPECS §4): scheda completa prima di ogni lancio
                manca = [k for k in ("nodo", "obiettivo", "confutazione", "input_dati") if not str(sc.get(k, "")).strip()]
                if not [r for r in sc.get("riferimenti", []) if str(r.get("doi", "")).strip()]: manca.append("riferimenti con DOI")
                if manca: return self.manda({"errore": "scheda del test incompleta: manca " + ", ".join(manca)}, 409)
                st = leggi_json(os.path.join(RIS, n, "stato.json"), {}); c = st.get("controlli") or {}
                if not c: return self.manda({"errore": "prima fai Controlla"}, 409)
                if c.get("bloccanti"): return self.manda({"errore": "controlli non superati: " + "; ".join(c["bloccanti"])}, 409)
                import hashlib
                imp = hashlib.sha1(json.dumps(leggi_json(os.path.join(ESP, n + ".json"), {}), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
                if c.get("impronta") != imp: return self.manda({"errore": "l'esperimento è cambiato dopo i controlli: rifai Controlla"}, 409)
                with LOCK:
                    if n not in CODA and not occupato: CODA.append(n)
                return self.manda({"ok": True})
            if u.path == "/api/ferma":
                with LOCK:
                    if n in CODA: CODA.remove(n)
                open(os.path.join(cartella(n), "STOP"), "w").close()
                if (q.get("subito") or ["0"])[0] == "1" and occupato:     # chiude il processo e i suoi figli (anche se lanciato da fuori)
                    pid = att[1].pid if att and att[1].poll() is None else (leggi_json(os.path.join(RIS, n, "in_corso.json"), {}) or {}).get("pid")
                    if pid: subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
                return self.manda({"ok": True})
            return self.manda({"errore": "non trovato"}, 404)
        except Exception as ex: return self.manda({"errore": str(ex)}, 400)

if __name__ == "__main__":
    os.makedirs(ESP, exist_ok=True); os.makedirs(RIS, exist_ok=True)
    url = f"http://127.0.0.1:{PORTA}/"
    import socket
    with socket.socket() as so:                                   # già aperto? (su Windows due server potrebbero prendere la stessa porta)
        if so.connect_ex(("127.0.0.1", PORTA)) == 0:
            print("Studio Moco è già aperto: apro solo la pagina."); webbrowser.open(url); sys.exit(0)
    ThreadingHTTPServer.allow_reuse_address = False
    threading.Thread(target=corridore, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PORTA), H)
    print("Studio Moco su", url, "(chiudere questa finestra per spegnerlo)", flush=True)
    if "--senza-browser" not in sys.argv: webbrowser.open(url)
    srv.serve_forever()
