// Which layout / radius / throat scores best? Load is re-picked from the load bank for every case.
const M = require('../model.js');
const base = { pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 2.5, areaRatio: 1, nozzleCoef: 1, radiusMm: 140, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 10.5, loadElemOhmEq: 1, rotorMassKg: 0, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
function best(over, ratings, goal) {
  let top = null;
  for (let th = 1.0; th <= 7.0001; th += 0.1) {
    const cfg = { ...base, ...over, throatMm: +th.toFixed(2) };
    cfg.regPsig = cfg.pStartPsig;
    const o = bank[M.bestLoad(cfg, bank, goal, ratings)];
    const r = M.simulate({ ...cfg, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.02 });
    if (ratings && M.ratingExcess(r) > 0) continue;
    const v = goal === 'peak' ? r.score.peak1s : r.score.avgW;
    if (!top || v > top.v) top = { v, th: cfg.throatMm, ohm: o.ohm, label: o.label, r, cfg };
  }
  return top;
}
const fmt = (x, n = 0) => (x === undefined || x === null) ? '   -' : x.toFixed(n).padStart(6);
const losses = { ideal: {}, lossy: { nozzleCoef: 0.9, bucketCoef: 0.7, gearEff: 0.9, reentryCoef: 0.7 } };
const layouts = [
  ['direct r140 1 pass', { gearRatio: 1, radiusMm: 140, passes: 1 }],
  ['direct r140 2 pass', { gearRatio: 1, radiusMm: 140, passes: 2 }],
  ['direct r100 1 pass', { gearRatio: 1, radiusMm: 100, passes: 1 }],
  ['gear 2  r80  1 pass', { gearRatio: 2, radiusMm: 80, passes: 1 }],
  ['gear 2  r140 1 pass', { gearRatio: 2, radiusMm: 140, passes: 1 }],
  ['gear 3  r140 1 pass', { gearRatio: 3, radiusMm: 140, passes: 1 }],
  ['gear 4  r140 1 pass', { gearRatio: 4, radiusMm: 140, passes: 1 }],
  ['gear 4  r80  1 pass', { gearRatio: 4, radiusMm: 80, passes: 1 }],
];
for (const [lossName, loss] of Object.entries(losses)) for (const supply of [{ pStartPsig: 225, tanks: 1 }, { pStartPsig: 125, tanks: 1 }, { pStartPsig: 225, tanks: 2 }]) for (const ratings of [true, false]) {
  console.log(`\n=== ${lossName} | ${supply.pStartPsig} psi x ${supply.tanks} tank | ratings ${ratings ? 'respected' : 'ignored'} | goal 30 s average`);
  console.log('layout               throat  ohm    avgW  peakW  rpmPk  Apk  usedKg pEnd');
  for (const [name, lay] of layouts) {
    const t = best({ ...supply, ...lay, ...loss }, ratings, 'energy');
    if (!t) { console.log(name.padEnd(20), 'no throat inside ratings'); continue; }
    const r = t.r;
    console.log(name.padEnd(20), fmt(t.th, 1), fmt(t.ohm, 2), fmt(r.score.avgW), fmt(r.score.peak1s), fmt(r.limits.rpmPeak), fmt(r.limits.iPeak, 1), fmt(r.totals.airUsedKg, 2), fmt(r.totals.pEndPsig));
  }
}
