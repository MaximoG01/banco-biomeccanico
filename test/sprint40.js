// Sprint (potenza massima sul giro) dai 40 muscoli copiati da OpenSim (test/muscoli-opensim.json: F0, l0, tendine, pennazione, vmax,
// lunghezza muscolo-tendine come polinomio degli angoli). Prototipo prima di portarlo nella pagina.
// Metodo (catena chiusa a un grado di libertà, movimento dato): a velocità costante la potenza media alla pedivella è la somma delle potenze
// dei muscoli (peso e slancio della gamba si annullano sul giro). Ogni muscolo: curve di DeGroote-Fregly 2016 come in Moco (forza-lunghezza
// attiva con larghezza ×1,5 come Clancy, forza-velocità, passiva), tendine rigido, attivazione del primo ordine (15/60 ms). Lo sforzo massimo
// è, per ogni muscolo, la finestra di comando (inizio e durata, passi di 10°) che dà la potenza media più alta: con il movimento dato i
// muscoli non si influenzano, quindi si ottimizzano uno per uno.
// Angoli: dal banco (stessa convenzione di OpenSim per ginocchio e caviglia; anca −32,5°, inclinazione media del bacino).
// Scala: lunghezze ∝ (femore + tibia); forza massima ∝ volume dei muscoli / lunghezza delle fibre.
// Uso: node test/sprint40.js
const fs = require('fs'), path = require('path');
const M = require('./load-model.js')(), MO = JSON.parse(fs.readFileSync(path.join(__dirname, 'muscoli-opensim.json'), 'utf8'));
const D = Math.PI / 180, N = 72;
const B = {h: 178, ins: 84, mass: 72, ratio: 1.15, crank: 172.5, saddle: 0.883, trunk: 45, sta: 73, stack: 22, cleat: 0, ankl: 21, thigh: 17.5, mito: 6, slow: 50, age: 35, vo2: 50, cad: 90, cc: 5, lev: 1, ten: 1, act: 1};
// DeGroote-Fregly 2016
const B1 = [[0.815, 1.055, 0.162, 0.063], [0.433, 0.717, -0.030, 0.200], [0.100, 1.000, 0.354, 0.000]];
const fLa = (l, w = 1.5) => { const x = 1 + (l - 1) / w; return B1.reduce((s, [a, b, c, d]) => s + a * Math.exp(-0.5 * ((x - b) / (c + d * x)) ** 2), 0); };
const fV = v => { const d1 = -0.3211346127989808, d2 = -8.149, d3 = -0.374, d4 = 0.8825327733249912, y = d2 * v + d3; return Math.max(0, d1 * Math.log(y + Math.sqrt(y * y + 1)) + d4); };
const fP = l => { const kPE = 4, e0 = 0.6, lmin = 0.2; const f = (Math.exp(kPE * (l - 1) / e0) - Math.exp(kPE * (lmin - 1) / e0)) / (Math.exp(kPE) - Math.exp(kPE * (lmin - 1) / e0)); return Math.max(0, f); };
const JI = {hip: 0, knee: 1, ankle: 2};
const Lmtu = (m, q) => { const x = m.joints.map(j => q[JI[j]]); return m.terms.reduce((s, e, k) => s + m.coef[k] * e.reduce((pr, ex, i) => pr * x[i] ** ex, 1), 0); };
// cinematica: 72 posizioni della pedivella, angoli in radianti nella convenzione di OpenSim
function kin(p) { const r = M.run(p); return r.P.map(x => [x.q[0] - 32.5 * D, x.q[1], x.q[2]]); }
// potenza massima a una cadenza; sF = scala della forza (volume), restituisce W (due gambe) e la potenza per muscolo
function pmax(p, cad, sF = 1, opt = {}) {
  const Q = kin({...p, cad}), G = M.geom(p), sL = (G.Lf + G.Lt) / MO.seg_media, w = cad * 2 * Math.PI / 60, dt = 2 * Math.PI / N / w;
  const ta = opt.ta ?? 0.015, td = opt.td ?? 0.060, out = {};
  let tot = 0;
  for (const [nm, m] of Object.entries(MO.muscles)) {
    const l0 = m.l0 * sL, lts = m.lts * sL, h = l0 * Math.sin(m.pen), F0 = m.F0 * sF, vmax = m.vmax * l0;
    const L = Q.map(q => Lmtu(m, q) * sL);
    const lm = L.map(x => Math.hypot(Math.max(1e-4, x - lts), h)), ca = L.map((x, i) => Math.max(1e-4, x - lts) / lm[i]);
    const vm = lm.map((_, i) => (lm[(i + 1) % N] - lm[(i - 1 + N) % N]) / (2 * dt)), vL = L.map((_, i) => (L[(i + 1) % N] - L[(i - 1 + N) % N]) / (2 * dt));
    // potenza per attivazione unitaria e potenza passiva, a ogni posizione
    const pa = lm.map((x, i) => F0 * fLa(x / l0) * fV(vm[i] / vmax) * ca[i] * -vL[i]), pp = lm.map((x, i) => F0 * fP(x / l0) * ca[i] * -vL[i]);
    let best = [0, null];
    for (let on = 0; on < 36; on++) for (let len = 0; len <= 36; len++) {
      const u = Array.from({length: N}, (_, i) => len === 36 ? 1 : ((i - on * 2 + N) % N) < len * 2 ? 1 : 0);
      let a = 0.01, s = 0;
      for (let cyc = 0; cyc < 3; cyc++) for (let i = 0; i < N; i++) { const tau = u[i] > a ? ta * (0.5 + 1.5 * a) : td / (0.5 + 1.5 * a); a += (u[i] - a) * (1 - Math.exp(-dt / tau)); a = Math.max(0.01, a); if (cyc === 2) s += a * pa[i] + pp[i]; }
      if (s / N > best[0] || best[1] === null) best = [s / N, [on * 10, len * 10]];
      if (len === 0 && on > 0) continue;
    }
    out[nm] = {W: best[0], fin: best[1]}; tot += best[0];
  }
  return {P: 2 * tot, mus: out};
}
module.exports = {pmax, kin};
if (require.main === module) {
  const t0 = Date.now(), cs = [60, 80, 100, 120, 140, 160], res = cs.map(c => [c, pmax(B, c).P]);
  console.log('predefinito (178 cm, 72 kg), forza generica di OpenSim:', res.map(([c, P]) => `${c} rpm ${P.toFixed(0)} W`).join(' · '), `(${Date.now() - t0} ms)`);
  const r = pmax(B, 120); console.log('a 120 rpm, muscoli principali:', Object.entries(r.mus).sort((a, b) => b[1].W - a[1].W).slice(0, 10).map(([n, v]) => `${n} ${v.W.toFixed(0)} W (${v.fin[0]}°+${v.fin[1]}°)`).join(', '));
}
