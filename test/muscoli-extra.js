// Prova: gruppi muscolari in più (capo breve del bicipite femorale, grande adduttore) contro il modello attuale.
// Si adottano solo se la validazione non peggiora (quota dei vasti verso il 32% di OpenSim, profili, sprint, coppia di Clancy).
// Uso: node test/muscoli-extra.js            (stampa anche la stringa MODVAR da passare agli altri test)
const { execFileSync } = require('child_process');
const ADD = [
  // Ward et al. 2009 (PCSA 5,1 cm², fibre 11 cm); Johnson 1973 (bicipite femorale ~67% tipo I); flessore del solo ginocchio
  { id: 'bfsh', st: 0.67, co: 1, n: 'Bicipite femorale, capo breve', c: [0, -0.025, 0], s: [null, [60, 0.30], null], g: 0.9, pen: 23, Ls: 0.10, L0: 0.11, Le: 0.11, A: 13, col: '#9c27b0' },
  // Ward et al. 2009 (PCSA 20,5 cm², fibre 14 cm); parte posteriore: estensore dell'anca, braccio maggiore con l'anca flessa
  { id: 'addm', st: 0.55, n: 'Grande adduttore', c: [0.045, 0, 0], s: [[60, 0.30], null, null], g: 0.9, pen: 5, Ls: 0.06, L0: 0.13, Le: 0.13, A: 45, col: '#5d4037' },
];
const MODVAR = JSON.stringify({ ADD });
const B = {h: 178, ins: 84, mass: 72, ratio: 1.15, crank: 172.5, saddle: 0.883, trunk: 45, sta: 73, stack: 22, cleat: 0, ankl: 21, thigh: 17.5, mito: 6, slow: 50, age: 35, vo2: 50, cad: 90, cc: 5, lev: 1, ten: 1, act: 1};
for (const [lab, mv] of [['attuale (8 gruppi)', ''], ['con bicipite capo breve e grande adduttore', MODVAR]]) {
  if (mv) process.env.MODVAR = mv; else delete process.env.MODVAR;
  delete require.cache[require.resolve('./load-model.js')];
  const M = require('./load-model.js')(), r = M.run(B), t = r.mpow.reduce((a, b) => a + Math.max(0, b), 0), s = M.sprint(B);
  console.log(`\n${lab}: soglia ${r.Pthr.toFixed(0)} W, efficienza ${(r.GE * 100).toFixed(1)}%, sprint ${s[1].toFixed(0)} W a ${s[0]} rpm, coppia minima ${Math.min(...r.leg.map(l => l.pw)).toFixed(0)} W, indice di efficacia ${(r.IE * 100).toFixed(0)}%`);
  console.log('  lavoro positivo per muscolo: ' + r.ms.map((m, k) => `${m.id} ${(100 * Math.max(0, r.mpow[k]) / t).toFixed(0)}%`).join(' · '));
}
console.log('\nMODVAR per gli altri test:\n' + MODVAR);
