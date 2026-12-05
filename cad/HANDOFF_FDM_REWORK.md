# Task: rework the 3:1 air-turbine parts so they print fast on Bambu H2S printers in PLA-CF

**Time budget: TEAM TO FILL IN before starting.** How many printers, and the latest time each plate must finish.
For reference: a 12 h plate started at 16:00 Saturday finishes at 04:00 Sunday. The submission is due Sunday 2026-12-06
at 2:00 PM PT, and the live air tests are at 3:00 PM PT. The team has said 20 h prints are not acceptable.

## Context

- Repo: `/Users/mgsa/Code/ParallaxAntHackathon`. Hackathon air motor: compressed air drives an impulse turbine, which
  drives a generator on the organisers' dyno. Read first: `cad/README.md`, `cad/BUILD_LIST_geared3_r100.md`,
  `cad/ASSUMPTIONS.md`, `cad/params.json`, and sections 2, 3, 8 and 13 of `design_review_recommendations.txt`.
- Decided by the team, do not change: radial-inflow impulse wheel, 3:1 spur stage (18/54 teeth, module 2, centre distance 72 mm),
  jet radius 100 mm.
- The geometry is a parametric CadQuery generator. Change dimensions in `cad/params.json` and the code in
  `cad/turbine/{params,geometry,checks}.py` and `cad/build.py`, never in Onshape.
  - Build: `cad/.venv/bin/python cad/build.py` (about 80 s). It writes `cad/out/geared3_r100/`: `step/`, `stl/`, `report.md`,
    and `print/`, which holds the STLs in print orientation named by plate (P1 to P4). Print orientation and plates are set in
    `PRINT_PLAN` in `build.py`. The build fails on clashes, on invalid solids, or if the nozzle bore breaks into the chamber.
  - Onshape: `python3 cad/onshape/push.py --config geared3_r100` updates tab `turbine_geared3_r100` (about 8 API calls).
    The keys are in `.env`: never print, log or commit them.
- Uncommitted work is in the tree: cover-notch fix, 45° cone at the end of the wheel's front bearing seat, NPT print
  allowance, the `print/` export, `cad/slice/presets.py`. Do not revert it. Commit only if asked.

## What changed

The parts were designed for one SLS Nylon 12 print: no supports, solid bodies. The team now prints everything in **PLA-CF on
Bambu printers**, and the SLS-shaped parts take far too long.

## Facts about the printers

Read from the team's own sliced jobs on the USB stick, `/Volumes/WesData/their team\`. That folder belongs to someone else:
read only, never modify it.

- **Bambu Lab H2S**, 0.4 mm hardened-steel nozzle, bed 340 × 320 mm, height 340 mm, Textured PEI plate. A job for an H2C
  (dual nozzle) is also on the stick. How many printers the team can use: UNKNOWN, ask.
- Presets the team used for its PLA-CF test: machine `Bambu Lab H2S 0.4 nozzle`, process `0.20mm Standard @BBL H2S`
  (2 walls, 15 % grid), filament `Bambu PLA-CF @BBL H2S`. The H2S also has `0.24mm Standard @BBL H2S` and `0.16mm` profiles.
- The printers print **`.gcode.3mf`** files from the stick, not STLs.
- Bambu Studio 02.09.02.62 is installed and its command line works:

  ```
  S=<scratch dir>; python3 cad/slice/presets.py $S/presets      # flattens the system presets + per-plate overrides
  cd cad/out/geared3_r100/print
  /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --orient 0 --arrange 1 --slice 0 \
    --load-settings "$S/presets/machine.json;$S/presets/process_P1.json" --load-filaments "$S/presets/filament.json" \
    --outputdir $S/out_P1 --export-3mf P1.gcode.3mf P1_housing.stl
  ```

  `--orient 0` keeps the orientation of the file. The results are in `$S/out_P1/result.json` (`error_string`,
  `feature_type_times` per feature), the header of `plate_1.gcode` (`; model printing time`, `; total filament weight`) and
  the preview `Metadata/plate_1.png` inside the `.gcode.3mf`. Each run uses about 3.7 GB of RAM: run them one at a time.
  `presets.py` sets `nozzle_type = hardened_steel`, as in the team's job. Its P2 override (100 % infill with the default
  pattern) is rejected by the slicer: 100 % needs `sparse_infill_pattern = "zig-zag"`.

## Measured with the current design (CLI, H2S, Bambu PLA-CF)

| Plate | Parts | Settings | Time | Filament |
|---|---|---|---|---|
| P1 | housing, 435 cm³ | 0.20 mm, 6 walls, 25 % gyroid, tree supports from the plate only | **21 h 37 min** | 492 g |
| P2 | rotor_wheel, 237 cm³ | 100 % infill: rejected (pattern) | not timed | |
| P3 | cover, 89 cm³ | 0.20 mm, 4 walls, 25 % gyroid, no supports | 2 h 11 min | 72 g |
| P4 | output gear + 2 spares (143 cm³ each) + 3 sleeves | 0.20 mm, 4 walls, 50 % gyroid, no supports | **15 h 46 min** | 326 g |

P1 time breakdown: supports 6.6 h, travel about 5 h (mostly around the tree supports), inner walls 3.1 h, infill 3.1 h,
bridges 1.1 h. P4: sparse infill 11 h.

