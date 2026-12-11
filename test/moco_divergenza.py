"""Regola del pre-controllo di Moco contro la divergenza (11/12/2026, dopo R19): nelle prime iterazioni di Ipopt
(a) l'errore di ottimalità (inf_du) non deve salire oltre FATTORE_DU volte il suo minimo dall'iterazione 5 in poi;
(b) l'obiettivo non deve salire oltre FATTORE_OBJ volte il suo minimo (come la sorveglianza);
(c) se la barriera (lg(mu)) risale di SALTO_MU ordini di grandezza, l'obiettivo dopo il salto non deve superare 3 volte quello al salto
    (in PARK_a2, convergita, la barriera risale ma l'obiettivo resta fermo).
Provata sui registri (11/12): R19 e R17 (divergenti), R01 (P06_base, ristagno) → diverge; PARK_a2 (convergita), P06_b1 fase grossa (convergita) → ok.
R19 (P06_geometria_175): inf_du 109 → 2,3e4 e barriera −6,6 → −0,8 entro 60 iterazioni, mentre la violazione era scesa di oltre 10 volte.
Uso: python -I test/moco_divergenza.py <registro di Ipopt> [n_iterazioni]  (prova la regola su un registro)"""
import re, sys
RX = re.compile(r"^\s*(\d+)r?\s+([-+]?\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+(\d\.\d+e[-+]\d+)\s+([-+]?\d+\.\d)\s")
FATTORE_DU, FATTORE_OBJ, SALTO_MU, DA = 20.0, 10.0, 3.0, 5
def righe_ipopt(f, n=None):
    """righe di iterazione di Ipopt (iter, obiettivo, inf_pr, inf_du, lg_mu) dell'ULTIMO solve del registro (il pre-controllo ne fa due:
    0 iterazioni, poi la prova breve), al massimo fino all'iterazione n"""
    blocchi = []
    for l in open(f, encoding="utf-8", errors="ignore"):
        m = RX.match(l)
        if m:
            it = int(m.group(1))
            if it == 0 or not blocchi: blocchi.append([])
            blocchi[-1].append((it, float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))))
    r = blocchi[-1] if blocchi else []
    return [x for x in r if n is None or x[0] <= n]
def diverge(righe):
    """(diverge?, spiegazione)"""
    r = [x for x in righe if x[0] >= DA]
    if len(r) < 5: return False, "troppe poche iterazioni per giudicare"
    i_du = min(range(len(r)), key=lambda i: r[i][3]); du_min = r[i_du][3]; du_dopo = max(x[3] for x in r[i_du:])
    i_ob = min(range(len(r)), key=lambda i: r[i][1]); ob_min = r[i_ob][1]; ob_dopo = max(x[1] for x in r[i_ob:])
    mu = [x[4] for x in r]; j = min(range(len(mu)), key=lambda i: mu[i]); k = next((i for i in range(j, len(mu)) if mu[i] - mu[j] >= SALTO_MU), None)
    salto_cattivo = k is not None and max(x[1] for x in r[k:]) > 3 * abs(r[k][1])
    a, b = du_dopo > FATTORE_DU * du_min, ob_min > 0 and ob_dopo > FATTORE_OBJ * ob_min
    msg = (f"errore di ottimalità ×{du_dopo / du_min:.3g} sul minimo ({du_min:.3g} → {du_dopo:.3g}); obiettivo ×{ob_dopo / ob_min:.3g} sul minimo; "
           f"barriera {'risalita di ' + format(mu[k] - mu[j], '.1f') + ' ordini' + (' con obiettivo in salita' if salto_cattivo else ' (obiettivo fermo)') if k is not None else 'senza salti'}")
    return a or b or salto_cattivo, msg
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rr = righe_ipopt(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60); d, m = diverge(rr)
    print(f"{'DIVERGE' if d else 'ok'} · {len(rr)} iterazioni · {m}")
