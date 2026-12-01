"""Teoria e modello (4 lingue): pagina corta sul modello attuale (riscritta il 2/12/2026 su richiesta di Jean: la vecchia era prolissa e
descriveva il modello a 8 gruppi). Tiene intestazione, stile e barra delle lingue di ogni file teoria*.html e sostituisce il contenuto
dal titolo in giù. I numeri vengono da CLAUDE.md e dagli script in test/ (citati nel testo).
Uso: python -I test/teoria_build.py <cartella del progetto>"""
import sys, os, re
root = sys.argv[1]

REFS = [  # (id, testo) — una sola lista per tutte le lingue
    ("clancy", "Clancy CE, Gatti AA, Ong CF, Maly MR, Delp SL. Muscle-driven simulations and experimental data of cycling. <i>Scientific Reports</i> 13 (2023). doi:10.1038/s41598-023-47945-5 · dati: <a href=\"https://simtk.org/projects/cycling_sim\">simtk.org/projects/cycling_sim</a>"),
    ("delp", "Delp SL et al. OpenSim: open-source software to create and analyze dynamic simulations of movement. <i>IEEE Trans Biomed Eng</i> 54 (2007) 1940–1950."),
    ("dembia", "Dembia CL et al. OpenSim Moco: musculoskeletal optimal control. <i>PLoS Comput Biol</i> 16 (2020) e1008493."),
    ("degroote", "De Groote F, Kinney AL, Rao AV, Fregly BJ. Evaluation of direct collocation optimal control problem formulations for solving the muscle redundancy problem. <i>Ann Biomed Eng</i> 44 (2016) 2922–2936."),
    ("lai", "Lai AKM, Arnold AS, Wakeling JM. Why are antagonist muscles co-activated in my simulation? A musculoskeletal model for analysing human locomotor tasks. <i>Ann Biomed Eng</i> 45 (2017) 2762–2774."),
    ("winter", "Winter DA. <i>Biomechanics and Motor Control of Human Movement</i>. Wiley, 4ª ed. (2009)."),
    ("hill", "Hill AV. The heat of shortening and the dynamic constants of muscle. <i>Proc R Soc Lond B</i> 126 (1938) 136–195."),
    ("coyle88", "Coyle EF et al. Determinants of endurance in well-trained cyclists. <i>J Appl Physiol</i> 64 (1988) 2622–2630."),
    ("coyle92", "Coyle EF, Sidossis LS, Horowitz JF, Beltz JD. Cycling efficiency is related to the percentage of type I muscle fibers. <i>Med Sci Sports Exerc</i> 24 (1992) 782–788."),
    ("holloszy", "Holloszy JO, Coyle EF. Adaptations of skeletal muscle to endurance exercise and their metabolic consequences. <i>J Appl Physiol</i> 56 (1984) 831–838."),
    ("andersen", "Andersen P, Saltin B. Maximal perfusion of skeletal muscle in man. <i>J Physiol</i> 366 (1985) 233–249."),
    ("lucia", "Lucía A, Hoyos J, Chicharro JL. Physiology of professional road cycling. <i>Sports Med</i> 31 (2001) 325–337."),
    ("johnson", "Johnson MA, Polgar J, Weightman D, Appleton D. Data on the distribution of fibre types in thirty-six human muscles. <i>J Neurol Sci</i> 18 (1973) 111–129."),
    ("martin97", "Martin JC, Wagner BM, Coyle EF. Inertial-load method determines maximal cycling power in a single exercise bout. <i>Med Sci Sports Exerc</i> 29 (1997) 1505–1512."),
    ("martin01", "Martin JC, Spirduso WW. Determinants of maximal cycling power: crank length, pedaling rate and pedal speed. <i>Eur J Appl Physiol</i> 84 (2001) 413–418."),
    ("dorel", "Dorel S et al. Torque and power-velocity relationships in cycling: relevance to track sprint performance in world-class cyclists. <i>Int J Sports Med</i> 26 (2005) 739–746."),
    ("gardner", "Gardner AS et al. Maximal torque- and power-pedaling rate relationships for elite sprint cyclists in laboratory and field tests. <i>Eur J Appl Physiol</i> 101 (2007) 287–292."),
    ("puchowicz", "Puchowicz MJ, Baker J, Clarke DC. Development and field validation of an omni-domain power-duration model. <i>J Sports Sci</i> 38 (2020) 801–813."),
    ("gc", "GoldenCheetah OpenData Project, <a href=\"https://osf.io/6hfpz\">osf.io/6hfpz</a> (dati anonimi di atleti)."),
    ("acsm", "American College of Sports Medicine. <i>ACSM's Guidelines for Exercise Testing and Prescription</i>, 11ª ed. Wolters Kluwer (2021)."),
    ("coggan", "Allen H, Coggan AR, McGregor S. <i>Training and Racing with a Power Meter</i>, 3ª ed. VeloPress (2019)."),
    ("dowhy", "Sharma A, Kiciman E. DoWhy: an end-to-end library for causal inference. arXiv:2011.04216 (2020)."),
    ("ferrer", "Ferrer-Roca V et al. Acute effects of small changes in crank length on gross efficiency and pedalling technique during submaximal cycling. <i>J Sports Sci</i> (2017)."),
    ("geo", "Geometrie dei telai pubblicate dai costruttori (canyon.com, modelli 2027, lette il 2/12/2026): aero, endurance, MTB hardtail, taglie S/M/L."),
]
N = {k: i + 1 for i, (k, _) in enumerate(REFS)}
def r(*ks): return "".join(f'<sup><a href="#r{N[k]}">[{N[k]}]</a></sup>' for k in ks)

