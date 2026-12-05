// Direct drive against geared, same method for every row: throat and load re-picked, generator ratings respected.
const M = require('../model.js');
const base = { pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 2.5, areaRatio: 1, nozzleCoef: 1, radiusMm: 140, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 10.5, loadElemOhmEq: 1, rotorMassKg: 0, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
const lossy = { nozzleCoef: 0.9, bucketCoef: 0.7, gearEff: 0.9 };
const layouts = [
  ['direct, 140 mm', { gearRatio: 1, radiusMm: 140 }],
  ['geared 2:1, 80 mm (CAD example)', { gearRatio: 2, radiusMm: 80 }],
  ['geared 4:1, 80 mm', { gearRatio: 4, radiusMm: 80 }],
  ['geared 3:1, 140 mm', { gearRatio: 3, radiusMm: 140 }],
];
const supplies = [['225 psi, no regulator', { pStartPsig: 225, regPsig: 225 }], ['225 psi, regulator 90 psig', { pStartPsig: 225, regPsig: 90 }], ['125 psi, no regulator', { pStartPsig: 125, regPsig: 125 }]];
function best(over) {
  let top = null;
  for (let th = 1.2; th <= 8.0001; th += 0.1) {
    const cfg = { ...base, ...over, throatMm: +th.toFixed(2) };
    const o = bank[M.bestLoad(cfg, bank, 'energy', true)];
    const r = M.simulate({ ...cfg, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.02 });
    if (M.ratingExcess(r) > 0) continue;
    if (!top || r.score.avgW > top.r.score.avgW) top = { cfg: { ...cfg, loadOhm: o.ohm }, r };
  }
  return top;
}
const rows = [], series = {};
for (const [lname, loss] of [['no losses', {}], ['illustrative losses', lossy]]) for (const [sname, sup] of supplies) for (const [name, lay] of layouts) {
  const t = best({ ...sup, ...lay, ...loss }); const r = t.r;
  const k = (s) => Math.min(r.t.length - 1, Math.round(s / r.dt));
  rows.push({ losses: lname, supply: sname, layout: name, throat: t.cfg.throatMm, ohm: +t.cfg.loadOhm.toFixed(2), avgW: Math.round(r.score.avgW), peakW: Math.round(r.score.peak1s), wheelRpmPeak: Math.round(r.limits.rpmPeak * t.cfg.gearRatio), bladeSpeed: Math.round(r.limits.bladeSpeedPeak), speedRatio: +(r.peak.speedRatio).toFixed(2), wheelEff: +(r.peak.wheelEfficiency).toFixed(2), airKg: +r.totals.airUsedKg.toFixed(2), stallNm: +r.start.stallTorque.toFixed(2), runawayWheelRpm: Math.round(r.start.runawayRpmGen * t.cfg.gearRatio) });
  if (lname === 'no losses' && sname === '225 psi, no regulator') series[name] = [0, 5, 10, 15, 20, 25, 30].map((s) => Math.round(r.power[k(s)]));
}
console.log(JSON.stringify({ rows, series }));
