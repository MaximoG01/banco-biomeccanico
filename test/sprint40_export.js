// Esporta dal banco il movimento della gamba per lo sprint a 40 muscoli con il vincolo del pedale (test/sprint40_lp.py).
// Per ogni prova: angoli nella convenzione di OpenSim (anca = banco − 32,5°), angoli assoluti di coscia, gamba e piede, posizioni di anca e
// pedale, lunghezze dei segmenti, massa, cadenza, pedivella. Relazioni verificate sul banco: anca = π − busto + coscia; ginocchio = coscia − gamba;
// caviglia = piede − gamba − π/2.
// Uso: node test/sprint40_export.js <prove.json> <uscita.json>   (prove: [{id, cad, ...misure}])
const fs = require('fs'), M = require('./load-model.js')(), D = Math.PI / 180;
const B = {h: 178, ins: 84, mass: 72, ratio: 1.15, crank: 172.5, saddle: 0.883, trunk: 45, sta: 73, stack: 22, cleat: 0, ankl: 21, thigh: 17.5, mito: 6, slow: 50, age: 35, vo2: 50, cad: 90, cc: 5, lev: 1, ten: 1, act: 1};
const prove = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = [];
for (const pr of prove) {
  const p = {...B, ...pr}; if (pr.cr != null) { p.crank = pr.cr; p.saddle = B.saddle + (172.5 - pr.cr) / 1000 / (p.ins / 100); }
  const sole0 = M.K.SOLE; if (pr.SOLE != null) M.K.SOLE = pr.SOLE;      // inclinazione media del piede (compensazione della caviglia), se data
  if (pr.bacino_mm != null) M.setHO(0.033 - pr.bacino_mm / 1000 / (p.h / 100));   // bacino abbassato sulla sella (mm): anca più bassa
  const r = M.run(p), G = M.geom(p); M.K.SOLE = sole0; M.setHO(0.033);
  const off = Math.atan2(r.P[0].ped[1] - r.P[0].ank[1], r.P[0].ped[0] - r.P[0].ank[0]) - r.P[0].A[2];
  out.push({id: pr.id, cad: p.cad, crank: p.crank, mass: p.mass, h: p.h, age: p.age, sex: pr.sex ?? 1, slow: pr.slow ?? 50, studio: pr.studio, misurato: pr.misurato, copt: pr.copt, Lf: G.Lf, Lt: G.Lt, Lfoot: G.Lfoot, off, hip: r.P[0].hip,
    q: r.P.map(x => [x.q[0] - 32.5 * D, x.q[1], x.q[2]]), A: r.P.map(x => x.A), ped: r.P.map(x => x.ped), ank: r.P.map(x => x.ank), knee: r.P.map(x => x.knee), SOLE: pr.SOLE ?? sole0, bacino_mm: pr.bacino_mm ?? 0, ginocchio_min: Math.min(...r.P.map(x => x.q[1])) * 180 / Math.PI, over: r.over});
}
fs.writeFileSync(process.argv[3], JSON.stringify(out)); console.log('esportate', out.length, 'prove');
