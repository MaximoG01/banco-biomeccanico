"""Genera ed esegue il notebook "Informatica del banco" (lab/informatica.ipynb) e la sua versione HTML (lab/informatica.html) per la pagina
Laboratorio. Richiesta di Jean (5/12): spiegare repository, mappa, funzioni e variabili principali, modifiche chiave, Moco, dati salvati
e interrogazioni. Le celle di codice leggono i file veri del progetto, così il notebook resta allineato al codice: si rigenera dopo ogni
cambio importante.
Uso (dalla cartella del progetto): .venv/Scripts/python test/notebook_informatica.py"""
import os, sys, nbformat as nbf
from nbclient import NotebookClient
from nbconvert import HTMLExporter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = nbf.v4.new_markdown_cell; C = nbf.v4.new_code_cell
celle = [
M("""# Informatica del banco biomeccanico

Questo quaderno spiega **come è fatto il programma**: dove stanno i file, quali sono le funzioni e le variabili principali, come lavora Moco, dove si salvano i dati e come si interrogano.
Ogni parte ha prima una spiegazione in parole semplici e poi una cella di codice che **legge i file veri** del progetto: i numeri qui sotto non sono scritti a mano.

*Per chi non programma:* una **funzione** è una ricetta con ingredienti (i dati in ingresso) e un piatto (il risultato); una **variabile** è un'etichetta su un valore; un **file JSON** è una tabella scritta come testo, leggibile da qualsiasi programma."""),
M("""## 1. La mappa del repository

Il *repository* è la cartella del progetto con tutta la sua storia (Git). La versione pubblica è su GitHub e il sito si costruisce da lì (GitHub Pages).

- **Pagine**: `index.html` (simulatore), `teoria*.html` (teoria, 4 lingue), `lab.html` (questo laboratorio).
- **Codice della pagina**: dentro `index.html` (il nucleo di calcolo `MODEL`), `bike3d.js` (figura 3D), `i18n.js` (lingue).
- **`test/`**: script di analisi (Python), prove del modello (Node.js) e dei risultati (`.json`).
- **`lab/`**: registro delle ipotesi e questo quaderno.
- **`dati/`**: dati scaricati e simulazioni Moco; **non** è su GitHub (troppo grande, e i dati scaricati si tengono separati)."""),
C("""import os, collections, subprocess
cart = collections.Counter(); peso = collections.Counter()
for f in subprocess.run(['git', 'ls-files'], capture_output=True, text=True, encoding='utf-8').stdout.splitlines():   # solo i file del repository
    k = f.split('/')[0] if '/' in f else '(radice)'; cart[k] += 1; peso[k] += os.path.getsize(f) if os.path.exists(f) else 0
for k in sorted(cart, key=lambda x: -peso[x]): print(f"{k:12s} {cart[k]:4d} file  {peso[k] / 1e6:6.2f} MB")
print()
for f in sorted(os.listdir('.')):
    if f.endswith(('.html', '.js', '.md')): print(f"{f:22s} {os.path.getsize(f) / 1000:7.1f} kB")"""),
M("""## 2. Il nucleo di calcolo: `MODEL` dentro `index.html`

Tutto il calcolo gira **nel browser** dell'utente: nessun dato esce dalla pagina (regola GDPR del progetto). Il nucleo è un blocco `const MODEL = (() => { … })()` dentro `index.html`. I test in Node.js lo estraggono con `test/load-model.js`, così pagina e test usano **lo stesso codice**.

Le funzioni principali:
| funzione | cosa fa |
|---|---|
| `geom(p)` | dalla persona e dalla bici: lunghezze dei segmenti, posizione dell'anca, piede, pedale |
| `bikeTrunk(p)` | dalla geometria del telaio e del manubrio: inclinazione del busto |
| `run(p, opts)` | **il calcolo principale**: pedalata, muscoli, soglia (modello B), angoli di bike fit |
| `curve(p)`, `sprint(p)` | potenza massima a ogni cadenza (oggi ancora dal vecchio modello a 8 gruppi) |

Le **costanti** stanno nell'oggetto `K`; i **dati dell'atleta e della bici** in `p` (valori predefiniti in `DEF`)."""),
C("""import re
h = open('index.html', encoding='utf-8').read()
a, b = h.index('const MODEL = (() => {'), h.index("if (typeof module !== 'undefined') module.exports = MODEL;")
nucleo = h[a:b]
print('righe del nucleo di calcolo:', nucleo.count('\\n'))
print('funzioni:', ', '.join(sorted(set(re.findall(r'function (\\w+)\\(', nucleo)))))
k = re.search(r'const K = \\{(.*?)\\};', nucleo, re.S).group(1)
print('\\ncostanti K:', ', '.join(x.split(':')[0].strip() for x in re.findall(r'\\b[A-Z0-9]+\\s*:\\s*[^,}]+', k)))
d = re.search(r'const DEF = \\{(.*?)\\};', h, re.S).group(1)
print('\\ndati dell\\'atleta e della bici (DEF):', d[:600], '…')"""),
M("""### Il modello B (fisiologia) in una riga

Dal 5/12 la soglia si calcola dal consumo di ossigeno **misurato** in 275 test incrementali (Zenodo): VO₂ (mL/min) = a + b · watt, con a = 297 + 5,91 · massa e b = 10,82. La soglia è la potenza a cui il VO₂ arriva alla frazione sostenibile del VO₂max:

**soglia = (frazione · VO₂max · massa − a) / b**

Esempio con i valori di un ciclista di riferimento (VO₂max 62,6, 73 kg, frazione 80%):"""),
C("""import json
z = json.load(open('test/zenodo-b2.json', encoding='utf-8'))
massa, vo2max, frazione = 73, 62.6, 0.80
a, b = 297 + 5.91 * massa, 10.82
soglia = (frazione * vo2max * massa - a) / b
print(f"consumo fisso a = {a:.0f} mL/min, costo b = {b} mL/min per W (Zenodo: mediana {z['b_mL_min_W'][2]})")
print(f"soglia = ({frazione} × {vo2max} × {massa} − {a:.0f}) / {b} = {soglia:.0f} W")
print("efficienza lorda alla soglia:", round(soglia / ((a + b * soglia) / 60 * 20.9) * 100, 1), "%")"""),
M("""## 3. I muscoli copiati da OpenSim

**OpenSim** è un programma dell'Università di Stanford che simula il corpo come ossa (segmenti), articolazioni e muscoli. Il modello usato da Clancy 2023 ha 40 muscoli per gamba. Da quei modelli abbiamo **copiato**:
- per ogni muscolo: forza massima (`F0`), lunghezza ottimale delle fibre (`l0`), lunghezza del tendine a riposo (`lts`), angolo delle fibre (`pen`), velocità massima (`vmax`);
- la **lunghezza** del muscolo-tendine come formula (polinomio) degli angoli di anca, ginocchio e caviglia: il **braccio di leva** è quanto la lunghezza cambia ruotando l'articolazione.

File: `test/muscoli-opensim.json` (parametri e formule), `test/libreria-opensim.json` (i 16 ciclisti misurati, ogni 5° di pedivella), `test/fibre-opensim.json` (quota media di fibre lente per muscolo)."""),
C("""import json, numpy as np
MO = json.load(open('test/muscoli-opensim.json', encoding='utf-8'))
v = MO['muscles']['vaslat140']
print('vasto laterale:', {k: v[k] for k in ('F0', 'l0', 'lts', 'pen', 'vmax', 'joints')})
L = lambda q: sum(c * q ** e[0] for e, c in zip(v['terms'], v['coef']))
for g in (20, 60, 100):
    q = np.radians(g); r = -(L(q + 1e-5) - L(q - 1e-5)) / 2e-5
    print(f"ginocchio {g:3d}°: lunghezza muscolo-tendine {L(q) * 1000:5.0f} mm, braccio di leva {abs(r) * 1000:4.1f} mm")
lib = json.load(open('test/libreria-opensim.json', encoding='utf-8'))['ciclisti']
print('\\nlibreria:', len(lib), 'ciclisti; voci per ciclista:', list(lib['P06']))"""),
M("""## 4. Come lavora Moco

**Moco** (dentro OpenSim) risolve un problema di *controllo ottimo*: trova le attivazioni dei muscoli che riproducono il movimento misurato e le forze ai pedali **col minimo sforzo**. Non sa niente di ciclismo: cerca la combinazione di muscoli più "economica" che fa quel movimento.

- **MocoInverse** (quello di Clancy, criterio J2): il movimento è dato, Moco sceglie i muscoli. È quello che usiamo.
- **Moco predittivo**: Moco sceglie anche il movimento (in sospeso).
- Tecnicamente divide il giro in tanti istanti e risolve un unico grande problema di ottimizzazione (collocazione diretta, programma **Ipopt**): ogni "iterazione" migliora la soluzione; si ferma quando le condizioni di ottimo sono soddisfatte (*convergenza*).

La nostra catena:
1. `test/moco_pilota.py` costruisce il problema di un ciclista (o di un esperimento: sella spostata, carico diverso) e lancia Moco;
2. `test/moco_coda.py` fa girare un lavoro alla volta, a blocchi di iterazioni, salvando dopo ogni blocco (il PC si può spegnere con il pulsante FERMA);
3. `test/moco_controlli.py` dopo il primo blocco controlla che la somma dei muscoli torni con il pedale (nato dall'errore della rotula);
4. `test/esperimenti_moco.py` calcola la potenza dei 40 muscoli dalla soluzione.

Lo stato della coda (dai file locali in `dati/moco/completo/`):"""),
C("""import json, os
c = 'dati/moco/completo/coda.json'
if os.path.exists(c):
    q = json.load(open(c, encoding='utf-8-sig'))
    print('blocco di iterazioni:', q.get('blocco'), '· massimo per lavoro:', q.get('max_iterazioni'))
    for j in q['lavori']:
        s = os.path.join('dati/moco/completo', j['id'], 'stato.json')
        st = json.load(open(s, encoding='utf-8-sig')) if os.path.exists(s) else {}
        print(f"  {j['id']:24s} iterazioni {st.get('iterazioni', 0):4d}  esito: {(st.get('esito') or 'in coda')[:70]}")
    print('\\nsospesa' if not os.path.exists('dati/moco/completo/coda.lock') else '\\nin esecuzione')
else: print('dati Moco non presenti in questa copia (cartella dati/ esclusa da git)')"""),
M("""## 5. Dove si salvano i dati (non c'è un server)

Il banco **non ha un database su un server**: è una scelta (GDPR) e un limite di GitHub Pages. I dati stanno in tre posti:

1. **Nel browser dell'utente** (`localStorage`: una piccola memoria per sito, che resta solo su quel computer). Chiavi usate dalla pagina:
2. **Nei file del repository** (`.json`): risultati delle analisi e registro delle ipotesi `lab/ipotesi.json` (il "database" del laboratorio).
3. **Nei file dell'utente**: il codice atleta `cfg1-…` e l'esportazione JSON/CSV, che l'utente conserva e ricarica."""),
C("""import re
h = open('index.html', encoding='utf-8').read() + open('i18n.js', encoding='utf-8').read() + open('lab.html', encoding='utf-8').read()
chiavi = sorted(set(re.findall(r"localStorage\\.(?:get|set)Item\\('([\\w-]+)'", h)))
print('chiavi in localStorage:', ', '.join(chiavi))"""),
M("""### Interrogare i dati (le "query")

Con un file JSON una *query* è un filtro scritto in Python. Esempi sul registro delle ipotesi e sulla libreria di OpenSim:"""),
C("""import json, collections
d = json.load(open('lab/ipotesi.json', encoding='utf-8'))
print('ipotesi per stato:', dict(collections.Counter(n['stato'] for n in d['nodi'])))
print('\\nda fare, con lo scopo:')
nomi = {s['id']: s['t'] for s in d['scopi']}
for n in d['nodi']:
    if n['stato'] == 'da_fare': print(f"  {n['id']:4s} {n['titolo']}  →  {', '.join(n.get('scopi', []))}")
print('\\nusate nella pagina pubblica:', ', '.join(n['id'] for n in d['nodi'] if n.get('pagina')))"""),
C("""import json, numpy as np
lib = json.load(open('test/libreria-opensim.json', encoding='utf-8'))['ciclisti']
# query: potenza dei vasti (somma di 3 muscoli) a 90° di pedivella, ciclista per ciclista
vasti = ['vasint', 'vaslat140', 'vasmed']; i = 90 // 5
riga = {p: sum(lib[p]['muscoli'][m]['W'][i] for m in vasti) for p in lib} if 'W' in next(iter(lib['P06']['muscoli'].values())) else None
if riga:
    for p, w in sorted(riga.items(), key=lambda x: -x[1])[:5]: print(f"{p}: vasti a 90° = {w:6.1f} W  (pedale {lib[p]['pedale_W'][i]:.0f} W)")
else: print('struttura di un muscolo:', list(next(iter(lib['P06']['muscoli'].values())))[:6])"""),
M("""## 6. Le modifiche chiave (dalla storia di Git)

Ogni modifica è un *commit* con data e descrizione. Le più importanti degli ultimi giorni:"""),
C("""import subprocess
log = subprocess.run(['git', 'log', '--date=short', '--pretty=%ad  %s', '-n', '30'], capture_output=True, text=True, encoding='utf-8').stdout
print('\\n'.join(l[:150] for l in log.splitlines()))"""),
M("""## 7. Le prove automatiche

Prima di pubblicare girano le prove:
- `test/ui_test.py` (Playwright: apre davvero la pagina in Chrome, su computer e telefono, nelle 4 lingue, e controlla risultati e assenza di errori);
- `test/profili-pro.js` (5 profili tipo nel loro intervallo), `test/jean-test.js` (le misure di Jean), `test/sprint-validazione.js`;
- per Moco: test "ritrova Clancy" e controlli dopo il primo blocco.

Per rigenerare questo quaderno: `.venv/Scripts/python test/notebook_informatica.py`."""),
]
# traduzioni delle celle di testo (stesso ordine delle celle di testo qui sopra); le celle di codice e i loro risultati restano uguali
NOTA = {"en": "\n\n*Note: the outputs of the code cells print Italian labels; the explanations are translated.*",
        "es": "\n\n*Nota: los resultados de las celdas de código imprimen etiquetas en italiano; las explicaciones están traducidas.*",
        "ca": "\n\n*Nota: els resultats de les cel·les de codi imprimeixen etiquetes en italià; les explicacions estan traduïdes.*"}
