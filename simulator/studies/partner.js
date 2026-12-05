// Numbers for the electrical side: direct drive, 140 mm jet radius, Baldor 1 hp.
const M = require('../model.js');
const base = { pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1, nozzles: 1, throatMm: 2.9, areaRatio: 1, nozzleCoef: 1, radiusMm: 140, passes: 1, jetAngleDeg: 15, bucketAngleDeg: 15, bucketCoef: 1, reentryCoef: 1, windageCm: 0, gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 8.33, loadElemOhmEq: 1, rotorMassKg: 0.488, genInertia: 0, frictionNm: 0, durationS: 30 };
const bank = M.loadBankOptions();
const lossy = { nozzleCoef: 0.9, bucketCoef: 0.7 };
const f = (x, n = 0) => x.toFixed(n);
function show(label, over, pickThroat) {
  let cfg = { ...base, ...over };
  if (pickThroat) {
    let top = null;
    for (let th = 1.4; th <= 8.0001; th += 0.1) {
      const c = { ...cfg, throatMm: +th.toFixed(2) };
      const o = bank[M.bestLoad(c, bank, 'energy', true)];
      const r = M.simulate({ ...c, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, { dt: 0.02 });
      if (M.ratingExcess(r) > 0) continue;
      if (!top || r.score.avgW > top.r.score.avgW) top = { c: { ...c, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq }, o, r };
    }
    cfg = top.c;
  } else {
    const o = bank[M.bestLoad(cfg, bank, 'energy', true)];
    cfg = { ...cfg, loadOhm: o.ohm, loadElemOhmEq: o.elemOhmEq };
  }
  const o = bank.find((b) => Math.abs(b.ohm - cfg.loadOhm) < 1e-6);
  const r = M.simulate(cfg, { dt: 0.01 });
  const N = r.t.length;
  const at = (s) => Math.min(N - 1, Math.round(s / r.dt));
  console.log(`\n--- ${label}`);
  console.log(`  throat ${cfg.throatMm} mm | regulator ${cfg.regPsig >= cfg.pStartPsig ? 'none' : cfg.regPsig + ' psig'} | load ${f(cfg.loadOhm, 2)} ohm (${o ? o.label : '?'}) | inside ratings: ${M.ratingExcess(r) === 0}`);
  console.log(`  score: avg ${f(r.score.avgW)} W, best 1 s ${f(r.score.peak1s)} W | air used ${f(r.totals.airUsedKg, 2)} kg of ${f(r.totals.airUsableKg, 2)} | tank at end ${f(r.totals.pEndPsig)} psig`);
  console.log(`  rpm: peak ${f(r.limits.rpmPeak)} | at 1 s ${f(r.rpmGen[at(1)])} | 10 s ${f(r.rpmGen[at(10)])} | 20 s ${f(r.rpmGen[at(20)])} | 30 s ${f(r.rpmGen[at(30)])}`);
  console.log(`  volts at load: 1 s ${f(r.volts[at(1)], 1)} | 30 s ${f(r.volts[at(30)], 1)} ; amps: peak ${f(r.limits.iPeak, 2)} | 30 s ${f(r.amps[at(30)], 2)}`);
  console.log(`  stall torque at start ${f(r.start.stallTorque, 2)} N m (generator needs ${f(r.start.staticTorque, 2)} to break away) | torque at the operating point ${f(r.match.opTorque, 2)} N m at ${f(r.match.opRpm)} rpm`);
  console.log(`  no-load (open circuit) speed at start pressure ${f(r.start.runawayRpmGen)} rpm = blade speed ${f(r.start.runawayBladeSpeed)} m/s | jet speed ${f(r.start.jetSpeed)} m/s | flow at start ${f(r.start.flowGs, 1)} g/s`);
  // time to reach 90 % of the first operating speed
  const target = 0.9 * r.match.opRpm; let t90 = null;
  for (let k = 0; k < N; k++) if (r.rpmGen[k] >= target) { t90 = r.t[k]; break; }
  console.log(`  inertia used ${f(r.totals.inertia, 5)} kg m2 | time to 90 % of operating speed ${t90 === null ? 'n/a' : f(t90, 2) + ' s'}`);
}
show('225 psi, no regulator, no losses', {}, true);
show('225 psi, no regulator, illustrative losses', { ...lossy }, true);
for (const reg of [45, 60, 90, 120]) { show(`225 psi, regulator ${reg} psig, no losses`, { regPsig: reg }, true); show(`225 psi, regulator ${reg} psig, illustrative losses`, { regPsig: reg, ...lossy }, true); }
show('125 psi, no regulator, no losses', { pStartPsig: 125, regPsig: 125 }, true);
show('125 psi, no regulator, illustrative losses', { pStartPsig: 125, regPsig: 125, ...lossy }, true);
// hose sensitivity for a regulated case
for (const L of [3, 7.6]) show(`225 psi, regulator 90 psig, hose ${L} m of 6.35 mm bore, no losses`, { regPsig: 90, hoseLenM: L }, true);
for (const L of [3, 7.6]) show(`225 psi, regulator 45 psig, hose ${L} m of 6.35 mm bore, no losses`, { regPsig: 45, hoseLenM: L }, true);
