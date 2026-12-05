# Assumptions, unknowns and open points

Rule followed: nothing is filled in silently. Every number lives in `params.json` with a status
(`spec`, `team`, `standard`, `placeholder`); the full table is in `PARAMETERS.md`.
**84 of the 123 parameters are placeholders** (count for the default configuration `geared3_r100`, 2026-12-05). The geometry is a parametric starting point for review, not a checked design.

## 1. What is known

| Fact | Source |
|---|---|
| Impulse turbine, no piston engine | Team |
| Radial-inflow wheel | Team, 2026-12-05 |
| Printed parts only; metal only for bearings and fasteners | Team |
| Final print Nylon 12 SLS, one print only; PLA for tests | Team (`temp_design_decisions.txt`) |
| SLS printer: Formlabs Fuse X1 | Team, 2026-12-05 |
| Onshape through API keys in `.env` | Team, 2026-12-05 |
| Dyno hub is the male part: 6 teeth, 32 / 28 mm, 7 mm wide, 33 mm past the mount face. Our part needs the female socket: 6 slots, 32.5 / 28.5 mm, 7.5 mm wide, 0.5 mm corners, 32 mm deep | Specs p.2, checked in `rules/Spline Geometry.step` and `rules/Motor Mount Geometry.step` |
| Small-motor mount: 150 mm face, four M5 inserts on a 130 mm circle | Specs p.2, checked in the STEP |
| Inlet: 1/4 NPT male quick-connect fitting | Specs p.1 |
| One mount geometry for all motors (the Baldor uses the same face and bolt pattern) | Team, 2026-12-05 |
| Layout rule: "whatever is simple with least amount of parts". This first selected direct drive (`configs/direct_r140.json`); superseded by the 3:1 decision below | Team, 2026-12-05 |
| On hand: screws M3 to M6; ball bearings marked "SHKI 608 2R" (read as size 608, 8 × 22 × 7 mm, sealed both sides; size from memory, to be confirmed on the part). Other standard parts can be sourced on request | Team, 2026-12-05 |
| Decided layout: **3:1 geared, jet radius 100 mm** ("we do 3:1 100mm to limit the max RPM and be safe"). This is the default configuration `geared3_r100` and the one to print | Team, 2026-12-05 |
| Shelf stock (photos): SHKI 608-2RS bearings ×20; 8 × 300 mm 304 stainless rod ×10; socket-head kit with M5 × 16 (12), M4 × 20 (20), M4 nuts, M4/M5 washers; push-in fittings for 1/4 in OD tube. No M8 bolt, no 1/4 NPT industrial quick-connect plug, no tap | `design_review_recommendations.txt` 12.1 |
| The dyno's M5 inserts are 6.73 mm long in blind pockets (material directly below) | Organisers' `Motor Mount Geometry.step`, probed 2026-12-05 |
| Air supply announced: tank ~200 psi, regulated to 120 psig, 25 ft of 0.25" polyurethane hose, 1/4 NPT at the motor. Whether 0.25" is the inner or outer diameter is not stated | Organisers via the team, 2026-12-05 |

## 2. Asked, still open

| Question | State |
|---|---|
| How the 1/4 NPT thread is made in a printed part | Team, 2026-12-05: "Not sure yet". The model now prints the thread (`npt_thread = "printed"`); `"tap_drill"` gives the plain 11.1 mm hole, which needs a tap that is not on the shelf |
| Who supplies the 1/4 NPT male × 1/4 in industrial quick-connect plug | Not known. Not on the shelf |
| Does an 8 mm stainless rod used as the fixed axle fit the "no metal except bearings and fasteners" rule? | Not asked yet |
| What is the bore of the organisers' hose? | Not known. Regulator (120 psig) and hose length (25 ft) were announced; the bore decides the throat size and moves the 30 s average more than any wheel parameter (`design_review_recommendations.txt` section 10) |
| Which tank: 125 or 225 psi | Not known. The team's notes list both |
| Are the generator ratings (2500 rpm, 9.7 A) enforced? | Not known. All recommended values stay inside them |

`params.json` defaults to the 3:1 layout at jet radius 100 mm (`geared3_r100`), the one to print; the parts and the bought items are in `BUILD_LIST_geared3_r100.md`.
The direct layout is `configs/direct_r140.json` (kept buildable, not re-sent to Onshape).

## 3. Assumptions by number (the IDs used in `params.json`)

