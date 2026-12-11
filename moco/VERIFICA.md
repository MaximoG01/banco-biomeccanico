# Fase 0: stato di verifica del modello predittivo di P06

8/12/2026. Schema di Hicks et al. 2015 (J Biomech Eng, doi 10.1115/1.4029304):
- **verifica** = le equazioni sono risolte correttamente;
- **validazione** = il modello assomiglia alla realtà misurata.

Stati: **verificato** (prova fatta, numero sotto) · **in parte** · **non verificato** · **anomalia aperta** (da decidere con Jean).

| # | Pezzo | Da dove viene | Prova fatta | Risultato | Stato |
|---|---|---|---|---|---|
| 1 | Dati di P06 (movimento, pedali) | Clancy 2023 (zip pubblici) | pedali su un cerchio; potenza ai pedali | raggio 177 mm, scarto 2–3,5 mm; 137,9 W ai pedali, contro 216 W nella tabella di Clancy (in tutti i 16 i pedali danno circa il 70% della tabella) | verificato · **anomalia aperta** (la tabella) |
| 2 | Modello muscolare (40 muscoli per gamba, 23 tendini elastici, soleo allungato, curva ×1,5) | copia dello script J2 di Clancy | MocoInverse rifatto | costo +0,0004%, attivazioni r 0,999 | verificato |
| 3 | Impostazioni del risolutore | script di Clancy | confronto riga per riga (7/12) | peso dei tendini era 1e-6 contro 1e-5 di Clancy: **corretto** | verificato |
| 4 | Pedivella (aggiunta da noi) | posizioni dei pedali misurate | cerchio, fase, centri | pedali a 178°, centri destro e sinistro a 3,9 mm | verificato |
| 5 | Freno e volano | energia per giro misurata | potenza e velocità | freno 14,84 N·m = 137,9 W; volano pesante (10 kg·m²) perché la velocità misurata non segue la coppia (r 0,14) | in parte (ipotesi dichiarata) |
| 6 | Aggancio piede–pedale (punto, piede libero di ruotare) | perno misurato nel sistema del calcagno | marker delle teste metatarsali | perno 19–23 mm dietro le teste (marker) contro 30–31 mm (modello): circa 1 cm di differenza; le cinghie (~1 N·m) non sono nel modello | in parte |
| 7 | Movimento coerente con la pedivella (comando "chiudi") | movimento misurato con piccole correzioni | piede sul pedale | da 9,2 mm (mediana; max 23,9) a 0,0 mm; angoli cambiati in mediana di meno di 1,5° (max 4,6°) | verificato (geometria) · **mai usato in un predittivo** |
| 8 | Bacino (movimento misurato imposto; sella = forza del vincolo) | Clancy + nostra scelta | prova breve, 60 iterazioni | pedali 333/334 N; sella 428/423 N; sella lungo il giro r 0,975 | in parte (solo prova breve) |
| 9 | Riferimento da inseguire (6 armonici) | movimento misurato | scarto dal misurato | 0,3–1,1° | verificato |
| 10 | Criterio J2 (sforzo + ginocchio) | Clancy | è la domanda della validazione | — | da validare (V1–V3) |
| 11 | **Predittivo (inseguimento) completo** | tutto il resto | 10 prove (registro R01–R10) | **non converge**: violazione ferma a 0,1–0,3 nell'equilibrio delle forze | **non verificato** |
| 12 | Strumenti (sorveglianza, controlli, residui, vista 3D) | nostri | prove su registri veri e dal vivo | sorveglianza ferma i ristagni (R04, R05); residui = Ipopt (0,271) | verificato |

## Anomalie e domande aperte (da decidere insieme)

- **A. Tensore della fascia lata:** nelle nostre soluzioni la fibra arriva a 0,21 della lunghezza ottimale, vicino al minimo del modello (0,2). Anche con il tendine a riposo, quindi viene dalla geometria (anca flessa). Va controllato se succede anche nell'inverso di Clancy, che ha convergito. È un controllo senza lanciare Moco, circa 10 minuti.
- **B. Asimmetria dei piedi:** il pedale sinistro sta 37 mm verso l'interno del piede, il destro 14 mm verso l'esterno. Può essere vero (P06 teneva i piedi così) o un errore di marker. Un controllo sui marker, senza Moco.
- **C. Tabella di Clancy:** 216 W contro 138 W dai pedali. Va scritto agli autori? Era già in programma una relazione per Gatti e Clancy.
- **D. Tetto delle forze del vincolo:** Moco limita i moltiplicatori a ±1000 N. Per P06 a 138 W basta (al massimo circa 400 N), per gli sprint no.
- **E. Le riserve della rotazione dell'anca** (forza ottimale 10, come Clancy) in alcune soluzioni arrivano a circa 10 N·m.

## Prossimo passo proposto (Fase 1)

Il problema più piccolo che deve convergere, come Park 2022:
- modello di Clancy solo nel piano (adduzione e rotazione dell'anca bloccate);
- bacino fermo nella posizione media;
- tendini rigidi;
- 20 intervalli;
- riferimento coerente con la pedivella.

La scheda della prova si presenta a Jean prima del lancio.
