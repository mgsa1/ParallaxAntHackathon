// Checks of the physics model against closed-form results. Run: node simulator/model.test.js
'use strict';
const M = require('./model.js');
const { P_ATM, PSI, R_AIR, CP } = M.constants;

let failed = 0;
function check(name, got, want, tolRel) {
  const ok = Math.abs(got - want) <= Math.abs(want) * tolRel + 1e-12;
  if (!ok) failed++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: got ${Number(got.toPrecision(6))}, want ${Number(want.toPrecision(6))} (±${tolRel * 100}%)`);
}
function truthy(name, cond, detail) {
  if (!cond) failed++;
  console.log(`${cond ? 'ok  ' : 'FAIL'} ${name}${detail ? ': ' + detail : ''}`);
}

const base = {
  pStartPsig: 225, tankGal: 15, tanks: 1, regPsig: 225, hoseLenM: 0, hoseBoreMm: 6.35, fitBoreMm: 8, airTempC: 20, polyN: 1,
  nozzles: 1, throatMm: 3, areaRatio: 1, nozzleCoef: 1,
  radiusMm: 150, passes: 1, jetAngleDeg: 0, bucketAngleDeg: 0, bucketCoef: 1, reentryCoef: 1, windageCm: 0,
  gearRatio: 1, gearEff: 1, generator: 'baldor1', loadOhm: 10,
  rotorMassKg: 0, genInertia: 0, frictionNm: 0, durationS: 30,
};
const T = 293.15, p225 = 225 * PSI + P_ATM;

// --- gas dynamics against textbook values ---
check('choked flow per mm² at 225 psig, 20 °C (g/s)', M.nozzleFlow(p225, T, 1e-6) * 1000, 3.90, 0.005);
check('ideal jet speed at 225 psig (m/s)', M.idealJetSpeed(p225, T), 569, 0.003);
check('ideal jet speed at 100 psig (m/s)', M.idealJetSpeed(100 * PSI + P_ATM, T), 512, 0.003);
check('plain hole: effective jet speed at 225 psig (m/s)', M.nozzleExit(p225, T, 1).c, 511, 0.005);
const epsMatch = M.matchedAreaRatio(p225);
check('area ratio that fully expands 225 psig', epsMatch, 2.56, 0.01);
check('matched nozzle reaches the ideal jet speed', M.nozzleExit(p225, T, M.machFromAreaRatio(epsMatch)).c, M.idealJetSpeed(p225, T), 0.002);
check('Mach for area ratio 2.0 (textbook 2.197)', M.machFromAreaRatio(2), 2.197, 0.002);

// --- wheel against the closed form 4·n·x·(1 − n·x) ---
const w1 = { cosA: 1, cosB: 1, bucketCoef: 1, reentryCoef: 1, passes: 1 };
for (const x of [0.05, 0.2, 0.5]) {
  check(`1 pass efficiency at u/c=${x}`, 2 * x * M.wheelWhirl(1, x, w1), 4 * x * (1 - x), 1e-9);
}
for (const [n, x] of [[2, 0.1], [3, 0.069], [3, 0.15]]) {
  check(`${n} passes at u/c=${x}`, 2 * x * M.wheelWhirl(1, x, Object.assign({}, w1, { passes: n })), 4 * n * x * (1 - n * x), 1e-9);
}
truthy('wheel never returns more than the jet carries',
  [0.01, 0.1, 0.3, 0.5, 0.8].every((x) => [1, 2, 3, 4].every((n) => 2 * x * M.wheelWhirl(1, x, Object.assign({}, w1, { passes: n })) <= 1 + 1e-9)));

// --- generator against the spec-sheet arithmetic ---
{
  const g = M.GENERATORS.baldor1, rpm = 2500, R = 83.25 / 9.7 - g.rw;
  const amps = g.vPerRpm * rpm / (R + g.rw);
  check('Baldor 1 hp: current at 2500 rpm into 8.16 Ω (A)', amps, 9.7, 1e-6);
  check('Baldor 1 hp: load power there (W)', amps * amps * R, 768, 0.002);
}

// --- full run: bookkeeping ---
const r = M.simulate(base);
check('tank air mass at 225 psig (kg)', r.totals.airStartKg, 1.115, 0.002);
check('usable air above atmospheric (kg)', r.totals.airUsableKg, 1.047, 0.002);
check('start flow, 3 mm throat (g/s)', r.flowGs[0], 3.90 * Math.PI * 9 / 4, 0.005);
{
  let sum = 0;
  for (let k = 1; k < r.t.length; k++) sum += 0.5 * (r.flowGs[k] + r.flowGs[k - 1]) * r.dt / 1000;
  check('air used = integral of flow (kg)', r.totals.airUsedKg, sum, 0.01);
  // isothermal blowdown through a choked throat decays exponentially: m = m0·exp(−t/τ), τ = m0/mdot0
  const tau = r.totals.airStartKg / (r.flowGs[0] / 1000);
  const pEndWant = (p225 * Math.exp(-30 / tau) - P_ATM) / PSI;
  check('tank pressure at 30 s vs exponential decay (psig)', r.totals.pEndPsig, pEndWant, 0.01);
}
{
  // torque balance at the first instant (no inertia): turbine torque = brake torque
  const g = r.generator, s = r.start;
  const brake = g.nmPerA * s.amps + g.t0;
  check('torque balance at t=0 (N·m)', s.torqueGen, brake, 1e-4);
  // against the closed form for a direct, loss-free, single-pass wheel
  const c = s.jetSpeed, mdot = s.flowGs / 1000, rad = 0.15;
  const ke = g.vPerRpm * 60 / (2 * Math.PI), slope = g.nmPerA * ke / (10 + g.rw);
  const wWant = (2 * mdot * rad * c - g.t0) / (slope + 2 * mdot * rad * rad);
  check('operating speed at t=0 vs closed form (rpm)', s.rpmGen, wWant * 60 / (2 * Math.PI), 1e-4);
  check('ladder: electrical = shaft after drag (W)', s.ladder.electrical, s.ladder.afterGear - g.t0 * wWant, 1e-3);
  truthy('ladder only goes down', s.ladder.tankIdeal >= s.ladder.afterLine && s.ladder.afterLine >= s.ladder.jet * 0.999 &&
    s.ladder.jet >= s.ladder.wheel && s.ladder.wheel >= s.ladder.afterGear * 0.999 && s.ladder.afterGear >= s.ladder.electrical && s.ladder.electrical >= s.ladder.load,
    JSON.stringify(Object.fromEntries(Object.entries(s.ladder).map(([k, v]) => [k, Math.round(v)]))));
  check('score: peak 1 s equals mean of first second', r.score.peak1s, r.power.slice(0, 50).reduce((a, b) => a + b, 0) / 50, 1e-9);
}

// --- trends that must hold ---
const E = (over, o) => M.simulate(Object.assign({}, base, over), o).score.energyJ;
truthy('a hose lowers the flow', M.simulate(Object.assign({}, base, { hoseLenM: 7.62 })).flowGs[0] < r.flowGs[0]);
truthy('longer hose, less flow', M.simulate(Object.assign({}, base, { hoseLenM: 15 })).flowGs[0] < M.simulate(Object.assign({}, base, { hoseLenM: 7.62 })).flowGs[0]);
truthy('a small fitting bore limits the flow', M.simulate(Object.assign({}, base, { fitBoreMm: 2, throatMm: 5 })).start.limit === 'fitting');
truthy('a regulator at 90 psig cuts the start flow', M.simulate(Object.assign({}, base, { regPsig: 90 })).flowGs[0] < 0.5 * r.flowGs[0]);
truthy('losses lower the energy', E({ bucketCoef: 0.8 }) < E({}) && E({ nozzleCoef: 0.9 }) < E({}) && E({ windageCm: 0.05 }) < E({}) && E({ frictionNm: 0.1 }) < E({}));
truthy('rotor inertia delays power', E({ rotorMassKg: 1 }) < E({}));
truthy('adiabatic tank gives less than isothermal', E({ polyN: 1.4 }) < E({}));
truthy('three tanks give more than one', E({ tanks: 3 }) > E({}));
truthy('coarse time step agrees with fine', Math.abs(E({}, { dt: 0.05 }) / E({}, { dt: 0.01 }) - 1) < 0.01, `${(E({}, { dt: 0.05 }) / E({}, { dt: 0.01 })).toFixed(4)}`);
truthy('inertia case: coarse vs fine step', Math.abs(E({ rotorMassKg: 1, genInertia: 0.005 }, { dt: 0.05 }) / E({ rotorMassKg: 1, genInertia: 0.005 }, { dt: 0.005 }) - 1) < 0.01);
{
  const hoseOnly = M.simulate(Object.assign({}, base, { hoseLenM: 7.62, throatMm: 8, nozzles: 2 }));
  truthy('25 ft hose with an oversized nozzle: flow is hose-limited, 25–45 g/s', hoseOnly.start.limit === 'hose' && hoseOnly.flowGs[0] > 25 && hoseOnly.flowGs[0] < 45, `${hoseOnly.flowGs[0].toFixed(1)} g/s, limit=${hoseOnly.start.limit}`);
}
{
  const stuck = M.simulate(Object.assign({}, base, { throatMm: 0.5, radiusMm: 30 }));
  truthy('too little torque: wheel never starts, zero score', !stuck.start.starts && stuck.score.energyJ === 0, `stall ${stuck.start.stallTorque.toFixed(3)} N·m vs drag ${stuck.start.staticTorque} N·m`);
}

// --- load bank ---
const bank = M.loadBankOptions();
truthy('load bank covers 1/6 Ω to 112 Ω', Math.abs(bank[0].ohm - 1 / 6) < 1e-9 && Math.abs(bank[bank.length - 1].ohm - 112) < 1e-9, `${bank.length} values`);
truthy('load bank contains 1, 5, 10, 16.5, 33, 43 Ω', [1, 5, 10, 16.5, 33, 43].every((v) => bank.some((b) => Math.abs(b.ohm - v) < 1e-9)));
{
  const t0 = Date.now();
  const i = M.bestLoad(base, bank, 'energy', false);
  const ms = Date.now() - t0;
  const around = [-3, -2, -1, 1, 2, 3].map((d) => bank[i + d]).filter(Boolean).map((b) => E({ loadOhm: b.ohm }, { dt: 0.05 }));
  truthy('bestLoad (ratings ignored) finds a local best', around.every((e) => e <= E({ loadOhm: bank[i].ohm }, { dt: 0.05 }) + 1e-6), `${bank[i].ohm} Ω (${bank[i].label}) in ${ms} ms`);
}
{
  // a smaller throat fits inside the Baldor 1 hp ratings; the search must stay inside them
  const cfg = Object.assign({}, base, { throatMm: 2.5, jetAngleDeg: 15, bucketAngleDeg: 15 });
  const run = (i) => M.simulate(Object.assign({}, cfg, { loadOhm: bank[i].ohm, loadElemOhmEq: bank[i].elemOhmEq }), { dt: 0.05 });
  const i = M.bestLoad(cfg, bank, 'energy', true);
  const got = run(i);
  truthy('bestLoad (ratings respected) stays inside the ratings', M.ratingExcess(got) === 0,
    `${bank[i].ohm.toFixed(2)} Ω, ${got.limits.rpmPeak.toFixed(0)} rpm, ${got.limits.iPeak.toFixed(2)} A, avg ${got.score.avgW.toFixed(0)} W`);
  let bestInside = -1;
  for (let j = 0; j < bank.length; j++) { const rr = run(j); if (M.ratingExcess(rr) === 0 && rr.score.energyJ > bestInside) bestInside = rr.score.energyJ; }
  check('bestLoad (ratings respected) matches a full search (J)', got.score.energyJ, bestInside, 1e-9);
  // the base case (3 mm throat, loss-free) is too strong for the ratings at any resistor
  const j = M.bestLoad(base, bank, 'energy', true);
  truthy('when nothing fits the ratings, the least-outside value is returned',
    M.ratingExcess(M.simulate(Object.assign({}, base, { loadOhm: bank[j].ohm, loadElemOhmEq: bank[j].elemOhmEq }), { dt: 0.05 })) > 0, `${bank[j].ohm.toFixed(2)} Ω`);
}
{
  const t0 = Date.now();
  for (let i = 0; i < 20; i++) M.simulate(Object.assign({}, base, { hoseLenM: 5 + i * 0.1 }));
  console.log(`info 20 full runs with a new hose each: ${Date.now() - t0} ms`);
}

console.log(`\nbase case: peak 1 s ${r.score.peak1s.toFixed(0)} W, 30 s average ${r.score.avgW.toFixed(0)} W, start ${r.start.rpmGen.toFixed(0)} rpm, wheel efficiency ${(r.start.wheelEfficiency * 100).toFixed(1)}%`);
console.log(failed ? `\n${failed} check(s) FAILED` : '\nall checks passed');
process.exit(failed ? 1 : 0);