| ID | What was assumed | What would settle it |
|---|---|---|
| A-01 | Closed 2026-12-05: the team confirmed one mount geometry for all motors. Mount bolt length still not set | Bolt length: plate 6 mm plus at most 6.7 mm of insert |
| A-02 | The geared layout (one external spur pair, rotor axis offset) is only the default example. The team's rule selects direct drive | Closed for the layout; the gear pair stays available through `layout = "geared"` |
| A-03 | Closed 2026-12-05: jet radius 100 mm and ratio 3:1 are team decisions | |
| A-04 | Blade section: concave face is one circular arc (20° to the tangent at the outer edge, 15° at the inner edge), back is a second arc, 2.5 mm thick, 0.8 mm edges, spacing 0.65 × chord. Blades are laid out as a straight row wrapped round the wheel. No profile optimisation was done | Blade design work (an open-source profile tool is on the team's list); minimum printable wall of the Fuse X1 |
| A-05 | Disc 5 mm, shroud ring 2 mm, wheel hub 34 × 14 mm. Not sized for strength or burst speed | Stress check once speed and material data are fixed |
| A-06 | One round converging nozzle, jet at 15° to the blade travel, nozzle at the top of the wheel. Throat **printed at 2.7 mm**, below every best value found, to be drilled out. The exit face sits where every bore station upstream keeps `nozzle_exit_wall` (2 mm) of material on the wheel side (13.4 mm upstream of the rim); a free-jet pocket 2.5 × the exit diameter runs from there to the wheel. Cone, land and inlet-bore sizes unchanged | Hose bore (sets the throat); a blow test of the nozzle |
| A-07 | Inlet port: **printed 1/4-18 NPT internal thread**, 14 mm long, in a 32 mm boss that runs full height (9.1 mm of wall all round; the cover is notched round it). Thread data quoted from memory: 18 TPI, taper 1:16, pitch diameter 12.487 mm at the face, thread height 0.8 × pitch; crest truncated to a 0.1 mm flat. No print allowance | Team decision on the thread method; a fit test with the real plug |
| A-08 | All wall thicknesses and running clearances of the enclosure (tip gap 1 mm, casing wall 8 mm, plates 4 to 6 mm, 2 mm side gaps). The casing is **not** sized to contain a wheel failure | Stress and containment check; measured print accuracy |
| A-09 | Geared: cover held by 3 × M4 × 20 into M4 nuts that slide into slots in 3 housing tabs (10 mm of plastic under the cover). Direct: 6 holes for M4 round the casing, fastener not designed | Measure a nut; fit test |
| A-10 | Mount bolts at 45° to the line between the two shafts, so the housing can go on in 4 orientations 90° apart. Geared: M5 × 16 socket heads on 10 mm seats, reached from the front through 11 mm wells (two pass through the chamber floor). Direct: holes countersunk 10.4 × 2.6 mm for flat-head M5 screws | Stand geometry (which orientation) |
| A-11 | Printed fits: socket at the spec's nominal size (the spec says to adjust for the print process; no adjustment made), bearing seat and shaft 0.1 mm on diameter, hexagon 0.2 mm | A printed test piece measured on the real hub and bearing |
| A-12 | Socket boss wall 6 mm, socket bottom at least 3 mm. Not sized for the torque | Stress check |
| A-13 | Gear data: module 2, **18 and 54 teeth**, 20°, face width 15 mm, backlash 0.3 mm per gear, clearances. The teeth are not sized: no allowable stress for printed nylon is set | Material data; a PLA mesh test |
| A-14 | Geared: two 608s pressed into the wheel hub (crush ribs, 0.3 mm interference on diameter), one inside the pinion and one in the hub, 24.5 mm apart. They turn on a fixed 8 mm rod (64.0 mm) pressed into a pad of the housing (crush ribs, 0.1 mm interference) and held at the front by a blind hole in the cover hub. Pad step, printed sleeve (17.5 mm, spares 17.3 and 17.1) and cover-hub tip clamp the inner rings, drawn with zero gap. Inner-ring contact faces 11.5 mm in diameter | Measure a 608 (inner-ring OD) and the rod; SLS hole accuracy |
| A-15 | Density 990 kg/m³ for the mass and inertia figures | Datasheet of the powder actually used |

Values marked `standard` (M5 clearance hole, countersink, nut size, 1/4 NPT tap drill and major diameter,
20° pressure angle, 0.25 × module root clearance) are quoted from memory and were not checked against the standards.

## 4. Design choices made while building (structure, not numbers). None is confirmed

- **How it is generated.** Python (CadQuery; gear teeth from the open-source `freecad.gears`) writes STEP files,
  which are imported into Onshape through its API. The Onshape parts are therefore imported solids with no
  feature history: dimensions are changed in `params.json`, not in Onshape. A native Onshape (FeatureScript)
  version was not built.
- **Output gear** carries the female socket and rides directly on the dyno hub, with no bearing of its own.
  Its front face is flush with the closed end of the socket; the housing floor stops it 1 mm further forward.
- **Geared housing is one piece, open at the back.** The dyno mount face closes the gear pocket. Gear case, floor,
  casing ring, nozzle, port and cover tabs are one SLS part. Gussets, a register on the 150 mm mount flange and a
  centring jig were not added.
- **Pinion printed into the wheel**, which turns on two 608s on a fixed 8 mm rod (the shelf has the rod, not an M8 bolt).
- **Assembly order assumed:** rod into the housing pad; bearings and sleeve into the wheel; output gear onto the hub;
  housing over it and screwed down; wheel onto the rod; cover. See `BUILD_LIST_geared3_r100.md`, section 5.
- **Spares in the same SLS job:** output gears with the socket +0.15 and +0.30 mm per face, and sleeves 0.2 and
  0.4 mm shorter. They sit to the side in the assembly.
- **Nozzle** is part of the housing (no separate nozzle block); the bore is round so the throat can be
  opened with a drill.
- **Wheel turns counter-clockwise seen from the front.** With the gear pair the generator turns the other way.
  The spec text names no required direction (searched for "rotat", "direction", "clockwise": nothing).
- **Exhaust** leaves through an open hole in the cover. No guard is modelled.
- **Direct layout:** the wheel carries the socket and the dyno's own bearings carry the wheel.

## 5. Not modelled

- Screws, nuts, washers and the inlet plug as bodies (bearings and the rod are modelled). The only thread modelled is the printed 1/4 NPT port.
- Seals between housing parts.
- More than one nozzle fed from one inlet (each nozzle gets its own port); re-entry passes (the simulator's
  "passes" above 1 has no geometry here).
- Guard over the exhaust opening; burst containment.
- Strength of anything. The report gives tooth force and shaft stress as numbers only, with no verdict.
- Print orientation, powder removal, shrinkage compensation, balancing.
- Any support other than the four mount bolts.

## 6. What was checked, and what was not

Checked on every build (`out/<config>/report.md`): each body is one valid solid; no two bodies share volume;
running gaps; socket side clearance on the hub (0.25 mm, as the spec asks); socket cross-section equals the
organisers' STEP (728.82 mm²); each printed part fits both printers; after upload, Onshape reports the same
part names and volumes.

Not checked: nothing has been printed or fitted to a real hub; no strength, heat or vibration check; the
blade shape's performance (the simulator uses loss coefficients, not this geometry).

## 6b. Material data used for the strength figures (`docs/strength_direct_r140.md`)

| Material | Values used | Source | Status |
|---|---|---|---|
| Nylon 12, SLS | Tensile strength 50 MPa, modulus 1900 MPa, elongation 8 % in plane and 5 % vertical, density 0.99 g/cm³ | Formlabs Nylon 12 Powder product page and data sheet, read 2026-12-05 | Which powder the team's Fuse X1 runs is not confirmed. The same strength was used in every direction |
| PLA, FDM | Tensile strength 39 ± 2 MPa in the layer plane, 35 ± 3 MPa across layers | Bambu PLA Basic data sheet, read 2026-12-05 | Which filament the team prints is not confirmed. Density 1.24 g/cm³ is a typical PLA value, not from that sheet |

Shear strength was taken as half the tensile strength (rule of thumb). The thread engagement of the inlet fitting
(7 mm) is assumed. The figures are hand formulas on simplified shapes: no FEA, no test.

## 7. Questions for the team

1. Is there a regulator on the air supply, and what hose (length and inner diameter) connects the tank to the engine?
2. Which tank will be used: 125 or 225 psi?
3. Are the generator ratings enforced during the run?
4. How should the 1/4 NPT thread be made in a printed part?
5. Is a guard over the exhaust opening or a containment requirement imposed by the organisers?
   With the electrical load disconnected the simulator has the wheel accelerating towards 24,000 to 32,000 rpm.
