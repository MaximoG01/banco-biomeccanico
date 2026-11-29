// Atleti virtuali per verificare con DoWhy l'effetto della sella sul modello.
// Ogni atleta: corpo, fisiologia e bici casuali; sella di LeMond (8,83 × cavallo, mm) spostata di d ∈ [−40, +40] mm.
// Esito: variazione della soglia (%) rispetto alla sella di LeMond, e angolo del ginocchio in basso.
// Uso: node test/sella-dataset.js [N] [file.csv]   (MODVAR='{"K":{"FASI":1,...}}' per il modello con le fasi di OpenSim)
const fs = require('fs');
const M = require('./load-model.js')();
const N = +process.argv[2] || 500, out = process.argv[3] || 'sella.csv';
let seed = 777; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const U = (a, b) => a + (b - a) * rnd(), G = (m, s) => { let u = 0; for (let i = 0; i < 12; i++) u += rnd(); return m + s * (u - 6); };
const clip = (x, a, b) => Math.min(b, Math.max(a, x));
const BASE = {ratio: 1.15, lev: 1, ten: 1, act: 1, trunk: 45, stack: 22, cleat: 0, ankl: 21, setback: 65, staF: 73.5, cc: 5, age: 35, mito: 6, vo2: 55};
const rows = [], t0 = Date.now();
for (let n = 0; n < N; n++) {
  const h = clip(G(178, 7), 160, 198), ins = +(h * clip(G(0.472, 0.012), 0.44, 0.50)).toFixed(1);
  const p = {...BASE, h, ins, mass: +(clip(G(22.5, 1.8), 18.5, 28) * (h / 100) ** 2).toFixed(1), crank: [165, 167.5, 170, 172.5, 175][Math.floor(rnd() * 5)],
    thigh: +clip(G(17.5, 1.3), 14, 22).toFixed(1), slow: +clip(G(55, 12), 25, 85).toFixed(0), cad: +U(75, 105).toFixed(0), setback: +U(40, 90).toFixed(0)};
  const sh0 = Math.round(8.83 * ins), d = Math.round(U(-40, 40));
  const r0 = M.run({...p, sh: sh0}), r = M.run({...p, sh: sh0 + d});
  rows.push({h, ins, mass: p.mass, crank: p.crank, thigh: p.thigh, slow: p.slow, cad: p.cad, setback: p.setback, d, alta: Math.max(d, 0), bassa: Math.max(-d, 0),
    knee: r.fit.kneeBDC, knee0: r0.fit.kneeBDC, dftp: 100 * (r.Pthr / r0.Pthr - 1), dge: 100 * (r.GE - r0.GE)});
  if (n % 100 === 99) console.error(`${n + 1}/${N} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
}
const cols = Object.keys(rows[0]);
fs.writeFileSync(out, cols.join(',') + '\n' + rows.map(r => cols.map(c => +(+r[c]).toFixed(4)).join(',')).join('\n') + '\n');
console.log(`scritto ${out}: ${rows.length} righe in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
