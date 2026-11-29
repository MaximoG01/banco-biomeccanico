// Taratura (training) del modello sui dati di Clancy et al. 2023, con test fuori campione.
// Ogni ciclista è simulato con le SUE misure (dai marker: altezza, cavallo, femore/tibia, sella, tubo sella, busto, pedivella,
// ankling) e con la sua massa, cadenza e potenza. Si stimano i pesi di sforzo degli 8 gruppi muscolari e l'anticipo del comando.
// Training: coppia sul pedale di P01–P11 + attivazioni Moco 1–4. Test: P12–P16 e Moco 5–6.
// Uso: node test/gemelli.js <uscita.json>   (MODVAR come negli altri test)
const fs = require('fs'), path = require('path');
const M = require('./load-model.js')();
const T = JSON.parse(fs.readFileSync(path.join(__dirname, 'target-opensim.json'), 'utf8'));
const gfile = path.join(__dirname, 'geometria-ciclisti.json'), useGeo = !process.argv.includes('--senza-misure') && fs.existsSync(gfile);
const GEO = useGeo ? Object.fromEntries(JSON.parse(fs.readFileSync(gfile, 'utf8').replace(/\bNaN\b/g, 'null')).map(g => [g.id, g])) : {};
const EVALS = +process.argv[2] || 300, N = 72, D = Math.PI / 180;
const B = {h: 178, ins: 84, mass: 72, ratio: 1.15, crank: 172.5, saddle: 0.883, trunk: 45, sta: 73, stack: 22, cleat: 0, ankl: 21, thigh: 17.5, mito: 6, slow: 50, age: 35, vo2: 50, cad: 90, cc: 5, lev: 1, ten: 1, act: 1};
M.run(B);
const K0 = {SOLE: M.K.SOLE, SPH: M.K.SPH};
const IDS = ['glut', 'hams', 'vast', 'rf', 'ilio', 'gast', 'sol', 'ta'];
const KEYS = ['h', 'ins', 'ratio', 'saddle', 'sta', 'trunk'];
const med = k => { const v = Object.values(GEO).map(g => g[k]).filter(Number.isFinite).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : B[k]; };
const riderSetup = r => { const g = GEO[r.id], p = {...B, cad: r.cad, crank: r.crank, mass: r.mass || 72}, k = {...K0};
  if (g) { for (const key of KEYS) p[key] = Number.isFinite(g[key]) ? g[key] : med(key);
    // sella e tubo misurati con l'offset dell'anca 0,033 × altezza: si ricalcolano con quello del modello (stessa posizione dell'anca)
    { const H = p.h / 100, ins = p.ins / 100, S = p.saddle * ins, st = p.sta * D, hx = -S * Math.cos(st), hy = S * Math.sin(st) + 0.033 * H - (+process.env.BBUP || 0), ho = (+process.env.HOV || 0.033) * H; // BBUP: movimento centrale vero più in alto del centro del cerchio dei marker (m)
      p.saddle = Math.hypot(hx, hy - ho) / ins; p.sta = Math.atan2(hy - ho, -hx) / D; }
    // piede misurato: lunghezza e angolo della retta caviglia→pedale (phi = suola + beta nel modello)
    if (process.env.SUOLA && Number.isFinite(g.sole)) { p.ankl = g.ankl; k.SOLE = g.sole - M.K.SOLC * (r.cad - 90) / 10; k.SPH = g.sph; } // suola vera dai marker del piede (calcagno, 1° metatarso)
    else if (Number.isFinite(g.footL)) { p.footL = g.footL; const beta = M.geom(p).beta / D; p.ankl = g.phiAmp; k.SOLE = g.phi0 - beta - M.K.SOLC * (r.cad - 90) / 10; k.SPH = g.phiPh; } }
  return {p, k, g}; };

// ---- gemelli digitali: ogni ciclista di Clancy con le sue misure, alla sua potenza; si salvano angoli, attivazioni e lavoro dei muscoli ----
const atPower = (p, watt) => { let lo = 0.01, hi = 1, s = null; for (let i = 0; i < 9; i++) { const a = (lo + hi) / 2; s = M.run(p, {alpha: a, fast: true, ptarget: watt}); if (s.Pavg > watt) hi = a; else lo = a; } return s; };
// VETTORE=1: ogni gemello riceve il SUO vettore di forza misurato sul pedale (test/forze-pedale.json)
const VEC = process.env.VETTORE ? JSON.parse(fs.readFileSync(path.join(__dirname, 'forze-pedale.json'), 'utf8')).riders : null;
const out = {};
for (const r of T.riders) { const {p, k} = riderSetup(r); Object.assign(M.K, k); if (VEC) { M.K.FVEC = 1; M.K.FVR = VEC[r.id]; M.K.QLOG = []; } const s = atPower(p, r.power), D2 = 180 / Math.PI;
  out[r.id] = {q: s.P ? s.P.map(x => x.q.map(v => +(v * D2).toFixed(2))) : M.run(p).P.map(x => x.q.map(v => +(v * D2).toFixed(2))),
    a: Object.fromEntries(M.MUSCLES.map((m, j) => [m.id, s.leg.map(l => +l.mf[j].a.toFixed(4))])), w: Object.fromEntries(M.MUSCLES.map((m, j) => [m.id, +Math.max(0, s.mpow[j]).toFixed(2)])), P: +s.Pavg.toFixed(1), Q: M.K.QLOG ? M.K.QLOG.map(q => q.map(v => +v.toFixed(2))) : null};
  process.stderr.write(r.id + ' '); }
fs.writeFileSync(process.argv[2] || 'gemelli.json', JSON.stringify(out)); console.log('scritto', Object.keys(out).length, 'ciclisti');