C = {}
C["it"] = dict(
lede="Come il simulatore passa dal tuo corpo e dalla tua bici alla soglia, ai muscoli lungo il giro e al bike fit; che cosa è verificato su dati reali e che cosa è ancora una stima. I numeri vengono dagli script nella cartella <code>test/</code> del repository.",
kpis=[("16 ciclisti", "simulazioni OpenSim/Moco di Clancy 2023, copiate: 40 muscoli per gamba"), ("r 0,99", "forma della potenza al pedale, grado per grado, su un ciclista mai visto (errore 11%)"),
      ("1,9 punti", "errore sulle quote di lavoro dei muscoli su un ciclista mai visto (vecchio modello: 9,9)"), ("5 su 5", "profili pubblicati con la soglia del modello nel range atteso")],
toc=["Cosa fa", "Biomeccanica", "Fisiologia", "Curva di potenza e allenamento", "Bike fit", "Sicuro, stimato, da fare", "Bibliografia"],
s1t="1 · Cosa fa la pagina",
s1=f"""<div class="flow"><div><b>Corpo e bici</b><span>misure, tipo e taglia della bici o le tue misure</span></div><div><b>Angoli</b><span>anca, ginocchio e caviglia lungo il giro</span></div>
<div><b>Muscoli</b><span>copiati da OpenSim: potenza e attivazione grado per grado</span></div><div><b>Soglia</b><span>VO₂max, efficienza e frazione sostenibile</span></div><div><b>Bike fit</b><span>limiti di sicurezza e assetto consigliato</span></div></div>
<p>Scrivi le misure del corpo e della bici e, se li hai, i tuoi watt (FTP, migliori 20 minuti, sprint) o i file FIT/CSV. La pagina calcola la soglia in W/kg, lo sprint, la curva di potenza da 1 secondo a 60 minuti, il lavoro dei muscoli lungo il giro e un assetto consigliato. Tutti i calcoli restano nel browser: nessun dato viene inviato o conservato.</p>""",
s2t="2 · Biomeccanica",
s2=f"""<h3>Dalla bici agli angoli</h3>
<p>Dalle misure della bici (altezza e arretramento della sella, pedivella, stack e reach, attacco, manubrio) la pagina ricava la posizione di anca, ginocchio e piede a ogni grado della pedivella. Il piede segue l'inclinazione misurata sui 16 ciclisti di Clancy{r('clancy')} (suola 27° punta in giù, ±21° lungo il giro); il busto è l'inclinazione con cui le spalle arrivano alle mani, con le proporzioni dei segmenti di Winter{r('winter')}. Verifica sui 16 ciclisti con le loro misure: ginocchio entro circa 5° da OpenSim. L'inclinazione del bacino invece è individuale (±13°) e non si ricava dalla bici: la pagina usa la media.</p>
<h3>Muscoli copiati da OpenSim</h3>
<p>I muscoli non sono più un modello scritto a mano. La base sono le simulazioni di Clancy et al.{r('clancy')}: 16 ciclisti misurati in laboratorio (movimento e forze ai pedali), modello muscolo-scheletrico con 40 muscoli per gamba{r('delp', 'lai')}, ripartizione tra i muscoli calcolata con Moco{r('dembia', 'degroote')} (minimo sforzo più una piccola penalità sulla compressione del ginocchio). Per ognuno dei 16 e ogni 5° di pedivella la pagina conserva la potenza e l'attivazione di ogni muscolo, gli angoli e i momenti articolari. Il calcolo è stato rifatto in Python con OpenSim 4.6 e dà lo stesso risultato di Clancy (P06: costo +0,01%, attivazioni r 0,999).</p>
<div class="eq">potenza al pedale(θ) = Σ muscoli forza · velocità di accorciamento(θ) + scambio di energia della gamba(θ)</div>
<p><b>Verifica:</b> in media sul giro la somma dei muscoli torna con la potenza misurata al pedale entro 2 W in 10 ciclisti su 16 (massimo 6 W). Lasciando fuori un ciclista alla volta, la potenza al pedale prevista grado per grado ha forma r 0,99 ed errore 11%.</p>
<h3>Al tuo carico</h3>
<p>Per ogni muscolo e ogni grado la potenza è una retta sulla coppia per gamba, stimata sui 16. I 16 pedalavano da 0,6 a 10,4 N·m per gamba (42–182 W in due gambe): alla soglia di un ciclista allenato si è oltre, e la parte che cresce con la coppia è un'estrapolazione. La pagina lo scrive sotto il grafico "Potenza lungo il giro". Il gradient boosting non aiuta: non va oltre il ciclista più forte che ha visto.</p>
<h3>Ogni ciclista divide il lavoro a modo suo</h3>
<div class="scroll"><table><thead><tr><th>Gruppo muscolare</th><th>Quota del lavoro, media dei 16</th><th>Minimo–massimo</th></tr></thead><tbody>
<tr><td>Vasti</td><td>23,9%</td><td>18–32%</td></tr><tr><td>Retto femorale</td><td>11,8%</td><td>7–18%</td></tr><tr><td>Grande gluteo</td><td>11,4%</td><td>6–15%</td></tr><tr><td>Ileopsoas</td><td>10,8%</td><td>6–17%</td></tr><tr><td>Sartorio</td><td>9,2%</td><td>6–13%</td></tr><tr><td>Gastrocnemio</td><td>7,7%</td><td>4–12%</td></tr><tr><td>Ischiocrurali</td><td>7,5%</td><td>5–13%</td></tr></tbody></table></div>
<p>A parità di carico, su un ciclista mai visto la potenza dei muscoli principali grado per grado si prevede con errore del 21–49%. Le misure del ciclista, la forma della spinta sul pedale, un modello non lineare (gradient boosting) e il ciclista più simile non migliorano; non è un problema di tempi, e anche conoscendo le potenze di anca, ginocchio e caviglia l'errore resta 19–51%. La differenza è nel modo in cui ognuno ripartisce il lavoro tra muscoli che muovono la stessa articolazione. Per questo la pagina mostra la media e, nella tabella dei muscoli, il minimo e il massimo dei 16 (script <code>test/confronto_regressioni.py</code>).</p>""",
s3t="3 · Fisiologia",
s3=f"""<div class="eq">soglia (W) = VO₂max · massa · 20,9 J/mL · efficienza lorda · frazione sostenibile</div>
<div class="scroll"><table><thead><tr><th>Parte</th><th>Come si calcola</th><th>Valori tipici</th></tr></thead><tbody>
<tr><td>VO₂max</td><td class="t">tuo dato, oppure ricavato dalla tua FTP o dai migliori 5 minuti; i muscoli possono usare circa il doppio dell'ossigeno{r('andersen')}, quindi il limite è il cuore</td><td>45–85 mL/kg/min</td></tr>
<tr><td>Efficienza lorda</td><td class="t">dal modello muscolare a 8 gruppi (curve di Hill{r('hill')}, fibre lente per muscolo{r('johnson')}), tarato sui profili</td><td>19–23%{r('coyle92')}</td></tr>
<tr><td>Frazione sostenibile</td><td class="t">cresce con la capacità aerobica del muscolo e le fibre lente; cala se la forza per pedalata recluta le fibre veloci{r('coyle88', 'holloszy')}</td><td>78–94%</td></tr></tbody></table></div>
<p>Cinque costanti sono tarate su 13 obiettivi di letteratura{r('lucia')}: la soglia di 5 profili pubblicati (dall'amatore al WorldTour) cade nel range atteso in tutti e 5.</p>
<h3>Calibrazione sui tuoi dati</h3>
<p>Con la tua FTP il VO₂max si ricava dalla FTP: non è una misura indipendente e non vale come prova della soglia. Senza FTP: FTP = 0,905 × migliori 20 minuti (0,86–0,95){r('coggan')}; VO₂max = 10,8 × W/kg dei 5 minuti + 7 (±10%){r('acsm')}. Dallo sprint si stimano le fibre lente: lo sprint del modello è da seduto, quello in piedi è il 3–7% più alto. Tutti i risultati sono intervalli, non numeri esatti.</p>
<h3>Sprint</h3>
<p>Potenza massima sul giro tra 100 e 130 rpm. Confronto con gli studi di laboratorio{r('martin97', 'martin01', 'dorel', 'gardner')}: cadenza ottimale entro pochi rpm, coppia massima dei pistard elite 268 contro 266 N·m misurati.</p>""",
s4t="4 · Curva di potenza e allenamento",
s4=f"""<p>La curva da 1 secondo a 60 minuti usa il modello omni-dominio{r('puchowicz')}: la soglia è il punto a 60 minuti, lo sprint quello a 1 secondo, W′ dai dati di popolazione (poco prevedibile: R² 0,12). I percentili vengono da 372 ciclisti di GoldenCheetah OpenData{r('gc')}.</p>
<p><b>Allenamento.</b> Su 802 anni-atleta di 307 uomini, dentro lo stesso ciclista, raddoppiare le ore si associa a +0,33 W/kg sui 20 minuti (0,26–0,41), +0,41 sui 5 minuti, +0,55 su 1 minuto, +0,73 sui 5 secondi. Con DoWhy{r('dowhy')} l'effetto regge a placebo, causa casuale e sottocampione, ma un confondente nascosto di 0,2 deviazioni standard lo annulla: è un'associazione, non un esperimento. Il tipo di allenamento (tempo sopra soglia) non mostra un effetto robusto.</p>
<p><b>Cadenza.</b> Il grafico della soglia in W/kg al variare della cadenza ha il massimo dove il modello trova il costo energetico per watt più basso (circa 80 rpm). Manca la fatica legata alla forza per pedalata, che porta chi pedala liberamente verso 90–100 rpm: verrà dal modello fisiologico (vedi parte 6).</p>""",
s5t="5 · Bike fit",
s5=f"""<p><b>Bici per tipo e taglia.</b> Aero, endurance e MTB hardtail in taglia S, M e L con le geometrie pubblicate dai costruttori{r('geo')}, attacco e pedivella di serie; la taglia per la tua altezza è evidenziata. Reach e drop del manubrio e spessori sono valori tipici. Ogni misura si può cambiare con quelle della tua bici.</p>
<div class="scroll"><table><thead><tr><th>Misura</th><th>Intervallo usato</th></tr></thead><tbody>
<tr><td>Ginocchio al punto morto inferiore</td><td>30–40°</td></tr><tr><td>Ginocchio al punto morto superiore</td><td>≤ 122°</td></tr><tr><td>Angolo busto–coscia più chiuso</td><td>≥ 45°</td></tr>
<tr><td>Escursione della caviglia</td><td>15–35°</td></tr><tr><td>Ginocchio sul pedale a ore 3</td><td>−2 … +2 cm</td></tr><tr><td>Pedivella / gamba</td><td>19–21%</td></tr></tbody></table></div>
<p><b>Assetto consigliato.</b> Porta il ginocchio in basso al centro dell'intervallo (35°), il ginocchio sul pedale vicino a 0 e la caviglia verso 25°, rispettando tutti i limiti; pedivella e tacchetta cambiano solo se servono, attacco e spessori solo se il busto si sposta di più di 1°. I watt del modello non decidono, perché sull'assetto il modello non è validato: entro questi limiti gli studi trovano effetti piccoli sulla soglia (per esempio la pedivella{r('ferrer')}).</p>
<p><b>Cosa arriva.</b> Nei 16 ciclisti, a parità di carico, l'effetto dell'assetto sui muscoli non si riesce a misurare (DoWhy: 4 effetti su 39, circa 2 attesi per caso). Per questo sono in corso esperimenti virtuali con Moco sullo stesso ciclista: sella ±20 e ±40 mm, carico ×1,5 e ×2. Quando saranno finiti e confrontati con gli studi veri, l'assetto si sceglierà sulla soglia.</p>""",
s6t="6 · Sicuro, stimato, da fare",
s6=f"""<div class="scroll"><table><thead><tr><th>Verificato</th><th>Stimato</th><th>Non funziona ancora</th></tr></thead><tbody><tr>
<td class="t"><ul><li>Angoli dalla bici (ginocchio entro circa 5°)</li><li>Muscoli copiati da OpenSim; il nostro Moco ritrova Clancy</li><li>Potenza al pedale grado per grado (r 0,99, errore 11%)</li><li>Sprint contro gli studi di laboratorio</li><li>Soglia di 5 profili pubblicati nel range</li></ul></td>
<td class="t"><ul><li>Costanti della soglia ed efficienza lorda</li><li>VO₂max ricavato dalla FTP</li><li>Muscoli oltre il carico dei 16</li><li>Ossa ischiatiche 150 mm dietro la punta della sella; braccio e busto da Winter</li><li>Fattore in piedi 3–7%; reach e drop del manubrio tipici</li></ul></td>
<td class="t"><ul><li>Effetto dell'assetto sulla soglia (esperimenti Moco in corso)</li><li>Inclinazione individuale del bacino</li><li>Ripartizione del lavoro tra i muscoli del singolo ciclista</li><li>Cadenza ottimale con la fatica; sprint in piedi calcolato</li><li>Donne: i dati di allenamento sono di uomini</li></ul></td></tr></tbody></table></div>
<p><b>Prossimo passo: il modello fisiologico.</b> Due modelli accoppiati: A biomeccanico (Moco, sopra) e B di fisiologia dello sport, che dal lavoro dei muscoli ricava reclutamento delle fibre, consumo di ossigeno, lattato e fatica. Servirà, per esempio, a spiegare la cadenza ottimale e la differenza tra soglia e potenza al VO₂max. Dati già scaricati: 285 test incrementali in bici con VO₂, lattato e frequenza cardiaca a ogni gradino.</p>""",
refs="Bibliografia",
)
C["en"] = dict(
lede="How the simulator goes from your body and your bike to the threshold, to the muscles along the pedal stroke and to the bike fit; what is verified on real data and what is still an estimate. The numbers come from the scripts in the repository's <code>test/</code> folder.",
kpis=[("16 cyclists", "OpenSim/Moco simulations by Clancy 2023, copied: 40 muscles per leg"), ("r 0,99", "shape of pedal power, degree by degree, on a cyclist never seen (error 11%)"),
      ("1,9 points", "error on the muscles' work shares on a cyclist never seen (old model: 9,9)"), ("5 of 5", "published profiles with the model threshold in the expected range")],
toc=["What it does", "Biomechanics", "Physiology", "Power curve and training", "Bike fit", "Verified, estimated, to do", "References"],
s1t="1 · What the page does",
s1=f"""<div class="flow"><div><b>Body and bike</b><span>measurements, bike type and size or your own measurements</span></div><div><b>Angles</b><span>hip, knee and ankle along the stroke</span></div>
<div><b>Muscles</b><span>copied from OpenSim: power and activation degree by degree</span></div><div><b>Threshold</b><span>VO₂max, efficiency and sustainable fraction</span></div><div><b>Bike fit</b><span>safety limits and recommended setup</span></div></div>
<p>Enter your body and bike measurements and, if you have them, your watts (FTP, best 20 minutes, sprint) or FIT/CSV files. The page computes the threshold in W/kg, the sprint, the power curve from 1 second to 60 minutes, the work of the muscles along the stroke and a recommended setup. All calculations stay in the browser: no data is sent or stored.</p>""",
s2t="2 · Biomechanics",
s2=f"""<h3>From the bike to the angles</h3>
<p>From the bike measurements (saddle height and setback, crank, stack and reach, stem, handlebar) the page derives the position of hip, knee and foot at every crank degree. The foot follows the inclination measured on Clancy's 16 cyclists{r('clancy')} (sole 27° toe down, ±21° along the stroke); the torso is the angle at which the shoulders reach the hands, with Winter's segment proportions{r('winter')}. Check on the 16 cyclists with their own measurements: knee within about 5° of OpenSim. Pelvic tilt, instead, is individual (±13°) and cannot be derived from the bike: the page uses the mean.</p>
<h3>Muscles copied from OpenSim</h3>
<p>The muscles are no longer a hand-written model. The basis is the simulations by Clancy et al.{r('clancy')}: 16 cyclists measured in the laboratory (movement and pedal forces), a musculoskeletal model with 40 muscles per leg{r('delp', 'lai')}, and the sharing among muscles computed with Moco{r('dembia', 'degroote')} (minimum effort plus a small penalty on knee compression). For each of the 16 and every 5° of crank the page keeps the power and activation of every muscle, the joint angles and the joint moments. The calculation was redone in Python with OpenSim 4.6 and gives the same result as Clancy (P06: cost +0,01%, activations r 0,999).</p>
<div class="eq">pedal power(θ) = Σ muscles force · shortening velocity(θ) + energy exchange of the leg(θ)</div>
<p><b>Check:</b> on average over the stroke the sum of the muscles matches the power measured at the pedal within 2 W in 10 cyclists out of 16 (6 W at most). Leaving out one cyclist at a time, the predicted pedal power degree by degree has shape r 0,99 and error 11%.</p>
<h3>At your load</h3>
<p>For each muscle and each degree the power is a straight line on the torque per leg, estimated on the 16. The 16 pedalled with 0,6 to 10,4 N·m per leg (42–182 W with both legs): at the threshold of a trained cyclist you are beyond that, and the part that grows with torque is an extrapolation. The page says so under the chart "Power along the stroke". Gradient boosting does not help: it cannot go beyond the strongest cyclist it has seen.</p>
<h3>Each cyclist shares the work in their own way</h3>
<div class="scroll"><table><thead><tr><th>Muscle group</th><th>Share of work, mean of the 16</th><th>Minimum–maximum</th></tr></thead><tbody>
<tr><td>Vasti</td><td>23,9%</td><td>18–32%</td></tr><tr><td>Rectus femoris</td><td>11,8%</td><td>7–18%</td></tr><tr><td>Gluteus maximus</td><td>11,4%</td><td>6–15%</td></tr><tr><td>Iliopsoas</td><td>10,8%</td><td>6–17%</td></tr><tr><td>Sartorius</td><td>9,2%</td><td>6–13%</td></tr><tr><td>Gastrocnemius</td><td>7,7%</td><td>4–12%</td></tr><tr><td>Hamstrings</td><td>7,5%</td><td>5–13%</td></tr></tbody></table></div>
<p>At the same load, on a cyclist never seen, the power of the main muscles degree by degree is predicted with an error of 21–49%. The cyclist's measurements, the shape of the push on the pedal, a non-linear model (gradient boosting) and the most similar cyclist do not improve it; it is not a timing problem, and even knowing the hip, knee and ankle powers the error stays at 19–51%. The difference lies in how each cyclist shares the work among muscles that move the same joint. This is why the page shows the mean and, in the muscle table, the minimum and maximum of the 16 (script <code>test/confronto_regressioni.py</code>).</p>""",
s3t="3 · Physiology",
s3=f"""<div class="eq">threshold (W) = VO₂max · mass · 20,9 J/mL · gross efficiency · sustainable fraction</div>
<div class="scroll"><table><thead><tr><th>Part</th><th>How it is computed</th><th>Typical values</th></tr></thead><tbody>
<tr><td>VO₂max</td><td class="t">your value, or derived from your FTP or your best 5 minutes; the muscles can use about twice as much oxygen{r('andersen')}, so the limit is the heart</td><td>45–85 mL/kg/min</td></tr>
<tr><td>Gross efficiency</td><td class="t">from the 8-group muscle model (Hill curves{r('hill')}, slow fibres per muscle{r('johnson')}), tuned on the profiles</td><td>19–23%{r('coyle92')}</td></tr>
<tr><td>Sustainable fraction</td><td class="t">grows with the aerobic capacity of the muscle and with slow fibres; falls if the force per stroke recruits fast fibres{r('coyle88', 'holloszy')}</td><td>78–94%</td></tr></tbody></table></div>
<p>Five constants are tuned on 13 literature targets{r('lucia')}: the threshold of 5 published profiles (from amateur to WorldTour) falls in the expected range in all 5.</p>
<h3>Calibration on your data</h3>
<p>With your FTP, VO₂max is derived from the FTP: it is not an independent measurement and does not count as proof of the threshold. Without FTP: FTP = 0,905 × best 20 minutes (0,86–0,95){r('coggan')}; VO₂max = 10,8 × W/kg over 5 minutes + 7 (±10%){r('acsm')}. Slow fibres are estimated from the sprint: the model's sprint is seated, a standing sprint is 3–7% higher. All results are ranges, not exact numbers.</p>
<h3>Sprint</h3>
<p>Maximum power over the stroke between 100 and 130 rpm. Comparison with laboratory studies{r('martin97', 'martin01', 'dorel', 'gardner')}: optimal cadence within a few rpm, maximum torque of elite track sprinters 268 against 266 N·m measured.</p>""",
s4t="4 · Power curve and training",
s4=f"""<p>The curve from 1 second to 60 minutes uses the omni-domain model{r('puchowicz')}: the threshold is the 60-minute point, the sprint the 1-second point, W′ from population data (hard to predict: R² 0,12). The percentiles come from 372 cyclists in GoldenCheetah OpenData{r('gc')}.</p>
<p><b>Training.</b> Over 802 athlete-years of 307 men, within the same cyclist, doubling the hours is associated with +0,33 W/kg over 20 minutes (0,26–0,41), +0,41 over 5 minutes, +0,55 over 1 minute, +0,73 over 5 seconds. With DoWhy{r('dowhy')} the effect holds against placebo, random common cause and subsampling, but a hidden confounder of 0,2 standard deviations cancels it: it is an association, not an experiment. The type of training (time above threshold) shows no robust effect.</p>
<p><b>Cadence.</b> The chart of threshold in W/kg against cadence peaks where the model finds the lowest energy cost per watt (about 80 rpm). It lacks the fatigue due to force per stroke, which drives freely pedalling cyclists towards 90–100 rpm: it will come from the physiological model (see part 6).</p>""",
s5t="5 · Bike fit",
s5=f"""<p><b>Bikes by type and size.</b> Aero, endurance and hardtail MTB in sizes S, M and L with the geometries published by manufacturers{r('geo')}, stock stem and cranks; the size for your height is highlighted. Bar reach and drop and spacers are typical values. Every measurement can be replaced with those of your bike.</p>
<div class="scroll"><table><thead><tr><th>Measurement</th><th>Range used</th></tr></thead><tbody>
<tr><td>Knee at bottom dead centre</td><td>30–40°</td></tr><tr><td>Knee at top dead centre</td><td>≤ 122°</td></tr><tr><td>Narrowest torso–thigh angle</td><td>≥ 45°</td></tr>
<tr><td>Ankle range of motion</td><td>15–35°</td></tr><tr><td>Knee over the pedal at 3 o'clock</td><td>−2 … +2 cm</td></tr><tr><td>Crank / leg</td><td>19–21%</td></tr></tbody></table></div>
<p><b>Recommended setup.</b> It brings the knee at the bottom to the middle of the range (35°), the knee over the pedal close to 0 and the ankle towards 25°, within all limits; cranks and cleats change only if needed, stem and spacers only if the torso moves by more than 1°. The model's watts do not decide, because the model is not validated on bike setup: within these limits studies find small effects on the threshold (for example crank length{r('ferrer')}).</p>
<p><b>What is coming.</b> In the 16 cyclists, at the same load, the effect of setup on the muscles cannot be measured (DoWhy: 4 effects out of 39, about 2 expected by chance). For this reason virtual experiments with Moco on the same cyclist are under way: saddle ±20 and ±40 mm, load ×1,5 and ×2. Once finished and compared with real studies, the setup will be chosen on the threshold.</p>""",
s6t="6 · Verified, estimated, to do",
s6=f"""<div class="scroll"><table><thead><tr><th>Verified</th><th>Estimated</th><th>Not working yet</th></tr></thead><tbody><tr>
<td class="t"><ul><li>Angles from the bike (knee within about 5°)</li><li>Muscles copied from OpenSim; our Moco reproduces Clancy</li><li>Pedal power degree by degree (r 0,99, error 11%)</li><li>Sprint against laboratory studies</li><li>Threshold of 5 published profiles in range</li></ul></td>
<td class="t"><ul><li>Threshold constants and gross efficiency</li><li>VO₂max derived from FTP</li><li>Muscles beyond the load of the 16</li><li>Sit bones 150 mm behind the saddle nose; arm and torso from Winter</li><li>Standing factor 3–7%; typical bar reach and drop</li></ul></td>
<td class="t"><ul><li>Effect of setup on the threshold (Moco experiments under way)</li><li>Individual pelvic tilt</li><li>How the single cyclist shares the work among muscles</li><li>Optimal cadence with fatigue; computed standing sprint</li><li>Women: the training data are from men</li></ul></td></tr></tbody></table></div>
<p><b>Next step: the physiological model.</b> Two coupled models: A, biomechanical (Moco, above), and B, sports physiology, which derives fibre recruitment, oxygen uptake, lactate and fatigue from the work of the muscles. It will be needed, for example, to explain the optimal cadence and the gap between threshold and power at VO₂max. Data already downloaded: 285 incremental cycling tests with VO₂, lactate and heart rate at every step.</p>""",
refs="References",
)
C["es"] = dict(
lede="Cómo el simulador pasa de tu cuerpo y tu bici al umbral, a los músculos a lo largo de la pedalada y al bike fit; qué está verificado con datos reales y qué es todavía una estimación. Los números vienen de los scripts de la carpeta <code>test/</code> del repositorio.",
kpis=[("16 ciclistas", "simulaciones OpenSim/Moco de Clancy 2023, copiadas: 40 músculos por pierna"), ("r 0,99", "forma de la potencia en el pedal, grado a grado, en un ciclista nunca visto (error 11%)"),
      ("1,9 puntos", "error en las proporciones de trabajo de los músculos en un ciclista nunca visto (modelo antiguo: 9,9)"), ("5 de 5", "perfiles publicados con el umbral del modelo en el rango esperado")],
toc=["Qué hace", "Biomecánica", "Fisiología", "Curva de potencia y entrenamiento", "Bike fit", "Verificado, estimado, por hacer", "Bibliografía"],
s1t="1 · Qué hace la página",
s1=f"""<div class="flow"><div><b>Cuerpo y bici</b><span>medidas, tipo y talla de bici o tus propias medidas</span></div><div><b>Ángulos</b><span>cadera, rodilla y tobillo a lo largo de la pedalada</span></div>
<div><b>Músculos</b><span>copiados de OpenSim: potencia y activación grado a grado</span></div><div><b>Umbral</b><span>VO₂máx, eficiencia y fracción sostenible</span></div><div><b>Bike fit</b><span>límites de seguridad y posición recomendada</span></div></div>
<p>Escribe las medidas del cuerpo y de la bici y, si los tienes, tus vatios (FTP, mejores 20 minutos, sprint) o los archivos FIT/CSV. La página calcula el umbral en W/kg, el sprint, la curva de potencia de 1 segundo a 60 minutos, el trabajo de los músculos a lo largo de la pedalada y una posición recomendada. Todos los cálculos se quedan en el navegador: no se envía ni se guarda ningún dato.</p>""",
s2t="2 · Biomecánica",
s2=f"""<h3>De la bici a los ángulos</h3>
<p>A partir de las medidas de la bici (altura y retroceso del sillín, biela, stack y reach, potencia, manillar) la página obtiene la posición de cadera, rodilla y pie en cada grado de la biela. El pie sigue la inclinación medida en los 16 ciclistas de Clancy{r('clancy')} (suela 27° con la punta hacia abajo, ±21° a lo largo de la pedalada); el tronco es la inclinación con la que los hombros llegan a las manos, con las proporciones de los segmentos de Winter{r('winter')}. Verificación en los 16 ciclistas con sus medidas: rodilla a unos 5° de OpenSim. La inclinación de la pelvis, en cambio, es individual (±13°) y no se obtiene de la bici: la página usa la media.</p>
<h3>Músculos copiados de OpenSim</h3>
<p>Los músculos ya no son un modelo escrito a mano. La base son las simulaciones de Clancy et al.{r('clancy')}: 16 ciclistas medidos en laboratorio (movimiento y fuerzas en los pedales), un modelo musculoesquelético con 40 músculos por pierna{r('delp', 'lai')} y el reparto entre músculos calculado con Moco{r('dembia', 'degroote')} (mínimo esfuerzo más una pequeña penalización de la compresión de la rodilla). Para cada uno de los 16 y cada 5° de biela la página guarda la potencia y la activación de cada músculo, los ángulos y los momentos articulares. El cálculo se rehízo en Python con OpenSim 4.6 y da el mismo resultado que Clancy (P06: coste +0,01%, activaciones r 0,999).</p>
<div class="eq">potencia en el pedal(θ) = Σ músculos fuerza · velocidad de acortamiento(θ) + intercambio de energía de la pierna(θ)</div>
<p><b>Verificación:</b> de media en la vuelta la suma de los músculos coincide con la potencia medida en el pedal con un margen de 2 W en 10 ciclistas de 16 (como máximo 6 W). Dejando fuera un ciclista cada vez, la potencia en el pedal prevista grado a grado tiene forma r 0,99 y error 11%.</p>
<h3>A tu carga</h3>
<p>Para cada músculo y cada grado la potencia es una recta sobre el par por pierna, estimada en los 16. Los 16 pedaleaban de 0,6 a 10,4 N·m por pierna (42–182 W con las dos piernas): en el umbral de un ciclista entrenado se está por encima, y la parte que crece con el par es una extrapolación. La página lo indica bajo el gráfico "Potencia a lo largo de la vuelta". El gradient boosting no ayuda: no va más allá del ciclista más fuerte que ha visto.</p>
<h3>Cada ciclista reparte el trabajo a su manera</h3>
<div class="scroll"><table><thead><tr><th>Grupo muscular</th><th>Proporción del trabajo, media de los 16</th><th>Mínimo–máximo</th></tr></thead><tbody>
<tr><td>Vastos</td><td>23,9%</td><td>18–32%</td></tr><tr><td>Recto femoral</td><td>11,8%</td><td>7–18%</td></tr><tr><td>Glúteo mayor</td><td>11,4%</td><td>6–15%</td></tr><tr><td>Iliopsoas</td><td>10,8%</td><td>6–17%</td></tr><tr><td>Sartorio</td><td>9,2%</td><td>6–13%</td></tr><tr><td>Gastrocnemio</td><td>7,7%</td><td>4–12%</td></tr><tr><td>Isquiotibiales</td><td>7,5%</td><td>5–13%</td></tr></tbody></table></div>
<p>Con la misma carga, en un ciclista nunca visto la potencia de los músculos principales grado a grado se predice con un error del 21–49%. Las medidas del ciclista, la forma del empuje sobre el pedal, un modelo no lineal (gradient boosting) y el ciclista más parecido no lo mejoran; no es un problema de tiempos, e incluso conociendo las potencias de cadera, rodilla y tobillo el error sigue en el 19–51%. La diferencia está en cómo cada uno reparte el trabajo entre músculos que mueven la misma articulación. Por eso la página muestra la media y, en la tabla de músculos, el mínimo y el máximo de los 16 (script <code>test/confronto_regressioni.py</code>).</p>""",
s3t="3 · Fisiología",
s3=f"""<div class="eq">umbral (W) = VO₂máx · masa · 20,9 J/mL · eficiencia bruta · fracción sostenible</div>
<div class="scroll"><table><thead><tr><th>Parte</th><th>Cómo se calcula</th><th>Valores típicos</th></tr></thead><tbody>
<tr><td>VO₂máx</td><td class="t">tu dato, u obtenido de tu FTP o de tus mejores 5 minutos; los músculos pueden usar cerca del doble de oxígeno{r('andersen')}, así que el límite es el corazón</td><td>45–85 mL/kg/min</td></tr>
<tr><td>Eficiencia bruta</td><td class="t">del modelo muscular de 8 grupos (curvas de Hill{r('hill')}, fibras lentas por músculo{r('johnson')}), ajustado con los perfiles</td><td>19–23%{r('coyle92')}</td></tr>
<tr><td>Fracción sostenible</td><td class="t">crece con la capacidad aeróbica del músculo y las fibras lentas; baja si la fuerza por pedalada recluta fibras rápidas{r('coyle88', 'holloszy')}</td><td>78–94%</td></tr></tbody></table></div>
<p>Cinco constantes están ajustadas con 13 objetivos de la literatura{r('lucia')}: el umbral de 5 perfiles publicados (del aficionado al WorldTour) cae en el rango esperado en los 5.</p>
<h3>Calibración con tus datos</h3>
<p>Con tu FTP, el VO₂máx se obtiene de la FTP: no es una medida independiente y no sirve como prueba del umbral. Sin FTP: FTP = 0,905 × mejores 20 minutos (0,86–0,95){r('coggan')}; VO₂máx = 10,8 × W/kg de los 5 minutos + 7 (±10%){r('acsm')}. Del sprint se estiman las fibras lentas: el sprint del modelo es sentado, el de pie es un 3–7% más alto. Todos los resultados son intervalos, no números exactos.</p>
<h3>Sprint</h3>
<p>Potencia máxima en la vuelta entre 100 y 130 rpm. Comparación con los estudios de laboratorio{r('martin97', 'martin01', 'dorel', 'gardner')}: cadencia óptima a pocas rpm, par máximo de los velocistas de pista de élite 268 frente a 266 N·m medidos.</p>""",
s4t="4 · Curva de potencia y entrenamiento",
s4=f"""<p>La curva de 1 segundo a 60 minutos usa el modelo omnidominio{r('puchowicz')}: el umbral es el punto de 60 minutos, el sprint el de 1 segundo, W′ de los datos de población (poco predecible: R² 0,12). Los percentiles vienen de 372 ciclistas de GoldenCheetah OpenData{r('gc')}.</p>
<p><b>Entrenamiento.</b> En 802 años-atleta de 307 hombres, dentro del mismo ciclista, duplicar las horas se asocia a +0,33 W/kg en 20 minutos (0,26–0,41), +0,41 en 5 minutos, +0,55 en 1 minuto, +0,73 en 5 segundos. Con DoWhy{r('dowhy')} el efecto resiste a placebo, causa aleatoria y submuestra, pero un factor de confusión oculto de 0,2 desviaciones estándar lo anula: es una asociación, no un experimento. El tipo de entrenamiento (tiempo por encima del umbral) no muestra un efecto robusto.</p>
<p><b>Cadencia.</b> El gráfico del umbral en W/kg según la cadencia tiene el máximo donde el modelo encuentra el menor coste energético por vatio (unas 80 rpm). Falta la fatiga ligada a la fuerza por pedalada, que lleva a quien pedalea libremente hacia 90–100 rpm: vendrá del modelo fisiológico (ver parte 6).</p>""",
s5t="5 · Bike fit",
s5=f"""<p><b>Bicis por tipo y talla.</b> Aero, endurance y MTB rígida en tallas S, M y L con las geometrías publicadas por los fabricantes{r('geo')}, potencia y bielas de serie; la talla para tu altura aparece resaltada. Reach y drop del manillar y espaciadores son valores típicos. Cada medida se puede cambiar por las de tu bici.</p>
<div class="scroll"><table><thead><tr><th>Medida</th><th>Intervalo usado</th></tr></thead><tbody>
<tr><td>Rodilla en el punto muerto inferior</td><td>30–40°</td></tr><tr><td>Rodilla en el punto muerto superior</td><td>≤ 122°</td></tr><tr><td>Ángulo tronco–muslo más cerrado</td><td>≥ 45°</td></tr>
<tr><td>Rango de movimiento del tobillo</td><td>15–35°</td></tr><tr><td>Rodilla sobre el pedal a las 3</td><td>−2 … +2 cm</td></tr><tr><td>Biela / pierna</td><td>19–21%</td></tr></tbody></table></div>
<p><b>Posición recomendada.</b> Lleva la rodilla abajo al centro del intervalo (35°), la rodilla sobre el pedal cerca de 0 y el tobillo hacia 25°, respetando todos los límites; bielas y calas cambian solo si hace falta, potencia y espaciadores solo si el tronco se mueve más de 1°. Los vatios del modelo no deciden, porque sobre la posición el modelo no está validado: dentro de estos límites los estudios encuentran efectos pequeños sobre el umbral (por ejemplo la biela{r('ferrer')}).</p>
<p><b>Lo que viene.</b> En los 16 ciclistas, con la misma carga, el efecto de la posición sobre los músculos no se puede medir (DoWhy: 4 efectos de 39, unos 2 esperados por azar). Por eso hay experimentos virtuales con Moco en marcha sobre el mismo ciclista: sillín ±20 y ±40 mm, carga ×1,5 y ×2. Cuando terminen y se comparen con estudios reales, la posición se elegirá según el umbral.</p>""",
s6t="6 · Verificado, estimado, por hacer",
s6=f"""<div class="scroll"><table><thead><tr><th>Verificado</th><th>Estimado</th><th>Aún no funciona</th></tr></thead><tbody><tr>
<td class="t"><ul><li>Ángulos desde la bici (rodilla a unos 5°)</li><li>Músculos copiados de OpenSim; nuestro Moco reproduce a Clancy</li><li>Potencia en el pedal grado a grado (r 0,99, error 11%)</li><li>Sprint frente a estudios de laboratorio</li><li>Umbral de 5 perfiles publicados en rango</li></ul></td>
<td class="t"><ul><li>Constantes del umbral y eficiencia bruta</li><li>VO₂máx obtenido de la FTP</li><li>Músculos por encima de la carga de los 16</li><li>Isquiones 150 mm detrás de la punta del sillín; brazo y tronco de Winter</li><li>Factor de pie 3–7%; reach y drop del manillar típicos</li></ul></td>
<td class="t"><ul><li>Efecto de la posición sobre el umbral (experimentos Moco en marcha)</li><li>Inclinación individual de la pelvis</li><li>Reparto del trabajo entre los músculos de cada ciclista</li><li>Cadencia óptima con la fatiga; sprint de pie calculado</li><li>Mujeres: los datos de entrenamiento son de hombres</li></ul></td></tr></tbody></table></div>
<p><b>Próximo paso: el modelo fisiológico.</b> Dos modelos acoplados: A, biomecánico (Moco, arriba), y B, de fisiología del deporte, que a partir del trabajo de los músculos obtiene reclutamiento de fibras, consumo de oxígeno, lactato y fatiga. Servirá, por ejemplo, para explicar la cadencia óptima y la diferencia entre umbral y potencia en el VO₂máx. Datos ya descargados: 285 pruebas incrementales en bici con VO₂, lactato y frecuencia cardiaca en cada escalón.</p>""",
refs="Bibliografía",
)
C["ca"] = dict(
lede="Com el simulador passa del teu cos i la teva bici al llindar, als músculs al llarg de la pedalada i al bike fit; què està verificat amb dades reals i què és encara una estimació. Els números vénen dels scripts de la carpeta <code>test/</code> del repositori.",
kpis=[("16 ciclistes", "simulacions OpenSim/Moco de Clancy 2023, copiades: 40 músculs per cama"), ("r 0,99", "forma de la potència al pedal, grau a grau, en un ciclista mai vist (error 11%)"),
      ("1,9 punts", "error en les proporcions de treball dels músculs en un ciclista mai vist (model antic: 9,9)"), ("5 de 5", "perfils publicats amb el llindar del model dins del rang esperat")],
toc=["Què fa", "Biomecànica", "Fisiologia", "Corba de potència i entrenament", "Bike fit", "Verificat, estimat, per fer", "Bibliografia"],
s1t="1 · Què fa la pàgina",
s1=f"""<div class="flow"><div><b>Cos i bici</b><span>mesures, tipus i talla de bici o les teves mesures</span></div><div><b>Angles</b><span>maluc, genoll i turmell al llarg de la pedalada</span></div>
<div><b>Músculs</b><span>copiats d’OpenSim: potència i activació grau a grau</span></div><div><b>Llindar</b><span>VO₂màx, eficiència i fracció sostenible</span></div><div><b>Bike fit</b><span>límits de seguretat i posició recomanada</span></div></div>
<p>Escriu les mesures del cos i de la bici i, si en tens, els teus watts (FTP, millors 20 minuts, esprint) o els fitxers FIT/CSV. La pàgina calcula el llindar en W/kg, l’esprint, la corba de potència d’1 segon a 60 minuts, el treball dels músculs al llarg de la pedalada i una posició recomanada. Tots els càlculs es queden al navegador: no s’envia ni es guarda cap dada.</p>""",
s2t="2 · Biomecànica",
s2=f"""<h3>De la bici als angles</h3>
<p>A partir de les mesures de la bici (alçada i retrocés del selló, biela, stack i reach, potència, manillar) la pàgina obté la posició de maluc, genoll i peu a cada grau de la biela. El peu segueix la inclinació mesurada en els 16 ciclistes de Clancy{r('clancy')} (sola 27° amb la punta avall, ±21° al llarg de la pedalada); el tronc és la inclinació amb què les espatlles arriben a les mans, amb les proporcions dels segments de Winter{r('winter')}. Verificació en els 16 ciclistes amb les seves mesures: genoll a uns 5° d’OpenSim. La inclinació de la pelvis, en canvi, és individual (±13°) i no s’obté de la bici: la pàgina fa servir la mitjana.</p>
<h3>Músculs copiats d’OpenSim</h3>
<p>Els músculs ja no són un model escrit a mà. La base són les simulacions de Clancy et al.{r('clancy')}: 16 ciclistes mesurats al laboratori (moviment i forces als pedals), un model musculoesquelètic amb 40 músculs per cama{r('delp', 'lai')} i el repartiment entre músculs calculat amb Moco{r('dembia', 'degroote')} (mínim esforç més una petita penalització de la compressió del genoll). Per a cadascun dels 16 i cada 5° de biela la pàgina guarda la potència i l’activació de cada múscul, els angles i els moments articulars. El càlcul s’ha refet en Python amb OpenSim 4.6 i dona el mateix resultat que Clancy (P06: cost +0,01%, activacions r 0,999).</p>
<div class="eq">potència al pedal(θ) = Σ músculs força · velocitat d’escurçament(θ) + intercanvi d’energia de la cama(θ)</div>
<p><b>Verificació:</b> de mitjana a la volta la suma dels músculs coincideix amb la potència mesurada al pedal amb un marge de 2 W en 10 ciclistes de 16 (com a màxim 6 W). Deixant fora un ciclista cada vegada, la potència al pedal prevista grau a grau té forma r 0,99 i error 11%.</p>
<h3>A la teva càrrega</h3>
<p>Per a cada múscul i cada grau la potència és una recta sobre el parell per cama, estimada en els 16. Els 16 pedalaven de 0,6 a 10,4 N·m per cama (42–182 W amb les dues cames): al llindar d’un ciclista entrenat s’és per sobre, i la part que creix amb el parell és una extrapolació. La pàgina ho indica sota el gràfic "Potència al llarg de la volta". El gradient boosting no ajuda: no va més enllà del ciclista més fort que ha vist.</p>
<h3>Cada ciclista reparteix el treball a la seva manera</h3>
<div class="scroll"><table><thead><tr><th>Grup muscular</th><th>Proporció del treball, mitjana dels 16</th><th>Mínim–màxim</th></tr></thead><tbody>
<tr><td>Vasts</td><td>23,9%</td><td>18–32%</td></tr><tr><td>Recte femoral</td><td>11,8%</td><td>7–18%</td></tr><tr><td>Gluti major</td><td>11,4%</td><td>6–15%</td></tr><tr><td>Iliopsoes</td><td>10,8%</td><td>6–17%</td></tr><tr><td>Sartori</td><td>9,2%</td><td>6–13%</td></tr><tr><td>Gastrocnemi</td><td>7,7%</td><td>4–12%</td></tr><tr><td>Isquiotibials</td><td>7,5%</td><td>5–13%</td></tr></tbody></table></div>
<p>Amb la mateixa càrrega, en un ciclista mai vist la potència dels músculs principals grau a grau es prediu amb un error del 21–49%. Les mesures del ciclista, la forma de l’empenta sobre el pedal, un model no lineal (gradient boosting) i el ciclista més semblant no ho milloren; no és un problema de temps, i fins i tot coneixent les potències de maluc, genoll i turmell l’error es manté en el 19–51%. La diferència és en com cadascú reparteix el treball entre músculs que mouen la mateixa articulació. Per això la pàgina mostra la mitjana i, a la taula de músculs, el mínim i el màxim dels 16 (script <code>test/confronto_regressioni.py</code>).</p>""",
s3t="3 · Fisiologia",
s3=f"""<div class="eq">llindar (W) = VO₂màx · massa · 20,9 J/mL · eficiència bruta · fracció sostenible</div>
<div class="scroll"><table><thead><tr><th>Part</th><th>Com es calcula</th><th>Valors típics</th></tr></thead><tbody>
<tr><td>VO₂màx</td><td class="t">la teva dada, o obtinguda de la teva FTP o dels teus millors 5 minuts; els músculs poden fer servir prop del doble d’oxigen{r('andersen')}, així que el límit és el cor</td><td>45–85 mL/kg/min</td></tr>
<tr><td>Eficiència bruta</td><td class="t">del model muscular de 8 grups (corbes de Hill{r('hill')}, fibres lentes per múscul{r('johnson')}), ajustat amb els perfils</td><td>19–23%{r('coyle92')}</td></tr>
<tr><td>Fracció sostenible</td><td class="t">creix amb la capacitat aeròbica del múscul i les fibres lentes; baixa si la força per pedalada recluta fibres ràpides{r('coyle88', 'holloszy')}</td><td>78–94%</td></tr></tbody></table></div>
<p>Cinc constants estan ajustades amb 13 objectius de la literatura{r('lucia')}: el llindar de 5 perfils publicats (de l’aficionat al WorldTour) cau dins del rang esperat en tots 5.</p>
<h3>Calibratge amb les teves dades</h3>
<p>Amb la teva FTP, el VO₂màx s’obté de la FTP: no és una mesura independent i no serveix com a prova del llindar. Sense FTP: FTP = 0,905 × millors 20 minuts (0,86–0,95){r('coggan')}; VO₂màx = 10,8 × W/kg dels 5 minuts + 7 (±10%){r('acsm')}. De l’esprint s’estimen les fibres lentes: l’esprint del model és assegut, el dret és un 3–7% més alt. Tots els resultats són intervals, no números exactes.</p>
<h3>Esprint</h3>
<p>Potència màxima a la volta entre 100 i 130 rpm. Comparació amb els estudis de laboratori{r('martin97', 'martin01', 'dorel', 'gardner')}: cadència òptima a poques rpm, parell màxim dels velocistes de pista d’elit 268 enfront de 266 N·m mesurats.</p>""",
s4t="4 · Corba de potència i entrenament",
s4=f"""<p>La corba d’1 segon a 60 minuts fa servir el model omnidomini{r('puchowicz')}: el llindar és el punt de 60 minuts, l’esprint el d’1 segon, W′ de les dades de població (poc predictible: R² 0,12). Els percentils vénen de 372 ciclistes de GoldenCheetah OpenData{r('gc')}.</p>
<p><b>Entrenament.</b> En 802 anys-atleta de 307 homes, dins del mateix ciclista, doblar les hores s’associa a +0,33 W/kg en 20 minuts (0,26–0,41), +0,41 en 5 minuts, +0,55 en 1 minut, +0,73 en 5 segons. Amb DoWhy{r('dowhy')} l’efecte resisteix a placebo, causa aleatòria i submostra, però un factor de confusió ocult de 0,2 desviacions estàndard l’anul·la: és una associació, no un experiment. El tipus d’entrenament (temps per sobre del llindar) no mostra un efecte robust.</p>
<p><b>Cadència.</b> El gràfic del llindar en W/kg segons la cadència té el màxim on el model troba el menor cost energètic per watt (unes 80 rpm). Hi falta la fatiga lligada a la força per pedalada, que porta qui pedala lliurement cap a 90–100 rpm: vindrà del model fisiològic (vegeu la part 6).</p>""",
s5t="5 · Bike fit",
s5=f"""<p><b>Bicis per tipus i talla.</b> Aero, endurance i MTB rígida en talles S, M i L amb les geometries publicades pels fabricants{r('geo')}, potència i bieles de sèrie; la talla per a la teva alçada apareix ressaltada. Reach i drop del manillar i separadors són valors típics. Cada mesura es pot canviar per les de la teva bici.</p>
<div class="scroll"><table><thead><tr><th>Mesura</th><th>Interval utilitzat</th></tr></thead><tbody>
<tr><td>Genoll al punt mort inferior</td><td>30–40°</td></tr><tr><td>Genoll al punt mort superior</td><td>≤ 122°</td></tr><tr><td>Angle tronc–cuixa més tancat</td><td>≥ 45°</td></tr>
<tr><td>Recorregut del turmell</td><td>15–35°</td></tr><tr><td>Genoll sobre el pedal a les 3</td><td>−2 … +2 cm</td></tr><tr><td>Biela / cama</td><td>19–21%</td></tr></tbody></table></div>
<p><b>Posició recomanada.</b> Porta el genoll a baix al centre de l’interval (35°), el genoll sobre el pedal a prop de 0 i el turmell cap a 25°, respectant tots els límits; bieles i tacs canvien només si cal, potència i separadors només si el tronc es mou més d’1°. Els watts del model no decideixen, perquè sobre la posició el model no està validat: dins d’aquests límits els estudis troben efectes petits sobre el llindar (per exemple la biela{r('ferrer')}).</p>
<p><b>El que ve.</b> En els 16 ciclistes, amb la mateixa càrrega, l’efecte de la posició sobre els músculs no es pot mesurar (DoWhy: 4 efectes de 39, uns 2 esperats per atzar). Per això hi ha experiments virtuals amb Moco en marxa sobre el mateix ciclista: selló ±20 i ±40 mm, càrrega ×1,5 i ×2. Quan acabin i es comparin amb estudis reals, la posició es triarà segons el llindar.</p>""",
s6t="6 · Verificat, estimat, per fer",
s6=f"""<div class="scroll"><table><thead><tr><th>Verificat</th><th>Estimat</th><th>Encara no funciona</th></tr></thead><tbody><tr>
<td class="t"><ul><li>Angles des de la bici (genoll a uns 5°)</li><li>Músculs copiats d’OpenSim; el nostre Moco reprodueix Clancy</li><li>Potència al pedal grau a grau (r 0,99, error 11%)</li><li>Esprint enfront d’estudis de laboratori</li><li>Llindar de 5 perfils publicats dins del rang</li></ul></td>
<td class="t"><ul><li>Constants del llindar i eficiència bruta</li><li>VO₂màx obtingut de la FTP</li><li>Músculs per sobre de la càrrega dels 16</li><li>Isquis 150 mm darrere la punta del selló; braç i tronc de Winter</li><li>Factor dret 3–7%; reach i drop del manillar típics</li></ul></td>
<td class="t"><ul><li>Efecte de la posició sobre el llindar (experiments Moco en marxa)</li><li>Inclinació individual de la pelvis</li><li>Repartiment del treball entre els músculs de cada ciclista</li><li>Cadència òptima amb la fatiga; esprint dret calculat</li><li>Dones: les dades d’entrenament són d’homes</li></ul></td></tr></tbody></table></div>
<p><b>Pròxim pas: el model fisiològic.</b> Dos models acoblats: A, biomecànic (Moco, a dalt), i B, de fisiologia de l’esport, que a partir del treball dels músculs obté reclutament de fibres, consum d’oxigen, lactat i fatiga. Servirà, per exemple, per explicar la cadència òptima i la diferència entre llindar i potència al VO₂màx. Dades ja descarregades: 285 proves incrementals en bici amb VO₂, lactat i freqüència cardíaca a cada esglaó.</p>""",
refs="Bibliografia",
)
IDS = ["cosa", "biomeccanica", "fisiologia", "curva", "bici", "limiti", "bibliografia"]
for lg, fn in [("it", "teoria.html"), ("en", "teoria-en.html"), ("es", "teoria-es.html"), ("ca", "teoria-ca.html")]:
    path = os.path.join(root, fn); old = open(path, encoding="utf-8").read(); c = C[lg]
    i = old.index("<h1>"); j = old.rindex("<script>"); h1 = re.search(r"<h1>[^<]*</h1>", old).group(0)
    toc = "".join(f'<a href="#{IDS[k]}">{("" if k == 6 else str(k + 1) + " ")}{t}</a>' for k, t in enumerate(c["toc"]))
    kp = "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in c["kpis"])
    body = (f'{h1}\n<p class="lede">{c["lede"]}</p>\n<div class="kpis">{kp}</div>\n<nav class="toc" aria-label="{c["toc"][-1]}">{toc}</nav>\n</div></section>\n'
            + "".join(f'<section class="band{" soft" if k % 2 == 0 else ""}" id="{IDS[k]}"><div class="wrap">\n<h2>{c["s%dt" % (k + 1)]}</h2>\n{c["s%d" % (k + 1)]}\n</div></section>\n' for k in range(6))
            + f'<section class="band" id="bibliografia"><div class="wrap">\n<h2>{c["refs"]}</h2>\n<ol class="refs">'
            + "".join(f'<li id="r{n + 1}">{t}</li>' for n, (_, t) in enumerate(REFS)) + "</ol>\n</div></section>\n")
    loc = {"gc": {"it": "dati anonimi di atleti", "en": "anonymised athlete data", "es": "datos anónimos de atletas", "ca": "dades anònimes d’atletes"}[lg],
           "geo": {"it": "Geometrie dei telai pubblicate dai costruttori (canyon.com, modelli 2027, lette il 2/12/2026): aero, endurance, MTB hardtail, taglie S/M/L.",
                   "en": "Frame geometries published by manufacturers (canyon.com, 2027 models, read on 2/12/2026): aero, endurance, hardtail MTB, sizes S/M/L.",
                   "es": "Geometrías de cuadros publicadas por los fabricantes (canyon.com, modelos 2027, leídas el 2/12/2026): aero, endurance, MTB rígida, tallas S/M/L.",
                   "ca": "Geometries de quadres publicades pels fabricants (canyon.com, models 2027, llegides el 2/12/2026): aero, endurance, MTB rígida, talles S/M/L."}[lg]}
    body = body.replace("dati anonimi di atleti", loc["gc"]).replace(dict(REFS)["geo"], loc["geo"])
    def trio(m):  # sezione 6: tre riquadri affiancati (verificato, stimato, da fare) invece di una tabella
        h = re.findall(r"<th>(.*?)</th>", m.group(0)); u = re.findall(r"<ul>(.*?)</ul>", m.group(0), re.S); col = ["var(--ok)", "var(--gray)", "var(--ko)"]
        return ('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin-top:10px">'
                + "".join(f'<div style="border-top:4px solid {c};padding-top:6px"><h3 style="margin:4px 0">{a}</h3><ul style="margin:0;padding-left:18px">{b}</ul></div>' for a, b, c in zip(h, u, col)) + "</div>")
    body = re.sub(r'<div class="scroll"><table><thead><tr><th>[^<]*</th><th>[^<]*</th><th>[^<]*</th></tr></thead><tbody><tr>\s*<td class="t"><ul>.*?</table></div>', trio, body, flags=re.S)
    new = old[:i] + body + old[j:]
    open(path, "w", encoding="utf-8", newline="").write(new); print(fn, len(old), "->", len(new), "caratteri")
