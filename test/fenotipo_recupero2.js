// Modello F, prova di recupero 2 (11/12/2026): le fibre si ritrovano se la grandezza del muscolo viene dalle MISURE DEL CORPO (NHANES, test/nhanes_massa_gambe.py)
// invece che dal metro sulla coscia? Nel modello della pagina il muscolo scala con circonferenza² (area = (thigh/17,5)²), quindi l'osservabile è
// "muscolo" = circonferenza² con errore relativo e, in un caso, uno scostamento sistematico che la stima NON conosce. Fissati prima:
//   e) muscolo ±5,5% (NHANES: altezza, peso, sesso, età);  f) ±3,9% (+ polpaccio e vita, uomini magri);  g) ±8% (ipotesi: errore più grande negli atleti);
//   h) ±5,5% ma l'atleta ha il 10% di muscolo in più di quanto dicono le misure (ipotesi dai velocisti, A6: Lee 2000 −19%), la stima non lo sa;
//   i) come e) + cadenza dello sprint.
// Stesso criterio di test/fenotipo_recupero.js: stimabile se DS a posteriori ≤ 0,5 DS a priori e copertura all'80% tra 75 e 85%; in h) si guarda anche lo scarto medio.
// La tabella delle simulazioni si salva in dati/virtuali/tabella_recupero.json (riusata se c'è).
// Uso: node test/fenotipo_recupero2.js <uscita.json> [N=12000] [casi=300]
const fs = require('fs'), path = require('path'), M = require('./load-model.js')();
const H = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8'), DEF = eval('(' + H.match(/const DEF = (\{[^;]*\});/)[1] + ')');
const out = process.argv[2], N = +(process.argv[3] || 12000), NC = +(process.argv[4] || 300), TAB = path.join(__dirname, '..', 'dati', 'virtuali', 'tabella_recupero.json');
let seed = 20261212; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd()), clip = (v, a, b) => Math.min(b, Math.max(a, v));
let T;
if (fs.existsSync(TAB) && JSON.parse(fs.readFileSync(TAB, 'utf8')).length >= N) T = JSON.parse(fs.readFileSync(TAB, 'utf8')).slice(0, N);
else { T = []; const base = {...DEF, sh: Math.round(8.83 * DEF.ins)}, t0 = Date.now();
  for (let i = 0; i < N; i++) { const par = {slow: clip(50 + 15 * gauss(), 15, 85), mito: 3 + 7 * rnd(), circ: 55 + 3.5 * gauss(), vo2: 40 + 40 * rnd()};
    const q = {...base, slow: par.slow, mito: par.mito, thigh: par.circ / Math.PI, vo2: par.vo2}, r = M.run(q), s = M.sprint(q);
    T.push({...par, musc: par.circ ** 2, sprint: s[1], cad: s[0], p5: r.Paer, ftp: r.Pthr});
    if ((i + 1) % 1000 === 0) console.log(`${i + 1}/${N} (${((Date.now() - t0) / 1000).toFixed(0)} s)`); }
  fs.mkdirSync(path.dirname(TAB), {recursive: true}); fs.writeFileSync(TAB, JSON.stringify(T)); }
const rel = s => x => s * x, SC = {
  e: {obs: {sprint: rel(.03), p5: rel(.03), ftp: rel(.03), musc: rel(.055)}, bias: 0},
  f: {obs: {sprint: rel(.03), p5: rel(.03), ftp: rel(.03), musc: rel(.039)}, bias: 0},
  g: {obs: {sprint: rel(.03), p5: rel(.03), ftp: rel(.03), musc: rel(.08)}, bias: 0},
  h: {obs: {sprint: rel(.03), p5: rel(.03), ftp: rel(.03), musc: rel(.055)}, bias: -0.10},     // le misure del corpo dicono il 10% in meno del vero
  i: {obs: {sprint: rel(.03), p5: rel(.03), ftp: rel(.03), musc: rel(.055), cad: () => 5}, bias: 0}};
const PAR = ['slow', 'mito', 'vo2'], sd = k => { const v = T.map(t => t[k]), m = v.reduce((a, b) => a + b) / v.length; return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length); };
const priorSD = Object.fromEntries(PAR.map(k => [k, sd(k)])), med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const corr = (a, b) => { const ma = a.reduce((x, y) => x + y) / a.length, mb = b.reduce((x, y) => x + y) / b.length; let s = 0, sa = 0, sb = 0;
  for (let i = 0; i < a.length; i++) { s += (a[i] - ma) * (b[i] - mb); sa += (a[i] - ma) ** 2; sb += (b[i] - mb) ** 2; } return s / Math.sqrt(sa * sb); };
const res = {N, NC, priorSD, scenari: {}};
for (const [nome, sc] of Object.entries(SC)) {
  const per = Object.fromEntries(PAR.map(k => [k, {r: [], cov: 0, t: [], m: []}])), ess = [];
  for (let c = 0; c < NC; c++) {
    const tru = T[c], y = {};
    for (const [k, f] of Object.entries(sc.obs)) y[k] = (k === 'musc' ? tru[k] * (1 + sc.bias) : tru[k]) + f(tru[k]) * gauss();
    const w = new Float64Array(N); let ws = 0;
    for (let i = NC; i < N; i++) { let l = 0; for (const [k, f] of Object.entries(sc.obs)) l += ((T[i][k] - y[k]) / f(y[k])) ** 2; w[i] = Math.exp(-0.5 * l); ws += w[i]; }
    let w2 = 0; for (let i = NC; i < N; i++) w2 += (w[i] / ws) ** 2; ess.push(1 / w2);
    for (const k of PAR) { let m = 0, v = 0; for (let i = NC; i < N; i++) m += w[i] / ws * T[i][k]; for (let i = NC; i < N; i++) v += w[i] / ws * (T[i][k] - m) ** 2;
      const idx = Array.from({length: N - NC}, (_, j) => j + NC).sort((a, b) => T[a][k] - T[b][k]); let cum = 0, lo = null, hi = null;
      for (const i of idx) { cum += w[i] / ws; if (lo === null && cum >= 0.1) lo = T[i][k]; if (hi === null && cum >= 0.9) { hi = T[i][k]; break; } }
      per[k].r.push(Math.sqrt(v) / priorSD[k]); per[k].cov += tru[k] >= lo && tru[k] <= hi ? 1 : 0; per[k].t.push(tru[k]); per[k].m.push(m); } }
  res.scenari[nome] = {osservabili: Object.keys(sc.obs), scostamento_muscolo: sc.bias, ESS_mediano: Math.round(med(ess)), parametri: Object.fromEntries(PAR.map(k => {
    const d = per[k], cov = d.cov / NC, rr = med(d.r), bias = d.m.reduce((s, v, i) => s + v - d.t[i], 0) / NC;
    return [k, {DS_post_su_prior: +rr.toFixed(2), copertura_80: +cov.toFixed(2), r: +corr(d.t, d.m).toFixed(2), scarto_medio: +bias.toFixed(2), stimabile: rr <= 0.5 && cov >= 0.75 && cov <= 0.85}]; }))};
  console.log(`scenario ${nome} (${Object.keys(sc.obs).join(', ')}; scostamento muscolo ${sc.bias}), ESS ${res.scenari[nome].ESS_mediano}`);
  for (const k of PAR) console.log(`   ${k.padEnd(5)} ${JSON.stringify(res.scenari[nome].parametri[k])}`);
}
fs.writeFileSync(out, JSON.stringify(res, null, 1));
