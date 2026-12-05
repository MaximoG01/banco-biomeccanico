// Modello B: efficienza lorda del vecchio modello muscolare (quella che la pagina usa oggi per la soglia) contro la retta misurata di Zenodo
// (test/zenodo-b2.json: VO2 = a + b·P, 275 test incrementali). Due domande:
// 1) l'efficienza del modello a ogni potenza sta dentro i ciclisti veri (5–95° percentile)?
// 2) quanto il vecchio modello fa cambiare l'efficienza (e quindi la soglia) spostando la sella? Moco (DoWhy sui 16, esperimento +20)
//    non trova effetti misurabili sul lavoro dei muscoli per watt: se il vecchio modello sposta la soglia, è un effetto non verificato.
// Uso: node test/b_confronto_ge.js
const M = require('./load-model.js')(), Z = require('./zenodo-b2.json');
const DEF = {h:178,ins:84,mass:72,ratio:1.15,crank:172.5,saddle:0.883,trunk:45,sta:72,stack:22,cleat:0,ankl:21,thigh:17.5,mito:6,slow:50,age:35,vo2:50,cad:90,cc:5,lev:1,ten:1,act:1,geo:1,fstack:560,freach:393,hta:73.25,spc:20,stem:100,stema:-6,barr:80,sh:742,setback:65,staF:73.5,bard:125,hand:0};
const PROF = {'Jean (fibre 40, capacità 4,5, VO2max 62,6)': {h:174,ins:82.5,mass:73,age:38,thigh:58/Math.PI,slow:40,mito:4.5,vo2:62.6,sh:728},
  'Amatore': {}, 'Scalatore': {h:172,ins:81,mass:60,slow:70,thigh:16,mito:8.5,vo2:68,cad:90}, 'Velocista': {h:180,ins:84,mass:85,slow:25,thigh:21,mito:5,vo2:55,cad:95,trunk:35},
  'Master 60': {age:60,mass:75,slow:60,thigh:16.5,mito:5.5,vo2:40,cad:85}};
const [a5, , a50, , a95] = Z.a_mL_min, [b5, , b50, , b95] = Z.b_mL_min_W;
const ge = (P, a, b) => P / ((a + b * P) / 60 * 20.9);
// fascia dei ciclisti veri a una potenza: a e b sono correlati (r −0,59), quindi si prendono le combinazioni estreme plausibili come limite largo
const band = P => [ge(P, a95, b50), ge(P, a50, b50), ge(P, a5, b50)];
const out = {};
for (const [name, x] of Object.entries(PROF)) {
  const p = {...DEF, ...x}, r = M.run(p), rows = [];
  for (const al of [0.06, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]) { const s = M.run(p, {alpha: al}); if (s.Pavg > 60) rows.push([s.Pavg, s.GE]); }
  console.log(`\n${name}: soglia ${r.Pthr.toFixed(0)} W, efficienza alla soglia ${(r.GE * 100).toFixed(1)}% (Zenodo a quella potenza: mediana ${(band(r.Pthr)[1] * 100).toFixed(1)}%, fascia ${(band(r.Pthr)[0] * 100).toFixed(1)}–${(band(r.Pthr)[2] * 100).toFixed(1)}%)`);
  for (const [P, g] of rows) { const [lo, md, hi] = band(P); console.log(`   ${P.toFixed(0).padStart(4)} W: modello ${(g * 100).toFixed(1)}% · Zenodo ${(md * 100).toFixed(1)}% (${(lo * 100).toFixed(1)}–${(hi * 100).toFixed(1)}) ${g < lo || g > hi ? 'FUORI' : ''}`); }
  const sad = [-20, 0, 20].map(d => { const q = M.run({...p, sh: p.sh + d}); return [d, q.Pthr, q.GE]; });
  console.log(`   sella −20/0/+20 mm (stesso VO2max): soglia ${sad.map(s => s[1].toFixed(0)).join(' / ')} W, efficienza ${sad.map(s => (s[2] * 100).toFixed(2)).join(' / ')}%`);
  out[name] = {soglia: r.Pthr, GE: r.GE, curva: rows, sella: sad};
}
require('fs').writeFileSync(require('path').join(__dirname, 'b-confronto-ge.json'), JSON.stringify(out, null, 1));
