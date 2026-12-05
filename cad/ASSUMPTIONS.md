# Assumptions, unknowns and open points

Rule followed: nothing is filled in silently. Every number lives in `params.json` with a status
(`spec`, `team`, `standard`, `placeholder`); the full table is in `PARAMETERS.md`.
**68 of the 93 parameters are placeholders.** The geometry is a parametric starting point for review, not a checked design.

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

## 2. Asked, not answered: the defaults used

| Question | Default used | Where to change |
|---|---|---|
| Reductor layout | One spur gear pair between wheel and dyno hub. `layout = "direct"` removes gears, shaft and bearings | `layout`, `gear_ratio` |
| Baldor (large motor) mount | Same pattern as the small-motor mount. The spec gives no Baldor mount geometry; `rules/additional.txt` says a thread reference can be supplied | `mount_*` parameters |

## 3. Assumptions by number (the IDs used in `params.json`)

| ID | What was assumed | What would settle it |
|---|---|---|
| A-01 | Baldor mount = small-motor mount (face, bolt circle, inserts). Mount bolt length not set | Drawing or measurement of the Baldor mount from the organisers |
| A-02 | Geared layout with one external spur pair, rotor axis offset from the dyno axis | Team decision on reductor type, or none |
| A-03 | Jet radius 80 mm, gear ratio 2. Neither is decided | Team choice using the simulator (they are two of its four key variables) |
| A-04 | Blade section: concave face is one circular arc (20° to the tangent at the outer edge, 15° at the inner edge), back is a second arc, 2.5 mm thick, 0.8 mm edges, spacing 0.65 × chord. Blades are laid out as a straight row wrapped round the wheel. No profile optimisation was done | Blade design work (an open-source profile tool is on the team's list); minimum printable wall of the Fuse X1 |
| A-05 | Disc 5 mm, shroud ring 2 mm, wheel hub 34 × 14 mm. Not sized for strength or burst speed | Stress check once speed and material data are fixed |
| A-06 | One round converging nozzle, throat 2.5 mm, jet at 15° to the blade travel, cone and land dimensions, 3 mm minimum wall, nozzle at the top of the wheel | Simulator choice of throat; nozzle design; pressure check of the wall |
| A-07 | Inlet port is a plain 11.1 mm hole, 14 mm deep, in a 24 mm boss. How the 1/4 NPT thread is made (tapped in nylon, printed, or a nut trapped in the print) is not decided. Boss not sized for the wedging load of a tapered thread | Team decision; test in PLA |
| A-08 | All wall thicknesses and running clearances of the enclosure (tip gap 1 mm, casing wall 8 mm, plates 4 to 6 mm, 2 mm side gaps). The casing is **not** sized to contain a wheel failure | Stress and containment check; measured print accuracy |
| A-09 | Housing joints: 6 holes for M4 round the turbine casing, 4 for M4 round the gear case, lugs 5.5 mm radius. Fastener type, length and whether nuts or inserts are used are not decided | Fasteners the team has on hand |
| A-10 | Mount bolts at 45° to the line between the two shafts. Direct layout: holes countersunk 10.4 × 2.6 mm for flat-head M5 screws, because the heads sit under the wheel | Fasteners on hand; A-01 |
| A-11 | Printed fits: socket at the spec's nominal size (the spec says to adjust for the print process; no adjustment made), bearing seat and shaft 0.1 mm on diameter, hexagon 0.2 mm | A printed test piece measured on the real hub and bearing |
| A-12 | Socket boss wall 6 mm, socket bottom at least 3 mm. Not sized for the torque | Stress check |
| A-13 | Gear data: module 2, 18 and 36 teeth, 20°, face width 15 mm, backlash 0.15 mm, clearances. The teeth are not sized: no allowable stress for printed nylon is set | Material data; gear sizing with the course method |
| A-14 | Bearings 20 × 32 × 7 mm (size 6804), 6 mm apart; hollow shaft with one M5 tie bolt and nut; 16 mm hexagon drives the wheel. Which bearings the team has is not known | Bearings and bolts on hand |
| A-15 | Density 990 kg/m³ for the mass and inertia figures | Datasheet of the powder actually used |

Values marked `standard` (M5 clearance hole, countersink, nut size, 1/4 NPT tap drill and major diameter,
20° pressure angle, 0.25 × module root clearance) are quoted from memory and were not checked against the standards.

## 4. Design choices made while building (structure, not numbers). None is confirmed

- **How it is generated.** Python (CadQuery; gear teeth from the open-source `freecad.gears`) writes STEP files,
  which are imported into Onshape through its API. The Onshape parts are therefore imported solids with no
  feature history: dimensions are changed in `params.json`, not in Onshape. A native Onshape (FeatureScript)
  version was not built.
- **Output gear** carries the female socket and rides directly on the dyno hub, with no bearing of its own.
  The hub centres it; the hole in the base plate only guides it loosely (0.5 mm).
- **Pinion, bearing journal and wheel-drive hexagon** are one printed hollow part. One bolt through it clamps
  wheel, two bearings, spacer and pinion together.
- **Both bearings** sit in one boss on the turbine housing. The wheel overhangs at the front, the pinion at the back.
- **Assembly order assumed:** bolt the gear case to the dyno, slide the output gear on the hub, then dock the
  turbine housing with shaft and wheel. Two of the four mount screws end up under the turbine housing
  (28 mm free above the head), so they have to be tightened before docking.
- **Nozzle** is part of the turbine housing (no separate nozzle part); the bore is round so the throat can be
  opened with a drill.
- **Wheel turns counter-clockwise seen from the front.** With the gear pair the generator turns the other way.
  The spec text names no required direction (searched for "rotat", "direction", "clockwise": nothing).
- **Exhaust** leaves through an open hole in the cover. No guard is modelled.
- **Direct layout:** the wheel carries the socket and the dyno's own bearings carry the wheel.

## 5. Not modelled

- Bolts, nuts, inserts and the inlet fitting as bodies; any thread form.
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

## 7. Questions for the team

1. Baldor mount: is it the same face and bolt pattern as the small motor?
2. Reductor: keep the single spur pair, or go direct drive?
3. Which bearings and which screws (M4, M5, lengths, nuts or inserts) are on hand?
4. How should the 1/4 NPT thread be made in a printed part?
5. Jet radius, throat diameter and gear ratio: which values from the simulator?
6. Is a guard over the exhaust opening or a containment requirement imposed by the organisers?
