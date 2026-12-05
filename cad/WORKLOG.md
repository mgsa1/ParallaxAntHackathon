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
