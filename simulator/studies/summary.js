// Speed, torque and inertia summary for the electrical side: direct drive against 3:1 geared, both with the 140 mm wheel.
const M = require('../model.js');
const base = { pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 2.5, areaRatio: 1, nozzleCoef: 1, radiusMm: 140, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 10.5, loadElemOhmEq: 1, rotorMassKg: 0, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
// inertia from the CAD reports (Nylon 12 at 990 kg/m3): equivalent disc mass at the wheel shaft, and the output gear on the generator shaft
const layouts = { 'direct': { gearRatio: 1, rotorMassKg: 0.4878502, genInertia: 0 }, 'geared 3:1': { gearRatio: 3, rotorMassKg: 0.4873614, genInertia: 0.000201 } };
const f = (x, n = 0) => x.toFixed(n);
for (const [lossName, loss] of [['no losses', {}], ['illustrative losses', { nozzleCoef: 0.9, bucketCoef: 0.7, gearEff: 0.9 }]]) for (const [name, lay] of Object.entries(layouts)) {
  let top = null;
  for (let th = 1.2; th <= 6.0001; th += 0.1) {
    const cfg = { ...base, ...lay, ...loss, throatMm: +th.toFixed(2) };
    const o = bank[M.bestLoad(cfg, bank, 'energy', true)];
    const r = M.simulate({ ...cfg, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.01 });
    if (M.ratingExcess(r) > 0) continue;
    if (!top || r.score.avgW > top.r.score.avgW) top = { cfg: { ...cfg, loadOhm: o.ohm }, r, o };
  }
  const { cfg, r, o } = top, g = cfg.gearRatio;
  const at = (s) => Math.min(r.t.length - 1, Math.round(s / r.dt));
  const target = 0.9 * r.match.opRpm; let t90 = null;
  for (let k = 0; k < r.t.length; k++) if (r.rpmGen[k] >= target) { t90 = r.t[k]; break; }
  console.log(`\n--- ${name} | 225 psi, no regulator | ${lossName}`);
  console.log(`  throat ${cfg.throatMm} mm | load ${f(cfg.loadOhm, 2)} ohm (${o.label}) | avg ${f(r.score.avgW)} W | best 1 s ${f(r.score.peak1s)} W`);
  console.log(`  generator rpm: peak ${f(r.limits.rpmPeak)} | 1 s ${f(r.rpmGen[at(1)])} | 10 s ${f(r.rpmGen[at(10)])} | 20 s ${f(r.rpmGen[at(20)])} | 30 s ${f(r.rpmGen[at(30)])}`);
  console.log(`  wheel rpm: peak ${f(r.limits.rpmPeak * g)} | 30 s ${f(r.rpmGen[at(30)] * g)}`);
  console.log(`  stall torque at start: ${f(r.start.stallTorque, 2)} N m at the generator shaft = ${f(r.start.stallTorque / g / (g === 1 ? 1 : cfg.gearEff), 2)} N m at the wheel shaft | running torque ${f(r.match.opTorque, 2)} N m at ${f(r.match.opRpm)} rpm (generator)`);
  console.log(`  no-load speed at start pressure: generator ${f(r.start.runawayRpmGen)} rpm, wheel ${f(r.start.runawayRpmGen * g)} rpm`);
  console.log(`  volts 1 s ${f(r.volts[at(1)], 1)} -> 30 s ${f(r.volts[at(30)], 1)} | amps peak ${f(r.limits.iPeak, 2)} -> 30 s ${f(r.amps[at(30)], 2)}`);
  console.log(`  inertia at the generator shaft ${f(r.totals.inertia, 5)} kg m2 | time to 90 % of operating speed ${t90 === null ? 'n/a' : f(t90, 2) + ' s'}`);
}
