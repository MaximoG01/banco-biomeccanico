// Modello F, prova di recupero (identificabilità), 11/12/2026. Domanda: con il modello della pagina come generatore, dalle grandezze che un ciclista
// può misurare si ritrovano fibre lente, capacità aerobica (mitocondri), coscia e VO2max? Se no nemmeno qui (caso ideale: il modello è "vero"),
// sui ciclisti veri quei parametri non si possono stimare.
// Corpo fisso (178 cm, cavallo 84, 72 kg, 35 anni); parametri nascosti dalle distribuzioni a priori:
//   fibre lente N(50, 15) limitate 15–85 (vasto laterale 15–85%, Simoneau e Bouchard 1989); capacità aerobica U(3, 10)%; circonferenza della coscia
//   N(55, 3,5) cm; VO2max U(40, 80) mL/kg/min.
// Osservabili con il rumore delle misure vere: sprint da seduto ±3%, potenza al VO2max (≈ 5 minuti) ±3%, soglia (FTP) ±3%, cadenza dello sprint ±5 rpm,
// circonferenza della coscia misurata ±1,5 cm, VO2max misurato ±3%.
// Scenari: a) sprint + 5 min + FTP; b) a + coscia misurata; c) b + cadenza dello sprint; d) c + VO2max misurato.
// Stima all'indietro: pesi di verosimiglianza gaussiana sulla tabella delle simulazioni (escluso il caso stesso). Criteri fissati prima:
// un parametro è "stimabile" se la DS a posteriori è ≤ 0,5 della DS a priori e l'intervallo all'80% contiene il vero nel 75–85% dei casi.
// Uso: node test/fenotipo_recupero.js <uscita.json> [N simulazioni=8000] [N casi=300]
const fs = require('fs'), M = require('./load-model.js')();
const H = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8');
const DEF = eval('(' + H.match(/const DEF = (\{[^;]*\});/)[1] + ')');
const out = process.argv[2], N = +(process.argv[3] || 8000), NC = +(process.argv[4] || 300);
let seed = 20261211; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd());
const clip = (v, a, b) => Math.min(b, Math.max(a, v));
const base = {...DEF, sh: Math.round(8.83 * DEF.ins)};
const T = [], t0 = Date.now();
for (let i = 0; i < N; i++) {
  const par = {slow: clip(50 + 15 * gauss(), 15, 85), mito: 3 + 7 * rnd(), circ: 55 + 3.5 * gauss(), vo2: 40 + 40 * rnd()};
  const q = {...base, slow: par.slow, mito: par.mito, thigh: par.circ / Math.PI, vo2: par.vo2};
  const r = M.run(q), s = M.sprint(q);
  T.push({...par, sprint: s[1], cad: s[0], p5: r.Paer, ftp: r.Pthr, frac: r.fthr});
  if ((i + 1) % 500 === 0) console.log(`${i + 1}/${N} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
}
const SC = {a: ['sprint', 'p5', 'ftp'], b: ['sprint', 'p5', 'ftp', 'circ'], c: ['sprint', 'p5', 'ftp', 'circ', 'cad'], d: ['sprint', 'p5', 'ftp', 'circ', 'cad', 'vo2']};
const NOISE = {sprint: x => 0.03 * x, p5: x => 0.03 * x, ftp: x => 0.03 * x, cad: () => 5, circ: () => 1.5, vo2: x => 0.03 * x};
const PAR = ['slow', 'mito', 'circ', 'vo2'];
const priorSD = Object.fromEntries(PAR.map(k => { const v = T.map(t => t[k]), m = v.reduce((a, b) => a + b) / v.length; return [k, Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length)]; }));
const res = {N, NC, priorSD, scenari: {}};
for (const [sc, obs] of Object.entries(SC)) {
  const per = Object.fromEntries(PAR.map(k => [k, {sdRatio: [], cover: 0, truth: [], mean: []}])); let ess = [];
  for (let c = 0; c < NC; c++) {
    const tru = T[c], y = Object.fromEntries(obs.map(k => [k, tru[k] + NOISE[k](tru[k]) * gauss()]));
    const w = new Float64Array(N); let ws = 0;
    for (let i = NC; i < N; i++) { let l = 0; for (const k of obs) l += ((T[i][k] - y[k]) / NOISE[k](y[k])) ** 2; w[i] = Math.exp(-0.5 * l); ws += w[i]; }
    let w2 = 0; for (let i = NC; i < N; i++) w2 += (w[i] / ws) ** 2; ess.push(1 / w2);
    for (const k of PAR) {
      let m = 0; for (let i = NC; i < N; i++) m += w[i] / ws * T[i][k];
      let v = 0; for (let i = NC; i < N; i++) v += w[i] / ws * (T[i][k] - m) ** 2;
      const idx = Array.from({length: N - NC}, (_, j) => j + NC).sort((a, b) => T[a][k] - T[b][k]); let cum = 0, lo = null, hi = null;
      for (const i of idx) { cum += w[i] / ws; if (lo === null && cum >= 0.1) lo = T[i][k]; if (hi === null && cum >= 0.9) { hi = T[i][k]; break; } }
      per[k].sdRatio.push(Math.sqrt(v) / priorSD[k]); per[k].cover += (tru[k] >= lo && tru[k] <= hi) ? 1 : 0; per[k].truth.push(tru[k]); per[k].mean.push(m);
    }
  }
  const med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
  const corr = (a, b) => { const ma = a.reduce((x, y) => x + y) / a.length, mb = b.reduce((x, y) => x + y) / b.length; let sab = 0, sa = 0, sb = 0;
    for (let i = 0; i < a.length; i++) { sab += (a[i] - ma) * (b[i] - mb); sa += (a[i] - ma) ** 2; sb += (b[i] - mb) ** 2; } return sab / Math.sqrt(sa * sb); };
  res.scenari[sc] = {osservabili: obs, ESS_mediano: Math.round(med(ess)), parametri: Object.fromEntries(PAR.map(k => [k, {
    DS_posteriori_su_priori_mediana: +med(per[k].sdRatio).toFixed(2), copertura_80: +(per[k].cover / NC).toFixed(2), r_vero_stimato: +corr(per[k].truth, per[k].mean).toFixed(2),
    stimabile: med(per[k].sdRatio) <= 0.5 && per[k].cover / NC >= 0.75 && per[k].cover / NC <= 0.85}]))};
  console.log(`scenario ${sc} (${obs.join(', ')}), ESS mediano ${res.scenari[sc].ESS_mediano}:`);
  for (const k of PAR) console.log(`   ${k.padEnd(5)} ${JSON.stringify(res.scenari[sc].parametri[k])}`);
}
// correlazioni nella tabella: cosa muove cosa
const cr = (a, b) => { const x = T.map(t => t[a]), y = T.map(t => t[b]), mx = x.reduce((p, q) => p + q) / x.length, my = y.reduce((p, q) => p + q) / y.length;
  let s = 0, sx = 0, sy = 0; for (let i = 0; i < x.length; i++) { s += (x[i] - mx) * (y[i] - my); sx += (x[i] - mx) ** 2; sy += (y[i] - my) ** 2; } return +(s / Math.sqrt(sx * sy)).toFixed(2); };
res.correlazioni = Object.fromEntries(PAR.map(k => [k, Object.fromEntries(['sprint', 'cad', 'p5', 'ftp', 'frac'].map(o => [o, cr(k, o)]))]));
console.log('correlazioni parametro → osservabile:', JSON.stringify(res.correlazioni));
fs.writeFileSync(out, JSON.stringify(res, null, 1));
