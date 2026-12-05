// Validazione dello sprint a 40 muscoli (test/sprint40.js) sugli stessi studi di test/sprint-validazione.js.
// 1) FORMA (non dipende dalla scala): cadenza ottimale, coppia-cadenza lineare, effetto della pedivella (Martin e Spirduso 2001).
// 2) LIVELLO: forza ∝ massa muscolare della gamba stimata (Lee 2000, modello 2: massa, altezza, sesso, età; validato con risonanza),
//    una sola costante k tarata sugli studi e verificata lasciandone fuori uno alla volta.
// Uso: node test/sprint40_validazione.js
const S = require('./sprint40.js'), M = require('./load-model.js')();
const B = {h: 178, ins: 84, mass: 72, ratio: 1.15, crank: 172.5, saddle: 0.883, trunk: 45, sta: 73, stack: 22, cleat: 0, ankl: 21, thigh: 17.5, mito: 6, slow: 50, age: 35, vo2: 50, cad: 90, cc: 5, lev: 1, ten: 1, act: 1};
const SM = p => 0.244 * p.mass + 7.80 * p.h / 100 + 6.6 * (p.sex ?? 1) - 0.098 * p.age - 3.3;   // Lee 2000, modello 2 (kg; bianchi/ispanici)
function prof(p, sF) { const cs = [70, 85, 100, 115, 130, 145, 160, 180], pw = cs.map(c => S.pmax(p, c, sF).P); let k = pw.indexOf(Math.max(...pw));
  k = Math.min(Math.max(k, 1), cs.length - 2); const [a, b, d] = [pw[k - 1], pw[k], pw[k + 1]], h = cs[k + 1] - cs[k], off = (a - d) / (2 * (a - 2 * b + d)) || 0;
  const T = cs.map((c, i) => [c, pw[i] / (c * 2 * Math.PI / 60)]), mx = T.reduce((s, v) => s + v[0], 0) / T.length, my = T.reduce((s, v) => s + v[1], 0) / T.length;
  const sl = T.reduce((s, v) => s + (v[0] - mx) * (v[1] - my), 0) / T.reduce((s, v) => s + (v[0] - mx) ** 2, 0);
  const ssr = T.reduce((s, v) => s + (v[1] - (my + sl * (v[0] - mx))) ** 2, 0), sst = T.reduce((s, v) => s + (v[1] - my) ** 2, 0);
  return {copt: cs[k] + h * off, pmax: b - (a - d) * off / 4, T0: my - sl * mx, sl, r2: 1 - ssr / sst, pw, cs}; }
const REF = [
  ['Uomini attivi (Martin 1997)', {mass: 78, age: 25}, 1317, 122, 'massa ipotizzata'],
  ['Ciclisti allenati (Martin 2001)', {mass: 74, age: 28, crank: 170}, 1180, 120, 'massa ipotizzata'],
  ['Pistard elite (Dorel 2005)', {h: 180, ins: 85, mass: 85, age: 25}, 1600, 129.8, 'massa ipotizzata'],
  ['Pistard elite (Gardner 2007)', {h: 180, ins: 85, mass: 86.2, age: 25}, 1791, 128, '180 cm, 86,2 kg'],
];
console.log('1) forma e livello grezzo (forza generica di OpenSim)');
const rows = REF.map(([n, o, pm, co, note]) => { const p = {...B, ...o}, r = prof(p, 1); return {n, p, pm, co, note, r, sm: SM(p)}; });
for (const x of rows) console.log(`  ${x.n.padEnd(32)} grezzo ${x.r.pmax.toFixed(0)} W a ${x.r.copt.toFixed(0)} rpm (misurato ${x.pm} W a ${x.co} rpm) · coppia-cadenza r² ${x.r.r2.toFixed(3)}, Tmax ${x.r.T0.toFixed(0)} N·m, rpm a coppia 0 ${(-x.r.T0 / x.r.sl).toFixed(0)} · massa muscolare (Lee) ${x.sm.toFixed(1)} kg · ${x.note}`);
// 2) scala: P = k · (SM / SM_rif) · P_grezza(rif) circa; si stima k con la media dei log, lasciando fuori uno
const SM0 = SM(B), ratio = rows.map(x => x.pm / (x.r.pmax * x.sm / SM0));
console.log('\n2) livello con forza ∝ massa muscolare (Lee 2000) · k');
rows.forEach((x, i) => { const others = ratio.filter((_, j) => j !== i), k = Math.exp(others.reduce((s, v) => s + Math.log(v), 0) / others.length);
  const pred = k * x.r.pmax * x.sm / SM0; console.log(`  ${x.n.padEnd(32)} k (dagli altri) ${k.toFixed(3)} → previsto ${pred.toFixed(0)} W contro ${x.pm} (${((pred / x.pm - 1) * 100).toFixed(1)}%)`); });
const kAll = Math.exp(ratio.reduce((s, v) => s + Math.log(v), 0) / ratio.length); console.log(`  k su tutti: ${kAll.toFixed(3)}`);
console.log('\n3) pedivella (Martin e Spirduso 2001: massimo a 145–170 mm, 120 e 220 mm circa −4%; cadenza ottimale 136 → 110 rpm, da 120 a 220 mm)');
const base = {...B, mass: 74, age: 28}, cr = [120, 145, 170, 195, 220].map(c => [c, prof({...base, crank: c, saddle: base.saddle + (172.5 - c) / 1000 / (base.ins / 100)}, kAll)]);
const best = Math.max(...cr.map(([, r]) => r.pmax));
for (const [c, r] of cr) console.log(`  ${c} mm: ${r.pmax.toFixed(0)} W (${(100 * r.pmax / best).toFixed(1)}%), cadenza ottimale ${r.copt.toFixed(0)} rpm`);
module.exports = {kAll};