TR = {
"en": [
"""# Computing of the biomechanics bench

This notebook explains **how the program is built**: where the files are, what the main functions and variables are, how Moco works, where data is stored and how to query it.
Each part has a plain-language explanation first and then a code cell that **reads the real project files**: the numbers below are not typed by hand.

*For non-programmers:* a **function** is a recipe with ingredients (input data) and a dish (the result); a **variable** is a label on a value; a **JSON file** is a table written as text, readable by any program.""",
"""## 1. The repository map

The *repository* is the project folder with its whole history (Git). The public version is on GitHub and the site is built from there (GitHub Pages).

- **Pages**: `index.html` (simulator), `teoria*.html` (theory, 4 languages), `lab.html` (this lab).
- **Page code**: inside `index.html` (the `MODEL` calculation core), `bike3d.js` (3D figure), `i18n.js` (languages).
- **`test/`**: analysis scripts (Python), model tests (Node.js) and results (`.json`).
- **`lab/`**: hypothesis register and this notebook.
- **`dati/`**: downloaded data and Moco simulations; **not** on GitHub (too large, and downloaded data is kept separate).""",
"""## 2. The calculation core: `MODEL` inside `index.html`

All the calculation runs **in the user's browser**: no data leaves the page (the project's GDPR rule). The core is a block `const MODEL = (() => { … })()` inside `index.html`. Node.js tests extract it with `test/load-model.js`, so page and tests use **the same code**.

Main functions:
| function | what it does |
|---|---|
| `geom(p)` | from person and bike: segment lengths, hip position, foot, pedal |
| `bikeTrunk(p)` | from frame and handlebar geometry: trunk inclination |
| `run(p, opts)` | **the main calculation**: pedalling, muscles, threshold (model B), bike-fit angles |
| `curve(p)`, `sprint(p)` | maximal power at each cadence (still from the old 8-group model) |

**Constants** are in the object `K`; the **athlete and bike data** in `p` (defaults in `DEF`).""",
"""### Model B (physiology) in one line

Since 5/12 the threshold comes from oxygen uptake **measured** in 275 incremental tests (Zenodo): VO₂ (mL/min) = a + b · watts, with a = 297 + 5,91 · mass and b = 10,82. The threshold is the power at which VO₂ reaches the sustainable fraction of VO₂max:

**threshold = (fraction · VO₂max · mass − a) / b**

Example with a reference cyclist's values (VO₂max 62,6, 73 kg, fraction 80%):""",
"""## 3. The muscles copied from OpenSim

**OpenSim** is a Stanford University program that simulates the body as bones (segments), joints and muscles. The model used by Clancy 2023 has 40 muscles per leg. From those models we **copied**:
- for each muscle: maximal force (`F0`), optimal fibre length (`l0`), tendon slack length (`lts`), fibre angle (`pen`), maximal velocity (`vmax`);
- the muscle-tendon **length** as a formula (polynomial) of hip, knee and ankle angles: the **moment arm** is how much the length changes when the joint rotates.

Files: `test/muscoli-opensim.json` (parameters and formulas), `test/libreria-opensim.json` (the 16 measured cyclists, every 5° of crank), `test/fibre-opensim.json` (mean share of slow fibres per muscle).""",
"""## 4. How Moco works

**Moco** (inside OpenSim) solves an *optimal control* problem: it finds the muscle activations that reproduce the measured movement and pedal forces **with minimum effort**. It knows nothing about cycling: it looks for the most "economical" combination of muscles that makes that movement.

- **MocoInverse** (Clancy's, criterion J2): the movement is given, Moco chooses the muscles. This is what we use.
- **Predictive Moco**: Moco also chooses the movement (suspended).
- Technically it splits the revolution into many instants and solves one big optimisation problem (direct collocation, **Ipopt** program): each "iteration" improves the solution; it stops when the optimality conditions are met (*convergence*).

Our chain:
1. `test/moco_pilota.py` builds the problem for a cyclist (or an experiment: saddle moved, different load) and runs Moco;
2. `test/moco_coda.py` runs one job at a time, in blocks of iterations, saving after each block (the PC can be switched off with the STOP button);
3. `test/moco_controlli.py` after the first block checks that the sum of the muscles matches the pedal (born from the kneecap error);
4. `test/esperimenti_moco.py` computes the power of the 40 muscles from the solution.

Queue status (from local files in `dati/moco/completo/`):""",
"""## 5. Where data is stored (there is no server)

The bench **has no database on a server**: it is a choice (GDPR) and a GitHub Pages limit. Data lives in three places:

1. **In the user's browser** (`localStorage`: a small per-site memory that stays only on that computer). Keys used by the page:
2. **In the repository files** (`.json`): analysis results and the hypothesis register `lab/ipotesi.json` (the lab's "database").
3. **In the user's files**: the athlete code `cfg1-…` and the JSON/CSV export, which the user keeps and reloads.""",
"""### Querying the data (the "queries")

With a JSON file a *query* is a filter written in Python. Examples on the hypothesis register and on the OpenSim library:""",
"""## 6. Key changes (from the Git history)

Every change is a *commit* with date and description. The most important of the last days:""",
"""## 7. Automatic tests

Before publishing the tests run:
- `test/ui_test.py` (Playwright: really opens the page in Chrome, on computer and phone, in 4 languages, and checks results and absence of errors);
- `test/profili-pro.js` (5 typical profiles within range), `test/jean-test.js` (Jean's measurements), `test/sprint-validazione.js`;
- for Moco: "find Clancy again" test and checks after the first block.

To regenerate this notebook: `.venv/Scripts/python test/notebook_informatica.py`."""],
"es": [
"""# Informática del banco biomecánico

Este cuaderno explica **cómo está hecho el programa**: dónde están los archivos, cuáles son las funciones y variables principales, cómo trabaja Moco, dónde se guardan los datos y cómo se consultan.
Cada parte tiene primero una explicación con palabras sencillas y luego una celda de código que **lee los archivos reales** del proyecto: los números de abajo no están escritos a mano.

*Para quien no programa:* una **función** es una receta con ingredientes (los datos de entrada) y un plato (el resultado); una **variable** es una etiqueta sobre un valor; un **archivo JSON** es una tabla escrita como texto, legible por cualquier programa.""",
"""## 1. El mapa del repositorio

El *repositorio* es la carpeta del proyecto con toda su historia (Git). La versión pública está en GitHub y el sitio se construye desde allí (GitHub Pages).

- **Páginas**: `index.html` (simulador), `teoria*.html` (teoría, 4 idiomas), `lab.html` (este laboratorio).
- **Código de la página**: dentro de `index.html` (el núcleo de cálculo `MODEL`), `bike3d.js` (figura 3D), `i18n.js` (idiomas).
- **`test/`**: scripts de análisis (Python), pruebas del modelo (Node.js) y resultados (`.json`).
- **`lab/`**: registro de hipótesis y este cuaderno.
- **`dati/`**: datos descargados y simulaciones Moco; **no** está en GitHub (demasiado grande, y los datos descargados se guardan aparte).""",
"""## 2. El núcleo de cálculo: `MODEL` dentro de `index.html`

Todo el cálculo se ejecuta **en el navegador** del usuario: ningún dato sale de la página (regla RGPD del proyecto). El núcleo es un bloque `const MODEL = (() => { … })()` dentro de `index.html`. Las pruebas en Node.js lo extraen con `test/load-model.js`, así página y pruebas usan **el mismo código**.

Funciones principales:
| función | qué hace |
|---|---|
| `geom(p)` | a partir de la persona y la bici: longitudes de los segmentos, posición de la cadera, pie, pedal |
| `bikeTrunk(p)` | a partir de la geometría del cuadro y del manillar: inclinación del tronco |
| `run(p, opts)` | **el cálculo principal**: pedaleo, músculos, umbral (modelo B), ángulos de bike fit |
| `curve(p)`, `sprint(p)` | potencia máxima a cada cadencia (aún del modelo antiguo de 8 grupos) |

Las **constantes** están en el objeto `K`; los **datos del atleta y de la bici** en `p` (valores por defecto en `DEF`).""",
"""### El modelo B (fisiología) en una línea

Desde el 5/12 el umbral se calcula a partir del consumo de oxígeno **medido** en 275 pruebas incrementales (Zenodo): VO₂ (mL/min) = a + b · vatios, con a = 297 + 5,91 · masa y b = 10,82. El umbral es la potencia a la que el VO₂ llega a la fracción sostenible del VO₂max:

**umbral = (fracción · VO₂max · masa − a) / b**

Ejemplo con los valores de un ciclista de referencia (VO₂max 62,6, 73 kg, fracción 80%):""",
"""## 3. Los músculos copiados de OpenSim

**OpenSim** es un programa de la Universidad de Stanford que simula el cuerpo como huesos (segmentos), articulaciones y músculos. El modelo usado por Clancy 2023 tiene 40 músculos por pierna. De esos modelos hemos **copiado**:
- para cada músculo: fuerza máxima (`F0`), longitud óptima de las fibras (`l0`), longitud del tendón en reposo (`lts`), ángulo de las fibras (`pen`), velocidad máxima (`vmax`);
- la **longitud** músculo-tendón como fórmula (polinomio) de los ángulos de cadera, rodilla y tobillo: el **brazo de palanca** es cuánto cambia la longitud al girar la articulación.

Archivos: `test/muscoli-opensim.json` (parámetros y fórmulas), `test/libreria-opensim.json` (los 16 ciclistas medidos, cada 5° de biela), `test/fibre-opensim.json` (cuota media de fibras lentas por músculo).""",
"""## 4. Cómo trabaja Moco

**Moco** (dentro de OpenSim) resuelve un problema de *control óptimo*: encuentra las activaciones de los músculos que reproducen el movimiento medido y las fuerzas en los pedales **con el mínimo esfuerzo**. No sabe nada de ciclismo: busca la combinación de músculos más "económica" que hace ese movimiento.

- **MocoInverse** (el de Clancy, criterio J2): el movimiento está dado, Moco elige los músculos. Es el que usamos.
- **Moco predictivo**: Moco elige también el movimiento (en suspenso).
- Técnicamente divide la vuelta en muchos instantes y resuelve un único gran problema de optimización (colocación directa, programa **Ipopt**): cada "iteración" mejora la solución; se detiene cuando se cumplen las condiciones de óptimo (*convergencia*).

Nuestra cadena:
1. `test/moco_pilota.py` construye el problema de un ciclista (o de un experimento: sillín desplazado, carga distinta) y lanza Moco;
2. `test/moco_coda.py` ejecuta un trabajo cada vez, en bloques de iteraciones, guardando tras cada bloque (el PC se puede apagar con el botón PARAR);
3. `test/moco_controlli.py` tras el primer bloque comprueba que la suma de los músculos cuadra con el pedal (nació del error de la rótula);
4. `test/esperimenti_moco.py` calcula la potencia de los 40 músculos a partir de la solución.

Estado de la cola (de los archivos locales en `dati/moco/completo/`):""",
"""## 5. Dónde se guardan los datos (no hay servidor)

El banco **no tiene una base de datos en un servidor**: es una elección (RGPD) y un límite de GitHub Pages. Los datos están en tres sitios:

1. **En el navegador del usuario** (`localStorage`: una pequeña memoria por sitio, que queda solo en ese ordenador). Claves usadas por la página:
2. **En los archivos del repositorio** (`.json`): resultados de los análisis y el registro de hipótesis `lab/ipotesi.json` (la "base de datos" del laboratorio).
3. **En los archivos del usuario**: el código de atleta `cfg1-…` y la exportación JSON/CSV, que el usuario guarda y vuelve a cargar.""",
"""### Consultar los datos (las "queries")

Con un archivo JSON una *consulta* es un filtro escrito en Python. Ejemplos sobre el registro de hipótesis y sobre la biblioteca de OpenSim:""",
"""## 6. Los cambios clave (de la historia de Git)

Cada cambio es un *commit* con fecha y descripción. Los más importantes de los últimos días:""",
"""## 7. Las pruebas automáticas

Antes de publicar se ejecutan las pruebas:
- `test/ui_test.py` (Playwright: abre de verdad la página en Chrome, en ordenador y teléfono, en los 4 idiomas, y comprueba resultados y ausencia de errores);
- `test/profili-pro.js` (5 perfiles tipo dentro de su rango), `test/jean-test.js` (las medidas de Jean), `test/sprint-validazione.js`;
- para Moco: prueba "reencontrar Clancy" y controles tras el primer bloque.

Para regenerar este cuaderno: `.venv/Scripts/python test/notebook_informatica.py`."""],
"ca": [
"""# Informàtica del banc biomecànic

Aquest quadern explica **com està fet el programa**: on són els fitxers, quines són les funcions i variables principals, com treballa Moco, on es desen les dades i com es consulten.
Cada part té primer una explicació amb paraules senzilles i després una cel·la de codi que **llegeix els fitxers reals** del projecte: els números de sota no estan escrits a mà.

*Per a qui no programa:* una **funció** és una recepta amb ingredients (les dades d’entrada) i un plat (el resultat); una **variable** és una etiqueta sobre un valor; un **fitxer JSON** és una taula escrita com a text, llegible per qualsevol programa.""",
"""## 1. El mapa del repositori

El *repositori* és la carpeta del projecte amb tota la seva història (Git). La versió pública és a GitHub i el lloc es construeix des d’allà (GitHub Pages).

- **Pàgines**: `index.html` (simulador), `teoria*.html` (teoria, 4 llengües), `lab.html` (aquest laboratori).
- **Codi de la pàgina**: dins d’`index.html` (el nucli de càlcul `MODEL`), `bike3d.js` (figura 3D), `i18n.js` (llengües).
- **`test/`**: scripts d’anàlisi (Python), proves del model (Node.js) i resultats (`.json`).
- **`lab/`**: registre d’hipòtesis i aquest quadern.
- **`dati/`**: dades descarregades i simulacions Moco; **no** és a GitHub (massa gran, i les dades descarregades es guarden a part).""",
"""## 2. El nucli de càlcul: `MODEL` dins d’`index.html`

Tot el càlcul s’executa **al navegador** de l’usuari: cap dada surt de la pàgina (regla RGPD del projecte). El nucli és un bloc `const MODEL = (() => { … })()` dins d’`index.html`. Les proves en Node.js l’extreuen amb `test/load-model.js`, així pàgina i proves fan servir **el mateix codi**.

Funcions principals:
| funció | què fa |
|---|---|
| `geom(p)` | a partir de la persona i la bici: longituds dels segments, posició del maluc, peu, pedal |
| `bikeTrunk(p)` | a partir de la geometria del quadre i del manillar: inclinació del tronc |
| `run(p, opts)` | **el càlcul principal**: pedalada, músculs, llindar (model B), angles de bike fit |
| `curve(p)`, `sprint(p)` | potència màxima a cada cadència (encara del model antic de 8 grups) |

Les **constants** són a l’objecte `K`; les **dades de l’atleta i de la bici** a `p` (valors per defecte a `DEF`).""",
"""### El model B (fisiologia) en una línia

Des del 5/12 el llindar es calcula a partir del consum d’oxigen **mesurat** en 275 proves incrementals (Zenodo): VO₂ (mL/min) = a + b · watts, amb a = 297 + 5,91 · massa i b = 10,82. El llindar és la potència a la qual el VO₂ arriba a la fracció sostenible del VO₂max:

**llindar = (fracció · VO₂max · massa − a) / b**

Exemple amb els valors d'un ciclista de referència (VO₂max 62,6, 73 kg, fracció 80%):""",
"""## 3. Els músculs copiats d’OpenSim

**OpenSim** és un programa de la Universitat de Stanford que simula el cos com a ossos (segments), articulacions i músculs. El model que fa servir Clancy 2023 té 40 músculs per cama. D’aquests models hem **copiat**:
- per a cada múscul: força màxima (`F0`), longitud òptima de les fibres (`l0`), longitud del tendó en repòs (`lts`), angle de les fibres (`pen`), velocitat màxima (`vmax`);
- la **longitud** múscul-tendó com a fórmula (polinomi) dels angles de maluc, genoll i turmell: el **braç de palanca** és quant canvia la longitud en girar l’articulació.

Fitxers: `test/muscoli-opensim.json` (paràmetres i fórmules), `test/libreria-opensim.json` (els 16 ciclistes mesurats, cada 5° de biela), `test/fibre-opensim.json` (quota mitjana de fibres lentes per múscul).""",
"""## 4. Com treballa Moco

**Moco** (dins d’OpenSim) resol un problema de *control òptim*: troba les activacions dels músculs que reprodueixen el moviment mesurat i les forces als pedals **amb el mínim esforç**. No sap res de ciclisme: busca la combinació de músculs més "econòmica" que fa aquell moviment.

- **MocoInverse** (el de Clancy, criteri J2): el moviment és donat, Moco tria els músculs. És el que fem servir.
- **Moco predictiu**: Moco tria també el moviment (en suspens).
- Tècnicament divideix la volta en molts instants i resol un únic gran problema d’optimització (col·locació directa, programa **Ipopt**): cada "iteració" millora la solució; s’atura quan es compleixen les condicions d’òptim (*convergència*).

La nostra cadena:
1. `test/moco_pilota.py` construeix el problema d’un ciclista (o d’un experiment: selló desplaçat, càrrega diferent) i llança Moco;
2. `test/moco_coda.py` executa una feina cada vegada, en blocs d’iteracions, desant després de cada bloc (l’ordinador es pot apagar amb el botó ATURA);
3. `test/moco_controlli.py` després del primer bloc comprova que la suma dels músculs quadra amb el pedal (va néixer de l’error de la ròtula);
4. `test/esperimenti_moco.py` calcula la potència dels 40 músculs a partir de la solució.

Estat de la cua (dels fitxers locals a `dati/moco/completo/`):""",
"""## 5. On es desen les dades (no hi ha servidor)

El banc **no té una base de dades en un servidor**: és una elecció (RGPD) i un límit de GitHub Pages. Les dades són en tres llocs:

1. **Al navegador de l’usuari** (`localStorage`: una petita memòria per lloc, que queda només en aquell ordinador). Claus que fa servir la pàgina:
2. **Als fitxers del repositori** (`.json`): resultats de les anàlisis i el registre d’hipòtesis `lab/ipotesi.json` (la "base de dades" del laboratori).
3. **Als fitxers de l’usuari**: el codi d’atleta `cfg1-…` i l’exportació JSON/CSV, que l’usuari guarda i torna a carregar.""",
"""### Consultar les dades (les "queries")

Amb un fitxer JSON una *consulta* és un filtre escrit en Python. Exemples sobre el registre d’hipòtesis i sobre la biblioteca d’OpenSim:""",
"""## 6. Els canvis clau (de la història de Git)

Cada canvi és un *commit* amb data i descripció. Els més importants dels últims dies:""",
"""## 7. Les proves automàtiques

Abans de publicar s’executen les proves:
- `test/ui_test.py` (Playwright: obre de debò la pàgina a Chrome, a l’ordinador i al telèfon, en les 4 llengües, i comprova resultats i absència d’errors);
- `test/profili-pro.js` (5 perfils tipus dins del seu rang), `test/jean-test.js` (les mesures de Jean), `test/sprint-validazione.js`;
- per a Moco: prova "retrobar Clancy" i controls després del primer bloc.

Per regenerar aquest quadern: `.venv/Scripts/python test/notebook_informatica.py`."""]}
import copy
nb = nbf.v4.new_notebook(); nb.cells = celle
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}; nb.metadata["language_info"] = {"name": "python"}
NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": ROOT}}).execute()
os.makedirs(os.path.join(ROOT, "lab"), exist_ok=True)
def scrivi(n, sfx):
    nbf.write(n, os.path.join(ROOT, "lab", f"informatica{sfx}.ipynb"))
    html, _ = HTMLExporter(template_name="lab").from_notebook_node(n)
    open(os.path.join(ROOT, "lab", f"informatica{sfx}.html"), "w", encoding="utf-8").write(html)
scrivi(nb, "")
md = [i for i, c in enumerate(nb.cells) if c.cell_type == "markdown"]
for lg, testi in TR.items():
    assert len(testi) == len(md), (lg, len(testi), len(md))
    n2 = copy.deepcopy(nb)
    for i, t in zip(md, testi): n2.cells[i].source = t + (NOTA[lg] if i == md[0] else "")
    scrivi(n2, "-" + lg)
print("scritti lab/informatica[-en|-es|-ca].ipynb e .html")
