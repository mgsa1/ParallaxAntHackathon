// Same comparison, but with a pressure regulator setting as a free variable (ratings respected).
const M = require('../model.js');
const base = { pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 2.5, areaRatio: 1, nozzleCoef: 1, radiusMm: 140, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 10.5, loadElemOhmEq: 1, rotorMassKg: 0, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
const fmt = (x, n = 0) => x.toFixed(n).padStart(6);
const losses = { ideal: {}, lossy: { nozzleCoef: 0.9, bucketCoef: 0.7, gearEff: 0.9, reentryCoef: 0.7 } };
const layouts = [
  ['direct r140 1 pass', { gearRatio: 1, radiusMm: 140, passes: 1 }],
  ['direct r140 2 pass', { gearRatio: 1, radiusMm: 140, passes: 2 }],
  ['gear 2  r140 1 pass', { gearRatio: 2, radiusMm: 140, passes: 1 }],
  ['gear 3  r140 1 pass', { gearRatio: 3, radiusMm: 140, passes: 1 }],
  ['gear 4  r80  1 pass', { gearRatio: 4, radiusMm: 80, passes: 1 }],
];
const t0 = Date.now();
for (const [lossName, loss] of Object.entries(losses)) for (const supply of [{ pStartPsig: 225, tanks: 1 }, { pStartPsig: 125, tanks: 1 }]) {
  console.log(`\n=== ${lossName} | ${supply.pStartPsig} psi x ${supply.tanks} tank | ratings respected | regulator free | goal 30 s average`);
  console.log('layout               reg   throat  ohm    avgW  peakW  rpmPk  Apk  usedKg pEnd');
  for (const [name, lay] of layouts) {
    let top = null;
    for (let reg = 30; reg <= supply.pStartPsig; reg += 15) for (let th = 1.4; th <= 8.0001; th += 0.2) {
      const cfg = { ...base, ...supply, ...lay, ...loss, regPsig: reg, throatMm: +th.toFixed(2) };
      const o = bank[M.bestLoad(cfg, bank, 'energy', true)];
      const r = M.simulate({ ...cfg, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.05 });
      if (M.ratingExcess(r) > 0) continue;
      if (!top || r.score.avgW > top.r.score.avgW) top = { reg, th: cfg.throatMm, ohm: o.ohm, r };
    }
    const r = top.r;
    console.log(name.padEnd(20), fmt(top.reg), fmt(top.th, 1), fmt(top.ohm, 2), fmt(r.score.avgW), fmt(r.score.peak1s), fmt(r.limits.rpmPeak), fmt(r.limits.iPeak, 1), fmt(r.totals.airUsedKg, 2), fmt(r.totals.pEndPsig));
  }
}
console.log('seconds', ((Date.now() - t0) / 1000).toFixed(0));
