// Test fissato prima (CLAUDE.md, prossimi passi 1): con le misure vere di Jean e SENZA ritoccare altro,
// il banco deve stare entro ±10% dei suoi watt. Sprint: 1356 W in piedi → da seduto 1356/1,07–1356/1,03; soglia 273 W.
// Misure: 174 cm, cavallo 82,5 cm, 73 kg, 38 anni, coscia 58 cm (circonferenza). Il resto è il predefinito della pagina.
const M = require('./load-model.js')();
const DEF = {h:178,ins:84,mass:72,ratio:1.15,crank:172.5,saddle:0.883,trunk:45,sta:72,stack:22,cleat:0,ankl:21,thigh:17.5,mito:6,slow:50,age:35,vo2:50,cad:90,cc:5,lev:1,ten:1,act:1,geo:1,fstack:560,freach:393,hta:73.25,spc:20,stem:100,stema:-6,barr:80,sh:742,setback:65,staF:73.5,bard:125,hand:0};
const J = {h: 174, ins: 82.5, mass: 73, age: 38, thigh: 58 / Math.PI};
const FTP = 273, SPR = [1356 / 1.07, 1356 / 1.03];
const row = (name, p) => { const r = M.run(p), s = M.sprint(p);
  const eF = r.Pthr / FTP - 1, sMid = (SPR[0] + SPR[1]) / 2, eS = s[1] < SPR[0] ? s[1] / SPR[0] - 1 : s[1] > SPR[1] ? s[1] / SPR[1] - 1 : 0;
  console.log(`${name.padEnd(42)} soglia ${r.Pthr.toFixed(0).padStart(4)} W (${(eF * 100).toFixed(1).padStart(5)}%) ${Math.abs(eF) <= 0.1 ? 'OK' : 'FUORI'}` +
    ` | sprint da seduto ${s[1].toFixed(0)} W a ${s[0]} rpm (${(eS * 100).toFixed(1)}% dalla fascia ${SPR[0].toFixed(0)}–${SPR[1].toFixed(0)}) ${Math.abs(eS) <= 0.1 ? 'OK' : 'FUORI'}` +
    ` | frazione ${(r.fthr * 100).toFixed(0)}%, efficienza ${(r.GE * 100).toFixed(1)}%`); return r; };
console.log('Misure di Jean, tutto il resto predefinito (VO₂max 50, fibre lente 50%, capacità aerobica 6%):');
row('sella predefinita (742 mm)', {...DEF, ...J});
row('sella da LeMond (8,83 × cavallo = 728 mm)', {...DEF, ...J, sh: Math.round(8.83 * J.ins)});
console.log('\nSolo per capire (NON fa parte del test): VO₂max che riproduce 273 W con fibre 50% e capacità 6%');
for (const v of [55, 58, 60, 62, 65]) row(`VO₂max ${v}`, {...DEF, ...J, sh: 728, vo2: v});

console.log('\nCalibrazione (come il pulsante della pagina): fibre lente dallo sprint in piedi, poi VO₂max/capacità aerobica dalla soglia');
const P0 = {...DEF, ...J, sh: 728}, all = [];
for (let s = 10; s <= 90; s += 5) all.push([s, M.sprint({...P0, slow: s})[1]]);
const fib = (a, b) => all.filter(x => x[1] >= 1356 / b * 0.95 && x[1] <= 1356 / a * 1.05).map(x => x[0]);
console.log('sprint da seduto per fibre lente:', all.map(x => `${x[0]}%→${x[1].toFixed(0)}`).join(' '));
const st = fib(1.03, 1.07), se = fib(1, 1);
console.log(`fibre lente compatibili: in piedi ${st[0]}–${st.at(-1)}%  |  se fosse da seduto ${se.length ? se[0] + '–' + se.at(-1) + '%' : 'nessuna'}`);
for (const s of [...new Set([st[0], st.at(-1)])]) for (const m of [4.5, 6, 7.5, 9]) {
  let v = 50; for (let k = 0; k < 4; k++) v = Math.min(90, Math.max(25, v * FTP / M.run({...P0, slow: s, mito: m, vo2: v}).Pthr));
  const r = M.run({...P0, slow: s, mito: m, vo2: v}); console.log(`  fibre ${s}%, capacità ${m}% → VO₂max ${v.toFixed(1)}, soglia ${r.Pthr.toFixed(0)} W, frazione ${(r.fthr * 100).toFixed(0)}%`); }
