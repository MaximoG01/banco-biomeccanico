# Avvio del binario Park (punto 3), per una sessione nuova — 18/12/2026

Jean (18/12): "inizia nuova sessione per punto 3". In una sessione nuova di Claude Code scrivere:
**"leggi moco/PARK_AVVIO.md e parti"**

## Scopo
Bike fit predittivo: corpo + bici → angoli, carichi, lavoro dei gruppi muscolari, confronto tra assetti (OBIETTIVI.md).
Il bike fit attuale della pagina NON è validato: `test/bikefit_standard.py` (18/12) mostra che la sella cambia di 15–20 mm secondo la
partenza della ricerca e che la pedivella cambia nel 93% dei casi.

## Cosa c'è già
- Modello tipo Park 2022 (piano): `test/moco_park.py`, esperimenti `moco/esperimenti/PARK_a … PARK_f_*.json`, confronti
  `test/moco-park-confronto-*.json` (`test/moco_park_confronto.py`). Converge in circa 15 minuti (OBIETTIVI.md).
- Dati per validare le differenze tra assetti: `test/queensland_*.py` (+ json). Valencia e lunghezza della pedivella: da cercare
  in letteratura con gli strumenti da terminale indicati in CLAUDE.md.
- Lezioni Moco (CLAUDE.md, 17/12): partenza calda = Ipopt bound_push/bound_frac 1e-10 + mu monotona 1e-7 (voce `ipopt` del file
  dell'esperimento); lanci lunghi con `test/moco_lancio_lungo.py <file> completo` e l'Utilità di pianificazione.

## Passi (ordine concordato)
1. Park scalato dal corpo (altezza, cavallo, massa) → stessa convergenza del Park di base.
2. Profilo di forza ai pedali tipico (media Park scalata sulla potenza).
3. Validazione delle DIFFERENZE tra assetti (sella su/giù, arretramento, pedivella) contro Queensland, Valencia e la letteratura sulla pedivella.
4. Griglia di simulazioni a catena (ognuna parte dalla vicina).
5. Surrogato liscio (polinomio o processo gaussiano, non random forest) nella pagina, al posto della ricerca attuale.

## Regole
- Prima azione della sessione: leggere `test/moco_park.py`, le voci PARK di `moco/registro.json` e questo file. Poi PROPORRE a Jean
  l'esperimento del passo 1 (che cosa cambia, criterio di successo, tempo), senza lanciarlo prima del suo sì.
- Prove a un fattore, copiando il file della base; ogni prova subito nel registro; nodo del laboratorio e traduzioni a ogni esperimento.
- Risparmio token: calcoli lunghi con l'Utilità di pianificazione; sottoagenti economici solo per compiti separati e ben definiti.