Root causes:
1. The housing's chamber floor (z 37 to 42 mm) overhangs a large area 37 mm above the plate, outside the gear case and over the
   gear pocket. It needs supports, and it is 207 cm³ of the housing's 435 cm³.
2. Large solid volumes: a 5 mm disc on the 212 mm wheel, and a solid 15 mm disc on each 112 mm output gear.
3. Three full output gears (two are spares that hedge the spline-socket fit).

## Goal

Rework the geometry and the per-plate print settings so every plate fits the time budget, with parts that still work and are
safe. Then prove it: slice every plate with the CLI and report time and grams.

Prefer the smallest set of changes that meets the budget: print settings and local geometry first, new architecture last.
If you must change the architecture (for example split the housing, or change the bearing/axle scheme), say so in one line
to the team before building it.

### Keep (interfaces and decisions)

- Female spline socket on the output gear, as in the spec: 6 slots, 32.5 / 28.5 mm, slots 7.5 mm wide, 0.5 mm corners,
  32 mm deep, mouth 1 mm off the mount face. It rides on the dyno hub.
- Dyno mount: 150 mm face, 4 × M5 inserts on a 130 mm circle. The inserts are 6.73 mm long in blind pockets, so with
  M5 × 16 and a 1 mm washer the seat under the head stays 10 mm.
- Two 608-2RS bearings in the wheel; fixed 8 mm stainless rod as the axle (64 mm, shelf stock); 3 × M4 × 20 cover screws
  with nuts in side slots. The only bought parts available are those on the shelf list in
  `BUILD_LIST_geared3_r100.md` section 3.
- 1/4 NPT female port, printed thread with a +0.2 mm allowance. Nozzle bore closed all round: the build check must keep passing.
  Throat printed at 2.7 mm.
- Team rules: fewest parts, least material, reliable; no metal except bearings and fasteners (whether the rod counts is
  still the team's call); no silent assumptions. Every new value goes into `params.json` with status `placeholder` and a
  reason, and every unknown is written down as UNKNOWN.

### Safety and function constraints

- The wheel is PLA-CF at about 7,500 rpm (rim 83 m/s); the design review recommended nylon. Keep it balanced: symmetric
  geometry, and no infill pattern or seam layout that loads one side. Keep blade edges at 1.0 mm or more (two lines) and keep
  the shroud ring.
- Pressure path: around the nozzle bore and the port there must be solid plastic, with no air path through infill. Use
  enough wall loops (at least about 2 mm) or a solid-infill modifier.
- Print the gear teeth with the gear axis vertical.
- No supports inside the NPT thread, the nozzle bore, the bearing seats, the spline socket or the nut slots. Use supports on
  the build plate only, or blockers.
- Current running gaps: wheel tip 1 mm; wheel to floor and to cover 2 mm; backlash 0.28 mm flank to flank. Review them for
  FDM accuracy and elephant foot (the team's profile has 0.15 mm compensation).
- The space behind the floor beyond 75 mm from the dyno axis (z 0 to 37 mm) is empty today. What the test stand has there
  is UNKNOWN: anything added there is a risk, so say so.
- The ±45° mount screws are tightened from the front through wells in the floor. Keep the hex-key path clear.

### Options to evaluate (not decisions)

- Housing: (a) built-in 45° or rib structure under the floor in place of slicer supports; (b) print it upside down (the
  nozzle boss stands 6 mm past the cover plane and would need trimming; the cover is notched round it); (c) split it into
  two parts that print flat. The design review warns that a joint adds stack-up to the gear centre distance; a printed
  register could limit that. (d) Thinner floor and walls, 0.24 mm layers, fewer walls away from the pressure path.
- Wheel: thinner disc with ribs (review 4.4); orientation (today it is turned over and rests on the shroud, with supports
  under the disc inside the blade ring); infill against balance.
- Output gear: web and rim instead of a solid disc. Replace the two full spare gears with thin socket fit coupons
  (about 5 mm slices at +0, +0.15 and +0.30 mm per face) that print in minutes and are tried on the hub first.
- Split plates across printers once the team says how many there are.

## Deliverables

1. Reworked geometry. The build passes (no clashes, valid solids, nozzle enclosed), `report.md` is updated, and Onshape is pushed.
2. One `.gcode.3mf` per plate, sliced with the team's presets. A table of plate, parts, settings, time and grams. Check from
   each preview that supports are only where intended.
3. Corrected instructions:
   - `cad/BUILD_LIST_geared3_r100.md` still describes the SLS print. Rewrite it for PLA-CF on the H2S.
   - `cad/tools/usb_package.py` (written by another session) writes a README that says "Nylon 12, SLS", talks about powder,
     and says the parts are in assembly position. Fix it: Bambu PLA-CF on the H2S, files from `out/<config>/print`,
     settings per plate.
4. USB stick: copy only after the team confirms. Destination `/Volumes/WesData/myteam/` (empty, ours). Never touch
   `their team\`. Verify the copy by checksum, then eject.
5. Update `cad/ASSUMPTIONS.md` and `cad/WORKLOG.md` with what changed and why.

Converge fast: hand over a first reviewable version (geometry plus slice times per plate) before refining further.
