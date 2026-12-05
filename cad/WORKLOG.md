# Work log: turbine geometry and Onshape generation

All work on 2026-12-05. Written by Claude (Claude Code session) for the team.

## 1. Inputs read

- `rules/Hackallax Challenge Specs.pdf`, `rules/Details … Cerebral Valley.pdf`, `rules/additional.txt`.
- `rules/Spline Geometry.step` and `rules/Motor Mount Geometry.step`, measured with CadQuery (read-only).
- `temp_design_decisions.txt` (the team's notes).
- Team answers in chat: Onshape through API keys; radial-inflow wheel; Fuse X1.
- Not answered: reductor layout, Baldor mount. Defaults used are in `ASSUMPTIONS.md`, section 2.

## 2. Findings from the organisers' STEP files

- The dyno hub is the **male** part; our part needs the **female** socket.
- Hub: 6 teeth, major 32.0, minor 28.0, tooth width 7.0, 33.0 past the mount face, 1 mm lead-in.
- Socket: 6 slots, 32.5 / 28.5, slot 7.5, corner radius 0.5, depth 32. Its mouth sits 1 mm off the mount face and
  the hub tip touches the socket bottom. Cross-section 728.82 mm².
- Mount: face radius 75.0; four M5 heat-set inserts (6.73 long, flush) at radius 65.0, 90° apart; central opening
  radius 23.2 at the face, countersunk at 45°. Only the hub stands proud of the face.
- No Baldor mount geometry in either file.

## 3. Decisions on method

- Generator in Python with CadQuery 2.8.0. Gear tooth outlines from `freecad.gears` (pinned commit in
  `requirements.txt`), following the team's rule to use open-source libraries where they exist.
- Onshape receives the STEP assembly through its REST API (version v17). A native FeatureScript model was
  considered and not built.
- Environment: `cad/.venv`, Python 3.12, made with `uv`.

## 4. What was built

- `params.json` (93 parameters: 17 spec, 1 team, 7 standard, 68 placeholder), `turbine/params.py`,
  `turbine/geometry.py`, `turbine/checks.py`, `build.py`, `onshape/api.py`, `onshape/push.py`,
  `configs/direct_r140.json`, `tools/render.py`, `tools/jetplane.py`.
- Two configurations built: `geared_r80` (default) and `direct_r140` (example of the layout switch; its radius
  is not a decision).

## 5. Results of the last builds

`geared_r80`: 11 bodies, each one valid solid, no clashes.

| Body | Volume (cm³) |
|---|---|
| rotor_wheel | 157.82 |
| turbine_housing | 295.51 |
| cover | 53.59 |
| gearcase | 148.61 |
| output_gear | 70.97 |
| pinion_shaft | 23.71 |
| bearing_spacer | 0.57 |

Gaps (mm): wheel to casing 1.000; wheel to cover 2.000; pinion to gear case 2.000; output gear to gear case 0.500;
output gear boss to partition 1.000; tooth flanks 0.141; shaft to bearing boss 2.000; output gear to dyno mount
1.379; wheel collar on the bearing 0.000 (seated); socket side clearance on the hub 0.250.
Gears: 18 and 36 teeth, centre distance 54.0, contact ratio 1.611. Wheel: 64 blades, 172 mm outer diameter.
Depth from the mount face: 72 mm. All printed parts fit both printers.

`direct_r140`: 6 bodies, each one valid solid, no clashes. Wheel 292 mm, 113 blades. Gaps: wheel to casing 1.000,
wheel to cover 2.000, wheel boss in the plate hole 0.500, socket side clearance 0.250. Largest footprint
318.2 × 318.2 mm when turned 45°: 11.8 mm spare on the Fuse X1 bed, 1.8 mm on the PLA printer.

Full numbers: `out/<config>/report.md`.

## 6. Visual checks

Shaded pictures of both configurations were made and looked at (`docs/`). Confirmed by eye: blade hollows face the
incoming jet; the nozzle bore meets the casing bore at the blade ring; gears mesh; bearings sit in the boss; the
socket is visible from the back through the base plate. One suspected defect (bolt lugs hanging below the housing)
was a perspective effect: the lugs end flush with the housing.

## 7. Onshape

- Keys read from `.env` (added to `.gitignore`; never printed, logged or committed).
- One private document created: "Hackallax impulse turbine (generated)",
  <https://cad.onshape.com/documents/df1fdd2fd000cad59680b862>. Nothing else in the account was touched.
- Tabs created: file `turbine_geared_r80.step` and Part Studio `turbine_geared_r80`; file
  `turbine_direct_r140.step` and Part Studio `turbine_direct_r140`. The document's default `Part Studio 1` and
  `Assembly 1` are empty and were left alone.
- Read-back after each upload: same part count, same names, volumes equal to the local ones within 0.01 cm³.
- Update path tested: a build with a 6 mm cover was pushed over the first upload. Onshape updated the same
  Part Studio (cover 53.59 → 80.38 cm³). The default build was then pushed again, so Onshape holds the 4 mm cover.
- 30 API calls in total (`onshape/api_calls.log`). Account plan reported by Onshape: Pro Trial.

## 8. Problems met and how they were handled

| Problem | Handling |
|---|---|
| `.env` with the keys was not git-ignored in a repo with a public remote | Added `.env` to `.gitignore`; it was never committed |
| While listing variable names in `.env`, part of a free-text line holding the access key (not the secret) appeared in the session's tool output | Reported to the team at the time. Creating a fresh key pair in Onshape is the safe response |
| Python could not verify Onshape's certificate (no CA bundle in this Python build) | Client uses certifi or the system bundle; verification stays on |
| Updating an upload returns no new tab id | Script keeps the known Part Studio and proves the update by reading volumes back |
| Printer-fit check failed a part that fits when turned | Check now turns the part about its axis to the best angle |
| Mount-screw check reported a clash in the direct layout | That layout uses flush countersunk screws; the check now reports the 2 mm gap to the wheel instead |
| STEP files carry a time stamp, so a file checksum changes every build | Push compares parameters and part volumes instead |

## 9. Not done

Listed in `ASSUMPTIONS.md`, sections 5 to 7. In short: nothing printed, nothing sized for strength, fasteners and
threads not modelled, Baldor mount unknown, blade profile not optimised, no native Onshape feature model.

## 10. Second round, 2026-12-05: team answers and simulator studies

- Team answers recorded in `ASSUMPTIONS.md`: one mount geometry for all motors; layout rule "simple with least
  amount of parts" (selects direct drive); screws M3 to M6 and size 608 bearings on hand; NPT thread method open.
- Simulator studies kept in `simulator/studies/` (run with `node simulator/studies/<name>.js`):
  `optimum.js` (layouts compared, throat and load re-picked), `regulated.js` (same with a regulator setting free),
  `partner.js` (speed, torque and score figures for direct drive at 140 mm), `hose.js` (hose length sensitivity).
  Inputs that are not known and were varied or left at the simulator's no-loss setting: regulator, hose length
  and bore, tank choice, nozzle and bucket loss coefficients, windage, friction, generator rotor inertia.
  The "illustrative losses" case (nozzle coefficient 0.9, bucket coefficient 0.7) is not measured data.
- Findings, Baldor 1 hp, load kept inside the generator ratings:
  the best 1 s power is capped near 700 to 750 W by the generator in every layout;
  225 psi tank, no regulator: direct drive at 140 mm averages 388 W (340 W with the illustrative losses),
  a 3:1 or 4:1 gear stage 574 to 584 W; with a regulator (90 to 120 psig, short hose) direct drive reaches
  about 600 to 670 W; the 125 psi tank gives direct drive 257 W.
- `configs/direct_r140.json` now sets the throat to 2.9 mm (print size, to be drilled out). Rebuilt: 6 bodies,
  no clashes. Onshape tab `turbine_direct_r140` updated in place; part volumes match. 36 API calls in total.
- Wheel inertia from the CAD model, direct drive: 0.00478 kg m² at the placeholder density (418 g).

## 11. Third round, 2026-12-05: direct against geared, and strength

- Team answers: regulator and hose not known; whether ratings are enforced not known.
- `simulator/studies/compare.js`: direct drive against three geared variants on the same method (throat and load
  re-picked, ratings respected), for three supply cases, with and without the illustrative losses.
- `tools/strength.py` written; output in `docs/strength_direct_r140.md`. Material values looked up on the web
  (Formlabs Nylon 12 Powder, Bambu PLA Basic) and listed in `ASSUMPTIONS.md`, section 6b.
- Result: in normal running every stress found is at least 8 times below the datasheet strength in both
  materials (the blade would drop to 2 to 3 times without the shroud ring). Tank pressure acts only in the inlet
  port and nozzle bore (4.3 MPa hoop stress at 225 psi). Not covered: tightening a tapered thread in the boss.
  The real hazard is overspeed with the electrical load disconnected: the rim reaches its strength near
  14,700 rpm (Nylon 12) or 11,600 rpm (PLA), about 2 s after the load is lost.
- No geometry change in this round.

## 12. Fourth round, 2026-12-05: speed, torque and inertia for direct drive and 3:1 geared

- `configs/geared3_r140.json` added as a sizing variant only (140 mm wheel, 18 and 54 teeth, centre distance 72 mm).
  Built without clashes; not sent to Onshape; it keeps the placeholder bearings, so it is not a design.
- Inertia from the CAD reports at the placeholder density: direct wheel 0.00478 kg m²; geared wheel 0.00477,
  pinion shaft 0.000003, output gear 0.00020, together 0.0432 kg m² at the generator shaft (wheel side times 9).
  Generator rotor not included (not in the spec).
- `simulator/studies/summary.js`: both layouts with these inertias, 225 psi, no regulator. Direct reaches
  operating speed in about 1 s; 3:1 geared needs about 8 to 10 s.

## 13. Fifth round, 2026-12-05 (about 14:45-15:25 PT): print files for 3:1 at jet radius 100 mm

Request: STEP files to print the 3:1 / 100 mm engine, every bought part checked against what is available, a list of
printed and bought parts, geometry in Onshape for review; unknowns noted, not guessed.

- Read: `design_review_recommendations.txt` (decision, sections 2, 3, 5, 8, 10-13), `geared_review_recommendations.txt`,
  the parameter rework already in `params.json` / `turbine/params.py` (608 bearings on a fixed axle, one-piece housing),
  the spec PDF. Probed `rules/Motor Mount Geometry.step`: inserts 6.73 mm long in blind pockets.
- Decisions taken to keep going (all placeholders, listed in `BUILD_LIST_geared3_r100.md` section 7 for review):
  axle = 8 mm stainless rod from the shelf (no M8 bolt on the shelf; review change C1); 1/4 NPT port printed as a
  thread (no tap on the shelf); throat printed at 2.7 mm; housing open at the back so the output gear goes on the hub
  first; M4 nuts in side slots; spare output gears (+0.15, +0.30 mm) and spare sleeves (-0.2, -0.4 mm).
- Code: `turbine/geometry.py` (new `housing`, `cover_geared`, geared wheel with pinion and bearing seats, crush ribs,
  rod, sleeve, printed NPT thread, nozzle exit and free-jet pocket; old gear case / pinion shaft removed),
  `turbine/params.py` (nozzle exit set by an enclosure rule, axle and nut-trap stack, BOM), `turbine/checks.py`
  (press fits apart from clashes, new gaps, nozzle enclosure check, envelope), `build.py` (spares, new report sections,
  fails on an open nozzle), `tools/render.py` (part names of both layouts). `params.json`: default `geared3_r100`,
  jet radius 100 (team), throat 2.7, boss 32; new parameters for the nozzle exit wall, jet pocket, NPT thread, rod,
  spares; M8-bolt parameters removed.
- Result `out/geared3_r100`: 14 bodies, each one valid solid, no clashes; 3 intended press fits; backlash 0.28 mm;
  nozzle 100 % enclosed at 28 stations; all printed parts fit both printers; 1,192 cm³ to print.
- The direct layout still builds (checked into a scratch folder, then deleted); its nozzle is now closed too. Not re-sent.
- Onshape: new tab `turbine_geared3_r100` (Part Studio `6546025f6fd836549db45083`), pushed twice (16 API calls).
  11 of 14 volumes match; the three 54-tooth gears read 0.3 % larger in Onshape while the local STEP re-imports at the
  built volume: Onshape's translation of the spline teeth. Print from `out/geared3_r100/step` or `stl`.
