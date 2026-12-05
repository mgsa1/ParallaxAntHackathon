/*
 * Hackallax air motor: impulse turbine system model.
 *
 * Chain: tank(s) -> regulator -> fittings -> hose -> nozzle(s) -> impulse wheel
 *        -> optional gear -> DC generator -> load resistor -> score (V^2/R).
 *
 * Lumped, one-dimensional, ideal-gas air. SI units inside; the config uses shop units.
 * Loss inputs default to "no loss" in the UI, so results are an upper bound until
 * the team replaces them with measured values. Nothing here is fitted to test data.
 *
 * Works in the browser (window.TurbineModel) and in node (require).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.TurbineModel = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const GAMMA = 1.4;
  const R_AIR = 287.05;                         // J/(kg K)
  const CP = GAMMA * R_AIR / (GAMMA - 1);       // J/(kg K)
  const P_ATM = 101325;                         // Pa
  const PSI = 6894.757;                         // Pa
  const GALLON = 3.785411784e-3;                // m^3
  const R_CRIT = Math.pow(2 / (GAMMA + 1), GAMMA / (GAMMA - 1));   // 0.528
  const EXP = (GAMMA - 1) / GAMMA;              // 0.2857
  // Empirical rule from rocket nozzles (Summerfield): an over-expanded jet leaves
  // the nozzle wall once the wall pressure falls to about 0.4 x ambient.
  const SEPARATION_RATIO = 0.4;
  const RESISTOR_RATING_W = 1000;               // spec: 1,000 W each

  // Generator constants exactly as printed in "Hackallax Challenge Specs".
  const GENERATORS = {
    pittman12: { name: 'Small 12 V: Pittman 14203S010', ratedW: 46, ratedRpm: 3000, vPerRpm: 0.00342, nmPerA: 0.0327, rw: 0.37, t0: 0.011, iMax: 4.5 },
    pittman24: { name: 'Small 24 V: Pittman 14203S009', ratedW: 46, ratedRpm: 2950, vPerRpm: 0.00685, nmPerA: 0.0654, rw: 1.38, t0: 0.011, iMax: 2.8 },
    baldor1: { name: 'Large 1 hp: Baldor CDP3450, 90 V', ratedW: 746, ratedRpm: 2500, vPerRpm: 0.0333, nmPerA: 0.318, rw: 0.425, t0: 0.22, iMax: 9.7 },
    baldor2: { name: 'Large 2 hp: Baldor CDP3590, 180 V', ratedW: 1492, ratedRpm: 2500, vPerRpm: 0.0715, nmPerA: 0.682, rw: 0.494, t0: 0.48, iMax: 10 },
  };

  // ---------- small numeric helpers ----------

  // Root of f on [lo, hi] where f(lo) and f(hi) have opposite signs.
  function bisect(f, lo, hi, iters) {
    const loPositive = f(lo) > 0;
    for (let i = 0; i < iters; i++) {
      const mid = 0.5 * (lo + hi);
      if ((f(mid) > 0) === loPositive) lo = mid; else hi = mid;
    }
    return 0.5 * (lo + hi);
  }

  // ---------- compressible flow pieces ----------

  // Orifice flow function: mdot = area * pUp * flowFunction(pDown/pUp) / sqrt(R T).
  // Constant (choked) once pDown/pUp is below the critical ratio 0.528.
  function flowFunction(r) {
    const rr = Math.min(1, Math.max(r, R_CRIT));
    const v = Math.pow(rr, 2 / GAMMA) - Math.pow(rr, (GAMMA + 1) / GAMMA);
    return Math.sqrt(Math.max(0, 2 * GAMMA / (GAMMA - 1) * v));
  }
  const FLOW_MAX = flowFunction(R_CRIT);

  function nozzleFlow(pIn, T, area) {
    if (pIn <= P_ATM) return 0;
    return area * pIn * flowFunction(P_ATM / pIn) / Math.sqrt(R_AIR * T);
  }

  // Inlet pressure at which a nozzle of this throat area passes mdot.
  function nozzleInletFor(mdot, T, area) {
    if (mdot <= 0) return P_ATM;
    const pChoked = mdot * Math.sqrt(R_AIR * T) / (area * FLOW_MAX);
    if (pChoked >= P_ATM / R_CRIT) return pChoked;
    return bisect((p) => nozzleFlow(p, T, area) - mdot, P_ATM, P_ATM / R_CRIT, 40);
  }

  // Pressure after a restriction (fitting bore) carrying mdot; null if it cannot pass that flow.
  function orificeDownstream(pUp, T, area, mdot) {
    const need = mdot * Math.sqrt(R_AIR * T) / (area * pUp);
    if (need >= FLOW_MAX) return null;
    if (need <= 0) return pUp;
    return pUp * bisect((r) => flowFunction(r) - need, R_CRIT, 1, 40);
  }

  function viscosity(T) {            // Sutherland's law for air, Pa s
    return 1.716e-5 * Math.pow(T / 273.15, 1.5) * (273.15 + 110.4) / (T + 110.4);
  }

  // Smooth-wall friction factor (Darcy). Hose roughness is not known.
  function frictionFactor(re) {
    if (re < 2300) return 64 / Math.max(re, 1);
    const a = 0.79 * Math.log(re) - 1.64;
    return 1 / (a * a);
  }

  // Stagnation pressure at the end of a hose carrying mdot (isothermal pipe flow
  // with friction); null if the hose cannot pass that flow.
  function hoseDownstream(pUp, T, d, length, mdot) {
    if (length <= 0 || mdot <= 0) return pUp;
    const area = Math.PI * d * d / 4;
    const G = (mdot / area) * (mdot / area) * R_AIR * T;
    const re = 4 * mdot / (Math.PI * d * viscosity(T));
    const K = frictionFactor(re) * length / d;
    const pChoke = Math.sqrt(G);                       // friction-choked exit pressure
    if (pChoke >= pUp) return null;
    const h = (p) => pUp * pUp - p * p - G * (K + 2 * Math.log(pUp / p));
    if (h(pChoke) < 0) return null;
    const pStatic = bisect(h, pChoke, pUp, 40);
    const mach = mdot * R_AIR * T / (pStatic * area) / Math.sqrt(GAMMA * R_AIR * T);
    return pStatic * Math.pow(1 + 0.5 * (GAMMA - 1) * mach * mach, GAMMA / (GAMMA - 1));
  }

  // Flow and nozzle-inlet pressure for a given tank state.
  // s: { regAbs, fitArea (0 = none), hoseD, hoseL, throatArea }
  function solveSupply(pTank, T, s) {
    const p1 = Math.min(pTank, s.regAbs);
    const maxFlow = nozzleFlow(p1, T, s.throatArea);
    if (maxFlow <= 0) return { mdot: 0, pn: Math.max(p1, P_ATM), limit: 'none' };
    const hasFit = s.fitArea > 0, hasHose = s.hoseL > 0;
    if (!hasFit && !hasHose) return { mdot: maxFlow, pn: p1, limit: 'nozzle' };

    const forward = (m) => {
      let p = p1;
      if (hasFit) { p = orificeDownstream(p, T, s.fitArea, m); if (p === null) return null; }
      if (hasHose) { p = hoseDownstream(p, T, s.hoseD, s.hoseL, m); if (p === null) return null; }
      return p;
    };
    // g(m) = flow the nozzle would take at the pressure left after the line, minus m.
    let lo = 0, hi = maxFlow;
    for (let i = 0; i < 50; i++) {
      const mid = 0.5 * (lo + hi);
      const p = forward(mid);
      if (p !== null && nozzleFlow(p, T, s.throatArea) - mid > 0) lo = mid; else hi = mid;
    }
    const mdot = lo;
    const pLine = forward(mdot);
    const pNeeded = nozzleInletFor(mdot, T, s.throatArea);
    // If the line chokes before the nozzle does, the nozzle only sees what it needs.
    const lineLimited = pLine > pNeeded * 1.02;
    let limit = 'nozzle';
    if (lineLimited) {
      const fitChoke = hasFit ? s.fitArea * p1 * FLOW_MAX / Math.sqrt(R_AIR * T) : Infinity;
      limit = mdot > 0.98 * fitChoke ? 'fitting' : 'hose';
    }
    return { mdot, pn: Math.min(pLine, pNeeded), limit };
  }

  // Supersonic exit Mach number for an exit/throat area ratio.
  function machFromAreaRatio(eps) {
    if (eps <= 1.0001) return 1;
    const ar = (M) => Math.pow((2 / (GAMMA + 1)) * (1 + 0.5 * (GAMMA - 1) * M * M), (GAMMA + 1) / (2 * (GAMMA - 1))) / M;
    return bisect((M) => ar(M) - eps, 1, 10, 50);
  }

  // Area ratio that expands exactly to ambient from inlet pressure pn.
  function matchedAreaRatio(pn) {
    const pr = pn / P_ATM;
    if (pr <= 1 / R_CRIT) return 1;
    const M = Math.sqrt((2 / (GAMMA - 1)) * (Math.pow(pr, EXP) - 1));
    return Math.pow((2 / (GAMMA + 1)) * (1 + 0.5 * (GAMMA - 1) * M * M), (GAMMA + 1) / (2 * (GAMMA - 1))) / M;
  }

  function idealJetSpeed(pn, T) {
    if (pn <= P_ATM) return 0;
    return Math.sqrt(2 * CP * T * (1 - Math.pow(P_ATM / pn, EXP)));
  }

  // Effective jet speed on a momentum basis: exit velocity plus the push from any
  // pressure left over at the exit plane. exitMach is the nozzle's design exit Mach.
  // regime: 'subsonic' | 'under' (still expanding outside) | 'matched' | 'over' | 'separated'
  function nozzleExit(pn, T, exitMach) {
    if (pn <= P_ATM) return { c: 0, regime: 'subsonic', pe: P_ATM, mach: 0 };
    if (pn < P_ATM / R_CRIT) {
      const c = idealJetSpeed(pn, T);
      const Te = T - c * c / (2 * CP);
      return { c, regime: 'subsonic', pe: P_ATM, mach: c / Math.sqrt(GAMMA * R_AIR * Te) };
    }
    let M = exitMach;
    let pe = pn / Math.pow(1 + 0.5 * (GAMMA - 1) * M * M, 1 / EXP);
    let regime = pe > 1.03 * P_ATM ? 'under' : (pe < 0.97 * P_ATM ? 'over' : 'matched');
    if (pe < SEPARATION_RATIO * P_ATM) {
      M = Math.max(1, Math.sqrt((2 / (GAMMA - 1)) * (Math.pow(pn / (SEPARATION_RATIO * P_ATM), EXP) - 1)));
      pe = pn / Math.pow(1 + 0.5 * (GAMMA - 1) * M * M, 1 / EXP);
      regime = 'separated';
    }
    const Te = T / (1 + 0.5 * (GAMMA - 1) * M * M);
    const ve = M * Math.sqrt(GAMMA * R_AIR * Te);
    const rho = pe / (R_AIR * Te);
    return { c: ve + (pe - P_ATM) / (rho * ve), regime, pe, mach: M };
  }

  // ---------- impulse wheel ----------

  // Sum of tangential velocity changes (m/s) the air undergoes on the wheel.
  // Torque = mdot * radius * whirl; shaft power = mdot * bladeSpeed * whirl.
  // w: { cosA, cosB, bucketCoef, reentryCoef, passes }
  function wheelWhirl(c, u, w) {
    let ct = c * w.cosA;
    let total = 0;
    for (let j = 0; j < w.passes; j++) {
      if (ct <= u) break;                                   // jet can no longer catch the bucket
      const back = w.bucketCoef * w.cosB * (ct - u) - u;    // leaving speed, backwards
      total += ct + back;
      if (back <= 0) break;                                 // nothing left to send round again
      ct = w.reentryCoef * back * w.cosA;
    }
    return total;
  }

  // ---------- load bank ----------

  // Values reachable with uniform groups in series: each resistor size contributes
  // nothing, k in series, or k in parallel. (Other wirings exist; these are the simple ones.)
  function loadBankOptions() {
    const sizes = [{ ohm: 1, count: 6 }, { ohm: 10, count: 4 }, { ohm: 33, count: 2 }];
    const perSize = sizes.map((s) => {
      const opts = [{ r: 0, label: '', n: 0, elemEq: 0 }];
      for (let k = 1; k <= s.count; k++) {
        opts.push({ r: s.ohm * k, label: k === 1 ? `1 × ${s.ohm} Ω` : `${k} × ${s.ohm} Ω in series`, n: k, elemEq: s.ohm });
        if (k > 1) opts.push({ r: s.ohm / k, label: `${k} × ${s.ohm} Ω in parallel`, n: k, elemEq: s.ohm / (k * k) });
      }
      return opts;
    });
    const best = new Map();
    for (const a of perSize[0]) for (const b of perSize[1]) for (const c of perSize[2]) {
      const ohm = a.r + b.r + c.r;
      if (ohm <= 0) continue;
      const parts = [a, b, c].filter((g) => g.n > 0);
      const item = {
        ohm,
        label: parts.map((g) => g.label).join(' + '),
        count: parts.reduce((n, g) => n + g.n, 0),
        // hottest single resistor dissipates current^2 * elemOhmEq
        elemOhmEq: Math.max(...parts.map((g) => g.elemEq)),
      };
      const key = ohm.toFixed(4);
      const prev = best.get(key);
      if (!prev || item.elemOhmEq < prev.elemOhmEq - 1e-9 ||
          (Math.abs(item.elemOhmEq - prev.elemOhmEq) < 1e-9 && item.count < prev.count)) best.set(key, item);
    }
    return Array.from(best.values()).sort((x, y) => x.ohm - y.ohm);
  }

  // ---------- full 30 s run ----------

  const supplyCache = new Map();

  function supplyTable(cfg, T0, pStart) {
    const hoseD = cfg.hoseBoreMm * 1e-3;
    const s = {
      regAbs: cfg.regPsig * PSI + P_ATM,
      fitArea: (cfg.fitBoreMm > 0 && cfg.fitBoreMm < cfg.hoseBoreMm) ? Math.PI * Math.pow(cfg.fitBoreMm * 1e-3, 2) / 4 : 0,
      hoseD,
      hoseL: cfg.hoseLenM,
      throatArea: cfg.nozzles * Math.PI * Math.pow(cfg.throatMm * 1e-3, 2) / 4,
    };
    const key = JSON.stringify([s, T0, pStart, cfg.polyN]);
    if (supplyCache.has(key)) return supplyCache.get(key);
    const N = 96;
    const table = { p: new Float64Array(N + 1), mdot: new Float64Array(N + 1), pn: new Float64Array(N + 1), limit: [], s };
    const tExp = (cfg.polyN - 1) / cfg.polyN;
    for (let j = 0; j <= N; j++) {
      const p = P_ATM + (pStart - P_ATM) * j / N;
      const T = T0 * Math.pow(p / pStart, tExp);
      const r = solveSupply(p, T, s);
      table.p[j] = p; table.mdot[j] = r.mdot; table.pn[j] = r.pn; table.limit.push(r.limit);
    }
    if (supplyCache.size > 200) supplyCache.clear();
    supplyCache.set(key, table);
    return table;
  }

  function lookup(table, p) {
    const N = table.p.length - 1;
    const x = (p - table.p[0]) / (table.p[N] - table.p[0]) * N;
    if (x <= 0) return { mdot: 0, pn: P_ATM, limit: 'none' };
    const j = Math.min(N - 1, Math.floor(x)), f = Math.min(1, x - j);
    return {
      mdot: table.mdot[j] + f * (table.mdot[j + 1] - table.mdot[j]),
      pn: table.pn[j] + f * (table.pn[j + 1] - table.pn[j]),
      limit: table.limit[j + 1],
    };
  }

  /*
   * cfg (shop units):
   *   pStartPsig, tankGal, tanks, regPsig, hoseLenM, hoseBoreMm, fitBoreMm, airTempC, polyN,
   *   nozzles, throatMm, areaRatio, nozzleCoef,
   *   radiusMm, passes, jetAngleDeg, bucketAngleDeg, bucketCoef, reentryCoef, windageCm,
   *   gearRatio, gearEff, generator, loadOhm, loadElemOhmEq (optional),
   *   rotorMassKg, genInertia, frictionNm, durationS
   */
  function simulate(cfg, opts) {
    const dt = (opts && opts.dt) || 0.02;
    const gen = GENERATORS[cfg.generator];
    const T0 = cfg.airTempC + 273.15;
    const pStart = cfg.pStartPsig * PSI + P_ATM;
    const volume = cfg.tanks * cfg.tankGal * GALLON;
    const m0 = pStart * volume / (R_AIR * T0);
    const n = cfg.polyN;
    const table = supplyTable(cfg, T0, pStart);

    const radius = cfg.radiusMm * 1e-3;
    const ratio = cfg.gearRatio;
    const gearEff = ratio === 1 ? 1 : cfg.gearEff;
    const wheel = {
      cosA: Math.cos(cfg.jetAngleDeg * Math.PI / 180),
      cosB: Math.cos(cfg.bucketAngleDeg * Math.PI / 180),
      bucketCoef: cfg.bucketCoef, reentryCoef: cfg.reentryCoef, passes: cfg.passes,
    };
    const exitMach = machFromAreaRatio(cfg.areaRatio);
    const rhoAmb = P_ATM / (R_AIR * T0);
    const windK = 0.5 * cfg.windageCm * rhoAmb * Math.pow(radius, 5);   // windage torque = windK * rotorSpeed^2
    const keRad = gen.vPerRpm * 60 / (2 * Math.PI);                     // volts per rad/s
    const R = cfg.loadOhm;
    const brakeSlope = gen.nmPerA * keRad / (R + gen.rw);               // N m per rad/s
    const staticT = gen.t0 + cfg.frictionNm;
    const inertia = cfg.genInertia + ratio * ratio * 0.5 * cfg.rotorMassKg * radius * radius;

    // Turbine torque seen at the generator shaft.
    const drive = (wg, mdot, c) => {
      const wr = ratio * wg;
      const tr = mdot * radius * wheelWhirl(c, wr * radius, wheel) - windK * wr * wr;
      return tr > 0 ? gearEff * ratio * tr : ratio * tr;
    };
    // Speed at which turbine torque equals braking torque (slope = 0 for an open circuit).
    const equilibrium = (mdot, c, slope) => {
      if (mdot <= 0 || c <= 0 || drive(0, mdot, c) <= staticT) return 0;
      const wMax = c * wheel.cosA / (radius * ratio);
      return bisect((w) => drive(w, mdot, c) - slope * w - staticT, 0, wMax, 44);
    };

    const steps = Math.round(cfg.durationS / dt);
    const N = steps + 1;
    const out = {
      t: new Array(N), power: new Array(N), volts: new Array(N), amps: new Array(N), rpmGen: new Array(N),
      pTankPsig: new Array(N), pNozzlePsig: new Array(N), flowGs: new Array(N), jetSpeed: new Array(N), bladeSpeed: new Array(N),
    };
    const st = { mdot: new Float64Array(N), c: new Float64Array(N), pT: new Float64Array(N), pn: new Float64Array(N), T: new Float64Array(N), w: new Float64Array(N) };
    const regimes = new Array(N), limits = new Array(N);

    let m = m0, w = 0;
    for (let k = 0; k < N; k++) {
      const frac = Math.max(m / m0, 1e-9);
      const pT = pStart * Math.pow(frac, n);
      const T = T0 * Math.pow(frac, n - 1);
      const sup = lookup(table, pT);
      const jet = nozzleExit(sup.pn, T, exitMach);
      const c = cfg.nozzleCoef * jet.c;
      const wEq = equilibrium(sup.mdot, c, brakeSlope);
      if (inertia <= 1e-9) w = wEq;

      const rpm = w * 60 / (2 * Math.PI);
      const amps = gen.vPerRpm * rpm / (R + gen.rw);
      out.t[k] = k * dt;
      out.amps[k] = amps;
      out.volts[k] = amps * R;
      out.power[k] = amps * amps * R;
      out.rpmGen[k] = rpm;
      out.pTankPsig[k] = (pT - P_ATM) / PSI;
      out.pNozzlePsig[k] = Math.max(0, (sup.pn - P_ATM) / PSI);
      out.flowGs[k] = sup.mdot * 1000;
      out.jetSpeed[k] = c;
      out.bladeSpeed[k] = w * ratio * radius;
      st.mdot[k] = sup.mdot; st.c[k] = c; st.pT[k] = pT; st.pn[k] = sup.pn; st.T[k] = T; st.w[k] = w;
      regimes[k] = jet.regime; limits[k] = sup.limit;

      if (inertia > 1e-9) {
        const net = drive(w, sup.mdot, c) - brakeSlope * w - (w > 0 || wEq > 0 ? staticT : 0);
        if (wEq > 0 && Math.abs(wEq - w) > 1e-9) {
          // exact for a straight torque line; relaxes toward the equilibrium speed
          const rate = Math.max(net / (wEq - w), 1e-12);
          w = wEq + (w - wEq) * Math.exp(-rate * dt / inertia);
        } else if (wEq <= 0) {
          w = Math.max(0, w + net * dt / inertia);
        }
      }
      m = Math.max(m - sup.mdot * dt, 0);
    }

    // ----- score -----
    let energy = 0;
    for (let k = 1; k < N; k++) energy += 0.5 * (out.power[k] + out.power[k - 1]) * dt;
    const win = Math.max(1, Math.round(1 / dt));
    const cum = new Float64Array(N + 1);
    for (let k = 0; k < N; k++) cum[k + 1] = cum[k] + out.power[k];
    let peak = 0, peakStart = 0;
    for (let k = 0; k + win <= N; k++) {
      const mean = (cum[k + win] - cum[k]) / win;
      if (mean > peak) { peak = mean; peakStart = k; }
    }
    const peakIndex = Math.min(N - 1, peakStart + Math.floor(win / 2));

    // ----- where the power goes, at one instant -----
    const snapshot = (k) => {
      const mdot = st.mdot[k], c = st.c[k], wg = st.w[k], wr = ratio * wg, u = wr * radius;
      const whirl = wheelWhirl(c, u, wheel);
      const ideal = (p) => mdot * CP * st.T[k] * (1 - Math.pow(P_ATM / Math.max(p, P_ATM), EXP));
      const wheelPower = Math.max(0, mdot * u * whirl - windK * wr * wr * wr);
      const jetPower = 0.5 * mdot * c * c;
      return {
        t: out.t[k], flowGs: mdot * 1000, jetSpeed: c, bladeSpeed: u, speedRatio: c > 0 ? u / c : 0,
        pTankPsig: out.pTankPsig[k], pNozzlePsig: out.pNozzlePsig[k],
        rpmGen: out.rpmGen[k], rpmRotor: out.rpmGen[k] * ratio, volts: out.volts[k], amps: out.amps[k],
        torqueGen: drive(wg, mdot, c),
        wheelEfficiency: jetPower > 0 ? wheelPower / jetPower : 0,
        regime: regimes[k], limit: limits[k],
        ladder: {
          tankIdeal: ideal(st.pT[k]),
          afterLine: ideal(st.pn[k]),
          jet: jetPower,
          wheel: wheelPower,
          afterGear: Math.max(0, drive(wg, mdot, c) * wg),
          electrical: gen.vPerRpm * out.rpmGen[k] * out.amps[k],
          load: out.power[k],
        },
      };
    };

    // ----- start-of-run facts and the torque match diagram -----
    const mdot0 = st.mdot[0], c0 = st.c[0];
    const stallTorque = drive(0, mdot0, c0);
    const wMatch = equilibrium(mdot0, c0, brakeSlope);
    const wRunaway = equilibrium(mdot0, c0, 0);
    const ratedW = gen.ratedRpm * 2 * Math.PI / 60;
    const wSpan = Math.max(1.6 * wMatch, 1.3 * ratedW);
    const match = { rpm: [], drive: [], brake: [] };
    for (let j = 0; j <= 60; j++) {
      const wg = wSpan * j / 60;
      match.rpm.push(wg * 60 / (2 * Math.PI));
      match.drive.push(Math.max(0, drive(wg, mdot0, c0)));
      match.brake.push(brakeSlope * wg + staticT);
    }
    match.opRpm = wMatch * 60 / (2 * Math.PI);
    match.opTorque = wMatch > 0 ? brakeSlope * wMatch + staticT : 0;
    match.iMaxTorque = gen.nmPerA * gen.iMax + staticT;
    match.ratedRpm = gen.ratedRpm;

    let iPeak = 0, rpmPeak = 0, tipPeak = 0, separatedAt = null;
    for (let k = 0; k < N; k++) {
      if (out.amps[k] > iPeak) iPeak = out.amps[k];
      if (out.rpmGen[k] > rpmPeak) rpmPeak = out.rpmGen[k];
      if (out.bladeSpeed[k] > tipPeak) tipPeak = out.bladeSpeed[k];
      if (separatedAt === null && regimes[k] === 'separated') separatedAt = out.t[k];
    }
    const elemEq = cfg.loadElemOhmEq > 0 ? cfg.loadElemOhmEq : R;
    const mAtm = m0 * Math.pow(P_ATM / pStart, 1 / n);

    return Object.assign(out, {
      dt,
      score: { peak1s: peak, peakStartS: peakStart * dt, energyJ: energy, avgW: energy / cfg.durationS },
      peak: snapshot(peakIndex),
      start: Object.assign(snapshot(0), {
        stallTorque, staticTorque: staticT, starts: stallTorque > staticT,
        runawayRpmGen: wRunaway * 60 / (2 * Math.PI),
        runawayBladeSpeed: wRunaway * ratio * radius,
        idealJetSpeed: idealJetSpeed(st.pn[0], st.T[0]),
        matchedAreaRatio: matchedAreaRatio(st.pn[0]),
        jetExitDiaMm: cfg.throatMm * Math.sqrt(Math.max(1, cfg.areaRatio)),
      }),
      totals: {
        airStartKg: m0, airUsableKg: m0 - mAtm, airUsedKg: m0 - m,
        pEndPsig: out.pTankPsig[N - 1], inertia,
      },
      limits: {
        iPeak, iMax: gen.iMax, rpmPeak, ratedRpm: gen.ratedRpm, bladeSpeedPeak: tipPeak,
        elemPowerPeak: iPeak * iPeak * elemEq, elemRating: RESISTOR_RATING_W, separatedAt,
      },
      match,
      generator: gen,
    });
  }

  // How far a run is outside the generator and resistor ratings (0 = inside all of them).
  function ratingExcess(result) {
    const L = result.limits;
    return Math.max(0, L.rpmPeak / L.ratedRpm - 1.0005, L.iPeak / L.iMax - 1.0005, L.elemPowerPeak / L.elemRating - 1.0005);
  }

  // Best load-bank value for a goal ('energy' or 'peak'): coarse scan, then neighbours.
  // With respectRatings, any value inside the ratings beats any value outside them;
  // if none is inside, the least-outside one is returned.
  function bestLoad(cfg, options, goal, respectRatings, dt) {
    const value = (i) => {
      const r = simulate(Object.assign({}, cfg, { loadOhm: options[i].ohm, loadElemOhmEq: options[i].elemOhmEq }), { dt: dt || 0.05 });
      const excess = respectRatings ? ratingExcess(r) : 0;
      if (excess > 0) return -excess;
      return goal === 'peak' ? r.score.peak1s : r.score.energyJ;
    };
    const step = 8;
    let bestI = 0, bestV = -Infinity;
    const seen = new Map();
    const tryI = (i) => {
      if (i < 0 || i >= options.length) return;
      if (!seen.has(i)) seen.set(i, value(i));
      if (seen.get(i) > bestV) { bestV = seen.get(i); bestI = i; }
    };
    for (let i = 0; i < options.length; i += step) tryI(i);
    tryI(options.length - 1);
    const centre = bestI;
    for (let i = centre - step; i <= centre + step; i++) tryI(i);
    return bestI;
  }

  return {
    constants: { GAMMA, R_AIR, CP, P_ATM, PSI, GALLON, R_CRIT, FLOW_MAX, SEPARATION_RATIO, RESISTOR_RATING_W },
    GENERATORS,
    flowFunction, nozzleFlow, nozzleInletFor, orificeDownstream, hoseDownstream, solveSupply,
    machFromAreaRatio, matchedAreaRatio, idealJetSpeed, nozzleExit, wheelWhirl,
    loadBankOptions, simulate, bestLoad, ratingExcess,
  };
});
