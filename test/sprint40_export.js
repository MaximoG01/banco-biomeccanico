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
  const sole0 = M.K.SOLE, sph0 = M.K.SPH; if (pr.SOLE != null) M.K.SOLE = pr.SOLE; if (pr.SPH != null) M.K.SPH = pr.SPH;   // fase del movimento del piede (°), se data      // inclinazione media del piede (compensazione della caviglia), se data
  if (pr.bacino_mm != null) M.setHO(0.033 - pr.bacino_mm / 1000 / (p.h / 100));   // bacino abbassato sulla sella (mm): anca più bassa
  const r = M.run(p), G = M.geom(p); M.K.SOLE = sole0; M.K.SPH = sph0; M.setHO(0.033);
  const off = Math.atan2(r.P[0].ped[1] - r.P[0].ank[1], r.P[0].ped[0] - r.P[0].ank[0]) - r.P[0].A[2];
  // bacino che si inclina di lato (Clancy: 3–21°): l'anca della gamba che spinge scende lungo il giro, 0 in alto e d al punto morto inferiore,
  // d = semi-larghezza del bacino (9 cm) × sin(inclinazione). Coscia e gamba si ricalcolano dall'anca alla caviglia (stessa caviglia e piede).
  if (pr.inclinazione_bacino_deg) {
    const d = 0.09 * Math.sin(pr.inclinazione_bacino_deg * D); let over = false;
    r.P.forEach((x, i) => { const th = 2 * Math.PI * i / r.P.length, hp = [x.hip[0], x.hip[1] - d * (1 - Math.cos(th)) / 2];
      const dx = x.ank[0] - hp[0], dy = x.ank[1] - hp[1], dist = Math.hypot(dx, dy);
      if (dist > G.Lf + G.Lt - 1e-4) over = true;
      const c = Math.min(1, (G.Lf ** 2 + dist ** 2 - G.Lt ** 2) / (2 * G.Lf * dist)), base = Math.atan2(dy, dx), A0 = base + Math.acos(c);   // ginocchio in avanti
      const kn = [hp[0] + G.Lf * Math.cos(A0), hp[1] + G.Lf * Math.sin(A0)], A1 = Math.atan2(x.ank[1] - kn[1], x.ank[0] - kn[0]);
      const dq0 = A0 - x.A[0]; x.hip = hp; x.knee = kn; x.A = [A0, A1, x.A[2]];
      x.q = [x.q[0] + dq0, A0 - A1, x.A[2] - A1 - Math.PI / 2]; });
    r.over = over;
  }
  out.push({id: pr.id, cad: p.cad, crank: p.crank, mass: p.mass, h: p.h, age: p.age, sex: pr.sex ?? 1, slow: pr.slow ?? 50, studio: pr.studio, misurato: pr.misurato, copt: pr.copt, Lf: G.Lf, Lt: G.Lt, Lfoot: G.Lfoot, off, hip: r.P[0].hip,
    q: r.P.map(x => [x.q[0] - 32.5 * D, x.q[1], x.q[2]]), A: r.P.map(x => x.A), ped: r.P.map(x => x.ped), ank: r.P.map(x => x.ank), knee: r.P.map(x => x.knee), SOLE: pr.SOLE ?? sole0, SPH: pr.SPH ?? sph0, ankl: p.ankl, bacino_mm: pr.bacino_mm ?? 0, inclinazione_bacino_deg: pr.inclinazione_bacino_deg ?? 0, ginocchio_min: Math.min(...r.P.map(x => x.q[1])) * 180 / Math.PI, over: r.over, hipP: r.P.map(x => x.hip)});
}
fs.writeFileSync(process.argv[3], JSON.stringify(out)); console.log('esportate', out.length, 'prove');
