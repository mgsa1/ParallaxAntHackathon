// Supply announced by the organisers on 2026-12-05: tank charged to ~200 psi, regulated to 120 psig,
// 25 ft (7.62 m) of 0.25" polyurethane hose, 1/4" NPT fitting at the motor.
// Not known: whether 0.25" is the hose's inner or outer diameter, the bore of the fitting/coupler,
// regulator droop at flow, and all loss coefficients. Pass the measured hose bore to re-run:
//
//   node simulator/studies/announced_supply.js            # hose bores 4.3, 5.0, 5.5, 6.35 mm
//   node simulator/studies/announced_supply.js 5.8        # one measured bore
//
// For each case the throat and the load-bank value are picked for the best 30 s energy with the
// generator inside its ratings. "illustrative" losses (nozzle 0.9, bucket 0.7, gear 0.9) are not measured.
const M = require('../model.js');
const base = { pStartPsig: 200, tankGal: 15, tanks: 1, regPsig: 120, hoseLenM: 7.62, hoseBoreMm: 6.35, fitBoreMm: 99, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 3, areaRatio: 1, nozzleCoef: 1, radiusMm: 100, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 3, gearEff: 1, generator: 'baldor1', loadOhm: 8.33, loadElemOhmEq: 1, rotorMassKg: 0.32, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
const massEq = (r) => 0.205 * (r / 80) ** 2;   // I = 0.5 m r^2; 0.205 kg-equivalent at r 80 from the geared CAD report
function evalAt(cfg0, th) {
  const c = { ...cfg0, throatMm: +th.toFixed(3) };
  const o = bank[M.bestLoad(c, bank, 'energy', true)];
  const r = M.simulate({ ...c, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.02 });
  return M.ratingExcess(r) > 0 ? null : { th: c.throatMm, o, r };
}
function best(over) {
  const cfg0 = { ...base, ...over }; let top = null;
  for (let th = 1.6; th <= 7.0001; th += 0.2) { const t = evalAt(cfg0, th); if (t && (!top || t.r.score.avgW > top.r.score.avgW)) top = t; }
  if (!top) return null;
  const c0 = top.th;
  for (let th = c0 - 0.2; th <= c0 + 0.2001; th += 0.025) { const t = evalAt(cfg0, th); if (t && t.r.score.avgW > top.r.score.avgW) top = t; }
  return top;
}
const f = (x, n = 0) => x.toFixed(n);
const bores = process.argv[2] ? [Number(process.argv[2])] : [4.3, 5.0, 5.5, 6.35];
const layouts = [
  ['3:1 r100', { gearRatio: 3, radiusMm: 100, rotorMassKg: massEq(100) }],
  ['3:1 r120', { gearRatio: 3, radiusMm: 120, rotorMassKg: massEq(120) }],
  ['4:1 r90', { gearRatio: 4, radiusMm: 90, rotorMassKg: massEq(90) }],
  ['direct r140', { gearRatio: 1, radiusMm: 140, rotorMassKg: 0.488 }],
];
const losses = [['no losses', {}], ['illustrative', { nozzleCoef: 0.9, bucketCoef: 0.7, gearEff: 0.9 }]];
for (const d of bores) {
  console.log(`\n=== hose bore ${d} mm, 25 ft, regulator 120 psig, tank 200 psig`);
  for (const [ll, lo] of losses) {
    console.log(`  -- ${ll}`);
    for (const [nl, no] of layouts) {
      const t = best({ ...lo, ...no, hoseBoreMm: d });
      if (!t) { console.log(`    ${nl.padEnd(12)} no setting inside the ratings`); continue; }
      const r = t.r, N = r.t.length;
      let hold = null; for (let i = 0; i < N; i++) if (r.pTankPsig[i] < 120) { hold = r.t[i]; break; }
      console.log(`    ${nl.padEnd(12)} E ${f(r.score.energyJ / 1000, 1)} kJ | best 1 s ${f(r.score.peak1s)} W | throat ${f(t.th, 2)} mm | load ${f(t.o.ohm, 2)} ohm | at the motor ${f(r.pNozzlePsig[0])} -> ${f(r.pNozzlePsig[N - 1])} psig | flow ${f(r.flowGs[0], 1)} g/s | regulator holds ${hold === null ? '> 30' : f(hold, 1)} s`);
    }
  }
}
