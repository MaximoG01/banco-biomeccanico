# Sorveglianza del registro di Ipopt durante una fase di Moco (Jean, 7/12: "rendere intelligente il processo").
# Gira in un PROCESSO separato: il 7/12 la versione dentro il motore (thread di Python) non è mai intervenuta, perché durante
# st.solve() Moco tiene bloccato Python (GIL) e il thread non riceve mai il turno; provata solo rigiocando registri, non dal vivo.
# Regole su numeri del registro, nate dai fallimenti visti (P02 1/12 e 3/12, +20 3–5/12, P06_base 6/12 e 7/12): se una scatta,
# cancella il file delete_this_to_stop_optimization… di Moco, che si ferma dopo l'iterazione in corso e restituisce la soluzione
# raggiunta, e scrive l'esito in un JSON. Solo numeri: non tocca il modello.
# Uso: python moco_guardiano.py <registro> <posizione_iniziale> <prima.json> <esito.json> <pid_motore> [iterazioni_ristagno]
import ctypes, glob, json, os, re, sys, time

REGOLE = {"ristagno": "violazione dei vincoli che non scende sotto la metà in {n} iterazioni (stessa situazione del 6/12, iterazioni 50–110)",
          "barriera": "la barriera di Ipopt (lg mu) risale di almeno 3 ordini di grandezza: dopo un salto così Moco ha speso ogni volta centinaia di iterazioni per rientrare (6/12, 7/12, 3/12, 4/12)",
          "divergenza": "costo oltre 10 volte il minimo visto con violazione sopra 1: la soluzione si sta allontanando (P02 3/12: costo fino a 190.000)"}
RX = re.compile(r"^\s*(\d+)r?\s+([-+]?\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+([-+]?\d+\.\d)\s")   # iter, obiettivo, inf_pr, inf_du, lg(mu)


def regola(righe, n_rist):
    """righe = [(iterazione, obiettivo, violazione, lg_mu)]; restituisce il nome della regola che scatta o None"""
    if len(righe) < 31: return None
    it, ob, pr_, mu = righe[-1]; r = None
    if len(righe) > n_rist and pr_ > 1e-2 and min(x[2] for x in righe[-n_rist:]) > 0.5 * righe[-n_rist - 1][2]: r = "ristagno"
    mu_rif = sorted(x[3] for x in righe[-23:-3])[10]                       # mediana delle 20 prima delle ultime 3 (un minimo isolato dava un falso allarme)
    if all(x[3] - mu_rif >= 3 and x[2] > 1e-2 for x in righe[-3:]): r = "barriera"   # salto che DURA 3 iterazioni (7/12: salti di 1 sola iterazione a 28 e 32, poi
                                                                            # rientro e violazione 0,2 a 50 → falso allarme; la notte del 7/12 il salto è durato 170 iterazioni)
    if ob > 10 * min(x[1] for x in righe) and pr_ > 1: r = "divergenza"
    return r


def vivo(pid):
    """il motore è ancora in esecuzione? (Windows: os.kill(pid, 0) lo chiuderebbe, quindi si usa l'API)"""
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x00100000 | 0x1000, False, pid)   # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
    if not h: return False
    try: return k.WaitForSingleObject(h, 0) == 0x102                         # WAIT_TIMEOUT = ancora vivo
    finally: k.CloseHandle(h)


def main(log, pos, prima_f, esito_f, pid, n_rist=60, attive=("ristagno", "barriera", "divergenza")):
    prima = set(json.load(open(prima_f))); righe = []; notate = set()   # 8/12: le regole non attive si annotano soltanto
    while vivo(pid):
        time.sleep(20)
        try:
            with open(log, encoding="utf-8", errors="ignore") as fh: fh.seek(pos); testo = fh.read(); pos = fh.tell()
        except OSError: continue
        for l in testo.splitlines():
            m = RX.match(l)
            if m: righe.append((int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(5))))
        r = regola(righe, n_rist)
        if r and r not in attive:                                           # solo nota (es. barriera in b1: Ipopt la rialza anche per uscire da un punto lento)
            k = (r, righe[-1][0] // 20)
            if k not in notate:
                notate.add(k); print(f"SORVEGLIANZA (solo nota, regola non attiva): '{r}' all'iterazione {righe[-1][0]} (violazione {righe[-1][2]:.3g})", flush=True)
            r = None
        if r:
            it, ob, pr_, _ = righe[-1]
            fermati = [f for f in set(glob.glob("delete_this_to_stop_optimization*.txt")) - prima]
            for f in fermati:
                try: os.remove(f)
                except OSError: pass
            json.dump({"regola": r, "iterazione": it, "violazione": pr_, "obiettivo": ob, "spiegazione": REGOLE[r].format(n=n_rist),
                       "file_di_arresto_cancellati": len(fermati), "ora": time.strftime("%Y-%m-%d %H:%M")}, open(esito_f, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"SORVEGLIANZA: regola '{r}' all'iterazione {it} (violazione {pr_:.3g}, costo {ob:.4g}): fermo Moco dopo l'iterazione in corso", flush=True)
            return


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), a[3], a[4], int(a[5]), int(a[6]) if len(a) > 6 else 60, tuple(a[7].split(",")) if len(a) > 7 else ("ristagno", "barriera", "divergenza"))
